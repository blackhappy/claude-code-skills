# AI Algorithm Tutor — AI算法深度学习技能

A Socratic-method skill for deeply learning any AI/ML algorithm in Claude Code.

## Trigger

Type `/ai-algorithm-tutor` (or just describe an algorithm you want to learn) in Claude Code.

**Auto-trigger examples:**
- "帮我深入学习 Transformer"
- "我要彻底搞懂 PPO 算法"
- "从零理解 XGBoost，手推公式"
- "learn the DPO algorithm from scratch"

## What it does

Runs a structured 8-phase curriculum adapted to your goal (engineering / research / both):

| Phase | Focus |
|-------|-------|
| 1 | Problem definition — *why does this algorithm exist?* |
| 2 | Build intuition — no formulas, analogies only |
| 3 | Algorithm framework — data flow & architecture |
| 4 | Core math — formula-by-formula derivation with prereq check |
| 5 | Minimal code implementation — NumPy only, 50–100 lines |
| 6 | Industrial implementation — PyTorch, HuggingFace, production gaps |
| 7 | Experimental validation — ablation, sensitivity analysis |
| 8 | Research lens — limitations, SOTA, innovation directions |

The skill **never dumps everything at once** — it checks your understanding at each phase before moving forward.

## Requirements

- Claude Code (any version)
- No external tools or APIs needed

## Installation

Copy the `ai-algorithm-tutor/` directory into your project's `.claude/skills/` folder:

```
your-project/
└── .claude/
    └── skills/
        └── ai-algorithm-tutor/
            └── SKILL.md
```

## Example

See [`examples/example_ppo.md`](./examples/example_ppo.md) — a complete PPO algorithm learning session:
- Goal calibration → Phase 1 (why PPO exists) → Phase 2 (chef analogy) → Phase 4 (clip formula derivation) → Phase 8 (6 research directions)
- User profile: knows policy gradient basics, wants research-oriented understanding
