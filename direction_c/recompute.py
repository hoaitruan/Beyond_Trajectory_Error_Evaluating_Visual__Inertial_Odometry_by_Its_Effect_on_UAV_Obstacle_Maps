#!/usr/bin/env python3
"""Recompute the Direction C results from the published row tables and compare them with analyze.json.

    python3 recompute.py           recompute and compare; exit code 1 on any disagreement
    python3 recompute.py --fault   control: remove one dangerous label first; the comparison must then fail

Needs numpy and pandas. The statistics come from the frozen program DIRC_analyze_20261127.py, imported unchanged.
Starting from row tables, this does not repeat the step from flight recordings and maps to rows.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import DIRC_analyze_20261127 as D

TOL = 1e-6
stored = json.loads((HERE / "analyze.json").read_text())
bad = []


def check(name, new, old):
    new, old = np.atleast_1d(np.asarray(new, float)), np.atleast_1d(np.asarray(old, float))
    ok = new.shape == old.shape and bool(np.all(np.abs(new - old) <= TOL))
    if not ok:
        bad.append(name)
    print(f"{'ok  ' if ok else 'DIFF'} {name}: {np.round(new, 4).tolist()}" + ("" if ok else f"  stored {np.round(old, 4).tolist()}"))


def check_comparison(name, r, s):
    check(f"{name}, mean gain per flight", r["mean_flight_dAUC"], s["mean_flight_dAUC"])
    check(f"{name}, 95 % interval", r["ci95"], s["ci95"])
    check(f"{name}, sign-flip p", r["sign_flip_p_two_sided"], s["sign_flip_p_two_sided"])
    check(f"{name}, pooled gain", r["pooled_dAUC"], s["pooled_dAUC"])
    check(f"{name}, pooled 95 % interval", r["pooled_ci95"], s["pooled_ci95"])
    check(f"{name}, gain of each flight", [r["per_flight_dAUC"].get(f, np.nan) for f in D.FLIGHTS],
          [s["per_flight_dAUC"][f] for f in D.FLIGHTS if f in s["per_flight_dAUC"]])


def check_hashes():
    for line in (HERE / "PREREG_FREEZE.txt").read_text().splitlines():
        part = line.split()
        if len(part) == 2 and len(part[0]) == 64:
            p = HERE / Path(part[1]).name
            if not p.exists():
                print(f"--   frozen file not published here: {p.name}"); continue
            same = hashlib.sha256(p.read_bytes()).hexdigest() == part[0]
            print(f"{'ok  ' if same else 'DIFF'} frozen file unchanged: {p.name}")
            if not same:
                bad.append(p.name)


def column_auc(g, c):
    v = g[c].to_numpy(float); m = np.isfinite(v)
    return D.auc(v[m], g.hz.to_numpy(bool)[m])


def main():
    check_hashes()
    G = {c: pd.read_csv(HERE / f"rows_gate_{c}.csv") for c in D.COND}
    if "--fault" in sys.argv:
        g = G["D205"]
        i = g.index[g.hz & np.isfinite(g.ape_posyaw)][0]
        g.loc[i, "hz"] = False
        print(f"control: dangerous label of row {i} removed")
    rng = np.random.default_rng(D.SEED); draws = {}
    for c in D.COND:
        # Window chosen again without the flight it is used on, as in the plan.
        g, lag, _ = D.add_lofo(G[c].drop(columns=["rpe_lofo", "rpe_lowo"])); G[c] = g
        s = stored[f"descriptive_{c}"]
        check(f"{c}: number of checks", len(g), s["n_rows"])
        check(f"{c}: dangerous checks", int(g.hz.sum()), s["n_hazard"])
        check(f"{c}: fixed window chosen for each flight (s)", [lag[f] for f in D.FLIGHTS], [stored[f"lofo_lag_{c}"][f] for f in D.FLIGHTS])
        for p in D.PRED_ALL:
            check(f"{c}: pooled AUC of {p}", column_auc(g, p), s["pooled_auc"][p])
        draws[c] = D.boot_draws(D.meta_of(g), D.N_BOOT, rng)

    def run(a, b, c):
        g = G[c]
        return D.compare(D.meta_of(g), g.hz.to_numpy(bool), g[a].to_numpy(float), g[b].to_numpy(float), draws[c])

    primary = run(*D.PRIMARY, "D205")
    check_comparison("primary", primary, stored["primary"])
    ps = {}
    for a, b, c in D.SECONDARY:
        k = f"{a}_vs_{b}_{c}"; r = run(a, b, c); ps[k] = r["sign_flip_p_two_sided"]
        check_comparison(k, r, stored["secondary"][k])
    for k, v in D.holm(ps).items():
        check(f"{k}, Holm p", v, stored["secondary"][k]["holm_p"])

    real = pd.read_csv(HERE / "rows_real_corrected_D205.csv"); s = stored["real_corrected"]["D205"]
    check("VIO error: dangerous checks", int(real.hz.sum()), s["n_hazard"])
    for p, v in s["pooled_auc"].items():
        check(f"VIO error: pooled AUC of {p}", column_auc(real, p), v)

    # Added after the results were known, not part of the frozen plan: the 3 repeats of a route are near copies.
    cells = {}
    for f, v in primary["per_flight_dAUC"].items():
        cells.setdefault(f.rsplit("_r", 1)[0], []).append(v)
    means = {k: float(np.mean(v)) for k, v in cells.items()}
    print("\nNot in the plan, counting the 4 world-route combinations instead of 12 flights:")
    print("  gain", {k: round(v, 3) for k, v in means.items()}, " sign-flip p", D.sign_flip_p(means.values()))

    print(f"\n{'ALL VALUES MATCH analyze.json' if not bad else 'MISMATCH in: ' + '; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
