# Interface Control Document

| Item | Content |
|---|---|
| Document ID | `PP-ICD` |
| Version | 1.13 |
| Status | BL1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-18 |

## 1. Purpose and scope {#icd-scope}

- **Purpose.** Define all interfaces of the LCC and LKA/ELK planners, including messages, fields, types, units, coordinate frames, rates, and timeouts.
- **Scope.** Nine direct inputs and four direct outputs across the two planners. Each planner has its own call contract (Section 4).
- **Out of scope.** Interfaces between other components (camera to lane model, ADAS Functions to HMI, arbitrator to Lateral Controller, and EPS to Lateral Controller). Software Architectural Design specifies the planner's use of the data.

## 2. References {#icd-references}

| Document | Use |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Output, timeout, and invalid input requirements |
| [Software Architectural Design](report.html?doc=path-planner-software-architectural-design&lang=en) | How the planner uses each input |
| [ADAS Function Specification](report.html?doc=adas-function-specification&lang=en) | Meaning of state, side, and tlc in FunctionRequests |
| Motion team's signal list (`docs/reference/vehicle-signal-list.txt`) | Chassis signals, rates, and units (mentor) |
| Autoware `autoware_planning_msgs/Trajectory` | Trajectory format |
| AUTOSAR E2E Profile 1; SAE J1850 | CAN frame counter and CRC |
| AUTOSAR E2E Protocol Specification R22-11, Section 6.8 (Profile 5) | Pub/sub message counter check states |
| IEEE 802.1AS (gPTP) | Clock synchronization across ECUs |

## 3. Interface overview {#icd-overview}

| Message | From → to | Transport | Rate | Timeout | Maximum age | Item |
|---|---|---|---|---|---|---|
| LaneModel | Lane Model → Planner | Pub/sub | 20 Hz | 150 ms | 250 ms | 5.1 |
| ObjectList | Perception → LCC planner | Pub/sub | 20 Hz | 150 ms | 250 ms | 5.2 |
| LeadTarget | Perception → LCC planner | Pub/sub | 20 Hz | 150 ms | 250 ms | 5.9 |
| `IMU_Data`, `SAS_Steering`, `ESC_Speed` | Vehicle → Planner | CAN | 100, 100, 50 Hz | 30, 30, 60 ms | — | 5.3 |
| VehicleStateEstimate | State Estimator → Planner | Pub/sub | 50 Hz | 60 ms | 30 ms | 5.4 |
| EgoMotionQuery | Planner ↔ Ego-motion | Function call | Each cycle | — | — | 5.5 |
| FunctionRequests | ADAS Functions → Planner | Pub/sub | 40 Hz | 75 ms | 45 ms | 5.6 |
| LongitudinalPlan | Longitudinal module → Planner | Pub/sub | 40 Hz | 75 ms | 45 ms | 5.7 |
| VehicleConfig | Vehicle Configuration → Planner | Read at startup | — | — | — | 5.8 |
| Trajectory | Each planner → Arbitrator | Pub/sub | 40 Hz | 75 ms | — | 6.1 |
| LccStatus | LCC planner → ADAS Functions, Arbitrator | Pub/sub | 40 Hz | 75 ms | — | 6.2 |
| InterventionStatus | LKA/ELK planner → ADAS Functions, Arbitrator | Pub/sub | 40 Hz | 75 ms | — | 6.3 |
| LateralLimits | LCC planner → Longitudinal module | Pub/sub | 40 Hz | 75 ms | — | 6.4 |

The system arbitrator selects one planner's Trajectory and forwards it to the Lateral Controller. That interface is outside scope (PP-ASM-022). The simulator uses a stand-in arbitrator.

| Rule | Value | Source |
|---|---|---|
| CAN frame rates | Theo signal list | mentor |
| Planner and ADAS Functions rates | 40 Hz | mentor |
| Receive timeout | 3 nominal message periods, allowing 2 consecutive missed messages | team agreement |
| Maximum accepted counter increment (MaxDeltaCounter) | ⌊(timeout + planner period) / message period⌋: LaneModel, ObjectList 3; VehicleStateEstimate, FunctionRequests, LongitudinalPlan 4 | Derived from the receive timeout; AUTOSAR PRS E2E R22-11 [PRS_E2E_00654] leaves the value to the system |
| Maximum age | Maximum assumed latency (Software Requirements Specification Section 6) plus one cycle. LaneModel, ObjectList, LeadTarget use 250 ms (PP-SWR-131) | team agreement |

## 4. Common conventions {#header}

**Internal message header.** All pub/sub messages carry this header. LccStatus, InterventionStatus, LateralLimits, and FunctionRequests omit `frame_id`.

| Field | Type | Meaning |
|---|---|---|
| `stamp_us` | uint64 [µs] | Time represented by the data, on the transmitting ECU's gPTP-synchronized clock. CAN frames are timestamped on receipt using the receiving ECU's clock |
| `counter` | uint8 | Increments by 1 with each transmission and wraps over 0–255 |
| `valid` | bool | Validity flag for the entire message |
| `frame_id` | uint8 enum | `BASE_LINK`: center of the rear axle, x forward, y left, z up |

**Data types.**

| Type | Convention |
|---|---|
| Physical quantities | float32, SI units, except for time |
| Time | uint64, µs |
| Enum | uint8, each value has a fixed numeric code |
| Array | Fixed size: `lines[4]`, `road_edges[2]`, `objects[32]`, `points[31]`, `requests[3]`. Arrays without a fixed ordering have a field counting the elements actually used |

**Transport.**

| Method | Use |
|---|---|
| CAN | Chassis signals, with DBC, counter, and CRC |
| In-memory pub/sub | Within the ADAS ECU, like middleware: latency, jitter, and possible message loss |
| Function call | Ego-motion: returns the result in the same cycle |

**Receiver checks.**

- The receiver records `rx_us`, the time the middleware delivered the message on the receiving ECU's clock.
- A message is invalid if the receive timeout has elapsed. Measure the timeout from the latest message's `rx_us`.
- Age = current time minus `stamp_us`. A message is invalid if it exceeds the maximum age.
- CAN frames are timestamped on receipt, so check only timeout, counter, and CRC.
- Pub/sub counters follow AUTOSAR E2E Profile 5 states ([PRS_E2E_00591]). The increment is the new counter minus the previous received counter modulo 256. The receiver retains the last usable message; timeout and age are measured against that message.

| Increment | E2E state | Resolution |
|---|---|---|
| 1 | OK | Use |
| 2 to MaxDeltaCounter | OKSOMELOST | Use; treat intervening messages as lost |
| 0 (repeated or stuck) | REPEATED | Discard as message loss |
| Greater than MaxDeltaCounter | WRONGSEQUENCE | Discard as message loss; resume use when the next increment is 1 |
| Greater than MaxDeltaCounter when the retained message has timed out | Resynchronization | Use; input is already considered lost, and further discarding would delay recovery (similar to the increasing MaxDeltaCounter of E2E Profiles 1 and 2) |

- Discard pub/sub messages with `valid = false` as lost, but continue tracking their counters.

**Planner call contract.** Each planner is a C11 library (PP-ADR-013, PP-ADR-016). The caller supplies state storage. The planner performs no dynamic allocation, file I/O, or system clock reads. Both planners expose four functions with identical contracts. The prefixes are `pp_lcc_` for LCC and `pp_lkaelk_` for LKA/ELK. Their runtime state is independent.

| Function | When | Input | Ra |
|---|---|---|---|
| `pp_<planner>_state_size` | Before initialization | — | State memory size in bytes |
| `pp_<planner>_init` | Once at startup | State memory, VehicleConfig | Initialization result. The planner does not publish Trajectory if VehicleConfig is invalid or calibration is out of bounds (PP-SWR-146) |
| `pp_<planner>_step` | Every 25 ms, at t0 | t0, the latest message and `rx_us` for each input or an indication it has yet to arrive, and the EgoMotionQuery function | LCC planner publishes Trajectory, LccStatus, and LateralLimits. LKA/ELK planner publishes Trajectory and InterventionStatus. Each output has a publication flag |
| `pp_<planner>_version` | At any time | — | Build identification string containing the version, source commit, and calibration set ID (R79 Annex 6 3.3.5) |

The source defines the interfaces once in `interfaces/schema/`. These definitions generate C headers for the planner and Python types for the simulator. They can also generate `.msg` files.

## 5. Input {#icd-input}

### 5.1 LaneModel {#lane-model}

- Markings for three lanes (ego, left, and right) and road edges on both sides, in `base_link` at camera capture time.
- `lines[4]` is always ordered L2, L1, R1, R2. L1 and R1 bound the ego lane; L2 and R2 are the outer markings of the left and right lanes. `road_edges[2]` is ordered left, right.
- For each marking and road edge: y(x) = c0 + c1·x + c2·x² + c3·x³, κ ≈ 2·c2, within the range actually observed.
- Lane Model reports the actual `status` of each marking and does not synthesize ego-lane markings from adjacent-lane markings.
- Each marking and road edge reports its own view range, which can change with each frame. The planner accepts any `view_range_end > view_range_start` and uses at most 126 m. It ignores the portion beyond 126 m and still treats the input as valid (PP-SWR-017).

| Field | Type [unit] | Meaning |
|---|---|---|
| `lines[4].c0` … `c3` | float32 [m], [-], [1/m], [1/m²] | Polynomial coefficients |
| `lines[4].variance` | float32[4] | Variances of c0 … c3 |
| `lines[4].view_range_start`, `view_range_end` | float32 [m] | Observed range along x in `base_link` |
| `lines[4].confidence` | float32 [0..1] | Confidence |
| `lines[4].type` | uint8 enum { DASHED, SOLID, DOUBLE, UNKNOWN } | Type of painted marking |
| `lines[4].crossable` | bool | Whether crossing is permitted from the vehicle's side, including combined dashed and solid double markings |
| `lines[4].status` | uint8 enum { MEASURED, PREDICTED, LOST } | Measured, reconstructed, or lost |
| `lines[4].predicted_duration` | float32 [s] | Time for which the marking has been reconstructed |
| `road_edges[2].c0` … `c3`, `variance`, `view_range_start`, `view_range_end`, `confidence`, `status`, `predicted_duration` | Same as `lines[4]` | Same as `lines[4]` |
| `road_edges[2].type` | uint8 enum { CURB, GRASS_GRAVEL, BARRIER, GUARDRAIL, WALL, UNKNOWN } | Road edge type |
| `lane_width` | float32 [m] | Ego-lane width |
| `lane_width_source` | uint8 enum { MEASURED, REMEMBERED } | Measured or stored lane width |
| `lane_change` | uint8 enum { NONE, LEFT, RIGHT } | Set after Lane Model reindexes the markings for the new lane |

### 5.2 ObjectList {#perception}

- Used only by the LCC planner for lane-center offset (PP-SWR-055). The ADAS Functions module evaluates adjacent-lane hazards for LKA/ELK.
- Corner radars provide rear coverage as well. Position refers to the object's center, in `base_link` at measurement time.
- Velocity is relative to the ground and projected into `base_link`. Oncoming vehicles have vx < 0. `heading` is the angle of the velocity vector.
- `id` remains stable across frames.

| Field | Type [unit] |
|---|---|
| `num_objects` | uint8 [0..32] |
| `objects[32].id` | uint32 |
| `objects[32].x`, `y` | float32 [m] |
| `objects[32].vx`, `vy` | float32 [m/s] |
| `objects[32].heading` | float32 [rad] |
| `objects[32].length`, `width` | float32 [m] |
| `objects[32].existence_probability` | float32 [0..1] |

### 5.3 Chassis CAN {#can}

- The planner reads yaw rate, a_x, and a_y (filtered), steering wheel angle and angular rate, vehicle speed, and direction of travel. Driver torque goes to the ADAS Functions module; individual wheel speeds and odometer readings go to Ego-motion.
- The IDs, byte positions, and scaling factors below are for the simulator. In a real vehicle, the receiver reads the vehicle's DBC and converts to the same SI units; the planner is unchanged.
- 500 kbit/s bus, 8-byte frames. Load is about 250 frames/s, or about 7% of bandwidth.

| Khung | Signals | Period |
|---|---|---|
| `IMU_Data 0x1A0` | Bytes 0–1 YawRate (filtered), int16 × 0.01 °/s; bytes 2–3 AccelX, bytes 4–5 AccelY (filtered), int16 × 0.001 m/s² | 10 ms |
| `SAS_Steering 0x1B0` | Byte 0–1 SteeringWheelAngle int16 × 0.1 °; byte 2–3 SteeringWheelSpeed int16 × 0.1 °/s | 10 ms |
| `ESC_Speed 0x1C0` | Byte 0–1 VehicleSpeed uint16 × 0.01 km/h; byte 2 bit 0–1 Direction { FORWARD, REVERSE, STANDSTILL } | 20 ms |

| Item | Convention |
|---|---|
| Byte 6 | Bits 0–3 Counter (0–15), bits 4–5 Qualifier { VALID, INIT, DEGRADED, FAULT }, bits 6–7 reserved |
| Byte 7 | SAE J1850 CRC-8 (polynomial 0x1D) over bytes 0–6 plus Data ID, per AUTOSAR E2E Profile 1 |
| Data ID | Not transmitted; both sides know it in advance: IMU 0x10, steering angle 0x11, ESC 0x12 |
| Byte order | Intel (little-endian) |
| Sign | Per `base_link`: yaw rate, a_y, and steering wheel angle are positive to the left |
| Unit | CAN uses the vehicle's units (°, °/s, km/h). The receiver converts to SI once, after verifying the CRC (mentor) |
| Priority | Higher-rate signals have lower IDs |
| Validity | `valid` requires Qualifier VALID, a correct CRC, and a valid counter. Discard a frame with a CRC error or repeated counter; record frame loss if the counter skips |

### 5.4 VehicleStateEstimate {#state-estimator}

| Field | Type [unit] | Meaning |
|---|---|---|
| `lateral_velocity` | float32 [m/s] | v_y at the rear axle center. If estimated at the center of gravity: rear-axle v_y = center-of-gravity v_y − r·l_r |
| `lateral_velocity_variance` | float32 [m²/s²] | Variance of v_y |
| `slip_angle` | float32 [rad] | β ≈ v_y / v |

The timestamp is the estimation time.

### 5.5 EgoMotionQuery {#ego-motion}

| Field | Type [unit] | Meaning |
|---|---|---|
| `request.t1_us`, `request.t2_us` | uint64 [µs] | Two timestamps within the most recent 0.5 s |
| `response.valid` | bool | Whether the result is usable (for example, when the wheels slip) |
| `response.dx`, `dy` | float32 [m] | Actual motion of `base_link` from t1 to t2, including lateral slip, expressed in `base_link` at t1 |
| `response.dyaw` | float32 [rad] | Rotation angle from t1 to t2 |

### 5.6 FunctionRequests {#function-requests}

- `requests[3]` is ordered LCC, LKA, ELK. The timestamp is the time the requests are published.
- The planner handles OFF, UNAVAILABLE, and FAULT the same way; the log distinguishes them.
- Both planners read this message. The LCC planner reads the LCC state and uses the LKA and ELK states and `driver_override` to decide when to start the path at the vehicle position (PP-SWR-039, 040). The LKA/ELK planner reads the LKA and ELK states and `driver_override`.

| Field | Type [unit] | Meaning |
|---|---|---|
| `requests[3].state` | uint8 enum { OFF, UNAVAILABLE, STANDBY, REQUEST, FAULT } | OFF: disabled by the driver. UNAVAILABLE: enabled but conditions are not met. FAULT: a fault is present |
| `requests[3].side` | uint8 enum { NONE, LEFT, RIGHT } | Side toward which the vehicle is drifting. LCC uses NONE |
| `requests[3].tlc` | float32 [s] | TLC calculated by the ADAS Functions module. Ignored by LCC |
| `requests[3].elk_reason` | uint8 enum { NONE, SOLID_LINE, ROAD_EDGE, ONCOMING, OVERTAKING } | For an ELK `ROAD_EDGE` request, the planner selects from `road_edges[]` by `side` and checks PP-SWR-047. Other values are used for logging |
| `requests[3].cancel_reason` | uint8 enum { NONE, DRIVER_OVERRIDE, INDICATOR, SPEED, LANE_QUALITY, ESC, FAULT } | For logging only |
| `driver_override` | bool | Driver override in progress, shared by the whole message |

### 5.7 LongitudinalPlan {#longitudinal-plan}

| Field | Type [unit] | Meaning |
|---|---|---|
| `mode` | uint8 enum { OFF, CRUISE, FOLLOW, CURVE_LIMIT } | Longitudinal module mode |
| `points[31].v` | float32 [m/s] | Planned speed at 0.1 s intervals on the same time grid as Trajectory. Range: 0–182.04 m/s, matching the speed range of `ESC_Speed` (Section 5.3) |
| `points[31].a` | float32 [m/s²] | Planned acceleration. Range: ±32.767 m/s², matching the range of AccelX in `IMU_Data` (Section 5.3) |
| `target_id` | uint32 | Object currently followed, or 0 if none. The LCC planner compares it with `LeadTarget.id` to check whether the lead vehicle is the ACC target (PP-SWR-170) |

### 5.8 VehicleConfig {#vehicle-config}

- Read once at startup. If missing, the planner does not publish Trajectory (PP-SWR-146).
- This is the sole source of vehicle parameters. The planner does not assume a specific vehicle.

| Field | Type [unit] | Meaning |
|---|---|---|
| `wheelbase` | float32 [m] | Wheelbase |
| `rear_axle_to_cg` | float32 [m] | Distance from the rear axle center to the center of gravity |
| `vehicle_width` | float32 [m] | Width including mirrors, ≤ 2.5 m (QCVN 09:2015/BGTVT 2.1.1.1 b) |
| `steering_ratio` | float32 [-] | Steering wheel angle divided by front wheel angle |
| `max_wheel_angle` | float32 [rad] | Maximum front wheel angle |
| `max_steering_wheel_rate` | float32 [rad/s] | Maximum steering wheel angular rate |
| `actuator_delay` | float32 [s] | Nominal EPS actuation delay |

### 5.9 LeadTarget {#lead-target}

- Used only by the LCC planner to follow a lead vehicle after loss of the ego-lane markings (PP-SWR-170 through 177). Perception publishes the current ACC target, or `valid = false` if absent.
- Position is the center of the lead vehicle in `base_link` at measurement time. Relative velocity is the lead vehicle's velocity minus the ego vehicle's velocity, expressed in `base_link`.

| Field | Type [unit] | Meaning |
|---|---|---|
| `id` | uint32 | Stable across frames. Compare with `LongitudinalPlan.target_id` |
| `classification` | uint8 enum { UNKNOWN, CAR, TRUCK, MOTORCYCLE, OTHER } | Only CAR and TRUCK are eligible for following (conditions V1, M6) |
| `x`, `y` | float32 [m] | Center of the lead vehicle |
| `gap` | float32 [m] | Distance from the ego front bumper to the lead vehicle's rear bumper (condition V2) |
| `heading` | float32 [rad] | Heading of the lead vehicle relative to the `base_link` x-axis |
| `vx_rel`, `vy_rel` | float32 [m/s] | Relative velocity, with longitudinal x and lateral y |
| `existence_probability` | float32 [0..1] | Existence confidence. Treat the lead vehicle as absent below `exist_min` |

## 6. Output {#icd-output}

### 6.1 Trajectory {#trajectory}

- Follows Autoware Trajectory, in `base_link` at `header.stamp_us`. `stamp_us` is the time represented by the path, after lane model latency compensation.
- 31 points at 0.1 s intervals, covering 0–3 s. The receiver interpolates linearly in time between points.
- Planar problem: pose comprises x, y, and yaw. When converting to a 3D Pose, z = 0 and rotation is only about the z axis.

| Field | Type [unit] | Meaning |
|---|---|---|
| `points[31].time_from_start` | float32 [s] | Relative to `header.stamp_us` |
| `points[31].pose.x`, `pose.y` | float32 [m] | Position |
| `points[31].pose.yaw` | float32 [rad] | Path tangent, the direction of `base_link` motion. In a curve, the body heading differs from the tangent by the rear-axle slip angle |
| `points[31].longitudinal_velocity_mps` | float32 [m/s] | From LongitudinalPlan; use current speed if missing (PP-SWR-153, 154) |
| `points[31].lateral_velocity_mps` | float32 [m/s] | ḋ, the path's lateral velocity relative to the reference line. Body-frame v_y is a separate quantity |
| `points[31].acceleration_mps2` | float32 [m/s²] | From LongitudinalPlan; 0 if missing |
| `points[31].heading_rate_rps` | float32 [rad/s] | v·κ |
| `points[31].curvature` | float32 [1/m] | Curvature |
| `points[31].front_wheel_angle_rad` | float32 [rad] | Suggested front wheel angle for feedforward |
| `points[31].rear_wheel_angle_rad` | float32 [rad] | Always 0 |
| `observed_horizon_s` | float32 [s] | Time along the path when it leaves the view range reported by the lane model. The remaining portion is extrapolated and excluded from cycle-to-cycle continuity (PP-SWR-018, PP-ASM-021). In lead-vehicle following, this is the time at which the path reaches the lead vehicle |
| `planner_id` | uint8 enum { LCC, LKA_ELK } | The planner has published the message (PP-SWR-019) |

For `header.valid`, the LCC planner copies `path_valid`. The LKA/ELK planner sets it to true only when `active_function` is other than NONE and the path is usable (PP-SWR-180).

### 6.2 LccStatus {#path-status}

- Consumers are the ADAS Functions module and the arbitrator. The Lateral Controller tracks the LCC planner's path only when the arbitrator selects it, `path_valid = true`, and `lcc_mode` is other than NONE.

| Field | Type | Meaning |
|---|---|---|
| `path_valid` | bool | Whether the path is usable. False when `T_coast` expires or a required input is invalid (PP-SWR-124, 142 to 145) |
| `lcc_mode` | uint8 enum { NONE, LANE, INFERRED, FOLLOW, COAST } | Path generation mode. NONE when LCC is outside REQUEST or `path_valid = false`. LANE uses ego-lane markings, INFERRED uses the lane center inferred from other boundaries, FOLLOW tracks the lead vehicle (PP-SWR-170 through 177), and COAST tracks the previous path for up to `T_coast` |
| `follow_distance` | float32 [m] | Distance traveled since entering FOLLOW. Zero outside FOLLOW. For logging and display only |
| `lateral_limit_reached` | bool | The path is constrained because the required lateral acceleration exceeds the LCC limit (PP-SWR-007, 009 and targets 008, 064) |
| `lane_too_narrow` | bool | Free space on each side is less than `free_space_min` (PP-SWR-063) |

### 6.3 InterventionStatus {#intervention-status}

- Consumers are the ADAS Functions module and the arbitrator.

| Field | Type | Meaning |
|---|---|---|
| `path_valid` | bool | Required inputs are valid and the planner can generate a path on request. Active intervention is signaled separately (PP-SWR-124, 142 through 145) |
| `active_function` | uint8 enum { NONE, LKA, ELK } | Function in control as selected by intervention selection (PP-SWR-030). NONE when there is no request or `path_valid = false` |
| `lka_phase` | uint8 enum { NONE, ACTIVE, COMPLETED } | LKA phase. ACTIVE while LKA is in control. Holds COMPLETED until LKA leaves REQUEST |
| `elk_phase` | uint8 enum { NONE, ACTIVE, COMPLETED } | ELK phase. ACTIVE while ELK is in control. Holds COMPLETED until ELK leaves REQUEST |
| `lateral_limit_reached` | bool | Path clipped by the LKA or ELK lateral acceleration or jerk limit. For logging only |

On cancellation, the canceled function's phase returns to NONE. A single InterventionStatus may report COMPLETED for the function that just finished and ACTIVE for the function taking over.

### 6.4 LateralLimits {#lateral-limits}

The LCC planner publishes this output even when the LKA/ELK planner's path is selected.

| Field | Type [unit] | Meaning |
|---|---|---|
| `v_max` | float32 [m/s] | √(aysmax / κ_max), where κ_max is the maximum reference-line curvature within the view range (PP-SWR-151) |
| `distance` | float32 [m] | Longitudinal distance to the point with κ_max (PP-SWR-152) |
| `lateral_limit_reached` | bool | Same value as LccStatus in the same cycle (PP-SWR-009) |

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 1.0 | 2026-11-10 | Restructured as the Interface Control Document, baseline BL1. Added the overview table; consolidated FunctionRequests, LongitudinalPlan, PathStatus, and LateralLimits here; added `lane_too_narrow` to PathStatus; made VehicleConfig the sole source of vehicle parameters, with width ≤ 2.5 m including mirrors; removed status labels |
| 1.1 | 2026-11-10 | Also publish PathStatus to the Lateral Controller so it does not steer when no function is in control |
| 1.2 | 2026-11-10 | The receiver records `rx_us` and measures timeouts from it. Added the planner call contract (`pp_state_size`, `pp_init`, `pp_step`). Definitions in `interfaces/schema/` generate C headers and Python types |
| 1.3 | 2026-11-10 | Trajectory `pose.yaw` follows the path tangent. `lateral_velocity_mps` is ḋ relative to the reference line |
| 1.4 | 2026-11-11 | EgoMotionQuery `dx` and `dy` describe actual `base_link` motion, including lateral slip |
| 1.5 | 2026-11-11 | Updated the PathStatus `lateral_limit_reached` references for Software Requirements Specification 1.3 |
| 1.6 | 2026-11-11 | Added `pp_version` to the call contract for build identification |
| 1.7 | 2026-11-12 | Section 5.6 uses `ROAD_EDGE` to select the ELK boundary source. Section 6.2 separates the LKA and ELK phases in PathStatus |
| 1.8 | 2026-11-12 | Section 5.1 specifies the view range for each marking and road edge. The planner accepts all valid view ranges and uses at most 126 m (PP-SWR-017) |
| 1.9 | 2026-11-12 | Section 6.1 adds `observed_horizon_s` to Trajectory |
| 1.10 | 2026-11-13 | Section 5.7 defines the `v` and `a` ranges in LongitudinalPlan. The planner treats out-of-range messages as missing (PP-SWR-156) |
| 1.11 | 2026-11-14 | Sections 3 and 4: check pub/sub message counters per AUTOSAR E2E Profile 5, derive MaxDeltaCounter from the receive timeout, retain the latest usable message, and treat `valid = false` as lost. Resolves PP-PR-035; affects PP-SWR-129, 130, Software Detailed Design T1, and F15 |
| 1.12 | 2026-11-14 | Section 4: accept the first message after the retained message times out even if its counter increment exceeds MaxDeltaCounter; increment 0 remains rejected. Resolves PP-PR-047; affects PP-SWR-153 and T1 |
| 1.13 | 2026-11-18 | Split into two planners. Sections 3 and 4 specify separate call contracts (`pp_lcc_`, `pp_lkaelk_`) and route both Trajectory outputs to the arbitrator. Section 5 adds LeadTarget (5.9), limits ObjectList to the LCC planner, and renames HWA to LCC in FunctionRequests. Section 6 splits PathStatus into LccStatus (with `lcc_mode` and `follow_distance`) and InterventionStatus (`active_function` limited to NONE, LKA, and ELK), adds `planner_id` to Trajectory, and restricts LateralLimits to LCC. Reason is the mentor's product change on 18 November (SRS 1.24, PP-ADR-016). Affects PP-SWR-009, 019, 150, 170 through 178, 180, and 181. Regenerate the schema in `interfaces/schema/` and the C API |
