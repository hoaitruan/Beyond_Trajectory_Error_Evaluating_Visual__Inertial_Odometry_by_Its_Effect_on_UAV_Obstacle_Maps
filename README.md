# Beyond Trajectory Error: Evaluating Visual–Inertial Odometry by Its Effect on UAV Obstacle Maps

A drone without GPS estimates its position from a camera and motion sensors (visual–inertial odometry, VIO) and builds an obstacle map from that estimate. If the estimate is wrong, the map can show free space where there is an obstacle. This project asks when positioning error makes an obstacle map dangerous, and which error measure tells us so.

## What the project contributes

- A statistical test, planned in advance, of which trajectory error measures separate dangerous obstacle maps from safe ones.
- RPE@effd, a relative pose error measured over the time the map effectively remembers.
- A way to score dangerous maps, checked for false alarms: 0 of 128 near-zero-error maps were flagged on 8 flights not used to develop it, and 6 of 192 in a later pilot.

## Status on 29 December 2026

| Question | Result so far |
|---|---|
| Does RPE@effd beat aligned absolute trajectory error (ATE)? | Yes with artificial error: +0.242 AUC [+0.212, +0.273], in 12 of 12 simulated flights (confirmatory) |
| Does it beat RPE over a fixed 5 s window? | No, they are equal: +0.010 [−0.008, +0.028] |
| Does the result hold for error made by VIO software? | Not known. The first pilot (S2) had too little data. A second pilot (S2b) is running and its results have not been read |

## How to read it

Download [`dfrog_mindmap_20261225.html`](dfrog_mindmap_20261225.html) (6.5 MB) and open it in a browser. GitHub shows only its source code. The file has three views:

1. **Start here**: the problem, the method, the results and the limits, in plain English.
2. **Research map**: every direction tried, with its status, including the ones that were rejected or could not be tested.
3. **Research archive**: the full log, plans and references, for checking details. Mostly in Vietnamese.

## Limits

- All flights are simulated (Gazebo, PX4). No real drone has flown.
- One mapping program is used (nvblox).
- The confirmed result uses artificial error added to the true path.
- The project scores maps. It has not shown any effect on collisions or obstacle avoidance.
