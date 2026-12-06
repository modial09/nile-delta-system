"""Section 7 berseem break even rerun on the corrected Form B basis, cycle 4.

The corrected run memo (src/corrected_run_cycle4.py) rebuilt the headline
ladder on a consistent cost basis, Form B: every rival crop bridged from
its official 2022 cost by the wheat cost factor 2.174363 instead of by the
consumer price factor alone, wheat unchanged at its ARC budget. That memo
flagged that the Section 7 berseem break even was not rerun on that basis.

This module reruns it, using the same machinery as
procurement_methods.breakeven_mode: the same bisection (60 iterations,
upper bound 200,000 pounds per tonne), the same central response curve
from data/processed/results_grid.json, the same blended value definition
(only the delivered share earns the state price, the rest earns the farm
gate price), and the same full delivery reading. The published basis is
recomputed first and checked against the saved results in
data/processed/results_methods_delivery.json before any corrected number
is read. The only input that changes on Form B is the berseem cost,
taken from corrected_run_cycle4.costs_2025w: 50,694 pounds per hectare
against 45,674 published. The berseem price is a constructed feed value
(0.125 times the maize price) and does not change, because Form B keeps
the drift prices and its only price correction, sugar beet, enters
neither the berseem margin nor the wheat blended value. The wheat cost
is unchanged at 82,067 pounds per hectare, and the script asserts that.

Nothing published is overwritten. This module writes only
data/processed/results_berseem_rerun_cycle4.json and
data/processed/berseem_rerun_cycle4_table.csv.

Usage:
  .venv/bin/python src/berseem_rerun_cycle4.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocation_model as m
import corrected_run_cycle4 as cr
import procurement_model as v7


def breakeven_table(par, berseem_cost, central, alt):
    """Replicates procurement_methods.breakeven_mode for one berseem cost."""
    berseem_margin = (float(par["price"]["Berseem"]["expected"])
                      * float(par["yield"]["Berseem"]["expected"]["Beheira"])
                      - float(berseem_cost))
    wheat_cost = float(par["cost"]["Wheat"])
    out = {}
    for d in m.DISTRICTS:
        y = float(par["yield"]["Wheat"]["expected"][d])
        needed_blend = (berseem_margin + wheat_cost) / y
        full = needed_blend

        def blended(p_t):
            s = v7.share_of(central, p_t / alt)
            return s * p_t + (1 - s) * alt

        lo_p, hi_p = alt, 200_000.0
        if blended(hi_p) < needed_blend:
            be_blend = None
        else:
            for _ in range(60):
                mid = 0.5 * (lo_p + hi_p)
                if blended(mid) < needed_blend:
                    lo_p = mid
                else:
                    hi_p = mid
            be_blend = 0.5 * (lo_p + hi_p)
        out[d] = {"yield_t_ha": y, "needed_value_per_tonne": needed_blend,
                  "breakeven_ardeb_blended": (be_blend * v7.ARDEB_T
                                              if be_blend else None),
                  "breakeven_ardeb_full_delivery": full * v7.ARDEB_T}
    return berseem_margin, wheat_cost, out


def main():
    par = m.load_all()
    alt = float(par["price"]["Wheat"]["expected"])
    grid = json.loads((m.PROC_DIR / "results_grid.json").read_text())
    central = grid["response"]["central"]
    saved = json.loads((m.PROC_DIR / "results_methods_delivery.json").read_text())["breakeven"]

    pub_cost = float(par["cost"]["Berseem"])
    pub_margin, pub_wheat_cost, pub = breakeven_table(par, pub_cost, central, alt)

    worst = 0.0
    for d in m.DISTRICTS:
        for key in ("breakeven_ardeb_blended", "breakeven_ardeb_full_delivery"):
            worst = max(worst, abs(pub[d][key] - saved["by_governorate"][d][key]))
    assert worst < 1e-6, f"published reproduction off by {worst}"
    assert abs(pub_margin - saved["berseem_margin_per_ha"]) < 1e-6
    print(f"Published basis reproduced: berseem margin {pub_margin:,.2f} pounds "
          f"per hectare on a berseem cost of {pub_cost:,.2f}; largest break even "
          f"difference against the saved results is {worst:.2e} pounds per ardeb.")

    c25w, wheat_factor = cr.costs_2025w()
    fb_cost = float(c25w["Berseem"])
    assert abs(float(c25w["Wheat"]) - pub_wheat_cost) < 1e-6, "wheat cost moved on Form B"
    fb_margin, _, fb = breakeven_table(par, fb_cost, central, alt)
    print(f"Form B basis: wheat factor {wheat_factor:.6f}; berseem cost "
          f"{fb_cost:,.2f} pounds per hectare; berseem margin {fb_margin:,.2f} "
          f"pounds per hectare; wheat cost unchanged at {pub_wheat_cost:,.2f}.")

    def rng(tab, key):
        vals = [tab[d][key] for d in m.DISTRICTS]
        lo_d = min(m.DISTRICTS, key=lambda d: tab[d][key])
        hi_d = max(m.DISTRICTS, key=lambda d: tab[d][key])
        return {"min": min(vals), "min_governorate": lo_d,
                "max": max(vals), "max_governorate": hi_d}

    out = {
        "berseem_price_egp_per_tonne_expected": float(par["price"]["Berseem"]["expected"]),
        "berseem_yield_t_per_ha": float(par["yield"]["Berseem"]["expected"]["Beheira"]),
        "wheat_cost_egp_per_ha_both_bases": pub_wheat_cost,
        "wheat_farm_gate_egp_per_tonne_expected": alt,
        "wheat_factor_form_b": wheat_factor,
        "published_reproduction_max_abs_diff_egp_per_ardeb": worst,
        "published": {"berseem_cost_egp_per_ha": pub_cost,
                      "berseem_margin_egp_per_ha": pub_margin,
                      "needed_wheat_revenue_egp_per_ha": pub_margin + pub_wheat_cost,
                      "blended_range": rng(pub, "breakeven_ardeb_blended"),
                      "full_delivery_range": rng(pub, "breakeven_ardeb_full_delivery"),
                      "by_governorate": pub},
        "form_b": {"berseem_cost_egp_per_ha": fb_cost,
                   "berseem_margin_egp_per_ha": fb_margin,
                   "needed_wheat_revenue_egp_per_ha": fb_margin + pub_wheat_cost,
                   "blended_range": rng(fb, "breakeven_ardeb_blended"),
                   "full_delivery_range": rng(fb, "breakeven_ardeb_full_delivery"),
                   "by_governorate": fb},
    }
    with open(m.PROC_DIR / "results_berseem_rerun_cycle4.json", "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    import pandas as pd
    rows = []
    for d in m.DISTRICTS:
        rows.append({"governorate": d, "wheat_yield_t_per_ha": pub[d]["yield_t_ha"],
                     "published_blended_egp_per_ardeb": pub[d]["breakeven_ardeb_blended"],
                     "form_b_blended_egp_per_ardeb": fb[d]["breakeven_ardeb_blended"],
                     "published_full_delivery_egp_per_ardeb": pub[d]["breakeven_ardeb_full_delivery"],
                     "form_b_full_delivery_egp_per_ardeb": fb[d]["breakeven_ardeb_full_delivery"]})
    pd.DataFrame(rows).to_csv(m.PROC_DIR / "berseem_rerun_cycle4_table.csv",
                              index=False, float_format="%.17g")
    for label, tab in (("published blended", pub), ("form B blended", fb),
                       ("published full delivery", pub), ("form B full delivery", fb)):
        key = "breakeven_ardeb_blended" if "blended" in label else "breakeven_ardeb_full_delivery"
        r = rng(tab, key)
        print(f"{label}: {r['min']:,.2f} ({r['min_governorate']}) to "
              f"{r['max']:,.2f} ({r['max_governorate']}) pounds per ardeb")
    print("\nWrote data/processed/results_berseem_rerun_cycle4.json and "
          "data/processed/berseem_rerun_cycle4_table.csv")


if __name__ == "__main__":
    main()
