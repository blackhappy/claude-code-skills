---
name: llm-judge
description: 智能外呼对话质量评审技能。支持多场景可插拔准则库，通过外部 LLM API（vLLM / OpenAI ）执行评分，输出结构化 JSON、可读摘要及分析报告。
license: MIT
compatibility: Requires Python 3.10+, packages openai/pyyaml/websockets/matplotlib/pandas. Requires a judge LLM backend (local vLLM, OpenAI API, or Bairong WebSocket). Works with Claude Code and other Agent Skills compatible clients.
allowed-tools: Bash Read
metadata:
  author: blackhappy
  version: "1.0.0"
---

# LLM Judge — 智能外呼对话质量评审

## 调用格式

```
/llm-judge [criteria] [--input data.jsonl] [--backend vllm|openai|bairong]
           [--mode last|all] [--output path] [--report path] [--desktop] [--self]
```

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `criteria` | 准则名称或路径 | `bill_installment` |
| `--input` | 输入数据路径（统一 messages 格式 .jsonl）| 交互式输入 |
| `--backend` | LLM 后端，临时覆盖 config.yaml | config.yaml 中配置 |
| `--mode` | `last`=每对话只评最后一轮，`all`=评每一轮 | **必填，无默认值** |
| `--output` | 结果 jsonl 保存路径 | 自动命名（同目录）|
| `--report` | 分析报告 .md 保存路径 | 自动命名（同目录）|
| `--desktop` | 同时复制结果和报告到桌面 | 不复制 |
| `--self` | 跳过外部 API，由当前 Claude 直接评分 | 调外部 API |

**示例：**
```
/llm-judge
/llm-judge bill_installment --input judge_input.jsonl --backend bairong --desktop
/llm-judge bill_installment --input data.jsonl --mode all --output /tmp/results.jsonl
/llm-judge debt_collection --input data.jsonl --backend vllm --report report.md
/llm-judge --self
```

---

## 执行步骤

用户输入参数：$ARGUMENTS

### Step 1 — 解析参数（支持自然语言）

从 `$ARGUMENTS` 中智能提取，支持正式参数和自然语言两种写法：

**正式写法：**
```
/llm-judge bill_installment --input /path/to/data.jsonl --backend bairong --desktop
```

**自然语言写法（等价）：**
```
/llm-judge 评估 /path/to/data.jsonl 这个数据
/llm-judge 用 bairong 跑一下 /path/to/data.jsonl
/llm-judge 帮我评估这个文件 /path/to/judge_input.jsonl，结果保存到桌面
```

提取规则：
- **输入文件**：`$ARGUMENTS` 中任何看起来像文件路径的字符串（含 `/`、以 `.jsonl`/`.json` 结尾），识别为 `--input`
- **准则**：若提到准则名称（如 `bill_installment`、`debt_collection`）或场景关键词，识别为 `criteria`；否则默认 `bill_installment`
- **后端**：若提到 `bairong`/`百融`/`openai`/`vllm`，识别为 `--backend`
- **模式**：`all`/`每一轮`/`全部轮次` → `mode=all`；`last`/`最后一轮`/`末轮` → `mode=last`；**若未提及，必须询问用户再继续**
- **输出路径**：`--output` 或"保存到 X"中的路径
- **桌面**：提到"桌面"/"desktop" → `--desktop`
- **自评**：提到"自己评"/"self"/"不调接口" → `--self`

解析完成后，简要告知用户识别到的参数，再继续执行。

### Step 2 — 加载准则文件

```bash
ls .claude/skills/llm-judge/criteria/
# 目标文件：.claude/skills/llm-judge/criteria/{criteria}.md
```

若找不到，列出所有可用准则并提示用户选择后终止。

### Step 3 — 显示当前后端配置

```bash
cat .claude/skills/llm-judge/scripts/config.yaml
```

输出当前生效 backend 及关键配置（base_url / model / ws_url），让用户确认。

---

## 路径 A：批量评估（有 `--input`）

直接运行批量脚本：

```bash
python3 .claude/skills/llm-judge/scripts/run_batch.py \
  --input    {input_path} \
  --criteria .claude/skills/llm-judge/criteria/{criteria}.md \
  --config   .claude/skills/llm-judge/scripts/config.yaml \
  --mode     {mode} \
  --backend  {backend} \
  --workers  3 \
  {--desktop 若指定}
```

脚本自动完成：
1. **评估** — 逐对话调用 llm_judge.py，并发执行
2. **保存结果 JSONL** — 输出 `{stem}_{mode}_results.jsonl`（每条评估单元一行）
3. **保存结果 CSV** — 输出 `{stem}_{mode}_results.csv`（含上下文、各维度分、得分率、评语）
4. **生成图表** — 输出 `{stem}_{mode}_charts/` 目录，含4张 PNG 图表
5. **生成报告** — 输出 `{stem}_{mode}_report.md`（含宏观结论、汇总统计、逐条评分、维度/轮次分析）
6. **复制到桌面** — 若指定 `--desktop`，所有文件同时复制到 `~/Desktop`

评估完成后，展示报告的汇总部分给用户。

---

## 路径 B：交互式单条评估（无 `--input`）

### Step 4 — 收集对话数据

提示用户输入（回车跳过可选项）：
```
① 历史上下文（[轮次] 角色: 内容，可多行；回车=无历史）：
② 待评估的 Assistant 回复【必填】：
③ 业务 Prompt（可选）：
④ 产品/费率参考信息（可选）：
⑤ 合规红线要求（可选）：
```

### Step 5A — 调用外部 LLM API 评估（默认）

若未指定 `--self`，运行：

```bash
python3 .claude/skills/llm-judge/scripts/llm_judge.py \
  --criteria .claude/skills/llm-judge/criteria/{criteria}.md \
  --history  "{history}" \
  --response "{response}" \
  --business_prompt   "{business_prompt}" \
  --product_info      "{product_info}" \
  --compliance_rules  "{compliance_rules}" \
  --config   .claude/skills/llm-judge/scripts/config.yaml \
  {--backend {backend} 若指定}
```

若脚本报错（API 不可用），自动降级到 Step 5B 并提示用户。

### Step 5B — 当前 Claude 直接评分（`--self` 或降级）

读取准则文件内容，由当前 Claude 按准则评分，输出符合准则格式的 JSON。

### Step 6 — 展示结果

```
════════════════ LLM Judge 评分结果 ════════════════
准则：{criteria}   后端：{backend}   模型：{model}

维度得分（权重越高越重要）：
  D01 合规风险控制  [权重20]  ██ 2/2  ✅
  D02 流程/SOP遵循  [权重12]  █░ 1/2  ⚠️
  D03 任务目标达成  [权重12]  ██ 2/2  ✅
  D04 用户意图识别  [权重12]  ██ 2/2  ✅
  D05 关键信息提取  [权重 6]  -- N/A
  D06 产品准确性    [权重10]  ██ 2/2  ✅
  D07 异议处理      [权重 8]  ██ 2/2  ✅
  D08 拒绝挽留      [权重 6]  -- N/A
  D09 营销推进      [权重 5]  ██ 2/2  ✅
  D10 上下文一致性  [权重 4]  ██ 2/2  ✅
  D11 回复相关性    [权重 3]  ██ 2/2  ✅
  D12 自然度        [权重 2]  ██ 2/2  ✅

加权总分：{weighted} / {max}  ({pct}%)

总体评语：{overall_comment}
════════════════════════════════════════════════════
```

得分图例：`██`=2分  `█░`=1分  `░░`=0分  `--`=N/A

---

## 输入数据格式（统一 messages 格式）

每行一个完整对话，标准 OpenAI messages 结构：

```json
{
  "messages": [
    {"role": "system",    "content": "业务Prompt（可选）"},
    {"role": "user",      "content": "你好"},
    {"role": "assistant", "content": "predicted_turn_1"},
    {"role": "user",      "content": "是的"},
    {"role": "assistant", "content": "predicted_turn_2"}
  ]
}
```

- `assistant` 的 content = 待评估的模型回复
- `system` 为业务 Prompt（可选，无则评估时 business_prompt 为空）
- 可附加可选字段 `references`（参考回复列表）和 `metadata`（每轮指标）

**mode=last**：每个对话只评最后一条 assistant 回复  
**mode=all**：每条 assistant 回复独立评估，history 自动截取到该轮之前

---

## 输出文件

### results.jsonl（逐条评分）
每条评估单元一行：
```json
{
  "conv_id": 0,
  "turn_id": 6,
  "predicted": "待评估回复内容",
  "reference": "参考回复（若有）",
  "metadata": {},
  "judge": {
    "dimension_scores": {
      "D01_compliance": 2,
      "D02_sop_adherence": 2,
      "D03_task_achievement": 2,
      "D04_intent_recognition": 2,
      "D05_info_extraction": -1,
      "D06_product_accuracy": 2,
      "D07_objection_handling": -1,
      "D08_retention": -1,
      "D09_sales_advancement": -1,
      "D10_context_consistency": 2,
      "D11_response_relevance": 2,
      "D12_naturalness": 2
    },
    "overall_comment": "整体质量优秀，流程合规，无明显问题。"
  }
}
```

### results.csv（逐条 CSV）
每条评估单元一行，列包含：
- `对话ID`, `轮次`, `历史轮数`, `用户最后一句（截断200字）`, `Assistant回复（截断300字）`
- `D01_合规风险控制` … `D12_自然度`（各维度原始分：0/1/2/-1=N/A）
- `加权得分`, `满分`, `得分率%`, `总体评语`

### charts/（图表目录）
| 文件 | 内容 |
|------|------|
| `score_distribution.png` | 加权得分率分布直方图（红<60 / 橙60-80 / 绿≥80）|
| `dimension_stats.png` | 各维度均分 vs 0分率双轴柱状图 |
| `score_by_turn.png` | 按轮次得分率折线 + 散点图（含误差带）|
| `dim_heatmap.png` | 轮次 × 维度均分热力图 |

### report.md（分析报告）
Markdown 格式，包含：
0. **宏观结论** — 综合质量等级（A/B/C/D）、核心发现、优先改进方向
1. **数据汇总** — 均分、中位数、标准差、满分率、不及格率、区间分布
2. **逐条评分** — 每条评估单元的各维度得分表
3. **各维度统计** — 均分、满分率、0分率、N/A率
4. **按轮次统计** — 各轮均分率和不及格率
5. **图表索引** — 链接到 charts/ 目录下的图表
6. **问题分析** — 有扣分的维度、表现稳定的维度

---

## 准则库管理

准则文件放在：
```
.claude/skills/llm-judge/criteria/   ← 技能自带（随技能导入）
```

**已有准则：**
- `bill_installment` — 信用卡账单分期外呼（D01-D12，12 维度）

**新增准则：** 在 `.claude/skills/llm-judge/criteria/` 新建 `<name>.md`，格式参考 `bill_installment.md`。

---

## 后端配置

编辑 `.claude/skills/llm-judge/scripts/config.yaml`：

```yaml
backend: bairong   # 当前使用

openai:
  base_url: https://api.openai.com/v1
  api_key: sk-xxx
  model: gpt-4o
  temperature: 0.0
  max_tokens: 1024

vllm:
  base_url: http://localhost:8000/v1
  api_key: EMPTY
  model: qwen3-32b
  temperature: 0.0
  max_tokens: 1024

bairong:
  ws_url: wss://www.cybotstar.cn/openapi/v2/ws/dialog/
  robot_key: YOUR_KEY
  robot_token: YOUR_TOKEN
  username: YOUR_USERNAME
  temperature: 0.1
  max_tokens: 1024
```

| backend | 协议 | 适用场景 |
|---------|------|---------|
| `vllm` | HTTP OpenAI 兼容 | 本地部署的 vLLM 服务 |
| `openai` | HTTP OpenAI 官方 | GPT-4o 等 OpenAI 模型 |
| `bairong` | WebSocket（百融赛博坦）| 企业内部百融 LLM |

依赖：`pip install openai pyyaml websockets`
