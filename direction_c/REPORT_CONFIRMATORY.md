# REPORT_CONFIRMATORY: Direction C (CONFIRMATORY, 2026-11-30)

Pre-registration: `DIRC/PREREG_DIRC_20261127.md`, frozen 2026-11-27T01:59:31+07:00 (`PREREG_FREEZE.txt`; prereg sha256
b962a071…, `DIRC_analyze_20261127.py` 660158a1…, `DIRC_runs_20261127.py` acee5db2…). Every number below is copied from the single
run of the frozen analysis, `DIRC/phase5_analyze_20261130/analyze.json` (log `phase5_analyze_20261130.console`, 00:42–01:17).
Nothing was recomputed for this report. Deviations: none (`DEVIATIONS.md`).

## 0. Preconditions (Phase 3)
| check | result |
|---|---|
| reproduction check (one stored stage-4 run re-run; all standard outputs + every near_dump array) | **byte-identical** (DIRC_REPRO OK) |
| confirmation null test (PREREG §5; 8 unused flights, 16 new sub-voxel offsets, outcome only) | **PASS**: 16/16 offsets with 0 flagged rows on every flight; 0 S-sha mismatch rows, 0 tie-ambiguous rows, 0 missing runs |
| runs | 1,049 / 1,049 complete (1,034 in `runs_20261127`, 15 re-run into `runs_20261127_redo_20261130` after pauses / host restarts; none failed) |
| problems reported by the analysis (D205, no-decay, 23 specs) | none |
| C-geom control of the corrected real-VIO chain (PREREG §11) | **PASS**: 868 rows, 0 hazard rows, APE(t) max 7.4e-15 m |

## 1. Primary result (PREREG §8.1, §9, §10)
**dAUC = AUC(RPE@effd) − AUC(APE-posyaw)**, D205 gate rows (8 gate runs × 12 flights; 6,944 rows, 988 hazard rows = 14.2 %).

| estimand | value | 95 % CI (two-level bootstrap) | eligible flights | sign-flip p (two-sided, exact) | verdict |
|---|---|---|---|---|---|
| mean per-flight dAUC | **+0.242** | **[+0.212, +0.273]** | 12 / 12 | 0.00049 (= 2/4096, the minimum) | **superior** |
| pooled dAUC (reported) | +0.263 | [+0.235, +0.290] | | | |

All 12 per-flight dAUCs are positive (range +0.172 to +0.323). The lower CI bound is far above both 0 and the 0.03 margin, so the
"practically small" tag does not apply.

**Claim sentence (PREREG §10, "superior"; verbatim):**
> On held-out Gate B flights with the stage-4 envelope outcome (O-env-LHS15, D205), RPE at the effective observation age ranked
> hazardous map-corruption evaluations better than posyaw-aligned ATE, at the flight level.

Reading note (stated in the prereg header): 4 of the 12 flights were used to develop the outcome (not the predictor comparison). The
pre-registered 8-unused-flight subset (§8.4 below) gives the same answer, +0.240 [+0.205, +0.277].

## 2. Per-flight forest plot
![forest](forest_primary_v2.png)

`forest_primary_v2.png` (display only, `analysis/DIRC_forest_20261130.py`). Per-flight points have no CI (the prereg defines CIs for
the estimand only).

| flight | dAUC | | flight | dAUC |
|---|---|---|---|---|
| gbpf_OB_r1 (dev) | +0.321 | | gbzz_OB_r1 (dev) | +0.289 |
| gbpf_OB_r2 | +0.323 | | gbzz_OB_r2 | +0.278 |
| gbpf_OB_r3 | +0.287 | | gbzz_OB_r3 | +0.278 |
| gbpf_OW_r1 | +0.207 | | gbzz_OW_r1 (dev) | +0.172 |
| gbpf_OW_r2 | +0.190 | | gbzz_OW_r2 | +0.172 |
| gbpf_OW_r3 (dev) | +0.206 | | gbzz_OW_r3 | +0.183 |

The OB flights show larger differences than the OW flights in both worlds.

## 3. Per-world results (PREREG §9; bootstrap within the world's cells)
| world | mean per-flight dAUC | 95 % CI | flights | sign-flip p | pooled dAUC [CI] |
|---|---|---|---|---|---|
| gb_pillar_forest (gbpf) | +0.256 | [+0.224, +0.285] | 6 | 0.031 (minimum for n = 6) | +0.278 [+0.246, +0.310] |
| gb_zigzag_corridor (gbzz) | +0.229 | [+0.179, +0.275] | 6 | 0.031 (minimum for n = 6) | +0.248 [+0.204, +0.290] |

Same direction and similar size in both worlds.

## 4. Secondary results (PREREG §8.2; Holm over the 4 sign-flip p-values; verdict by CI)
| # | comparison | mean per-flight dAUC | 95 % CI | p | Holm p | verdict |
|---|---|---|---|---|---|---|
| 1 | RPE@effd − RPE@LOFO (D205) | +0.010 | [−0.008, +0.028] | 0.287 | 0.574 | **equivalent** |
| 2 | RPE@effd − disp_effd (D205) | +0.0004 | [−0.003, +0.004] | 0.744 | 0.744 | **equivalent** |
| 3 | RPE@effd − APE-SE3 (D205) | +0.244 | [+0.213, +0.275] | 0.00049 | 0.0020 | **superior** |
| 4 | RPE@effd − APE-posyaw (no-decay) | +0.198 | [+0.171, +0.226] | 0.00049 | 0.0020 | **superior** |

- LOFO lag chosen: **5 s on every left-out flight** (both conditions); LOWO: 5 s in both worlds. So RPE@LOFO is the standard RPE at
  a fixed 5 s lag, and RPE@effd ties with it (within ±0.03).
- disp_effd (displacement at the effective age) ties with RPE@effd almost exactly.
- The advantage over ATE does not depend on the alignment (posyaw vs SE3) or on the decay condition.

## 5. Descriptive results (PREREG §8.3, §8.4; no verdict)
**AUC per predictor** (pooled / mean within-flight):

| predictor | D205 pooled | D205 within | no-decay pooled | no-decay within |
|---|---|---|---|---|
| RPE@effd | 0.937 | 0.938 | 0.901 | 0.909 |
| disp_effd | 0.939 | 0.938 | 0.912 | 0.916 |
| RPE lag 0.5 / 1 / 2 s | 0.874 / 0.882 / 0.893 | 0.877 / 0.884 / 0.896 | 0.784 / 0.789 / 0.799 | 0.817 / 0.823 / 0.837 |
| RPE lag 5 s (= LOFO = LOWO) | 0.922 | 0.928 | 0.818 | 0.864 |
| RPE lag 10 / 20 s | 0.915 / 0.855 | 0.917 / 0.850 | 0.804 / 0.765 | 0.846 / 0.791 |
| legacy RPE-1s (degradation.rpe_1s, world-frame increment) | 0.711 | 0.728 | 0.761 | 0.772 |
| APE-posyaw (causal) | 0.670 | 0.692 | 0.718 | 0.705 |
| APE-SE3 (causal) | 0.668 | 0.691 | 0.717 | 0.705 |
| APE(t) (unaligned) | 0.695 | 0.698 | 0.697 | 0.688 |

- Rows: D205 6,944 (988 hazard), no-decay 6,944 (1,602 hazard); 96 runs each. NaN share: APE-posyaw / APE-SE3 5.5 % (rows before
  the causal alignment has enough history); all others 0. Paired comparisons drop those rows.
- Per-run ATE (posyaw) median 1.08 m (SE3 1.08 m).
- **Primary on all 23 injected specs (D205):** +0.128 [+0.103, +0.152], 12 flights, p 0.00049 (pooled +0.152). Smaller than on the
  8 gate runs, still positive.
- **Unused-8-flight subset (§8.4):** +0.240 [+0.205, +0.277], 8 flights, p 0.0078 (pooled +0.258).
- **RPE@effd vs per-run ATE (posyaw):** +0.272 [+0.243, +0.304], p 0.00049 (pooled +0.357).
- ODE (Mostegel 2021): not computed (PREREG: separate addendum only).

## 6. Real-VIO, corrected chain (PREREG §11; descriptive, not part of any decision)
C-geom passed, so these are valid. 12 flights × 868 rows per condition; pooled AUCs only.

| predictor | D205 (23 hazard rows, 2.6 %) | no-decay (116 hazard rows, 13.4 %) |
|---|---|---|
| RPE@effd | 0.787 | 0.877 |
| disp_effd | 0.936 | 0.913 |
| RPE lag 5 s | 0.796 | 0.717 |
| RPE lag 1 s / legacy RPE-1s | 0.610 / 0.577 | 0.618 / 0.692 |
| APE-posyaw / APE-SE3 / APE(t) | 0.693 / 0.716 / 0.739 | 0.815 / 0.831 / 0.835 |

Few hazard rows under D205 (23); treat these AUCs as rough. RPE@effd ranks above every APE variant in both conditions; disp_effd is
highest.

## 7. Verdicts (summary)
| question | verdict |
|---|---|
| Q1 confirmation null test (8 unused flights) | **PASS** |
| primary: RPE@effd vs APE-posyaw (D205, 12 flights) | **superior**, +0.242 [+0.212, +0.273] |
| S1: vs RPE@LOFO (5 s) | equivalent |
| S2: vs disp_effd | equivalent |
| S3: vs APE-SE3 | superior |
| S4: vs APE-posyaw, no-decay | superior |
| C-geom | PASS |

## 8. Limits
- One simulator (Isaac Sim), two worlds, 12 flights, injected pose-error profiles (gate band). The real-VIO rows are descriptive.
- The outcome is the stage-4 envelope outcome: a map-change criterion against an envelope of 15 sub-voxel phase maps. It was
  developed on 4 of the 12 flights; the null test and the 8-flight subset are the checks on that.
- RPE@effd does not beat a fixed 5 s RPE or the displacement at the effective age; the result is "relative error over a
  memory-matched window beats absolute error", not "the effective-age window beats a well-chosen fixed window".
- Phase 6 (EXPLORATORY) checks the stale-ESDF question and the threshold / cut sensitivity separately (`../phase6_REPORT_EXPLORATORY.md`).
