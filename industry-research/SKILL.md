---
name: industry-research
description: |
  Deep research skill using the "Horizontal-Vertical Analysis Method" (横纵分析法). Use this skill whenever the user wants to research, analyze, or get a deep-dive report on any product, company, technology concept, or person — including multi-subject comparisons. Triggers include: "帮我调研", "分析一下", "深度报告", "竞品分析", "research", "deep dive", "industry analysis", "tell me about [X] in depth", "compare [X] with [Y]", "对比一下", or any request asking for a comprehensive understanding of one or more subjects. Also trigger when the user asks about market landscape, competitive positioning, or the history and evolution of something. Supports both quick (~2,000 words) and deep (10,000+ words) modes. If in doubt, use this skill — a thorough structured analysis is almost always more useful than an ad-hoc answer for research-type questions.
license: MIT
compatibility: Requires web search capability (WebSearch/WebFetch tools). Works with any Agent Skills compatible client that supports web search (Claude Code, VS Code + GitHub Copilot, Cursor, Gemini CLI, etc.).
allowed-tools: WebSearch WebFetch Read
metadata:
  author: blackhappy
  version: "1.0.0"
---

# Industry Research Skill — Horizontal-Vertical Analysis Method

## Overview

This skill produces research reports using the **Horizontal-Vertical Analysis Method**:
- **Vertical (纵向)**: Trace the full history and evolution of the subject along the timeline
- **Horizontal (横向)**: Compare the subject with competitors/peers at the current moment
- **Synthesis (交汇)**: Combine both dimensions into a forward-looking judgment

Two modes available: **Quick Mode** and **Deep Mode**. Supports single-subject and **multi-subject parallel research**.

---

## Step 0: Intent Calibration (Required — do not skip)

Before writing anything, resolve these four questions. If the user's message already answers them, proceed without asking. If not, ask in a single message (never ask twice).

### A. How many subjects?

- **Single subject** → standard flow (Quick or Deep)
- **Multiple subjects explicitly listed** (e.g., "compare Notion, Obsidian, Roam") → **Multi-Subject Mode** (see Section 5)
- **Implicit multi-subject** (e.g., "调研一下 AI 编程工具市场") → treat as single subject (the market), use horizontal section to cover the players

### B. What is the research goal?

Infer from context. If ambiguous, ask once:

| User signal | Likely goal |
|---|---|
| "快速了解一下" / "简单介绍" / "是什么" | **Quick orientation** |
| "深度报告" / "全面分析" / "帮我彻底搞清楚" | **Deep research** |
| "竞品分析" / "选型" / "对比" | **Competitive comparison** (Quick or Deep) |
| "投资判断" / "值不值得用" / "要不要做这个方向" | **Decision support** → Deep mode, synthesis-heavy |
| No signal | Default to **Deep Mode** |

### C. Who is the audience?

- **Self** (学习/了解): narrative, education-forward
- **Team/colleagues**: add executive summary, actionable conclusions
- **Investors/leadership**: lead with synthesis, compress history
- If unspecified, assume self-learning audience.

### D. Language

Match the user's input language throughout the entire report. If mixed-language input, default to the dominant language.

---

## Step 0.5: Pre-Research (Always run before writing)

Actively use web search before writing. For each subject:

1. Search founding story, key milestones, latest news
2. Search direct competitors and their current positioning
3. Search user reviews, community sentiment (Reddit, HN, Twitter/X, product reviews)
4. Use **multiple targeted queries** — never rely on a single search
5. Note the **information quality** encountered:
   - Official/PR sources (high spin risk)
   - Independent analysis (moderate reliability)
   - Real user feedback (high signal, often noisy)
   - No reliable sources found (must flag in report)

For multi-subject research: run searches for all subjects before writing. Look for cross-subject comparisons that may already exist.

---

## Mode Selection

After Step 0, select the appropriate mode:

```
Quick Mode  → orientation, "是什么", time-constrained, casual inquiry
Deep Mode   → full analysis, decision support, investment, competitive strategy
```

If unsure: default to **Deep Mode**.

---

## MODE A: Quick Mode

**Total target: 1,500–2,500 words**

Structure:

### 1. Report Header (Quick)
```
Subject: [Name]
Research date: [YYYY-MM-DD]
Mode: Quick
Primary sources: [list types, e.g., official docs, HN threads, press coverage]
Confidence: [High / Medium / Low — based on source quality]
```

### 2. What is it? (300–500 words)
- One-paragraph essence: what it is, who made it, why it exists
- Current status: active/dead/pivoting?
- The single most important thing to understand about it

### 3. Competitive Position (500–800 words)
- 2–3 closest alternatives, each in 2–3 sentences
- A simple positioning map: where does the subject sit vs. alternatives?
- Who should use this vs. alternatives?

### 4. Quick Verdict (300–500 words)
- Biggest strength (with evidence)
- Biggest weakness or risk (with evidence)
- One-sentence recommendation for the most likely use case
- What to watch next

---

## MODE B: Deep Mode

**Total target: 12,000–25,000 words** (scale down for niche/new subjects, never below 6,000)

### 1. Report Header (Deep)
```
Subject: [Name]
Research date: [YYYY-MM-DD]  
Mode: Deep
Scope: [what's covered and what's explicitly out of scope]
Primary sources used: [types and rough count]
Information gaps: [what couldn't be verified]
Confidence level: [High / Medium / Low, with brief rationale]
```

### 2. Executive Summary (400–600 words)
Write this **last**, place it **first**.

Not a table of contents — a standalone synthesis:
- What is this subject, in one sentence?
- What is its most important historical pattern?
- What is its current competitive position in one sentence?
- The single most important forward-looking judgment
- For decision-support goals: lead with the recommendation

### 3. Vertical Analysis — The History (6,000–15,000 words)

Write as **narrative prose**, not a timeline list. The reader should feel cause-and-effect, human decisions, and the texture of each era.

**Required elements:**

**Origin Story**
- What problem or gap triggered this subject's creation?
- What technology, philosophy, or trend made it possible at that specific moment?
- Who were the founders/creators? Background, motivation, prior experience?
- What did the landscape look like before? What were people using instead?

**Birth Moment**
- First release / founding / announcement
- What did the earliest version look like?
- Initial reception — enthusiasm, skepticism, indifference?

**Evolution Arc** (chronological, woven into prose)
- Major product changes or pivots
- Funding rounds and what they enabled
- Team changes (key hires, departures, leadership shifts)
- Strategic pivots — why did they change direction?
- Technical architecture changes
- User growth milestones
- Partnerships, acquisitions, integrations
- Controversies, crises, defining moments

**Decision Logic at Each Turning Point**
For every major decision: Why A and not B? What constraints existed? What tradeoffs were made? What did they give up?

**Narrative Requirements**
- Use concrete details, direct quotes (if available), specific examples
- Every milestone should answer: *why did this matter? What changed because of it?*
- Avoid chronicles ("In Jan they released X. In March Y.") — write with rhythm and consequence

---

### 4. Horizontal Analysis — The Competitive Landscape (3,000–10,000 words)

**First: Determine the scenario**

**Scenario A — No direct competitors**
Genuinely new category or near-monopoly. Analyze:
- Why no direct competitors? (Barrier? Market size? Too new?)
- Indirect substitutes or previous-generation solutions
- Where might future competition emerge?

**Scenario B — 1–2 direct competitors**
Deep individual comparison, minimum 1,500 words each.

**Scenario C — 3+ competitors**
Pick 3–5 most representative. Give each thorough treatment. Briefly note the rest.

**Comparison dimensions** (adapt to subject type):

| Dimension | What to explore |
|---|---|
| Technical approach | Core methodology, architecture, philosophy |
| Product form | What does it actually feel like to use? |
| Business model | How does it make money? What are the incentive structures? |
| Target users | Who is it *really* for? Who *actually* uses it? |
| Strengths | Where does it genuinely excel? |
| Weaknesses | What do users actually complain about? |
| Pricing & scale | Cost, team size, funding, market share |

**User Perspective (required for each competitor)**
- What does real community sentiment look like? (Reddit, HN, Twitter/X, product reviews)
- What do users praise most? What frustrates them?
- Gap between official positioning and actual usage patterns?
- **Source quality note**: flag if sentiment data comes mostly from official channels vs. independent users

**Niche Analysis**
- What position does the subject occupy in the overall competitive map?
- Does it fill a gap, or is it in direct confrontation with incumbents?
- Natural allies vs. natural enemies in the ecosystem?

**Trend Judgment**
- Structural advantages that compound over time
- Structural risks
- The most serious long-term competitive threat, and why

---

### 5. Synthesis — Where the Two Dimensions Meet (1,500–3,000 words)

**Do not summarize** — synthesize into new insight that couldn't exist without both analyses.

Quality bar: A good synthesis produces at least one non-obvious observation. If everything in the synthesis could have been written without reading the vertical or horizontal sections, rewrite it.

Address:
- What does the historical pattern reveal about this subject's decision-making DNA? What does it optimize for, really?
- How does its competitive position today reflect — or contradict — its founding vision?
- What's the most important structural tension it hasn't resolved?
- Most likely path forward: what would need to be true to win? To fail?
- The single most important thing to watch in the next 12–24 months

Write with a **point of view**. Ground every opinion in evidence. Label speculation explicitly.

---

## Section 5: Multi-Subject Parallel Research Mode

Use when user explicitly requests comparison or research across 2+ subjects.

### When to use
- "Compare X and Y"
- "对比一下 A / B / C"
- "帮我做一个 X、Y、Z 的竞品分析"
- 2–5 named subjects

For 6+ subjects: recommend narrowing, or do Quick Mode for all.

### Structure for Multi-Subject Research

**Option 1 — Parallel Reports + Unified Comparison** (recommended for 2–3 subjects, Deep Mode)

For each subject:
- Write a compressed Deep Mode report (aim for 40–60% of normal length per subject)
- Use identical section structure across all subjects (enables easy cross-reading)

Then add a **Unified Comparison Section** at the end:
- Side-by-side table across key dimensions
- Synthesis: given the full picture, how do they differ in DNA, not just features?
- Decision matrix: which subject wins for which use case / user type?
- Forward-looking: which has the better trajectory, and why?

**Option 2 — Horizontal-First** (recommended for 3–5 subjects, or Quick Mode)

Skip individual vertical analyses. Write one unified report structured as:
1. Report Header (list all subjects)
2. Market context: what category is this? What problem does it solve?
3. Each subject: 500–1,500 words (origin + current state + positioning)
4. Cross-subject comparison table
5. Synthesis and decision matrix

### Consistency Rules for Multi-Subject
- Use the **same comparison dimensions** for all subjects
- Same section headers, same order — makes parallel reading easier
- Explicitly flag when one subject has significantly less public information than others
- In synthesis, always answer: "If I could only pick one, and I'm [user type], I'd pick X because..."

---

## Output Format Rules

1. Start with Report Header, then Executive Summary (Deep Mode only)
2. Vertical → Horizontal → Synthesis order (standard)
3. For decision-support audience: consider leading with Synthesis, then supporting evidence
4. Use headers to organize; **prose is the primary mode** — avoid bullet-heavy writing
5. Tables acceptable as supplements in horizontal section, must be accompanied by prose
6. Cite sources and time references wherever possible
7. Flag unverifiable claims with: `[unverified]` or `[speculation]`
8. If a section has limited data, say so explicitly rather than padding

---

## Style Rules

- Write like high-quality longform journalism or research — readable start to finish
- Avoid consultant-speak: no "empower", "synergy", "leverage core competencies", "构建护城河" used emptily
- Use specific details and examples instead of generalizations
- Have opinions — ground every opinion in observable facts
- Treat competitive comparisons with texture: what did each competitor *become*, not just what features it has
- If something is uncertain, say so directly. Never fabricate.
- For Chinese-language reports: 文笔要有质感，避免机械翻译腔，避免"随着X的不断发展"式的套话开头

---

## Edge Cases

**Subject barely exists (< 6 months old, minimal public info)**
- Compress heavily; Quick Mode is almost always appropriate
- Be explicit: "Limited information available as of [date]. This report relies primarily on [source types]."
- Speculation section is acceptable if clearly labeled

**Subject is a person (not a company/product)**
- Vertical = career arc and intellectual evolution
- Horizontal = peers, contemporaries, comparators in their field
- Synthesis = their distinctive contribution and likely legacy

**Subject is a market/trend (not a specific entity)**
- Vertical = how the market evolved
- Horizontal = key players and their relative positions
- Synthesis = where the market is heading and what the inflection points are
