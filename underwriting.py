"""
Underwriting Engine
===================
Pure Python/Pandas math. No AI in this file — per Section 4 of the spec,
"This is where we stop relying on AI."

Given a Deal + Financing + CaseAssumptions, produces:
  - Year-by-year revenue / NOI / cash flow / DSCR table
  - Exit proceeds
  - IRR, Equity Multiple, Cash-on-Cash (Year 1 and average)
"""

from dataclasses import dataclass
from typing import List
import numpy_financial as npf

from deal_model import Deal, Financing, CaseAssumptions, AcquisitionCosts


@dataclass
class YearResult:
    year: int
    effective_gross_income: float
    operating_expenses: float
    noi: float
    debt_service: float
    cash_flow_before_tax: float
    dscr: float
    cash_on_cash: float


@dataclass
class UnderwritingResult:
    case_label: str
    required_equity: float
    years: List[YearResult]
    exit_noi: float
    exit_value: float
    selling_costs: float
    loan_balance_at_exit: float
    net_sale_proceeds: float
    total_cash_flow: float
    exit_proceeds_plus_final_cf: float
    irr: float
    equity_multiple: float
    avg_cash_on_cash: float


def required_equity(deal: Deal, financing: Financing, acq_costs: AcquisitionCosts) -> float:
    total_project_cost = deal.property.asking_price + acq_costs.total
    return total_project_cost - financing.loan_amount


def run_underwriting(deal: Deal, financing: Financing, case: CaseAssumptions,
                      acq_costs: AcquisitionCosts) -> UnderwritingResult:
    equity = required_equity(deal, financing, acq_costs)
    annual_debt_service = financing.annual_debt_service

    # Year 1 baseline, using the case's vacancy assumption applied to gross potential rent
    gpr = deal.revenue.gross_potential_rent
    other_income = deal.revenue.other_income
    base_expenses = deal.expenses.total

    years: List[YearResult] = []
    total_cf = 0.0

    year_egi = None
    year_opex = None

    for yr in range(1, case.hold_years + 1):
        # grow rent & expenses forward from year 1
        rent_growth_factor = (1 + case.rent_growth) ** (yr - 1)
        expense_growth_factor = (1 + case.expense_growth) ** (yr - 1)

        gross_rent_yr = gpr * rent_growth_factor
        other_income_yr = other_income * rent_growth_factor
        vacancy_loss_yr = gross_rent_yr * case.vacancy_pct
        egi = gross_rent_yr + other_income_yr - vacancy_loss_yr

        opex = base_expenses * expense_growth_factor
        noi = egi - opex

        cfbt = noi - annual_debt_service
        # All-cash deals (no debt service) have no DSCR concept — use +inf so
        # downstream flag/score logic treats them as maximally safe, not maximally risky.
        dscr = (noi / annual_debt_service) if annual_debt_service else float("inf")
        coc = cfbt / equity if equity else 0.0

        years.append(YearResult(
            year=yr,
            effective_gross_income=egi,
            operating_expenses=opex,
            noi=noi,
            debt_service=annual_debt_service,
            cash_flow_before_tax=cfbt,
            dscr=dscr,
            cash_on_cash=coc,
        ))
        total_cf += cfbt
        year_egi, year_opex = egi, opex

    exit_noi = years[-1].noi * (1 + case.rent_growth)  # forward NOI at sale (Year N+1 convention)
    exit_value = exit_noi / case.exit_cap_rate if case.exit_cap_rate else 0.0
    selling_costs = exit_value * case.selling_costs_pct
    loan_balance = financing.loan_balance_after(case.hold_years)
    net_sale_proceeds = exit_value - selling_costs - loan_balance

    # IRR cash flow series: -equity, cf1, cf2, ..., cf_n + net_sale_proceeds
    cf_series = [-equity]
    for i, y in enumerate(years):
        cf = y.cash_flow_before_tax
        if i == len(years) - 1:
            cf += net_sale_proceeds
        cf_series.append(cf)

    irr = npf.irr(cf_series)
    total_return = sum(cf_series[1:]) + equity  # total cash back (incl. equity return) for multiple
    equity_multiple = (total_cf + net_sale_proceeds) / equity if equity else 0.0
    avg_coc = sum(y.cash_on_cash for y in years) / len(years)

    return UnderwritingResult(
        case_label=case.label,
        required_equity=equity,
        years=years,
        exit_noi=exit_noi,
        exit_value=exit_value,
        selling_costs=selling_costs,
        loan_balance_at_exit=loan_balance,
        net_sale_proceeds=net_sale_proceeds,
        total_cash_flow=total_cf,
        exit_proceeds_plus_final_cf=total_cf + net_sale_proceeds,
        irr=irr if irr is not None else float("nan"),
        equity_multiple=equity_multiple,
        avg_cash_on_cash=avg_coc,
    )
