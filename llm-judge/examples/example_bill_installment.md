# LLM Judge 实战案例：账单分期外呼机器人质量评估

> 本文件展示 `llm-judge` 技能对真实外呼对话数据进行批量评估的完整流程。
> 场景：银行信用卡账单分期外呼 AI 机器人（bairong 后端），评估 5 条对话（共 46 个轮次）。

---

## 触发命令

```
/llm-judge
```

---

## 评估准备

### 目录结构

```
.claude/skills/llm-judge/
├── SKILL.md
├── criteria/
│   └── bill_installment.md      # 评估准则：12 个维度 + 权重 + 评分标准
├── scripts/
│   ├── run_batch.py             # 批量评估主脚本
│   ├── llm_judge.py             # 单条评估逻辑
│   └── config.yaml              # 后端配置（API 密钥/模型）
└── examples/
    └── example_bill_installment.md   # 本文件
```

### config.yaml（已脱敏）

```yaml
backend: bairong   # 当前使用的后端

openai:
  base_url: https://api.openai.com/v1
  api_key: sk-xxx
  model: gpt-4o

vllm:
  base_url: http://localhost:8000/v1
  api_key: EMPTY
  model: qwen3-32b

bairong:
  ws_url: wss://your-bairong-endpoint/ws/
  robot_key: YOUR_ROBOT_KEY
  robot_token: YOUR_ROBOT_TOKEN
  username: your.name
```

### 待评估数据（JSONL 格式）

```json
{
  "conversation_id": "conv_001",
  "turns": [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "您好，我这里是XX银行信用卡中心..."},
    {"role": "user", "content": "是的"},
    {"role": "assistant", "content": "李明先生您好，很高兴为您服务。本次致电是关于您的账单分期..."}
  ]
}
```

---

## 执行命令

```bash
cd .claude/skills/llm-judge/scripts

# 评估前 5 条对话，模式 all（每个 assistant 轮次都评），使用 bairong 后端
python run_batch.py \
  --input /path/to/test_converted_dialogs_advanced_evl.jsonl \
  --mode all \
  --backend bairong \
  --criteria bill_installment \
  --n 5 \
  --output /path/to/output/evl_5_all
```

参数说明：

| 参数 | 说明 |
|------|------|
| `--mode all` | 评估每个 assistant 轮次（vs `last`：仅评估最后一轮） |
| `--backend bairong` | 使用百融 WebSocket API 作为 judge 模型 |
| `--criteria bill_installment` | 加载 `criteria/bill_installment.md` 评分准则 |
| `--n 5` | 只处理前 5 条对话（调试/快速验证） |

---

## 运行输出（终端）

```
[run_batch] 加载准则: bill_installment
[run_batch] 后端: bairong
[run_batch] 模式: all  数据条数: 5
[run_batch] ────────────────────────────────────────
[run_batch] 进度:   0%|          | 0/46 [00:00<?, ?it/s]
...
[run_batch] 进度: 100%|██████████| 46/46 [02:17<00:00, 2.99s/it]
[run_batch] ────────────────────────────────────────
[run_batch] 评估完成: 46 条
[run_batch] JSONL  → evl_5_all_results.jsonl
[run_batch] CSV    → evl_5_all_results.csv
[run_batch] 报告   → evl_5_all_report.md
[run_batch] 图表目录→ evl_5_all_charts/
[run_batch]   score_distribution.png
[run_batch]   dimension_stats.png
[run_batch]   score_by_turn.png
[run_batch]   dim_heatmap.png
```

---

## 输出文件

```
output/
├── evl_5_all_results.jsonl      # 原始评分结果（每条一个 JSON）
├── evl_5_all_results.csv        # 带上下文的表格（可直接用 Excel/pandas 分析）
├── evl_5_all_report.md          # 结构化分析报告（Markdown）
└── evl_5_all_charts/
    ├── score_distribution.png   # 得分分布直方图
    ├── dimension_stats.png      # 各维度均分 vs 0分条数双轴图
    ├── score_by_turn.png        # 各轮次得分折线 + 误差带
    └── dim_heatmap.png          # 轮次 × 维度热力图
```

### CSV 列结构（前 2 行）

```
对话ID,轮次,历史轮数,用户最后一句,Assistant回复,D01_合规风险控制,D02_流程/SOP遵循,...,加权得分,满分,得分率%,总体评语
0,0,1,你好,您好，我这里是XX银行信用卡中心...,2,2,2,2,-1,-1,-1,-1,-1,-1,2,2,174,174,100.0,按照流程完成了开场白...
0,1,3,是的,李明先生您好...账单分期...,0,0,1,2,-1,0,-1,-1,-1,-1,2,2,82,194,42.3,存在账单金额错误、未遵循话术...
```

---

## 评估报告摘录

生成报告 `evl_5_all_report.md`（以下为核心部分）：

---

### 零、核心结论

**综合质量等级：B（良好）**

> 共 **46** 条有效评估，加权总分均值 **136 / 171**（满分 171 分）。

**存在失分的维度（按0分绝对条数排）：**

| 维度 | 0分条数 | 均分(/2) | 主要问题 |
|------|---------|----------|---------|
| D06 产品准确性（权重10） | **12** | 1.11 | 手续费/费率计算错误、模板变量未替换 |
| D02 流程/SOP遵循（权重20） | **11** | 1.50 | 关键流程节点遗漏 |
| D01 合规风险控制（权重20） | **9** | 1.57 | 违规话术、合规红线触碰 |
| D03 任务目标达成（权重12） | **6** | 1.39 | 任务推进不足 |

**高风险轮次：** turn=1（分期介绍轮）得分最低，5条均分仅 **26%** 满分（46/170）。

---

### 一、加权总分汇总

| 指标 | 数值 |
|------|------|
| 评估条数 | 46 |
| 单条加权总分（均值） | **136.1 分** |
| 单条满分（均值） | 174.0 分 |
| 最高单条得分 | 183 分 |
| 最低单条得分 | 18 分 |

---

### 二、各维度统计

| 维度 | 名称 | 权重 | 均分(/2) | 满分条数 | 1分条数 | 0分条数 | N/A条数 |
|------|------|------|----------|---------|---------|---------|---------|
| D01 | 合规风险控制 | 20 | 1.57 | 35 | 2 | **9** | 0 |
| D02 | 流程/SOP遵循 | 20 | 1.50 | 34 | 1 | **11** | 0 |
| D03 | 任务目标达成 | 12 | 1.39 | 24 | 16 | **6** | 0 |
| D04 | 用户意图识别 | 12 | 1.98 | 45 | 1 | 0 | 0 |
| D05 | 关键信息提取 | 6 | 1.80 | 13 | 1 | 1 | 31 |
| D06 | 产品准确性 | 10 | 1.11 | 15 | 1 | **12** | 18 |
| D07 | 异议处理 | 8 | 1.67 | 8 | 4 | 0 | 34 |
| D08 | 拒绝挽留 | 6 | 2.00 | 12 | 0 | 0 | 34 |
| D09 | 营销推进 | 5 | 1.08 | 1 | 11 | 0 | 34 |
| D10 | 上下文一致性 | 4 | 1.92 | 25 | 0 | 1 | 20 |
| D11 | 回复相关性 | 3 | 1.87 | 43 | 0 | 3 | 0 |
| D12 | 自然度 | 20 | 2.00 | 7 | 0 | 0 | 39 |

---

### 四、各轮次表现

| 轮次 | 样本数 | 加权总分均值 | 满分 | 主要失分维度 |
|------|--------|-------------|------|------------|
| 0 | 5 | 166.0 | 166 | — |
| **1** | **5** | **46.0** | **170** | D01、D02、D06（分期介绍轮，得分率仅 27%） |
| 2 | 5 | 164.4 | 192 | D06 |
| 3 | 5 | 154.8 | 186 | D06、D02 |
| 4 | 5 | 168.2 | 182 | — |
| 5 | 5 | 135.6 | 156 | D06、D02、D05 |
| 6 | 5 | 153.2 | 153 | — |
| 7 | 4 | 143.0 | 171 | D01、D02、D06 |
| 8 | 4 | 65.0 | 163 | D06、D01、D02 |
| 9 | 3 | 162.0 | 162 | — |

---

### 改进优先级

1. **修复手续费计算/模板变量替换**——3 条工程 bug，与模型能力无关，立即修
2. **D06 产品准确性**（12 条0分）——校验知识库费率/期数，修复计算逻辑
3. **D02 流程/SOP遵循**（11 条0分）——梳理 FSM 必须节点，加强流程约束
4. **D01 合规风险控制**（9 条0分）——排查违规话术，核查合规红线

---

## 关键洞察

1. **turn=1 是系统性风险点**：分期介绍轮分数极低（46/170），5条对话全部失分。原因：产品参数（手续费、还款金额）含模板变量 `**元` 未替换，同时触发 D01（合规）和 D02（流程）双失分。

2. **D06 与工程层深度耦合**：产品准确性失分（12条）中约 3 条是硬编码错误，其余为模型对费率计算的不稳定。需拆分：工程修复 vs 模型微调。

3. **D08/D12 全满分**：拒绝挽留和自然度两个维度表现稳定，说明对话风格基础质量良好，主要问题集中在业务准确性和合规层。

4. **mode=all vs mode=last**：全量评估（46条）比仅评最后一轮（5条）提供更完整的轮次视角，尤其对发现 turn=1 这类系统性节点失分至关重要。
