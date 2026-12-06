"""Joint stress test, cycle 4 repair for the limit named in the
reliability ladder memo of cycle 2.

The published backtest and Monte Carlo, and the reliability ladder
built on them, hold water at the reference state, so they isolate
price and yield history. No joint test with a dry water state
layered on a bad price and yield year had been run. This module
runs that test. Each saved capped plan (15, 20 and 25 percent
cover) is replayed through the same ten backtest years, 2015 to
2024, and the same paired Monte Carlo of 200 whole year draws
(seed 20261116, the year sequence reset for every plan and every
water level, as in the ladder), with the water anchor scaled to
0.90 and to 0.80. Those are the same stress budgets the paper
already solves its ladders at: the scaled mode of
allocation_model multiplies every water budget by the scale,
which is the anchor times the scale because each budget is the
anchor times a release factor times a district share.

The replay is the published one with one change. replay_year in
methods.py builds the fixed plan at the reference scenario with
price and yield overrides from the historical year; this module
passes budget_scale to the same build call, for both readings:
the wheat capacity reading under wheat maximising recourse, on
which the ladder hold rates are defined, and the delivery reading
under margin seeking recourse. Everything else is identical.

Validation: before any stressed number is believed, the 25
percent plan is replayed at scale 1.00 for all ten backtest years
and compared against the saved ladder results, and the stressed
machinery must reproduce them.

Writes only new files: results_joint_stress.json,
joint_stress_backtest.csv and joint_stress_montecarlo_samples.csv
in data/processed. No published file is written.

Usage:
  .venv/bin/python src/joint_stress_cycle4.py
"""

import json
import random
import sys
import time
from pathlib import Path

import pandas as pd
import pulp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocation_model as m
import methods as meth

BASE_DIR = m.BASE_DIR
PROC_DIR = m.PROC_DIR
REF_SCENARIO = meth.REF_SCENARIO
REF_WATER = meth.REF_WATER
YEARS = meth.YEARS
COVERS = [0.15, 0.20, 0.25]
SCALES = [0.90, 0.80]
SEED = 20261116
N_DRAWS = 200


def replay_year_scaled(par, plan, yld, pri, year, scale):
    """Both readings of one fixed plan under one historical year,
    with every water budget multiplied by scale. Identical to
    methods.replay_year except for the budget_scale argument."""
    price_o, yield_o, carried = meth.year_overrides(par, yld, pri, year)
    prob_c, v_c = m.build(par, fixed=plan, objective="maxstaple",
                          single_scenario=REF_SCENARIO,
                          price_override=price_o, yield_override=yield_o,
                          budget_scale=scale)
    st_c = m.solve(prob_c, timelimit=300)
    wheat_cap = float(v_c["t"].value()) if st_c == "Optimal" else None
    prob_m, v_m = m.build(par, fixed=plan, single_scenario=REF_SCENARIO,
                          price_override=price_o, yield_override=yield_o,
                          budget_scale=scale)
    st_m = m.solve(prob_m, timelimit=300)
    margin, wheat_del = None, None
    if st_m == "Optimal":
        rev = sum(price_o[c]["expected"] * float(pulp.value(v_m["prod"][(d, c, REF_SCENARIO)]))
                  for d in m.DISTRICTS for c in m.ALL_CROPS)
        cst = sum(par["cost"][c] * plan["winter"][(d, c)] for d in m.DISTRICTS for c in m.WINTER_CROPS)
        cst += sum(par["cost"][c] * plan["summer"][(d, c, REF_WATER)]
                   for d in m.DISTRICTS for c in m.LATE_CROPS)
        margin = rev - cst
        wheat_del = sum(float(pulp.value(v_m["prod"][(d, "Wheat", REF_SCENARIO)]))
                        for d in m.DISTRICTS)
    return {"year": year, "wheat_capacity_t": wheat_cap,
            "delivery_margin": margin, "delivery_wheat_t": wheat_del,
            "carried_prices": carried}


def stats(values, floor_t):
    return meth._ladder_stats(values, floor_t)


def delivery_stats(values, floor_t):
    s = pd.Series(values, dtype=float).dropna()
    return {
        "n": int(len(s)),
        "hold_share": float((s >= floor_t).mean()) if len(s) else None,
        "holds": int((s >= floor_t).sum()) if len(s) else 0,
        "median": float(s.median()) if len(s) else None,
        "min": float(s.min()) if len(s) else None,
        "max": float(s.max()) if len(s) else None,
    }


def plan_water_diagnostics(par, plan):
    """Full water duty of the fixed plan at the reference scenario,
    in cubic metres, split into wheat and all crops, against the
    reference budget. Pure arithmetic on the saved plan; no solve."""
    ref_budget = {d: par["budget"][(d, REF_WATER)] for d in m.DISTRICTS}
    wheat_duty, total_duty = {}, {}
    for d in m.DISTRICTS:
        wd = plan["winter"][(d, "Wheat")] * m.WATER_REQ["Wheat"]
        td = sum(plan["winter"][(d, c)] * m.WATER_REQ[c] for c in m.WINTER_CROPS)
        td += sum(plan["summer"][(d, c, REF_WATER)] * m.WATER_REQ[c]
                  for c in m.LATE_CROPS)
        wheat_duty[d], total_duty[d] = wd, td
    return {
        "reference_budget_total_m3": float(sum(ref_budget.values())),
        "wheat_full_duty_total_m3": float(sum(wheat_duty.values())),
        "all_crops_full_duty_total_m3": float(sum(total_duty.values())),
        "wheat_duty_share_of_reference_budget_total": float(
            sum(wheat_duty.values()) / sum(ref_budget.values())),
        "max_district_wheat_duty_share_of_reference_budget": float(
            max(wheat_duty[d] / ref_budget[d] for d in m.DISTRICTS)),
        "max_district_wheat_duty_share_at_scale_0_80": float(
            max(wheat_duty[d] / (0.80 * ref_budget[d]) for d in m.DISTRICTS)),
        "max_district_wheat_duty_share_at_scale_0_90": float(
            max(wheat_duty[d] / (0.90 * ref_budget[d]) for d in m.DISTRICTS)),
        "districts_where_all_crops_full_duty_exceeds_reference_budget": int(
            sum(1 for d in m.DISTRICTS if total_duty[d] > ref_budget[d])),
    }


def main():
    t_start = time.time()
    par = m.load_all()
    yld, pri = meth.load_history()
    caps_data = json.loads((PROC_DIR / "results_caps.json").read_text())
    frontier = caps_data["frontier_caps"]
    base_margin = frontier["0.00"]["margin"]
    ladder_saved = json.loads((PROC_DIR / "results_reliability_ladder.json").read_text())

    plans = {}
    for cover in COVERS:
        pct = int(round(cover * 100))
        plan, plan_cover = m.load_plan(PROC_DIR / f"plan_caps_cover{pct}.csv")
        assert abs(plan_cover - cover) < 1e-9, (plan_cover, cover)
        plans[cover] = plan

    # Validation: scale 1.00 replay of the 25 percent plan against
    # the saved ladder backtest, both readings.
    saved_years = ladder_saved["ladder"]["0.25"]["backtest"]["years"]
    val_diffs_cap, val_diffs_del = [], []
    for year in YEARS:
        r = replay_year_scaled(par, plans[0.25], yld, pri, year, 1.00)
        val_diffs_cap.append(abs(r["wheat_capacity_t"] - saved_years[str(year)]["plan_capacity_t"]))
        val_diffs_del.append(abs(r["delivery_wheat_t"] - saved_years[str(year)]["plan_delivery_wheat_t"]))
    validation = {
        "cover25_scale1_backtest_max_abs_diff_capacity_t_vs_saved_ladder": float(max(val_diffs_cap)),
        "cover25_scale1_backtest_max_abs_diff_delivery_wheat_t_vs_saved_ladder": float(max(val_diffs_del)),
    }
    print(f"VALIDATION scale 1.00, cover 25: max abs diff capacity "
          f"{validation['cover25_scale1_backtest_max_abs_diff_capacity_t_vs_saved_ladder']:,.1f} tonnes, "
          f"delivery wheat {validation['cover25_scale1_backtest_max_abs_diff_delivery_wheat_t_vs_saved_ladder']:,.1f} tonnes")
    assert max(val_diffs_cap) < 1.0 and max(val_diffs_del) < 1.0, "validation failed"

    rng = random.Random(SEED)
    draw_years = [rng.choice(YEARS) for _ in range(N_DRAWS)]

    results = {}
    bt_rows, mc_rows = [], []
    for scale in SCALES:
        for cover in COVERS:
            pct = int(round(cover * 100))
            plan = plans[cover]
            floor_t = cover * m.WHEAT_CONSUMPTION_T
            margin = frontier[f"{cover:.2f}"]["margin"]
            print(f"JOINT STRESS scale {scale:.2f}, cover {pct} percent: "
                  f"floor {floor_t:,.0f} tonnes")
            years = {}
            for year in YEARS:
                r = replay_year_scaled(par, plan, yld, pri, year, scale)
                holds = r["wheat_capacity_t"] is not None and r["wheat_capacity_t"] >= floor_t
                d_holds = r["delivery_wheat_t"] is not None and r["delivery_wheat_t"] >= floor_t
                years[str(year)] = {
                    "plan_capacity_t": r["wheat_capacity_t"], "plan_holds": bool(holds),
                    "plan_delivery_wheat_t": r["delivery_wheat_t"],
                    "plan_delivery_holds": bool(d_holds),
                    "plan_margin": r["delivery_margin"],
                    "carried_prices": r["carried_prices"]}
                bt_rows.append({"water_scale": scale, "cover": cover, "floor_t": floor_t,
                                "year": year, "wheat_capacity_t": r["wheat_capacity_t"],
                                "holds": bool(holds),
                                "delivery_wheat_t": r["delivery_wheat_t"],
                                "delivery_holds": bool(d_holds),
                                "delivery_margin": r["delivery_margin"]})
                print(f"  backtest {year}: capacity {r['wheat_capacity_t']:,.0f} "
                      f"{'holds' if holds else 'fails'}, delivery {r['delivery_wheat_t']:,.0f} "
                      f"{'holds' if d_holds else 'fails'}")
            bt = stats([v["plan_capacity_t"] for v in years.values()], floor_t)
            bt_del = delivery_stats([v["plan_delivery_wheat_t"] for v in years.values()], floor_t)
            caps_drawn, dels_drawn = [], []
            for n, year in enumerate(draw_years):
                r = replay_year_scaled(par, plan, yld, pri, year, scale)
                caps_drawn.append(r["wheat_capacity_t"])
                dels_drawn.append(r["delivery_wheat_t"])
                mc_rows.append({"water_scale": scale, "cover": cover, "floor_t": floor_t,
                                "draw": n, "year": year,
                                "wheat_capacity_t": r["wheat_capacity_t"],
                                "holds": bool(r["wheat_capacity_t"] is not None
                                              and r["wheat_capacity_t"] >= floor_t),
                                "delivery_wheat_t": r["delivery_wheat_t"],
                                "delivery_holds": bool(r["delivery_wheat_t"] is not None
                                                       and r["delivery_wheat_t"] >= floor_t),
                                "delivery_margin": r["delivery_margin"]})
                if n % 50 == 0:
                    print(f"  monte carlo draw {n} (year {year}) done")
            mc = stats(caps_drawn, floor_t)
            mc_del = delivery_stats(dels_drawn, floor_t)
            key = f"scale_{scale:.2f}_cover_{cover:.2f}"
            results[key] = {
                "water_scale": scale, "cover": cover, "floor_t": floor_t,
                "months_of_stock": cover * 12.0,
                "guarantee_cost_pounds": base_margin - margin,
                "expected_margin_pounds": margin,
                "backtest": {"years": years, **bt,
                             "holding_years": [int(y) for y, v in years.items() if v["plan_holds"]],
                             "delivery": bt_del},
                "montecarlo": {"n_draws": N_DRAWS, "seed": SEED,
                               "paired_year_sequence": True, **mc,
                               "delivery": mc_del},
                "water_diagnostics": plan_water_diagnostics(par, plan),
            }
            print(f"  RESULT scale {scale:.2f} cover {pct}: backtest holds {bt['holds']} of {bt['n']}, "
                  f"monte carlo hold share {100*mc['hold_share']:.1f} percent, "
                  f"backtest median {bt['capacity_median']:,.0f}, monte carlo median "
                  f"{mc['capacity_median']:,.0f}; delivery backtest holds {bt_del['holds']} of "
                  f"{bt_del['n']}, monte carlo delivery hold share {100*mc_del['hold_share']:.1f} percent")

    out = {"joint_stress": results,
           "validation_against_saved_ladder": validation,
           "method_note": ("Each saved capped plan was replayed through the published replay, "
                           "with the water budget of the reference scenario multiplied by "
                           "0.90 and by 0.80, the same budget scaling the paper applies in "
                           "its scaled ladders. Hold rates are judged on the wheat capacity "
                           "reading against each plan own floor, exactly as in the "
                           "reliability ladder. The Monte Carlo draws whole years with "
                           "replacement from 2015 to 2024 from seed 20261116, the sequence "
                           "reset so every plan and every water level faces identical drawn "
                           "years. It is the same evidence as the backtest, resampled, not "
                           "an independent test. Every draw was replayed through the solver, "
                           "not inferred from the backtest."),
           "elapsed_seconds": time.time() - t_start}
    with open(PROC_DIR / "results_joint_stress.json", "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    pd.DataFrame(bt_rows).to_csv(PROC_DIR / "joint_stress_backtest.csv", index=False)
    pd.DataFrame(mc_rows).to_csv(PROC_DIR / "joint_stress_montecarlo_samples.csv", index=False)
    print(f"Joint stress results written. Elapsed {time.time()-t_start:.0f} seconds.")
    return out


if __name__ == "__main__":
    main()
