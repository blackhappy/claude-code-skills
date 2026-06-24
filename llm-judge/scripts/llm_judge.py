#!/usr/bin/env python3
"""LLM Judge 请求脚本，支持 openai / vllm / bairong 三种后端。

用法：
    python llm_judge.py \\
        --criteria criteria/bill_installment.md \\
        --history   "[1] 用户: 你好\n[1] Assistant: 您好..." \\
        --response  "我理解，分期不是说..." \\
        [--business_prompt "..."] \\
        [--product_info "..."] \\
        [--compliance_rules "..."] \\
        [--config config.yaml] \\
        [--backend vllm]          # 覆盖 config.yaml 中的 backend
"""
import argparse
import asyncio
import json
import sys
import uuid
from pathlib import Path

import yaml


# ─── 工具函数 ─────────────────────────────────────────────────────────────────

def load_config(config_path: str) -> dict:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_prompt(criteria_text: str, **kwargs) -> tuple[str, str]:
    """用实际值替换准则模板中的占位符，返回 (system_prompt, user_message)。"""
    defaults = {
        "scene_type": "",
        "business_goal": "",
        "business_prompt": "（未提供）",
        "product_info": "（未提供，请根据业务 Prompt 推断）",
        "compliance_rules": "（未提供，请根据行业监管常识判断）",
        "history_context": "（无历史上下文）",
        "target_response": "",
    }
    defaults.update({k: v for k, v in kwargs.items() if v})
    filled = criteria_text
    for key, val in defaults.items():
        filled = filled.replace("{" + key + "}", val)

    system = (
        "你是智能外呼对话质量评审专家（LLM-Judge），"
        "对 Assistant 的回复进行逐维度质量评分，"
        "直接输出合法 JSON，禁止任何其他内容。"
    )
    return system, filled


# ─── OpenAI / vLLM 后端（同一套接口）────────────────────────────────────────

def call_openai(cfg: dict, system: str, user: str) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        print("❌ 缺少依赖：pip install openai", file=sys.stderr)
        sys.exit(1)

    client = OpenAI(base_url=cfg["base_url"], api_key=cfg["api_key"])
    resp = client.chat.completions.create(
        model=cfg["model"],
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=cfg.get("temperature", 0.0),
        max_tokens=cfg.get("max_tokens", 1024),
    )
    return resp.choices[0].message.content or ""


# ─── 百融 WebSocket 后端 ──────────────────────────────────────────────────────

async def _call_bairong_async(cfg: dict, system: str, user: str) -> str:
    try:
        import websockets
    except ImportError:
        print("❌ 缺少依赖：pip install websockets", file=sys.stderr)
        sys.exit(1)

    # tip_message_extra 临时覆盖机器人角色设定，question 为用户输入
    # 比 message_params 更稳定，不会触发底层模型"系统繁忙"
    payload = {
        "cybertron-robot-key":   cfg["robot_key"],
        "cybertron-robot-token": cfg["robot_token"],
        "username":              cfg["username"],
        "segment_code":          str(uuid.uuid4()),  # 每次独立会话
        "question":              user,
        "tip_message_extra":     system,             # 临时覆盖 system prompt
        "model_params": {
            "temperature": cfg.get("temperature", 0.1),
            "max_tokens":  cfg.get("max_tokens", 1024),
        },
    }

    ws_url = cfg.get("ws_url", "wss://www.cybotstar.cn/openapi/v2/ws/dialog/")
    chunks: list[str] = []

    async with websockets.connect(ws_url, open_timeout=60) as ws:
        await ws.send(json.dumps(payload, ensure_ascii=False))
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("code", "000000") != "000000":
                raise RuntimeError(f"百融 API 错误：{msg.get('message', msg)}")

            msg_type = msg.get("type", "")
            data     = msg.get("data", "")

            if msg_type == "string":
                # data 为字符串（流式 chunk）
                chunk = data if isinstance(data, str) else ""
                if chunk:
                    chunks.append(chunk)
            elif msg_type == "json" and isinstance(data, dict):
                # data 为对象，answer 是完整回复（流结束时的汇总）
                answer = data.get("answer", "")
                if answer and not chunks:   # 仅在没有流式 chunk 时使用
                    chunks.append(answer)

            if msg.get("finish") == "y":
                break

    return "".join(chunks)


def call_bairong(cfg: dict, system: str, user: str) -> str:
    return asyncio.run(_call_bairong_async(cfg, system, user))


# ─── 结果解析 ─────────────────────────────────────────────────────────────────

def parse_result(raw: str) -> dict:
    import re
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
    return {"error": "JSON 解析失败", "raw": raw}


# ─── 入口 ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="LLM Judge")
    parser.add_argument("--criteria",          required=True, help="评估准则 .md 文件路径")
    parser.add_argument("--history",           default="",    help="历史上下文")
    parser.add_argument("--response",          required=True, help="待评估 Assistant 回复")
    parser.add_argument("--business_prompt",   default="",    help="业务 Prompt")
    parser.add_argument("--product_info",      default="",    help="产品/费率参考信息")
    parser.add_argument("--compliance_rules",  default="",    help="合规红线要求")
    parser.add_argument("--config",            default=str(Path(__file__).parent / "config.yaml"), help="配置文件路径")
    parser.add_argument("--backend",           default="",    help="覆盖 config.yaml 中的 backend")
    args = parser.parse_args()

    # 加载配置
    cfg_all = load_config(args.config)
    backend = args.backend or cfg_all.get("backend", "vllm")
    if backend not in cfg_all:
        print(f"❌ config.yaml 中未找到 [{backend}] 配置节", file=sys.stderr)
        sys.exit(1)
    cfg = cfg_all[backend]

    # 读取准则文件
    criteria_text = Path(args.criteria).read_text(encoding="utf-8")

    # 构建 prompt
    system, user = build_prompt(
        criteria_text,
        history_context=args.history,
        target_response=args.response,
        business_prompt=args.business_prompt,
        product_info=args.product_info,
        compliance_rules=args.compliance_rules,
    )

    # 调用 LLM
    print(f"▶ 使用后端：{backend}  模型：{cfg.get('model', 'N/A')}", file=sys.stderr)
    if backend in ("openai", "vllm"):
        raw = call_openai(cfg, system, user)
    elif backend == "bairong":
        raw = call_bairong(cfg, system, user)
    else:
        print(f"❌ 未知后端：{backend}", file=sys.stderr)
        sys.exit(1)

    # 解析并输出
    result = parse_result(raw)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
