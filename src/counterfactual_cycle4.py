"""Cycle 4 counterfactual computation: the observed pattern against the ladder.

New file only, added for the cycle 4 counterfactual memo. It does not
change any existing model code or results file. It uses the model's
own machinery in src/allocation_model.py:

  1. load_all, for the observed pattern areas in par["baseline"] and
     the published basis wheat tonnage par["pattern_wheat_t"].
  2. build with fixed=pattern and objective="maxstaple", per scenario,
     for the pattern wheat capacity under wheat first recourse.
  3. evaluate, for the pattern delivery under margin seeking recourse.
  4. evaluate on the saved capped frontier plans, to check that the
     evaluate accounting and the frontier accounting agree, so any
     margin difference is at least on one accounting basis.
  5. A static full watering accounting of the pattern (area times
     published yield times price, minus cost), with the pattern water
     demand beside the scenario water budgets, to show why the
     pattern margin inside the model is regime dependent.
  6. The saved backtest in data/processed/results_methods.json, for
     the pattern capacity in the ten real years 2015 to 2024.

Usage, with the project venv python:
  .venv/bin/python src/counterfactual_cycle4.py

Writes one new file: data/processed/results_counterfactual_cycle4.json
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocation_model as m

PROC_DIR = m.PROC_DIR
LEVELS = (0.15, 0.20, 0.25)


def pattern_plan(par):
    return {"winter": {(d, c): par["baseline"][c][d] for d in m.DISTRICTS
                        for c in m.WINTER_CROPS},
            "summer": {(d, c, w): par["baseline"][c][d] for d in m.DISTRICTS
                       for c in m.LATE_CROPS for w in m.WATER_STATES}}


def main():
    par = m.load_all()
    plan = pattern_plan(par)
    out = {}

    pub_t = par["pattern_wheat_t"]
    out["pattern_areas_ha"] = {c: sum(par["baseline"][c].values())
                               for c in m.ALL_CROPS}
    out["published_basis"] = {
        "wheat_t": pub_t, "cover": m.cover_of(pub_t),
        "months": m.months_of(pub_t),
        "gap_t_by_level": {f"{lv:.2f}": pub_t - lv * m.WHEAT_CONSUMPTION_T
                           for lv in LEVELS}}

    caps = {}
    for s in par["scenarios"]:
        prob_c, v_c = m.build(par, fixed=plan, objective="maxstaple",
                              single_scenario=s)
        st = m.solve(prob_c, timelimit=300)
        caps[s] = float(v_c["t"].value()) if st == "Optimal" else None
    worst_cap = min(v for v in caps.values() if v is not None)
    out["capacity_wheat_first_recourse"] = {
        "worst_t": worst_cap, "worst_cover": m.cover_of(worst_cap),
        "best_t": max(v for v in caps.values() if v is not None),
        "gap_t_by_level": {f"{lv:.2f}": worst_cap - lv * m.WHEAT_CONSUMPTION_T
                           for lv in LEVELS},
        "note": "Capacity depends on the price and yield layer only, "
                "not on the water state, in this run."}

    ev = m.evaluate(par, plan)
    out["delivery_margin_recourse"] = {
        "expected_margin_pounds": ev["margin"],
        "wheat_expected_t": ev["wheat_expected"],
        "wheat_expected_cover": m.cover_of(ev["wheat_expected"]),
        "wheat_min_t": ev["wheat_min"],
        "wheat_min_cover": m.cover_of(ev["wheat_min"])}

    frontier = json.loads((PROC_DIR / "results_caps.json").read_text())["frontier_caps"]
    out["frontier_caps_saved"] = {k: (v["margin"] if v else None)
                                  for k, v in frontier.items()}
    ev_frontier = {}
    for pct in (0, 15, 20, 25):
        fplan, _ = m.load_plan(PROC_DIR / f"plan_caps_cover{pct}.csv")
        fev = m.evaluate(par, fplan)
        ev_frontier[str(pct)] = {"evaluate_margin_pounds": fev["margin"],
                                 "saved_frontier_margin_pounds":
                                     frontier[f"{pct / 100:.2f}"]["margin"],
                                 "evaluate_wheat_min_t": fev["wheat_min"],
                                 "evaluate_wheat_expected_t": fev["wheat_expected"]}
    out["frontier_plans_under_evaluate"] = ev_frontier
    out["naive_margin_difference_pattern_to_frontier_bn"] = {
        f"{lv:.2f}": (frontier[f"{lv:.2f}"]["margin"] - ev["margin"]) / 1e9
        for lv in LEVELS}
    out["note_on_naive_difference"] = (
        "A positive value here is a margin GAIN from leaving the pattern "
        "for the optimised guarantee plan, not a cost of the guarantee. "
        "See the cycle 4 counterfactual memo for why this difference is "
        "not a marginal cost of moving from the observed pattern.")

    cost_total = sum(par["cost"][c] * par["baseline"][c][d]
                     for d in m.DISTRICTS for c in m.ALL_CROPS)
    static = {}
    for layer in m.LAYER_STATES:
        rev = sum(par["price"][c][layer] * par["baseline"][c][d]
                  * par["yield"][c]["expected"][d]
                  for d in m.DISTRICTS for c in m.ALL_CROPS)
        static[layer] = rev - cost_total
    exp_static = sum(m.LAYER_PROB[l] * static[l] for l in m.LAYER_STATES)
    demand = sum(par["baseline"][c][d] * par["water_req"][c]
                 for d in m.DISTRICTS for c in m.ALL_CROPS)
    budgets = {f"{w[0]}_{w[1]}": sum(par["budget"][(d, w)] for d in m.DISTRICTS)
               for w in m.WATER_STATES}
    out["static_full_watering"] = {
        "expected_margin_pounds": exp_static, "cost_pounds": cost_total,
        "margin_by_layer_pounds": static,
        "pattern_water_demand_bcm": demand / 1e9,
        "scenario_budget_bcm_min": min(budgets.values()) / 1e9,
        "scenario_budget_bcm_max": max(budgets.values()) / 1e9}

    saved = json.loads((PROC_DIR / "results_methods.json").read_text())
    hist = {}
    for year, v in saved["backtest"]["years"].items():
        pc = v["pattern_capacity_t"]
        hist[year] = {"pattern_capacity_t": pc, "cover": m.cover_of(pc),
                      "holds": {f"{lv:.2f}": bool(pc >= lv * m.WHEAT_CONSUMPTION_T)
                                for lv in LEVELS}}
    out["historical_pattern_capacity"] = hist

    path = PROC_DIR / "results_counterfactual_cycle4.json"
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print(f"Counterfactual results written to {path}")
    print(json.dumps(out, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
