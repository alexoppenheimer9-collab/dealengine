"""
Deal Data Model
===============
Standardized record for a single multifamily acquisition deal.
Mirrors Section 1-3 of the V0.1 build spec.

Every field can carry an optional `source` string (e.g. "OM p.14") so the
dashboard can cite where a number came from (Section 12 of the spec).
"""

from dataclasses import dataclass, field
from typing import Optional, Dict


def _src(d: Dict[str, str], key: str) -> Optional[str]:
    return d.get(key) if d else None


@dataclass
class Property:
    name: str
    address: str
    property_type: str = "Multifamily"
    units: int = 0
    sf: float = 0
    year_built: int = 0
    stories: int = 0
    occupancy_pct: float = 0.0          # physical occupancy, e.g. 0.93
    asking_price: float = 0.0
    sources: Dict[str, str] = field(default_factory=dict)

    @property
    def price_per_unit(self) -> float:
        return self.asking_price / self.units if self.units else 0.0

    @property
    def price_per_sf(self) -> float:
        return self.asking_price / self.sf if self.sf else 0.0


@dataclass
class Revenue:
    gross_potential_rent: float
    other_income: float
    vacancy_loss: float          # positive number, will be subtracted
    actual_rental_income: Optional[float] = None
    sources: Dict[str, str] = field(default_factory=dict)

    @property
    def effective_gross_income(self) -> float:
        base = self.actual_rental_income if self.actual_rental_income is not None else self.gross_potential_rent
        return base + self.other_income - self.vacancy_loss


@dataclass
class Expenses:
    property_taxes: float
    insurance: float
    utilities: float
    repairs_maintenance: float
    management: float
    payroll: float
    general_admin: float
    other: float
    sources: Dict[str, str] = field(default_factory=dict)

    @property
    def total(self) -> float:
        return (self.property_taxes + self.insurance + self.utilities +
                self.repairs_maintenance + self.management + self.payroll +
                self.general_admin + self.other)


@dataclass
class AcquisitionCosts:
    closing_costs: float = 0.0
    financing_fees: float = 0.0
    initial_capex: float = 0.0
    acquisition_fee: float = 0.0
    working_capital: float = 0.0
    reserves: float = 0.0

    @property
    def total(self) -> float:
        return (self.closing_costs + self.financing_fees + self.initial_capex +
                self.acquisition_fee + self.working_capital + self.reserves)


@dataclass
class Financing:
    """A financing assumption set. Keep Broker vs Investor separate (Section 2)."""
    purchase_price: float
    ltv: float               # e.g. 0.70
    interest_rate: float     # e.g. 0.065
    amortization_years: int = 30
    term_years: int = 5

    @property
    def loan_amount(self) -> float:
        return self.purchase_price * self.ltv

    @property
    def monthly_rate(self) -> float:
        return self.interest_rate / 12

    @property
    def n_payments(self) -> int:
        return self.amortization_years * 12

    @property
    def monthly_payment(self) -> float:
        r, n, p = self.monthly_rate, self.n_payments, self.loan_amount
        if r == 0:
            return p / n
        return p * (r * (1 + r) ** n) / ((1 + r) ** n - 1)

    @property
    def annual_debt_service(self) -> float:
        return self.monthly_payment * 12

    def loan_balance_after(self, years: int) -> float:
        """Remaining principal balance after `years` of full amortized payments."""
        r, n, p, m = self.monthly_rate, self.n_payments, self.loan_amount, self.monthly_payment
        k = years * 12
        if r == 0:
            return max(p - m * k, 0)
        bal = p * (1 + r) ** k - m * (((1 + r) ** k - 1) / r)
        return max(bal, 0)


@dataclass
class CaseAssumptions:
    """A named projection scenario — e.g. 'Broker Case' or 'Our Base Case' (Section 7)."""
    label: str
    rent_growth: float
    expense_growth: float
    exit_cap_rate: float
    vacancy_pct: float
    selling_costs_pct: float = 0.02
    hold_years: int = 5


@dataclass
class InvestmentBox:
    """An investor's personal deal criteria (Section 10)."""
    investor_name: str
    asset_types: tuple = ("Multifamily",)
    unit_range: tuple = (5, 100)
    markets: tuple = ("CT", "NY", "MA")
    purchase_range: tuple = (2_000_000, 20_000_000)
    min_cap_rate: float = 0.06
    min_irr: float = 0.15
    min_coc: float = 0.06
    min_dscr: float = 1.25
    max_ltv: float = 0.75


@dataclass
class Deal:
    property: Property
    revenue: Revenue
    expenses: Expenses
    acquisition_costs: AcquisitionCosts

    @property
    def noi(self) -> float:
        return self.revenue.effective_gross_income - self.expenses.total

    @property
    def cap_rate(self) -> float:
        return self.noi / self.property.asking_price if self.property.asking_price else 0.0

    @property
    def total_project_cost(self) -> float:
        return self.property.asking_price + self.acquisition_costs.total
