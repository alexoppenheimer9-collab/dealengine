"""
Break the Deal Engine
======================
Rules-based anomaly / risk detection (Section 8). No AI — deterministic rules
against benchmarks and the deal's own numbers.

Each Flag has:
  - severity: "green" | "yellow" | "red"
  - rule: short rule name
  - message: human-readable explanation
"""

from dataclasses import dataclass
from typing import List, Optional

from deal_model import Deal, Financing
from underwriting import UnderwritingResult


@dataclass
class Flag:
    severity: str   # "green" | "yellow" | "red"
    rule: str
    message: str


# --- Simple configurable benchmarks (swap for real market comps later) ---
BENCHMARK_EXPENSE_PER_UNIT = 6000.0        # annual opex/unit floor before flagging
MARKET_RENT_GROWTH = 0.03                  # "market" long-run rent growth
MIN_OCCUPANCY = 0.90
CAPEX_PER_UNIT_PER_YEAR_BENCHMARK = 300.0  # rough reserve benchmark for aging stock


def check_expense_anomaly(deal: Deal) -> Optional[Flag]:
    if not deal.property.units:
        return None
    expense_per_unit = deal.expenses.total / deal.property.units
    if expense_per_unit < BENCHMARK_EXPENSE_PER_UNIT * 0.85:
        return Flag("yellow", "expense_anomaly",
                     f"Operating expenses (${expense_per_unit:,.0f}/unit) are well below the "
                     f"${BENCHMARK_EXPENSE_PER_UNIT:,.0f}/unit benchmark. Expenses may be understated.")
    return None


def check_aggressive_rent_growth(broker_rent_growth: float) -> Optional[Flag]:
    if broker_rent_growth > MARKET_RENT_GROWTH + 0.01:
        return Flag("yellow", "aggressive_rent_growth",
                     f"Broker rent growth assumption ({broker_rent_growth:.1%}) exceeds market "
                     f"({MARKET_RENT_GROWTH:.1%}) by more than 1 point.")
    return None


def check_dscr(dscr: float) -> Flag:
    if dscr < 1.25:
        return Flag("red", "dscr", f"DSCR of {dscr:.2f}x is below 1.25x — debt risk.")
    elif dscr < 1.35:
        return Flag("yellow", "dscr", f"DSCR of {dscr:.2f}x is in the 1.25x-1.35x watch range.")
    return Flag("green", "dscr", f"DSCR of {dscr:.2f}x is strong (>1.35x).")


def check_occupancy(deal: Deal) -> Optional[Flag]:
    if deal.property.occupancy_pct < MIN_OCCUPANCY:
        return Flag("yellow", "occupancy",
                     f"Physical occupancy ({deal.property.occupancy_pct:.1%}) is below the "
                     f"{MIN_OCCUPANCY:.0%} threshold.")
    return None


def check_exit_cap(entry_cap: float, exit_cap: float) -> Optional[Flag]:
    if exit_cap < entry_cap:
        return Flag("red", "exit_cap_compression",
                     f"Broker assumes cap-rate compression: entry {entry_cap:.2%} -> exit {exit_cap:.2%}.")
    return None


def check_capex(acq_capex: float, units: int, hold_years: int = 5) -> Optional[Flag]:
    if not units:
        return None
    capex_per_unit_per_year = acq_capex / units / max(hold_years, 1)
    if capex_per_unit_per_year < CAPEX_PER_UNIT_PER_YEAR_BENCHMARK * 0.5:
        return Flag("yellow", "capex",
                     f"Projected CapEx (${capex_per_unit_per_year:,.0f}/unit/yr) looks low relative "
                     f"to property age/condition benchmarks.")
    return None


def run_all_checks(deal: Deal, financing: Financing, broker_rent_growth: float,
                    entry_cap: float, exit_cap: float, acq_capex: float,
                    year1_dscr: float) -> List[Flag]:
    flags: List[Flag] = []
    for f in [
        check_expense_anomaly(deal),
        check_aggressive_rent_growth(broker_rent_growth),
        check_dscr(year1_dscr),
        check_occupancy(deal),
        check_exit_cap(entry_cap, exit_cap),
        check_capex(acq_capex, deal.property.units),
    ]:
        if f is not None:
            flags.append(f)
    return flags
