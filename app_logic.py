"""
App logic — separated from app.py's Streamlit UI code so it can be imported
and unit-tested without a running Streamlit script context.

Functions here take a plain dict-like `state` object (Streamlit's
st.session_state satisfies this interface, as does a plain dict).
"""
import math
from datetime import date

from deal_model import (
    Property, Revenue, Expenses, AcquisitionCosts, Financing,
    CaseAssumptions, InvestmentBox, Deal,
)
from scenarios import ALL_SCENARIOS

DEFAULTS = {
    # Property
    "name": "123 Main Street", "address": "Hartford, CT", "property_type": "Multifamily",
    "units": 48, "sf": 42_000, "year_built": 1987, "stories": 4, "occupancy_pct": 93.0,
    "asking_price": 6_200_000,
    # Revenue
    "gross_potential_rent": 2_400_000, "actual_rental_income": 2_232_000,
    "other_income": 180_000, "vacancy_loss": 120_000,
    # Expenses
    "property_taxes": 350_000, "insurance": 110_000, "utilities": 210_000,
    "repairs_maintenance": 140_000, "management": 115_000, "payroll": 80_000,
    "general_admin": 45_000, "other_expense": 50_000,
    # Acquisition costs
    "closing_costs": 93_000, "financing_fees": 43_400, "initial_capex": 400_000,
    "acquisition_fee": 62_000, "working_capital": 25_000, "reserves": 50_000,
    # Broker financing
    "broker_ltv": 65.0, "broker_rate": 6.25,
    # Investor financing
    "investor_ltv": 70.0, "investor_rate": 6.75,
    "amortization_years": 30, "term_years": 5,
    # Broker case
    "broker_rent_growth": 4.0, "broker_expense_growth": 2.0,
    "broker_exit_cap": 6.0, "broker_vacancy": 5.0,
    # Base case
    "base_rent_growth": 2.5, "base_expense_growth": 3.0,
    "base_exit_cap": 6.5, "base_vacancy": 7.0,
    "hold_years": 5, "selling_costs_pct": 2.0,
    # Investment box
    "investor_name": "Alex", "box_min_units": 5, "box_max_units": 100,
    "box_min_price": 2_000_000, "box_max_price": 20_000_000,
    "box_min_cap": 6.0, "box_min_irr": 15.0, "box_min_coc": 6.0,
    "box_min_dscr": 1.25, "box_max_ltv": 75.0,
    # Market comp placeholder
    "market_price_per_unit": 140_000,
}


def load_scenario_into_state(state, scenario_name: str):
    """Loads one of scenarios.py's pre-built deals into a state dict."""
    deal, broker_fin, investor_fin, broker_case, base_case, box = ALL_SCENARIOS[scenario_name]()
    p, r, e, a = deal.property, deal.revenue, deal.expenses, deal.acquisition_costs

    updates = {
        "name": p.name, "address": p.address, "property_type": p.property_type,
        "units": p.units, "sf": int(p.sf), "year_built": p.year_built, "stories": p.stories or 1,
        "occupancy_pct": p.occupancy_pct * 100, "asking_price": int(p.asking_price),
        "gross_potential_rent": int(r.gross_potential_rent),
        "actual_rental_income": int(r.actual_rental_income or r.gross_potential_rent),
        "other_income": int(r.other_income), "vacancy_loss": int(r.vacancy_loss),
        "property_taxes": int(e.property_taxes), "insurance": int(e.insurance),
        "utilities": int(e.utilities), "repairs_maintenance": int(e.repairs_maintenance),
        "management": int(e.management), "payroll": int(e.payroll),
        "general_admin": int(e.general_admin), "other_expense": int(e.other),
        "closing_costs": int(a.closing_costs), "financing_fees": int(a.financing_fees),
        "initial_capex": int(a.initial_capex), "acquisition_fee": int(a.acquisition_fee),
        "working_capital": int(a.working_capital), "reserves": int(a.reserves),
        "broker_ltv": broker_fin.ltv * 100, "broker_rate": broker_fin.interest_rate * 100,
        "investor_ltv": investor_fin.ltv * 100, "investor_rate": investor_fin.interest_rate * 100,
        "amortization_years": investor_fin.amortization_years, "term_years": investor_fin.term_years,
        "broker_rent_growth": broker_case.rent_growth * 100,
        "broker_expense_growth": broker_case.expense_growth * 100,
        "broker_exit_cap": broker_case.exit_cap_rate * 100, "broker_vacancy": broker_case.vacancy_pct * 100,
        "base_rent_growth": base_case.rent_growth * 100,
        "base_expense_growth": base_case.expense_growth * 100,
        "base_exit_cap": base_case.exit_cap_rate * 100, "base_vacancy": base_case.vacancy_pct * 100,
        "hold_years": base_case.hold_years, "selling_costs_pct": base_case.selling_costs_pct * 100,
        "investor_name": box.investor_name, "box_min_units": box.unit_range[0],
        "box_max_units": box.unit_range[1], "box_min_price": int(box.purchase_range[0]),
        "box_max_price": int(box.purchase_range[1]), "box_min_cap": box.min_cap_rate * 100,
        "box_min_irr": box.min_irr * 100, "box_min_coc": box.min_coc * 100,
        "box_min_dscr": box.min_dscr, "box_max_ltv": box.max_ltv * 100,
    }
    for k, v in updates.items():
        state[k] = v


def build_objects_from_state(state):
    s = state
    prop = Property(
        name=s["name"], address=s["address"], property_type=s["property_type"],
        units=int(s["units"]), sf=float(s["sf"]), year_built=int(s["year_built"]),
        stories=int(s["stories"]), occupancy_pct=s["occupancy_pct"] / 100,
        asking_price=float(s["asking_price"]),
        sources={"asking_price": "Manual entry", "occupancy_pct": "Manual entry"},
    )
    revenue = Revenue(
        gross_potential_rent=float(s["gross_potential_rent"]),
        actual_rental_income=float(s["actual_rental_income"]),
        other_income=float(s["other_income"]), vacancy_loss=float(s["vacancy_loss"]),
        sources={"gross_potential_rent": "Manual entry"},
    )
    expenses = Expenses(
        property_taxes=float(s["property_taxes"]), insurance=float(s["insurance"]),
        utilities=float(s["utilities"]), repairs_maintenance=float(s["repairs_maintenance"]),
        management=float(s["management"]), payroll=float(s["payroll"]),
        general_admin=float(s["general_admin"]), other=float(s["other_expense"]),
        sources={"insurance": "Manual entry"},
    )
    acq = AcquisitionCosts(
        closing_costs=float(s["closing_costs"]), financing_fees=float(s["financing_fees"]),
        initial_capex=float(s["initial_capex"]), acquisition_fee=float(s["acquisition_fee"]),
        working_capital=float(s["working_capital"]), reserves=float(s["reserves"]),
    )
    deal = Deal(property=prop, revenue=revenue, expenses=expenses, acquisition_costs=acq)

    broker_fin = Financing(
        purchase_price=prop.asking_price, ltv=s["broker_ltv"] / 100,
        interest_rate=s["broker_rate"] / 100, amortization_years=int(s["amortization_years"]),
        term_years=int(s["term_years"]),
    )
    investor_fin = Financing(
        purchase_price=prop.asking_price, ltv=s["investor_ltv"] / 100,
        interest_rate=s["investor_rate"] / 100, amortization_years=int(s["amortization_years"]),
        term_years=int(s["term_years"]),
    )
    broker_case = CaseAssumptions(
        label="Broker Case", rent_growth=s["broker_rent_growth"] / 100,
        expense_growth=s["broker_expense_growth"] / 100, exit_cap_rate=s["broker_exit_cap"] / 100,
        vacancy_pct=s["broker_vacancy"] / 100, selling_costs_pct=s["selling_costs_pct"] / 100,
        hold_years=int(s["hold_years"]),
    )
    base_case = CaseAssumptions(
        label="Our Base Case", rent_growth=s["base_rent_growth"] / 100,
        expense_growth=s["base_expense_growth"] / 100, exit_cap_rate=s["base_exit_cap"] / 100,
        vacancy_pct=s["base_vacancy"] / 100, selling_costs_pct=s["selling_costs_pct"] / 100,
        hold_years=int(s["hold_years"]),
    )
    box = InvestmentBox(
        investor_name=s["investor_name"], unit_range=(int(s["box_min_units"]), int(s["box_max_units"])),
        purchase_range=(float(s["box_min_price"]), float(s["box_max_price"])),
        min_cap_rate=s["box_min_cap"] / 100, min_irr=s["box_min_irr"] / 100,
        min_coc=s["box_min_coc"] / 100, min_dscr=float(s["box_min_dscr"]),
        max_ltv=s["box_max_ltv"] / 100,
    )
    return deal, broker_fin, investor_fin, broker_case, base_case, box


def fmt_pct(x, decimals=1):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    return f"{x:.{decimals}%}"


def fmt_x(x, decimals=2):
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    if isinstance(x, float) and math.isnan(x):
        return "n/a"
    return f"{x:.{decimals}f}x"


def build_memo_markdown(deal, r, investor_fin, box) -> str:
    p = deal.property
    score = r["score"]
    base = r["base_result"]
    broker = r["broker_result"]
    lines = [
        f"# Investment Memo — {p.name}",
        f"_{p.address} • {p.units} units • {p.property_type}_",
        f"_Prepared {date.today().isoformat()} for {box.investor_name}_",
        "",
        f"## Deal Score: {score.total}/100 — {score.verdict}",
        "",
        "## Key Metrics",
        f"- Purchase Price: ${p.asking_price:,.0f}",
        f"- NOI: ${deal.noi:,.0f}",
        f"- Cap Rate: {fmt_pct(deal.cap_rate)}",
        f"- IRR (Our Base Case): {fmt_pct(base.irr)}",
        f"- Cash-on-Cash (avg): {fmt_pct(base.avg_cash_on_cash)}",
        f"- Equity Multiple: {fmt_x(base.equity_multiple)}",
        f"- Year 1 DSCR: {fmt_x(base.years[0].dscr)}",
        f"- LTV: {fmt_pct(investor_fin.ltv, 0)}",
        "",
        "## Score Breakdown",
        f"- Returns: {score.returns_pts}/30",
        f"- Debt: {score.debt_pts}/20",
        f"- Operations: {score.operations_pts}/20",
        f"- Assumption Risk: {score.assumption_risk_pts}/20",
        f"- Deal Quality: {score.deal_quality_pts}/10",
        "",
        "## Investment Box Check",
    ]
    for pass_item in score.box_passes:
        lines.append(f"- ✅ {pass_item}")
    for fail_item in score.box_failures:
        lines.append(f"- ⚠️ {fail_item}")

    lines += [
        "",
        "## Broker Case vs Our Base Case",
        "| Metric | Broker | Ours |",
        "|---|---|---|",
        f"| IRR | {fmt_pct(broker.irr)} | {fmt_pct(base.irr)} |",
        f"| Equity Multiple | {fmt_x(broker.equity_multiple)} | {fmt_x(base.equity_multiple)} |",
        f"| Avg Cash-on-Cash | {fmt_pct(broker.avg_cash_on_cash)} | {fmt_pct(base.avg_cash_on_cash)} |",
        "",
        "## Risk Flags",
    ]
    icons = {"green": "🟢", "yellow": "🟡", "red": "🔴"}
    for f in sorted(r["flags"], key=lambda f: {"red": 0, "yellow": 1, "green": 2}[f.severity]):
        lines.append(f"- {icons[f.severity]} **{f.rule}**: {f.message}")

    lines += ["", "## Broker Questions"]
    for i, q in enumerate(r["questions"], 1):
        lines.append(f"{i}. {q}")

    lines += [
        "",
        "## Recommended Offer",
        f"${r['recommended_offer']:,.0f} — price required to hit {box.investor_name}'s "
        f"{box.min_irr:.0%} IRR hurdle under Our Base Case assumptions.",
        "",
        "---",
        "_Generated by Deal Engine V0.1. Not investment advice — verify all inputs against source documents._",
    ]
    return "\n".join(lines)
