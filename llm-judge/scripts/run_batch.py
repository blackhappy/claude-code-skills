#!/usr/bin/env python3
"""批量调用 llm_judge.py 评估，输出 jsonl / CSV / 分析报告 / 图表。

输入格式（统一 messages 格式，每行一个完整对话）：
{"messages": [{"role":"system","content":"..."},{"role":"user","content":"..."},
              {"role":"assistant","content":"..."},...]}

用法：
    python run_batch.py \\
        --input    judge_input.jsonl \\
        --criteria criteria/bill_installment.md \\
        --mode     all          # last=只评末轮，all=评每一轮
        [--backend bairong]
        [--workers 3]
        [--output  results.jsonl]
        [--csv     results.csv]
        [--report  report.md]
        [--charts  charts/]     # 图表输出目录
        [--desktop]
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

# ── matplotlib（非交互后端）────────────────────────────────────────────────────
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


# ── 评估单元切分 ──────────────────────────────────────────────────────────────

def extract_eval_units(conv: dict, mode: str, conv_idx: int = 0) -> list[dict]:
    messages   = conv.get("messages", [])
    references = conv.get("references", [])
    metadata   = conv.get("metadata", [])
    conv_id    = conv.get("conv_id", conv_idx)

    assistant_positions = [i for i, m in enumerate(messages) if m["role"] == "assistant"]
    if not assistant_positions:
        return []

    target_positions = [assistant_positions[-1]] if mode == "last" else assistant_positions

    units = []
    for rank, pos in enumerate(assistant_positions):
        if pos not in target_positions:
            continue
        history = messages[:pos]
        # 最后一条 user 消息（给 CSV 用）
        user_msgs = [m for m in history if m["role"] == "user"]
        last_user = user_msgs[-1]["content"][:200] if user_msgs else ""
        units.append({
            "conv_id":       conv_id,
            "turn_id":       rank,
            "history":       history,
            "history_turns": len([m for m in history if m["role"] in ("user", "assistant")]),
            "last_user_msg": last_user,
            "predicted":     messages[pos]["content"],
            "reference":     references[rank] if rank < len(references) else "",
            "turn_meta":     metadata[rank] if rank < len(metadata) else {},
        })
    return units


def fmt_history(messages: list[dict]) -> tuple[str, str]:
    system, lines, rn = "", [], 1
    for m in messages:
        if m["role"] == "system":
            system = m["content"]
        elif m["role"] == "user":
            lines.append(f"[{rn}] 用户: {m['content']}")
        elif m["role"] == "assistant":
            lines.append(f"[{rn}] Assistant: {m['content']}")
            rn += 1
    return "\n".join(lines), system


# ── 调用 llm_judge.py ─────────────────────────────────────────────────────────

def call_judge(unit: dict, criteria: str, config: str, backend: str) -> dict:
    history_text, business_prompt = fmt_history(unit["history"])
    judge_script = str(Path(__file__).parent / "llm_judge.py")
    cmd = [
        sys.executable, judge_script,
        "--criteria",        criteria,
        "--history",         history_text,
        "--response",        unit["predicted"],
        "--business_prompt", business_prompt,
        "--config",          config,
    ]
    if backend:
        cmd += ["--backend", backend]

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    try:
        judge_result = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        judge_result = {"error": proc.stdout.strip() or proc.stderr.strip()}

    return {
        "conv_id":       unit["conv_id"],
        "turn_id":       unit["turn_id"],
        "history_turns": unit["history_turns"],
        "last_user_msg": unit["last_user_msg"],
        "predicted":     unit["predicted"],
        "reference":     unit["reference"],
        "metadata":      unit["turn_meta"],
        "judge":         judge_result,
    }


# ── 权重 & 得分 ───────────────────────────────────────────────────────────────

DIM_NAMES = {
    "D01": "合规风险控制", "D02": "流程/SOP遵循",  "D03": "任务目标达成",
    "D04": "用户意图识别", "D05": "关键信息提取",  "D06": "产品准确性",
    "D07": "异议处理",     "D08": "拒绝挽留",       "D09": "营销推进",
    "D10": "上下文一致性", "D11": "回复相关性",     "D12": "自然度",
}
SCORE_BAR = {2: "██", 1: "█░", 0: "░░", -1: "N/A"}


def load_weights(criteria_path: str) -> dict[str, int]:
    text = Path(criteria_path).read_text(encoding="utf-8")
    return {m.group(1): int(m.group(2))
            for m in re.finditer(r"(D\d{2})[^\(（]*[（(]权重\s*(\d+)", text)}


def weighted_score(scores: dict, weight_map: dict) -> tuple[float, float]:
    ws = wm = 0.0
    for key, score in scores.items():
        w = weight_map.get(key[:3].upper(), 0)
        if score >= 0 and w > 0:
            ws += score * w
            wm += 2 * w
    return ws, wm


def get_dim_score(scores: dict, dim: str) -> int:
    """返回某维度的原始分（-1=N/A, -2=缺失）"""
    for k, v in scores.items():
        if k.startswith(dim):
            return v
    return -2


# ── CSV 导出 ──────────────────────────────────────────────────────────────────

def export_csv(results: list[dict], criteria_path: str, csv_path: str):
    weight_map = load_weights(criteria_path)
    dims = sorted(weight_map.keys())

    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        # 表头
        header = (
            ["对话ID", "轮次", "历史轮数", "用户最后一句（截断200字）",
             "Assistant回复（待评估，截断300字）"]
            + [f"{d}_{DIM_NAMES.get(d,d)}" for d in dims]
            + ["加权得分", "满分", "得分率%", "总体评语"]
        )
        writer.writerow(header)

        for r in results:
            scores = r["judge"].get("dimension_scores", {})
            ws, wm = weighted_score(scores, weight_map) if scores else (0.0, 0.0)
            pct = f"{ws/wm*100:.1f}" if wm else "N/A"
            dim_vals = [get_dim_score(scores, d) if scores else -2 for d in dims]
            row = (
                [r["conv_id"], r["turn_id"], r.get("history_turns", ""),
                 r.get("last_user_msg", "")[:200],
                 r["predicted"][:300]]
                + dim_vals
                + [f"{ws:.0f}", f"{wm:.0f}", pct,
                   r["judge"].get("overall_comment", r["judge"].get("error", ""))]
            )
            writer.writerow(row)

    print(f"📋 CSV写入：{csv_path}")


# ── 图表生成 ──────────────────────────────────────────────────────────────────

CHART_STYLE = {
    "font.family":    ["WenQuanYi Micro Hei", "WenQuanYi Zen Hei", "DejaVu Sans", "sans-serif"],
    "axes.unicode_minus": False,
    "figure.facecolor": "#FAFAFA",
    "axes.facecolor":   "#F5F5F5",
    "axes.grid":        True,
    "grid.alpha":       0.4,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
}

def _apply_style():
    plt.rcParams.update(CHART_STYLE)


def chart_score_distribution(results, weight_map, out_path):
    """图1：加权得分率分布直方图"""
    pcts = []
    for r in results:
        sc = r["judge"].get("dimension_scores", {})
        if sc:
            ws, wm = weighted_score(sc, weight_map)
            if wm:
                pcts.append(ws / wm * 100)

    if not pcts:
        return

    _apply_style()
    fig, ax = plt.subplots(figsize=(8, 4.5))

    bins = np.arange(0, 105, 5)
    n, _, patches = ax.hist(pcts, bins=bins, edgecolor="white", linewidth=0.8)

    # 染色：红<60  橙60-80  绿>=80
    for patch, left in zip(patches, bins[:-1]):
        if left < 60:
            patch.set_facecolor("#E74C3C")
        elif left < 80:
            patch.set_facecolor("#F39C12")
        else:
            patch.set_facecolor("#27AE60")

    mean_v = np.mean(pcts)
    ax.axvline(mean_v, color="#2C3E50", linestyle="--", linewidth=1.5,
               label=f"均值 {mean_v:.1f}%")
    ax.axvline(np.median(pcts), color="#8E44AD", linestyle=":", linewidth=1.5,
               label=f"中位数 {np.median(pcts):.1f}%")

    ax.set_xlabel("加权得分率 (%)", fontsize=11)
    ax.set_ylabel("评估单元数", fontsize=11)
    ax.set_title("加权得分率分布", fontsize=13, fontweight="bold")
    ax.legend(fontsize=9)

    legend_patches = [
        mpatches.Patch(color="#E74C3C", label="不及格 (<60%)"),
        mpatches.Patch(color="#F39C12", label="中等 (60-80%)"),
        mpatches.Patch(color="#27AE60", label="优良 (≥80%)"),
    ]
    ax.legend(handles=legend_patches + ax.get_legend_handles_labels()[0],
              fontsize=8, loc="upper left")

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def chart_dimension_stats(results, weight_map, out_path):
    """图2：各维度均分 & 0分率双轴柱状图"""
    dims = sorted(weight_map.keys())
    dim_labels = [f"{d}\n{DIM_NAMES.get(d,'')}" for d in dims]

    means, zero_rates, na_rates = [], [], []
    for d in dims:
        vals = []
        na_cnt = 0
        for r in results:
            sc = r["judge"].get("dimension_scores", {})
            v = get_dim_score(sc, d)
            if v == -2:
                continue
            if v == -1:
                na_cnt += 1
            else:
                vals.append(v)
        total = len(vals) + na_cnt
        means.append(np.mean(vals) if vals else np.nan)
        zero_rates.append(vals.count(0) / len(vals) * 100 if vals else 0)
        na_rates.append(na_cnt / total * 100 if total else 100)

    _apply_style()
    fig, ax1 = plt.subplots(figsize=(13, 5))
    x = np.arange(len(dims))
    w = 0.4

    bars = ax1.bar(x - w/2, means, width=w, color="#3498DB", label="均分（左轴）", alpha=0.85)
    ax1.set_ylim(0, 2.4)
    ax1.set_ylabel("平均分（0-2）", fontsize=10, color="#3498DB")
    ax1.tick_params(axis="y", labelcolor="#3498DB")
    ax1.axhline(2.0, color="#3498DB", linestyle=":", alpha=0.5)

    ax2 = ax1.twinx()
    ax2.bar(x + w/2, zero_rates, width=w, color="#E74C3C", label="0分率%（右轴）", alpha=0.75)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("0分率 (%)", fontsize=10, color="#E74C3C")
    ax2.tick_params(axis="y", labelcolor="#E74C3C")

    ax1.set_xticks(x)
    ax1.set_xticklabels(dim_labels, fontsize=7.5)
    ax1.set_title("各维度均分 vs 0分率", fontsize=13, fontweight="bold")

    # 在均分柱上标注 N/A 率
    for i, (bar, na) in enumerate(zip(bars, na_rates)):
        if na > 50:
            ax1.text(bar.get_x() + bar.get_width()/2, 0.05,
                     f"N/A\n{na:.0f}%", ha="center", va="bottom",
                     fontsize=6.5, color="#7F8C8D")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=8, loc="upper right")

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def chart_score_by_turn(results, weight_map, out_path):
    """图3：按轮次位置的得分率折线 + 散点图"""
    turn_scores: dict[int, list[float]] = {}
    for r in results:
        sc = r["judge"].get("dimension_scores", {})
        if not sc:
            continue
        ws, wm = weighted_score(sc, weight_map)
        if not wm:
            continue
        tid = r["turn_id"]
        turn_scores.setdefault(tid, []).append(ws / wm * 100)

    if not turn_scores:
        return

    turns = sorted(turn_scores)
    means = [np.mean(turn_scores[t]) for t in turns]
    stds  = [np.std(turn_scores[t])  for t in turns]
    counts = [len(turn_scores[t]) for t in turns]

    _apply_style()
    fig, ax = plt.subplots(figsize=(10, 4.5))

    # 散点（抖动）
    for t in turns:
        jitter = np.random.normal(0, 0.08, len(turn_scores[t]))
        ax.scatter([t + j for j in jitter], turn_scores[t],
                   alpha=0.25, s=18, color="#3498DB", zorder=2)

    # 均值折线 + 误差带
    ax.plot(turns, means, "o-", color="#E74C3C", linewidth=2,
            markersize=6, zorder=4, label="均值")
    ax.fill_between(turns,
                    [max(0, m - s) for m, s in zip(means, stds)],
                    [min(100, m + s) for m, s in zip(means, stds)],
                    alpha=0.15, color="#E74C3C", label="±1σ")

    # 标注样本量
    for t, m, c in zip(turns, means, counts):
        ax.annotate(f"n={c}", (t, m), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=6.5, color="#555")

    ax.axhline(80, color="#27AE60", linestyle="--", linewidth=1, alpha=0.6, label="80% 线")
    ax.axhline(60, color="#E74C3C", linestyle="--", linewidth=1, alpha=0.6, label="60% 线")
    ax.set_xlabel("对话轮次（turn_id，第几条 assistant 回复）", fontsize=10)
    ax.set_ylabel("加权得分率 (%)", fontsize=10)
    ax.set_title("各轮次得分率分布", fontsize=13, fontweight="bold")
    ax.set_ylim(0, 110)
    ax.legend(fontsize=8)
    ax.set_xticks(turns)

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def chart_dim_heatmap(results, weight_map, out_path):
    """图4：轮次 × 维度 热力图（均分）"""
    dims = [d for d in sorted(weight_map) if d in DIM_NAMES]
    turn_dim: dict[int, dict[str, list[int]]] = {}
    for r in results:
        sc = r["judge"].get("dimension_scores", {})
        if not sc:
            continue
        tid = r["turn_id"]
        turn_dim.setdefault(tid, {})
        for d in dims:
            v = get_dim_score(sc, d)
            if v >= 0:
                turn_dim[tid].setdefault(d, []).append(v)

    turns = sorted(turn_dim)
    if not turns:
        return

    mat = np.full((len(dims), len(turns)), np.nan)
    for j, t in enumerate(turns):
        for i, d in enumerate(dims):
            vals = turn_dim[t].get(d, [])
            if vals:
                mat[i, j] = np.mean(vals)

    _apply_style()
    fig, ax = plt.subplots(figsize=(max(10, len(turns) * 0.7), max(5, len(dims) * 0.55)))

    masked = np.ma.array(mat, mask=np.isnan(mat))
    im = ax.imshow(masked, aspect="auto", cmap="RdYlGn", vmin=0, vmax=2)

    ax.set_xticks(range(len(turns)))
    ax.set_xticklabels([f"T{t}" for t in turns], fontsize=8)
    ax.set_yticks(range(len(dims)))
    ax.set_yticklabels([f"{d} {DIM_NAMES.get(d,'')}" for d in dims], fontsize=8)
    ax.set_xlabel("轮次 (turn_id)", fontsize=10)
    ax.set_title("各轮次 × 各维度 均分热力图（绿=优 红=差 灰=N/A）",
                 fontsize=12, fontweight="bold")

    # 格内数值
    for i in range(len(dims)):
        for j in range(len(turns)):
            v = mat[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.1f}", ha="center", va="center",
                        fontsize=6.5, color="black" if 0.5 < v < 1.7 else "white")

    plt.colorbar(im, ax=ax, shrink=0.6, label="平均分 (0-2)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def generate_charts(results, criteria_path, charts_dir: Path) -> list[str]:
    """生成所有图表，返回文件名列表"""
    charts_dir.mkdir(parents=True, exist_ok=True)
    weight_map = load_weights(criteria_path)

    files = []
    tasks = [
        ("score_distribution.png", chart_score_distribution),
        ("dimension_stats.png",    chart_dimension_stats),
        ("score_by_turn.png",      chart_score_by_turn),
        ("dim_heatmap.png",        chart_dim_heatmap),
    ]
    for fname, fn in tasks:
        p = charts_dir / fname
        try:
            fn(results, weight_map, str(p))
            files.append(fname)
            print(f"  📈 {fname}")
        except Exception as e:
            print(f"  ⚠️  {fname} 生成失败：{e}")

    return files


# ── 宏观结论 ──────────────────────────────────────────────────────────────────

def macro_conclusion(results, weight_map, dim_stats) -> str:
    valid = [r for r in results if r["judge"].get("dimension_scores")]
    if not valid:
        return "无有效评分数据。"

    all_ws, all_wm = [], []
    for r in valid:
        ws, wm = weighted_score(r["judge"]["dimension_scores"], weight_map)
        if wm:
            all_ws.append(ws)
            all_wm.append(wm)

    total_ws  = sum(all_ws)
    total_wm  = sum(all_wm)
    mean_pct  = total_ws / total_wm * 100 if total_wm else 0
    mean_ws   = total_ws / len(all_ws) if all_ws else 0
    mean_wm   = total_wm / len(all_wm) if all_wm else 0

    if mean_pct >= 90:
        grade, grade_desc = "A（优秀）", "核心流程执行规范，整体质量优秀"
    elif mean_pct >= 75:
        grade, grade_desc = "B（良好）", "整体质量良好，存在局部可改进点"
    elif mean_pct >= 60:
        grade, grade_desc = "C（中等）", "关键维度存在系统性扣分，需重点优化"
    else:
        grade, grade_desc = "D（需改进）", "整体质量不达标，存在严重系统性问题"

    problem = [(d, s) for d, s in dim_stats.items() if s["vals"] and s["zero_cnt"] > 0]
    problem.sort(key=lambda x: x[1]["zero_cnt"], reverse=True)

    strong = [(d, s) for d, s in dim_stats.items()
              if s["vals"] and s["zero_cnt"] == 0 and s["one_cnt"] == 0]

    turn_ws = {}
    for r in valid:
        ws, wm = weighted_score(r["judge"]["dimension_scores"], weight_map)
        if wm:
            turn_ws.setdefault(r["turn_id"], []).append(ws / wm)
    worst_turn = min(turn_ws, key=lambda t: np.mean(turn_ws[t])) if turn_ws else None

    unsubst_cnt = sum(1 for r in results
                      if any(kw in r["judge"].get("overall_comment", "")
                             for kw in ["变量未替换", "未替换", "{{", "手续费计算错误", "费率错误"]))

    lines = [
        f"## 零、核心结论",
        f"",
        f"### 综合质量等级：{grade}",
        f"",
        f"> {grade_desc}。",
        f"> 共 **{len(valid)}** 条有效评估，加权总分均值 **{mean_ws:.0f} / {mean_wm:.0f}**（满分 {mean_wm:.0f} 分）。",
        f"",
        f"### 关键发现",
        f"",
    ]

    if problem:
        lines += ["**① 存在失分的维度（按0分绝对条数排）：**", ""]
        for d, s in problem:
            n = len(s["vals"])
            lines.append(
                f"- **{d} {s['name']}**（权重{s['weight']}）  "
                f"0分 **{s['zero_cnt']}** 条 / 1分 {s['one_cnt']} 条 / 满分 {s['full_cnt']} 条"
                f"（适用 {n} 条）  →  均分 **{s['mean']:.2f}**/2"
            )
        lines.append("")

    if strong:
        strong_str = "、".join(f"{d} {s['name']}" for d, s in strong[:5])
        lines += [f"**② 表现稳定的维度（全部满分）：** {strong_str}", ""]

    if worst_turn is not None:
        wt_mean = np.mean(turn_ws[worst_turn])
        turn_label = {0: "开场白", 1: "分期介绍", 2: "挽留"}.get(worst_turn, f"turn {worst_turn}")
        if wt_mean < 0.80:
            lines += [
                f"**③ 高风险轮次：** turn={worst_turn}（{turn_label}）得分最低，"
                f"{len(turn_ws[worst_turn])} 条均分仅 {wt_mean*100:.0f}% 满分——详见各轮次统计及热力图。",
                ""
            ]

    if unsubst_cnt > 0:
        lines += [
            f"**④ 工程缺陷：** {unsubst_cnt}/{len(results)} 条检测到手续费计算错误或模板变量未替换，"
            f"属数据/代码层问题，**优先级最高**，与模型能力无关。",
            ""
        ]

    lines += ["### 改进优先级", ""]
    priority = []
    if unsubst_cnt > 0:
        priority.append(f"1. **修复手续费计算/模板变量替换**——影响 {unsubst_cnt} 条，工程 bug，立即修")
    for i, (d, s) in enumerate(problem[:3], len(priority) + 1):
        advice = {
            "D01": "排查违规话术，核查合规红线",
            "D02": "梳理 FSM 必须节点，加强流程约束",
            "D06": "校验知识库费率/期数数据，修复计算逻辑",
            "D03": "优化任务推进策略", "D04": "优化意图识别与引导",
        }.get(d, f"针对性优化 {s['name']} 话术")
        priority.append(f"{i}. **{d} {s['name']}**（{s['zero_cnt']} 条0分）——{advice}")
    lines += priority

    return "\n".join(lines)


# ── 分析报告 ──────────────────────────────────────────────────────────────────

def build_report(results, criteria_path, backend, mode, input_path, chart_files=None) -> str:
    weight_map = load_weights(criteria_path)
    criteria_name = Path(criteria_path).stem
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    scored = []
    for r in results:
        scores = r["judge"].get("dimension_scores", {})
        ws, wm = weighted_score(scores, weight_map) if scores else (0.0, 0.0)
        scored.append({**r, "_ws": ws, "_wm": wm})

    valid  = [s for s in scored if s["_wm"] > 0]
    n_total = len(results)
    n_valid = len(valid)

    # 维度统计
    dim_stats = {}
    for dim in sorted(weight_map):
        vals, na_cnt = [], 0
        for r in results:
            sc = r["judge"].get("dimension_scores", {})
            v = get_dim_score(sc, dim)
            if v == -2:
                continue
            if v == -1:
                na_cnt += 1
            else:
                vals.append(v)
        applicable = len(vals) + na_cnt
        dim_stats[dim] = {
            "name": DIM_NAMES.get(dim, dim), "weight": weight_map[dim],
            "vals": vals, "na_cnt": na_cnt, "applicable": applicable,
            "mean": np.mean(vals) if vals else None,
            "zero_cnt": vals.count(0), "one_cnt": vals.count(1), "full_cnt": vals.count(2),
        }

    lines = []

    # ── 封面 ──
    lines += [
        f"# LLM Judge 评估报告",
        f"",
        f"| 项目 | 内容 |",
        f"|------|------|",
        f"| 生成时间 | {now} |",
        f"| 评估准则 | {criteria_name} |",
        f"| 后端 | {backend or '(config.yaml)'} |",
        f"| 评估模式 | {mode}（{'每对话末轮' if mode=='last' else '全部轮次'}）|",
        f"| 数据文件 | {Path(input_path).name} |",
        f"| 评估单元数 | {n_total} 条 |",
        f"",
        f"---",
        f"",
    ]

    # ── 零、核心结论 ──
    lines.append(macro_conclusion(results, weight_map, dim_stats))
    lines += ["", "---", ""]

    # ── 一、加权总分汇总 ──
    all_ws_list = [s["_ws"] for s in valid]
    all_wm_list = [s["_wm"] for s in valid]
    agg_mean_ws = sum(all_ws_list) / len(all_ws_list) if all_ws_list else 0
    agg_mean_wm = all_wm_list[0] if all_wm_list else 0   # 同一 criteria 每条满分相同
    lines += [
        f"## 一、加权总分汇总",
        f"",
        f"> 加权总分 = Σ(各维度得分 × 权重)，满分 = Σ(2 × 权重（适用维度））。每条满分可因 N/A 维度不同而略有差异。",
        f"> 支撑图表：`score_distribution.png`",
        f"",
        f"| 指标 | 数值 |",
        f"|------|------|",
        f"| 评估条数 | {n_valid} |",
        f"| 单条加权总分（均值） | {agg_mean_ws:.1f} 分 |",
        f"| 单条满分（均值） | {agg_mean_wm:.1f} 分 |",
        f"| 最高单条得分 | {max(all_ws_list):.0f} 分 |",
        f"| 最低单条得分 | {min(all_ws_list):.0f} 分 |",
        f"",
        f"---",
        f"",
    ]

    # ── 二、各维度统计 ──
    lines += [
        f"## 二、各维度统计",
        f"",
        f"> 支撑图表：`dimension_stats.png`",
        f"",
        f"| 维度 | 名称 | 权重 | 均分(/2) | 满分(2)条数 | 1分条数 | 0分条数 | N/A条数 | 适用总数 |",
        f"|------|------|------|----------|-------------|---------|---------|---------|---------|",
    ]
    for dim, s in sorted(dim_stats.items()):
        vals = s["vals"]
        if not vals and s["na_cnt"] == 0:
            lines.append(f"| {dim} | {s['name']} | {s['weight']} | — | — | — | — | — | 0 |")
            continue
        mean_str = f"{s['mean']:.2f}" if s["mean"] is not None else "—"
        lines.append(
            f"| {dim} | {s['name']} | {s['weight']} "
            f"| {mean_str} "
            f"| {s['full_cnt']} "
            f"| {s['one_cnt']} "
            f"| **{s['zero_cnt']}** "
            f"| {s['na_cnt']} "
            f"| {s['applicable']} |"
        )
    lines += ["", "---", ""]

    # ── 三、问题维度诊断 ──
    problem_dims = [(d, s) for d, s in dim_stats.items() if s["vals"] and s["zero_cnt"] > 0]
    problem_dims.sort(key=lambda x: x[1]["zero_cnt"], reverse=True)
    strong_dims  = [(d, s) for d, s in dim_stats.items()
                    if s["vals"] and s["zero_cnt"] == 0 and s["one_cnt"] == 0]

    lines += [
        f"## 三、问题维度诊断",
        f"",
        f"> 支撑图表：`dim_heatmap.png`（可见失分集中在哪些轮次）",
        f"",
    ]
    if problem_dims:
        for d, s in problem_dims:
            n = len(s["vals"])
            advice = {
                "D01": "排查违规话术，核查合规红线",
                "D02": "梳理 FSM 必须节点，加强流程约束",
                "D06": "校验知识库费率/期数数据，修复计算逻辑",
                "D03": "优化任务推进策略",
                "D04": "优化意图识别与引导",
                "D09": "加强营销推进话术与节点设计",
            }.get(d, f"针对性优化 {s['name']} 话术")
            lines += [
                f"### {d} {s['name']}（权重 {s['weight']}）",
                f"",
                f"- 0分 **{s['zero_cnt']}** 条 / 1分 {s['one_cnt']} 条 / 满分 {s['full_cnt']} 条（适用 {n} 条）",
                f"- 均分 **{s['mean']:.2f}** / 2",
                f"- 改进方向：{advice}",
                f"",
            ]
    else:
        lines += ["所有适用维度均未出现 0 分。", ""]

    if strong_dims:
        strong_str = "、".join(f"{d} {s['name']}" for d, s in strong_dims)
        lines += [f"**稳定维度（全部满分）：** {strong_str}", ""]

    lines += ["---", ""]

    # ── 四、各轮次表现 ──
    turn_stats = {}
    for r in scored:
        tid = r["turn_id"]
        turn_stats.setdefault(tid, {"ws": [], "wm": [], "cnt": 0})
        turn_stats[tid]["cnt"] += 1
        if r["_wm"]:
            turn_stats[tid]["ws"].append(r["_ws"])
            turn_stats[tid]["wm"].append(r["_wm"])

    # 计算每轮每维度均分，找主要失分维度
    turn_dim_scores = {}
    for r in results:
        tid = r["turn_id"]
        sc = r["judge"].get("dimension_scores", {})
        if not sc:
            continue
        turn_dim_scores.setdefault(tid, {})
        for dim in weight_map:
            v = get_dim_score(sc, dim)
            if v >= 0:
                turn_dim_scores[tid].setdefault(dim, []).append(v)

    lines += [
        f"## 四、各轮次表现",
        f"",
        f"> 支撑图表：`score_by_turn.png` / `dim_heatmap.png`",
        f"",
        f"| 轮次 | 样本数 | 加权总分均值 | 满分 | 主要失分维度 |",
        f"|------|--------|-------------|------|-------------|",
    ]
    for t in sorted(turn_stats):
        s = turn_stats[t]
        ws_list, wm_list = s["ws"], s["wm"]
        t_mean_ws = np.mean(ws_list) if ws_list else 0
        t_mean_wm = np.mean(wm_list) if wm_list else 0
        bad = []
        if t in turn_dim_scores:
            for dim, vals in turn_dim_scores[t].items():
                if vals.count(0) > 0:
                    bad.append((dim, np.mean(vals)))
            bad.sort(key=lambda x: x[1])
        bad_str = "、".join(f"{d}({DIM_NAMES.get(d,d)[:4]})" for d, _ in bad[:3]) if bad else "—"
        lines.append(f"| {t} | {s['cnt']} | {t_mean_ws:.1f} | {t_mean_wm:.0f} | {bad_str} |")

    lines += [
        "",
        "---",
        "",
    ]

    # ── 五、图表 ──
    if chart_files:
        lines += [f"## 五、图表", f""]
        chart_labels = {
            "score_distribution.png": "得分分布直方图（红<60% / 橙60-80% / 绿≥80%）",
            "dimension_stats.png":    "各维度均分 vs 0分条数双轴柱状图",
            "score_by_turn.png":      "各轮次得分折线 + 散点（含±1σ误差带）",
            "dim_heatmap.png":        "轮次 × 维度均分热力图（绿=优 红=差）",
        }
        for fname in chart_files:
            label = chart_labels.get(fname, fname)
            lines += [f"**{label}**", f"", f"![]({fname})", ""]
        lines += ["---", ""]

    lines += [f"*报告由 LLM Judge v2.1 自动生成 · {now}*", ""]
    return "\n".join(lines)


# ── 桌面路径 ──────────────────────────────────────────────────────────────────

def desktop_path() -> Path | None:
    for c in [Path.home()/"Desktop", Path.home()/"桌面", Path("/root/Desktop")]:
        if c.exists():
            return c
    return None


# ── 主流程 ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",    required=True)
    parser.add_argument("--criteria", required=True)
    parser.add_argument("--mode",     default="last", choices=["last", "all"])
    parser.add_argument("--backend",  default="")
    parser.add_argument("--workers",  type=int, default=3)
    parser.add_argument("--output",   default="")
    parser.add_argument("--csv",      default="")
    parser.add_argument("--report",   default="")
    parser.add_argument("--charts",   default="")
    parser.add_argument("--desktop",  action="store_true")
    parser.add_argument("--config",   default=str(Path(__file__).parent / "config.yaml"))
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    convs = [json.loads(l) for l in input_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    units: list[dict] = []
    for idx, conv in enumerate(convs):
        units.extend(extract_eval_units(conv, args.mode, idx))

    stem = input_path.stem
    out_dir = input_path.parent
    output_path = Path(args.output)  if args.output  else out_dir / f"{stem}_{args.mode}_results.jsonl"
    csv_path    = Path(args.csv)     if args.csv     else out_dir / f"{stem}_{args.mode}_results.csv"
    report_path = Path(args.report)  if args.report  else out_dir / f"{stem}_{args.mode}_report.md"
    charts_dir  = Path(args.charts)  if args.charts  else out_dir / f"{stem}_{args.mode}_charts"

    print(f"▶ {len(convs)} 个对话 → {len(units)} 条评估单元"
          f"（mode={args.mode}，并发={args.workers}，后端={args.backend or '(config.yaml)'})\n")

    weight_map = load_weights(args.criteria)
    results = [None] * len(units)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(call_judge, u, args.criteria, args.config, args.backend): i
                   for i, u in enumerate(units)}
        for fut in as_completed(futures):
            i   = futures[fut]
            res = fut.result()
            results[i] = res
            scores = res["judge"].get("dimension_scores", {})
            ws, wm = weighted_score(scores, weight_map) if scores else (0.0, 0.0)
            pct    = f"{ws/wm*100:.1f}%" if wm else "N/A"
            comment = res["judge"].get("overall_comment", res["judge"].get("error", ""))[:50]
            print(f"  [{i+1:02d}] conv={res['conv_id']} turn={res['turn_id']}"
                  f"  {ws:.0f}/{wm:.0f}({pct})  {comment}")

    # 保存 jsonl
    with open(output_path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\n✅ 结果写入：{output_path}")

    # 保存 CSV
    export_csv(results, args.criteria, str(csv_path))

    # 生成图表
    print(f"📊 生成图表：{charts_dir}/")
    chart_files = generate_charts(results, args.criteria, charts_dir)

    # 生成报告
    report_md = build_report(results, args.criteria, args.backend, args.mode,
                             str(input_path), chart_files)
    report_path.write_text(report_md, encoding="utf-8")
    print(f"📄 报告写入：{report_path}")

    # 汇总行
    valid = [r for r in results if r["judge"].get("dimension_scores")]
    if valid:
        all_ws = sum(weighted_score(r["judge"]["dimension_scores"], weight_map)[0] for r in valid)
        all_wm = sum(weighted_score(r["judge"]["dimension_scores"], weight_map)[1] for r in valid)
        n = len(valid)
        print(f"📈 平均加权得分：{all_ws/n:.1f}/{all_wm/n:.0f}  ({all_ws/all_wm*100:.1f}%)")

    # 桌面复制
    if args.desktop:
        desk = desktop_path()
        if desk:
            for p in [output_path, csv_path, report_path]:
                shutil.copy2(p, desk / p.name)
            shutil.copytree(charts_dir, desk / charts_dir.name, dirs_exist_ok=True)
            print(f"🖥️  已复制到桌面：{desk}")
        else:
            print("⚠️  未找到桌面目录")


if __name__ == "__main__":
    main()
