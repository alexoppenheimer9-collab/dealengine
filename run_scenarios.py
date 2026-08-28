"""
Stress-test runner: runs every scenario in scenarios.py through the same
pipeline as main.py, prints a summary table, and sanity-checks that scoring
differentiates deal quality sensibly (no crashes, no nan leaking into output,
verdicts roughly track underlying deal quality).
"""
import math
import sys

from scenarios import ALL_SCENARIOS
from main import analyze_deal


def run_all():
    rows = []
    errors = []

    for name, builder in ALL_SCENARIOS.items():
        try:
            deal, broker_fin, investor_fin, broker_case, base_case, box = builder()
            r = analyze_deal(deal, broker_fin, investor_fin, broker_case, base_case, box)
            base = r["base_result"]
            rows.append({
                "name": name,
                "score": r["score"].total,
                "verdict": r["score"].verdict,
                "irr": base.irr,
                "dscr": base.years[0].dscr,
                "ltv": investor_fin.ltv,
                "n_red": sum(1 for f in r["flags"] if f.severity == "red"),
                "n_yellow": sum(1 for f in r["flags"] if f.severity == "yellow"),
                "box_failures": r["score"].box_failures,
            })
        except Exception as e:
            errors.append((name, repr(e)))

    print(f"{'Scenario':<28}{'Score':>7}{'Verdict':>10}{'IRR':>9}{'DSCR':>8}{'LTV':>6}{'🔴':>4}{'🟡':>4}")
    print("-" * 80)
    for row in rows:
        irr_str = "nan" if math.isnan(row["irr"]) else f"{row['irr']:.1%}"
        dscr_str = "inf" if math.isinf(row["dscr"]) else f"{row['dscr']:.2f}x"
        print(f"{row['name']:<28}{row['score']:>7.1f}{row['verdict']:>10}{irr_str:>9}"
              f"{dscr_str:>8}{row['ltv']:>6.0%}{row['n_red']:>4}{row['n_yellow']:>4}")

    if errors:
        print("\n" + "!" * 80)
        print("ERRORS (engine crashed on these scenarios):")
        for name, err in errors:
            print(f"  {name}: {err}")
        print("!" * 80)

    print("\nBox failures by scenario:")
    for row in rows:
        if row["box_failures"]:
            print(f"  {row['name']}: {'; '.join(row['box_failures'])}")

    # --- Sanity assertions (soft — print warnings, don't hard-crash the script) ---
    print("\nSanity checks:")
    by_name = {r["name"]: r for r in rows}

    def check(label, condition):
        print(f"  {'✅' if condition else '❌'} {label}")

    if "Strong (realistic cap rate)" in by_name and "Distressed" in by_name:
        check("Strong deal scores higher than Distressed deal",
              by_name["Strong (realistic cap rate)"]["score"] > by_name["Distressed"]["score"])

    if "Strong (realistic cap rate)" in by_name and "Marginal / Watch" in by_name:
        check("Strong deal scores higher than Marginal deal",
              by_name["Strong (realistic cap rate)"]["score"] > by_name["Marginal / Watch"]["score"])

    if "Distressed" in by_name:
        check("Distressed deal does NOT get PURSUE", by_name["Distressed"]["verdict"] != "PURSUE")

    if "Over-leveraged (95% LTV)" in by_name:
        check("Over-leveraged deal triggers a red flag", by_name["Over-leveraged (95% LTV)"]["n_red"] >= 1)

    if "All-cash (LTV=0)" in by_name:
        row = by_name["All-cash (LTV=0)"]
        check("All-cash deal has no crash and DSCR reads as inf (not 0)", math.isinf(row["dscr"]))

    if "Outside box (too big)" in by_name:
        check("Outside-the-box deal is flagged as a box failure",
              len(by_name["Outside box (too big)"]["box_failures"]) > 0)

    return rows, errors


if __name__ == "__main__":
    rows, errors = run_all()
    sys.exit(1 if errors else 0)
