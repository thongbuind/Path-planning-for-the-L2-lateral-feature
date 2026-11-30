# Software Detailed Design

| Item | Content |
|---|---|
| Document ID | `PP-SDD` |
| Version | 1.37 |
| Status | BL1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-26 |

## 1. Purpose and scope {#dd-scope}

- **Purpose.** Specify the algorithms for each component of the LCC and LKA/ELK planners in enough detail to implement them.
- **Scope.** The twelve units T1 through T12, code structure, and algorithm-level calibration parameters.
- **Out of scope.** Architecture and decisions (Software Architectural Design, Architecture Decision Records); simulator and stub code (Software Qualification Test Specification).

## 2. References {#dd-references}

| Document | Use |
|---|---|
| [Software Architectural Design](report.html?doc=path-planner-software-architectural-design&lang=en) | Components, cycle, and design-level calibration parameters |
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Requirements, definitions, and calibration parameter limits |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=en) | Messages and fields |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en) | Selection of the path planning technique and calibration |
| Werling, Ziegler, Kammel, Thrun (2010), ICRA | Quintic polynomials, Frenet sampling, and Frenet-to-Cartesian conversion |

## 3. Units and code structure {#dd-units}

Notation: s is the longitudinal coordinate along the reference line, d is the lateral offset (positive to the left), t ∈ [0, 3] s is time along the path, and v(t) comes from LongitudinalPlan.

| Unit | Component in the Software Architectural Design | Module (`planner/src/`) |
|---|---|---|
| T1 Latency compensation | Input check, Latency compensation | `input_check.c`, `latency.c` |
| T2 Reference line | Reference line | `reference_line.c` |
| T3 Reference shaping | Reference line (noise mitigation layer) | `reference_line.c` |
| T4 Stitching and continuity | Stitching and continuity | `stitching.c` |
| T5 Curvature fusion | Reference line | `curvature.c` |
| T6 Lateral state | Path generation (initial state) | `lateral_state.c`, internal to the planner (PP-ADR-014) |
| T7 Path generation | Path generation | LCC uses `generators/pp_t7.h` with one build-time generator (`generators/quintic_duration.c` or `generators/qp_jerk_admm.c`) and shared functions in `generators/quintic.c` and `generators/qp.c`. LKA and ELK use `intervention.c` |
| T8 Offset | Path generation (LCC) | `offset.c` |
| T9 Intervention selection | Intervention selection | `selection.c` |
| T10 Feasibility | Feasibility | `feasibility.c` |
| T11 Output | Output | `output.c` |
| T12 Lead-vehicle following | Lead trail | `follow.c` |

- The planners share core source code, build separately, and have independent runtime state (PP-ADR-016). LCC uses T1 through T8 and T10 through T12. LKA/ELK uses T1 through T7 (technique A only) and T9 through T11. T8 and T12 are exclusive to LCC, and T9 is exclusive to LKA/ELK.

- C11 with a subset of MISRA C:2012 (PP-ADR-013). The caller supplies memory for the state. The planner uses no dynamic allocation, file reads, or global variables.
- Message types come from the generated C headers in `interfaces/c/`, per the Interface Control Document. The call contract is in `interfaces/c/pp_planner.h`.
- All calibration parameters are in `planner/calibration/calibration.yaml`. The build generates a constant C struct from this file. At `pp_init`, the planner checks each value against the limits in Software Requirements Specification Section 7. Out-of-range calibration blocks publication of Trajectory, as does a missing VehicleConfig.
- The planner uses only `interfaces/c/` and has no calls into the simulator or test code.
- Shared numerical routines (cubic polynomial fitting and 4×4 systems) are in `pp_math.c`. The planner computes in double precision. Only the interface structs use float32.

### 3.1 Unit interfaces {#dd-unit-interface}

All units run within one `pp_*_step` call every 25 ms, in the order specified in Software Architectural Design Section 3.2. State persists across cycles in caller-provided storage.

| Unit | Responsibility | Input | Output | Persistent state | Calibration parameter | Scheduling |
|---|---|---|---|---|---|---|
| T1 | Check validity, counter, CRC, timeout, and age. Transform the lane model to t0 | All inputs and EgoMotionQuery | Usable inputs and lane model at t0 | Counter and most recent usable message for each input | `imu_filter_delay` | Each cycle. Transform the lane model when a new frame arrives |
| T2 | Select reliable boundaries, construct lane center and width, infer the center from other boundaries, and handle COAST | Lane model at t0 and ego-motion | Reference line, lane width, `lane_too_narrow`, and boundary rejection flag | Per-marking tracking state (accepted, pending confirmation, previous position), memorized width, and previous reference line for COAST | `conf_ego`, `conf_edge`, `conf_inferred`, `k_jump`, `T_confirm`, `T_coast`, `free_space_min`, `tau_mem`, `sigma_mem0`, `q_mem`, `parallel_max`, `width_dev_max` | Each cycle |
| T3 | Smooth the reference line and limit the rate of change | Raw reference line and ego-motion | Smoothed reference line | r(s) from the previous cycle | `ref_rate` | Each cycle |
| T4 | Stitch the new path to the previous path to preserve continuity | Candidate path, previous path, and ego-motion | Stitched path and initial path state | Path published in the previous cycle | `stitch_reset`, `stitch_soft_min`, `cont_margin` | Each cycle |
| T5 | Estimate lane-center curvature κ(s) | Reference line, yaw rate, and speed | Lane-center coefficients c2 and c3 | κ and variance on a 2 m grid, and the last frame timestamp | `q_kappa`, `sigma_r`, `sigma_kappa_min`, `k_jump` | Predict each cycle and update when a new camera frame arrives |
| T6 | Vehicle lateral state relative to the lane | Reference line at t0, v_y, r, v, and VehicleConfig | d, ḋ, d̈, heading error, and DLC | None | — | Each cycle |
| T7 | LCC path (quintic or QP) or two-phase intervention path | Reference line, initial state, LongitudinalPlan, and lane-center offset | 31-point candidate path | QP workspace for warm start | `T_hwa`, `T_max`, `T_recenter`, `ay_add_max_hwa`, `jerk_target_hwa`, `T_lka`, `T_elk`, `T_return`, `T_return_object`, `w_*` group, `qp_*` group | Each cycle |
| T8 | Offset LCC from lane center for large vehicles | ObjectList, reference line | Lane-center offset | Current offset and hold start time | `offset_max`, `offset_truck`, `gap_truck_min`, `dlc_offset_min`, `ttc_offset_start`, `t_offset_hold` | Each cycle, LCC only |
| T9 | Select LKA or ELK, manage phase and corridor, and report COMPLETED | FunctionRequests, validity flags, and VehicleStateEstimate | `active_function`, phase, and corridor | Per-function phase, intervention corridor, and `T_end_hold` counter | `d_end`, `v_lat_end`, `heading_end`, `ay_add_end`, `T_end_hold`, `T_end_margin`, `corridor_tol`, `corridor_tau`, `corridor_toward` | Each cycle, LKA/ELK only |
| T10 | Check and limit a_y, jerk, steering angle, and steering rate. Set the limit flag and LateralLimits | Path, VehicleConfig, and camera reference line | Final path, `lateral_limit_reached`, and LateralLimits | Limit flag with hysteresis and confirmation counter | `epsilon_ay`, `ay_margin_hwa`, `delta_ay`, `T_flag` | Each cycle. Step 2 runs twice in the LCC planner |
| T11 | Transform into `base_link`, sample 31 points, and populate the header | Final path and planner state | Trajectory, LccStatus or InterventionStatus, and LateralLimits | Per-output counter | — | Each cycle |
| T12 | Record the lead-vehicle trail and generate a virtual reference line | LeadTarget, LongitudinalPlan, ego-motion | Virtual reference line and `lcc_mode = FOLLOW` | Lead-vehicle trail and original lane center | `trail_n`, `trail_spacing`, `trail_fit_max`, `exist_min`, `follow_lat_max`, `follow_vlat_max`, `follow_dist_margin` | Each cycle, LCC only |

The units use two types of parameters.

| Type | Contents | Location |
|---|---|---|
| Fixed | Requirement limits (aysmax, per-function jerk, 31 points, 25 ms cycle, FOLLOW limits) and algorithm constants (T5's 2 m grid and 0.1 s path sample interval) | Constants in `planner/src/*.h` with requirement references |
| Calibration parameter | All designer-selected values | `planner/calibration/calibration.yaml` generates a constant struct at build time. Runtime adjustment is considered in PP-TS-029 |

## 4. T1 Latency compensation {#dd-t1}

| Step | Action |
|---|---|
| 1 | Input check: the receiving layer checks CAN frames (discard invalid CRCs and repeated counters; record losses when counters skip). Check pub/sub counters per Interface Control Document Section 4; accepted messages replace the retained message, while discarded messages and `valid = false` are treated as lost and the previous message is retained. Input is invalid if it exceeds the timeout, age > 250 ms, or its timestamp is > 10 ms in the future. Log age > 170 ms (PP-SWR-131 to 134). If any LongitudinalPlan point has a `v` or `a` outside the range in Interface Control Document 5.7, including NaN or infinity, discard the entire message. T11 uses the current speed and zero acceleration (PP-SWR-154, 156) |
| 2 | Take the latest LaneModel with timestamp t_c. Query ego-motion from t_c to t0. If invalid, set `path_valid = false` (PP-SWR-143) |
| 3 | For each marking and road edge, sample y(x) every 1 m within the visible range. Transform the samples to `base_link` at t0 using p_new = R(−Δψ)·(p_old − [Δx, Δy]). Refit a degree-3 polynomial by least squares and shift the visible range by Δx |
| 4 | Between camera frames, repeat steps 2–3 with the latest frame. Do not carry over the polynomial transformed in the previous cycle (PP-SWR-128) |
| 5 | On receipt, shift the IMU timestamp back by `imu_filter_delay`. Measure this value once on the vehicle: sweep 0–200 ms and take the delay that maximizes the cross-correlation between raw and filtered yaw rate |

## 5. T2 Reference line {#dd-t2}

**State retained across cycles:** stored lane width w_mem and, for each boundary k ∈ {L2, L1, R1, R2, left road edge, right road edge}, the offset o_k from the boundary to the ego-lane center and its uncertainty σ_o,k.

| Step | Action |
|---|---|
| 1 | Check each boundary for consistency (table below). A boundary is reliable if it satisfies the conditions in Software Requirements Specification Section 4 and is consistent |
| 2 | With both L1 and R1 reliable, lane center = (y_L1 + y_R1) / 2. Low-pass filter w_mem and all o_k with time constant `tau_mem` only when measured width is within 2.5–5.5 m, and reset σ_o,k = `sigma_mem0`. If measured width is outside 2.5–5.5 m and w_mem and a prior reference line exist, use only the marking whose inferred center is closer to the previous center, as in step 3 (PP-SWR-060, 122). The LCC planner retains this reference line as the original lane center for T12 |
| 3 | If only one of L1 and R1 is reliable, lane center = that boundary ∓ w_mem/2. Do not update the stored values |
| 4 | If neither ego-lane marking is reliable but other reliable boundaries remain, each boundary supplies a candidate center y_k − o_k. Fuse the coefficients using weights 1 / (σ_c0,k² + σ_o,k²). Set the inferred-center flag (PP-SWR-047). Increase σ_o,k² by `q_mem` per second. If an ego-lane marking was rejected only by the consistency check (not lost and still reliable under SRS Section 4), perform step 5 first and infer the center only after `T_coast` expires |
| 5 | If no reliable boundary remains, including when the lane model is invalid, the LCC planner uses the T12 virtual reference line when eligible to follow. When following is unavailable or for the LKA/ELK planner, track the previous reference line transformed by ego-motion for up to `T_coast`. Stitch to the previous path through T4, then set `path_valid = false`. After exiting FOLLOW, start `T_coast` at exit. If the memorized reference line has already expired, coast on the most recent following path (PP-SWR-173) |
| 6 | The reference line's lane boundaries are the lane center ± w/2, used for clearance (T8) and the corridor (T7). Free space on each side = (w − `vehicle_width`) / 2; if below `free_space_min`, set `lane_too_narrow = true` |

**Consistency checks**

| Thang | Check | Inconsistent when |
|---|---|---|
| Frame by frame | At x = 0, compare the new boundary with its stored value, transformed by ego-motion each cycle | c0 difference > `k_jump`·√(σ_new² + σ_old²) |
| Frame by frame: shape | As above, at 50% and 75% of the common view range of the two frames | y(x) difference > `k_jump`·σ(x), where σ(x)² = Σₖ (σ²ₖ,new + σ²ₖ,old)·x²ᵏ over coefficients c0–c3 (PP-TS-001) |
| Slow: parallelism | Difference between the c1 values of the two ego-lane boundaries, low-pass filtered with `tau_mem` | Difference > `parallel_max`; reject the boundary whose heading changed relative to its own history |
| Slow: width | Measured lane width against w_mem | Difference > `width_dev_max` for longer than `T_confirm` |

- Reject an inconsistent boundary and retain the memorized value. Treat the new position as a candidate and accept it as a real change once it stays self-consistent for `T_confirm`. If a frame agrees with the memorized boundary while a candidate is pending, accept the frame and retain the old memory as the prior position, as after a confirmed change. Memory is propagated by ego-motion only, so its overlap with the current view shrinks and the shape check weakens. After acceptance, retain the prior position as long as its ego-motion-transformed view extends to the vehicle. Accept a boundary returning to that position immediately.

**Accepting genuine changes to the lane**

| Changes | Condition | Resolution |
|---|---|---|
| Lane change | Both boundaries jump in the same direction by approximately w_mem, or the lane model sets `lane_change`; confirm within one frame | Reassign L1 and R1 to the new lane; shift the reference line by one lane width; T4 maintains path continuity (PP-SWR-061) |
| Lane narrowing | One boundary moves inward continuously and remains parallel to its own history for `T_confirm` | Accept the new width; shift the center accordingly, subject to the T3 rate limit |
| Lane widening | One boundary moves outward | Do not accept it: anchor the center using the stable boundary and w_mem (PP-SWR-060). Reset w_mem only when both boundaries yield a newly measured width and neither boundary is still moving |

### 5.1 T12 Lead-vehicle following {#dd-t12}

LCC only. Software Requirements Specification Section 8.13 specifies entry and maintenance conditions (V1 through V6 and M1 through M6). See Software Architectural Design Section 6.3 for a summary.

| Step | Action |
|---|---|
| 1 | Trail buffer is an array of `trail_n` points ordered oldest to newest. Each cycle with a valid CAR or TRUCK LeadTarget and `existence_probability` ≥ `exist_min`, append its center (x, y) when it is at least `trail_spacing` from the last point. Drop the oldest point when full. Transform all points by ego-motion each cycle and remove points behind ego. Ignore a missing or invalid frame, wrong vehicle class, or an `id` different from the buffered ACC target without clearing the buffer. One faulty frame therefore preserves the trail. Clear on a confirmed target change when the new `id` is the ACC target or there is no ACC target yet. Record while markings remain available to prepare for loss |
| 2 | Original lane center is the T2 reference line from the last cycle with reliable L1 and R1. Transform it by ego-motion each cycle and extrapolate past the observed range at final curvature. Project the ego and lead vehicles onto it to obtain d_ego and d_lead |
| 3 | Condition metrics. V3 = \|d_lead − d_ego\|. V4 is the component of lead-vehicle velocity normal to the original lane center. Recover that velocity by adding ego velocity to `vx_rel` and `vy_rel`. M1 is maximum lateral path deviation from the original lane center over 0–1 s, compared with min(0.8 m, s − `dlc_offset_min`), where s = (w_mem − `vehicle_width`) / 2. M3 and M4 use `ESC_Speed` and `SAS_Steering`. M5 integrates traveled distance from ego-motion since entry |
| 4 | For the virtual reference line, least-squares fit a parabola y(x) through the buffer points and current lead position. Add an anchor at the ego vehicle (start of path) and anchors behind the lead along its `heading`, weighted by half the number of trail points plus 5. This keeps trail noise from determining heading at the lead position, where the line continues along a circular arc. A cubic term would amplify noise into curvature at the lead. If RMS fit error > `trail_fit_max`, there is no valid following path (M2 fails). RMS avoids rejecting an otherwise usable trail because of one noisy point. Lead position noise at 30 m is about 0.25 m. Use lane width w_mem |
| 5 | Generate a quintic to d = 0 on the virtual reference line over `T_hwa` (technique A), with T4 and T10 and LCC limits. `view_end` is the lead vehicle's x position, so `observed_horizon_s` is the time the path reaches it. Skip T5 and obtain curvature from the fit |
| 6 | Exit FOLLOW when any M condition fails. Return to LANE if L1 and R1 are reliable again, otherwise enter COAST (T2 step 5). Stitch through T4. Accumulate M5 distance across all FOLLOW sessions and reset it only when both L1 and R1 are reliable. Skip FOLLOW in any cycle where distance already traveled plus that cycle's distance reaches 30 m minus `follow_dist_margin`. `follow_distance` still tracks distance since the current session started |
| 7 | Report `lcc_mode` and `follow_distance` in LccStatus for the mode used to generate the path in that cycle (PP-SWR-177) |

## 6. T3 Reference shaping {#dd-t3}

- Keep a smoothed reference line r(s) and transform it from the previous cycle into the new `base_link` using ego-motion.
- At each s sample spaced 1 m apart: r(s) ← r(s) + clamp(r_raw(s) − r(s), ±`ref_rate`·Δt).
- When T2 recognizes a lane change, shift r(s) by exactly the jump before applying the rate limit so the path is not pulled along by the jump.
- The path follows r(s); the T7 jerk weight filters the remaining noise (PP-SWR-120).

## 7. T4 Stitching and continuity {#dd-t4}

| Step | Action |
|---|---|
| 1 | Transform the previous cycle's path into `base_link` at t0 using ego-motion. A path older than the Trajectory timeout (75 ms) is invalid |
| 2 | Initial state (d, ḋ, d̈, heading error) = S_prev + w·(S_meas − S_prev), where S_prev is the previous path state at t0 in the new reference line and S_meas is the measured T6 state. w = clamp((abs(d_prev − d_meas) − `stitch_soft_min`) / (`stitch_reset` − `stitch_soft_min`), 0, 1). If `stitch_reset` ≤ `stitch_soft_min`, w = 0 through `stitch_reset` and 1 above it (PP-TS-021). Always use the measured state at LKA or ELK onset (PP-SWR-080). For LCC, use the measured state while `driver_override` is set or either intervention is in REQUEST, and in the first cycle afterward (PP-SWR-039, 040). If FunctionRequests is unusable, retain the last usable message value |
| 3 | T7 generates the candidate from the initial state. For LCC, T10 step 2 clips the candidate before step 4 |
| 4 | Project onto the continuity limits. Calculate maximum lateral deviation Δd, heading deviation Δψ, and curvature deviation Δκ between the candidate and previous path over their shared time interval. Use only points with x ≤ reference-line `view_end`, or the entire path when coasting on the previous reference line. Before taking the maximum, divide each deviation by its section factor: 1 for 0–1 s, 2 for 1–2 s, and 4 after 2 s. Points at 1 and 2 s belong to the preceding section (PP-TS-022 V1). λ = min(1, `cont_margin`·0.05/Δd, `cont_margin`·0.005/Δψ, `cont_margin`·0.0003/Δκ), using the strictest PP-SWR-100 through 102 limits (0–1 s). Published path = previous path + λ·(candidate path − previous path) |
| 5 | Skip step 4 on the first cycle of each LKA or ELK intervention (PP-SWR-031, 049), when the previous path is invalid, and for LCC while `driver_override = true` or LKA or ELK is in REQUEST (PP-TS-017) |

- Step 2 finds the previous path point at t0 with Hermite interpolation using the tangent directions. Chord interpolation cuts inside the curve by κ·L²·f(1−f)/2 and pulls the initial point inward each cycle.
- Step 4 blends all 31 Cartesian points, using the same measurements and three time sections as PP-SWR-100 through 102. A single λ applies across the path, so the published path is a convex combination of the two paths.
- A convex combination of two paths that both satisfy a_y and jerk limits (linear constraints on d̈ and d⃛) still satisfies the limits.
- c0 jump: T2 rejects the jumping boundary so the reference line does not jump. If the change is genuine, step 4 moves the path to the new position over multiple cycles (PP-SWR-121).

## 8. T5 Curvature fusion {#dd-t5}

- Estimate the lane center curvature κ(s) at points spaced 2 m apart within the visible range.
- Each point uses a one-dimensional Kalman filter. Prior: κ(s) from the previous cycle, shifted by distance traveled, with `q_kappa`·Δs added to the variance.
- The camera measures κ_cam = 2·c2 + 6·c3·x with variance 4·σ_c2² + 36·x²·σ_c3², floored at `sigma_kappa_min`² because the lane model can report zero variance for c2 and c3. Update only on a new frame.
- Vehicle measurement at s = 0: κ_r = r / v, variance (`sigma_r` / v)²; use only at v > 5 m/s.
- If a measurement differs from the prior by more than `k_jump`·σ, reduce its weight by a factor of 10 instead of discarding it so the planner can still follow genuine curves (PP-SWR-125).
- Fit κ(s) over the observed segment to κ = a + b·x, using inverse variance as the weight and s ≈ x. Set c2 = a/2 and c3 = b/6 in the reference line.

## 9. T6 Lateral state {#dd-t6}

The planner computes the lateral state independently of the ADAS Functions module (PP-ADR-014). It uses the lane model at t0, v_y, r, v, and VehicleConfig.

| Quantity | Formula |
|---|---|
| d0 | −c0 of the lane center (d0 = 0 when the vehicle is at the lane center) |
| Heading error relative to the lane | −atan(c1 of the lane center) |
| v_lat relative to the lane center | v_y + r·x_f − v·y_c'(x_f), as in ADAS Function Specification Section 5 |
| DLC and TLC on both sides, and uncertainty | As in ADAS Function Specification Section 5 |

## 10. T7 Path generation {#dd-t7}

**Common interface** for all techniques: `generate(initial state, reference line, target d, corridor, limits, v(t)) → d(t)` on a 0.1 s grid spanning 0–3 s. The corridor is [right boundary + `vehicle_width`/2, left boundary − `vehicle_width`/2]. ELK tightens the boundary on the hazard side so the wheels do not cross that marking.

| Function | Target d | Duration |
|---|---|---|
| LCC lane keeping | T8 offset (0 when no large vehicle is present) | `T_hwa` |
| LCC recentering | 0 | `T_recenter`. Start when LCC is in REQUEST and was out of control in the previous cycle, when override ends, or when both LKA and ELK leave REQUEST. End when lateral offset ≤ `recenter_done` or LCC leaves REQUEST |
| LCC during driver override or while LKA or ELK is in REQUEST | Current vehicle lateral offset: path parallel to the lane without pulling the vehicle back (PP-TS-017) | `T_recenter`. Switch to LCC recentering once the condition ends |
| LCC lead-vehicle following | 0 on the T12 virtual reference line | `T_hwa` |
| LKA | Lane center of the intervention corridor, d = 0 | Drift arrest starts at `T_lka`. Return duration is `T_return` |
| ELK | Same as LKA, with the hazard-side boundary tightened as specified by the common interface | Drift arrest starts at `T_elk`. Return duration is `T_return` |

LKA and ELK use technique A in both builds. When T9 selects a new intervention, T7 builds a quintic from the measured state (PP-SWR-080). If the initial path fails the checks, T7 tests durations on the `intervention_T_step` grid up to `intervention_T_max`.

- Evaluate the a_y, added a_y, and jerk limits in PP-SWR-110 to 115. A candidate meets the limits if T10 step 2 does not clip it; use a clipped candidate only if no other candidate is available. Among these, prefer the candidate that reduces front-tire encroachment beyond the corridor. When the vehicle is drifting out, TLC reduces the projected remaining clearance to the boundary. T10 checks the path after blending it with the previous path.
- If the vehicle is drifting outward on `side`, arrest drift with a quintic from the measured state (d0, v0, a0) to the peak d0 + 0.4·v0·T + 0.05·a0·T², ending at zero lateral velocity, acceleration, and jerk. Then use a quintic from the peak to d = 0 over `T_return`. If the vehicle is already moving toward center, use a single quintic to center over `T_return` (PP-TS-026, PP-SWR-094). For ELK triggered by oncoming or overtaking traffic, return at two speeds (PP-TS-030). A fast quintic over `T_return_object` ends `d_return_object` short of center at speed 1.5·`d_return_object` / `T_return` toward center. A slower quintic reaches center over `T_return`. Velocity and acceleration are continuous at the join. The fast segment clears the occupied side early (PP-SWR-088), and the slow segment avoids centerline overshoot (PP-SWR-094). Construct the fast segment with a time-reversed quintic. If the peak is already within `d_return_object` of center, use one quintic over `T_return`. Candidate durations apply to the drift arrest phase.
- For ELK triggered by adjacent-lane traffic, start with `T_return_object` for the fast return and extend in `intervention_T_step` increments up to `T_return` until its jerk is within the ELK limit. This prevents candidate selection from pushing the segment past the 3 s path horizon (PP-PR-084).
- For LCC, curve preview adds no curvature when the vehicle is more than `recenter_done` inside the curve and required a_y at the vehicle is at most aysmax (PP-PR-087).
- Retain the quintic coefficients and start time throughout the intervention. Each cycle, sample by elapsed time on the T9 intervention corridor (step 7) to prevent a boundary jump from pulling the path along with the current reference line. After the quintic ends, hold the lateral target and zero lateral velocity until T9 completes or cancels the intervention.
- For road-edge ELK, construct the reference line from the hazard-side edge and a reliable opposite boundary. If the opposite boundary is lost, reuse the stored lane width if the edge remains MEASURED and matches the previously associated edge after ego-motion compensation. A measured marking outside the ego lane on the same side disqualifies the edge as an ego-lane corridor boundary (PP-SWR-047).

**Three candidate techniques** (assignment: select one and give reasons for rejecting at least one alternative; select per Software Qualification Test Specification Section 9):

| Technique | Algorithm | Calibration |
|---|---|---|
| A. Duration-based quintic | Use a fifth-degree d(t) from the initial state to (target d, 0, 0) over T. If `ay_add_max_hwa` or `jerk_target_hwa` is exceeded, increase T in 0.25 s steps up to `T_max`. T10 clips the path to the hard limits | `T_max` |
| B. Frenet sampling | Generate quintics with final d within target d ± `d_sample_span` in steps of `d_sample_step`, with T from `T_set`. Discard paths that exceed limits or leave the corridor. Select the path minimizing J = `w_jerk`·∫d⃛² + `w_time`·T + `w_dev`·(final d − target d)² + `w_cons`·∫(d − d_old)² | `d_sample_span`, `d_sample_step`, `T_set`, `w_jerk`, `w_time`, `w_dev`, `w_cons` |
| C. Unified QP | Decision variables are lateral jerk j_k over 30 steps in condensed form. Integrate exactly from the T4 initial state to obtain d, ḋ, and d̈. Minimize `qp_w_jerk`·Σj² + `qp_w_dev`·Σ ramp·(d − o)² + `qp_w_cont`·Σ(d − d_prev)² plus terminal `qp_w_term_d`·(d − o)² + `qp_w_term_v`·ḋ² and slack costs `qp_w_comfort`·Σσ² + `qp_w_corridor`·Σe². o is the T8 offset. d_prev is the prior path projected onto the current reference line and shifted by the change in o. Linear constraints use a_y = d̈/q² + v²κ_ref/q, with q = 1 − κ_ref·d evaluated on the previous path as in T11, and abs(a_y) ≤ `qp_ay_margin`·aysmax. Where required a_y > aysmax − epsilon_ay/2, keep a_y within [aysmax − epsilon_ay/2, aysmax] (PP-SWR-006) and exclude those points from σ. Elsewhere σ penalizes a_y beyond `qp_a_comfort`. e penalizes d outside the corridor (lane width − vehicle width − `qp_corridor_margin`). Keep path jerk (j + v³·dκ_ref/ds) within ±0.9 times the maximum LCC jerk. Curve cutting emerges when the constraints bind. Solve with ADMM, block-specific ρ (a_y ×10, jerk ×0.1), and a fixed `qp_iters` iteration count. Adapt ρ at most 6 times per cycle, at ⌈`qp_iters`/6⌉ iteration intervals and on the last iteration. The last update stores ρ for the next cycle without refactorization, giving at most 6 KKT factorizations per cycle for any `qp_iters`. Warm-start from the previous cycle. The block-diagonal KKT matrix requires factorization of one 30×30 block. T4 then blends as in technique A, and T10 checks the final path | Section 15 |

For LCC, select the generator at build time with `PP_T7`. The selection is recorded in `pp_version()` (PP-TS-003, PP-TS-031).

| `PP_T7` | Generator | LCC assistance floor (PP-SWR-006) |
|---|---|---|
| `quintic_duration` (default, alias `quintic`) | Technique A | Yes |
| `qp_jerk_admm` (alias `qp`) | Technique C | No. The QP a_y constraint handles PP-SWR-006 |
| `lab` with `PP_T7_LAB=<name>` | Research generator in `research/generators/<name>/`. `pp_version()` also records the source hash | Declared by the generator |

All generators use the `generators/pp_t7.h` contract. Inputs are the reference line, initial state, speed profile, previous path, target offset, recentering flag, FOLLOW flag, start-at-vehicle flag (PP-SWR-039, 040), ObjectList, and VehicleConfig. Outputs are 31 Trajectory points and reference-line samples, including T11. Call `pp_t7_reset` at initialization and when there is no valid forward path. Fixed-size generator state resides in the LCC state. Lab generators add separate prefixed calibration parameters. The technique A duration search and technique C problem construction are in `generators/t7_common.c` for reuse by lab generators. LKA and ELK always use quintics. PP-TS-006 tracks comparison of intervention techniques.

## 11. T8 Offset {#dd-t8}

| Step | Action |
|---|---|
| 1 | Assign objects to lanes using the reference line's boundaries. A large vehicle has width ≥ 2.3 m (Software Requirements Specification Section 4) |
| 2 | Start when TTC until drawing alongside the large vehicle is ≤ `ttc_offset_start`. End `t_offset_hold` after the large vehicle's rear has passed the ego vehicle's front |
| 3 | On each side, measure from the vehicle body (± `vehicle_width`/2 about the lane center) to the nearest edge of the large vehicle within the alongside window. Use the smallest clearance if several vehicles qualify. Hold the last value for `t_offset_hold` |
| 4 | s = (w − `vehicle_width`) / 2. o_lim = max(0, min(`offset_max`, s − `dlc_offset_min`)). Clearance shortfall h = max(0, `gap_truck_min` − clearance), with h > 0 indicating a large vehicle is too close. Consider a vehicle in the opposite lane if it is below the large-vehicle threshold and alongside or has time to drawing alongside ≤ `ttc_offset_start` |
| 5 | Set o per Software Architectural Design Section 6. With one large vehicle, h > 0, and no vehicle in the opposite lane, shift away by ± min(`offset_truck`, o_lim). With one large vehicle and a vehicle below the large-vehicle threshold on the opposite side, use zero. With two large vehicles, balance with (g_T − g_P) / 2. Positive o is leftward. Clamp to [−o_lim, o_lim] and limit the rate of change to `ref_rate` per second |
| 6 | If ObjectList is invalid, return o to 0 at the same rate (PP-SWR-140) |

## 12. T9 Intervention selection {#dd-t9}

Applies only to the LKA/ELK planner. The company's arbitrator selects between the two planners (PP-ASM-022). LKA and ELK each retain their phase, REQUEST timestamp, side, ELK reason, start time of the termination hold, and REQUEST inhibit flag. InterventionStatus publishes `lka_phase` and `elk_phase` per PP-ADR-015.

| Step | Action |
|---|---|
| 1 | Check FunctionRequests timeout from receipt time. After 75 ms, invalidate the path in InterventionStatus and Trajectory (PP-SWR-145) |
| 2 | When a function leaves REQUEST, clear its phase and inhibit flag. On receipt of a new ELK REQUEST, block the request if the front tire has crossed the requested-side marking by more than 0.3 m (PP-SWR-089) |
| 3 | For an ACTIVE intervention, evaluate both DLC values, center offset, v_lat, rear axle center direction of travel relative to the corridor (body heading plus atan(v_y/v)), and absolute added a_y of the applied path at t0. Use the intervention corridor (step 7) with thresholds `d_end`, `v_lat_end`, `heading_end`, and `ay_add_end`. Extrapolate v_y linearly to t0 from the two most recent valid VehicleStateEstimate messages. Set COMPLETED after `T_end_hold` + `T_end_margin` of continuous compliance. The extra hold prevents estimated conditions from triggering before actual conditions are met. Retain the phase until the state leaves REQUEST (PP-SWR-032, 041, 090) |
| 4 | Prioritize ELK over LKA among eligible requests. Both require reliable boundaries under PP-SWR-047. New LKA and lane-marking ELK interventions require a reliable ego-lane marking on `side` that T2 accepted, on a directly observed reference line outside COAST (PP-SWR-092). A new intervention requires valid v_y. If only v_y is lost during intervention, continue sampling the quintic (PP-SWR-046). Cancel when eligibility no longer holds. There is no elapsed-time cutoff |
| 5 | On completion or cancellation, select the next function in the same cycle. If none remains, report NONE and `Trajectory.header.valid = false` (PP-SWR-180). Road-edge ELK still evaluates the corridor using the direct boundary on the tick that receives OFF. Apply T4 blending per PP-SWR-031, 036, 037 |
| 6 | Report NONE when the path is invalid. Block held intervention REQUESTs until the function leaves REQUEST and requests again (PP-SWR-043, 045) |
| 7 | At intervention onset, latch the reference line (center, width, and both boundaries) as the intervention corridor. Transform it each cycle using ego-motion. If the new hazard-side boundary differs from the corridor by at most `corridor_tol`, move the corridor toward the current reference line with time constant `corridor_tau`. If it shifts toward the vehicle by more than `corridor_tol` and persists for `corridor_toward`, update four times faster. For an outward shift, hold the previous corridor until the boundary stays outside for `T_confirm`. If the opposite boundary has also moved, converge to the reference line with `corridor_tau`. Otherwise move toward the new boundary at `ref_rate`. Reset the `T_end_hold` counter in cycles pending boundary confirmation (PP-SWR-093, 094 and PP-ADR-019). Cancel if the lane model reports a lane change |

The result matches the intervention state table in Software Architectural Design Section 5.1. Unit tests cover each table cell.

## 13. T10 Feasibility and limits {#dd-t10}

| Step | Action |
|---|---|
| 1 | Across the 31 points: a_y = v²·κ; added a_y = a_y − v²·κ_ref; jerk = time derivative of a_y, averaged over 0.5 s; `front_wheel_angle` = atan(`wheelbase`·κ); steering wheel rate = `steering_ratio` × rate of change of wheel angle |
| 2 | If the active function or VehicleConfig limits are exceeded, clip κ to the limit and reintegrate d(t). Keep a_y ≥ aysmax − `epsilon_ay` when the required a_y exceeds aysmax (PP-SWR-006) |
| 3 | Set `lateral_limit_reached` when the maximum required a_y within the visible range is > aysmax + `delta_ay`; clear it when < aysmax − `delta_ay`. The condition must hold on consecutive cycles for `T_flag` / 2 |
| 4 | For LateralLimits, κ_max is the largest magnitude of κ(s) within the visible range. `v_max` = √(function's a_y limit / κ_max). `distance` is s at κ_max |

- For LCC, run step 2 twice, on the candidate before T4 step 4 and on the published path afterward. A convex combination of feasible paths is feasible, so the second pass handles only changes in speed. T10 preserves continuity after blending (PP-TS-003).
- Step 2 also clips curvature at point 0 while retaining its position. Jerk is clipped at each 0.1 s step, stricter than the requirement's 0.5 s average. Each limit has a relative margin of 10⁻⁶ to prevent the published float32 value from exceeding it.
- Steps 3 and 4 run only for LCC (LccStatus, LateralLimits). LKA/ELK runs steps 1 and 2 and sets InterventionStatus `lateral_limit_reached` when step 2 clips the path.
- For LCC, the step 2 a_y limit is aysmax + `ay_margin_hwa` (PP-SWR-001, PP-TS-020). The step 3 flag and step 4 `v_max` still use aysmax.
- Steps 3 and 4 use the greater curvature of the camera reference line and T5 as a conservative input for the flag and `v_max` sent to the longitudinal module. The path still follows the T5 curvature.

## 14. T11 Output {#dd-t11}

- Sample at t_k = 0.1·k, k = 0…30; obtain s(t) by integrating v(t).
- Convert (s, d) to (x, y, yaw, κ) in `base_link` using the Frenet-to-Cartesian formulas from Werling (2010).
- `heading_rate` = v·κ; `lateral_velocity` = ḋ; `front_wheel_angle` as specified in T10; `rear_wheel_angle` = 0.
- Set `observed_horizon_s` to the time when path x exceeds the reference line's `view_end`, interpolating linearly between points. Use 3 s if the entire path stays in range (PP-SWR-018).
- Set `header.stamp_us` = t0 and increment `counter` by 1.
- Set `planner_id`. LCC publishes Trajectory, LccStatus, and LateralLimits. LKA/ELK publishes Trajectory and InterventionStatus. Record computation time and log any overrun beyond `t_budget`.

## 15. Algorithm-level calibration parameters {#dd-calibration}

Supplement to Software Architectural Design Section 11; use the same sweep method (Software Qualification Test Specification, P1).

| Parameter | Unit | Initial value | Sweep range | Unit |
|---|---|---|---|---|
| `imu_filter_delay` | ms | 0 | Measure on the vehicle | T1 |
| `tau_mem` | s | 2.0 | 0.5–5.0 | T2 |
| `sigma_mem0` | m | 0.05 | 0.03–0.1 | T2 |
| `q_mem` | m²/s | 0.001 | 0.0002–0.005 | T2 |
| `parallel_max` | rad | 0.008 | 0.005–0.015 | T2 |
| `width_dev_max` | m | 0.3 | 0.2–0.5 | T2 |
| `cont_margin` | — | 0.9 | 0.7–1.0 | T4 |
| `stitch_soft_min` | m | 0.02 | 0–0.05 | T4 |
| `q_kappa` | 1/m³ | 1·10⁻⁹ | 1·10⁻¹⁰–1·10⁻⁸ | T5 |
| `sigma_r` | rad/s | 0.002 | 0.001–0.005 | T5 |
| `sigma_kappa_min` | 1/m | 1·10⁻⁴ | 5·10⁻⁵–5·10⁻⁴ | T5 |
| `T_hwa` | s | 3.0 | 2.0–4.0 | T7 |
| `T_max` | s | 5.0 | 4.0–8.0 | T7 |
| `intervention_T_step` | s | 0.25 | 0.1–0.5 | T7 A |
| `intervention_T_max` | s | 10.0 | 5.0–10.0 | T7 A |
| `recenter_done` | m | 0.1 | 0.05–0.2 | T7 |
| `d_sample_span`, `d_sample_step` | m | 0.3; 0.05 | 0.2–0.5; 0.025–0.1 | T7 B |
| `T_set` | s | 1.5 to 4.0, in steps of 0.5 | — | T7 B |
| `w_jerk`, `w_time`, `w_dev`, `w_cons` | — | 1; 0.1; 1; 1 | 0.1–10 per weight | T7 B |
| `qp_w_jerk`, `qp_w_dev`, `qp_T_ramp` | —; —; s | 1; 0.3; 1.0 | 0.3–3; 0.1–3; 0.5–2 | T7 C |
| `qp_w_term_d`, `qp_w_term_v` | — | 10; 10 | 0–50 | T7 C |
| `qp_w_comfort`, `qp_w_corridor` | — | 5; 500 | 1–50; 100–5000 | T7 C |
| `qp_w_cont` | — | 200 | 0–2000 | T7 C |
| `qp_a_comfort` | m/s² | 2.0 | 0–2.5 (0 penalizes a_y² directly) | T7 C |
| `qp_ay_margin` | — | 1.0 | 0.95–1.0 | T7 C |
| `qp_corridor_margin` | m | 0.3 | 0.1–0.5 | T7 C |
| `qp_iters`, `qp_rho0` | — | 150; 1.0 | 75–300; 0.1–10 | T7 C |
| `trail_n` | points | 128 | 100–256 | T12 |
| `trail_spacing` | m | 0.5 | 0.25–1.0 | T12 |
| `trail_fit_max` | m | 0.4 | 0.3–0.6 | T12, RMS fit error |
| `follow_dist_margin` | m | 0.5 | 0–2 | T12, margin below the 30 m limit in M5 |
| `exist_min` | — | 0.5 | 0.3–0.8 | T12, treat the lead vehicle as absent below this threshold |
| `corridor_tol` | m | 0.15 | 0.1–0.3 | T9 step 7, hazard-side deviations up to this threshold count as the same boundary |
| `corridor_tau` | s | 0.5 | 0.25–1.0 | T9 step 7, filter lane-model noise during intervention |
| `corridor_toward` | s | 0.15 | 0.1–0.3 | T9 step 7, require three camera frames to confirm inward movement |

T12 requires `trail_n`·`trail_spacing` ≥ 50 m, the maximum lead-vehicle gap (V2), so the trail covers the distance from ego to lead.

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 0.3 | 2026-11-10 | Notes on T1 through T8 and a table of candidate techniques |
| 1.0 | 2026-11-10 | Rewritten as the Software Detailed Design, baseline BL1: algorithms for 11 units, code structure, and algorithm-level calibration parameters |
| 1.1 | 2026-11-10 | Moved the implementation to C11 (PP-ADR-013), with `planner/src/*.c` modules, message types from `interfaces/c/`, and a calibration struct generated at build time |
| 1.2 | 2026-11-10 | T6 is internal to the planner (PP-ADR-014) |
| 1.3 | 2026-11-11 | Implementation notes on `pp_math.c` and double precision. T2 stores boundaries, accepts changes after `T_confirm`, and follows the previous reference line even when the lane model is invalid. T4 uses Hermite interpolation and blends Cartesian points. T5 floors camera variance, updates only on new frames, and refits c2 and c3. T7 defines recentering start and end and uses `ay_add_max_hwa` and `jerk_target_hwa` as targets. T10 clips point 0, adds a float32 margin, and uses the larger curvature for the flag and LateralLimits. Added `sigma_kappa_min` and `recenter_done` |
| 1.4 | 2026-11-11 | T2 accepts a new position only after it is stable for `T_confirm`. After acceptance, an edge returning to the old position within `T_confirm` is accepted immediately |
| 1.5 | 2026-11-11 | Reworked T7 C as a unified condensed QP solved by ADMM (PP-TS-003). Added T7 C calibration and build-time technique selection |
| 1.6 | 2026-11-11 | T7 C uses `qp_w_cont` for continuity with the previous path, and T4 still blends. Added the T11 a_y formula, the PP-SWR-006 a_y band, jerk constraints, and ρ per row block. Set `qp_ay_margin` to 1.0. T8 uses clearance to large vehicles and `gap_truck_min`. T7 C shifts the previous path by the latest offset change |
| 1.7 | 2026-11-12 | T7 uses quintic paths for LKA and ELK in both builds. T9 tracks separate phases, applies PP-SWR-145 at the output, and reselects a function in the same cycle on completion or cancellation |
| 1.8 | 2026-11-12 | T4 step 4 considers only the path within the view range (Software Requirements Specification 1.9, PP-TS-014). T11 adds `observed_horizon_s` |
| 1.9 | 2026-11-13 | T1 step 1 rejects out-of-range LongitudinalPlan messages (PP-SWR-156) |
| 1.10 | 2026-11-13 | For LKA and ELK, T7 searches the quintic duration grid up to `intervention_T_max` (Section 15) in place of the remaining portion of 10 s. T9 step 4 stops canceling after 10 s (PP-SWR-083 obsolete, PP-TS-016) |
| 1.11 | 2026-11-13 | Per PP-TS-017 V2, T4 step 2 uses the measured state during override and in the first cycle afterward. Step 5 skips blending during override. T7 targets the current vehicle offset during override, then returns to center over `T_recenter` (PP-SWR-039, 040 and PP-PR-032) |
| 1.12 | 2026-11-14 | LKA and ELK candidates meet the limits when T10 step 2 does not clip the path. T10 clips jerk at each 0.1 s step, which is stricter than the 0.5 s average. A clipped path ends misaligned with the lane and jumps at long range between cycles (PP-PR-041). T9 step 4 references PP-SWR-092 for starting LKA and lane-marking ELK (PP-PR-038) |
| 1.13 | 2026-11-14 | T2 adds a shape check for each frame. Compare two frames at 50% and 75% of their overlapping view using `k_jump` and coefficient variances. PP-TS-001 selected shape check J0 (20261114-1857-study-PP-TS-001-13913da) because c0 alone misses wrong curvature (F06). Affects PP-SWR-121, 122, 125, and T2 |
| 1.14 | 2026-11-14 | T1 step 1 checks the pub/sub counter per AUTOSAR E2E Profile 5 and retains the latest usable message. Treat `valid = false` as message loss. See PP-PR-035. Affects PP-SWR-129 and 130 |
| 1.15 | 2026-11-14 | For HWA, T10 step 2 clips the candidate before T4 step 4, then rechecks the published path. PP-TS-003 selected V0b (20261114-1934-study-PP-TS-003-272a711) because T10 after T4 broke continuity in curves at aysmax (PP-PR-005, 006). Affects PP-SWR-100 through 102, 001, T4, and T10 |
| 1.16 | 2026-11-14 | In T2, when a candidate is pending, a frame closer to the candidate than to the stored boundary counts toward the candidate. PP-PR-048 found that an incorrect shape lasting less than `T_confirm` could pass the old memory check and leave no prior position for R2 (F06 c). Affects PP-SWR-121, 122, 125, and T2 |
| 1.17 | 2026-11-14 | T2 step 4 coasts on the previous reference line before inferring lane center from outer boundaries if an ego-lane marking fails consistency. PP-PR-052 found that one noisy frame caused inference and canceled LKA (G01 on S4c). Affects PP-SWR-047, 030, and T2 |
| 1.18 | 2026-11-14 | Replace the T2 rule from 1.16. Accept a frame consistent with memory when a candidate is pending and retain the preceding memory as the prior position for R2. With temporally correlated noise, the 1.16 rule rejected consistent frames and delayed ELK onset by 0.8 s (PP-PR-055, S12 c). Affects PP-SWR-121, 122, 125, 088, and T2 |
| 1.19 | 2026-11-16 | T4 step 4 uses the SRS 1.21 limits for λ (0.2 m, 0.02 rad, 0.0012 1/m). Change `cont_margin` from 0.9 to 0.225, range 0.2–1.0, retaining the previous blend limits of 0.045 m, 0.0045 rad, and 0.00027 1/m. The mentor relaxed PP-SWR-100 through 102. A run with higher blending limits is still pending |
| 1.20 | 2026-11-16 | T4 step 4 uses a single λ for the entire path based on the SRS 1.22 limits for 0–1 s. Return `cont_margin` to 0.9, range 0.7–1.0. Supersedes 1.19 because PP-SWR-100 through 102 now use three segments. Per-segment blending is option V4 in PP-TS-019 |
| 1.21 | 2026-11-16 | T4 step 2 adds a soft reset and blends the previous path with the measured state by deviation. Add `stitch_soft_min` in Section 15. T4 step 4 retains one λ. PP-TS-021 V7 (20261116-1748-study-PP-TS-021-8726b80) found that binary reset leaves the vehicle just below `stitch_reset` (PP-PR-056) or switches the path each cycle at small thresholds. Affects PP-SWR-100, 051, target 050, and PP-ADR-004 |
| 1.22 | 2026-11-17 | T2 retains the prior position until its ego-motion-transformed view no longer reaches the vehicle. PP-PR-057 found that under the previous `T_confirm` rule, a fault lasting 2 · `T_confirm` expired the prior position one cycle before the correct geometry returned (F06 d). Affects PP-SWR-121, 122, 125, and T2 |
| 1.23 | 2026-11-17 | T2 step 2 uses only the marking that gives the center closer to the previous center when width is outside 2.5–5.5 m. PP-PR-057 found that accepting a misdetected marking after `T_confirm` pulled the lane center midway between markings 7 m apart (F03 a, 2 s). Affects PP-SWR-060, 122, and T2 |
| 1.24 | 2026-11-17 | T4 step 5 skips blending in the first cycle of every LKA or ELK intervention. Initialize at the measured state with curvature from yaw rate (T6). See PP-PR-062 and SRS 1.23. Affects T4, T7, and T9 |
| 1.25 | 2026-11-17 | T4 step 4 divides each point's deviation by its time-section factor (1, 2, 4) before computing λ. One λ still applies to the whole path. PP-TS-022 V1 (20261117-1315-study-PP-TS-022-d2e7d27) found slow recovery from distant paths in F06 d because the 0–1 s limit constrained the far segment. Affects PP-SWR-100 through 102, 051, and T4 |
| 1.26 | 2026-11-18 | Split into two planners (PP-ADR-016). Section 3 assigns units and adds T12 (Section 5.1, lead-vehicle following, PP-ADR-018). T9 becomes Intervention selection, removes the HWA branch, and adds the corridor as step 7 (PP-ADR-019). T4 starts LCC from the measured state during LKA or ELK REQUEST. T7 returns LKA and ELK to lane center with samples on the corridor. T8 uses `offset_truck` and inhibits offset for traffic on the opposite side. T10 and T11 are per planner. Section 15 adds `trail_n`, `trail_spacing`, and `trail_fit_max`. Reason is the mentor's product change on 18 November (SRS 1.24). Affects PP-SWR-039, 040, 055, 065, 066, 093, 094, 170 through 178, 180, and 181 |
| 1.27 | 2026-11-18 | Align with the two-planner implementation. Section 3 names `selection.c` as the T9 module. T12 records the trail without requiring a matching `target_id`, uses a parabolic virtual reference line with anchors along lead `heading`, and evaluates M2 on RMS (`trail_fit_max` = 0.4 m). Add `exist_min` and `corridor_tol`. End-to-end simulation found that maximum error and cubic terms repeatedly interrupted FOLLOW with 0.25 m lead position noise. Affects calibration.yaml and PP-SWR-172 (lead changes still end FOLLOW per M6) |
| 1.28 | 2026-11-18 | T7 uses two-phase LKA and ELK paths (PP-ADR-021). T9 step 3 adds `T_end_margin` and step 7 filters noise with `corridor_tau` and `corridor_toward`. If T12 reference-line memory has expired, coast on the current following path after exiting FOLLOW. Step 1 preserves the trail buffer through a bad LeadTarget frame. See PP-TS-026 and PP-PR-070, 071, 072 |
| 1.29 | 2026-11-23 | T10 limits LCC path a_y to aysmax + `ay_margin_hwa`. The flag and `v_max` still use aysmax. See PP-TS-020 V1a and SRS 1.26 |
| 1.30 | 2026-11-23 | Section 3.1 adds per-unit interfaces (responsibility, inputs, outputs, state, calibration parameters, and scheduling) and two parameter types, as required by step 2.2 of the company development process |
| 1.31 | 2026-11-23 | T7 adds a two-speed return to center for ELK triggered by adjacent-lane traffic and adds `d_return_object` (PP-TS-030 V2) |
| 1.32 | 2026-11-23 | Sections 2 and 10 use `generators/pp_t7.h` for LCC T7, add `PP_T7` values, and make the PP-SWR-006 floor a generator property. Golden PP-T7 outputs match bit for bit (PP-TS-031 phase 1) |
| 1.33 | 2026-11-23 | Section 10 adds FOLLOW and start-at-vehicle flags and ObjectList to the T7 contract, with shared logic in `generators/t7_common.c`. Behavior is unchanged (PP-TS-031 phase 2) |
| 1.34 | 2026-11-24 | T7 technique C adapts ρ at intervals of ⌈`qp_iters`/6⌉ iterations and includes the last iteration. Previously it used a 25-iteration interval and skipped the final iteration, so ρ stayed fixed when `qp_iters` ≤ 25. Technique A is unchanged (PP-TS-031 workstream A) |
| 1.35 | 2026-11-24 | In the last iteration, T7 technique C only stores ρ. The next cycle always refactorizes the KKT matrix. At most 6 factorizations per cycle. The solution is unchanged |
| 1.36 | 2026-11-26 | T9 step 3 measures heading using direction of travel (PP-TS-032). T12 step 3 measures M1 over 0–1 s (PP-PR-074) and step 6 accumulates M5 distance (PP-TS-033). T7 keeps the fast return within jerk limits (PP-PR-084) and limits curve preview (PP-PR-087) |
| 1.37 | 2026-11-26 | T12 step 6 and Section 15 add `follow_dist_margin` (PP-PR-091) |
