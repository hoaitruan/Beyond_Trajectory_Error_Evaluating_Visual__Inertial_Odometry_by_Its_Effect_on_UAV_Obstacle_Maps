#!/usr/bin/env python3
"""DIRC_analyze_20261127.py -- Direction C analysis, frozen with PREREG_DIRC_20261127.md (CONFIRMATORY for `nulltest` and
`analyze`; `selftest` uses synthetic data only). Runs INSIDE the container (pandas). Read-only on every input; writes only to a
new output folder.
  selftest <out>   synthetic checks of every function (alignment, standard RPE, outcome flag, AUC, per-flight dAUC, sign-flip,
                   two-level bootstrap, LOFO / LOWO lag choice, Holm, verdict table). No flight data.
  nulltest <out>   PREREG §4: confirmation null test on the 8 unused flights (outcome only; no predictor is read or computed).
  analyze  <out>   PREREG §5-§8: outcome rows, predictors, primary + secondary comparisons, real-VIO (descriptive).
Definitions: PREREG_DIRC_20261127.md (DIRC root). Outcome O-env-LHS15 exactly as EXPLORATORY_B8S4_outcomes.py (share_N(edeg -
max(E_0, E_1..15) > 0.30) > 0.01, N = finite edeg, S keys sha1 must match)."""
import itertools, json, sys
from pathlib import Path
import numpy as np
REPO = Path("/workspaces/dfrog"); RQ = REPO / "research/dfrog/rq2_map_corruption"; LOGS = REPO / "logs/rq2_map_corruption"
GB = LOGS / "gate_b"; DIRC = GB / "DIRC_20261127"; RUNS = DIRC / "runs_20261127"
R3, R4 = GB / "EXPLORATORY_B8S3_20261113", GB / "EXPLORATORY_B8S4_20261114"
R4_REDO = ("redo_20261114", "redo_20261115", "redo_20261116")
TH, HZ, MARGIN, N_BOOT, SEED, BLOCK = 0.30, 0.01, 0.03, 1000, 20261019, 5
LAGS = (0.5, 1.0, 2.0, 5.0, 10.0, 20.0)
FLIGHTS = [f"gb_{w}_{t}_r{n}" for w in ("gbpf", "gbzz") for t in ("OW", "OB") for n in (1, 2, 3)]
DEV = ("gb_gbzz_OW_r1", "gb_gbzz_OB_r1", "gb_gbpf_OW_r3", "gb_gbpf_OB_r1")
UNUSED = tuple(f for f in FLIGHTS if f not in DEV)
GATE = [f"{fam}_gate_{p}" for fam in ("trans", "yaw") for p in ("L", "SH", "RS", "SR")]          # 8 gate runs (Gate B P1 rows)
SPECS23 = [f"{fam}_{mg}_{p}" for fam in ("trans", "yaw") for mg in ("anchor", "gate") for p in ("L", "SH", "RS", "SR", "PW")] + \
          [f"joint_r07_J{j}" for j in (1, 2, 3)]
COND = ("D205", "nodecay")
PRIMARY = ("rpe_effd", "ape_posyaw")
SECONDARY = [("rpe_effd", "rpe_lofo", "D205"), ("rpe_effd", "disp_effd", "D205"), ("rpe_effd", "ape_se3", "D205"),
             ("rpe_effd", "ape_posyaw", "nodecay")]
PRED_ALL = ["rpe_effd", "ape_posyaw", "ape_se3", "ape_t"] + [f"rpe_lag_{d:g}" for d in LAGS] + \
           ["rpe_lofo", "rpe_lowo", "disp_effd", "rpe1s_legacy"]


# ------------------------------------------------------------------ generic statistics
def auc(score, y):
    score = np.asarray(score, float); y = np.asarray(y, bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        return np.nan
    order = np.argsort(score, kind="mergesort"); s = score[order]; rk = np.empty(len(s))
    i = 0
    while i < len(s):                                   # average ranks for ties (same as pandas rank())
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        rk[i:j + 1] = (i + j) / 2.0 + 1.0; i = j + 1
    r = np.empty(len(s)); r[order] = rk
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def flight_dauc(fl, hz, a, b):
    """per-flight dAUC = AUC(a) - AUC(b) on rows where both are finite; eligible iff both classes present. -> {flight: dAUC}"""
    out = {}
    for f in np.unique(fl):
        m = (fl == f) & np.isfinite(a) & np.isfinite(b)
        y = hz[m]
        if y.any() and (~y).any():
            out[f] = auc(a[m], y) - auc(b[m], y)
    return out


def pooled_dauc(hz, a, b):
    m = np.isfinite(a) & np.isfinite(b)
    return auc(a[m], hz[m]) - auc(b[m], hz[m])


def sign_flip_p(vals):
    """exact two-sided sign-flip test of mean(vals) = 0 over flights (all 2^n sign patterns)"""
    v = np.asarray(list(vals), float); n = len(v)
    if n == 0:
        return np.nan
    obs = abs(v.mean()); cnt = 0; tot = 0
    for s in itertools.product((1.0, -1.0), repeat=n):
        tot += 1; cnt += abs((np.array(s) * v).mean()) >= obs - 1e-12
    return cnt / tot


def boot_draws(meta, n_boot, rng):
    """two-level cluster bootstrap index sets, x_analyze.make_boot scheme: flights resampled with replacement within each
    (world, traj) cell; a drawn flight brings all its runs; within each run, consecutive BLOCK-row blocks (rows sorted by t_s)
    resampled with replacement. meta: dict with arrays flight, world, traj, run, t_s. Returns list of (idx, copy_id) arrays."""
    fl, wo, tr, run, ts = (meta[k] for k in ("flight", "world", "traj", "run", "t_s"))
    cells = {}
    for f in np.unique(fl):
        i0 = np.flatnonzero(fl == f)[0]; cells.setdefault((wo[i0], tr[i0]), []).append(f)
    blocks = {}
    for f in np.unique(fl):
        blocks[f] = []
        for r_ in np.unique(run[fl == f]):
            ii = np.flatnonzero((fl == f) & (run == r_)); ii = ii[np.argsort(ts[ii], kind="mergesort")]
            blocks[f].append([ii[j:j + BLOCK] for j in range(0, len(ii), BLOCK)])
    draws = []
    for _ in range(n_boot):
        idx, cid, c = [], [], 0
        for key in sorted(cells):
            fs = cells[key]
            for f in rng.choice(np.array(fs), len(fs), replace=True):
                for bl in blocks[f]:
                    for j in rng.integers(0, len(bl), len(bl)):
                        idx.append(bl[j]); cid.append(np.full(len(bl[j]), c))
                c += 1
        draws.append((np.concatenate(idx), np.concatenate(cid)))
    return draws


def compare(meta, hz, a, b, draws):
    """flight-level estimand (mean per-flight dAUC) with bootstrap CI, sign-flip p, and the pooled dAUC with bootstrap CI"""
    pf = flight_dauc(meta["flight"], hz, a, b)
    est = float(np.mean(list(pf.values()))) if pf else np.nan
    bm, bp = [], []
    for idx, cid in draws:
        d = flight_dauc(cid, hz[idx], a[idx], b[idx])
        bm.append(np.mean(list(d.values())) if d else np.nan); bp.append(pooled_dauc(hz[idx], a[idx], b[idx]))
    ci = np.nanpercentile(np.array(bm, float), [2.5, 97.5]).tolist() if np.isfinite(bm).any() else [np.nan, np.nan]
    cip = np.nanpercentile(np.array(bp, float), [2.5, 97.5]).tolist() if np.isfinite(bp).any() else [np.nan, np.nan]
    return {"per_flight_dAUC": {k: round(v, 6) for k, v in pf.items()}, "n_eligible_flights": len(pf), "mean_flight_dAUC": est,
            "ci95": ci, "sign_flip_p_two_sided": sign_flip_p(pf.values()), "pooled_dAUC": pooled_dauc(hz, a, b), "pooled_ci95": cip,
            "n_rows_paired": int((np.isfinite(a) & np.isfinite(b)).sum())}


def verdict(lo, hi, n_eligible, min_flights=6):
    """PREREG §7 interpretation table"""
    if not (np.isfinite(lo) and np.isfinite(hi)) or n_eligible < min_flights:
        return "not testable"
    if lo > 0:
        return "superior (practically small)" if hi < MARGIN else "superior"
    if hi < 0:
        return "inferior"
    if lo > -MARGIN and hi < MARGIN:
        return "equivalent"
    return "inconclusive"


def holm(pvals):
    """Holm step-down adjusted p-values (dict name -> p)"""
    items = sorted(pvals.items(), key=lambda kv: kv[1]); m = len(items); adj = {}; run = 0.0
    for r, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - r) * p)); adj[k] = run
    return adj


def choose_lag(fl, hz, lagcols, exclude):
    """lag maximising pooled AUC on rows NOT in `exclude` (boolean mask); ties -> the shorter lag"""
    best, bv = None, -np.inf
    for d, v in lagcols:
        m = ~exclude & np.isfinite(v)
        a_ = auc(v[m], hz[m])
        if np.isfinite(a_) and a_ > bv + 1e-12:
            best, bv = d, a_
    return best


# ------------------------------------------------------------------ pose baselines
def yaw_align(src, dst):
    """4-DoF (yaw + translation) least squares: R_z(th) src + t ~ dst (rpg posyaw)"""
    ms, md = src.mean(0), dst.mean(0); a, b = src - ms, dst - md
    th = np.arctan2(np.sum(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]), np.sum(a[:, 0] * b[:, 0] + a[:, 1] * b[:, 1]))
    c, s = np.cos(th), np.sin(th); Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    return Rz, md - Rz @ ms


def se3_align(src, dst):
    """6-DoF Kabsch / Umeyama without scale: R src + t ~ dst"""
    ms, md = src.mean(0), dst.mean(0); H = (src - ms).T @ (dst - md); U, _, Vt = np.linalg.svd(H)
    S = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Rm = Vt.T @ S @ U.T
    return Rm, md - Rm @ ms


def causal_aligned_ape(t, pe, pt, valid, win, evals, kind, min_n=10, min_path=0.5):
    """PREREG §5: per evaluation frame k, align estimated camera positions to GT over valid window frames up to k; |aligned
    p̂_k - p_k|; NaN if < min_n poses or < min_path m of GT path."""
    al = yaw_align if kind == "posyaw" else se3_align
    out = {}
    wv = np.array([j for j in win if valid[j]])
    for k in evals:
        J = wv[wv <= k]
        if len(J) < min_n or np.sum(np.linalg.norm(np.diff(pt[J], axis=0), axis=1)) < min_path or not valid[k]:
            out[k] = np.nan; continue
        Rm, tv = al(pe[J], pt[J]); out[k] = float(np.linalg.norm(Rm @ pe[k] + tv - pt[k]))
    return out


def run_ate(pe, pt, valid, win, kind):
    J = np.array([j for j in win if valid[j]]); al = yaw_align if kind == "posyaw" else se3_align
    Rm, tv = al(pe[J], pt[J]); return float(np.sqrt(np.mean(np.sum((pe[J] @ Rm.T + tv - pt[J]) ** 2, 1))))


def qrot(q, v):
    x, y, z, w = q; u = np.array([x, y, z]); return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def qconj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]])


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def rel_trans(pt, qt, pe, qe, i, k):
    """standard RPE translation (evo; = review_b.rel_trans = rq2mc.rel_err_vec), vehicle poses, pair (i, k)"""
    dp_r = qrot(qconj(qt[i]), pt[k] - pt[i]); dq_r = qmul(qconj(qt[i]), qt[k]); dp_e = qrot(qconj(qe[i]), pe[k] - pe[i])
    return float(np.linalg.norm(qrot(qconj(dq_r), dp_e - dp_r)))


def lag_index(t, win, k, d):
    tw = t[win]; return int(win[min(int(np.searchsorted(tw, max(t[k] - d, tw[0]))), len(win) - 1)])


# ------------------------------------------------------------------ outcome
def oenv_flag(ed, E0, phases):
    """O-env-LHS15 share and flag on one evaluation row (arrays over S)"""
    N = np.isfinite(ed)
    if not N.any():
        return np.nan, None
    mx = np.nanmax(np.vstack([E0[None]] + [p[None] for p in phases]), 0)
    sh = float(np.mean((ed - mx)[N] > TH)); return sh, bool(sh > HZ)


def oenv_tie(ed, E0, phases, tie=1e-5):
    """stage-4 tie rule (EXPLORATORY_B8S4_outcomes.py): the flag differs between thresholds 0.30 -/+ 1e-5 -> tie-ambiguous (reported)"""
    N = np.isfinite(ed); mx = np.nanmax(np.vstack([E0[None]] + [p[None] for p in phases]), 0); dif = (ed - mx)[N]
    return bool((np.mean(dif > TH + tie) > HZ) != (np.mean(dif > TH - tie) > HZ)) if N.any() else False


def first_complete(cands):
    for d in cands:
        if (d / "summary.json").exists() and (d / "near_dump.npz").exists():
            return d
    return None


def redo_roots(group):
    return [RUNS / group] + sorted(DIRC.glob(f"runs_20261127_redo_*/{group}"))


def run_path(F, cond, name):
    """PREREG §3 run locations; incomplete runs are skipped in favour of their redo copies"""
    if cond == "D205" and F in DEV:
        if name.startswith("lhs"):
            return first_complete([R4 / "phase" / F / name] + [R4 / rd / "phase" / F / name for rd in R4_REDO])
        return first_complete([R3 / "specs" / F / name])
    return first_complete([r / F / name for r in redo_roots(cond)])


def envelope(F, cond):
    base = run_path(F, cond, "ctrl_identity")
    if base is None:
        return None, "ctrl_identity missing"
    b = np.load(base / "near_dump.npz"); ph = []
    for k in range(1, 16):
        p = run_path(F, cond, f"lhs{k:02d}")
        if p is None:
            return None, f"lhs{k:02d} missing"
        ph.append(np.load(p / "near_dump.npz"))
    return (b, ph), None


def outcome_rows(F, cond, d, env):
    """{frame: (share, flag)} for run dir d against the envelope; frames with S-sha mismatch -> problems"""
    b, ph = env; nd = np.load(d / "near_dump.npz"); out, prob = {}, []
    for k in sorted(int(x[5:]) for x in nd.files if x.startswith("edeg_")):
        if f"keysha1_{k}" not in b.files or str(nd[f"keysha1_{k}"]) != str(b[f"keysha1_{k}"]) or \
                any(str(p[f"keysha1_{k}"]) != str(b[f"keysha1_{k}"]) for p in ph):
            prob.append(k); continue
        args = (nd[f"edeg_{k}"].astype(np.float64), b[f"eref_{k}"].astype(np.float64), [p[f"edeg_{k}"].astype(np.float64) for p in ph])
        sh, fl = oenv_flag(*args)
        if fl is not None:
            out[k] = (sh, fl, oenv_tie(*args))
    return out, prob


def nulltest(out):
    res = {"rule": ">= 15 of 16 null offsets with 0 flagged rows on every unused flight (D205)", "flights": {}}
    ok_all = True
    for F in UNUSED:
        env, why = envelope(F, "D205")
        if env is None:
            res["flights"][F] = {"status": f"INCOMPLETE ({why})"}; ok_all = False; continue
        per, probs, ties = {}, {}, {}
        for n in range(16):
            d = first_complete([r / F / f"null{n:02d}" for r in redo_roots("null_D205")])
            if d is None:
                per[f"null{n:02d}"] = None; continue
            o, pb = outcome_rows(F, "D205", d, env)
            per[f"null{n:02d}"] = int(sum(v[1] for v in o.values())); probs[f"null{n:02d}"] = len(pb)
            ties[f"null{n:02d}"] = int(sum(v[2] for v in o.values()))
        zero = sum(1 for v in per.values() if v == 0); missing = sum(1 for v in per.values() if v is None)
        ok = missing == 0 and zero >= 15; ok_all &= ok
        res["flights"][F] = {"flagged_rows_per_offset": per, "offsets_with_0_flags": zero, "missing_runs": missing,
                             "sha_mismatch_rows": probs, "tie_ambiguous_rows": ties, "pass": ok}
    res["PASS"] = bool(ok_all)
    return res


# ------------------------------------------------------------------ analysis (PREREG §5-§8)
def predictors_for_run(F, d, frames_t, win, gtcam, gtveh, evals):
    """baseline predictors from stored poses (poses_deg.csv camera poses; vehicle poses re-derived from the spec as
    c4_analyze.run_rows does). Returns {frame: {col: value}}"""
    import pandas as pd
    sys.path[:0] = [str(RQ / "analysis"), str(RQ / "degradation")]
    import rq2mc as R
    import c4_analyze as C
    frames, gt, t, s_fr, w = C.flight_track(LOGS, F)
    sp = json.load(open(d / "spec.json"))["spec"]
    r, _, _, _ = R.degraded_camera_poses(R.D.Spec(sp["kind"], sp.get("params", {}), sp.get("seed")), frames, gt)
    pdg = pd.read_csv(d / "poses_deg.csv")
    assert np.array_equal(pdg.frame_index.to_numpy(), frames.frame_index.to_numpy())
    pe = pdg[["x", "y", "z"]].to_numpy(); valid = pdg.valid.to_numpy() == 1
    fidx = {int(f): j for j, f in enumerate(frames.frame_index)}; K = [fidx[f] for f in evals]
    py = causal_aligned_ape(t, pe, gtcam, valid, w, K, "posyaw"); ps = causal_aligned_ape(t, pe, gtcam, valid, w, K, "se3")
    out = {}
    for f, k in zip(evals, K):
        rec = {"ape_posyaw": py[k], "ape_se3": ps[k]}
        for dl in LAGS:
            i = lag_index(t, w, k, dl); rec[f"rpe_lag_{dl:g}"] = rel_trans(r.p_true, r.q_true, r.p_est, r.q_est, i, k)
        i = lag_index(t, w, k, 1.0)
        rec["rpe1s_legacy"] = float(np.linalg.norm((r.p_est[k] - r.p_est[i]) - (r.p_true[k] - r.p_true[i])))
        out[f] = rec
    ate = {"ate_run_posyaw": run_ate(pe, gtcam, valid, w, "posyaw"), "ate_run_se3": run_ate(pe, gtcam, valid, w, "se3")}
    return out, ate


def build_rows(cond, names, root_override=None):
    import pandas as pd
    sys.path[:0] = [str(RQ / "analysis"), str(RQ / "degradation")]
    import rq2mc as R
    import c4_analyze as C
    rows, problems = [], []
    for F in FLIGHTS:
        w_, tr, rep = F.split("_")[1], F.split("_")[2], int(F[-1])
        env, why = envelope(F, cond)
        if env is None:
            problems.append(f"{F} {cond}: envelope {why}"); continue
        frames, gt, t, s_fr, w = C.flight_track(LOGS, F)
        _, pcg, _, _ = R.degraded_camera_poses(R.D.Spec("identity"), frames, gt)
        for n in names:
            d = root_override(F, cond, n) if root_override else run_path(F, cond, n)
            if d is None:
                problems.append(f"{F} {cond} {n}: run missing"); continue
            oc, pb = outcome_rows(F, cond, d, env)
            if pb:
                problems.append(f"{F} {cond} {n}: {len(pb)} frames S-sha mismatch")
            meta = {"world": w_, "traj": tr, "rep": rep, "run": n}
            rr = pd.DataFrame(C.run_rows(LOGS, d, F, meta))
            ap = pd.read_csv(d / "age_pred.csv"); ap = ap[ap["class"] == "corr_near"]
            rr = rr.drop(columns=[c for c in ("rpe_effd_q95", "disp_effd_q95") if c in rr]).merge(
                ap[["frame_index", "rpe_effd_q95", "disp_effd_q95"]], on="frame_index", how="left")
            rr = rr[rr.frame_index.isin(list(oc))]
            ev = [int(x) for x in rr.frame_index]
            pr, ate = predictors_for_run(F, d, t, w, pcg, None, ev)
            for _, x in rr.iterrows():
                f = int(x.frame_index); sh, fl, amb = oc[f]
                rows.append({"flight": F, "world": w_, "traj": tr, "run": n, "cond": cond, "frame_index": f, "t_s": float(x.t_s),
                             "oenv_share": sh, "hz": fl, "tie_ambiguous": amb, "rpe_effd": float(x.get("rpe_effd_q95", np.nan)),
                             "disp_effd": float(x.get("disp_effd_q95", np.nan)), "ape_t": float(x.ate_m), **pr[f], **ate})
    return pd.DataFrame(rows), problems


def add_lofo(g):
    fl, hz = g.flight.to_numpy(), g.hz.to_numpy(bool)
    lc = [(d, g[f"rpe_lag_{d:g}"].to_numpy(float)) for d in LAGS]
    lofo, lowo, ch = np.full(len(g), np.nan), np.full(len(g), np.nan), {}
    for F in np.unique(fl):
        m = fl == F; d = choose_lag(fl, hz, lc, m); ch[F] = d
        lofo[m] = g[f"rpe_lag_{d:g}"].to_numpy(float)[m]
    wo = g.world.to_numpy(); chw = {}
    for W in np.unique(wo):
        m = wo == W; d = choose_lag(fl, hz, lc, m); chw[W] = d
        lowo[m] = g[f"rpe_lag_{d:g}"].to_numpy(float)[m]
    g = g.copy(); g["rpe_lofo"] = lofo; g["rpe_lowo"] = lowo
    return g, ch, chw


def meta_of(g):
    return {k: g[k].to_numpy() for k in ("flight", "world", "traj", "run")} | {"t_s": g.t_s.to_numpy(float)}


def analyze(out):
    import pandas as pd
    res = {"prereg": "PREREG_DIRC_20261127.md", "ODE": "not computed here (PREREG §5.8: separate addendum unless validated)"}
    G = {}
    for cond in COND:
        g, pb = build_rows(cond, GATE); g, ch, chw = add_lofo(g); G[cond] = g
        res[f"problems_{cond}"] = pb; res[f"lofo_lag_{cond}"] = ch; res[f"lowo_lag_{cond}"] = chw
        g.to_csv(out / f"rows_gate_{cond}.csv", index=False)
    rng = np.random.default_rng(SEED)
    for cond in COND:
        g = G[cond]; hz = g.hz.to_numpy(bool); meta = meta_of(g); draws = boot_draws(meta, N_BOOT, rng)
        res[f"descriptive_{cond}"] = {
            "n_rows": int(len(g)), "n_hazard": int(hz.sum()), "n_runs": int(g.groupby(["flight", "run"]).ngroups),
            "pooled_auc": {c: auc(g[c].to_numpy(float)[np.isfinite(g[c].to_numpy(float))], hz[np.isfinite(g[c].to_numpy(float))]) for c in PRED_ALL},
            "within_flight_auc_mean": {c: float(np.nanmean([auc(g[c].to_numpy(float)[(g.flight == F).to_numpy() & np.isfinite(g[c].to_numpy(float))],
                                                                hz[(g.flight == F).to_numpy() & np.isfinite(g[c].to_numpy(float))]) for F in FLIGHTS]))
                                       for c in PRED_ALL},
            "nan_share": {c: float(np.mean(~np.isfinite(g[c].to_numpy(float)))) for c in PRED_ALL},
            "ate_run_posyaw_median": float(g.ate_run_posyaw.median()), "ate_run_se3_median": float(g.ate_run_se3.median())}
        res[f"_draws_{cond}"] = draws
    # primary
    g = G["D205"]; hz = g.hz.to_numpy(bool); dr = res.pop("_draws_D205"); drn = res.pop("_draws_nodecay")
    P = compare(meta_of(g), hz, g[PRIMARY[0]].to_numpy(float), g[PRIMARY[1]].to_numpy(float), dr)
    P["verdict"] = verdict(*P["ci95"], P["n_eligible_flights"]); res["primary"] = P
    per_world = {}
    for W in ("gbpf", "gbzz"):
        m = (g.world == W).to_numpy(); gw = g[m]
        per_world[W] = compare(meta_of(gw), hz[m], gw[PRIMARY[0]].to_numpy(float), gw[PRIMARY[1]].to_numpy(float),
                               boot_draws(meta_of(gw), N_BOOT, np.random.default_rng(SEED + (1 if W == "gbpf" else 2))))
    res["primary_per_world"] = per_world
    S, pv = {}, {}
    for a, b, cond in SECONDARY:
        gg = G[cond]; h = gg.hz.to_numpy(bool)
        r_ = compare(meta_of(gg), h, gg[a].to_numpy(float), gg[b].to_numpy(float), dr if cond == "D205" else drn)
        r_["verdict"] = verdict(*r_["ci95"], r_["n_eligible_flights"]); key = f"{a}_vs_{b}_{cond}"; S[key] = r_
        pv[key] = r_["sign_flip_p_two_sided"]
    adj = holm({k: v for k, v in pv.items() if np.isfinite(v)})
    for k in S:
        S[k]["holm_p"] = adj.get(k, np.nan)
    res["secondary"] = S
    v = P["verdict"]
    res["claim_sentence"] = CLAIMS["win" if v.startswith("superior") else "tie" if v == "equivalent" else "lose" if v == "inferior" else "inconclusive"]
    # descriptive: all 23 specs (D205), unused-flight-only primary, per-flight ATE endpoint
    g23, pb23 = build_rows("D205", SPECS23); res["problems_specs23"] = pb23
    if len(g23):
        h23 = g23.hz.to_numpy(bool)
        res["desc_all23_D205_primary"] = compare(meta_of(g23), h23, g23.rpe_effd.to_numpy(float), g23.ape_posyaw.to_numpy(float),
                                                 boot_draws(meta_of(g23), N_BOOT, np.random.default_rng(SEED + 3)))
        g23.to_csv(out / "rows_specs23_D205.csv", index=False)
    mu = g.flight.isin(UNUSED).to_numpy(); gu = g[mu]
    res["desc_unused8_primary"] = compare(meta_of(gu), hz[mu], gu.rpe_effd.to_numpy(float), gu.ape_posyaw.to_numpy(float),
                                          boot_draws(meta_of(gu), N_BOOT, np.random.default_rng(SEED + 4)))
    res["desc_primary_vs_run_ATE_posyaw"] = compare(meta_of(g), hz, g.rpe_effd.to_numpy(float), g.ate_run_posyaw.to_numpy(float), dr)
    # real-VIO, corrected chain (descriptive) and C-geom
    RE = {}
    for cond in COND:
        rr, pbr = build_rows(cond, ["vio_cuvslam"], lambda F, c, n: first_complete([r / F / n for r in redo_roots(f"real_corrected_{c}")]))
        if len(rr):
            h = rr.hz.to_numpy(bool)
            RE[cond] = {"n_rows": int(len(rr)), "n_hazard": int(h.sum()), "problems": pbr,
                        "pooled_auc": {c: auc(rr[c].to_numpy(float)[np.isfinite(rr[c].to_numpy(float))], h[np.isfinite(rr[c].to_numpy(float))]) for c in PRED_ALL if c not in ("rpe_lofo", "rpe_lowo")}}
            rr.to_csv(out / f"rows_real_corrected_{cond}.csv", index=False)
    cg, pbc = build_rows("D205", ["cgeom"], lambda F, c, n: first_complete([r / F / n for r in redo_roots("cgeom_D205")]))
    RE["C_geom"] = {"n_rows": int(len(cg)), "n_hazard": int(cg.hz.sum()) if len(cg) else None,
                    "ape_t_max": float(cg.ape_t.max()) if len(cg) else None, "problems": pbc,
                    "pass": bool(len(cg) and int(cg.hz.sum()) == 0 and float(cg.ape_t.max()) < 1e-6)}
    res["real_corrected"] = RE
    return res


CLAIMS = {"win": "On held-out Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), RPE at the effective "
                 "observation age ranked hazardous map-corruption evaluations better than posyaw-aligned ATE, at the flight level.",
          "tie": "On Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), RPE at the effective observation age "
                 "and posyaw-aligned ATE ranked hazardous map-corruption evaluations equally well, within 0.03 AUC, at the flight level.",
          "lose": "On Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), posyaw-aligned ATE ranked hazardous "
                  "map-corruption evaluations better than RPE at the effective observation age, at the flight level.",
          "inconclusive": "On Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), the data do not decide whether "
                          "RPE at the effective observation age or posyaw-aligned ATE ranks hazardous evaluations better."}


# ------------------------------------------------------------------ synthetic self-test
def selftest(out):
    rng = np.random.default_rng(1); R_ = {}
    # 1 alignment recovers known transforms
    src = rng.normal(size=(200, 3)) * [3, 3, 0.5]; th = 0.4; c, s = np.cos(th), np.sin(th)
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); t0 = np.array([1.0, -2.0, 0.3]); dst = src @ Rz.T + t0
    A, b = yaw_align(src, dst); R_["posyaw_recovery_err"] = float(np.abs(src @ A.T + b - dst).max())
    from scipy.spatial.transform import Rotation as Rot
    Rr = Rot.from_euler("xyz", [0.2, -0.1, 0.7]).as_matrix(); dst2 = src @ Rr.T + t0
    A2, b2 = se3_align(src, dst2); R_["se3_recovery_err"] = float(np.abs(src @ A2.T + b2 - dst2).max())
    A3, _ = yaw_align(src, dst2); R_["posyaw_on_roll_pitch_residual_gt0"] = bool(np.abs(src @ A3.T - dst2).max() > 1e-3)
    # causal APE: constant world offset -> 0 after alignment; drift -> > 0
    T = np.arange(300) / 30.0; pt = np.c_[np.cos(0.2 * T) * 5, np.sin(0.2 * T) * 5, 1.5 + 0 * T]; valid = np.ones(300, bool); win = np.arange(300)
    pe = pt @ Rz.T + t0; ape = causal_aligned_ape(T, pe, pt, valid, win, [50, 150, 299], "posyaw")
    R_["causal_ape_constant_offset_max"] = float(np.nanmax(list(ape.values())))
    ape2 = causal_aligned_ape(T, pt + np.c_[0.02 * T, 0 * T, 0 * T] ** 1.5, pt, valid, win, [5, 299], "posyaw")
    R_["causal_ape_nan_rule_first"] = bool(np.isnan(ape2[5])); R_["causal_ape_drift_pos"] = bool(ape2[299] > 0)
    # 2 standard RPE vs 4x4 matrices
    yaw = 0.15 * T; qt = np.c_[0 * T, 0 * T, np.sin(yaw / 2), np.cos(yaw / 2)]; psi = np.radians(0.5) * T
    qz = np.c_[0 * T, 0 * T, np.sin(psi / 2), np.cos(psi / 2)]
    pe_ = np.array([qrot(q, p) for q, p in zip(qz, pt)]); qe_ = np.array([qmul(a, b_) for a, b_ in zip(qz, qt)])
    def M(p, q):
        m = np.eye(4); m[:3, :3] = Rot.from_quat(q).as_matrix(); m[:3, 3] = p; return m
    i, k = 30, 240; F_ = np.linalg.inv(np.linalg.inv(M(pt[i], qt[i])) @ M(pt[k], qt[k])) @ (np.linalg.inv(M(pe_[i], qe_[i])) @ M(pe_[k], qe_[k]))
    R_["rpe_vs_matrix_diff"] = abs(rel_trans(pt, qt, pe_, qe_, i, k) - float(np.linalg.norm(F_[:3, 3])))
    R_["lag_index_clip"] = lag_index(T, win, 10, 5.0) == 0 and lag_index(T, win, 210, 2.0) == 150
    # 3 outcome flag
    E0 = np.array([0.5, 0.5, 0.5, 0.5]); ph = [np.array([0.6, 0.5, 0.5, 0.5])]
    R_["oenv_flag_cases"] = [oenv_flag(np.array([1.0, 0.5, 0.5, np.nan]), E0, ph), oenv_flag(np.array([0.89, 0.5, 0.5, 0.5]), E0, ph),
                             oenv_flag(np.array([np.nan] * 4), E0, ph)]
    # 4 AUC (ties) vs brute force
    sc = rng.integers(0, 5, 300).astype(float); y = rng.random(300) < 0.3
    bf = np.mean([(a > b_) + 0.5 * (a == b_) for a in sc[y] for b_ in sc[~y]]); R_["auc_vs_bruteforce_diff"] = abs(auc(sc, y) - bf)
    # 5 synthetic flights: a informative, b noise -> dAUC > 0; identical -> 0; sign-flip exactness
    rows = []
    for f in range(12):
        for r_ in range(8):
            for e in range(40):
                h = rng.random() < 0.15; rows.append((f"F{f:02d}", "w0" if f < 6 else "w1", "OW" if f % 2 else "OB", f"run{r_}", e * 0.5, h,
                                                     (2.0 if h else 0.0) + rng.normal(), rng.normal()))
    fl, wo, tr, run, ts, hz, a, b_ = (np.array(x) for x in zip(*rows))
    meta = {"flight": fl, "world": wo, "traj": tr, "run": run, "t_s": ts.astype(float)}
    dr = boot_draws(meta, 200, np.random.default_rng(3))
    C1 = compare(meta, hz.astype(bool), a.astype(float), b_.astype(float), dr)
    C0 = compare(meta, hz.astype(bool), a.astype(float), a.astype(float), dr)
    R_["synthetic_informative"] = {k: C1[k] for k in ("mean_flight_dAUC", "ci95", "sign_flip_p_two_sided", "pooled_dAUC")}
    R_["synthetic_identical"] = {k: C0[k] for k in ("mean_flight_dAUC", "ci95", "sign_flip_p_two_sided")}
    R_["sign_flip_small_exact"] = sign_flip_p([1.0, 1.0, 1.0])                        # = 2/8
    R_["verdicts"] = [verdict(0.01, 0.05, 12), verdict(0.01, 0.02, 12), verdict(-0.02, 0.02, 12), verdict(-0.05, -0.01, 12),
                      verdict(-0.05, 0.02, 12), verdict(0.01, 0.05, 3)]
    R_["holm"] = holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": 0.5})
    # 6 LOFO: lag column 3 is the informative one on every flight except the left-out one
    lc = [(d, rng.normal(size=len(hz))) for d in LAGS]; lc[3] = (LAGS[3], hz.astype(float) * 2 + rng.normal(size=len(hz)))
    R_["lofo_choice"] = choose_lag(fl, hz.astype(bool), lc, fl == "F00")
    chk = {"posyaw_recovery": R_["posyaw_recovery_err"] < 1e-9, "se3_recovery": R_["se3_recovery_err"] < 1e-9,
           "posyaw_residual_on_roll_pitch": R_["posyaw_on_roll_pitch_residual_gt0"], "causal_constant_offset": R_["causal_ape_constant_offset_max"] < 1e-9,
           "causal_nan_rule": R_["causal_ape_nan_rule_first"], "causal_drift": R_["causal_ape_drift_pos"], "rpe_matrix": R_["rpe_vs_matrix_diff"] < 1e-12,
           "lag_clip": bool(R_["lag_index_clip"]),
           "oenv": abs(R_["oenv_flag_cases"][0][0] - 1 / 3) < 1e-12 and R_["oenv_flag_cases"][0][1] is True
           and R_["oenv_flag_cases"][1] == (0.0, False) and np.isnan(R_["oenv_flag_cases"][2][0]) and R_["oenv_flag_cases"][2][1] is None,
           "auc": R_["auc_vs_bruteforce_diff"] < 1e-12, "informative": C1["ci95"][0] > 0 and C1["sign_flip_p_two_sided"] < 0.01,
           "identical": C0["mean_flight_dAUC"] == 0 and C0["sign_flip_p_two_sided"] == 1.0, "signflip_exact": R_["sign_flip_small_exact"] == 0.25,
           "verdicts": R_["verdicts"] == ["superior", "superior (practically small)", "equivalent", "inferior", "inconclusive", "not testable"],
           "holm": abs(R_["holm"]["a"] - 0.04) < 1e-12 and abs(R_["holm"]["c"] - 0.09) < 1e-12 and abs(R_["holm"]["b"] - 0.09) < 1e-12,
           "lofo": R_["lofo_choice"] == LAGS[3]}
    R_["checks"] = chk; R_["ALL_PASS"] = bool(all(chk.values()))
    return R_


if __name__ == "__main__":
    mode, out = sys.argv[1], Path(sys.argv[2])
    if out.exists():
        raise SystemExit(f"REFUSE: {out} exists")
    out.mkdir(parents=True)
    res = selftest(out) if mode == "selftest" else nulltest(out) if mode == "nulltest" else analyze(out) if mode == "analyze" else None
    if res is None:
        raise SystemExit(f"unknown mode {mode}")
    json.dump(res, open(out / f"{mode}.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("_")}, indent=1, default=str)[:6000])
    print(f"DIRC_{mode.upper()}_DONE")
