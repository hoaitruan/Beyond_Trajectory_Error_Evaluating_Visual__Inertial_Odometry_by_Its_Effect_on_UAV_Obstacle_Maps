#!/usr/bin/env python3
"""How well would each error measure work as an alarm? Descriptive, written on 2 January 2027 after the results were known.

    python3 operating_points.py

Not part of the frozen plan. Uses the 6,560 checks that have an absolute error. Prints, per map setting:
AUC per route and per error profile, the share of dangerous checks caught when 5 % or 10 % of safe checks raise an
alarm (level set inside each route), and what happens when the level is set on three routes and used on the fourth.
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import DIRC_analyze_20261127 as D

M = {"ape_posyaw": "absolute", "rpe_lag_5": "RPE 5 s", "rpe_effd": "RPE@effd", "disp_effd": "disp@effd"}
stored = json.loads((HERE / "analyze.json").read_text())


def level(s, hz, far):
    return np.quantile(s[~hz], 1 - far, method="higher")


def table(groups, f):
    print(pd.DataFrame({k: f(d) for k, d in groups}).T.to_string(float_format=lambda v: f"{v:.3f}"))


for cond, name in (("D205", "standard forgetting"), ("nodecay", "no forgetting")):
    g = pd.read_csv(HERE / f"rows_gate_{cond}.csv")
    a = D.auc(g.rpe_effd.to_numpy(float), g.hz.to_numpy(bool))
    if abs(a - stored[f"descriptive_{cond}"]["pooled_auc"]["rpe_effd"]) > 1e-9:
        sys.exit(f"{cond}: tables do not match analyze.json")
    g = g[np.isfinite(g.ape_posyaw)].copy()
    g["route"] = g.world + "_" + g.traj
    g["profile"] = g.run.str.replace("_gate", "")
    print(f"\n=== {name}: {len(g)} checks, {int(g.hz.sum())} dangerous")
    auc = lambda d: {**{n: D.auc(d[m].to_numpy(float), d.hz.to_numpy(bool)) for m, n in M.items()}, "dangerous": int(d.hz.sum())}
    print("\nAUC per route"); table(g.groupby("route"), auc)
    print("\nAUC per flight"); table(g.groupby("flight"), auc)
    print("\nAUC per error profile (few dangerous checks: read with care)"); table(g.groupby("profile"), auc)
    for far in (0.05, 0.10):
        print(f"\nDangerous checks caught at {far:.0%} false alarms, level set inside the route")
        table(g.groupby("route"), lambda d: {n: (d[m][d.hz] > level(d[m], d.hz, far)).mean() for m, n in M.items()})
    print("\nLevel set for 5 % false alarms on the other three routes: caught / false alarms on this route")
    out = {}
    for r, d in g.groupby("route"):
        o = g[g.route != r]
        out[r] = {n: "{:.2f} / {:.2f}".format((d[m][d.hz] > level(o[m], o.hz, .05)).mean(), (d[m][~d.hz] > level(o[m], o.hz, .05)).mean()) for m, n in M.items()}
    print(pd.DataFrame(out).T.to_string())
