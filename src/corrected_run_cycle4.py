"""Corrected basis run, cycle 4, second sceptic repair (attacks 3 and 5).

Builds a parallel corrected basis beside the published run and solves
the capped ladder on each basis. Nothing published is overwritten:
this module writes only data/processed/results_corrected_run_cycle4.json
and data/processed/corrected_run_cycle4_ladder.csv, and it saves no plans.

Corrections applied, each from data already in the repo:

  1. Sugar beet price promoted from sensitivity to the run: 2,000
     pounds per tonne, the official guaranteed price for 2026
     (USDA FAS Cairo, Sugar Annual EG2026-0007, 1 May 2026; also in
     data/external/procurement_prices_egypt.csv). Low and high bands
     scale by the same factor as the expected price, as in the price
     memo sensitivity. The drifted value was 846.

  2. Spot checks of the drifted wheat and maize prices. Neither fails
     the test that killed beet (a stale or flat series contradicted
     by a dated official price for the same product by a large
     factor), so both stay at their drift values in the corrected
     basis, and a flat price basis (last observed FAOSTAT values held
     flat) is run as a sensitivity. The flat basis also replaces the
     rice and potato drift steps with their last observations, and
     beet with the official 2,000.

  3. Cost year mismatch removed two ways, both built from repo data.
     Wheat has an official 2022 cost in the ministry bulletin
     (data/external/ministry_cost_bulletin_2019_2022.csv, season
     2021/2022, 37,742.86 pounds per hectare including rent), so:
       basis 2022: every crop at its raw official 2022 cost, wheat
       included, no bridge at all.
       basis 2025w: every crop at its 2022 cost times one common
       factor, the wheat factor, defined as the Agricultural
       Research Center 2024/25 wheat cost divided by the official
       2022 wheat cost. Wheat then sits exactly at its ARC budget,
       and every rival is bridged by the same factor wheat itself
       actually rose by, instead of by the consumer price factor
       1.959093 applied to rivals alone in the published run.
     Both bases have identical relative costs across crops. They
     differ only in the cost level set against the same prices.

Usage:
  .venv/bin/python src/corrected_run_cycle4.py
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocation_model as m

LEVELS = [0.0, 0.15, 0.20, 0.25]
BEET_OFFICIAL = 2000.0
WHEAT_2022 = 37742.86  # ministry bulletin 2021/2022, per hectare, rent incl.
LAST_OBSERVED = {  # FAOSTAT producer prices, December 2025 vintage
    "wheat": 17380.0,       # 2024
    "maize": 19942.0,       # 2024
    "rice_paddy": 18761.0,  # 2023
    "potatoes": 10446.0,    # 2024
}


def beet_override(par):
    cur = par["price"]["Sugar beet"]
    ratio = BEET_OFFICIAL / cur["expected"]
    return {"Sugar beet": {layer: value * ratio for layer, value in cur.items()}}


def flat_price_override(par):
    out = dict(beet_override(par))
    group_of = {"Wheat": "wheat", "Rice": "rice_paddy",
                "Maize_summer": "maize", "Maize_nili": "maize",
                "Potatoes_winter": "potatoes", "Potatoes_summer": "potatoes",
                "Potatoes_nili": "potatoes"}
    for crop, group in group_of.items():
        cur = par["price"][crop]
        ratio = LAST_OBSERVED[group] / cur["expected"]
        out[crop] = {layer: value * ratio for layer, value in cur.items()}
    cur = par["price"]["Berseem"]
    ratio = LAST_OBSERVED["maize"] / par["price"]["Maize_summer"]["expected"]
    out["Berseem"] = {layer: value * ratio for layer, value in cur.items()}
    return out


def costs_2022():
    out = dict(m.COST_2022)
    out["Wheat"] = WHEAT_2022
    return out


def costs_2025w():
    wheat_factor = m.WHEAT_COST_2025 / WHEAT_2022
    out = {c: v * wheat_factor for c, v in costs_2022().items()}
    out["Wheat"] = m.WHEAT_COST_2025
    return out, wheat_factor


def run(par, label, price_override=None, cost_override=None):
    t0 = time.time()
    res = m.frontier(par, LEVELS, caps=True, label=label,
                     price_override=price_override, cost_override=cost_override)
    ceil = m.ceiling_run(par, caps=True, label=label)
    rec = {"ceiling_cover": ceil, "seconds": time.time() - t0, "rungs": {}}
    unc = None
    for lv in LEVELS:
        r = res[lv]
        if r["status"] != "Optimal":
            rec["rungs"][f"{lv:.2f}"] = {"status": r["status"]}
            continue
        if unc is None:
            unc = r["margin"]
        rec["rungs"][f"{lv:.2f}"] = {
            "status": r["status"], "margin": r["margin"], "cvar": r["cvar"],
            "cost_vs_unconstrained": unc - r["margin"],
            "wheat_min": r["res"]["wheat_min"],
            "wheat_expected": r["res"]["wheat_expected"],
            "planted": r["res"]["planted"],
        }
    return rec


def main():
    par = m.load_all()
    m.print_header(par)
    c22 = costs_2022()
    c25w, wheat_factor = costs_2025w()
    print(f"\nWheat cost factor 2022 to 2024/25: {wheat_factor:.6f} "
          f"(ARC {m.WHEAT_COST_2025:,.2f} over bulletin 2022 {WHEAT_2022:,.2f}), "
          f"against the published consumer price factor {m.CPI_FACTOR_2022_2025:.6f}")
    print("Costs, basis 2022 (raw) and basis 2025w (times the wheat factor):")
    for c in m.ALL_CROPS:
        print(f"  {c}: {c22[c]:,.2f} | {c25w[c]:,.2f} | published {par['cost'][c]:,.2f}")

    out = {"wheat_factor_2022_to_arc": wheat_factor,
           "cpi_factor_published": m.CPI_FACTOR_2022_2025,
           "beet_official_price": BEET_OFFICIAL, "runs": {}}
    beet = beet_override(par)
    flat = flat_price_override(par)
    out["runs"]["published"] = run(par, "published basis, reproduced")
    out["runs"]["beet_only"] = run(par, "beet corrected only, published costs",
                                   price_override=beet)
    out["runs"]["cost2022_only"] = run(par, "consistent 2022 costs only, drift prices",
                                       cost_override=c22)
    out["runs"]["corrected_2025w"] = run(par, "CORRECTED: beet official, 2025w costs",
                                         price_override=beet, cost_override=c25w)
    out["runs"]["corrected_2022"] = run(par, "CORRECTED CHECK: beet official, 2022 costs",
                                        price_override=beet, cost_override=c22)
    out["runs"]["corrected_2025w_flat_prices"] = run(
        par, "CORRECTED 2025w costs, flat last observed prices",
        price_override=flat, cost_override=c25w)

    rows = []
    for name, rec in out["runs"].items():
        for lv in LEVELS:
            r = rec["rungs"][f"{lv:.2f}"]
            rows.append({"run": name, "cover": lv,
                         "margin_bn": None if "margin" not in r else r["margin"] / 1e9,
                         "cost_vs_unconstrained_bn": (None if "cost_vs_unconstrained" not in r
                                                      else r["cost_vs_unconstrained"] / 1e9),
                         "ceiling_cover": rec["ceiling_cover"]})
    import pandas as pd
    pd.DataFrame(rows).to_csv(m.PROC_DIR / "corrected_run_cycle4_ladder.csv",
                              index=False, float_format="%.17g")
    with open(m.PROC_DIR / "results_corrected_run_cycle4.json", "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print("\nWrote data/processed/results_corrected_run_cycle4.json and "
          "data/processed/corrected_run_cycle4_ladder.csv")


if __name__ == "__main__":
    main()
