# Beyond Trajectory Error: Evaluating Visual–Inertial Odometry by Its Effect on UAV Obstacle Maps

A drone without GPS estimates its position from a camera and motion sensors (visual–inertial odometry, VIO) and builds an obstacle map from that estimate. If the estimate is wrong, the map can show free space where there is an obstacle. This project asks when positioning error makes an obstacle map dangerous, and which error measure tells us so.

## What the project contributes

- A statistical test, planned in advance, of which trajectory error measures separate dangerous obstacle maps from safe ones.
- RPE@effd, a relative pose error measured over the time the map effectively remembers.
- A way to score dangerous maps, checked for false alarms on two separate sets of near-zero-error replays: 0 of 128 were flagged on 8 flights not used to develop it, and 6 of 192 (4 of 6 flights) in a later pilot. On maps that do not forget old data, 0 of 128 were flagged. In a test with a known answer (an obstacle near the path removed from the depth images) it fired in 12 of 12 flights. Both tests used two simulated worlds.

Scoring by relative instead of absolute error is not new: see [Burgard et al. (2009)](https://doi.org/10.1109/IROS.2009.5354691) and [Kümmerle et al. (2009)](https://doi.org/10.1007/s10514-009-9155-6).

**What counts as dangerous:** a map check is dangerous when more than 1 % of the counted cells show over 0.30 m more free distance than the reference. Counted cells are close to an obstacle, near the path ahead, and seen by the map being scored; unseen cells are left out. The reference is the largest free distance over 16 maps built from the true path.

## Status on 1 January 2027

| Question | Result so far |
|---|---|
| Does RPE@effd beat aligned absolute trajectory error (ATE)? | Yes with artificial error: ΔAUC +0.242, 95 % interval [+0.212, +0.273], positive in 12 of 12 simulated flights (confirmatory). These are 3 repeats of only 4 world–route combinations, see Limits |
| Does it beat RPE over a fixed 5 s window? | No detectable advantage: ΔAUC +0.010, 95 % interval [−0.008, +0.028], inside the ±0.03 margin fixed in the plan |
| Does the result hold for error made by VIO software? | Not known. Two pilots (S2 and S2b) gave too little usable data to decide. An exploratory trial that blacked out the camera on purpose met its three criteria on 3 of 3 flights: the map became dangerous, then recovered within about 4 to 11 seconds, while ATE stayed high |

**Next:** a plan for a new confirmatory experiment was approved on 31 December. Two checks on old flights had to pass first, and both did on 31 December. The final run plan was fixed on 1 January 2027, and the flights have started. The 8 new worlds have been drafted and passed the geometry and image brightness checks. It uses artificial error on 8 new simulated worlds (16 flights) and asks when knowing the map's memory beats the best fixed time window. Since 1 January it must also beat two simpler measures: the age of the map data alone, and the recent drift rate multiplied by that age. On old flights with cuVSLAM error these did about as well. The same flights also carry 40 extra maps with a controlled image blackout, to test whether relative error beats absolute error (APE) when the VIO itself makes the error. A further 48 maps use cuVSLAM's own error with no blackout. A check on a public real-sensor dataset is planned after it.

AUC scores one measure from 0 to 1 for separating dangerous maps from safe ones (0.5 is a coin flip). ΔAUC is the difference between two measures.

## How to read it

Download [`dfrog_mindmap_20261225.html`](dfrog_mindmap_20261225.html) (6.5 MB) and open it in a browser. GitHub shows only its source code. The file has three views:

1. **Start here**: the problem, the method, the results and the limits, in plain English.
2. **Research map**: every direction tried, with its status, including the ones that were rejected or could not be tested.
3. **Research archive**: the full log, plans and references, for checking details. Mostly in Vietnamese.

## Limits

- All flights are simulated (Gazebo, PX4). No real drone has flown.
- One mapping program is used (nvblox).
- The confirmed result uses artificial error added to the true path.
- The 12 flights of the main experiment are not 12 independent cases. They cover 2 worlds × 2 routes, and the 3 repeats of a route are near copies (97 % of the variance in the gain lies between the 4 world–route combinations). The planned test, which counts flights, gave p = 0.0005. Counting the 4 combinations instead (a check added after the result was known), all 4 are positive, but p = 0.125, the lowest value possible with 4 cases. So the result holds for these routes, the interval above is likely too narrow for new worlds, and the next experiment uses 8 new worlds.
- The project scores maps. It has not shown any effect on collisions or obstacle avoidance.
