"""Dual readings from the LP relaxation of the capped programme.

The allocation programme is a mixed integer programme (the keep
choice is binary), and CBC returns no usable dual values for it.
The shadow prices quoted in the paper are therefore read from the
LP relaxation of the same capped problem, built by allocation_model
.build with relax=True, in which the keep choice is continuous.
This script is the reproducible source of those readings. It was
added in the December 2026 reconciliation, after it was found that
the dual figures printed in earlier versions of the paper could not
be regenerated from any code in the repository.

For each cover level it reports, from the solved relaxation:

  water duals: for each governorate, the dual value of the district
  water constraint in each scenario, in pounds per 1,000 cubic
  metres (the unit the constraint is written in). Two summaries are
  printed: the largest dual across the 27 scenarios, and the number
  of scenarios in which the dual is positive (water binding).

  floor dual: the dual value of the wheat floor constraint in each
  scenario, in pounds per tonne of floor in that scenario, already
  weighted by the scenario weight inside the objective. CBC returns
  these duals with a negative sign for a floor constraint in a
  maximisation problem; the shadow cost is the absolute value. The
  sum of the absolute values across scenarios is the expected
  margin cost of raising the floor by one tonne in every scenario
  at once.

Usage: .venv/bin/python src/duals_relaxation.py
Writes data/processed/results_duals_relaxation.json.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocation_model as m

LEVELS = [0.15, 0.20, 0.25]


def main():
    par = m.load_all()
    out = {}
    for lv in LEVELS:
        prob, v = m.build(par, floor_cover=lv, caps=True, relax=True)
        st = m.solve(prob)
        if st != "Optimal":
            print(f"cover {lv}: relaxation status {st}")
            continue
        cons = {name.replace(" ", "_"): c for name, c in prob.constraints.items()}
        water = {}
        for d in m.DISTRICTS:
            duals = []
            for (w, l) in par["scenarios"]:
                pi = cons[f"Water_{d}_{m.skey(w, l)}".replace(" ", "_")].pi
                duals.append(pi if pi is not None else 0.0)
            water[d] = {"max_over_scenarios": max(duals),
                        "binding_scenarios": sum(1 for x in duals if x > 1e-6),
                        "probability_weighted_mean": sum(
                            par["prob"][s] * x for s, x in zip(par["scenarios"], duals))}
        floor_duals = {}
        for (w, l) in par["scenarios"]:
            pi = cons[f"Floor_{m.skey(w, l)}".replace(" ", "_")].pi
            floor_duals[m.skey(w, l)] = pi if pi is not None else 0.0
        floor_sum = sum(abs(x) for x in floor_duals.values())
        out[f"{lv:.2f}"] = {"water_duals_per_1000_m3": water,
                            "floor_shadow_cost_per_tonne": floor_sum,
                            "floor_duals_by_scenario_raw": floor_duals}
        print(f"cover {lv*100:.0f} percent: floor shadow cost (sum of the "
              f"absolute scenario duals) {floor_sum:,.0f} pounds per tonne")
        for d in m.DISTRICTS:
            wd = water[d]
            print(f"  {d}: max water dual {wd['max_over_scenarios']:,.0f} pounds "
                  f"per 1,000 cubic metres, binding in {wd['binding_scenarios']} "
                  f"of 27 scenarios, probability weighted mean "
                  f"{wd['probability_weighted_mean']:,.0f}")
    path = m.PROC_DIR / "results_duals_relaxation.json"
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
