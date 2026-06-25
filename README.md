# Agent Skills

> [中文文档](./README.zh.md)

A collection of Agent Skills for AI engineering, research, and learning workflows — following the [Agent Skills open standard](https://agentskills.io).

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-1.0-blue)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](./LICENSE)

## What are Agent Skills?

[Agent Skills](https://agentskills.io) is an open standard for extending AI agent capabilities with specialized knowledge and workflows. A skill is a folder containing a `SKILL.md` file with metadata and instructions. Skills work across **35+ AI tools** — the same skill files run in Claude Code, VS Code + GitHub Copilot, Cursor, Gemini CLI, OpenAI Codex, Roo Code, and more.

## Skills

| Skill | Trigger | Description | Requires |
|-------|---------|-------------|----------|
| [ai-algorithm-tutor](./ai-algorithm-tutor/) | `/ai-algorithm-tutor` | Socratic 8-phase deep learning curriculum for any AI/ML algorithm | Nothing |
| [paper-finder](./paper-finder/) | `/paper-finder` | Translate plain-language problems into academic search queries; curate top-venue papers | Web search |
| [industry-research](./industry-research/) | `/industry-research` | Deep research reports using the Horizontal-Vertical Analysis Method (横纵分析法) | Web search |
| [llm-judge](./llm-judge/) | `/llm-judge` | LLM-as-a-Judge batch evaluation for AI dialogue quality with CSV export, charts, and reports | Python + LLM API |

## Installation

Skills work with any [Agent Skills compatible client](https://agentskills.io/clients). Copy the skill folder to the path your tool uses:

| Tool | Skills directory |
|------|-----------------|
| Claude Code | `.claude/skills/` |
| VS Code + GitHub Copilot | `.agents/skills/` |
| Cursor | `.cursor/skills/` or `.agents/skills/` |
| Gemini CLI | `.gemini/skills/` |
| OpenAI Codex | `.codex/skills/` |
| Roo Code, Goose, OpenHands, Amp, Junie… | Check [agentskills.io/clients](https://agentskills.io/clients) |

### Install a single skill

```bash
# Claude Code
cp -r ai-algorithm-tutor /your-project/.claude/skills/

# VS Code + GitHub Copilot
cp -r ai-algorithm-tutor /your-project/.agents/skills/
```

### Install all skills

```bash
# Claude Code
cp -r . /your-project/.claude/skills/

# VS Code + GitHub Copilot
cp -r . /your-project/.agents/skills/
```

Then type `/skill-name` (or the equivalent trigger for your tool) to activate any skill.

## Skill Format

Each skill follows the [Agent Skills specification](https://agentskills.io/specification):

```
skill-name/
├── SKILL.md        # Required — frontmatter + instructions
├── README.md       # Human-readable docs
├── examples/       # Example conversations
└── scripts/        # Supporting scripts (llm-judge only)
```

`SKILL.md` frontmatter:

```yaml
---
name: skill-name
description: >
  What the skill does and when to trigger it.
license: MIT
compatibility: Any environment requirements (web search, Python version, etc.)
allowed-tools: WebSearch Read   # optional, experimental
metadata:
  author: your-name
  version: "1.0.0"
---
```

## Contributing

PRs welcome. To add a new skill:
1. Create a folder with a valid `SKILL.md` (see [specification](https://agentskills.io/specification))
2. Add a `README.md` and at least one example in `examples/`
3. Update this table

## License

MIT
