"""
Deal Score
==========
100-point score, broken into: Returns (30), Debt (20), Operations (20),
Assumption Risk (20), Deal Quality (10) — Section 9.

Scored relative to the investor's InvestmentBox (Section 10), so the
output isn't just "72/100" but "72/100 — WATCH, fails your IRR hurdle
but meets DSCR and cap rate."
"""

import math
from dataclasses import dataclass
from typing import List, Tuple

from deal_model import Deal, InvestmentBox
from underwriting import UnderwritingResult
from break_the_deal import Flag


def _scale(value: float, min_ok: float, target_good: float, max_points: float) -> float:
    """Linear ramp: 0 pts at/below min_ok, max_points at/above target_good.
    A nan input (e.g. an undefined IRR on a deal with no cash-flow sign change)
    scores as 0, the same as any other value at/below the floor — never nan."""
    if math.isnan(value):
        return 0.0
    if value <= min_ok:
        return 0.0
    if value >= target_good:
        return max_points
    return max_points * (value - min_ok) / (target_good - min_ok)


@dataclass
class ScoreBreakdown:
    total: float
    returns_pts: float
    debt_pts: float
    operations_pts: float
    assumption_risk_pts: float
    deal_quality_pts: float
    verdict: str
    box_failures: List[str]
    box_passes: List[str]


def score_deal(deal: Deal, our_case_result: UnderwritingResult, ltv: float,
               year1_dscr: float, debt_yield: float, flags: List[Flag],
               noi_margin: float, revenue_growth: float, expense_ratio: float,
               price_per_unit: float, price_per_unit_market_avg: float,
               box: InvestmentBox) -> ScoreBreakdown:

    # --- Returns (30) ---
    irr_pts = _scale(our_case_result.irr, box.min_irr - 0.05, box.min_irr + 0.03, 15)
    coc_pts = _scale(our_case_result.avg_cash_on_cash, box.min_coc - 0.03, box.min_coc + 0.03, 10)
    eq_mult_pts = _scale(our_case_result.equity_multiple, 1.3, 2.0, 5)
    returns_pts = irr_pts + coc_pts + eq_mult_pts

    # --- Debt (20) ---
    dscr_pts = _scale(year1_dscr, 1.10, box.min_dscr + 0.10, 10)
    ltv_pts = 5.0 if ltv <= box.max_ltv else max(0.0, 5.0 - (ltv - box.max_ltv) * 100)
    debt_yield_pts = _scale(debt_yield, 0.06, 0.10, 5)
    debt_pts = dscr_pts + ltv_pts + debt_yield_pts

    # --- Operations (20) ---
    occ_pts = _scale(deal.property.occupancy_pct, 0.85, 0.95, 5)
    noi_margin_pts = _scale(noi_margin, 0.40, 0.60, 5)
    rev_growth_pts = _scale(revenue_growth, 0.0, 0.04, 5)
    expense_ratio_pts = _scale(1 - expense_ratio, 0.35, 0.55, 5)  # lower expense ratio = better
    operations_pts = occ_pts + noi_margin_pts + rev_growth_pts + expense_ratio_pts

    # --- Assumption Risk (20) — deduct for red/yellow flags on assumption-related rules ---
    assumption_rules = {"aggressive_rent_growth", "exit_cap_compression", "capex", "expense_anomaly"}
    assumption_risk_pts = 20.0
    for f in flags:
        if f.rule in assumption_rules:
            assumption_risk_pts -= 5.0 if f.severity == "red" else 2.5
    assumption_risk_pts = max(0.0, assumption_risk_pts)

    # --- Deal Quality (10) ---
    price_quality_pts = 5.0 if price_per_unit <= price_per_unit_market_avg else max(
        0.0, 5.0 - (price_per_unit / price_per_unit_market_avg - 1) * 20)
    market_pts = 5.0  # placeholder until a real market-comp engine exists
    deal_quality_pts = price_quality_pts + market_pts

    total = returns_pts + debt_pts + operations_pts + assumption_risk_pts + deal_quality_pts

    # --- Investment Box gate check ---
    box_failures, box_passes = [], []

    def _check(label, ok, detail):
        (box_passes if ok else box_failures).append(f"{label}: {detail}")

    _check("IRR", our_case_result.irr >= box.min_irr,
           f"{our_case_result.irr:.1%} vs {box.min_irr:.0%} required")
    _check("Cash-on-Cash", our_case_result.avg_cash_on_cash >= box.min_coc,
           f"{our_case_result.avg_cash_on_cash:.1%} vs {box.min_coc:.0%} required")
    _check("DSCR", year1_dscr >= box.min_dscr,
           f"{year1_dscr:.2f}x vs {box.min_dscr:.2f}x required")
    _check("LTV", ltv <= box.max_ltv, f"{ltv:.0%} vs {box.max_ltv:.0%} max")
    _check("Units", box.unit_range[0] <= deal.property.units <= box.unit_range[1],
           f"{deal.property.units} units vs {box.unit_range[0]}-{box.unit_range[1]} range")
    _check("Price", box.purchase_range[0] <= deal.property.asking_price <= box.purchase_range[1],
           f"${deal.property.asking_price:,.0f} vs ${box.purchase_range[0]:,.0f}-${box.purchase_range[1]:,.0f} range")

    if box_failures:
        verdict = "PASS" if total < 50 else "WATCH"
    else:
        verdict = "PURSUE" if total >= 70 else "WATCH"

    return ScoreBreakdown(
        total=round(total, 1),
        returns_pts=round(returns_pts, 1),
        debt_pts=round(debt_pts, 1),
        operations_pts=round(operations_pts, 1),
        assumption_risk_pts=round(assumption_risk_pts, 1),
        deal_quality_pts=round(deal_quality_pts, 1),
        verdict=verdict,
        box_failures=box_failures,
        box_passes=box_passes,
    )
