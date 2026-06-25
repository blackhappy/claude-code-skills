# Agent Skills 技能库

> [English](./README.md)

一套面向 AI 工程、科研和学习场景的 Agent Skills 技能集合，遵循 [Agent Skills 开放标准](https://agentskills.io)。

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-1.0-blue)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](./LICENSE)

## 什么是 Agent Skills？

[Agent Skills](https://agentskills.io) 是一套为 AI Agent 扩展专项能力和工作流的开放标准。每个技能是一个包含 `SKILL.md` 文件的文件夹，里面定义了元数据和指令。技能支持 **35+ AI 工具**——同一套文件可在 Claude Code、VS Code + GitHub Copilot、Cursor、Gemini CLI、OpenAI Codex、Roo Code 等工具中使用。

## 技能列表

| 技能 | 触发方式 | 功能描述 | 前置要求 |
|------|---------|---------|---------|
| [ai-algorithm-tutor](./ai-algorithm-tutor/) | `/ai-algorithm-tutor` | 苏格拉底式8阶段教学法，深入掌握任意AI/ML算法 | 无 |
| [paper-finder](./paper-finder/) | `/paper-finder` | 将工程问题翻译为学术检索词，精选顶会顶刊论文 | 需要网络搜索 |
| [industry-research](./industry-research/) | `/industry-research` | 基于横纵分析法输出深度调研报告 | 需要网络搜索 |
| [llm-judge](./llm-judge/) | `/llm-judge` | LLM-as-a-Judge 批量评估对话质量，输出CSV、图表和报告 | Python + LLM API |

## 安装

技能支持任何[兼容 Agent Skills 标准的工具](https://agentskills.io/clients)，将技能文件夹复制到对应工具的技能目录即可：

| 工具 | 技能目录 |
|------|---------|
| Claude Code | `.claude/skills/` |
| VS Code + GitHub Copilot | `.agents/skills/` |
| Cursor | `.cursor/skills/` 或 `.agents/skills/` |
| Gemini CLI | `.gemini/skills/` |
| OpenAI Codex | `.codex/skills/` |
| Roo Code、Goose、OpenHands、Amp、Junie… | 请查阅 [agentskills.io/clients](https://agentskills.io/clients) |

### 安装单个技能

```bash
# Claude Code
cp -r ai-algorithm-tutor /你的项目/.claude/skills/

# VS Code + Copilot
cp -r ai-algorithm-tutor /你的项目/.agents/skills/
```

### 安装全部技能

```bash
# Claude Code
cp -r . /你的项目/.claude/skills/

# VS Code + Copilot
cp -r . /你的项目/.agents/skills/
```

安装后，在对应工具中输入 `/技能名称` 即可触发。

## 技能格式

每个技能遵循 [Agent Skills 规范](https://agentskills.io/specification)：

```
技能名/
├── SKILL.md        # 必须 — 前置元数据（name/description/license…）+ 指令正文
├── README.md       # 人类可读文档
├── examples/       # 使用案例
└── scripts/        # 辅助脚本（仅 llm-judge）
```

`SKILL.md` 前置字段说明：

```yaml
---
name: skill-name              # 必填，与文件夹同名
description: >                # 必填，描述功能和触发时机
  ...
license: MIT                  # 可选，许可证
compatibility: ...            # 可选，环境要求
allowed-tools: WebSearch Read # 可选，预授权工具
metadata:
  author: blackhappy
  version: "1.0.0"
---
```

## 贡献

欢迎提交 PR。新增技能请：
1. 创建包含合规 `SKILL.md` 的文件夹（参考[规范](https://agentskills.io/specification)）
2. 添加 `README.md` 和至少一个使用案例（`examples/`）
3. 更新上方技能列表

## 许可证

MIT
