"""
Scenario deals for stress-testing the engine end-to-end.

Each scenario returns (Deal, broker_financing, investor_financing, broker_case,
base_case, InvestmentBox) so main.py's pipeline can run unmodified against any
of them. Scenarios span: a realistic strong deal, a marginal/watch deal, a
distressed deal, and edge cases (all-cash, over-leveraged, outside-the-box).
"""

from deal_model import (
    Property, Revenue, Expenses, AcquisitionCosts, Financing,
    CaseAssumptions, InvestmentBox,
)
from deal_model import Deal

ALEX_BOX = InvestmentBox(investor_name="Alex")


def _package(prop, revenue, expenses, acq, broker_ltv, broker_rate, investor_ltv,
             investor_rate, broker_case, base_case, box=ALEX_BOX):
    deal = Deal(property=prop, revenue=revenue, expenses=expenses, acquisition_costs=acq)
    broker_fin = Financing(purchase_price=prop.asking_price, ltv=broker_ltv,
                            interest_rate=broker_rate, amortization_years=30, term_years=5)
    investor_fin = Financing(purchase_price=prop.asking_price, ltv=investor_ltv,
                              interest_rate=investor_rate, amortization_years=30, term_years=5)
    return deal, broker_fin, investor_fin, broker_case, base_case, box


def scenario_strong_realistic():
    """A genuinely solid Northeast multifamily deal at a realistic ~5.8% cap rate."""
    prop = Property(name="Maple Ridge Apartments", address="New Haven, CT", units=60,
                     sf=54_000, year_built=2001, occupancy_pct=0.95, asking_price=9_800_000)
    revenue = Revenue(gross_potential_rent=1_260_000, actual_rental_income=1_197_000,
                       other_income=72_000, vacancy_loss=63_000)
    expenses = Expenses(property_taxes=145_000, insurance=48_000, utilities=70_000,
                         repairs_maintenance=55_000, management=48_000, payroll=0,
                         general_admin=18_000, other=15_000)
    acq = AcquisitionCosts(closing_costs=147_000, financing_fees=48_000, initial_capex=150_000,
                            acquisition_fee=98_000, working_capital=20_000, reserves=40_000)
    broker_case = CaseAssumptions("Broker Case", 0.035, 0.025, 0.055, 0.05)
    base_case = CaseAssumptions("Our Base Case", 0.025, 0.03, 0.06, 0.06)
    return _package(prop, revenue, expenses, acq, 0.65, 0.0625, 0.70, 0.0675, broker_case, base_case)


def scenario_marginal_watch():
    """Meets some hurdles, misses others — should land as WATCH, not PURSUE."""
    prop = Property(name="Elm Court", address="Springfield, MA", units=32, sf=28_000,
                     year_built=1975, occupancy_pct=0.89, asking_price=4_400_000)
    revenue = Revenue(gross_potential_rent=560_000, actual_rental_income=520_000,
                       other_income=20_000, vacancy_loss=40_000)
    expenses = Expenses(property_taxes=70_000, insurance=32_000, utilities=45_000,
                         repairs_maintenance=40_000, management=26_000, payroll=15_000,
                         general_admin=10_000, other=8_000)
    acq = AcquisitionCosts(closing_costs=66_000, financing_fees=24_000, initial_capex=180_000,
                            acquisition_fee=44_000, working_capital=10_000, reserves=25_000)
    broker_case = CaseAssumptions("Broker Case", 0.04, 0.02, 0.055, 0.05)
    base_case = CaseAssumptions("Our Base Case", 0.02, 0.035, 0.065, 0.08)
    return _package(prop, revenue, expenses, acq, 0.68, 0.065, 0.72, 0.07, broker_case, base_case)


def scenario_distressed():
    """Expenses exceed revenue growth, thin/negative margins — should fail hard,
    and exercises the nan-IRR / negative-NOI path end to end."""
    prop = Property(name="Riverside Commons", address="Bridgeport, CT", units=40, sf=36_000,
                     year_built=1965, occupancy_pct=0.78, asking_price=5_000_000)
    revenue = Revenue(gross_potential_rent=520_000, actual_rental_income=420_000,
                       other_income=10_000, vacancy_loss=100_000)
    expenses = Expenses(property_taxes=90_000, insurance=60_000, utilities=80_000,
                         repairs_maintenance=90_000, management=30_000, payroll=20_000,
                         general_admin=12_000, other=20_000)
    acq = AcquisitionCosts(closing_costs=75_000, financing_fees=30_000, initial_capex=500_000,
                            acquisition_fee=50_000, working_capital=15_000, reserves=60_000)
    broker_case = CaseAssumptions("Broker Case", 0.05, 0.015, 0.05, 0.04)
    base_case = CaseAssumptions("Our Base Case", 0.015, 0.04, 0.07, 0.10)
    return _package(prop, revenue, expenses, acq, 0.70, 0.07, 0.75, 0.075, broker_case, base_case)


def scenario_all_cash():
    """LTV = 0 edge case — exercises the infinite-DSCR / infinite-debt-yield path."""
    prop = Property(name="Cash Buyer Special", address="Stamford, CT", units=24, sf=20_000,
                     year_built=1995, occupancy_pct=0.96, asking_price=3_200_000)
    revenue = Revenue(gross_potential_rent=420_000, actual_rental_income=404_000,
                       other_income=15_000, vacancy_loss=21_000)
    expenses = Expenses(property_taxes=48_000, insurance=18_000, utilities=25_000,
                         repairs_maintenance=20_000, management=18_000, payroll=0,
                         general_admin=6_000, other=5_000)
    acq = AcquisitionCosts(closing_costs=48_000, financing_fees=0, initial_capex=60_000,
                            acquisition_fee=32_000, working_capital=8_000, reserves=15_000)
    broker_case = CaseAssumptions("Broker Case", 0.03, 0.025, 0.06, 0.05)
    base_case = CaseAssumptions("Our Base Case", 0.025, 0.03, 0.065, 0.06)
    # both broker and investor pay all cash
    return _package(prop, revenue, expenses, acq, 0.0, 0.0, 0.0, 0.0, broker_case, base_case)


def scenario_outside_box_too_big():
    """200 units, $28M — outside Alex's box on both unit count and price."""
    prop = Property(name="Metro Gardens", address="Worcester, MA", units=200, sf=180_000,
                     year_built=2010, occupancy_pct=0.94, asking_price=28_000_000)
    revenue = Revenue(gross_potential_rent=4_200_000, actual_rental_income=4_050_000,
                       other_income=210_000, vacancy_loss=210_000)
    expenses = Expenses(property_taxes=480_000, insurance=160_000, utilities=240_000,
                         repairs_maintenance=180_000, management=170_000, payroll=140_000,
                         general_admin=60_000, other=40_000)
    acq = AcquisitionCosts(closing_costs=420_000, financing_fees=140_000, initial_capex=300_000,
                            acquisition_fee=280_000, working_capital=50_000, reserves=100_000)
    broker_case = CaseAssumptions("Broker Case", 0.03, 0.02, 0.05, 0.05)
    base_case = CaseAssumptions("Our Base Case", 0.025, 0.03, 0.06, 0.06)
    return _package(prop, revenue, expenses, acq, 0.65, 0.06, 0.65, 0.065, broker_case, base_case)


def scenario_over_leveraged():
    """95% LTV — should trigger a DSCR red flag and a low LTV score even if
    the underlying property is fine."""
    prop = Property(name="Overleveraged Terrace", address="Waterbury, CT", units=36,
                     sf=32_000, year_built=1998, occupancy_pct=0.92, asking_price=4_800_000)
    revenue = Revenue(gross_potential_rent=600_000, actual_rental_income=576_000,
                       other_income=24_000, vacancy_loss=30_000)
    expenses = Expenses(property_taxes=72_000, insurance=30_000, utilities=42_000,
                         repairs_maintenance=36_000, management=30_000, payroll=10_000,
                         general_admin=9_000, other=6_000)
    acq = AcquisitionCosts(closing_costs=72_000, financing_fees=45_000, initial_capex=100_000,
                            acquisition_fee=48_000, working_capital=10_000, reserves=20_000)
    broker_case = CaseAssumptions("Broker Case", 0.03, 0.025, 0.06, 0.05)
    base_case = CaseAssumptions("Our Base Case", 0.025, 0.03, 0.065, 0.06)
    return _package(prop, revenue, expenses, acq, 0.90, 0.075, 0.95, 0.08, broker_case, base_case)


ALL_SCENARIOS = {
    "Strong (realistic cap rate)": scenario_strong_realistic,
    "Marginal / Watch": scenario_marginal_watch,
    "Distressed": scenario_distressed,
    "All-cash (LTV=0)": scenario_all_cash,
    "Outside box (too big)": scenario_outside_box_too_big,
    "Over-leveraged (95% LTV)": scenario_over_leveraged,
}
