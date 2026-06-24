# Claude Code Skills

A collection of Claude Code skills (`.claude/skills/`) for AI engineering, research, and learning workflows.

## What are Claude Code Skills?

Skills are Markdown-defined behaviors stored in `.claude/skills/<skill-name>/SKILL.md`. They are triggered by typing `/skill-name` in Claude Code chat, or auto-triggered when Claude detects a matching intent from your message.

No plugins, no APIs, no configuration needed — just copy the folder into your project.

## Skills

| Skill | Trigger | Description |
|-------|---------|-------------|
| [ai-algorithm-tutor](./ai-algorithm-tutor/) | `/ai-algorithm-tutor` | Socratic 8-phase deep learning curriculum for any AI/ML algorithm |
| [paper-finder](./paper-finder/) | `/paper-finder` | Translate plain-language problems into academic search queries; curate top-venue papers with innovation insights |
| [industry-research](./industry-research/) | `/industry-research` | Deep research reports using the Horizontal-Vertical Analysis Method (横纵分析法) |
| [llm-judge](./llm-judge/) | `/llm-judge` | LLM-as-a-Judge batch evaluation for AI dialogue quality with CSV export, charts, and analysis reports |

## Installation

### Option A: Use a single skill

Copy one skill directory into your project:

```bash
cp -r ai-algorithm-tutor /your-project/.claude/skills/
```

### Option B: Use all skills

```bash
cp -r .claude /your-project/
```

Then in Claude Code, type `/skill-name` to trigger any skill.

## Skill Format

Each skill follows this structure:

```
.claude/skills/<skill-name>/
├── SKILL.md          # Required — skill definition with frontmatter
├── README.md         # Optional — human-readable docs
└── scripts/          # Optional — supporting scripts (for llm-judge)
```

`SKILL.md` frontmatter:

```yaml
---
name: skill-name
description: >
  One or more sentences describing when to auto-trigger this skill.
  The more specific, the better the auto-detection.
---
```

## Requirements

| Skill | Requires web search | Requires external API |
|-------|--------------------|-----------------------|
| ai-algorithm-tutor | No | No |
| paper-finder | Yes | No |
| industry-research | Yes | No |
| llm-judge | No | Yes (vLLM / OpenAI / Bairong) |

## Contributing

PRs welcome. To add a new skill:
1. Create `.claude/skills/<your-skill>/SKILL.md`
2. Add a `README.md` with trigger examples and what it does
3. Update this table

## License

MIT
