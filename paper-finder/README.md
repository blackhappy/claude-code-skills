# Paper Finder — 学术论文精准检索技能

A skill for finding high-quality academic papers — starting from plain-language problem descriptions, translating them into academic search queries, and returning curated recommendations with research insights.

## Trigger

Type `/paper-finder` in Claude Code, or describe a research problem.

**Auto-trigger examples:**
- "帮我找关于 RLHF 的论文"
- "学术界怎么解决对话系统中的幻觉问题"
- "我想做文献综述：LLM 对齐方向"
- "find papers on reward modeling for LLM fine-tuning"
- "这个工程问题有没有对应的学术研究"

## What it does

Runs a 5-step structured literature search:

| Step | Action |
|------|--------|
| 0 | Two-round interview — understand the problem before searching |
| 1 | Translate plain language → academic terminology + search keywords |
| 2 | Generate ready-to-copy search queries for Scholar / Semantic Scholar / arXiv / Papers With Code |
| 3 | Live web search → curated paper recommendations (top venues: NeurIPS / ICML / ICLR / ACL / CVPR etc.) |
| 4 | Cross-paper innovation combinations + research gap analysis |
| 5 | Reading roadmap — what to read first, precision vs. skim, 1/3/6-month plan |

**Each paper includes:**
- Plain-language summary of what it actually solves
- Specific relevance to your problem
- Known limitations (your opportunity space)
- Search string / arXiv ID

## Requirements

- Claude Code with **web search** enabled (required for Step 3 live search)

## Installation

Copy the `paper-finder/` directory into your project's `.claude/skills/` folder:

```
your-project/
└── .claude/
    └── skills/
        └── paper-finder/
            └── SKILL.md
```

## Example

See [`examples/example_rlhf_reward.md`](./examples/example_rlhf_reward.md) — finding papers for a reward model generalization problem:
- Problem: reward model for customer service bot trained on sparse binary preference labels, poor OOD generalization
- Output: 6 curated papers (NeurIPS/ICML/ICLR/EMNLP), 3 innovation combinations, 3 research gaps, 1/3/6-month reading plan
