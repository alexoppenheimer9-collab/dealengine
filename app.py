"""
Deal Engine — Streamlit App
============================
Interactive web UI wrapping the tested underwriting engine. Clients can:
  - Load a sample deal or one of the stress-test scenarios as a starting point
  - Edit every input (property, revenue, expenses, financing, assumptions, investment box)
  - Run the full analysis and see the dashboard: score, verdict, broker-vs-base
    comparison, risk flags, generated broker questions, and a recommended offer
  - Download an investment memo (Markdown) of the results

Run locally:    streamlit run app.py
Deploy free:    push this folder to a GitHub repo, then deploy at
                https://share.streamlit.io (Streamlit Community Cloud) —
                clients get a URL, no install required.

Business logic (state defaults, object building, memo text) lives in
app_logic.py so it can be unit-tested without a Streamlit runtime.
"""
import streamlit as st

from main import analyze_deal
from scenarios import ALL_SCENARIOS
from app_logic import (
    DEFAULTS, load_scenario_into_state, build_objects_from_state,
    fmt_pct, fmt_x, build_memo_markdown,
)

st.set_page_config(page_title="Deal Engine — Acquisition Underwriting", layout="wide", page_icon="🏢")

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------------------------------------------------------------------------
# Sidebar — scenario loader + investment box
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🏢 Deal Engine")
    st.caption("Version 0.1 — acquisition underwriting prototype")

    st.subheader("Load a starting point")
    scenario_choice = st.selectbox(
        "Sample deal or scenario",
        ["— keep current inputs —"] + list(ALL_SCENARIOS.keys()),
    )
    if st.button("Load selected", use_container_width=True):
        if scenario_choice != "— keep current inputs —":
            load_scenario_into_state(st.session_state, scenario_choice)
            st.rerun()

    st.divider()
    st.subheader("📎 Upload OM")
    uploaded = st.file_uploader("Offering Memorandum (PDF)", type=["pdf"])
    if uploaded:
        st.info(
            "OM uploaded. Automatic field extraction isn't wired up in this "
            "version yet — enter the numbers below manually using the OM as "
            "your reference, or ask for the extraction pipeline to be built next."
        )

    st.divider()
    st.subheader(f"🎯 {st.session_state['investor_name']}'s Investment Box")
    st.session_state["investor_name"] = st.text_input("Investor name", st.session_state["investor_name"])
    c1, c2 = st.columns(2)
    st.session_state["box_min_units"] = c1.number_input("Min units", value=st.session_state["box_min_units"])
    st.session_state["box_max_units"] = c2.number_input("Max units", value=st.session_state["box_max_units"])
    st.session_state["box_min_price"] = c1.number_input("Min price ($)", value=st.session_state["box_min_price"], step=100_000)
    st.session_state["box_max_price"] = c2.number_input("Max price ($)", value=st.session_state["box_max_price"], step=100_000)
    st.session_state["box_min_cap"] = c1.number_input("Min cap rate (%)", value=st.session_state["box_min_cap"])
    st.session_state["box_min_irr"] = c2.number_input("Min IRR (%)", value=st.session_state["box_min_irr"])
    st.session_state["box_min_coc"] = c1.number_input("Min CoC (%)", value=st.session_state["box_min_coc"])
    st.session_state["box_min_dscr"] = c2.number_input("Min DSCR (x)", value=st.session_state["box_min_dscr"])
    st.session_state["box_max_ltv"] = st.number_input("Max LTV (%)", value=st.session_state["box_max_ltv"])
    st.session_state["market_price_per_unit"] = st.number_input(
        "Market $/unit benchmark", value=st.session_state["market_price_per_unit"], step=5_000)


# ---------------------------------------------------------------------------
# Main — input tabs
# ---------------------------------------------------------------------------
st.title("Acquisition Deal Analyzer")

tab_property, tab_financials, tab_financing, tab_assumptions, tab_dashboard = st.tabs(
    ["Property", "Revenue & Expenses", "Financing", "Case Assumptions", "📊 Dashboard"]
)

with tab_property:
    c1, c2, c3 = st.columns(3)
    st.session_state["name"] = c1.text_input("Property name", st.session_state["name"])
    st.session_state["address"] = c2.text_input("Address", st.session_state["address"])
    st.session_state["property_type"] = c3.text_input("Property type", st.session_state["property_type"])
    c1, c2, c3, c4 = st.columns(4)
    st.session_state["units"] = c1.number_input("Units", value=st.session_state["units"], step=1)
    st.session_state["sf"] = c2.number_input("Square feet", value=st.session_state["sf"], step=1000)
    st.session_state["year_built"] = c3.number_input("Year built", value=st.session_state["year_built"], step=1)
    st.session_state["stories"] = c4.number_input("Stories", value=st.session_state["stories"], step=1)
    c1, c2 = st.columns(2)
    st.session_state["occupancy_pct"] = c1.number_input("Occupancy (%)", value=st.session_state["occupancy_pct"])
    st.session_state["asking_price"] = c2.number_input("Asking price ($)", value=st.session_state["asking_price"], step=50_000)

with tab_financials:
    st.subheader("Revenue")
    c1, c2 = st.columns(2)
    st.session_state["gross_potential_rent"] = c1.number_input("Gross potential rent ($)", value=st.session_state["gross_potential_rent"], step=10_000)
    st.session_state["actual_rental_income"] = c2.number_input("Actual rental income ($)", value=st.session_state["actual_rental_income"], step=10_000)
    st.session_state["other_income"] = c1.number_input("Other income ($)", value=st.session_state["other_income"], step=5_000)
    st.session_state["vacancy_loss"] = c2.number_input("Vacancy loss ($)", value=st.session_state["vacancy_loss"], step=5_000)

    st.subheader("Operating Expenses")
    c1, c2, c3, c4 = st.columns(4)
    st.session_state["property_taxes"] = c1.number_input("Property taxes ($)", value=st.session_state["property_taxes"], step=5_000)
    st.session_state["insurance"] = c2.number_input("Insurance ($)", value=st.session_state["insurance"], step=5_000)
    st.session_state["utilities"] = c3.number_input("Utilities ($)", value=st.session_state["utilities"], step=5_000)
    st.session_state["repairs_maintenance"] = c4.number_input("Repairs & maintenance ($)", value=st.session_state["repairs_maintenance"], step=5_000)
    c1, c2, c3, c4 = st.columns(4)
    st.session_state["management"] = c1.number_input("Management ($)", value=st.session_state["management"], step=5_000)
    st.session_state["payroll"] = c2.number_input("Payroll ($)", value=st.session_state["payroll"], step=5_000)
    st.session_state["general_admin"] = c3.number_input("General/Admin ($)", value=st.session_state["general_admin"], step=1_000)
    st.session_state["other_expense"] = c4.number_input("Other expense ($)", value=st.session_state["other_expense"], step=1_000)

    st.subheader("Acquisition Costs")
    c1, c2, c3 = st.columns(3)
    st.session_state["closing_costs"] = c1.number_input("Closing costs ($)", value=st.session_state["closing_costs"], step=5_000)
    st.session_state["financing_fees"] = c2.number_input("Financing fees ($)", value=st.session_state["financing_fees"], step=1_000)
    st.session_state["initial_capex"] = c3.number_input("Initial CapEx ($)", value=st.session_state["initial_capex"], step=10_000)
    c1, c2, c3 = st.columns(3)
    st.session_state["acquisition_fee"] = c1.number_input("Acquisition fee ($)", value=st.session_state["acquisition_fee"], step=1_000)
    st.session_state["working_capital"] = c2.number_input("Working capital ($)", value=st.session_state["working_capital"], step=1_000)
    st.session_state["reserves"] = c3.number_input("Reserves ($)", value=st.session_state["reserves"], step=1_000)

with tab_financing:
    st.caption("Broker vs Investor assumptions are kept separate deliberately — the OM's financing terms rarely match what your investor will actually get.")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Broker Assumptions**")
        st.session_state["broker_ltv"] = st.number_input("Broker LTV (%)", value=st.session_state["broker_ltv"])
        st.session_state["broker_rate"] = st.number_input("Broker interest rate (%)", value=st.session_state["broker_rate"])
    with c2:
        st.markdown("**Investor Assumptions**")
        st.session_state["investor_ltv"] = st.number_input("Investor LTV (%)", value=st.session_state["investor_ltv"])
        st.session_state["investor_rate"] = st.number_input("Investor interest rate (%)", value=st.session_state["investor_rate"])
    c1, c2 = st.columns(2)
    st.session_state["amortization_years"] = c1.number_input("Amortization (years)", value=st.session_state["amortization_years"], step=1)
    st.session_state["term_years"] = c2.number_input("Loan term (years)", value=st.session_state["term_years"], step=1)

with tab_assumptions:
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Broker Case**")
        st.session_state["broker_rent_growth"] = st.number_input("Rent growth (%)", value=st.session_state["broker_rent_growth"], key="brg")
        st.session_state["broker_expense_growth"] = st.number_input("Expense growth (%)", value=st.session_state["broker_expense_growth"], key="beg")
        st.session_state["broker_exit_cap"] = st.number_input("Exit cap rate (%)", value=st.session_state["broker_exit_cap"], key="bec")
        st.session_state["broker_vacancy"] = st.number_input("Vacancy (%)", value=st.session_state["broker_vacancy"], key="bv")
    with c2:
        st.markdown("**Our Base Case**")
        st.session_state["base_rent_growth"] = st.number_input("Rent growth (%)", value=st.session_state["base_rent_growth"], key="brg2")
        st.session_state["base_expense_growth"] = st.number_input("Expense growth (%)", value=st.session_state["base_expense_growth"], key="beg2")
        st.session_state["base_exit_cap"] = st.number_input("Exit cap rate (%)", value=st.session_state["base_exit_cap"], key="bec2")
        st.session_state["base_vacancy"] = st.number_input("Vacancy (%)", value=st.session_state["base_vacancy"], key="bv2")
    c1, c2 = st.columns(2)
    st.session_state["hold_years"] = c1.number_input("Hold period (years)", value=st.session_state["hold_years"], step=1)
    st.session_state["selling_costs_pct"] = c2.number_input("Selling costs (%)", value=st.session_state["selling_costs_pct"])

    st.divider()
    run_clicked = st.button("🚀 Run Analysis", type="primary", use_container_width=True)

with tab_dashboard:
    if run_clicked:
        try:
            deal, broker_fin, investor_fin, broker_case, base_case, box = build_objects_from_state(st.session_state)
            r = analyze_deal(deal, broker_fin, investor_fin, broker_case, base_case, box,
                              price_per_unit_market_avg=st.session_state["market_price_per_unit"])
            st.session_state["last_result"] = (deal, broker_fin, investor_fin, box, r)
        except Exception as e:
            st.error(f"Analysis failed: {e}")

    if "last_result" not in st.session_state:
        st.info("Fill in the tabs above (or load a scenario from the sidebar), then click **Run Analysis**.")
    else:
        deal, broker_fin_saved, investor_fin_saved, box_saved, r = st.session_state["last_result"]
        p = deal.property
        score = r["score"]
        base = r["base_result"]
        broker = r["broker_result"]

        verdict_color = {"PURSUE": "🟢", "WATCH": "🟡", "PASS": "🔴"}.get(score.verdict, "⚪")

        st.header(f"{p.name}")
        st.caption(f"{p.address} • {p.units} units • {p.property_type}")

        c1, c2 = st.columns([1, 2])
        c1.metric("Deal Score", f"{score.total}/100", f"{verdict_color} {score.verdict}")
        with c2:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Purchase Price", f"${p.asking_price:,.0f}")
            m2.metric("Cap Rate", fmt_pct(deal.cap_rate))
            m3.metric("NOI", f"${deal.noi:,.0f}")
            m4.metric("IRR (Ours)", fmt_pct(base.irr))
            m1b, m2b, m3b, m4b = st.columns(4)
            m1b.metric("DSCR (Yr1)", fmt_x(base.years[0].dscr))
            m2b.metric("Cash-on-Cash", fmt_pct(base.avg_cash_on_cash))
            m3b.metric("Equity Multiple", fmt_x(base.equity_multiple))
            m4b.metric("LTV", fmt_pct(investor_fin_saved.ltv, 0))

        st.subheader("Score Breakdown")
        sb1, sb2, sb3, sb4, sb5 = st.columns(5)
        sb1.metric("Returns", f"{score.returns_pts}/30")
        sb2.metric("Debt", f"{score.debt_pts}/20")
        sb3.metric("Operations", f"{score.operations_pts}/20")
        sb4.metric("Assumption Risk", f"{score.assumption_risk_pts}/20")
        sb5.metric("Deal Quality", f"{score.deal_quality_pts}/10")

        if score.box_failures:
            st.warning("**Fails investment box on:** " + "; ".join(score.box_failures))
        if score.box_passes:
            st.success("**Meets:** " + "; ".join(score.box_passes))

        st.subheader("Broker Case vs Our Base Case")
        st.table({
            "Metric": ["IRR", "Equity Multiple", "Avg Cash-on-Cash"],
            "Broker": [fmt_pct(broker.irr), fmt_x(broker.equity_multiple), fmt_pct(broker.avg_cash_on_cash)],
            "Ours": [fmt_pct(base.irr), fmt_x(base.equity_multiple), fmt_pct(base.avg_cash_on_cash)],
        })

        st.subheader("5-Year Projection (Our Base Case)")
        st.table({
            "Year": [y.year for y in base.years],
            "EGI": [f"${y.effective_gross_income:,.0f}" for y in base.years],
            "NOI": [f"${y.noi:,.0f}" for y in base.years],
            "Cash Flow": [f"${y.cash_flow_before_tax:,.0f}" for y in base.years],
            "DSCR": [fmt_x(y.dscr) for y in base.years],
        })

        st.subheader("Risk Flags")
        icons = {"green": "🟢", "yellow": "🟡", "red": "🔴"}
        for f in sorted(r["flags"], key=lambda f: {"red": 0, "yellow": 1, "green": 2}[f.severity]):
            st.markdown(f"{icons[f.severity]} **{f.rule}** — {f.message}")

        st.subheader("Broker Questions")
        for i, q in enumerate(r["questions"], 1):
            st.markdown(f"{i}. {q}")

        st.subheader("Recommended Offer")
        st.info(f"**${r['recommended_offer']:,.0f}** — price required to hit "
                f"{box_saved.investor_name}'s {box_saved.min_irr:.0%} IRR hurdle under Our Base Case.")

        st.subheader("Source Citations")
        all_sources = {**deal.property.sources, **deal.revenue.sources, **deal.expenses.sources}
        if all_sources:
            for field_name, src in all_sources.items():
                st.caption(f"**{field_name}**: {src}")

        st.divider()
        memo_md = build_memo_markdown(deal, r, investor_fin_saved, box_saved)
        st.download_button(
            "📥 Download Investment Memo (Markdown)", data=memo_md,
            file_name=f"{p.name.replace(' ', '_')}_investment_memo.md", mime="text/markdown",
            use_container_width=True,
        )
