# Virtual CMO

> **Install in one line:** `npx skills add zengyu199009/virtual-cmo`
>
> **Full pack** (references, scripts, demo report) → [skills.alqedge.com/products/virtual-cmo-pro](https://skills.alqedge.com/products/virtual-cmo-pro)
>
> Free Lite version is this repo. The paid pack is for people who want the calculators, the real 2026 baselines and a worked example — not a paywall on the basics.

---

**Marketing leadership for one-person companies and startups — budget allocation, growth projection, and channel strategy grounded in real 2026 benchmarks, not agency hype.**

This skill turns any agent (Claude Code, Cursor, OpenClaw, Codex…) into a CMO-grade marketing analyst: budget allocator across channels, growth projection with unit economics, and channel strategy — backed by **real 2026 marketing benchmark data** with sources, plus zero-dependency Python calculators.

## What it does

| Area | What it covers |
|---|---|
| Budget Allocation | Optimal split across paid / organic / content / lifecycle channels |
| Growth Projection | Pipeline-to-revenue forecasting with CAC/LTV guardrails |
| Channel Strategy | Which channels to test first, with honest expected ranges |
| Benchmark Comparison | Your numbers vs real 2026 benchmarks (with sources) |
| Decision Output | Every recommendation ends with a decision + next action |

Every output is grounded in the **2026 benchmarks table** (with links to sources — not made-up industry averages), and every number shows its calculation.

## Why it exists

Startups can't afford a real CMO ($150-400/hour, or $8k+/month agency retainers). Marketing agencies sell you spend, not math. So solo founders end up *"I'll just post on LinkedIn and see what happens"* — guessing budgets, guessing channels, no feedback loop.

This skill replaces the guessing with a **repeatable allocation model**: given your revenue, margins, and growth stage, it tells you where to put the next dollar and what to expect — honestly.

## What's included

```
SKILL.md                          The skill (bilingual EN/ZH)
scripts/budget_allocator.py       Channel budget allocation model
scripts/growth_projector.py       Growth & pipeline projection
references/marketing-benchmarks-2026.md  Real benchmarks with sources
docs/demo-report.html             Real output sample (open in browser)
```

## Real output

See a real generated marketing plan → **[demo-report.html](docs/demo-report.html)** (open in browser; actual output from the scripts with sample company data).

## Install

Requires any agent that can load a SKILL.md (Claude Code, Cursor, OpenClaw, Codex, etc.).

```bash
# Option A: one-line via skills.sh
npx skills add zengyu199009/virtual-cmo

# Option B: manual
git clone https://github.com/zengyu199009/virtual-cmo.git
# copy the folder into your skills directory, or reference SKILL.md directly
```

The two scripts only use Python 3 stdlib — no pip installs.

## More

More AI skills for one-person companies and startups: **[skills.alqedge.com](https://skills.alqedge.com)**

## License

MIT — use it, modify it, ship it. If it redirects one wasted ad budget, it paid for itself.

---

*Built by AlqEdge · grounded in real 2026 marketing benchmark data*
