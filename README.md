# Beyond Trajectory Error: Evaluating Visual–Inertial Odometry by Its Effect on UAV Obstacle Maps

A drone without GPS estimates its position from a camera and motion sensors (visual–inertial odometry, VIO) and builds an obstacle map from that estimate. If the estimate is wrong, the map can show free space where there is an obstacle. This project looks for the simplest error measure that is enough to tell whether the map is dangerous.

## Research questions

**Main question:** what is the simplest error measure that is enough to tell whether an obstacle map is dangerous, and how does the answer depend on how long the map remembers, the route, and the type of error?

A measure counts as enough in one setting when no more complex measure tested there has shown a clear gain over it. That means no benefit was shown, not that the two are proven equal. The question was reworded on 1 January 2027, after the plan of the new experiment was fixed and its first flights were flown, and before any of its maps was built or scored. The hypotheses and their pass rules did not change.

| | Question | Answer so far |
|---|---|---|
| RQ1 | Can the "dangerous map" score be trusted? | Yes, in two simulated worlds: it fired when an obstacle was removed and stayed silent for near-zero error |
| RQ2a | Does relative error separate dangerous maps better than absolute error? | Yes with artificial error. Not answered for error made by VIO software |
| RQ2b | Does knowing how long the map remembers beat a fixed 5-second window? | No detectable advantage with the standard map setting. Now being tested in 8 new worlds |
| RQ3 | Which kinds of error does the measure miss? | Sudden jumps and steps (exploratory) |
| RQ4 | Does the damage happen in a few events, such as turns? | Not answered |

RPE@effd is the error in the drone's motion over the time the map effectively remembers. Absolute error is the distance between the estimated and the true position after lining up the two paths. AUC, used below, scores a measure from 0 to 1 for separating dangerous maps from safe ones (0.5 is a coin flip).

### Is the answer obvious?

"A bigger positioning error gives a worse map" sounds obvious, but the old flights do not show it for absolute error. The table gives the share of map checks that were dangerous, by size of error, in the main experiment (artificial error, 6,560 checks).

| Error at the moment of the check (m) | < 0.05 | 0.05–0.1 | 0.1–0.2 | 0.2–0.3 | 0.3–0.5 | 0.5–1 | > 1 |
|---|---|---|---|---|---|---|---|
| Absolute error (aligned) | 1 % | 17 % | 16 % | 24 % | 23 % | 27 % | 20 % |
| RPE@effd | 1 % | 1 % | 3 % | 15 % | 27 % | 71 % | 73 % |

- Of 3,443 checks with an absolute error of 0.30 m or more, 78 % were safe.
- Of 988 dangerous checks, 23 % had an absolute error below 0.30 m.
- At the same moment of the same flight, when one map was dangerous and another safe, the dangerous one had the smaller absolute error in 20 % of pairs. For RPE@effd it was 3.5 %, for RPE over 5 seconds 5.0 %.

This is a description of old data, made after the results were known. It covers 4 world–route combinations, and the percentages depend on the mix of error profiles used.

### Could an error measure be used as an alarm?

AUC only says how well a measure ranks maps. An alarm needs one fixed level. The table gives the share of dangerous checks caught when 5 % of safe checks are allowed to raise an alarm, averaged over routes.

| Map setting | Absolute error | RPE over 5 s | RPE@effd |
|---|---|---|---|
| Standard forgetting, 4 routes | 13 % | 70 % | 74 % |
| No forgetting, 2 out-and-back routes | 6 % | 40 % | 19 % |

In the second row RPE@effd has the better AUC (0.87 against 0.77), but not at this strict level. One level also does not carry over between routes: with no forgetting, a level for RPE@effd set on three routes caught between 0 % and 69 % on the fourth. This is a description of old data, made on 2 January 2027 after the results were known.

## Hypotheses being tested now

Fixed on 1 January 2027, before the first new flight. The unit is the world (8 worlds). Within a world, the recorded flight, the depth images and the map settings stay the same, and only the error changes. The outcome is AUC. p comes from an exact sign-flip test over the 8 worlds.

| | Hypothesis | Supported only if |
|---|---|---|
| H1 | When the map does not forget and the drone returns, RPE@effd beats (a) the best fixed time window, (b) the age of the map data alone, and (c) recent drift rate × age | Mean gain ≥ 0.03 and p < 0.05 in all three |
| H2 | Gain (a) is larger when the drone returns than on a one-way route | Mean > 0 and p < 0.05, corrected for two tests |
| H3 | Gain (a) is larger when the map does not forget than with nvblox's standard forgetting | Same as H2 |
| H4 | After a camera blackout, when the VIO makes the error itself, RPE@effd beats absolute error | Mean gain ≥ 0.10 and p < 0.05 |
| H5 | With cuVSLAM's own error, no blackout and a map that does not forget, RPE@effd beats the best fixed window | Mean gain ≥ 0.03 and p < 0.05 |

## What the project contributes

- A statistical test, planned in advance, of which trajectory error measures separate dangerous obstacle maps from safe ones.
- RPE@effd, a relative pose error measured over the time the map effectively remembers.
- A way to score dangerous maps, checked for false alarms on two separate sets of near-zero-error replays: 0 of 128 were flagged on 8 flights not used to develop it, and 6 of 192 (4 of 6 flights) in a later pilot. On maps that do not forget old data, 0 of 128 were flagged. In a test with a known answer (an obstacle near the path removed from the depth images) it fired in 12 of 12 flights. Both tests used two simulated worlds.

Scoring by relative instead of absolute error is not new: see [Burgard et al. (2009)](https://doi.org/10.1109/IROS.2009.5354691) and [Kümmerle et al. (2009)](https://doi.org/10.1007/s10514-009-9155-6).

**Two things that are easy to mix up:** the dangerous-map score is the answer key and looks only at the map. The error measures (ATE, RPE, RPE@effd) are the candidates being graded. False-alarm figures such as 0 of 128 are about the score, not about RPE@effd.

**What counts as dangerous:** a map check is dangerous when more than 1 % of the counted cells show over 0.30 m more free distance than the reference. Counted cells are close to an obstacle, near the path ahead, and seen by the map being scored; unseen cells are left out. The reference is the largest free distance over 16 maps built from the true path.

## Status on 2 January 2027

| Question | Result so far |
|---|---|
| Does RPE@effd beat aligned absolute trajectory error (ATE)? | Yes with artificial error: ΔAUC +0.242, 95 % interval [+0.212, +0.273], positive in 12 of 12 simulated flights (confirmatory). These are 3 repeats of only 4 world–route combinations, see Limits |
| Does it beat RPE over a fixed 5 s window? | No detectable advantage: ΔAUC +0.010, 95 % interval [−0.008, +0.028], inside the ±0.03 margin fixed in the plan |
| Does the result hold for error made by VIO software? | Not known. Two pilots (S2 and S2b) gave too little usable data to decide. An exploratory trial that blacked out the camera on purpose met its three criteria on 3 of 3 flights: the map became dangerous, then recovered within about 4 to 11 seconds, while ATE stayed high |

**Next:** a plan for a new confirmatory experiment was approved on 31 December. Two checks on old flights had to pass first, and both did on 31 December. The final run plan was fixed on 1 January 2027, before the first flight. All 16 flights were finished and valid on 2 January, and their 1,208 maps are being built (until about 6 January). No result has been looked at. It uses artificial error on 8 new simulated worlds (16 flights) and asks when knowing the map's memory beats the best fixed time window. Since 1 January it must also beat two simpler measures: the age of the map data alone, and the recent drift rate multiplied by that age. On old flights with cuVSLAM error these did about as well. The same flights also carry 40 extra maps with a controlled image blackout, to test whether relative error beats absolute error (APE) when the VIO itself makes the error. A further 48 maps use cuVSLAM's own error with no blackout. A check on a public real-sensor dataset is planned after it.

AUC scores one measure from 0 to 1 for separating dangerous maps from safe ones (0.5 is a coin flip). ΔAUC is the difference between two measures.

## Setup

| | |
|---|---|
| Drone and simulator | PX4 x500 in Gazebo Harmonic, ROS 2 Humble, one laptop (RTX 4060, 8 GB) |
| Mapping | nvblox, 5 cm cells, truncation 4 cells. Standard forgetting (half-life 2.8 s) or none |
| VIO software | cuVSLAM and OpenVINS |
| Main experiment (finished) | 12 flights (2 worlds × 2 routes × 3 repeats), 6,944 map checks per map setting, 988 dangerous with standard forgetting and 1,602 without |
| Artificial error in that experiment | 8 profiles: position or heading × steady drift, drift then stop, late drift, one jump |
| New experiment (running) | 8 worlds, 16 flights, 1,208 maps |
| Its worlds | Two each of pillar forest (route 64.5 and 50.9 m), corridor with corners (31.0 and 35.0 m), rooms with doors (33.0 and 29.1 m), aisles between shelves (35.9 and 34.5 m). One out-and-back and one one-way flight of equal length in each |

## What could mislead the results

| Possible problem | What was done | Still missing |
|---|---|---|
| Map grid effects: a shift of 1–2 cm can erase a wall | The reference is taken over 16 shifted grids, and false alarms were tested | Only one cell size (5 cm) was tried |
| The limits 0.30 m and 1 % | The main result holds at 16 combinations of limits | |
| The planner avoids places where the map is bad | Cannot happen: flights follow fixed routes and are replayed with different errors | |
| The true path leaks into the scored map | The scored map uses only the path with error. The true path builds the reference and measures the error | The measure needs the true path, so it is an evaluation tool, not an in-flight warning |
| Depth noise, camera calibration | The simulated depth images have no noise. Calibration was not varied | A controlled test |
| Unknown cells are left out of the score | In one pilot map, 0.4 % of the cells near obstacles on average, 1.3 % at most | A count over all maps |
| The reference comes from the same mapping program | On purpose: the score then shows only the damage caused by positioning error | A comparison with the known geometry of the worlds |
| Camera timestamps | An early test in October used the old scoring | A repeat with the current scoring |

## How to read it

Download [`dfrog_mindmap_20261225.html`](dfrog_mindmap_20261225.html) (6.5 MB) and open it in a browser. GitHub shows only its source code. The file has three views:

1. **Start here**: the problem, the method, the results and the limits, in plain English.
2. **Research map**: every direction tried, with its status, including the ones that were rejected or could not be tested.
3. **Research archive**: the full log, plans and references, for checking details. Mostly in Vietnamese.

## Check the main result yourself

The folder [`direction_c`](direction_c) holds the plan, the analysis program and the result tables of the main experiment. With Python, numpy and pandas:

```
python3 direction_c/recompute.py
```

It takes about a minute. It recomputes the primary and the four secondary comparisons of the plan from the tables, checks them against the stored results, and ends with an error if any value differs. `--fault` removes one dangerous label first, and the check must then fail.

| File | What it is |
|---|---|
| `PREREG_DIRC_20261127.md`, `PREREG_FREEZE.txt`, `DEVIATIONS.md` | The plan written before the analysis, its checksums, and the list of deviations (none) |
| `DIRC_analyze_20261127.py` | The frozen analysis program, unchanged. Its full run also needs the flight recordings, which are not here |
| `recompute.py` | Written on 1 January 2027. Runs the frozen program's statistics on the tables |
| `operating_points.py` | Written on 2 January 2027, not part of the plan. AUC per route, flight and error profile, and the alarm figures above |
| `rows_gate_D205.csv`, `rows_gate_nodecay.csv` | One row per map check, with standard forgetting and without |
| `rows_real_corrected_D205.csv` | The same for cuVSLAM's own error, descriptive only (23 dangerous checks) |
| `analyze.json`, `REPORT_CONFIRMATORY.md` | The stored results and the original report |

Main columns: `hz` is the dangerous label, `oenv_share` the share of counted cells over the 0.30 m limit, `rpe_effd` is RPE@effd, `ape_posyaw` the aligned absolute error, `rpe_lag_5` the relative error over 5 seconds (all errors in metres). In the names, `gbpf` is the pillar forest, `gbzz` the zigzag corridor, `OB` out-and-back and `OW` one-way.

Two things to know when reading the original files. `REPORT_CONFIRMATORY.md` names the simulator as Isaac Sim; that is a mistake, all flights were made in Gazebo Harmonic, and no number depends on it. It also links to a figure and an exploratory report that are not included. The step from flight recordings to these tables cannot be repeated from this repository, because the recordings and maps are too large to publish here.

## Limits

- All flights are simulated (Gazebo, PX4). No real drone has flown.
- One mapping program is used (nvblox).
- The confirmed result uses artificial error added to the true path.
- The 12 flights of the main experiment are not 12 independent cases. They cover 2 worlds × 2 routes, and the 3 repeats of a route are near copies (97 % of the variance in the gain lies between the 4 world–route combinations). The planned test, which counts flights, gave p = 0.0005. Counting the 4 combinations instead (a check added after the result was known), all 4 are positive, but p = 0.125, the lowest value possible with 4 cases. So the result holds for these routes, the interval above is likely too narrow for new worlds, and the next experiment uses 8 new worlds.
- The project scores maps. It has not shown any effect on collisions or obstacle avoidance.
