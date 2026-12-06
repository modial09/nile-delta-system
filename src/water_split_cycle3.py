"""Cycle 3 water split sensitivity. New file only; no existing file is changed.

Question: the 11.00 BCM anchor is split across the eight governorates
by physical land share in every published run. Does any headline
result depend on that split rule, or only on the system?

Alternative split tested here: a historical duty weighted split.
Each governorate weight is the full watering water demand of its own
observed 2020/2021 planting pattern, that is the sum over the nine
modelled crops of baseline area times the crop full water duty in
allocation_model.WATER_REQ. The weights are then normalised and the
same 11.00 BCM anchor, the same release factors and the same scenario
weights are applied. This split is preferred to a plain cropped area
share for one reason: cropped area treats a hectare of rice and a
hectare of winter potatoes as the same water claim, while the duty
weighted split does not, and the crop mix differs sharply by
governorate (rice is concentrated in Dakahlia, Kafr El Sheikh and
Damietta). Cropped area shares are still printed as a cross check.
The WaPOR AETI file was considered and not used as the split basis:
it is whole polygon consumption including desert fringe, lakes,
fish ponds and urban surfaces, not cropland delivery, and its own
methods note says it can calibrate consumption only.

One circularity is named: the berseem baseline area is itself built
by land share in load_all, and berseem carries 13.25 percent of the
total duty weight, so a small part of the alternative weight inherits
the rule it is testing. The other 86.75 percent comes from published
governorate crop areas.

Runs, all in the capped world that carries the published headline:
  1. MILP frontier at cover 0 and 0.25 under each split, so the
     ladder cost at 25 percent is margin(0) minus margin(0.25).
  2. MILP ceiling (objective maxstaple, caps) under each split.
  3. LP relaxation (relax=True, caps) at cover 0.25 under each split,
     for governorate water shadow prices. CBC returns no usable
     duals for the mixed integer form, so duals are read from the
     relaxation and labelled as such. For governorate d the reported
     price is the sum over the 27 scenarios of the dual on the
     Water_(d, scenario) constraint, in pounds per cubic metre: the
     value to expected margin of one extra cubic metre in that
     governorate in every scenario at once. The water variables are
     in thousands of cubic metres, so each dual is divided by 1000.
Outputs go to data/processed/results_water_split_cycle3.json and
data/processed/water_split_cycle3_shadow_prices.csv, both new files.
"""

import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pulp

import allocation_model as am

OUT_JSON = am.PROC_DIR / "results_water_split_cycle3.json"
OUT_CSV = am.PROC_DIR / "water_split_cycle3_shadow_prices.csv"


def weights(par):
    tot_phys = sum(par["physical"].values())
    tot_crop = sum(par["annual_cropped"].values())
    duty = {d: sum(par["baseline"][c][d] * am.WATER_REQ[c] for c in am.ALL_CROPS)
            for d in am.DISTRICTS}
    tot_duty = sum(duty.values())
    out = {}
    for d in am.DISTRICTS:
        out[d] = {
            "land_share": par["physical"][d] / tot_phys,
            "cropped_area_share": par["annual_cropped"][d] / tot_crop,
            "duty_weighted_share": duty[d] / tot_duty,
            "duty_bcm_at_full_watering_baseline": duty[d] / 1e9,
        }
    return out, tot_duty


def budget_for(par, share):
    """share is a dict governorate to weight summing to 1. Returns a
    budget_override dict in cubic metres, keyed (district, water state),
    using the same release factors as the published construction."""
    factors = par["inflow"]["release_factors"]
    return {(d, w): am.ANCHOR_BCM * factors[w] * 1e9 * share[d]
            for d in am.DISTRICTS for w in am.WATER_STATES}


def frontier_point(par, budget, lv):
    prob, v = am.build(par, floor_cover=lv, caps=True, budget_override=budget)
    st = am.solve(prob)
    if st != "Optimal":
        return {"status": st, "margin": None, "cvar": None,
                "wheat_min": None, "wheat_expected": None}
    res = am.scenario_results(par, v)
    return {"status": st, "margin": res["margin"],
            "cvar": am.cvar_of(res["margin_by_scenario"], par["prob"]),
            "wheat_min": res["wheat_min"],
            "wheat_expected": res["wheat_expected"],
            "planted": res["planted"]}


def ceiling(par, budget):
    prob, v = am.build(par, caps=True, objective="maxstaple",
                       budget_override=budget)
    st = am.solve(prob)
    if st != "Optimal":
        return {"status": st, "cover": None, "wheat_t": None}
    t = float(v["t"].value())
    return {"status": st, "cover": am.cover_of(t), "wheat_t": t,
            "months": am.months_of(t)}


def shadow_prices(par, budget):
    """LP relaxation at cover 0.25. Returns per governorate prices."""
    prob, v = am.build(par, floor_cover=0.25, caps=True, relax=True,
                       budget_override=budget)
    st = am.solve(prob)
    if st != "Optimal":
        return {"status": st, "margin": None, "by_governorate": None}
    margin = float(pulp.value(prob.objective))
    by = {}
    for d in am.DISTRICTS:
        total = 0.0
        binding = 0
        for s in par["scenarios"]:
            name = f"Water_{d}_{am.skey(*s)}".replace(" ", "_")
            con = prob.constraints[name]
            pi = con.pi if con.pi is not None else 0.0
            total += pi / 1000.0  # per cubic metre
            if abs(pi) > 1e-9:
                binding += 1
        by[d] = {"shadow_price_egp_per_m3_sum_over_scenarios": total,
                 "binding_scenarios_of_27": binding}
    return {"status": st, "margin_relaxed": margin, "by_governorate": by}


def ranking(by):
    return [d for d, _ in sorted(
        by.items(),
        key=lambda kv: -kv[1]["shadow_price_egp_per_m3_sum_over_scenarios"])]


def main():
    par = am.load_all()
    w, tot_duty = weights(par)
    print("Weights (share of the 11.00 BCM anchor):")
    for d in am.DISTRICTS:
        print(f"  {d:15s} land {w[d]['land_share']:.4f} "
              f"cropped {w[d]['cropped_area_share']:.4f} "
              f"duty {w[d]['duty_weighted_share']:.4f}")
    print(f"  Total baseline duty at full watering: {tot_duty/1e9:.3f} BCM")
    berseem_duty = sum(par["baseline"]["Berseem"][d] * am.WATER_REQ["Berseem"]
                       for d in am.DISTRICTS)
    print(f"  Berseem share of duty weight: {berseem_duty/tot_duty:.4f}")

    splits = {
        "land_share_published": {d: w[d]["land_share"] for d in am.DISTRICTS},
        "duty_weighted_alternative": {d: w[d]["duty_weighted_share"]
                                      for d in am.DISTRICTS},
    }
    results = {"weights": w, "total_baseline_duty_bcm": tot_duty / 1e9,
               "berseem_share_of_duty_weight": berseem_duty / tot_duty,
               "splits": {}}
    for name, share in splits.items():
        bud = budget_for(par, share)
        t0 = time.time()
        f0 = frontier_point(par, bud, 0.0)
        f25 = frontier_point(par, bud, 0.25)
        ceil = ceiling(par, bud)
        sp = shadow_prices(par, bud)
        ladder25 = None
        if f0["margin"] is not None and f25["margin"] is not None:
            ladder25 = f0["margin"] - f25["margin"]
        results["splits"][name] = {
            "frontier_cover0": f0, "frontier_cover25": f25,
            "ladder_cost_at_25_bn_egp": (ladder25 / 1e9
                                         if ladder25 is not None else None),
            "ceiling": ceil, "shadow_prices_cover25_relaxed": sp,
            "shadow_price_ranking": (ranking(sp["by_governorate"])
                                     if sp["by_governorate"] else None),
            "seconds": time.time() - t0,
        }
        print(f"\n{name}: cover0 margin {f0['margin']}, cover25 margin "
              f"{f25['margin']}, ladder25 {ladder25}, ceiling {ceil}, "
              f"ranking {results['splits'][name]['shadow_price_ranking']}")

    with open(OUT_JSON, "w") as fh:
        json.dump(results, fh, indent=1, default=float)
    print(f"\nWrote {OUT_JSON}")
    with open(OUT_CSV, "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["governorate", "land_share", "cropped_area_share",
                     "duty_weighted_share",
                     "land_bcm_at_anchor", "duty_bcm_at_anchor",
                     "shadow_egp_per_m3_land_split",
                     "shadow_egp_per_m3_duty_split",
                     "rank_land_split", "rank_duty_split",
                     "binding_scenarios_land", "binding_scenarios_duty"])
        rl = results["splits"]["land_share_published"]["shadow_price_ranking"]
        rd = results["splits"]["duty_weighted_alternative"]["shadow_price_ranking"]
        for d in am.DISTRICTS:
            lp = results["splits"]["land_share_published"]["shadow_prices_cover25_relaxed"]["by_governorate"][d]
            dp = results["splits"]["duty_weighted_alternative"]["shadow_prices_cover25_relaxed"]["by_governorate"][d]
            wr.writerow([d, w[d]["land_share"], w[d]["cropped_area_share"],
                         w[d]["duty_weighted_share"],
                         11.0 * w[d]["land_share"], 11.0 * w[d]["duty_weighted_share"],
                         lp["shadow_price_egp_per_m3_sum_over_scenarios"],
                         dp["shadow_price_egp_per_m3_sum_over_scenarios"],
                         rl.index(d) + 1, rd.index(d) + 1,
                         lp["binding_scenarios_of_27"], dp["binding_scenarios_of_27"]])
    print(f"Wrote {OUT_CSV}")


if __name__ == "__main__":
    main()
