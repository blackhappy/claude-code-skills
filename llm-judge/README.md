# LLM Judge — 对话质量批量评估技能

A batch evaluation skill for AI dialogue quality — scoring each assistant turn against configurable multi-dimension criteria, exporting CSV results, generating analysis charts, and producing structured Markdown reports.

## Trigger

Type `/llm-judge` in Claude Code, or describe an evaluation task.

**Auto-trigger examples:**
- "帮我批量评估这批外呼对话的质量"
- "对 AI 客服对话做 LLM-as-a-Judge 评测"
- "用大模型打分评估这个对话数据集"
- "run batch evaluation on dialogue data"
- "分析哪些维度失分最多"

## What it does

Runs a multi-dimension LLM-as-a-Judge evaluation pipeline:

| Step | Action |
|------|--------|
| 1 | Load evaluation criteria (YAML/Markdown: dimensions, weights, 0/1/2 scoring rules) |
| 2 | For each dialogue, extract turns to evaluate (mode=`all` or mode=`last`) |
| 3 | Call judge LLM once per turn → structured JSON scores (0/1/2 per dimension, -1 = N/A) |
| 4 | Compute weighted scores: `加权总分 = Σ(dim_score × weight)` |
| 5 | Export CSV with context columns (user utterance, assistant reply, raw scores) |
| 6 | Generate 4 analysis charts (distribution, dimension stats, turn trends, heatmap) |
| 7 | Produce structured Markdown report with macro conclusions and improvement priorities |

**Supported backends:**

| Backend | When to use |
|---------|-------------|
| `vllm` | Local model server (OpenAI-compatible API) |
| `openai` | OpenAI API (gpt-4o, etc.) |
| `bairong` | Bairong WebSocket API |

## Output

For an input named `data.jsonl` with `--output ./out/eval`:

```
out/eval_results.jsonl       # Raw scores per turn
out/eval_results.csv         # Table with context + scores (Excel/pandas ready)
out/eval_report.md           # Structured analysis report
out/eval_charts/
    score_distribution.png   # Score histogram
    dimension_stats.png      # Dimension mean score vs. 0-count dual-axis chart
    score_by_turn.png        # Turn-level trend with ±1σ error bands
    dim_heatmap.png          # Turn × dimension heatmap (green=good, red=bad)
```

## Usage

```bash
cd .claude/skills/llm-judge/scripts

python run_batch.py \
  --input /path/to/dialogues.jsonl \
  --mode all \                   # all: every assistant turn | last: final turn only
  --backend vllm \               # vllm | openai | bairong
  --criteria bill_installment \  # criteria/<name>.md
  --n 10 \                       # optional: limit to first N dialogues
  --output /path/to/output/prefix
```

## Criteria format

Evaluation criteria live in `criteria/<name>.md`. Each dimension needs:
- A unique ID (D01–D12)
- A name and weight
- Applicability condition (all turns vs. specific scenes)
- Scoring rubric: 2 = excellent, 1 = partial, 0 = fail, -1 = N/A

## Requirements

- Python 3.10+
- `pip install openai websockets tqdm matplotlib pandas`
- A running judge model backend (vLLM, OpenAI API, or Bairong)

## Installation

Copy the `llm-judge/` directory into your project's `.claude/skills/` folder:

```
your-project/
└── .claude/
    └── skills/
        └── llm-judge/
            ├── SKILL.md
            ├── criteria/
            └── scripts/
```

Edit `scripts/config.yaml` to set your backend credentials.

## Example

See [`examples/example_bill_installment.md`](./examples/example_bill_installment.md) — a real evaluation of a bank credit card installment outbound-call AI robot:
- 5 dialogues → 46 evaluation units
- Key finding: turn=1 (installment intro) scored only 27% due to unresolved template variables
- Top problem dimensions: D06 (product accuracy), D02 (SOP adherence), D01 (compliance)
