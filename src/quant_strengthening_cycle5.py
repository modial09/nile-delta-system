"""Cycle 5 quant strengthening tests, 6 Dec 2026.

Three tests on the model's real data, each in its simplest correct form.

1. CVaR optimisation. The frontier has always reported the conditional
   value at risk of the margin (alpha 0.25) but never optimised it.
   This test adds the Rockafellar and Uryasev linearisation to the
   capped 25 percent cover problem: maximise CVaR alone, and maximise
   expected margin subject to CVaR at least 1 billion pounds above
   the nominal plan's CVaR (a 3 billion lift was tested first and is
   infeasible, because maximising CVaR alone gains only about 1.22
   billion). Both plans are read back through
   scenario_results on the same 27 scenarios and stated weights.

2. Empirical inflow frequencies. The scenario weights are stated
   planning weights (dry 0.30, normal 0.45, high 0.25). The 1871 to
   1970 Aswan record in data/external defines the year type bands but
   its frequencies are used nowhere. This test counts the record's
   own band shares, rebuilds the scenario weights from them, and
   re-solves the capped 0 and 25 percent rungs. It is a sensitivity
   on the weights, not a replacement: the record predates the High
   Dam operating regime, so its frequencies are not claimed as
   today's probabilities.

3. Decomposition verification. Given a fixed first stage plan, the
   recourse problem separates exactly by scenario. This test checks
   that the 27 single scenario evaluations in evaluate() reproduce
   the monolith solve's expected margin and minimum scenario wheat
   for the nominal 25 percent plan. It verifies the decomposition
   used by every replay in methods.py; it is not a Benders solver.

Usage:
  .venv/bin/python src/quant_strengthening_cycle5.py all
"""

import json
import sys
import time
from pathlib import Path

import pulp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allocation_model as m

ALPHA = 0.25
COVER = 0.25
CVAR_LIFT = 1_000_000_000.0
OUT = {}


def add_cvar(prob, par, vars_):
    """Rockafellar Uryasev variables for CVaR of the scenario margins.
    Returns the linear expression eta minus (1/alpha) sum p_s u_s,
    whose maximum over eta equals CVaR and which is a valid lower
    bound on CVaR for any feasible eta and u."""
    scen = par["scenarios"]
    eta = pulp.LpVariable("cvar_eta", lowBound=None)
    expr = eta
    for s in scen:
        u = pulp.LpVariable(f"cvar_u_{m.skey(*s)}", lowBound=0)
        prob += (u >= eta - vars_["margin_scen"][s], f"CVaRdef_{m.skey(*s)}")
        expr = expr - (par["prob"][s] / ALPHA) * u
    return expr


def solve_plan(par, prob, vars_):
    st = m.solve(prob)
    if st != "Optimal":
        return None
    res = m.scenario_results(par, vars_)
    return {"margin": res["margin"],
            "cvar": m.cvar_of(res["margin_by_scenario"], par["prob"], ALPHA),
            "wheat_min": res["wheat_min"], "wheat_expected": res["wheat_expected"]}


def cvar_tests(par):
    print("TEST 1: CVaR optimisation at capped 25 percent cover")
    t0 = time.time()
    prob, v = m.build(par, floor_cover=COVER, caps=True)
    nom = solve_plan(par, prob, v)
    print(f"  nominal: expected {nom['margin']:,.0f}, CVaR {nom['cvar']:,.0f}, "
          f"seconds {time.time()-t0:.1f}")
    OUT["nominal"] = nom

    t0 = time.time()
    prob, v = m.build(par, floor_cover=COVER, caps=True)
    expr = add_cvar(prob, par, v)
    prob.setObjective(expr)
    mx = solve_plan(par, prob, v)
    print(f"  max CVaR: expected {mx['margin']:,.0f}, CVaR {mx['cvar']:,.0f}, "
          f"seconds {time.time()-t0:.1f}")
    OUT["max_cvar"] = mx

    t0 = time.time()
    prob, v = m.build(par, floor_cover=COVER, caps=True)
    expr = add_cvar(prob, par, v)
    prob += (expr >= nom["cvar"] + CVAR_LIFT, "CVaRlift")
    tr = solve_plan(par, prob, v)
    if tr is None:
        print(f"  max expected with CVaR lifted by {CVAR_LIFT:,.0f}: NOT OPTIMAL "
              f"(infeasible or timeout), seconds {time.time()-t0:.1f}")
        OUT["cvar_lift_1bn"] = None
        OUT["cvar_summary"] = {
            "max_cvar_gain_bn": (mx["cvar"] - nom["cvar"]) / 1e9,
            "max_cvar_expected_cost_bn": (nom["margin"] - mx["margin"]) / 1e9,
            "lift_1bn_feasible": False}
        print(f"  summary: {OUT['cvar_summary']}")
        return nom
    print(f"  max expected with CVaR lifted by {CVAR_LIFT:,.0f}: "
          f"expected {tr['margin']:,.0f}, CVaR {tr['cvar']:,.0f}, "
          f"seconds {time.time()-t0:.1f}")
    OUT["cvar_lift_1bn"] = tr
    OUT["cvar_summary"] = {
        "max_cvar_gain_bn": (mx["cvar"] - nom["cvar"]) / 1e9,
        "max_cvar_expected_cost_bn": (nom["margin"] - mx["margin"]) / 1e9,
        "lift_expected_cost_bn": (nom["margin"] - tr["margin"]) / 1e9,
        "lift_cvar_gain_bn": (tr["cvar"] - nom["cvar"]) / 1e9}
    print(f"  summary: {OUT['cvar_summary']}")
    return nom


def empirical_tests(par):
    print("TEST 2: empirical inflow band frequencies from the 1871 to 1970 record")
    flows = par["flows"]
    mean_flow = float(flows.mean())
    lo_edge, hi_edge = 0.85 * mean_flow, 1.08 * mean_flow
    shares = {"dry": float((flows < lo_edge).mean()),
              "normal": float(((flows >= lo_edge) & (flows <= hi_edge)).mean()),
              "high": float((flows > hi_edge).mean())}
    print(f"  record shares: {shares} against stated "
          f"{{'dry': 0.30, 'normal': 0.45, 'high': 0.25}}")
    par_e = dict(par)
    par_e["prob"] = {(w, l): m.STORAGE_W[w[0]] * shares[w[1]] * m.LAYER_PROB[l]
                     for (w, l) in par["scenarios"]}
    res = {}
    for lv in (0.0, COVER):
        t0 = time.time()
        prob, v = m.build(par_e, floor_cover=lv, caps=True)
        r = solve_plan(par_e, prob, v)
        res[f"{lv:.2f}"] = r
        print(f"  empirical weights cover {lv*100:.0f}: expected {r['margin']:,.0f}, "
              f"CVaR {r['cvar']:,.0f}, seconds {time.time()-t0:.1f}")
    cost_e = res["0.00"]["margin"] - res["0.25"]["margin"]
    print(f"  guarantee cost at 25 percent under empirical weights: {cost_e:,.0f}")
    OUT["empirical"] = {"band_shares": shares, "rungs": res,
                        "guarantee_cost_25": cost_e}


def decomposition_test(par, nom):
    print("TEST 3: scenario decomposition verification on the nominal plan")
    prob, v = m.build(par, floor_cover=COVER, caps=True)
    st = m.solve(prob)
    assert st == "Optimal", st
    mono = m.scenario_results(par, v)
    nom = {"margin": mono["margin"], "wheat_min": mono["wheat_min"]}
    plan = m.plan_of(v)
    t0 = time.time()
    ev = m.evaluate(par, plan)
    secs = time.time() - t0
    d_margin = abs(ev["margin"] - nom["margin"])
    d_wheat = abs(ev["wheat_min"] - nom["wheat_min"])
    print(f"  monolith expected {nom['margin']:,.0f} vs decomposed {ev['margin']:,.0f}, "
          f"diff {d_margin:,.2f} pounds | min wheat diff {d_wheat:,.2f} tonnes | "
          f"27 subproblems in {secs:.1f} seconds, all feasible {ev['all_feasible']}")
    OUT["decomposition"] = {"margin_abs_diff": d_margin, "wheat_min_abs_diff": d_wheat,
                            "seconds_27_subproblems": secs,
                            "all_feasible": ev["all_feasible"]}


if __name__ == "__main__":
    par = m.load_all()
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    saved = m.PROC_DIR / "results_quant_strengthening_cycle5.json"
    if saved.exists():
        OUT.update(json.loads(saved.read_text()))
    if mode in ("all", "cvar"):
        nom = cvar_tests(par)
    else:
        nom = OUT.get("nominal")
    if mode in ("all", "rest"):
        if nom is None:
            prob, v = m.build(par, floor_cover=COVER, caps=True)
            nom = solve_plan(par, prob, v)
            OUT["nominal"] = nom
        empirical_tests(par)
        decomposition_test(par, nom)
    path = m.PROC_DIR / "results_quant_strengthening_cycle5.json"
    with open(path, "w") as fh:
        json.dump(OUT, fh, indent=1, default=float)
    print(f"Written to {path}")
