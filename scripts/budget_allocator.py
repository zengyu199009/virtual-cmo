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
    target_customers: float,
    ltv: float,
    capacity_multiplier: float = 1.0,
) -> tuple[dict[str, float], dict[str, float], float]:
    """Allocate the CUSTOMER target across channels by efficiency, then price it.

    按获客效率把「客户目标」分配到各渠道，再算预算。

    关键口径（旧版在这三点上是错的，导致预算虚高十几倍）：
      1. 渠道年度客户产能 = 月线索产能 × 12 × 产能倍率 × **该渠道自己的**线索成交率。
         用线索数直接乘「每客户 CAC」会把预算多乘一个 1/转化率。
      2. 预算 = **客户数** × 该渠道 CAC（不是线索数 × CAC）。
      3. 目标超出全部渠道产能时，返回缺口，让调用方明确告知，而不是默默少完成。

    Returns (customers_by_channel, budget_by_channel, uncovered_customers).
    """
    ranked = sorted(channels, key=lambda c: channel_score(ltv, c), reverse=True)
    remaining = float(target_customers)
    cust_map: dict[str, float] = {}
    budget_map: dict[str, float] = {}

    for ch in ranked:
        if remaining <= 0:
            cust_map[ch.name] = 0.0
            budget_map[ch.name] = 0.0
            continue
        # 12 个月产能 × 倍率 × 该渠道成交率 = 一年最多能成交多少个客户
        annual_customer_capacity = ch.max_mqls_per_month * 12 * capacity_multiplier * ch.mql_to_close
        alloc = min(remaining, annual_customer_capacity)
        cust_map[ch.name] = alloc
        budget_map[ch.name] = alloc * ch.cac
        remaining -= alloc

    return cust_map, budget_map, max(0.0, remaining)


def build_scenario(
    name: str,
    channels: list[Channel],
    target_customers: int,
    ltv: float,
    capacity_multiplier: float,
    margin: float,
    asp: float,
    notes: list[str],
) -> dict:
    cust_map, budget_map, shortage = allocate(channels, target_customers, ltv, capacity_multiplier)
    customers = int(round(sum(cust_map.values())))
    total_budget = sum(budget_map.values())
    projected_arr = customers * asp
    blended_cac = total_budget / customers if customers > 0 else 0.0
    blended_ratio = ltv_to_cac_ratio(ltv, blended_cac)
    # 回本周期用传入的真实毛利率，不要写死
    monthly_gross_margin = asp / 12 * margin
    blended_payback = blended_cac / max(monthly_gross_margin, 0.01)

    notes = list(notes)
    if shortage > 0.5:
        notes.append(
            f"⚠ 产能不足：全年各渠道最多成交 {customers} 个客户，目标缺 {shortage:.0f} 个"
            f"（需要加渠道、提高转化率，或下调目标）"
        )

    return {
        "name": name,
        "total_budget": total_budget,
        "channel_customers": cust_map,
        "channel_budgets": budget_map,
        "customers": customers,
        "target_customers": target_customers,
        "shortage": shortage,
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

    # 达成情况：目标能不能被这些渠道吃下来
    # Fulfilment: can the channels actually deliver the target?
    print("\n  达成情况 / Fulfilment:")
    for s in scenarios:
        pct = (s["customers"] / s["target_customers"] * 100) if s["target_customers"] else 0
        if s["shortage"] > 0.5:
            print(f"    {s['name']:<14} {s['customers']}/{s['target_customers']} 客户 ({pct:.0f}%) "
                  f"— ⚠️ 缺 {s['shortage']:.0f} 个客户，ARR 只到 {fmt_money(s['projected_arr'])}")
        else:
            print(f"    {s['name']:<14} {s['customers']}/{s['target_customers']} 客户 ({pct:.0f}%) — ✅ 达标")
    if any(s["shortage"] > 0.5 for s in scenarios):
        print("\n  ⚠️ 有档位达不到目标：说明按 2026 基准产能，这些渠道一年吃不下你的目标。")
        print("     三选一：加渠道 / 提高转化率 / 下调目标。不要只看预算数字。")
    print("\n  说明：保守档（产能只跑 70%）用尽低成本渠道后会转向更贵的渠道，")
    print("        所以预算不一定最低——这是产能约束的真实结果，不是算错。")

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
            "Conservative 保守", channels, customers, ltv, 0.7, args.margin, args.asp,
            ["渠道产能只跑到 70%（保留时间缓冲）", "适合资金紧张或跑道短的公司"],
        ),
        build_scenario(
            "Moderate 适中", channels, customers, ltv, 1.0, args.margin, args.asp,
            ["渠道产能跑到正常上限，推荐基线", "每季度按实际数据复盘"],
        ),
        build_scenario(
            "Aggressive 激进", channels, customers, ltv, 1.4, args.margin, args.asp,
            ["渠道产能超常发挥 140%（需要额外投入与运气）", "需要 12+ 个月跑道支撑回本周期"],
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
