# PREREG_DIRC_20261127: Direction C pre-registration (written 2026-11-27, before any new replay and before any predictor is computed on flight data)

**Status:** frozen by `PREREG_FREEZE.txt` (sha256 of this file and of `analysis/DIRC_analyze_20261127.py`, with the time). Any later
change is a deviation, written in `DEVIATIONS.md` before acting, with the reason.

**Labels:** Phase 1 (facts) and Phase 6 (additions) EXPLORATORY. Phases 3–5 (runs, baselines, analysis) CONFIRMATORY under this file.

**What is already seen, stated honestly:** the outcome O-env-LHS15 was developed on 4 flights (B8 stages 2–4d; EXPLORATORY). On
those 4 flights its D205 hazard rows were seen for the B8 run groups (NULL_S4, stage-3 null / whole / specs / real); no predictor
was compared with it (stages 2–4 were blind to predictors). On the other 8 flights nothing with this outcome has been run. Gate B's
frozen predictor values (with the frozen outcome over030) are known. So: the null test (§5) is a confirmation on unused flights;
the predictor comparison (§8) is a pre-registered analysis of a new outcome, partly on seen runs (4 development flights) and partly
on new runs (8 flights); §8.4 reports the 8-flight subset separately (descriptive).

Paths: RQ = `research/dfrog/rq2_map_corruption/`, LOGS = `logs/rq2_map_corruption/`, DIRC = `LOGS/gate_b/DIRC_20261127/`.
Facts cited: `DIRC/phase1_20261127/PHASE1_FACTS.md`.

## 1. Questions
- Q1 (confirmation): with sub-voxel null offsets on the 8 unused flights, does O-env-LHS15 stay at 0 flagged rows (§5)?
- Q2 (primary): at the flight level, does RPE at the decay-aware effective observation age (RPE@effd) rank O-env-LHS15 hazard
  rows better than posyaw-aligned ATE (§8.1)?
- Q3 (secondary): RPE@effd vs the best standard fixed-lag RPE (chosen leave-one-flight-out), vs disp_effd, vs SE(3)-aligned ATE,
  and Q2 under no-decay (§8.2).

## 2. Flights
- All 12 Gate B GT flights: gb_{gbpf,gbzz}_{OW,OB}_r{1,2,3} (`scripts/gb_batch.py:55-56`). Validity as frozen in Gate B (all 12 valid).
- Development flights (B8): gb_gbzz_OW_r1, gb_gbzz_OB_r1, gb_gbpf_OW_r3, gb_gbpf_OB_r1.
- Unused flights: gb_gbpf_OW_r1, gb_gbpf_OW_r2, gb_gbpf_OB_r2, gb_gbpf_OB_r3, gb_gbzz_OW_r2, gb_gbzz_OW_r3, gb_gbzz_OB_r2, gb_gbzz_OB_r3.
- No new flight.

## 3. Runs
- Harness `RQ/scripts/lockstep_run_env_20261116.py` (stage-3/4 harness + opt-in `--vdump-*`); jobs built by
  `RQ/analysis/DIRC_runs_20261127.py` from the frozen `gb_batch.offline_jobs()` (specs, LOGF on the 23 injected specs, condition
  flags; D205 = `--integrator decay --decay-period-s 0.205 --ref-undecayed`; no-decay = none, C4 binary), plus
  `--esdf-config config/slam/esdf_siteband4_20261113.yaml --dump-near` on every run (ctrl_identity also `--dump-near-keys`).
  Incremental ESDF (as the live stack). Evaluation every 31 frames, crop, corridor and near band unchanged from Gate B.
- Run groups (PHASE1_FACTS §3): D205 specs + LHS phase maps on the 8 unused flights (328); no-decay specs + LHS phase maps on all
  12 (492); real-VIO corrected chain, D205 + no-decay (24); C-geom (12); confirmation null (128, with a one-voxel `--vdump-box` and
  `--vdump-sites`, output-only flags); Phase 6 NULL_S4 re-runs with `--vdump-sites` on the 4 development flights (64, EXPLORATORY);
  reproduction check (1). Output: `DIRC/runs_20261127/<group>/<flight>/<run>`.
- **Reused byte-for-byte (D205, development flights):** stage-3 `specs/<F>/*` (26 per flight) and stage-4 `phase/<F>/lhs01..15`
  (with their redo folders). Basis: stage 4c showed the harness without `--vdump-*` reproduces stage-3/4 outputs byte for byte.
- **Reproduction check (before any other run):** `DIRC_runs_20261127.py repro` re-runs stage-4 `phase/gb_gbzz_OW_r1/lhs01` with
  the harness and flags above; every standard output (`EXPLORATORY_B8_runs.compare`) and every near_dump array must be
  byte-identical. Any difference: stop and ask.
- **Checkpoints:** a run is complete when summary.json and near_dump.npz exist. Incomplete runs are kept as they are and re-run into
  `DIRC/runs_20261127_redo_<date>/<group>/...`; the analysis takes the first complete copy (main, then redo folders by date).
  Out-of-memory or crash on the same run twice: stop and ask.
- Order: the null group first (ctrl_identity + lhs01..15 + 16 nulls on the 8 unused flights, D205), then §5 is evaluated
  (outcome only), then the rest.

## 4. Outcome: O-env-LHS15 (exactly as stage 4, `RQ/analysis/EXPLORATORY_B8S4_outcomes.py`)
- Per evaluation row of a degraded run (flight F, condition c, frame k): S = the stage-2 near-band superset (corridor,
  z ≥ GROUND_Z, EPS_OCC < E_0 < NEAR_OBS) of that frame; N = voxels of S with finite degraded ESDF edeg (trilinear at x_deg).
- E_0 = eref of the condition's ctrl_identity run (GT poses); E_1..E_15 = edeg of the 15 LHS phase-map runs (fixed sub-voxel offsets,
  same condition). Envelope = max(E_0, E_1..E_15) per voxel (NaN ignored).
- share = mean over N of (edeg − envelope > 0.30 m); **hazard = share > 0.01**. Float64, strict inequalities. Tie-ambiguous rows
  (flag differs at 0.30 ∓ 1e-5) are counted and reported, not changed.
- Site band 4 voxels (`config/slam/esdf_siteband4_20261113.yaml`), threshold 0.30 m, cut 1 %, D205 primary. The S keys sha1 of
  the run, of ctrl_identity and of every phase map must match per frame; mismatching frames are excluded and listed.
- **LHS15 offsets** (m; stage-4 `offsets.json`, seed 20261114, law: per axis (permutation(15) + uniform) × 0.05 / 15, axes x, y, z
  in turn; phase 0 = (0, 0, 0) = ctrl_identity):
  1 (0.037163, 0.023907, 0.026407); 2 (0.019587, 0.021486, 0.022612); 3 (0.048199, 0.043217, 0.027217); 4 (0.027776, 0.014122, 0.018797);
  5 (0.023340, 0.031410, 0.008477); 6 (0.045660, 0.007553, 0.042030); 7 (0.000383, 0.037361, 0.000351); 8 (0.012471, 0.003366, 0.038542);
  9 (0.003998, 0.011606, 0.035944); 10 (0.009459, 0.045275, 0.045695); 11 (0.031394, 0.046799, 0.003814); 12 (0.021359, 0.000948, 0.012677);
  13 (0.035998, 0.018235, 0.015608); 14 (0.015752, 0.035359, 0.030539); 15 (0.041589, 0.028888, 0.049581).

## 5. Confirmation null test (Q1; outcome only, no predictor)
- 16 new sub-voxel offsets, seed **20261127**, law as NULL_S4: `numpy.random.default_rng(20261127).uniform(0, 0.05, size=(16, 3))`,
  rounded to 1 µm (m):
  0 (0.018458, 0.008006, 0.024286); 1 (0.016066, 0.046884, 0.010166); 2 (0.032250, 0.037708, 0.020565); 3 (0.026502, 0.007226, 0.015726);
  4 (0.045448, 0.006568, 0.018766); 5 (0.008509, 0.036671, 0.044138); 6 (0.028136, 0.028028, 0.047527); 7 (0.007628, 0.019277, 0.031056);
  8 (0.031818, 0.004742, 0.028564); 9 (0.004725, 0.005432, 0.045175); 10 (0.018307, 0.009482, 0.039512); 11 (0.002475, 0.022989, 0.013171);
  12 (0.016567, 0.041528, 0.009428); 13 (0.036576, 0.023188, 0.036994); 14 (0.049314, 0.010706, 0.011215); 15 (0.015799, 0.023719, 0.046608).
- Check (stage-4 rule): none within 0.1 cm Chebyshev of any LHS15 offset (phase 0 included), NULL_S4 or stage-2/3 offset. Smallest
  distance 0.332 cm: pass (computed when writing this file).
- Runs: D205, the 8 unused flights, each offset as fixed_offset (`DIRC/runs_20261127/null_D205/<F>/nullNN`).
- **Pass:** on every unused flight, at least 15 of the 16 offsets give 0 hazard rows (all 16 runs complete). Computed by
  `DIRC_analyze_20261127.py nulltest`. **Fail:** Phase 5 is not run; only Phase 6 follows.

## 6. Predictors (computed only after §5 has passed and every outcome row is final; `DIRC_analyze_20261127.py analyze`)
Per evaluation row k of a run; vehicle poses re-derived from the spec as `c4_analyze.run_rows` does; camera poses from the run's
`poses_deg.csv` (every depth frame); GT camera poses from the flight's GT track through T_MC.
1. **RPE@effd** (primary predictor): `rpe_effd_q95` of the run's `age_pred.csv`, class corr_near (the Gate B column): p95 over the
   sampled corridor near-band voxels of the standard RPE translation (`rq2mc.rel_err_vec`) between the frame at the voxel's
   decay-aware effective observation time and k. Endpoint: per evaluation.
2. **APE-posyaw** (primary comparator): causal ATE counterpart per evaluation: estimated camera positions aligned to GT camera
   positions over all valid window frames up to k with a 4-DoF alignment (translation + yaw, no scale; rpg `posyaw`); value
   |aligned p̂_k − p_k|. NaN if < 10 poses or < 0.5 m GT path in the segment. Endpoint: per evaluation.
3. **APE-SE3**: the same with a 6-DoF alignment (Kabsch/Umeyama, no scale). Endpoint: per evaluation.
4. **ATE per flight** (descriptive): aligned ATE RMSE of the whole run window (posyaw and SE(3)); one value per run, assigned to all
   its rows. Endpoint: per run ("per flight" of that run); reported in §8.3 as a descriptive comparison.
5. **APE(t)** (legacy, continuity): unaligned |p̂_k − p_k| = Gate B `ate_m`. Endpoint: per evaluation.
6. **Standard RPE at fixed lags** Δ ∈ {0.5, 1, 2, 5, 10, 20} s: translation of F = (T_i^-1 T_k)^-1 (T̂_i^-1 T̂_k) (evo / Sturm et al.
   2012; the same arithmetic as `review_b.rel_trans` and `rq2mc.rel_err_vec`), vehicle poses, i = first window frame at or after
   t_k − Δ, clipped to the window start (as Gate B `rpe1s_m`). Endpoint: per evaluation.
7. **Fixed lag chosen leave-one-flight-out (RPE@LOFO):** for each flight F, the lag in item 6 with the highest pooled AUC on the
   primary rows of the other 11 flights (same condition; all runs and profiles of F held out; ties → shorter lag); F's rows get that
   lag's value. **Leave-one-world-out (RPE@LOWO):** the lag is chosen on the other world's flights. Chosen lags are reported.
8. **disp_effd**: `disp_effd_q95` of `age_pred.csv` (corr_near): p95 point displacement at the effective age. Endpoint: per evaluation.
9. **Legacy RPE-1s** (descriptive only): the world-frame increment of `degradation.rpe_1s`, per evaluation:
   |(p̂_k − p̂_i) − (p_k − p_i)|, i = the frame 1 s before k (as item 6). Not the standard RPE (audit 2026-11-25, Part B).
10. **ODE / RCM-ODE (Mostegel, Ye, Luo, Liu, IROS 2021, DOI 10.1109/IROS51168.2021.9636833):** definition as transcribed verbatim in
    the frozen `RQ/PREREG_BASELINES.md` §3.1 (Eq. 1–4, Online-ODE p. 4–5, per-time-stamp mean p. 5; PDF sha256 7eb53583…), with the
    3D adaptations D1–D10 of its §3.2: D_{i,j} = q_i g_i^-1 g_j q_j^-1, d(c, i, j) = D_{i,j} ∘ x_c − x_c, ODE(c, i) = mean over
    j ∈ N_{c,i} of ‖d(c, i, j)‖ with N_{c,i} the past time stamps whose footprint contains cell c (Online-ODE, j < i), ODE(i) = mean over
    the cells of F_q^(i); 0.20 m grid; real-measurement footprint; T = every 3rd depth frame. **RCM-ODE** is the same quantity with
    the cells restricted to a spatial window around the robot at time i (the paper's rolling cropped map); its window size is taken
    from the paper when the ODE addendum is implemented and is written into DEVIATIONS.md before any ODE value is computed.
    **ODE is not part of §8.** If its 3D implementation is not validated on synthetic data (the PREREG_BASELINES §3.3 checks: q ≡ g →
    0; a constant global offset → 0) by the end of Phase 4, it is reported later as a separate addendum and does not block Phase 5.
    `DIRC_analyze_20261127.py` does not compute ODE.

## 7. Rows
- **Primary rows:** D205, the 8 Gate B gate runs per flight (trans / yaw × gate × L / SH / RS / SR; `gb_analyze.gate_filter`, the
  frozen Gate B P1 rows), all 12 flights, every evaluation row with a defined outcome; per comparison, rows where both predictors are
  finite (paired).
- No-decay rows: the same runs under no-decay, with the no-decay envelope (own ctrl_identity and LHS phase maps).
- Descriptive: all 23 injected specs (D205); the 8 unused flights alone.
- Controls (ctrl_*) are not rows of any comparison.

## 8. Comparisons
### 8.1 Primary
**dAUC = AUC(RPE@effd) − AUC(APE-posyaw)**, D205 primary rows, unit = flight (§9).
### 8.2 Secondary (Holm-corrected over these 4, by the sign-flip p-values)
1. RPE@effd − RPE@LOFO (D205);
2. RPE@effd − disp_effd (D205);
3. RPE@effd − APE-SE3 (D205);
4. RPE@effd − APE-posyaw under no-decay.
### 8.3 Descriptive (no verdict)
Pooled and within-flight AUC of every predictor in §6 (items 1–9) per condition; RPE@LOWO; APE(t); per-run ATE (posyaw) vs RPE@effd;
the primary comparison on all 23 specs; NaN shares; chosen LOFO / LOWO lags.
### 8.4 Unused-flight subset (descriptive)
The primary comparison on the 8 unused flights only.

## 9. Inference (flight level)
- Per flight: AUC of each predictor over that flight's paired rows; per-flight dAUC = difference. A flight is **eligible** if its
  paired rows contain both hazard and non-hazard rows; otherwise it is excluded from the flight-level estimate and listed.
- **Estimand:** mean per-flight dAUC over eligible flights.
- **95 % CI:** two-level cluster bootstrap as `x_analyze.make_boot` (`RQ/analysis/x_analyze.py:94-113`): flights resampled with
  replacement within each (world, traj) cell, a drawn flight brings all its runs, then consecutive 5-row blocks (by t_s) resampled
  with replacement within each run; 1000 draws; numpy default_rng(20261019); percentile interval. In each draw the estimand is
  recomputed with each drawn flight copy treated as a flight (copies without both classes are skipped).
- **Test:** two-sided exact sign-flip test of the mean per-flight dAUC over eligible flights (all 2^n patterns).
- Also reported: pooled dAUC (all paired rows pooled) with its bootstrap CI; within-flight AUCs; per-world estimand with CI
  (bootstrap within the world's cells).
- **Equivalence margin 0.03 AUC** (existing frozen value, `gb_analyze.py` MARGIN). Fewer than 6 eligible flights → not testable.

## 10. Interpretation (fixed now; by the 95 % CI [lo, hi] of the estimand)
| verdict | rule |
|---|---|
| superior | lo > 0 ("practically small" added if hi < 0.03) |
| equivalent | −0.03 < lo ≤ 0 ≤ hi < 0.03 |
| inferior | hi < 0 |
| inconclusive | anything else |
| not testable | < 6 eligible flights or no finite CI |

The sign-flip p (and Holm-adjusted p for §8.2) is reported beside each verdict; the verdict uses the CI.

**Claim sentences (one applies, by the primary verdict):**
- **RPE@effd wins (superior):** "On held-out Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), RPE at the
  effective observation age ranked hazardous map-corruption evaluations better than posyaw-aligned ATE, at the flight level."
- **Tie (equivalent):** "On Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), RPE at the effective observation
  age and posyaw-aligned ATE ranked hazardous map-corruption evaluations equally well, within 0.03 AUC, at the flight level."
- **RPE@effd loses (inferior):** "On Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), posyaw-aligned ATE ranked
  hazardous map-corruption evaluations better than RPE at the effective observation age, at the flight level."
- (inconclusive / not testable: "On Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), the data do not decide
  whether RPE at the effective observation age or posyaw-aligned ATE ranks hazardous evaluations better.")

## 11. Real-VIO (secondary, descriptive; not part of any decision)
- The 24 real-VIO runs (12 flights × 2 conditions) re-posed through the corrected chain: the frozen `external` spec with
  body_offset (−0.12, −0.03, −0.242) instead of (0, 0, 0.24) (PHASE1_FACTS §5). Outcome and predictors as §4 / §6; pooled AUCs only.
- **C-geom control** (D205, 12 runs): GT published through the live TF (root + R (−0.12, −0.03, −0.242)) and re-posed through the
  corrected chain. Pass: 0 hazard rows on all 12 flights and APE(t) max < 1e-6 m. If C-geom fails, the real-VIO results are reported
  as invalid; nothing else changes.

## 12. Phase 6 (EXPLORATORY, stated here so no deviation is needed)
- Stale ESDF prevalence on the null-offset runs of all 12 flights (confirmation nulls on 8, NULL_S4 re-runs with `--vdump-sites` on
  4): degraded map's exported ESDF on S vs the site-only distance from its own whole-crop sites (capped 2 m, voxel centres; audit
  2026-11-25), crop-safe voxels only; per flight: share too large / too small by > 0.05 and > 0.30 m; outcome decisions that would
  change if edeg were replaced by the site-only distance (envelope maps left incremental).
- Sensitivity of the primary dAUC to threshold 0.15 / 0.20 / 0.30 / 0.45 m and cut 0.5 / 1 / 2 / 5 %.
- Legacy comparison: Gate B frozen numbers beside the new ones, labelled.

## 13. Code
- `RQ/analysis/DIRC_analyze_20261127.py` is frozen with this file (sha256 in PREREG_FREEZE.txt). Its synthetic self-test passed
  before the freeze (`DIRC/phase2_selftest_20261127_r2/selftest.json`, 16 / 16 checks; the first self-test run
  `phase2_selftest_20261127/` failed one check because the test case itself sat on the 0.30 float boundary: test fixed, stage-4 tie
  reporting added; kept as is).
- The script was not run on flight data before the freeze. If it crashes on flight data for a reason that does not touch a
  definition (e.g. a column name), the minimal fix is written in DEVIATIONS.md with its diff and the new sha256 before re-running;
  no definition, threshold, row set or statistic may change.
- Run script `RQ/analysis/DIRC_runs_20261127.py` (sha256 also recorded).

## 14. Stop rules
Stop and ask: update hold inactive or expiring before the estimated end of Phase 3 + 12 h; SSD not mounted or free disk < 1.5 × the
estimated output (35 GB); reproduction check not byte-identical; out-of-memory or crash on the same run twice; §5 fails (then no
Phase 5, Phase 6 only); anything that would change a definition fixed here.
