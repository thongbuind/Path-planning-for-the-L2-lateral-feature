# Software Architectural Design

| Item | Content |
|---|---|
| Document ID | `PP-SAD` |
| Version | 1.18 |
| Status | BL1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-26 |

## 1. Purpose and scope {#design-scope}

- **Purpose.** Describe how the LCC and LKA/ELK planners meet the Software Requirements Specification. Covers architecture, execution cycle, component design, and calibration parameters.
- **Scope.** Reference line, intervention selection, LCC paths including lead-vehicle following, LKA and ELK intervention paths, termination conditions, input fault handling, and interfaces with the longitudinal module and arbitrator.
- **Out of scope.** The company's arbitrator selects between the planners (PP-ASM-022).

## 2. References {#design-references}

| Document | Use |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Requirements, performance targets, and calibration parameter limits |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=en) | Schemas for all inputs and outputs |
| [Architecture Decision Records](report.html?doc=path-planner-architecture-decision-records&lang=en) | PP-ADRs: alternatives considered and rationale |
| [Software Detailed Design](report.html?doc=path-planner-software-detailed-design&lang=en) | Detailed algorithms (T1 … T11) |
| [ADAS Function Specification](report.html?doc=adas-function-specification&lang=en) | When LCC, LKA, and ELK are requested |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en) | Simulator, stubs, and test cases |
| Apollo (Baidu), trajectory stitching; Werling et al. (2010), Frenet | Path stitching and path planning coordinates |

## 3. Architecture {#planner-cycle}

### 3.1 Components {#design-components}

Both planners run independently each cycle and have separate runtime state (PP-ADR-016). The company's arbitrator selects one planner's path (PP-ASM-022).

| Planner | Function | Planner-specific inputs | Output |
|---|---|---|---|
| LCC planner | LCC | ObjectList, LeadTarget | Trajectory, LccStatus, LateralLimits |
| LKA/ELK planner | LKA, ELK | — | Trajectory, InterventionStatus |

Both receive LaneModel, CAN, VehicleStateEstimate, EgoMotionQuery, FunctionRequests, LongitudinalPlan, and VehicleConfig. The Planner column below identifies where each component runs.

| Component | Planner | Responsibility | Input | Output |
|---|---|---|---|---|
| Input check | Both | Check valid flag, counter, CRC, timeout, and age. Treat invalid messages as not received | All inputs | Checked inputs and validity flags |
| Latency compensation | Both | Transform the lane model from capture time to t0 using ego-motion (PP-ADR-002) | LaneModel, EgoMotionQuery | Lane model at t0 |
| Reference line | Both | Check boundary consistency, select reliable boundaries, and construct the lane center and boundaries (Section 4) | Lane model at t0, yaw rate, speed, previous path | Reference line and free space on each side |
| Lead trail | LCC | Record the lead-vehicle trail and generate a virtual reference line for following (Section 6.3) | LeadTarget, LongitudinalPlan, ego-motion | Virtual reference line |
| Intervention selection | LKA/ELK | Select the function in control and the intervention phases (Section 5) | FunctionRequests, validity flags | `active_function`, `lka_phase`, `elk_phase` |
| Path generation | Both | LCC path (Section 6) or intervention path (Section 7) in Frenet coordinates | Reference line, vehicle state, LongitudinalPlan, and ObjectList (LCC only) | Candidate path |
| Stitching and continuity | Both | Stitch to the same planner's previous path and check PP-SWR-100 through 102 (Section 9) | Candidate path, previous path | Stitched path |
| Feasibility | Both | Check a_y, jerk, steering angle, and steering rate against function limits; clip when exceeded (Section 9) | Stitched path, VehicleConfig | Final path, `lateral_limit_reached` |
| Output | Both | Convert to `base_link`, sample 31 points, and publish | Final path, state | LCC planner: Trajectory, LccStatus, LateralLimits. LKA/ELK planner: Trajectory, InterventionStatus |

### 3.2 Cycle sequence {#planner-sequence}

The cycle begins at tick t0, every 25 ms. t_c is the computation time. Both planners run in the same cycle and the Planner rows apply to both.

| # | Time | From → to | Contents | Requirement |
|---|---|---|---|---|
| 1 | t0 | Scheduler → Planner | Cycle tick | PP-SWR-010 |
| 2 | t0 | Input check → Planner | Latest checked message for each input (plus ObjectList and LeadTarget for LCC) and LongitudinalPlan from the previous cycle | PP-SWR-126 through 134 |
| 3 | t0 | Planner → Ego-motion | Query motion from the lane model capture timestamp to t0 | PP-SWR-012, 143 |
| 4 | t0 to t0 + t_c | Planner | Latency compensation, reference line, path generation (lane centering or lead-vehicle following for LCC, intervention selection and intervention path for LKA/ELK), stitching, and feasibility | PP-SWR-030, 100 to 102, 110 to 117 |
| 5 | t0 + t_c | Planner → Arbitrator | Trajectory (`header.stamp_us = t0`, `planner_id`) and each planner's LccStatus or InterventionStatus | PP-SWR-010, 011, 012, 019 |
| 6 | t0 + t_c | Arbitrator → Lateral Controller | Trajectory from the selected planner. Outside scope | PP-ASM-022 |
| 7 | t0 + t_c | Planner → ADAS Functions | LccStatus, InterventionStatus | PP-SWR-010 |
| 8 | t0 + t_c | Planner → Longitudinal module | LateralLimits from the LCC planner | PP-SWR-150 |
| 9 | Sau t0 + t_c | Longitudinal module → Planner | LongitudinalPlan, used in the next cycle to avoid a loop within the same cycle | PP-SWR-153 |

**Deadline.** Complete publication in steps 5 through 8 before t0 + `t_budget`. Publish and log an overrun if computation misses the deadline. Consumers use the path timestamp, so a late path retains its original time reference.

### 3.3 Latency chain {#latency-chain}

All latency values are assumptions (Software Requirements Specification Section 6).

| # | Segment | Worst case (ms) | Source | Compensation |
|---|---|---|---|---|
| 1 | Camera capture → Lane Model publication | 120 (PP-ASM-001) | Camera, Lane Model | Planner, using the capture timestamp |
| 2 | Lane Model publication → planner read | 50 (camera 20 Hz) | Camera cadence | Planner, using the capture timestamp; transform between frames using ego-motion |
| 3 | Planner computation and publication | 5 (`t_budget`) | Planner | Lateral Controller, reads the path by its timestamp (PP-ADR-010) |
| 4 | Trajectory transmission | 1 (PP-ASM-007) | Pub/sub | Same as row 3 |
| 5 | Path selection | ? | Arbitrator (company) | Same as row 3 |
| 6 | Wait for controller cycle | 10 (100 Hz) | Controller cadence | Same as row 3 |
| 7 | Controller computation | ? | Lateral Controller | Same as row 3 |
| 8 | EPS actuation | 50 (PP-ASM-014) | EPS | Lateral Controller, selects the point on the path at current time plus actuation latency |
| 9 | Yaw rate: IMU → planner, song song | 5 + unknown filter latency (PP-ASM-003, 004) | CAN, filter | No compensation; planner tolerates up to 50 ms (PP-SWR-138) |
| 10 | FunctionRequests → planner, song song | 45 (PP-ASM-006) | Pub/sub, planner cadence | No compensation; respond within one cycle (PP-SWR-038) |

Worst-case latency from camera to wheel is 236 ms (rows 1 through 8, excluding 5 and 7). The planner compensates for the first 170 ms and the Lateral Controller compensates for 66 ms downstream of the planner (PP-ASM-017). Arbitrator latency is unknown. The Lateral Controller can compensate for it using the path timestamp.

## 4. Reference line {#reference-line}

| Situation | Design | Related items |
|---|---|---|
| L1 and R1 are both reliable | The lane center is the mean of the two polynomials | PP-SWR-050 |
| One marking is lost | Offset the remaining marking by half the stored lane width | PP-SWR-123 |
| Both ego-lane markings are lost, but other reliable boundaries remain | Infer the lane center from L2, R2, and road edges. Offset each boundary by its memorized distance to lane center and combine the estimates by variance. Update those distances only when both ego-lane markings are reliable. Only LCC can steer using the inferred lane center | PP-SWR-047, 147, 148; PP-ADR-011; T2 |
| Both ego-lane markings lost, no other boundary remains, and an eligible lead vehicle is present (LCC only) | Follow the lead vehicle for up to 30 m in `lcc_mode = FOLLOW` (Section 6.3). Defer `T_coast` | PP-SWR-124, 170 through 177. PP-ADR-018 |
| No reliable boundary or lead-vehicle following | Follow the previous path transformed into the new `base_link` for up to `T_coast`, then set `path_valid = false` | PP-SWR-124; PP-ADR-009 |
| Original lane center | T2 retains the last reference line with reliable L1 and R1 and transforms it using ego-motion. Use it to evaluate following entry and maintenance conditions | PP-SWR-170 through 172 and T12 |
| Boundary consistency check | Lane model does not publish a c0 jump flag (PP-ASM-009). Check each boundary at two time scales. Frame by frame: compare to the previous frame's boundary transformed by ego-motion; a difference above `k_jump`·σ indicates a jump or misidentified marking. Slow scale: check parallelism of the two boundaries (differences in c1 and c2) and width against the stored width. Discard an inconsistent boundary, anchor the lane center to the other boundary, and do not update the stored width. Accept a genuine change to the lane when both boundaries confirm it over `T_confirm` | PP-SWR-060, 121, 122; PP-ADR-006 |
| Lane widening (emergency lane, branch, or added lane) | The slow check detects the widening boundary; anchor the lane center to the stable boundary | PP-SWR-060 |
| c0 jump | Stitch to the previous path and rate-limit the center shift | PP-SWR-121 |
| Incorrect c2 at long range | Fuse camera c2, curvature r/v, and path history using weights | PP-SWR-125; T5 |
| Lane model switches lanes | Switch the reference line to the new lane and stitch the path | PP-SWR-061 |
| Insufficient free space | If free space on each side is < `free_space_min`, set `lane_too_narrow = true` | PP-SWR-063 |

### 4.1 Residual lane model noise {#design-noise}

Three layers use the planner's own path as a reference, without filtering the sensors again (PP-ADR-007):

| Layer | Design |
|---|---|
| Start from the previous path | The new path starts at the state from the previous cycle's path, so noise in one frame changes only the farther portion of the path |
| Rate-limit reference changes | The lane center followed by the path can shift by at most `ref_rate` |
| Penalize jerk | Select a path with low jerk so it does not follow small, rapid fluctuations |

The trade-off is slower response when the lane actually changes. The Software Qualification Test Specification measures both oscillation and lag at curve entry.

### 4.2 Path initial state {#design-initial-state}

- Trajectory stitching (PP-ADR-004) starts the new path at the corresponding point on the previous path. As vehicle deviation increases, shift the start toward the measured state. Use only the previous path below `stitch_soft_min`, only the measured state at or beyond `stitch_reset`, and a gradual blend between them.
- At LKA or ELK onset, use the measured state including vehicle curvature (PP-SWR-080, 049). Skip blending with the previous path in the first cycle (PP-SWR-031).
- The LCC planner starts from the measured state without blending while `driver_override` is set or LKA or ELK is in REQUEST, and in the first cycle afterward. The arbitrator can select the LCC path at any time, so it must be available from the actual vehicle position (PP-SWR-039, 040).
- The planner calculates the measured lateral state (d0, heading error, v_lat) from its own inputs (PP-ADR-014). The ADAS Functions module uses the same formulas independently.

## 5. Intervention selection {#design-arbitration}

This section applies only to the LKA/ELK planner. The company's arbitrator selects between LCC and LKA/ELK paths (PP-ASM-022).

- Each cycle, select the highest-priority function in REQUEST (ELK > LKA). Treat OFF, UNAVAILABLE, FAULT, and STANDBY as no request (PP-SWR-030).
- The planner decides when to end the intervention without waiting for the ADAS Functions module (Section 7.1).
- Hold COMPLETED separately for LKA and ELK. Each function accepts a new intervention only after its state leaves REQUEST and then returns to it (PP-SWR-034, 041).
- With no request, set `active_function = NONE` and `Trajectory.header.valid = false` (PP-SWR-180).
- If FunctionRequests times out, set `active_function = NONE` and `path_valid = false` (PP-SWR-145).
- When the driver overrides, the ADAS Functions module cancels LKA and ELK and sets `driver_override` in the same message. For solid markings, LKA is requested before ELK, so both functions may be in REQUEST at once.

### 5.1 Intervention state {#arbitration-states}

The state is `active_function` in InterventionStatus. Each cell gives the next state and planner action. A dash indicates no change or no applicable transition.

| Event | In NONE | In LKA | In ELK | Requirement |
|---|---|---|---|---|
| LKA enters REQUEST | → LKA if v_y is valid and the lane center is not inferred | — | Remain in ELK | PP-SWR-030, 031, 047, 080, 144 |
| ELK enters REQUEST | → ELK if v_y is valid and a lane boundary meets PP-SWR-047 | → ELK. Start the path from the measured state | — | PP-SWR-030, 031, 047, 144 |
| The intervening function leaves REQUEST, including during driver override | — | Select per 030 from the current state. If no candidate remains, set NONE and `Trajectory.header.valid = false` | Same as LKA | PP-SWR-030, 036, 037, 180 |
| Termination conditions hold for `T_end_hold` | — | Set `lka_phase = COMPLETED`. Select again per 033 | Set `elk_phase = COMPLETED`. Select again per 033 | PP-SWR-032, 033, 041 |
| `driver_override` is set | No intervention path | Request canceled. Follow the leave-REQUEST row | Same as LKA | PP-SWR-036, 037 |
| Lane center can only be inferred from boundaries outside the ego lane | — | → NONE | Same as LKA. Road-edge ELK may use a corridor defined by an eligible direct boundary | PP-SWR-047 |
| VehicleStateEstimate is invalid | Do not start LKA or ELK | Continue the intervention path until it ends | Same as LKA | PP-SWR-046, 144 |
| FunctionRequests times out | `path_valid = false` | → NONE; `path_valid = false` | Same as LKA | PP-SWR-145 |
| Path is invalid: `T_coast` expires or IMU, speed, steering angle, or ego-motion is faulty | `path_valid = false` | → NONE; `path_valid = false` | Same as LKA | PP-SWR-043, 124, 142, 143 |
| Inputs recover after the path was invalid | Path becomes valid from the actual vehicle state. LKA and ELK require a new REQUEST | Cannot occur | Cannot occur | PP-SWR-044, 045 |

## 6. LCC path {#design-hwa}

| Responsibility | Design | Related items |
|---|---|---|
| Track the lane center | Follow the reference line through the three layers in Section 4.1 | PP-SWR-050, 051 |
| Curve requiring more lateral acceleration than aysmax allows | The path is less curved than the road, with a_y ≥ aysmax − `epsilon_ay`. Set `lateral_limit_reached` using `delta_ay` and `T_flag`. Send `v_max` to the longitudinal module to slow down before the curve | PP-SWR-005 to 007, 151 and targets 008, 064 |
| Recenter on activation | Quintic segment of duration `T_recenter` from the vehicle state, with LCC still active. Also used after driver override or after LKA and ELK leave REQUEST | PP-SWR-039, 040, 052; target 002, 053 |
| Both ego-lane markings are lost | Use the lane center inferred from other boundaries. If none remains, follow the lead vehicle (Section 6.3) | PP-SWR-147, 148, 170 |
| Offset the center near a large vehicle | Assign objects to lanes using the reference line. Start when time to drawing alongside ≤ `ttc_offset_start` and return `t_offset_hold` after the rear of the large vehicle passes. Offset toward the opposite lane only if no vehicle there is alongside or about to draw alongside. Return the offset to zero on loss of ObjectList | PP-SWR-055, 056, 058, 065, 140; target 059 |
| Offset magnitude | Use the formula below (PP-ADR-008). For one large vehicle, `offset_truck` = 10 cm. For two, balance clearances | PP-SWR-051, 055, 056, 066; target 057 |
| Another vehicle cuts into the lane | This is not ELK. The lateral module offsets the center using the same formula; the longitudinal module selects that vehicle as its target | PP-SWR-055, 056 |
| Narrow lane | Use the same formula. The offset falls to 0 as free space becomes small; report `lane_too_narrow` when free space is insufficient | PP-SWR-063 |

**Center offset for any lane width and vehicle width.**

- Free space on each side when centered: s = (W_lane − W_vehicle) / 2, where W_vehicle is `vehicle_width` from VehicleConfig.
- The clearances g_L and g_R are measured from the centered vehicle's body to the nearest edge of the large vehicle on each side. A side without a large vehicle has no g value. Lane boundaries and road edges do not pull the path toward that side.
- Clearance shortfall is h = max(0, `gap_truck_min` − g). Consider an offset when h > 0.
- A vehicle that is below the large-vehicle threshold and is alongside or about to draw alongside in the opposite adjacent lane inhibits offset (Software Requirements Specification Section 4). The mentor permits offset only when there is no approaching vehicle in that lane.
- A positive offset o points left.

| Situation | o |
|---|---|
| Exactly one large vehicle on the right, h_P > 0, and no vehicle in the left lane alongside or about to draw alongside | + min(`offset_truck`, o_lim) |
| Exactly one large vehicle on the left, h_T > 0, and no vehicle in the right lane alongside or about to draw alongside | − min(`offset_truck`, o_lim) |
| Large vehicle with h > 0 on one side and a vehicle below the large-vehicle threshold alongside or about to draw alongside on the other | 0 |
| Large vehicles on both sides, with at least one h > 0 | (g_T − g_P) / 2 |
| No large vehicle, or all h = 0 | 0 |

- Offset limit is o_lim = max(0, min(`offset_max`, s − `dlc_offset_min`)). Clamp o to [−o_lim, o_lim]. Any offset in the table is away from the large vehicle with the least clearance (PP-SWR-056). The two-vehicle case retains the previous clearance-balancing rule and is the only case still limited by `offset_max`.

### 6.1 Interface with the longitudinal module {#acc-stub}

Lateral and longitudinal planning use separate modules that exchange constraints (PP-ADR-001). The Interface Control Document defines the schema; the [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en#sim-acc) defines the longitudinal stub.

- The planner sends LateralLimits: `v_max` based on the maximum visible curvature and the distance to it, so the longitudinal module can slow the vehicle before a curve.
- The path uses v(t) and a(t) from the previous cycle's LongitudinalPlan. If it is missing or timed out, hold the current speed constant with acceleration set to 0. The path remains valid (PP-SWR-153 to 155).

### 6.2 Speed strategy in curves {#curve-strategy}

R171 5.3.7.1.1.1 requires speed to be adjusted to curvature. R171 5.3.7.1.3 requires the speed selection strategy to be described. The table gives the behavior of the longitudinal stub (Software Qualification Test Specification 4.7). The real longitudinal module must behave equivalently.

| Phase | Starts when | Speed | Path planner | Longitudinal module | Requirement |
|---|---|---|---|---|---|
| Straight or gentle curve | `v_max` ≥ current speed | Cao | Track the lane center. Publish `v_max` and the distance to the point of maximum curvature each cycle | Follow the set speed or the lead vehicle | PP-SWR-150 through 152 |
| Curve detected | `v_max` < current speed | Falling | As in the previous phase. Use v(t) from LongitudinalPlan | Decelerate along the speed envelope. Reach the point of maximum curvature at ≤ v_max·√(1 − 0.3 / aysmax) | PP-SWR-151 through 153 |
| In curve | Vehicle reaches the section of maximum curvature | Low | Track lane center. a_y ≤ aysmax + `ay_margin_hwa` and jerk ≤ 5 m/s³ | Keep speed below the envelope | PP-SWR-001, 003 |
| Limit reached | Required a_y > aysmax due to late detection or insufficient deceleration | Steady | Use less curvature than the road, with a_y ≥ aysmax − `epsilon_ay`. Set `lateral_limit_reached` by the time a front tire touches the marking | Do not accelerate while the flag is set | PP-SWR-005 through 007 |
| Curve exit | Peak required a_y < aysmax | Rising | Clear `lateral_limit_reached` | Accelerate back to the set speed | Target PP-SWR-008 |

### 6.3 Lead-vehicle following {#design-follow}

When both ego-lane markings are lost, the LCC planner first tries the lane center inferred from other boundaries (PP-ADR-011, PP-ASM-027), then lead-vehicle following, then coasting on the previous path for up to `T_coast`. Entry and maintenance conditions are in Software Requirements Specification Section 8.13. The LeadTarget message is in Interface Control Document Section 5.9.

| `lcc_mode` | When | Path reference |
|---|---|---|
| NONE | LCC is outside REQUEST or `path_valid = false` | — |
| LANE | Both L1 and R1 are reliable, or one marking is available with a memorized lane width | Lane center |
| INFERRED | Both markings are lost and another reliable boundary remains | Inferred lane center |
| FOLLOW | Both markings are lost, no other boundary remains, and V1 through V6 and M1 through M6 hold | Lead-vehicle trail |
| COAST | No reliable boundary or lead-vehicle following | Previous path for up to `T_coast` |

Path generation in FOLLOW is specified in Software Detailed Design T12 and PP-ADR-018.

| Step | Action | Related items |
|---|---|---|
| Record the trail | Each cycle with a valid LeadTarget that matches the ACC target, store its center position in a fixed-size ring buffer and transform the trail using ego-motion. Record while markings are still present so the trail is ready at loss | PP-SWR-170 |
| Check conditions | Check V1 through V6 and M1 through M6 each cycle. Measure V3, V4, and M1 relative to the original lane center (PP-ASM-025) | PP-SWR-170 through 172 |
| Virtual reference line | Fit a cubic polynomial to the trail and current lead position and connect from the ego state with a Hermite segment. Extrapolate past the lead using its heading and the trail's final curvature | PP-ADR-018 |
| Path | Generate a quintic to d = 0 on the virtual reference line and apply T4 and T10 with LCC limits. `observed_horizon_s` is the time at which the path reaches the lead vehicle | PP-SWR-018, 175 |
| Exit the mode | If a maintenance condition fails, return to LANE if both markings are back or to COAST otherwise. Stitch through T4 | PP-SWR-172 through 174 |

Appendix A.7 calculates original lane-center error after 30 m.

## 7. LKA and ELK paths {#design-intervention}

| Aspect | LKA | ELK | Related items |
|---|---|---|---|
| Starting point | Measured state at activation (Section 4.2) | Same as LKA | PP-SWR-031, 049, 080 |
| Path profile | For outward drift, arrest drift and then return to center over `T_return`. If the vehicle is already returning, use only the return phase (PP-ADR-021) | Same as LKA. ELK triggered by adjacent-lane traffic returns to center in `T_return_object` | PP-SWR-085, 094 |
| Drift arrest duration | Start from `T_lka` and select based on TLC and a_y limits | Start from `T_elk` and select based on TLC and a_y limits | Target 081, 082 |
| Target | Lane center (d = 0). Termination requires center offset ≤ `d_end` (mentor) | Same as LKA | PP-SWR-032, 084, 085 |
| Boundary tightening | None | Tighten the boundary on the hazard side so the wheels do not cross that marking | PP-SWR-086 |
| Intervention corridor | Latch at onset and update the hazard-side boundary asymmetrically (Section 7.2) | Same as LKA | PP-SWR-093, 094 |
| Intentional lane change with an overtaking vehicle in the adjacent lane | — | Only if the ADAS Functions module requests it under strict conditions; the path returns the vehicle to its original lane. Do not start if the front tire is already more than 0.3 m beyond the marking | PP-SWR-089 |
| Termination | COMPLETED, withdrawal of REQUEST, driver override, or loss of conditions for continuation; no duration cutoff | Same as LKA | PP-SWR-032, 036, 037, 046 |
| Limit | a_y ≤ 3.0; added a_y ≤ 1.5 m/s²; jerk ≤ 5 m/s³ | a_y ≤ 4.0; added a_y ≤ 3.0 m/s²; jerk ≤ 10 m/s³ | PP-SWR-110 through 115 |

LKA and ELK use quintics in all builds. LCC T7 uses a generator selected at build time with `PP_T7` under a common contract (Software Detailed Design Section 10).

### 7.1 Intervention termination {#design-completion}

- Each intervention cycle, check the termination conditions in Software Requirements Specification Section 4, including DLC on both sides, center offset ≤ `d_end` = 10 cm, v_lat ≤ `v_lat_end` = 0.15 m/s (mentor), heading error, and added a_y. Evaluate them against the intervention corridor (Section 7.2). Report COMPLETED for the active function after the conditions hold continuously for `T_end_hold` (PP-SWR-032, 090).
- After COMPLETED, select the next function per Section 5 (PP-SWR-033). If none remains, set NONE and `Trajectory.header.valid = false`. The arbitrator returns the LCC path when LCC is in REQUEST (PP-ASM-022). Otherwise the controller and EPS ramp down torque.

### 7.2 Intervention corridor and boundary jumps {#design-corridor}

The mentor reported that the lane model can show a road edge jumping outward from its actual position. The path first steers the vehicle back into the lane and then pulls it outward. The intervention path is sampled on each cycle's reference line, so a boundary jump shifts both the lane center and the path.

| Condition | Handling |
|---|---|
| Initialization | At LKA or ELK onset, latch the reference line (center, width, and both boundaries) as the intervention corridor. Transform the corridor each cycle using ego-motion |
| Boundary agrees with the corridor | Move the corridor toward the lane-model geometry with time constant `corridor_tau` to prevent noise from steering the vehicle |
| Hazard-side boundary shifts toward the vehicle | Update the corridor quickly for safety once the shift persists for `corridor_toward`, rejecting a single noisy frame |
| Hazard-side boundary shifts outward | Retain the previous corridor until the new position persists for `T_confirm` and the opposite boundary confirms the width. Then move toward the new boundary at `ref_rate` |
| Termination conditions | Evaluate against the corridor and reset the `T_end_hold` counter in any cycle awaiting boundary confirmation |
| Lane model reports a lane change | Cancel the intervention per ADAS Function Specification, edge case 7 |

When the boundary genuinely moves outward as the lane widens, the vehicle still returns toward the previous lane center and stays clear of the marking. See PP-SWR-093, 094, and PP-ADR-019.

## 8. Fault handling {#design-faults}

### 8.1 Lane model {#lane-faults}

| Fault | Handling | Related items |
|---|---|---|
| c0 and c1 noise up to nighttime levels | Three layers in Section 4.1 | PP-SWR-120 |
| c0 jump 0.3–1 m | Check consistency, stitch the path, and rate-limit the center shift | PP-SWR-121 |
| Misidentified adjacent-lane marking | Check consistency and reject the wrong boundary | PP-SWR-122 |
| Hazard-side boundary jumps outward during intervention | Use the intervention corridor with asymmetric updates (Section 7.2) | PP-SWR-093, 094 |
| One marking is lost | Use the remaining marking and stored lane width | PP-SWR-123 |
| Both ego-lane markings are lost | When another reliable boundary remains, infer the lane center for LCC. Otherwise the LCC planner follows an eligible lead vehicle (Section 6.3) or tracks the previous path for up to `T_coast` | PP-SWR-124, 147, 148, 170 |
| Incorrect c2 at long range | Fuse c2 with r/v and path history | PP-SWR-125 |
| Lane model latency | Compensate from the capture timestamp | PP-SWR-012, 131, 133 |

### 8.2 Invalid input {#design-invalid-input}

| Input | Handling | Related items |
|---|---|---|
| LaneModel | Treat as no reliable boundaries remaining | PP-SWR-124 |
| ObjectList | Return the LCC offset to 0. ELK continues because the ADAS Functions module evaluates the adjacent lane | PP-SWR-140, 141 |
| LeadTarget | Inhibit entry into FOLLOW or exit within one cycle if active | PP-SWR-176 |
| IMU, speed, steering angle, ego-motion | Latency compensation and path stitching are unavailable; set `path_valid = false` immediately | PP-SWR-142, 143 |
| VehicleStateEstimate | Do not start a new LKA or ELK intervention; continue one already in progress | PP-SWR-046, 144 |
| FunctionRequests | Treat all three functions as OFF | PP-SWR-145 |
| LongitudinalPlan | Hold current speed constant with acceleration set to 0 | PP-SWR-154, 155 |
| VehicleConfig missing at startup | Do not publish Trajectory | PP-SWR-146 |

### 8.3 Degradation levels {#degradation}

This table summarizes Sections 8.1 and 8.2 by the functionality remaining (R79 Annex 6, 3.4.3, (a) partial operation and (c) removal of the higher-level function). Move down a level only when its condition is met. Return to the preceding level when the condition clears.

| Level | When | System response | Functions remaining | Driver | Requirement |
|---|---|---|---|---|---|
| 0 | Both ego-lane markings are reliable and all required inputs are valid | Compute the lane center from both markings | LCC, LKA, ELK | — | — |
| 1 | One ego-lane marking is lost | Use the remaining marking and the stored lane width | LCC, plus LKA and ELK on the side with the remaining marking | — | PP-SWR-123 |
| 2 | Both ego-lane markings are lost, with a reliable adjacent-lane marking or road edge | Infer the lane center from that boundary | LCC | — | PP-SWR-147, 148 |
| 3 | Both ego-lane markings lost, no other boundary remains, and following conditions met | Follow the lead vehicle for up to 30 m | LCC | Lead-vehicle following warning | PP-SWR-170 through 173 |
| 4 | No reliable lane boundary or lead-vehicle following | Follow the previous path for up to `T_coast` | Function in control | — | PP-SWR-124 |
| 5 | `T_coast` expires, or IMU, speed, steering angle, or ego-motion is invalid | Set `path_valid = false`. The Lateral Controller and EPS ramp torque down to 0 | None | Take over steering | PP-SWR-124, 142, 143 |

## 9. Limits, continuity, feasibility {#design-limits}

| Function | a_y | Added a_y | Jerk | Requirement |
|---|---|---|---|---|
| LCC | ≤ aysmax + `ay_margin_hwa` | ≤ `ay_add_max_hwa` | ≤ 5 m/s³; target `jerk_target_hwa` | PP-SWR-001, 003; target 002, 004 |
| LKA | ≤ 3.0 m/s² | ≤ 1.5 m/s² | ≤ 5 m/s³ | PP-SWR-110, 112, 114 |
| ELK | ≤ 4.0 m/s² | ≤ 3.0 m/s² | ≤ 10 m/s³ | PP-SWR-111, 113, 115 |

- **Feasibility.** Check a_y = v²·κ, jerk, `front_wheel_angle`, and steering wheel rate against VehicleConfig. If limits are exceeded, clip to within the limits and set `lateral_limit_reached` (PP-SWR-005 to 008, 116, 117).
- **Lead-vehicle following.** LCC limits also apply in `lcc_mode = FOLLOW` (PP-SWR-175).
- **Continuity.** Compare the new and previous paths from the same planner over their common time interval, including function transitions. First transform the previous path into the new `base_link` using ego-motion (PP-SWR-100 through 102).
- **Computation time.** Record it every cycle; the simulator assumes `t_budget` (PP-SWR-015; target 016).

## 10. Edge cases {#design-edge-cases}

Numbers follow the Edge cases section of the ADAS Function Specification.

| # | Situation | Planner action | Related items |
|---|---|---|---|
| 1a | LCC is active and ELK is requested | The LKA/ELK planner generates an ELK path and the arbitrator selects it. The LCC planner runs in parallel with a path from the vehicle state. The arbitrator returns to the LCC path when ELK completes | PP-SWR-030, 031, 033, 039, 040 |
| 1b | Another vehicle cuts into the lane | Keep the active function and offset the center. The longitudinal module maintains distance | PP-SWR-055, 056 |
| 2 | LCC enters a curve requiring more than aysmax | Clip the path, set `lateral_limit_reached`, and send `v_max`. Use ELK limits if ELK is requested | PP-SWR-005 to 007, 151 and targets 008, 064 |
| 3 | Driver overrides LCC | The path follows the vehicle position; plan a new path when the driver releases the override | PP-SWR-039, 040 |
| 4 | ELK during an intentional lane change | Return to the original lane within ELK limits, only on a request made under strict conditions | PP-SWR-089, 111 |
| 5 | Request cancelled due to turn indicator | Stop the intervention path and transition per the intervention selection in Section 5 | PP-SWR-036, 037 |
| 6 | Repeated drift from side to side | Generate a new intervention path for each new request, with the same limits | PP-SWR-034, 035 |
| 7 | Lane model switches lanes | Switch the reference line and stitch the path | PP-SWR-061 |
| 8 | c0 jump | Stitch the path and rate-limit the center shift | PP-SWR-121 |
| 11 | Both ego-lane markings lost during intervention | If another reliable boundary remains, return LKA and ELK to NONE. The arbitrator selects the LCC path when LCC is in REQUEST. If no boundary remains, track the previous path for up to `T_coast` | PP-SWR-047, 124 |
| 13b | Stop-and-go traffic at low speed | LCC continues. At 8 m/s the 3 s path covers only 24 m | PP-SWR-054 |
| 14 | FunctionRequests times out | Treat all three functions as OFF | PP-SWR-145 |
| 16 | Driver makes a sudden evasive maneuver; LKA and ELK are suppressed | LCC handles this as driver override | PP-SWR-039 |
| 17 | Both ego-lane markings lost, no other boundary remains, and an eligible lead vehicle is present | The LCC planner enters FOLLOW and tracks the lead-vehicle trail for up to 30 m | PP-SWR-170, 172 |
| 18 | Hazard-side boundary jumps outward during LKA or ELK intervention | Retain the intervention corridor. Accept the new boundary after `T_confirm`. Suspend the termination check while confirmation is pending | PP-SWR-093, 094 |
| 19 | The lead changes lanes or ceases to be the ACC target during following | The LCC planner exits FOLLOW within one cycle. If the markings are still lost, enter COAST and report `path_valid = false` at `T_coast` expiry | PP-SWR-172, 173, 176 |

## 11. Calibration parameters {#design-calibration}

One calibration set for all vehicles. Initial values are starting points. The Software Qualification Test Specification sweeps the ranges and selects the best set. Limits come from Software Requirements Specification Section 7 and the requirements.

| Parameter | Unit | Initial value | Sweep range | Limit | Affected items |
|---|---|---|---|---|---|
| `conf_ego` | — | 0.6 | 0.4–0.8 | 0–1 | PP-SWR-123, 124 |
| `conf_edge` | — | 0.7 | 0.5–0.9 | 0–1 | PP-SWR-047 |
| `conf_inferred` | — | 0.8 | 0.7–0.95 | > `conf_ego` | PP-SWR-047, 147, 148 |
| `T_coast` | s | 1.0 | 0.5–1.0 | ≤ 1 s | PP-SWR-124 |
| `free_space_min` | m | 0.1 | 0–0.3 | ≥ 0 | PP-SWR-063 |
| `delta_ay` | m/s² | 0.2 | 0.1–0.4 | ≥ 0 | Target 008, 064 |
| `epsilon_ay` | m/s² | 0.2 | 0–0.5 | 0–2.5 | PP-SWR-006 |
| `ay_margin_hwa` | m/s² | 0.1 | 0–0.2 | 0–0.3 (PP-SWR-001) | Amount by which LCC path a_y can exceed aysmax to recenter the vehicle. PP-SWR-051, 136 and PP-ASM-029 |
| `T_flag` | s | 0.2 | 0.15–0.5 | > 0 | Target 008, 064 |
| `v_lat_end` | m/s | 0.15 | 0.05–0.15 | ≤ 0.15 (mentor) | PP-SWR-032, 090 |
| `d_end` | m | 0.10 | 0.05–0.10 | ≤ 0.10 (mentor) | PP-SWR-032, 084, 090 |
| `heading_end` | ° | 0.5 | 0.3–1.0 | ≥ 0 | PP-SWR-032, 090 |
| `ay_add_end` | m/s² | 0.2 | 0.1–0.3 | ≥ 0 | PP-SWR-032, 090 |
| `T_end_hold` | s | 0.5 | 0.3–1.0 | ≥ 0 | PP-SWR-032, 090 |
| `T_end_margin` | s | 0.25 | 0–0.3 | 0–0.4 | PP-SWR-032, 090 |
| `T_lka` | s | 1.25 | 1.0–2.5 | > 0 | LKA drift arrest phase. PP-SWR-110, 112, 114 and targets 081, 087 |
| `T_elk` | s | 0.75 | 0.5–2.0 | > 0 | ELK drift arrest phase. PP-SWR-111, 113, 115 and target 082 |
| `T_return` | s | 4.0 | 3.0–5.0 | > 0 | LKA and ELK return-to-center phase. PP-SWR-085, 094 and targets 081, 082 |
| `T_return_object` | s | 1.5 | 1.0–2.5 | > 0 | Fast return segment for ELK triggered by adjacent-lane traffic. PP-SWR-088 |
| `d_return_object` | m | 0.2 | 0.1–0.3 | 0–0.5 | Transition point from fast to slow return. PP-SWR-094 |
| `T_recenter` | s | 3.5 | 2.5–5.0 | Limits in PP-SWR-001, 003 | Target 002, 053 |
| `ay_add_max_hwa` | m/s² | 0.5 | 0.3–1.0 | ≤ 2.8 (PP-SWR-001) | Target 002, 053, 059 |
| `jerk_target_hwa` | m/s³ | 2.5 | 1.5–5.0 | ≤ 5 (PP-SWR-003) | Target 004 |
| `ref_rate` | m/s | 0.1 | 0.05–0.3 | ≥ 0 | Target 050; PP-SWR-093, 120 |
| `stitch_reset` | m | 0.1 | 0.05–0.2 | ≥ 0 | Target 050; PP-SWR-100 |
| `stitch_soft_min` | m | 0.02 | 0–0.05 | ≥ 0 | Target 050; PP-SWR-100 |
| `k_jump` | σ | 3 | 2–5 | ≥ 0 | PP-SWR-121, 122 |
| `T_confirm` | s | 1.0 | 0.5–2.0 | ≥ 0 | PP-SWR-060, 061, 093 |
| `offset_max` | m | 0.3 | 0–0.5 | ≥ 0 | PP-SWR-056 and target 057 (two-large-vehicle case only) |
| `offset_truck` | m | 0.10 | 0.05–0.10 | ≤ 0.10 (mentor) | PP-SWR-055, 066 |
| `gap_truck_min` | m | 1.5 | 1.0–2.0 | > 0 | PP-SWR-055, 056; target 057 |
| `dlc_offset_min` | m | 0.3 | 0–0.5 | ≥ 0 (PP-SWR-051) | Target 057 |
| `ttc_offset_start` | s | 3.0 | 2.0–4.0 | ≥ 0 | PP-SWR-058 |
| `t_offset_hold` | s | 1.0 | 0–2.0 | ≥ 0 | Target 059 |
| `follow_lat_max` | m | 1.0 | 0.6–1.2 | > 0 (mentor, tunable) | PP-SWR-170, 171 |
| `follow_vlat_max` | m/s | 0.6 | 0.3–0.8 | > 0 (mentor, tunable) | PP-SWR-170, 171 |
| `t_budget` | ms | 5 | — | < 25 (cycle period) | Target 016 |

Algorithm-level calibration parameters (stored boundaries, path generation weights, and curvature filtering) are in Software Detailed Design Section 15.

## Appendix A. Analysis {#design-appendix}

**A.1 Latency compensation error at 25 m/s** (PP-ADR-002, PP-SWR-012).

| Error source | Lateral reference error |
|---|---|
| No compensation on a curve with R = 250 m and 100 ms latency | 0.25 m at 25 m, 0.5 m at 50 m |
| Nominal latency compensation with ±20 ms jitter | 0.05 m at 25 m |
| Clock offset of ±10 ms before first synchronization | 0.025 m at 25 m |
| After gPTP synchronization, ±50 µs | Negligible |

**A.2 Maximum age of 250 ms** (PP-ADR-003, PP-SWR-131). Ego-motion retains 0.5 s of history, enough to transform by 250 ms. The worst-case bias of 1 °/s causes a heading error of 0.0044 rad after 250 ms, or 0.11 m at 25 m; a 0.3 °/s bias gives only 0.03 m. An object velocity error of 0.3 m/s over 250 ms gives 0.075 m.

**A.3 Yaw-rate filter latency of 50 ms** (PP-SWR-138). The heading error during camera latency compensation corresponds to about 1 cm at 25 m. Curvature error on entry to a clothoid with R = 250 m at 90 km/h is about 0.00007 1/m, below the PP-SWR-102 limit of 0.0003 1/m for the 0–1 s segment.

**A.4 Dead reckoning without boundaries** (PP-ADR-009, `T_coast`). At 25 m/s, yaw-rate bias 0.3 °/s, v_y noise σ = 0.05 m/s:

| Time | Deviation due to bias | Deviation due to v_y noise |
|---|---|---|
| 0.5 s | 0.02 m | 0.03 m |
| 1 s | 0.06 m | 0.05 m |
| 2 s | 0.25 m | 0.10 m |
| 3 s | 0.56 m | 0.15 m |

Bias of 1 °/s (raw Bosch SMI230 sensor offset): 0.22 m after 1 s, 0.87 m after 2 s.

**A.5 Recentering.** For a quintic from offset d0 to 0, maximum a_y ≈ 5.77·d0/T². With d0 = 0.5 m and added a_y of 0.5 m/s², T ≥ 2.4 s.

**A.6 LKA duration**, using a quintic from activation (TLC = 1.0 s) to lane center. Cells give maximum a_y [m/s²] / maximum jerk / 0.5 s average jerk [m/s³]:

| v_lat at activation | T = 2 s | T = 3 s | T = 4 s |
|---|---|---|---|
| 0.2 m/s | 1.26 / 6.3 / 2.8 | 0.65 / 2.1 / 1.2 | 0.41 / 1.0 / 0.7 |
| 0.4 m/s | 1.36 / 6.6 / 2.8 | 0.78 / 2.5 / 1.5 | 0.54 / 1.3 / 0.9 |
| 0.6 m/s | 1.47 / 6.9 / 2.9 | 0.91 / 2.8 / 1.7 | 0.66 / 1.5 / 1.1 |

At T = 2 s, jerk exceeds 5 m/s³. At T = 4 s, the vehicle gets closer to the marking (0.10–0.16 m clearance versus 0.13–0.28 m at T = 3 s). The table assumes a single quintic to lane center. From PP-TS-026, `T_lka` is the drift arrest duration.

**A.7 Lead-vehicle following** (PP-SWR-170 through 173, PP-ASM-025).

| Item | Calculation |
|---|---|
| Original lane-center error after 30 m with 0.3 °/s yaw-rate bias (PP-SWR-136) | y = v·b·t²/2 with t = 30 / v. Error is 0.14 m at 60 km/h (t = 1.8 s) and 0.28 m at 30 km/h (t = 3.6 s) |
| Lead-vehicle lateral offset in `base_link` at curve entry | y = x² / (2R) gives 3.0 m at x = 30 m and R = 150 m. Measure V3 and V4 relative to the original lane center to account for this geometry in `base_link` |
| Steering-wheel angle of 20° (M4) | For a steering ratio of 15 and wheelbase of 2.7 m, road-wheel angle is 1.33°, κ = tan(1.33°) / 2.7 = 0.0086 1/m, and R ≈ 116 m. A curve with R = 200 m requires about 11.6° and a_y = 1.1 m/s² at 54 km/h |

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 0.5 | 2026-11-09 | Section 6.1: detailed ACC stub design. Added ISO 15622:2018 as a reference |
| 0.6 | 2026-11-10 | Lane Model publishes three lanes and separate road edges; infer the lane center from adjacent-lane markings and road edges (PP-ADR-011); calculate offset using vehicle width |
| 1.0 | 2026-11-10 | Restructured as Software Architecture and Design, baseline BL1. Added components, the calibration parameter table, and the offset formula for any lane and vehicle width. Finalized all arbitration state cells; moved schemas to the Interface Control Document and the ACC stub to the Software Qualification Test Specification; consolidated calculations in Appendix A; removed status labels and open items |
| 1.1 | 2026-11-10 | Cycle sequence row 5: also publish PathStatus to the Lateral Controller, consistent with Interface Control Document 1.1 |
| 1.2 | 2026-11-10 | Section 4.2 covers independent lateral-state calculation in the planner (PP-ADR-014) |
| 1.3 | 2026-11-11 | Updated traceability for `lateral_limit_reached`, `delta_ay`, and `T_flag` to match Software Requirements Specification 1.3 |
| 1.4 | 2026-11-11 | Added Section 6.2 on speed strategy in curves (R171 5.3.7.1.3) and Section 8.3 on degradation levels (R79 Annex 6, 3.4.3), consolidating existing material |
| 1.5 | 2026-11-11 | Updated the T8 offset to use clearance to the large vehicle and `gap_truck_min` (revised PP-ADR-008). Added `gap_truck_min` |
| 1.6 | 2026-11-12 | T9 reports separate phases and reselects a function on cancellation. Road-edge ELK uses a direct boundary and `conf_edge`. Completion conditions are checked each cycle |
| 1.7 | 2026-11-13 | Replaced the maximum LKA/ELK duration with termination conditions and removed the ≤ 10 s bounds on `T_lka` and `T_elk` (PP-SWR-083 obsolete, PP-TS-016) |
| 1.8 | 2026-11-16 | A.3: PP-SWR-102 limit changed to 0.0012 1/m under SRS 1.21, following the mentor’s relaxation of PP-SWR-100 to 102 |
| 1.9 | 2026-11-16 | A.3: compare against the 0–1 s limit of PP-SWR-102 under SRS 1.22 |
| 1.10 | 2026-11-16 | Section 4.2 blends the initial state from the previous path toward the measured state (PP-ADR-004 D). Section 11 changes `stitch_reset` from 0.2 to 0.1 m, with a range of 0.05–0.2 m, and adds `stitch_soft_min`. Reason is PP-TS-021 V7 (20261116-1748-study-PP-TS-021-8726b80) |
| 1.11 | 2026-11-17 | Sections 4.2 and 7 start LKA and ELK from the measured state and skip blending with the previous path in the first cycle (SRS 1.23, PP-PR-062) |
| 1.12 | 2026-11-18 | Split into two planners (PP-ADR-016). Section 3 adds their table, the lead-trail component, and the arbitrator to the cycle sequence and latency chain. Section 5 specifies intervention selection for LKA/ELK and removes the HWA branch. Section 6 sets 10 cm offset for one large vehicle, balances two large vehicles, and inhibits offset for traffic in the opposite lane. Section 6.3 adds lead-vehicle following. Section 7 targets lane center, adds `d_end` and `v_lat_end` = 0.15 m/s to termination, and adds the corridor in Section 7.2. Sections 8 and 10 add FOLLOW degradation and edge cases 17 through 19. Section 11 adds `d_end`, `offset_truck`, `follow_lat_max`, and `follow_vlat_max` and removes `dlc_target_lka`. Add Appendix A.7. Reason is the mentor's product change on 18 November (SRS 1.24). Affects PP-SWR-030 through 049, 055, 065, 066, 084, 093, 094, 170 through 178, 180, and 181 |
| 1.13 | 2026-11-18 | Section 7 adds two-phase LKA and ELK paths (PP-ADR-021). Section 7.2 filters lane-model noise in the corridor. Section 11 adds `T_end_margin` and `T_return` and changes `T_lka` and `T_elk` (PP-TS-026, PP-PR-071, 072) |
| 1.14 | 2026-11-23 | Sections 6.2 and 9 set the LCC path a_y limit to aysmax + `ay_margin_hwa`. Section 11 adds `ay_margin_hwa` (initially 0.1 m/s²) and updates the `ay_add_max_hwa` limit per PP-SWR-001 (PP-TS-020 V1a, SRS 1.26) |
| 1.15 | 2026-11-23 | Section 11 sets `T_return_object` to 1.5 s and adds `d_return_object` at 0.2 m (PP-TS-030 V2) |
| 1.16 | 2026-11-23 | Section 7 uses a common generator contract for LCC T7, selected via `PP_T7` (PP-TS-031 phase 1) |
| 1.17 | 2026-11-26 | Section 11 increases `T_end_margin` from 0.1 to 0.3 s per P4 sweep results, reducing premature COMPLETED reports |
| 1.18 | 2026-11-26 | Section 11 sets `T_end_margin` to 0.25 s after repeating the sweep on the tuning set with combined scenarios (PP-PR-095). It avoids early completion as 0.3 s does and reduces late completion |
