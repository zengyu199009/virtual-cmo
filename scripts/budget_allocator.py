#!/usr/bin/env python3
"""
Marketing Budget Allocator / 营销预算分配器
--------------------------------------------
Allocates a one-person company's marketing budget across channels based on
CAC efficiency, funnel conversion rates, and revenue targets. Produces
conservative / moderate / aggressive scenarios and channel recommendations.

一人公司营销预算分配器：按获客效率、漏斗转化率和收入目标，
把营销预算分配到各渠道。输出保守/适中/激进三档场景和渠道建议。

Usage 用法:
    python budget_allocator.py --target-arr 120000 --asp 2000 --margin 0.75
    python budget_allocator.py --target-arr 120000 --asp 2000 --csv
    python budget_allocator.py --help

Inputs 输入:
    --target-arr  Annual new ARR target ($)  年度新 ARR 目标（美元）
    --asp         Average selling price ($)  客单价（美元）
    --margin      Gross margin (0-1)         毛利率（0-1）
    --csv         Output CSV                 输出 CSV
"""

from __future__ import annotations
import argparse
import csv
import io
import math
import sys
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# 2026 benchmark channels for one-person companies (median SMB CAC, sourced)
# 2026 一人公司渠道基准（SMB 中位获客成本，来源见 references）
# ---------------------------------------------------------------------------

@dataclass
class Channel:
    name: str
    cac: float              # Customer acquisition cost ($) 获客成本
    max_mqls_per_month: int  # Realistic capacity ceiling 月线索容量上限
    mql_to_close: float     # MQL → closed-won rate 线索到成交率
    trend: str = "stable"   # improving / stable / declining 趋势


DEFAULT_CHANNELS: list[Channel] = [
    # name, CAC, capacity, mql_to_close, trend
    Channel("Organic SEO 自然搜索", 120, 40, 0.06, "improving"),
    Channel("Community 社区", 150, 30, 0.05, "improving"),
    Channel("Content 内容营销", 180, 35, 0.05, "improving"),
    Channel("Partnerships 合作/转介绍", 220, 20, 0.07, "stable"),
    Channel("Google Ads 谷歌广告", 420, 30, 0.045, "stable"),
    Channel("LinkedIn Ads 领英广告", 700, 15, 0.04, "declining"),
    Channel("Outbound SDR 主动外联", 1500, 10, 0.04, "declining"),
]


# ---------------------------------------------------------------------------
# Core calculations / 核心计算
# ---------------------------------------------------------------------------

def customers_needed(target_arr: float, asp: float) -> int:
    """New customers required to hit ARR target. 达成收入目标所需新客户数."""
    return max(1, math.ceil(target_arr / asp)) if asp > 0 else 1


def mqls_needed(customers: int, avg_mql_to_close: float) -> int:
    """MQLs required given funnel conversion. 给定转化率所需线索数."""
    rate = max(avg_mql_to_close, 0.01)
    return math.ceil(customers / rate)


def ltv_estimate(asp_annual: float, margin: float, annual_churn: float) -> float:
    """LTV = ARPA × margin ÷ churn. 客户终身价值估算.
    For one-person companies with low ACV, use monthly ARPA × monthly churn.
    一人公司低客单价场景：月 ARPA × 月流失率，避免 LTV 虚高."""
    if annual_churn <= 0:
        annual_churn = 0.10
    # ARPA monthly from annual ASP; monthly churn from annual churn
    # 从年客单价折算月 ARPA，年流失折算月流失
    monthly_arpa = asp_annual / 12
    monthly_churn = annual_churn / 12
    if monthly_churn <= 0:
        monthly_churn = 0.008
    return (monthly_arpa * margin) / monthly_churn


def ltv_to_cac_ratio(ltv: float, cac: float) -> float:
    return ltv / cac if cac > 0 else 0.0


def channel_score(ltv: float, ch: Channel) -> float:
    """Efficiency score: LTV:CAC adjusted by trend. 效率评分：LTV:CAC × 趋势."""
    ratio = ltv_to_cac_ratio(ltv, ch.cac)
    trend_mult = {"improving": 1.2, "stable": 1.0, "declining": 0.7}.get(ch.trend, 1.0)
    return ratio * trend_mult


def allocate(
    channels: list[Channel],
    total_mqls: int,
    ltv: float,
    multiplier: float = 1.0,
) -> tuple[dict[str, int], dict[str, float]]:
    """Allocate MQL targets to channels by efficiency, then compute budgets.
    按效率给渠道分配线索目标，再算预算。"""
    ranked = sorted(channels, key=lambda c: channel_score(ltv, c), reverse=True)
    remaining = total_mqls
    mql_map: dict[str, int] = {}
    budget_map: dict[str, float] = {}

    for ch in ranked:
        if remaining <= 0:
            mql_map[ch.name] = 0
            budget_map[ch.name] = 0.0
            continue
        capacity = int(ch.max_mqls_per_month * 12 * multiplier)
        alloc = min(remaining, capacity)
        mql_map[ch.name] = alloc
        budget_map[ch.name] = alloc * ch.cac
        remaining -= alloc

    return mql_map, budget_map


def build_scenario(
    name: str,
    channels: list[Channel],
    total_mqls: int,
    ltv: float,
    multiplier: float,
    mql_to_close: float,
    asp: float,
    notes: list[str],
) -> dict:
    mql_map, budget_map = allocate(channels, total_mqls, ltv, multiplier)
    total_budget = sum(budget_map.values())
    total_mqls_allocated = sum(mql_map.values())
    customers = math.floor(total_mqls_allocated * mql_to_close)
    projected_arr = customers * asp
    blended_cac = total_budget / customers if customers > 0 else 0.0
    blended_ratio = ltv_to_cac_ratio(ltv, blended_cac)
    monthly_gross_margin = asp / 12 * 0.75  # 月客单价 × 毛利率
    blended_payback = blended_cac / max(monthly_gross_margin, 0.01)

    return {
        "name": name,
        "total_budget": total_budget,
        "channel_mqls": mql_map,
        "channel_budgets": budget_map,
        "customers": customers,
        "projected_arr": projected_arr,
        "blended_cac": blended_cac,
        "blended_ratio": blended_ratio,
        "blended_payback": blended_payback,
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# Reporting / 输出
# ---------------------------------------------------------------------------

def fmt_money(n: float) -> str:
    if n >= 1_000_000:
        return f"${n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"${n / 1_000:.1f}K"
    return f"${n:.0f}"


def fmt_ratio(n: float) -> str:
    return f"{n:.1f}x"


def flag(ratio: float) -> str:
    if ratio < 1:
        return "⚠ LOSS 亏损"
    if ratio >= 6:
        return "★ STRONG 强"
    if ratio >= 3:
        return "✓ 健康"
    return "△ 边缘"


def print_header(title: str) -> None:
    print("\n" + "=" * 76)
    print(f"  {title}")
    print("=" * 76)


def report(channels: list[Channel], ltv: float, target_arr: float, asp: float,
           avg_mql_to_close: float, customers: int, total_mqls: int) -> None:
    print_header("Channel Analysis / 渠道现状分析（2026 基准）")
    print(f"{'Channel 渠道':<22} {'CAC':>8} {'LTV:CAC':>8} {'Cap/mo':>7} {'Trend':>10}")
    print("-" * 76)
    for ch in sorted(channels, key=lambda c: channel_score(ltv, c), reverse=True):
        ratio = ltv_to_cac_ratio(ltv, ch.cac)
        print(f"{ch.name:<22} {fmt_money(ch.cac):>8} {fmt_ratio(ratio):>8} "
              f"{ch.max_mqls_per_month:>7} {ch.trend:>10}  {flag(ratio)}")

    print_header("Funnel Requirements / 漏斗需求")
    print(f"  Target new ARR 年度新收入目标:    {fmt_money(target_arr)}")
    print(f"  Average selling price 客单价:     {fmt_money(asp)}")
    print(f"  New customers needed 需新客户:    {customers}")
    print(f"  Funnel MQL→Close 线索成交率:      {avg_mql_to_close:.1%}")
    print(f"  Total MQLs needed 所需线索数:     {total_mqls}")
    print(f"  Estimated LTV 估算客户终身价值:   {fmt_money(ltv)}")

    print_header("Scenario Comparison / 三档场景对比")
    print(f"{'Scenario':<14} {'Budget 预算':>10} {'Cust 客户':>8} {'ARR':>10} "
          f"{'Blended CAC':>12} {'LTV:CAC':>8} {'Payback 回本':>12}")
    print("-" * 76)
    for s in scenarios:
        print(f"{s['name']:<14} {fmt_money(s['total_budget']):>10} {s['customers']:>8} "
              f"{fmt_money(s['projected_arr']):>10} {fmt_money(s['blended_cac']):>12} "
              f"{fmt_ratio(s['blended_ratio']):>8} {s['blended_payback']:>8.1f}mo")

    print_header("Recommendations / 渠道建议")
    scale = [c for c in channels if channel_score(ltv, c) >= 1.5 and c.trend in ("improving", "stable")]
    cut = [c for c in channels if ltv_to_cac_ratio(ltv, c.cac) < 2 or c.trend == "declining"]
    hold = [c for c in channels if c not in scale and c not in cut]
    if scale:
        print("  SCALE 加码（强 LTV:CAC + 上升趋势）:")
        for c in scale:
            print(f"    + {c.name}  [LTV:CAC {fmt_ratio(ltv_to_cac_ratio(ltv, c.cac))}]")
    if hold:
        print("  HOLD 维持（够用但不突出）:")
        for c in hold:
            print(f"    = {c.name}  [LTV:CAC {fmt_ratio(ltv_to_cac_ratio(ltv, c.cac))}, {c.trend}]")
    if cut:
        print("  CUT 削减（LTV:CAC 差或下降）:")
        for c in cut:
            print(f"    - {c.name}  [LTV:CAC {fmt_ratio(ltv_to_cac_ratio(ltv, c.cac))}, {c.trend}]")

    print("\n  Key decisions 关键决策:")
    print("    1. What payback will you accept? 你能接受多长回本周期？")
    print("    2. Can you run the top 2 channels with your time budget? 你有时间跑排名前 2 的渠道吗？")
    print("    3. Which channel has room for 20% more spend? 哪个渠道还能多消化 20% 预算？")


# ---------------------------------------------------------------------------
# Main / 主入口
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Marketing Budget Allocator / 营销预算分配器")
    parser.add_argument("--target-arr", type=float, default=60_000, help="Annual new ARR target 年度新收入目标")
    parser.add_argument("--asp", type=float, default=600, help="Average selling price (annual per customer) 客单价（年）")
    parser.add_argument("--margin", type=float, default=0.75, help="Gross margin 毛利率")
    parser.add_argument("--churn", type=float, default=0.30, help="Annual churn 年流失率（SMB 现实 25-40 个百分点）")
    parser.add_argument("--mql-close", type=float, default=0.05, help="MQL to close rate 线索成交率")
    parser.add_argument("--csv", action="store_true", help="Output CSV 输出 CSV")
    args = parser.parse_args()

    # Sanity: one-person company LTV should land 2.5-8x of a channel's CAC for believable output.
    # 合理性：一人公司 LTV 应为渠道 CAC 的 2.5-8 倍，输出才可信。
    if args.asp > 5000:
        print(f"⚠️  ASP ${args.asp:.0f} 偏高（一人公司典型 $200-3000/年）。低客单价场景请用 --asp 300-3000。")

    channels = DEFAULT_CHANNELS
    customers = customers_needed(args.target_arr, args.asp)
    total_mqls = mqls_needed(customers, args.mql_close)
    ltv = ltv_estimate(args.asp, args.margin, args.churn)

    global scenarios
    scenarios = [
        build_scenario(
            "Conservative 保守", channels, total_mqls, ltv, 0.7, args.mql_close, args.asp,
            ["只投最低 CAC 渠道，可能只完成 70% 目标", "适合资金紧张或跑道短的公司"],
        ),
        build_scenario(
            "Moderate 适中", channels, total_mqls, ltv, 1.0, args.mql_close, args.asp,
            ["效率优先但保证满目标，推荐基线", "每季度按实际数据复盘"],
        ),
        build_scenario(
            "Aggressive 激进", channels, total_mqls, ltv, 1.4, args.mql_close, args.asp,
            ["所有渠道推到容量上限", "需要 12+ 个月跑道支撑回本周期"],
        ),
    ]

    if args.csv:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["scenario", "total_budget", "customers", "projected_arr", "blended_cac", "ltv_cac", "payback_months"])
        for s in scenarios:
            w.writerow([s["name"], round(s["total_budget"], 2), s["customers"],
                        round(s["projected_arr"], 2), round(s["blended_cac"], 2),
                        round(s["blended_ratio"], 2), round(s["blended_payback"], 1)])
        print(buf.getvalue())
        return

    report(channels, ltv, args.target_arr, args.asp, args.mql_close, customers, total_mqls)


if __name__ == "__main__":
    main()
