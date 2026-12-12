# Virtual CMO

**Your one-person company's CMO — growth model picked by math, not by vibe.**

An agent skill for Claude Code, Cursor, OpenClaw, Codex, and anything that reads `SKILL.md`. Marketing budget allocation, growth model comparison and channel ROI, computed against 2026 published benchmarks by two zero-dependency Python scripts.

<p>
  <img alt="license" src="https://img.shields.io/badge/license-MIT-green">
  <img alt="calculators" src="https://img.shields.io/badge/calculators-2-blue">
  <img alt="deps" src="https://img.shields.io/badge/dependencies-none-lightgrey">
  <img alt="benchmarks" src="https://img.shields.io/badge/benchmarks-2026_sourced-brightgreen">
</p>

```bash
npx skills add zengyu199009/virtual-cmo
```

Python 3 stdlib only. No API key, no account.

---

## Real output: four growth models, same starting point

Run this yourself:

```bash
python scripts/growth_projector.py --starting-mrr 10000 --churn 0.03
```

Actual output:

```
============================================================================
  Growth Model Comparison / 四种增长模型 12 个月对比
============================================================================
Starting MRR 起始: $10.0K | Monthly churn 月流失: 3.0%

Model 模型         Month-12 MRR  Net Growth 净增   × Start 倍数
----------------------------------------------------------------------------
PLG 产品驱动               $17.9K          $7.9K       1.79x
Sales-led 销售驱动         $28.1K         $18.1K       2.81x
Community-led 社区驱动       $26.6K         $16.6K       2.66x
Hybrid 混合              $25.8K         $15.8K       2.58x
```

Same company, same churn, four answers that differ by 57% after twelve months. That is the decision this skill exists to make explicit — most "which growth model?" advice is someone's preference, not a projection.

The script also prints the month-by-month table for whichever model you pick, so you can see where the curves cross and when a slower start turns into the faster compound.

## Channel benchmarks with a number attached

`python scripts/budget_allocator.py` prints per-channel CAC, LTV:CAC and capacity, and flags which channels are worth more money:

```
Channel 渠道                  CAC  LTV:CAC  Cap/mo      Trend
----------------------------------------------------------------------------
Organic SEO 自然搜索           $120    12.5x      40  improving  ★ STRONG
Community 社区               $150    10.0x      30  improving  ★ STRONG
Content 内容营销               $180     8.3x      35  improving  ★ STRONG
Partnerships 合作/转介绍        $220     6.8x      20     stable  ★ STRONG
Google Ads 谷歌广告            $420     3.6x      30     stable  ✓ healthy
LinkedIn Ads 领英广告          $700     2.1x      15  declining  △ marginal
Outbound SDR 主动外联         $1.5K     1.0x      10  declining  △ marginal
```

Read that table as a one-person company and the conclusion is uncomfortable: the two channels you can afford (SEO, community, content) are the slow ones, and the two that move fast (LinkedIn, outbound SDR) cost more per customer than that customer is worth to you.

### How to read the budget planner

`budget_allocator.py` prices the customer target against each channel's **annual capacity** — monthly lead capacity × 12 × that channel's own close rate — then fills the cheapest efficient channels first.

Two things the output tells you that a generic "spend 20% on content" rule cannot:

- **Whether the target is reachable at all.** If every channel is at capacity and you are still short, the report says so: `79/250 customers (32%) — short 171, ARR reaches $94.8K`. That is the moment to add a channel, raise conversion, or lower the target — not to keep buying ads.
- **Why the conservative scenario is not always the cheapest.** At 70% capacity you exhaust the low-CAC channels sooner and get pushed into expensive ones, so blended CAC rises. The planner shows it rather than hiding it.

## What it handles

Brand positioning · growth model selection (PLG / sales-led / community / hybrid) · marketing budget allocation from a revenue target · channel ROI diagnosis · board-level marketing reporting. Every answer shows the calculation and tags each conclusion 🟢 verified / 🟡 medium / 🔴 assumed.

## Free vs paid

This repo is the method and both calculators. The paid pack is the delivery format.

| | **Free (this repo)** | **Paid pack ($12)** |
|---|---|---|
| SKILL.md method, bilingual | ✅ | ✅ |
| Both calculators | ✅ | ✅ |
| 2026 benchmark table with sources | ✅ | ✅ Quarterly refreshed |
| Worked example report | ✅ | ✅ Plus the board-ready pack |
| Price | Free, MIT | $12 one-time |

**[Paid pack →](https://skills.alqedge.com/products/virtual-cmo-pro/)**

## Common questions

**I have no marketing budget. Is this useful?**
Yes — that is the case it is built for. The channel table shows you which free channels actually compound and what they cost in time-equivalent terms, and the growth projector shows what community-led growth looks like against sales-led at your current MRR.

**Does it replace a marketing consultant?**
No. A consultant brings taste, relationships and execution. This brings arithmetic: what each channel costs, what it returns, and which growth model your current numbers support.

**Where do the benchmarks come from?**
The `references/marketing-benchmarks-2026.md` file names the source and sample size behind each figure. Figures that are single-sourced are marked as such rather than presented as consensus.

**Do I need to know Python?**
No. Run one command or hand it to your agent. Plain flags in, plain text out.

**My numbers are messy.**
The skill asks the five questions it needs (revenue target, ASP, margin, churn, close rate) and marks every derived figure. Garbage in still produces garbage out — but it tells you which outputs rest on assumptions.

## If it saves you from one wrong channel bet

Twelve months spent on the wrong growth model is the expensive version of this mistake. Ten minutes of projection is the cheap version.

**[⭐ Star this repo](https://github.com/zengyu199009/virtual-cmo)** · [Paid pack](https://skills.alqedge.com/products/virtual-cmo-pro/) · [More skills](https://skills.alqedge.com/)

## Credits

The role structure and output format are inspired by `c-level-advisor` from [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) (MIT, © 2025 Alireza Rezvani). Everything in this repo — the text, the 2026 benchmark table, both calculators — is independently rewritten for one-person companies. The upstream pack targets scaling teams, where CAC runs $1.8K–6.2K; that assumption is useless at a one-person scale, which is why this version exists.

MIT licensed. Built by one person, [@zengyu199009](https://github.com/zengyu199009).
