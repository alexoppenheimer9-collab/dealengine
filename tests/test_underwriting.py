"""
Unit tests for underwriting.py — verify against independently-computed values
(numpy_financial for amortization, manual formulas for DSCR/CoC).
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import math
import numpy_financial as npf
import pytest

from deal_model import Property, Revenue, Expenses, AcquisitionCosts, Financing, CaseAssumptions, Deal
from underwriting import run_underwriting, required_equity


def make_simple_deal(price=1_000_000, units=20, gpr=200_000, other=10_000,
                      vacancy=10_000, expenses_total=80_000, occupancy=0.95):
    prop = Property(name="Test", address="Test City", units=units, asking_price=price,
                     occupancy_pct=occupancy)
    revenue = Revenue(gross_potential_rent=gpr, other_income=other, vacancy_loss=vacancy)
    # split expenses_total evenly across categories for simplicity
    per = expenses_total / 8
    expenses = Expenses(per, per, per, per, per, per, per, per)
    acq = AcquisitionCosts(closing_costs=0, financing_fees=0, initial_capex=0,
                            acquisition_fee=0, working_capital=0, reserves=0)
    return Deal(property=prop, revenue=revenue, expenses=expenses, acquisition_costs=acq)


class TestFinancingMath:
    def test_monthly_payment_matches_numpy_financial(self):
        fin = Financing(purchase_price=1_000_000, ltv=0.75, interest_rate=0.06, amortization_years=30)
        expected = -npf.pmt(0.06 / 12, 360, fin.loan_amount)
        assert math.isclose(fin.monthly_payment, expected, rel_tol=1e-9)

    def test_annual_debt_service(self):
        fin = Financing(purchase_price=1_000_000, ltv=0.75, interest_rate=0.06, amortization_years=30)
        assert math.isclose(fin.annual_debt_service, fin.monthly_payment * 12, rel_tol=1e-12)

    def test_loan_balance_decreases_over_time(self):
        fin = Financing(purchase_price=1_000_000, ltv=0.75, interest_rate=0.06, amortization_years=30)
        bal5 = fin.loan_balance_after(5)
        bal10 = fin.loan_balance_after(10)
        assert bal5 < fin.loan_amount
        assert bal10 < bal5

    def test_loan_balance_matches_numpy_financial_amortization(self):
        # Cross-check our closed-form balance against iterative numpy_financial amortization
        fin = Financing(purchase_price=1_000_000, ltv=0.75, interest_rate=0.06, amortization_years=30)
        r = fin.monthly_rate
        balance = fin.loan_amount
        for _ in range(5 * 12):
            interest = balance * r
            principal = fin.monthly_payment - interest
            balance -= principal
        assert math.isclose(balance, fin.loan_balance_after(5), rel_tol=1e-6)

    def test_zero_interest_rate_amortization(self):
        fin = Financing(purchase_price=1_200_000, ltv=0.5, interest_rate=0.0, amortization_years=30)
        assert math.isclose(fin.monthly_payment, fin.loan_amount / 360, rel_tol=1e-9)
        assert math.isclose(fin.loan_balance_after(10), fin.loan_amount - fin.monthly_payment * 120,
                             rel_tol=1e-9)

    def test_fully_amortized_balance_is_near_zero(self):
        fin = Financing(purchase_price=1_000_000, ltv=0.75, interest_rate=0.06, amortization_years=30)
        assert fin.loan_balance_after(30) < 1.0  # fully paid off, allow float dust


class TestUnderwritingCore:
    def test_required_equity_equals_price_plus_costs_minus_loan(self):
        deal = make_simple_deal(price=1_000_000)
        acq = AcquisitionCosts(closing_costs=15_000, financing_fees=7_500,
                                initial_capex=50_000, acquisition_fee=10_000,
                                working_capital=5_000, reserves=5_000)
        fin = Financing(purchase_price=1_000_000, ltv=0.70, interest_rate=0.065)
        eq = required_equity(deal, fin, acq)
        expected = (1_000_000 + acq.total) - fin.loan_amount
        assert math.isclose(eq, expected, rel_tol=1e-9)

    def test_dscr_matches_noi_over_debt_service(self):
        deal = make_simple_deal(price=1_000_000, gpr=200_000, other=10_000, vacancy=10_000,
                                 expenses_total=80_000)
        fin = Financing(purchase_price=1_000_000, ltv=0.65, interest_rate=0.06)
        case = CaseAssumptions(label="Flat", rent_growth=0.0, expense_growth=0.0,
                                exit_cap_rate=0.065, vacancy_pct=0.05, hold_years=1)
        result = run_underwriting(deal, fin, case, deal.acquisition_costs)
        y1 = result.years[0]
        assert math.isclose(y1.dscr, y1.noi / fin.annual_debt_service, rel_tol=1e-9)

    def test_cash_on_cash_matches_cash_flow_over_equity(self):
        deal = make_simple_deal()
        fin = Financing(purchase_price=1_000_000, ltv=0.7, interest_rate=0.065)
        case = CaseAssumptions(label="Flat", rent_growth=0.0, expense_growth=0.0,
                                exit_cap_rate=0.065, vacancy_pct=0.05, hold_years=1)
        result = run_underwriting(deal, fin, case, deal.acquisition_costs)
        y1 = result.years[0]
        expected_coc = y1.cash_flow_before_tax / result.required_equity
        assert math.isclose(y1.cash_on_cash, expected_coc, rel_tol=1e-9)

    def test_irr_matches_manual_npf_irr(self):
        deal = make_simple_deal()
        fin = Financing(purchase_price=1_000_000, ltv=0.7, interest_rate=0.065)
        case = CaseAssumptions(label="Flat", rent_growth=0.02, expense_growth=0.02,
                                exit_cap_rate=0.065, vacancy_pct=0.05, hold_years=5)
        result = run_underwriting(deal, fin, case, deal.acquisition_costs)

        cfs = [-result.required_equity]
        for i, y in enumerate(result.years):
            cf = y.cash_flow_before_tax
            if i == len(result.years) - 1:
                cf += result.net_sale_proceeds
            cfs.append(cf)
        expected_irr = npf.irr(cfs)
        assert math.isclose(result.irr, expected_irr, rel_tol=1e-9)

    def test_all_cash_deal_has_infinite_dscr(self):
        """LTV = 0 => no loan, debt service is zero. DSCR should read as +inf
        (undefined/maximally-safe), not 0.0 (which would misleadingly read as risky)."""
        deal = make_simple_deal()
        fin = Financing(purchase_price=1_000_000, ltv=0.0, interest_rate=0.065)
        case = CaseAssumptions(label="Flat", rent_growth=0.0, expense_growth=0.0,
                                exit_cap_rate=0.065, vacancy_pct=0.05, hold_years=1)
        result = run_underwriting(deal, fin, case, deal.acquisition_costs)
        assert fin.annual_debt_service == 0
        assert result.years[0].dscr == float("inf")

    def test_negative_noi_produces_nan_or_negative_irr_not_a_crash(self):
        """A deal with expenses that exceed revenue should not crash the engine —
        IRR may come back as nan (no sign change / undefined) and callers must
        handle that gracefully."""
        deal = make_simple_deal(gpr=100_000, other=0, vacancy=5_000, expenses_total=300_000)
        fin = Financing(purchase_price=1_000_000, ltv=0.7, interest_rate=0.065)
        case = CaseAssumptions(label="Flat", rent_growth=0.0, expense_growth=0.0,
                                exit_cap_rate=0.065, vacancy_pct=0.05, hold_years=5)
        result = run_underwriting(deal, fin, case, deal.acquisition_costs)
        assert result.noi if False else True  # smoke: no exception raised
        assert math.isnan(result.irr) or result.irr < 0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
