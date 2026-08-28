"""
Version 0.1 — End-to-end run on a sample deal.

Usage:
    python3 main.py

This uses the "123 Main Street" example numbers from the build spec as the
Version 0.1 test case, standing in for a real OM until one is uploaded and
extracted. Swap `build_sample_deal()` for a real extraction pipeline later.
"""

from deal_model import (
    Property, Revenue, Expenses, AcquisitionCosts, Financing,
    CaseAssumptions, InvestmentBox, Deal,
)
from underwriting import run_underwriting, required_equity
from break_the_deal import run_all_checks
from scoring import score_deal
from broker_questions import generate_broker_questions


def build_sample_deal() -> Deal:
    prop = Property(
        name="123 Main Street",
        address="Hartford, CT",
        property_type="Multifamily",
        units=48,
        sf=42_000,
        year_built=1987,
        stories=4,
        occupancy_pct=0.93,
        asking_price=6_200_000,
        sources={"asking_price": "OM p.3", "occupancy_pct": "OM p.5"},
    )
    revenue = Revenue(
        gross_potential_rent=2_400_000,
        actual_rental_income=2_232_000,
        other_income=180_000,
        vacancy_loss=120_000,
        sources={"gross_potential_rent": "OM p.9", "actual_rental_income": "T-12"},
    )
    expenses = Expenses(
        property_taxes=350_000,
        insurance=110_000,
        utilities=210_000,
        repairs_maintenance=140_000,
        management=115_000,
        payroll=80_000,
        general_admin=45_000,
        other=50_000,
        sources={"insurance": "T-12", "property_taxes": "Tax assessor"},
    )
    acq_costs = AcquisitionCosts(
        closing_costs=93_000,        # ~1.5% of price
        financing_fees=43_400,       # ~1% of loan
        initial_capex=400_000,
        acquisition_fee=62_000,      # ~1% of price
        working_capital=25_000,
        reserves=50_000,
    )
    return Deal(property=prop, revenue=revenue, expenses=expenses, acquisition_costs=acq_costs)


def find_offer_for_target_irr(deal: Deal, base_case_template: CaseAssumptions,
                               investor_financing_template: Financing,
                               target_irr: float, acq_costs: AcquisitionCosts,
                               lo: float = 3_000_000, hi: float = 8_000_000,
                               tolerance: float = 0.001, max_iter: int = 60) -> float:
    """Bisection search: what purchase price hits the investor's target IRR
    under Our Base Case assumptions? Powers 'Recommended Offer' (Section 14)."""

    def irr_at_price(price: float) -> float:
        test_deal = Deal(
            property=Property(**{**deal.property.__dict__, "asking_price": price}),
            revenue=deal.revenue, expenses=deal.expenses,
            acquisition_costs=acq_costs,
        )
        fin = Financing(
            purchase_price=price,
            ltv=investor_financing_template.ltv,
            interest_rate=investor_financing_template.interest_rate,
            amortization_years=investor_financing_template.amortization_years,
            term_years=investor_financing_template.term_years,
        )
        result = run_underwriting(test_deal, fin, base_case_template, acq_costs)
        return result.irr

    for _ in range(max_iter):
        mid = (lo + hi) / 2
        irr = irr_at_price(mid)
        if abs(irr - target_irr) < tolerance:
            return mid
        # IRR decreases as price increases
        if irr > target_irr:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def print_dashboard(deal: Deal, broker_result, base_result, financing: Financing,
                     flags, score, questions, recommended_offer: float):
    p = deal.property
    print("=" * 60)
    print(f"  {p.name.upper()}")
    print(f"  {p.address} • {p.units} Units • {p.property_type}")
    print("=" * 60)
    print(f"\n  {score.total} / 100  —  {score.verdict}\n")
    print(f"  Purchase     ${p.asking_price:,.0f}      Cap Rate     {deal.cap_rate:.2%}")
    print(f"  NOI          ${deal.noi:,.0f}       IRR (ours)   {base_result.irr:.1%}")
    print(f"  DSCR (Yr1)   {base_result.years[0].dscr:.2f}x       CoC (avg)    {base_result.avg_cash_on_cash:.1%}")
    print(f"  Equity Mult  {base_result.equity_multiple:.2f}x      LTV          {financing.ltv:.0%}")

    print("\n" + "-" * 60)
    print("  SCORE BREAKDOWN")
    print("-" * 60)
    print(f"  Returns          {score.returns_pts:>5}/30")
    print(f"  Debt             {score.debt_pts:>5}/20")
    print(f"  Operations       {score.operations_pts:>5}/20")
    print(f"  Assumption Risk  {score.assumption_risk_pts:>5}/20")
    print(f"  Deal Quality     {score.deal_quality_pts:>5}/10")

    if score.box_failures:
        print("\n  ⚠️  Fails investment box on: " + "; ".join(score.box_failures))
    if score.box_passes:
        print("  ✅ Meets: " + "; ".join(score.box_passes))

    print("\n" + "-" * 60)
    print("  BROKER CASE vs OUR BASE CASE")
    print("-" * 60)
    print(f"  {'':18}{'Broker':>12}{'Ours':>12}")
    print(f"  {'IRR':18}{broker_result.irr:>11.1%} {base_result.irr:>11.1%}")
    print(f"  {'Equity Multiple':18}{broker_result.equity_multiple:>10.2f}x {base_result.equity_multiple:>10.2f}x")
    print(f"  {'Avg CoC':18}{broker_result.avg_cash_on_cash:>11.1%} {base_result.avg_cash_on_cash:>11.1%}")

    print("\n" + "-" * 60)
    print("  FLAGS")
    print("-" * 60)
    icons = {"green": "🟢", "yellow": "🟡", "red": "🔴"}
    for f in sorted(flags, key=lambda f: {"red": 0, "yellow": 1, "green": 2}[f.severity]):
        print(f"  {icons[f.severity]} [{f.rule}] {f.message}")

    print("\n" + "-" * 60)
    print("  BROKER QUESTIONS")
    print("-" * 60)
    for i, q in enumerate(questions, 1):
        print(f"  {i}. {q}")

    print("\n" + "-" * 60)
    print("  RECOMMENDED OFFER")
    print("-" * 60)
    print(f"  ${recommended_offer:,.0f}  (price required to hit your {InvestmentBox.__name__}'s IRR hurdle "
          f"under Our Base Case)")

    print("\n" + "-" * 60)
    print("  SOURCE CITATIONS")
    print("-" * 60)
    for field_name, src in {**deal.property.sources, **deal.revenue.sources, **deal.expenses.sources}.items():
        print(f"  {field_name}: {src}")
    print()


def analyze_deal(deal, broker_financing, investor_financing, broker_case, base_case, box,
                  price_per_unit_market_avg=140_000):
    """Runs the full pipeline (underwriting -> flags -> score -> questions -> offer)
    for any deal package. Shared by main.py and scenario/stress-test runners so the
    pipeline logic only lives in one place."""
    broker_result = run_underwriting(deal, broker_financing, broker_case, deal.acquisition_costs)
    base_result = run_underwriting(deal, investor_financing, base_case, deal.acquisition_costs)

    entry_cap = deal.cap_rate
    year1_dscr = base_result.years[0].dscr
    debt_yield = (deal.noi / investor_financing.loan_amount
                  if investor_financing.loan_amount else float("inf"))

    flags = run_all_checks(
        deal=deal, financing=investor_financing,
        broker_rent_growth=broker_case.rent_growth,
        entry_cap=entry_cap, exit_cap=broker_case.exit_cap_rate,
        acq_capex=deal.acquisition_costs.initial_capex,
        year1_dscr=year1_dscr,
    )

    noi_margin = deal.noi / deal.revenue.effective_gross_income if deal.revenue.effective_gross_income else 0.0
    revenue_growth = base_case.rent_growth
    expense_ratio = (deal.expenses.total / deal.revenue.effective_gross_income
                      if deal.revenue.effective_gross_income else 1.0)

    score = score_deal(
        deal=deal, our_case_result=base_result, ltv=investor_financing.ltv,
        year1_dscr=year1_dscr, debt_yield=debt_yield, flags=flags,
        noi_margin=noi_margin, revenue_growth=revenue_growth, expense_ratio=expense_ratio,
        price_per_unit=deal.property.price_per_unit,
        price_per_unit_market_avg=price_per_unit_market_avg,
        box=box,
    )

    questions = generate_broker_questions(flags)

    recommended_offer = find_offer_for_target_irr(
        deal=deal, base_case_template=base_case, investor_financing_template=investor_financing,
        target_irr=box.min_irr, acq_costs=deal.acquisition_costs,
        lo=max(deal.property.asking_price * 0.1, 1), hi=deal.property.asking_price * 4,
    )

    return {
        "broker_result": broker_result,
        "base_result": base_result,
        "flags": flags,
        "score": score,
        "questions": questions,
        "recommended_offer": recommended_offer,
    }


def main():
    deal = build_sample_deal()

    broker_financing = Financing(purchase_price=deal.property.asking_price, ltv=0.65,
                                  interest_rate=0.0625, amortization_years=30, term_years=5)
    investor_financing = Financing(purchase_price=deal.property.asking_price, ltv=0.70,
                                    interest_rate=0.0675, amortization_years=30, term_years=5)

    broker_case = CaseAssumptions(label="Broker Case", rent_growth=0.040, expense_growth=0.020,
                                   exit_cap_rate=0.060, vacancy_pct=0.05)
    base_case = CaseAssumptions(label="Our Base Case", rent_growth=0.025, expense_growth=0.030,
                                 exit_cap_rate=0.065, vacancy_pct=0.07)
    box = InvestmentBox(investor_name="Alex")

    r = analyze_deal(deal, broker_financing, investor_financing, broker_case, base_case, box)

    print_dashboard(deal, r["broker_result"], r["base_result"], investor_financing,
                     r["flags"], r["score"], r["questions"], r["recommended_offer"])


if __name__ == "__main__":
    main()
