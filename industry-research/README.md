# Industry Research — 横纵分析深度调研技能

A deep research skill for products, companies, technologies, and people — using the Horizontal-Vertical Analysis Method (横纵分析法).

## Trigger

Type `/industry-research` in Claude Code, or just ask a research question.

**Auto-trigger examples:**
- "帮我深度调研 Cursor 这个产品"
- "对比分析 Notion vs Obsidian vs Roam"
- "AI 编程助手市场现状分析"
- "research the history and competitive landscape of OpenAI"
- "帮我做竞品分析"

## What it does

Produces structured research reports in two modes:

| Mode | Length | Use case |
|------|--------|----------|
| Quick | 1,500–2,500 words | Orientation, "what is X", time-limited |
| Deep | 12,000–25,000 words | Investment decisions, competitive strategy, full analysis |

**Report structure (Deep Mode):**
1. **Executive Summary** — synthesis-first, standalone
2. **Vertical Analysis** — full history as narrative prose (origin → evolution → turning points)
3. **Horizontal Analysis** — competitive landscape, real user sentiment, positioning
4. **Synthesis** — where history meets competition; non-obvious observations only

**Also supports:**
- Multi-subject parallel research (2–5 subjects with side-by-side comparison)
- Single subject, market/trend, or person research
- Chinese or English output (matches input language)

## Requirements

- Claude Code with **web search** enabled (required for pre-research step)

## Installation

Copy the `industry-research/` directory into your project's `.claude/skills/` folder:

```
your-project/
└── .claude/
    └── skills/
        └── industry-research/
            └── SKILL.md
```

## Example

See [`examples/example_cursor.md`](./examples/example_cursor.md) — a deep multi-subject comparison report on Cursor vs GitHub Copilot:
- 4-question calibration → 18 web search queries → full vertical histories → 20-row comparison table → synthesis with team recommendations
