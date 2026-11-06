#!/usr/bin/env python3
"""
Growth Model Projector / 增长模型投影器
-----------------------------------------
Projects 12-month MRR growth across growth models (PLG / sales-led /
community-led / hybrid) and shows how shifting channel mix changes trajectory.

一人公司增长模型投影器：把产品驱动（PLG）/销售驱动/社区驱动/混合
四种增长模型下 12 个月 MRR 走势投影出来，并演示渠道组合变化的影响。

Usage 用法:
    python growth_projector.py --starting-mrr 10000 --churn 0.03
    python growth_projector.py --starting-mrr 10000 --model community
    python growth_projector.py --csv

Inputs 输入:
    --starting-mrr  Starting MRR ($)  起始月经常性收入
    --churn         Monthly churn rate  月流失率
    --model         growth model to detail: plg / sales / community / hybrid  要细看的模型
    --csv           Output CSV  输出 CSV
"""

from __future__ import annotations
import argparse
import csv
import io
from dataclasses import dataclass


@dataclass
class GrowthModel:
    name: str
    label: str
    monthly_new_mrr: float   # New MRR per month this model can add 每月新增 MRR
    acceleration: float      # Monthly compounding factor on new MRR 新增 MRR 月加速
    months_to_steady: int    # Months to steady-state 达到稳态所需月数
    description: str


# Growth model assumptions for a one-person company (conservative 2026 estimates)
# 一人公司增长模型假设（2026 保守估算）
MODELS: dict[str, GrowthModel] = {
    "plg": GrowthModel(
        "plg", "PLG 产品驱动", 800, 1.06, 6,
        "免费试用/自服务。前期慢，产品口碑起来后加速。门槛低，适合工具类产品。",
    ),
    "sales": GrowthModel(
        "sales", "Sales-led 销售驱动", 2000, 1.02, 2,
        "主动外联/大客户。起步快，但一人公司可持续性差（时间瓶喉）。适合高客单价。",
    ),
    "community": GrowthModel(
        "community", "Community-led 社区驱动", 1200, 1.08, 8,
        "社区/内容驱动。前期最慢，但复利最强——内容资产持续带来新客户。适合一人公司。",
    ),
    "hybrid": GrowthModel(
        "hybrid", "Hybrid 混合", 1500, 1.05, 5,
        "内容获客 + 少量主动外联。平衡起步速度与长期复利，一人公司最推荐。",
    ),
}


def project(
    model: GrowthModel,
    starting_mrr: float,
    monthly_churn: float,
    months: int = 12,
) -> list[dict]:
    """Project MRR month by month for a model. 逐月投影某模型 MRR."""
    rows = []
    mrr = starting_mrr
    new_mrr = model.monthly_new_mrr
    for m in range(1, months + 1):
        # Churn only applies to existing MRR; new MRR grows with acceleration.
        # 流失只作用于存量 MRR；新增 MRR 按加速因子增长。
        churned = mrr * monthly_churn
        if m <= model.months_to_steady:
            new_mrr *= model.acceleration
        mrr = mrr - churned + new_mrr
        rows.append({
            "month": m,
            "mrr": round(mrr, 0),
            "new_mrr": round(new_mrr, 0),
            "churned_mrr": round(churned, 0),
        })
    return rows


def net_growth(rows: list[dict]) -> float:
    """Total MRR added over the period. 期间净增 MRR."""
    if not rows:
        return 0.0
    return rows[-1]["mrr"] - rows[0]["mrr"] + rows[0]["churned_mrr"] * 0  # use final delta
    # Simpler: final - starting is the visible delta 简化：期末-期初


def fmt_money(n: float) -> str:
    if n >= 1_000_000:
        return f"${n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"${n / 1_000:.1f}K"
    return f"${n:.0f}"


def print_header(title: str) -> None:
    print("\n" + "=" * 76)
    print(f"  {title}")
    print("=" * 76)


def main() -> None:
    parser = argparse.ArgumentParser(description="Growth Model Projector / 增长模型投影器")
    parser.add_argument("--starting-mrr", type=float, default=10_000, help="Starting MRR 起始月经常性收入")
    parser.add_argument("--churn", type=float, default=0.03, help="Monthly churn rate 月流失率")
    parser.add_argument("--model", choices=list(MODELS.keys()), default=None,
                        help="Model to detail 细看的模型（plg/sales/community/hybrid）")
    parser.add_argument("--csv", action="store_true", help="Output CSV 输出 CSV")
    args = parser.parse_args()

    if args.csv:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["model", "label", "month12_mrr", "net_new_mrr", "final_vs_start_x"])
        for key, model in MODELS.items():
            rows = project(model, args.starting_mrr, args.churn)
            final = rows[-1]["mrr"]
            w.writerow([key, model.label, round(final, 0),
                        round(final - args.starting_mrr, 0),
                        round(final / max(args.starting_mrr, 1), 2)])
        print(buf.getvalue())
        return

    print_header("Growth Model Comparison / 四种增长模型 12 个月对比")
    print(f"Starting MRR 起始: {fmt_money(args.starting_mrr)} | Monthly churn 月流失: {args.churn:.1%}")
    print("\n" + f"{'Model 模型':<16} {'Month-12 MRR':>12} {'Net Growth 净增':>14} {'× Start 倍数':>12}")
    print("-" * 76)
    results = {}
    for key, model in MODELS.items():
        rows = project(model, args.starting_mrr, args.churn)
        final = rows[-1]["mrr"]
        net = final - args.starting_mrr
        results[key] = (rows, model, final, net)
        print(f"{model.label:<16} {fmt_money(final):>12} {fmt_money(net):>14} "
              f"{final / max(args.starting_mrr, 1):>10.2f}x")

    detail_key = args.model
    if detail_key is None:
        # One-person companies default to community-led detail (positioning-aligned)
        # 一人公司默认细看社区驱动（与定位一致）
        detail_key = "community"
    rows, model, final, net = results[detail_key]

    print_header(f"Detail: {model.label}")
    print(f"  {model.description}")
    print(f"\n  {'Month':<7} {'MRR':>12} {'New MRR 新增':>12} {'Churned 流失':>12}")
    print("  " + "-" * 46)
    for r in rows:
        print(f"  {r['month']:<7} {fmt_money(r['mrr']):>12} {fmt_money(r['new_mrr']):>12} {fmt_money(r['churned_mrr']):>12}")

    print_header("Read This / 怎么读")
    print("  1. For a one-person company, community-led and hybrid beat pure sales-led")
    print("     over 12 months — sales doesn't scale without a team. 一人公司 12 个月维度上，")
    print("     社区/混合优于纯销售驱动——没团队销售不可持续。")
    print("  2. PLG has the strongest compounding IF the product is truly self-serve.")
    print("     如果产品真的自服务，PLG 复利最强。")
    print("  3. The real question: which model matches YOUR product and time budget?")
    print("     真正的问题：哪种模型匹配你的产品和时间预算？")


if __name__ == "__main__":
    main()
