# Software Qualification Test Specification

| Item | Content |
|---|---|
| Document ID | `PP-SQTS` |
| Version | 1.63 |
| Status | BL1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-28 |

## 1. Purpose and scope {#test-scope}

- **Purpose.** Specify qualification of the LCC and LKA/ELK planners, including the simulator, test cases, fault injection, pass criteria, severity, metrics, calibration selection, technique comparison, and planner comparison.
- **Additional checks.** Check planner conformance to the call contract and verify the evaluator with deliberately faulty planner stubs.
- **Scope.** Black-box testing against the Software Requirements Specification (Sections 3–12) and unit and unit integration testing against the Software Detailed Design (Sections 13–16). The benchmark determines pass or fail for requirements, measures and ranks performance targets, and assesses flexibility across vehicles.
- **Out of scope.** Real-vehicle testing. The benchmark runs in the simulator.

## 2. References {#test-references}

| Document | Use |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Requirements, performance targets, and ODD; the Verification column is the source of traceability |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=en) | The only interfaces the test system may observe |
| [ADAS Function Specification](report.html?doc=adas-function-specification&lang=en) | Thresholds for the ADAS Functions stub |
| G1 assignment | Minimum set of 3 scenarios × 5 fault states; metrics for comparing techniques |
| Euro NCAP LSS Test Protocol v4.3 | Test speed of 72 km/h, drift along an arc of R = 1200 m, v_lat of 0.2–0.6 m/s |
| [Euro NCAP Lane Departure Collisions v1.2](https://cdn.euroncap.com/cars/assets/Euro_NCAP_Protocol_Crash_Avoidance_Lane_Departure_Collisions_v1_2_4c2613beca.pdf) (07/2026); [Technical Bulletin CA 002 v1.2](https://cdn.euroncap.com/cars/assets/CA_002_Verification_conditions_for_robustness_layers_v1_2_c869a942dd.pdf) | Car and motorcycle targets, S31–S34 matrix (Section 5.1), and steering metrics (Section 8.2) |
| Bosch SMI230 (2018 product brief) | IMU noise and bias levels |
| ISO 15622:2018 | ACC stub |
| UN R79 Annex 8; UN R171 Annex 4; EU 2021/646 Annex I Part 2; Euro NCAP Assessment Protocol SA v10.4.1 | Tests specified in these documents (Section 5.1). Local copies are in `docs/reference/standards/` |
| Euro NCAP Assessment Protocol SA v10.4.1, Sections 4.3.2 and 4.3.3.6 | LSS score (Section 9.2) |
| ISO 21448:2022 | Limits of the conclusion given unknown hazardous situations (Sections 3, 8.4) |
| ISO 26262-8:2018, Section 11 | Confidence in software tools, applied to evaluator checks (Section 12) |
| Menzel, Bagschik, Maurer, Scenarios for Development, Test and Validation of Automated Vehicles, IEEE IV 2018 (PEGASUS) | Three scenario levels: functional, logical, and concrete (Section 5.2) |
| ASAM OpenSCENARIO XML 1.x, ASAM OpenDRIVE 1.x | Logical scenario and road formats (Section 5.2) |

## 3. Benchmark principles {#test-principles}

- **Independence.** The test system observes the planner only through the interfaces in the Interface Control Document (inputs, outputs, and computation time). It does not read internal variables or rely on internal mechanisms or thresholds. The planner does not read scenario names, ground truth, seeds, or test configuration.
- **Predefinition.** Fix scenarios, seeds, criteria, and ranking order before running the tests. If anything changes, record why and rerun all techniques.
- **Separate tuning and scoring.** Select calibration on the tuning set; take official scores from the test set (different seeds and some scenarios not used during tuning). Give each technique the same tuning effort budget.
- **No test-specific behavior.** Add new cases only on the test side. If a case fails, fix the planner's general mechanism and rerun the entire suite.
- **Complete, reproducible reporting.** Report all scenarios and seeds, including the worst case. Include the code version, scenario file, and seed with each result.
- **Priorities.** Safety first, then regulatory compliance, driver experience, and computation time. Measure actual vehicle motion relative to the actual lane.
- **Limits of the conclusion.** The benchmark can establish that the planner fails. A Pass verdict applies only within the tested scope. Demonstrating safety requires further evidence (ISO 21448).
- **Learning from results.** The planner and test teams learn from each other through results, problem reports, logs, and requirements while keeping each side's implementation independent.

## 4. Test environment {#simulation-design}

This section specifies the simulator configuration for testing. See Section 9 of the Simulation Handbook (`docs/en/simulation-handbook.md`) for model assumptions, domains of use, parameter sources, verification, and validation status.

### 4.1 Execution modes {#benchmark-run}

| Item | Specification |
|---|---|
| Scoring mode | Deterministic, single process, 1 ms step. The same seed gives the same result. Official metrics come from this mode |
| Real-time mode | Pending implementation. Integration uses scoring mode, which does not exercise operating-system jitter |
| Open loop | The vehicle follows a predefined trajectory independently of the path; measure path quality |
| Closed loop | The path goes through the Lateral Controller and EPS stubs into the vehicle model. The stubs are fixed across all techniques |
| Smoothness | Always measured on planner output, including in closed loop |
| ADAS Functions stub | Mode B scores the planner using ideal ground-truth signals. Mode A compares activation timing using received messages. Function transitions and late requests can use a scripted FunctionRequests sequence. See Section 4.8 |
| Two planners and stand-in arbitrator | Each run loads two independent library instances (`pp_lcc_`, `pp_lkaelk_`) and scores each against its requirements. The stand-in arbitrator selects the LKA/ELK Trajectory when `active_function` is other than NONE and `Trajectory.header.valid = true`, and the LCC Trajectory otherwise (PP-ASM-022). The rule is fixed across planner versions. Closed-loop steering follows the selected path |
| Noise-free baseline | Each scenario has a noise-free run to separate algorithm errors from noise effects |
| IMU | Main scenarios use clean IMU signals (mentor). IMU noise and bias are introduced through fault injection |
| Rate | Planner and ADAS Functions: 40 Hz. Vehicle signals follow the signal list (mentor) |
| Seed | One main seed per run, with separate streams for each channel. The suite determines how many seeds to use per test cell with noise (Section 5.2) |
| Log | Write one MCAP file for every run with an in-scope failure. Single-case runs (`eval.runner`) always write one. Reproduce passing runs from the manifest, which records the command, commit, library, and seed. View MCAP files in Foxglove |
| Case environment | Cases can set road friction μ, actual EPS delay, the ObjectList noise multiplier, and camera latency (S12, S13, Section 6.2). The planner still receives nominal VehicleConfig |
| Parallel execution | Run each trial in its own process. The forkserver preloads the simulator and evaluator before creating workers. Load the planner library in the worker. Use up to four workers on an 8 GB machine (about 420 MB for the longest run). Deterministic results are independent of worker count and process start method. Provenance records both |

### 4.2 Scheduler and clocks {#sim-scheduler}

| Item | Specification |
|---|---|
| Architecture | Components communicate only through interfaces. The two modes share code and differ only in transport and scheduling. The simulator uses Python and numpy. The planner runs as a C library through the SIL adapter (PP-ADR-013) |
| Step | 1 ms. Order within each step: integrate the vehicle model, sample sensors, deliver due messages, then run scheduled modules in fixed priority order |
| Phase offset | Each module starts at a random phase determined by the seed |
| Transport channel | Latency = nominal latency + uniform jitter. Messages can be lost with a specified probability. The receiver retains the latest message and checks counter, CRC, and qualifier on receipt |
| Channel fault injection | Burst loss, added latency, duplication, reordering, transmission stoppage, invalid CRC, and stuck counter |
| Planner computation time | Simulated as 5 ms. Measure actual time separately (Section 8.2) |
| Seed | `numpy.random.SeedSequence.spawn` |
| ECU clocks | Each ECU drifts by up to ±100 ppm, with initial offset up to ±10 ms. gPTP-like synchronization every 125 ms leaves up to ±50 µs of residual error. Enable only for F14 and cases with `pp:realism`. Nominal cases use ideal clocks |

### 4.3 Virtual CAN bus {#sim-can}

Chassis signals pass through a virtual CAN bus using the DBC in the Interface Control Document: quantization using the scaling factor, fixed period, counter, CRC, and timeout. Use `cantools` and the `python-can` virtual bus. Fault injection: dropped frames, invalid CRC, repeated or skipped counters, and transmission stoppage.

### 4.4 Vehicle model and vehicle profiles {#sim-vehicle}

| Item | Specification |
|---|---|
| Model | Dynamic bicycle model with linear tires F = C·α; states x, y, ψ, v_y, r; RK4 with a 1 ms step |
| Grip limit | Lateral force per axle ≤ μ·F_z, with μ = 1.0 dry and 0.5 wet |
| Low speed | Gradually blend into the kinematic model over 3–5 m/s |
| Longitudinal speed | From the stand-in ACC (Section 4.7). Enable ACC for scenarios with LCC. LKA-only and ELK-only scenarios and S11 use scripted speed |
| Lane drift sources | The simulated driver sets a steering angle to create a drift arc, then releases the steering input. Crosswind and cross slope produce a sustained lateral force at the center of gravity. See Section 4.8 |
| Initial state | A vehicle starting in a curve begins in steady-state cornering at the local curvature. The simulated driver holds the corresponding steering angle |

**Vehicle profiles.** The planner receives the profile through VehicleConfig. VP-0 is the default for all scenarios; VP-1 through VP-5 are used for S19 and the flexibility suite (Section 8.3).

The VP-1 through VP-4 labels give overall length × body width (excluding mirrors).

| Profile | Vehicle | Wheelbase (m) | Body width / width including mirrors (m) | Mass (kg) | Turning radius (m) | Maximum wheel angle (rad) |
|---|---|---|---|---|---|---|
| VP-0 | Midsize electric vehicle, typical values | 2.90 | — / 1.90 | 2000 | — | 0.61 |
| VP-1 | 3.190 × 1.679 mm EV | 2.075 | 1.679 / 1.96 | 857 | 4.05 | 0.54 |
| VP-2 | 4.241 × 1.834 mm electric SUV | 2.730 | 1.834 / 2.11 | 1600 | 5.5 | 0.52 |
| VP-3 | 4.750 × 1.934 mm electric SUV | 2.950 | 1.934 / 2.21 | 2540 | 6.2 | 0.50 |
| VP-4 | 5.119 × 2.004 mm electric SUV | 3.150 | 2.004 / 2.254 | 2932 | 7.33 | 0.44 |
| VP-5 | Synthetic: as VP-4, with maximum width | 3.150 | — / 2.50 | 2932 | 7.33 | 0.44 |

| Parameter | Derivation | Source |
|---|---|---|
| Overall length, wheelbase, body width, mass, turning radius | Reference values for VP-1 through VP-4 | Published vehicle specifications |
| Width including mirrors | VP-1 through VP-3 add 0.28 m to body width (rounded to 0.01 m). VP-4 uses 2.254 m with mirrors and a body width of 2.004 m. | Team simulation assumption. See Appendix A for the mirror allowance. |
| Maximum wheel angle | asin(wheelbase / turning radius) | team agreement |
| Mass distribution | l_f = l_r = wheelbase / 2 | team agreement |
| Tire cornering stiffness | C_f = 100 000·m/2000, C_r = 140 000·m/2000 N/rad; maintains understeer coefficient K ≈ 0.0029 rad/(m/s²) for every profile | team agreement |
| Moment of inertia | I_z = 0.83·m·l_f·l_r (typical passenger-car coefficient 0.8–1.1) | team agreement |
| Steering ratio, maximum steering wheel rate, actuation delay | 15; 6 rad/s; 50 ms for all profiles | team agreement |

Omit cornering load transfer, suspension, and road roughness. Their effects are small at LCC and LKA lateral accelerations.

**Boundary vehicle profiles.** C, I_z, and F_z scale with m, so m cancels out of the equations of motion except for the wind force expressed in N. The profiles differ only in wheelbase, width including mirrors, maximum road-wheel angle, and mass. VP-0, VP-1, and VP-5 cover both extremes of all four parameters and form the boundary profile set (Section 5.2).

### 4.5 Sensor models {#sim-sensors}

The test system sets fault levels using datasheets or other documentation, independently of planner assumptions. Sweep multiple levels when no source is available.

| Channel | Generation | Level |
|---|---|---|
| Lane model | Transform visible lane geometry into `base_link` and fit a degree-3 polynomial to each marking across the three lanes and to each road edge. Inject faults per Section 6. Nominal view range is 0–80 m per marking. Fit each marking only over its observed segment. The scenario sets the start and end points, with Q4 sweeping end points from 10 to 126 m and F22 injecting view-range faults. Capture-to-publish latency is 100 ms. When the vehicle changes lanes, the lane markings are reindexed relative to the new ego lane and `lane_change` is reported in that frame. The evaluator measures relative to the new lane (S17) | With no fault, report σ_c0 = 0.03 m and σ_c1 = 0.002 (level F01 a). See Section 6 for fault levels |
| ObjectList | Transform scenario objects into `base_link` at the same period and latency as the lane model. Detection range is 150 m ahead and 80 m behind. `existence_probability` is 0.95 for real objects and 0.6 for ghost objects (team agreement) | σ_x = 0.2 m + 1% of distance, σ_y = 0.1 m + 0.5%, σ_vx = 0.3 m/s, σ_vy = 0.2 m/s, and size σ = 0.1 m. Miss detections in 2% of frames. Generate ghost objects at 0.05 per second for 0.2 s each. In rain, multiply σ by 1.5 |
| LeadTarget | Current scripted ACC target transformed into `base_link`, at 20 Hz with ObjectList latency. Class from scenario, `existence_probability` = 0.95, and `gap` from ego front bumper to lead rear bumper using scenario dimensions | Position noise as in ObjectList, heading σ = 0.02 rad, vx and vy σ = 0.3 and 0.2 m/s (team agreement), and faults per F25 |
| Yaw rate | Clean in the main scenarios | Fault injection: σ = 0.07 or 0.14 °/s (0.02 °/s/√Hz × √12 or √50 Hz); bias 0.1 / 0.3 / 1 °/s |
| a_x, a_y | Clean in the main scenarios; on a cross slope, still includes g·sin(slope angle) | Fault injection: σ = 0.004 or 0.008 m/s²; bias up to 0.2 m/s² |
| Speed | From the vehicle model before CAN encoding | σ = 0.02 m/s; scale error ±0.5% |
| Steering wheel angle | Same as above | σ = 0.001 rad, offset from 0 of ±0.01 rad |
| VehicleStateEstimate | Ground-truth v_y plus noise | σ = 0.05 m/s |
| Ego-motion | Integrate speed and yaw rate from the CAN signals and include v_y from VehicleStateEstimate to capture lateral slip (Interface Control Document 5.5). Errors arise naturally when IMU or v_y faults are injected | — |

Traffic travels in increasing or decreasing `s`. Oncoming vehicles have negative `vx` when the vehicle axes are parallel. A vehicle may make sequential lateral shifts (S38, S39). Each shift uses a time-based quintic with zero additional lateral velocity and acceleration at both endpoints. S7 and S8 retain target lateral offsets per Euro NCAP LSS 7.2.4.3 and 7.2.4.4. ObjectList has 32 slots and `num_objects` counts populated slots.

Roads have dashed, solid, and double markings and fixed edges. LaneModel represents the edge of the marking or face of the barrier nearest the vehicle. For double markings, `crossable` follows the line nearest the vehicle. Absent boundaries are reported as LOST.

IMU noise and bias follow the Bosch SMI230. These raw sensor values bound the filtered signals from above. The team set the noise levels for speed, steering angle, perception, and v_y. Nominal camera latency is 100 ms, below the 120 ms worst case of PP-ASM-001. Q1 sweeps other latencies. The team set the 0–80 m view range pending measurements from the real camera (PP-ASM-020). A start point of 0 m is optimistic because the hood obscures the road close to the vehicle.

### 4.6 Lateral Controller and EPS stubs {#sim-controller}

Closed-loop test equipment, fixed across all planner versions.

| Part | Specification |
|---|---|
| Controller | 100 Hz. Read a path point by `stamp_us + time_from_start` and transform it into current `base_link`. δ = L·κ + K·v²·κ + k_y·e_y + k_ψ·e_ψ; tune k_y and k_ψ once and keep them fixed |
| Path sampling time | κ at current time plus `actuator_delay` (PP-ADR-010); e_y and e_ψ at a 0.5 s lookahead point |
| Heading error | e_ψ compares path `pose.yaw` with the direction of vehicle motion at `base_link`, given by body heading plus atan(v_y / v). `pose.yaw` describes the path tangent (Interface Control Document 6.1) |
| Understeer coefficient K | From the simulator's vehicle model (Section 4.4), without using VehicleConfig |
| Invalid path or 75 ms timeout | Hold the last command and signal that control has stopped; EPS hands steering back to the driver over 1 s |
| EPS | Track the requested steering wheel angle with pure delay `actuator_delay`, first-order response with τ = 0.1 s, and rate and angle limits from VehicleConfig. When control stops, blend to the simulated driver's angle over 1 s. At startup, the simulated driver already holds the steering angle, so no handover occurs. If driver torque reaches `torque_override` (3.0 Nm, ADAS Function Specification Section 12), EPS follows the driver’s steering angle. A case can set the actual EPS delay (S13) |

The simulated EPS takes an angle for simplicity. EPS in a real L2 vehicle typically takes torque. The values are typical and do not come from measurements of a specific EPS.

### 4.7 ACC stub {#sim-acc}

The simulator's longitudinal module belongs to the test system and is fixed across all planner versions (PP-ADR-001). Its interface with the planner is in the [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=en#longitudinal-plan).

| Part | Design | Source |
|---|---|---|
| Mode | OFF, CRUISE, FOLLOW, CURVE_LIMIT. Switch automatically according to the lowest command | ISO 15622:2018 6.1 |
| Set speed | Use initial case speed. S30 (c) and S35 (e, f) set a higher value so ego accelerates while following | team agreement |
| Acceleration command | Minimum of three commands: set speed, lead vehicle, and curve speed envelope. Then limit acceleration and jerk | ISO 15622:2018 6.1 |
| Target vehicle selection | The corridor is the vehicle width plus 0.2 m per side. Follow Trajectory for 3 s, then continue along the lane-model center. Select a vehicle whose body is in the corridor now or after 1 s, considering only same-direction objects that have reached 1 m/s. Drop the selected vehicle after it stays outside the corridor expanded by 0.3 m per side for more than 1 s. Publish the selected vehicle to LCC through LeadTarget | team agreement |
| Stationary objects | Do not respond to objects that have never moved | ISO 15622:2018 6.2.2 |
| Lead vehicle following | c_des = 5 m + τ·v, τ = 1.8 s. a = 0.5·(c − c_des) + 1.0·(v_lead − v); limit the contribution from gap error to ±1.0 m/s². Measure c from the front of the ego vehicle using the scenario BoundingBox. Propagate the object position over the age of the frame | τ: ISO 15622:2018 6.2.3.1 (1.5–2.2 s); remaining values: team agreement |
| Curve speed | v_t = v_max·√(1 − 0.3 / 2.5), leaving 0.3 m/s² of a_y for LCC correction. v_allowed = √(v_t² + 2·2.0·max(0, d − 0.5·v)), where d is the distance to peak curvature. If v_max changes by at most 5%, decrement d by ego travel | team agreement |
| Tracking law | Set-speed tracking uses a = 0.4·(v_set − v). Envelope tracking uses a = dv_allowed/dt + 1.0·(v_allowed − v) | team agreement |
| Visibility-based speed | Cap effective set speed at v satisfying D = v²/10 + 0.04·v + 17.5 m, with a floor of 10 km/h. D takes the shorter of the two lane markings in use and the forward object detection range, then uses the maximum over the last 0.5 s. If range is unknown, retain the last limit. Bypass when ACC ignores LateralLimits (driver speed override). Flag runs where LCC steers with required view range more than 5 m beyond D, even if ACC is off. The flag leaves the pass/fail result unchanged | UN R157 5.2.3.2 and 7.1.3 and reference values 46 / 130 / 150 m at 60 / 120 / 130 km/h. Vienna Convention on Road Traffic, Article 13. Fitted formula, 0.5 s window, and 5 m threshold by team agreement (PP-TS-034) |
| `lateral_limit_reached` | Do not accelerate while the flag is set | team agreement |
| Limit | Acceleration −3.0 to +1.5 m/s²; jerk ≤ 2.5 m/s³; no AEB | team agreement |
| LongitudinalPlan | Propagate the above law for 3 s and sample v(t) and a(t) on a 0.1 s grid | team agreement |
| LateralLimits loss (more than 75 ms, as for LccStatus), or ACC off | Do not accelerate. If ACC is disabled, send OFF, current speed, and acceleration of 0 | team agreement |
| Actuation | Acceleration command passes through a 0.1 s delay and first-order lag with τ = 0.3 s | team agreement |

### 4.8 Simulated driver and ADAS Functions stub {#sim-adas-function}

| Part | Specification | Source |
|---|---|---|
| LCC engagement conditions | When LCC enters REQUEST, the stand-in ADAS Functions module checks the measured lane model for front-axle DLC ≥ `hwa_entry_dlc` on both sides, center offset at `base_link` ≤ `hwa_entry_offset`, heading error ≤ `hwa_entry_heading`, and turn signal off. Hold STANDBY until the next button press if a condition fails. Hands-on-wheel detection is pending. If engagement is rejected and no driver is modeled, the vehicle stays in lane under `hold_until_hwa`, representing manual driving | ADAS Function Specification Sections 5 and 7. PP-PR-003 |
| LCC view-range condition | When enabled by the scenario (F22), scripted LCC transitions from REQUEST to UNAVAILABLE if L1 and R1 look-ahead time stays below `t_view_hwa` for more than `t_view_hold`. It resumes automatically after recovery. Use the vehicle speed signal | ADAS Function Specification Sections 7 and 13 (initial values) |
| Stand-in LKA, ELK | Calculate DLC, TLC, driver intent, and hazard from supplied signals. Publish FunctionRequests at 40 Hz and receive intervention results through InterventionStatus |
| Lead-vehicle following stand-in | Stand-in perception publishes LeadTarget from lead-vehicle ground truth with `id` equal to the stand-in ACC's `target_id`. S22 and S23 set lead class, gap, lateral offset, and lateral speed | PP-ASM-024 | ADAS Function Specification Sections 5–9 and 12, PP-ADR-014, PP-TS-008 |
| Mode A | Read sensor messages after delay and fault injection. Compensate for motion since measurement with EgoMotionQuery. Use this mode to compare activation timing | Sections 4.1, 4.5 |
| Mode B | Use the same 20 Hz lane and object sampling cadence. Take geometry and kinematics from the simulator without injecting errors into the stub's signals. Compensate for motion using the actual pose. Score the planner from the FunctionRequests it receives, ICD outputs, and ground truth | Sections 4.1, 4.5 |
| Log | Record TLC from modes A and B for the same vehicle state. Log the received FunctionRequests and receipt time at every planner tick | Section 8.2, Interface Control Document Section 4 |
| Steering angle during drift | Set the steering angle for the sum of the drift-arc and road curvatures. At release, restore the target steering angle for tracking the road curvature and let the bicycle model integrate the motion | Euro NCAP LSS 7.2.2, EU 2021/646 Annex I Part 2, 5.3.3.1.2 |
| Initialization in a curve | Use the curvature of the offset path as the nominal curvature. Initially align rear-axle motion with the offset path tangent, accounting for the bicycle model's slip angle | Section 4.4 model, PP-PR-015 |
| Steering onset | Euro NCAP tests have a 2 s straight segment from T0 to Tsteer | Euro NCAP LSS 4.2.1 |
| Release of steering input | At Tsteer + R·asin(v_lat/v)/v. In the drift-arc anchors, release occurs between 2.576 and 3.800 s. Report actual v_lat at intervention onset to check the protocol tolerance of ±0.05 m/s | Euro NCAP LSS 7.2.2.1–7.2.2.4, 7.2.3, 7.4.3, EU 2021/646 Annex I Part 2, 5.3.3.1.2–5.3.3.1.3 |
| Xi-nhan S8(c, d) | Switch on at 1.0 s, which is 1.0 s before Tsteer. Hold until the end of the run | Euro NCAP LSS 7.2.4.4.5 for onset. The team set the switch-off time |
| Hands and torque | Sample at 50 Hz. Apply 1.0 N·m in the steering direction through the drift arc. Set torque to 0 afterward. Use passive hands for Euro NCAP and hands off for the EU grid | ADAS Function Specification Sections 8, 12. Euro NCAP LSS 7.2.2.4. EU 2021/646 Annex I Part 2, 5.3.3.1.2 |
| S4(d) crosswind | Apply a constant 300 N at the center of gravity toward the right from 2.0 s to the end of the 20 s run, equivalent to 0.15 m/s² initially for VP-0 | team agreement, model in Section 4.4 |
| S4(e) cross slope | Apply a 2% leftward downslope from 2.0 s to the end of the 20 s run, equivalent to about 1.15° | team agreement, model in Section 4.4 |
| S6(d) barrier | 0.2 m wide, 0.8 m high, along the road. The face nearest the vehicle coincides with the right lane boundary | team agreement |
| S7 and S8 target vehicles | 1.9 m wide and 4.8 m long. The target center is 1.5 m from the inner marking edge. Synchronize with the nominal trajectory without intervention. Use 10% front overlap in S7 and align the front of the target with the test vehicle's rear axle in S8 | The team set the dimensions. Euro NCAP LSS 7.2.4.3–7.2.4.4 for synchronization |
| Target vehicles for S31–S33 and S36 (d, e) | Use the Euro NCAP LDC 1.2.1 contact point. Oncoming cases use a percentage of ego width (90% for cars, 110% for motorcycles). Overtaking uses a percentage of ego length from the rear (25%). The car center is 1.5 m from the inner edge of the marking, and the motorcycle center is 1.0 m away. The overtaking vehicle is 10 km/h faster. Ego width includes mirrors because the profile does not specify them separately | Euro NCAP LDC 1.2.1, 3.2 |
| Target vehicle dimensions | Car 1.9 × 4.8 m, motorcycle 0.65 × 2.0 m, truck 2.5 × 12 m. The motorcycle dimensions have yet to be checked against the Euro NCAP virtual box | team agreement |
| S8 late | Keep the vehicle drifting and publish ELK REQUEST from the instant the nominal trajectory takes the tire 0.45 m beyond the marking. Verify actual DLC on receipt per Section 8.1 | 0.3 m from PP-SWR-089. The team set a 0.15 m margin for model error |
| v_lat in additional anchors | S4b(b–e) uses 0.3 m/s as in S4b(a). S5(e), S6(c, d), and S7(d, e) use 0.4 m/s | team agreement within the Euro NCAP LSS 7.2.4–7.2.5 range |
| Run length and duration | Start at s = 100 m on a 1.200 m road. Drift-arc anchors run for 17 s, with S8 late running for 10 s | team agreement |
| S4(d, e) repeated drift | Lateral force persists after COMPLETED. A new intervention is eligible once the reactivation conditions are met. Score each intervention | ADAS Function Specification Section 9, PP-SWR-035 |
| Repeated drift and event-triggered steering | A subsequent steering input starts after the kth occurrence of a phase in the output (S16: 2 s after COMPLETED. S8c(d): 0.2 s after ACTIVE, four times the first steering arc). Scripted FunctionRequests can also be triggered by phase (S16 a, b, e) | team agreement |
| Driver override and lane change | Hold 3.5 Nm throughout the lane change (S17), above `torque_override`. The camera reindexes the markings relative to the new lane | team agreement |
| Cases requiring no intervention | In S8b(a, b, f), S8c(a–c), and S10, the ADAS Functions module must not send REQUEST. A REQUEST is reported as a test-side error and the planner is left unscored. Record REQUEST counts in modes A and B | ADAS Function Specification Sections 6, 8. Section 6.3 |

## 5. Test cases {#benchmark-scenarios}

**Minimum assignment set.** LCC curve following (S1), LKA lane drift (S4), and ELK oncoming vehicle (S7), each in five states: nominal, noise (F01), c0 jump (F02), loss of one marking (F04), and wrong c2 (F06).

- Euro NCAP LSS test speed: 72 km/h. Induce drift along an arc of R = 1200 m, then hold v_lat. Also test 90 km/h.
- The table lists the concrete anchor cases. These cover every protocol test point in Section 5.1 plus at least one variant at the requirement boundary. Generate other concrete cases from the parameter ranges (Section 5.2). Run applicable scenarios on both sides.
- Default to a 3.5 m lane and profile VP-0. Use a 100 m entry clothoid unless the variant specifies another length.
- The Requirement column is generated by `python3 tools/trace.py --write` from the Verification column of the Software Requirements Specification. Do not edit it by hand. IDs are fixed: do not renumber or reuse them.

| # | Scenario | Variants | Requirement |
|---|---|---|---|
| S1 | LCC curve following | 90 km/h with clothoid curve entry. a) R = 1000 m (curve a_y 0.6 m/s²). b) R = 500 m (1.25). c) R = 250 m (2.5, reaches aysmax). d) S-curve, R = 500 m. e) 130 km/h, R = 1000 m (1.3). f) R171 Annex 4, 4.2.4.1 S-curve (R = 787 m then 374 m). g) R = 300 m (2.08 m/s², 83% of aysmax) | PP-SWR-001, 003, 004, 008 (a, b, d, e), 050 (a, b, d, e), 051 (closed loop), 067, 068 (closed loop), 069 (closed loop), 070 (closed loop), 071 (closed loop) |
| S1b | LCC on a curve above aysmax | a) 90 km/h, R = 200 m (3.1 m/s²). b) 90 km/h, R = 150 m (4.2). c) 110 km/h, R = 300 m (3.1). d) R = 200 m immediately after a crest, with a 40 m camera range throughout the run (flat road with simulated visibility). e) As a with a 60 m clothoid. f) 90 km/h, R = 230 m (2.72 m/s², within aysmax + 0.1 to + 0.4) | PP-SWR-001, 005, 006, 007 (closed loop), 064, 068 (closed loop), 069 (closed loop), 070 (closed loop) |
| S2 | LCC engagement with center offset | 90 km/h. Measure offset and heading at LCC takeover. a) 0.2 m and 0°. b) 0.4 m and 1° inward. c) 0.5 m and 2° outward. d) 0.4 m outside an R = 500 m curve. e) 0.5 m at 130 km/h | PP-SWR-002, 052, 053, 067, 070 (closed loop), 071 (closed loop) |
| S3 | LCC offset when passing an adjacent-lane truck | Truck width 2.5 m, no vehicles in the opposite lane. a) 5 m/s slower. b) 2 m/s slower. c) 10 m/s slower. d) Truck 0.1 m from the marking. e) Truck encroaches 0.3 m beyond the marking | PP-SWR-002, 055, 056, 057, 058, 059, 066, 070 (closed loop) |
| S3b | A large vehicle overtakes from behind in a narrow lane | Truck is 5 m/s faster and detected only by corner radar before drawing alongside. a) Opposite side empty, lane 3.5 m. b) Passenger car on the opposite side. c) Truck on the opposite side. d) As a, lane 3.0 m. e) As c, lane 2.75 m | PP-SWR-056, 057, 065 (b), 066 (a, d) |
| S4 | LKA for lane drift on a straight road | a) 72 km/h, dashed marking, v_lat 0.2 m/s; b) 72 km/h, solid marking, 0.4; c) 90 km/h, 0.6; d) crosswind-induced drift; e) cross slope-induced drift | PP-SWR-032, 049, 080, 081, 084 (closed loop), 085 (closed loop), 086 (closed loop), 087 (closed loop), 090, 094 (closed loop), 110, 112, 114 |
| S4b | LKA for lane drift in a curve | 90 km/h. a) R = 1000 m, outward drift at 0.3 m/s; b) R = 500 m, outward; c) R = 500 m, inward; d) R = 250 m, outward, with only 0.5 m/s² remaining within the LKA limit; e) outward drift in the clothoid | PP-SWR-032, 049, 085 (closed loop), 090, 094 (closed loop), 110, 112, 114 |
| S5 | Solid-marking ELK with LKA disabled | a) 72 km/h, v_lat 0.2. b) 0.4. c) 0.6. d) 90 km/h, 0.4. e) Double marking. f) 72 km/h, 0.5 | PP-SWR-032, 049, 080, 082, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S6 | Road-edge ELK | Passenger side. a) road edge only, v_lat 0.2; b) road edge only, 0.6; c) dashed center marking with no marking by the edge; d) barrier as the road edge; e) 90 km/h, 0.4 | PP-SWR-032, 049, 080, 082, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S6b | Lane widening | LCC active. a) Right shoulder widens by 1.5 m over 100 m. b) Exit fork. c) Lane added on the left. d) Widening on an R = 500 m curve. e) Widening during offset for a truck on the opposite side | PP-SWR-050, 060 (closed loop) |
| S7 | ELK for an oncoming vehicle | Other vehicle 1.5 m from the inner edge of the center marking, with 10% overlap without intervention. a) both at 72 km/h, v_lat 0.2; b) 0.4; c) 0.6; d) other vehicle at 90 km/h; e) on a curve with R = 500 m | PP-SWR-049, 082, 085 (closed loop), 088 (closed loop), 094 (closed loop), 111, 113, 115 |
| S8 | ELK for an overtaking vehicle | a) Other vehicle at 80 km/h, ego vehicle at 72 km/h, drift at 0.2 m/s. b) Both at 72 km/h, drift at 0.4. c) Turn indicator 1.0 ± 0.5 s before steering, 0.5 m/s. d) As c, 0.7 m/s. e) Other vehicle at 100 km/h, drift at 0.4. The additional late case injects ELK REQUEST after the front tire has crossed the marking | PP-SWR-049, 082, 085 (closed loop), 088 (closed loop), 089, 094 (closed loop), 111, 113, 115 |
| S8b | Signaled lane change with a following vehicle at different distances | Gap at TLC = 0.8 s. a) 20 m, 2.2 m/s faster; b) 10 m, 2.2 m/s; c) 20 m, 8 m/s (TTC 1.1 s when the tyre crosses 0.3 m past the marking); d) 12 m, 10 m/s (TTC 1.2 s); e) 30 m, 14 m/s (requires 3.3 m/s²); f) 40 m, 8 m/s (TTC 3.6 s at 0.3 m past the marking). a, b, f: no intervention; c, d, e: intervention per ADAS Function Specification Section 6, step 5 | PP-SWR-082 (c, d, e), 085 (c, d, e, closed loop), 088 (c, d, e, closed loop), 094 (c, d, e, closed loop), 111 (c, d, e), 113 (c, d, e), 115 (c, d, e) |
| S8c | Sudden evasive steering with a vehicle in the adjacent lane | No turn indicator. a) v_lat 1.2 m/s; b) 1.5 m/s; c) steer and immediately steer back; d) steer during LKA intervention | PP-SWR-031 (d), 036 (d), 037 (d) |
| S9 | Function transitions | Use the stand-in arbitrator (Section 4.1). a) LCC on, LKA switches to ELK, LCC path starts at ego. b) After ELK completion, the arbitrator returns to LCC. c) Driver overrides LCC, then releases. d) Turn signal cancels the request. e) Driver switches LCC off on an R = 500 m curve. Repeat S9a once per library with the same FunctionRequests schedule | PP-SWR-030 (a), 031, 033 (b), 036 (d), 037 (d), 038, 039 (a, c), 040 (a, c), 042 (e), 049, 180, 181 |
| S10 | Travel close to a marking without drifting | a) DLC 0.2 m, v_lat near 0; b) DLC 0.4 m; c) cut a curve with R = 500 m; d) drive offset to one side when a truck is present; e) as a, at night, mode A |  |
| S11 | Motorway traffic congestion | LCC active. a) 0–30 km/h. b) 0–60 km/h. c) Stop for 10 s, then resume. d) Another vehicle cuts in at 20 km/h | PP-SWR-050, 054, 067 |
| S12 | Rain | μ = 0.5, nighttime camera noise, perception noise × 1.5. a) S1c; b) S4c; c) S7c; d) S4b-d | PP-SWR-001 (a), 094 (b, c, d, closed loop) |
| S13 | Slow EPS | S4c and S5c with EPS delay of a) 75 ms; b) 100 ms; c) 150 ms | PP-SWR-091 (a, b, closed loop), 094 (closed loop) |
| S14 | Lateral and longitudinal modules exchange constraints | Run twice, once with ACC reading LateralLimits and once with ACC ignoring it. a) S1b-a. b) Another vehicle encroaches by 0.5 m. c) Both. d) Loss of LongitudinalPlan mid-curve. e) S1f S-curve at 130 km/h (the R = 374 m segment requires 3.5 m/s²) | PP-SWR-009, 068 (closed loop), 069 (closed loop), 150, 151, 152, 153, 154 (d), 155 (d) |
| S15 | Center offset with objects on both sides | a) Trucks on both sides. b) Truck and barrier. c) Truck and passenger car. d) Trucks on both sides, lane 3.0 m. e) Barriers on both sides. Lane boundaries have solid markings. Barriers are 0.5 m from the markings (team agreement) | PP-SWR-056, 057, 065 (c) |
| S16 | Repeated interventions | a) LKA COMPLETED, REQUEST holds for another 1 s; b) as a, REQUEST clears for 0.2 s, then returns; c) three drifts at 0.4 m/s, each subsequent drift starting 2 s after COMPLETED; d) as c, with solid-marking ELK; e) second intervention starts 0.2 s after COMPLETED | PP-SWR-034 (a, b), 035 (c, d, e), 041 (a, b), 049, 094 (closed loop) |
| S17 | Driver changes lanes while LCC is active | The lane model switches lanes as the vehicle crosses the marking. a) straight road at 90 km/h, 4 s; b) 2.5 s; c) curve with R = 500 m; d) two consecutive lane changes; e) lane change flag delayed by one frame | PP-SWR-039, 040, 061 |
| S19 | Lane width and vehicle width | LCC at 90 km/h on a straight segment followed by an R = 500 m curve. a) 2.5 m lane, VP-1. b) 2.5 m, VP-5. c) 5.5 m, VP-2. d) 3.0 m, VP-4, adjacent 2.5 m truck 5 m/s slower. e) As d, trucks on both sides. f) VP-5, LCC engages in a 3.5 m lane that narrows to 2.5 m over 100 m as the right edge moves inward | PP-SWR-050, 062, 063 (b, f) |
| S20 | ELK in a curve | 90 km/h, 3.5 m lane, LKA off. a) Solid marking, R = 500 m, drift outward at 0.4 m/s. b) As a, drift inward. c) Solid marking, R = 250 m, drift outward (required a_y 2.5 m/s²). d) Outer road edge, R = 500 m, drift outward. e) Inner road edge, R = 500 m, drift inward | PP-SWR-032, 082, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S21 | Drift with adjacent-lane traffic | 72 km/h. a) Passenger car alongside on the drift side, straight road, drift at 0.4 m/s. b) As a, R = 500 m and drift outward. c) As b, drift inward. d) Passenger car in the adjacent lane opposite the drift. e) Passenger cars in both adjacent lanes | PP-SWR-032, 082, 085 (closed loop), 088 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S22 | LCC follows the lead vehicle after marking loss | Lead travels at the same 50 km/h, at 25 m, with a 3.5 m lane and LCC on. a) Car, both markings lost for 20 m and then restored. b) Car, both markings lost for 3.8 s to observe the 30 m limit and T_coast expiry. c) As a, on an R = 200 m curve. d) Truck, both markings lost for 25 m. e) As a, lead shifts laterally at 0.8 m/s | PP-SWR-170 (a, c, d, e), 171 (b), 172 (b, c, e), 173 (b), 174 (a), 175 (a, c, d, closed loop), 177, 178 (a, c, d) |
| S23 | Lead-vehicle following entry inhibited | Both markings lost and nominal lead gap 25 m. a) Motorcycle. b) Speed 65 km/h. c) Lead at 60 m. d) Lead 1.5 m from the original lane center. e) Lead is not the ACC target | PP-SWR-171 (a–e), 177 |
| S24 | LCC short curve, tuning only | a) 110 km/h, 50 m entry clothoid, 30 m R = 450 m arc, 50 m exit clothoid (2.07 m/s², 83% of aysmax). b) 72 km/h, 20 m entry clothoid, 10 m R = 180 m arc, 20 m exit clothoid (2.22 m/s², 89% of aysmax, 2.5 s total). Include only in the technique comparison tuning split (Section 9.1), outside smoke, regression, and full suites |  |
| S25 | LCC in a mixed car and motorcycle corridor | Total width 4.5 m. The 3.5 m car portion and the 1.0 m motorcycle strip on the right are separated by a marking. a) Car passes motorcycle on a straight road. b) Motorcycle overtakes from behind. c) Car passes motorcycle on an R = 500 m curve. d) As a, empty motorcycle strip. Score DLC using the car portion boundaries | PP-SWR-050, 051 (closed loop), 067, 070 (closed loop) |
| S26 | LCC with an ending adjacent lane | Ego lane remains 3.5 m wide. Adjacent lane tapers from 3.5 m to zero over 110 m. a) Merge from right. b) Merge from left. c) As a, on an R = 500 m curve. d) As a, without merging traffic | PP-SWR-050, 051 (closed loop), 067, 070 (closed loop) |
| S27 | Lead leaves its lane during marking loss | Lose boundaries for 7 s at 50 km/h. The lead leaves after ego has had time to enter FOLLOW. a) Next ACC target is a car. b) Next target is a motorcycle. The original lead accelerates in a and b. c) Lead leaves and slows, with no target left. d) Lead stays in lane. Confirm FOLLOW of the initial vehicle. In a–c, verify LeadTarget matches the new ACC target or both report no target during the dropout | PP-SWR-170, 171, 172, 173, 174, 175 (closed loop), 176, 177 |
| S28 | LKA and ELK across a curvature reversal | S-curve with two R = 800 m arcs connected by a clothoid, at 72 km/h. a) LKA drifts outward from the first curve. b) LKA drifts inward. c) Solid-marking ELK drifts outward. d) Solid-marking ELK drifts inward. Confirm the rear axle center crosses the curvature sign change during the same intervention | PP-SWR-032, 049, 080, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 094 (closed loop), 110 (a, b), 111 (c, d), 112 (a, b), 113 (c, d), 114 (a, b), 115 (c, d) |
| S29 | LCC in a mixed lane with camera marking misdetection | Total width 4.5 m, with a 3.1 m car portion and a 1.4 m motorcycle strip beyond a dashed separator. The mentor specified more than 3 m for cars. Widths are chosen so centering on the full corridor makes a tire overlap the motorcycle strip. At 58 km/h, camera reports the outer marking in place of the separator. a) Every second frame for 6 s. b) 0.5 s wrong alternating with 0.5 s correct. c) Continuously for 5 s. d) Wrong at LCC engagement for 3 s. e) Correct position but reported as solid for 0.5 s at a time. f) Wrong position and reported dashed for 3 s. g) Separator disappears in 0.5 s intervals. h) As b, on an R = 500 m curve | PP-SWR-050, 051 (closed loop), 067, 070 (closed loop), 122 (closed loop) |
| S30 | Lead-vehicle following boundary conditions | Lose all boundaries unless stated. Gap is ego front to lead rear bumper. a) 59 km/h, 25 m gap. b) 61 km/h. c) Enter at 58 km/h, then exceed 60 km/h while following. d) Lose markings on an R = 60 m curve, with steering-wheel angle about 41°. e) Enter that curve while following. f) Lead drifts laterally at 1.0 m/s at loss. g) Lose only ego-lane markings. h) Lose all markings with two road edges still present. i) 0.8 m gap at 15 km/h. j) 49 m. k) 51.5 m. l) Markings return for one frame between two loss intervals at 20 km/h. m) Lead stops. n) Stop-and-go traffic | PP-SWR-051 (g, h, closed loop), 147 (g, h), 148 (g, h, closed loop), 170 (a, c, e, j, l, m, n), 171 (b, d, f, g, h, i, k), 172 (c, e), 173 (c, e), 174 (l), 175 (a, j, l, m, n, closed loop), 177 |
| S31 | ELK with an oncoming motorcycle | 3.85 m lane, dashed center marking, LKA off. v_lat and d2 per CA 002 2.1. a) 70 km/h, 0.3 m/s. b) 80, 0.5. c) 90, 0.4. d) 100, 0.6. With the motorcycle at 80 km/h and 0.4 m/s lateral speed: e) 0.25 m closer to the marking. f) 0.25 m farther. g) 100% contact point. h) 120% | PP-SWR-032, 049, 080, 082, 084 (closed loop), 085 (closed loop), 088 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S32 | ELK with an overtaking motorcycle | As S31, with the motorcycle 10 km/h faster. a) 70 km/h, 0.3 m/s. b) 90, 0.5. c) 120, 0.4. d) Turn signal on, 70, 0.5, R = 800 m. At 80 km/h and 0.4 m/s: e) 0.25 m closer to the marking. f) 0.25 m farther. g) 75% contact point | PP-SWR-032, 049, 080, 082, 084 (closed loop), 085 (closed loop), 088 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S33 | ELK with oncoming or overtaking cars | As S31, using a car. Oncoming: a) 70 km/h, 0.3. b) 100, 0.6. Overtaking: c) 90, 0.4. d) 120, 0.2. At 80 km/h and 0.4 m/s: e) Oncoming, 100%. f) 80%. g) Overtaking, 0.25 m closer to the marking. h) 0.25 m farther. i) 75% | PP-SWR-032, 049, 080, 082, 084 (closed loop), 085 (closed loop), 088 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S34 | High-speed road-edge ELK with a nearby barrier | Right side. Grass edge: a) 80 km/h, v_lat 0.7. b) 100, 0.5. c) 100, 0.7. Highway without shoulder, solid marking and barrier about 0.3 m from the outer edge, v_lat 0.4: d) R = 250 m, drift outward. e) R = 400 m, drift inward. f) Straight at 90 km/h | PP-SWR-032, 049, 080, 082, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 094 (closed loop), 111, 113, 115 |
| S35 | LCC with lead braking, cut-in, and cut-out | ACC on. a) Lead brakes at 4 m/s² from 50 km/h with 0.4 m offset. b) As a, R = 300 m. c) Car cuts in, 120 versus 70 km/h, TTC 3 s. d) Car cuts in, 50 versus 10 km/h, a_y 0.5 m/s². e) Lead cuts out and reveals a 20 km/h vehicle. f) As e, R = 500 m. g) Truck cuts in on an R = 400 m curve | PP-SWR-050, 051 (closed loop), 056 (g), 067, 070 (closed loop) |
| S36 | Two lanes without physical median separation | Oncoming left lane, double solid centerline, 80 km/h, and a 2.5 m oncoming truck. LCC: a) Truck crosses the centerline by 0.3 m. b) As a, R = 500 m. c) Truck drives 0.1 m from the marking. ELK with ego drifting left: d) Straight, v_lat 0.3. e) R = 800 m, 0.4 | PP-SWR-032 (d, e), 049 (d, e), 051 (a, b, c, closed loop), 055 (a, b, c), 056 (a, b, c), 058 (a, b, c), 066 (a, b, c), 070 (a, b, c, closed loop), 080 (d, e), 082 (d, e), 084 (d, e, closed loop), 085 (d, e, closed loop), 088 (d, e, closed loop), 090 (d, e), 094 (d, e, closed loop), 111 (d, e), 113 (d, e), 115 (d, e) |
| S37 | Truck stopped on the shoulder | LCC at 90 km/h with a stationary 2.5 m truck on the right. a) 0.1 m from the marking. b) 0.4 m into the ego lane. c) As b, R = 500 m | PP-SWR-051 (closed loop), 056, 070 (closed loop) |
| S38 | Truck encroachment on curve entry | LCC at 80 km/h. Same-direction truck in the adjacent lane is 5 m/s slower. a) Outer-side truck encroaches 0.3 m throughout an R = 300 m curve. b) Inner side. c) Same curve, truck encroaches 0.5 m while alongside, then returns. d) Oncoming truck on R = 250 m encroaches 0.4 m at 70 km/h. e) As c, on a straight road | PP-SWR-051 (closed loop), 055, 056, 058 (a, b), 066 (a, b), 070 (closed loop) |
| S39 | Lead-vehicle following with motorcycles | All boundaries lost at 40 km/h with a car 25 m ahead. a) Motorcycle filters into the gap. b) Filters in, then cuts out. c) Weaves near the marking outside the following corridor. d) Travels ahead of the car | PP-SWR-170 (c, d), 171 (a, b), 172 (a, b), 173 (a, b), 175 (c, d, closed loop), 177 |
| S40 | Unmarked road with edges only | LCC. a) Width 3.5 m, 50 km/h. b) Width 2.5 m, 40 km/h. c) R = 250 m, 60 km/h. d) Width 5.5 m | PP-SWR-050, 051 (closed loop), 070 (closed loop), 147, 148 (closed loop) |
| S41 | Mountain S-bend | LCC active. The two turns bend in opposite directions. a) About 50° per turn, R = 80 m, 40 km/h. b) About 64°, R = 45 m, 30 km/h. f) 90°, R = 60 m, 50 km/h, longitudinal control ignores LateralLimits. g) 75°, R = 60 m, 40 km/h, 25 m camera view | PP-SWR-001, 003, 005 (f), 006 (f), 007 (f, closed loop), 050, 051 (closed loop), 067, 070 (closed loop) |
| S42 | Far-left ego lane ends | LCC active on a straight road with four same-direction lanes. Ego starts in the center of the left lane, which tapers from 3.5 m to zero. The three lanes to the right keep their width. a) 72 km/h, 110 m taper. b) 72 km/h, 60 m. c) 90 km/h, 110 m. The driver provides no steering input. Score DLC while clearance is sufficient and `lane_too_narrow` when the lane is too narrow | PP-SWR-051 (closed loop), 063 |
| S43 | Mountain hairpin | LCC active, R approximately 25 m, 20 km/h, 25 m camera view. a) Left 180°, with parallel straights in opposite directions. b) Left 150°. c) Left 165°. d) Right 180°. Ego traverses the entire turn and continues along the exit straight | PP-SWR-001, 003, 050, 051 (closed loop), 067, 070 (closed loop) |

### 5.1 Regulatory and assessment test cases {#benchmark-regulatory}

The table maps each protocol test to a scenario. Tests assigned to other modules (Lateral Controller, EPS, ADAS Functions) are marked "None".

| Document and section | Test | Protocol test points | Pass criteria | Scenario | Notes |
|---|---|---|---|---|---|
| R79 Annex 8, 3.2.1; R171 Annex 4, 4.2.5.1.1.1.1 | Lane keeping in a curve | Hands off at constant speed. The curve requires 80–90% of aysmax | The front tire does not cross the outer edge of the marking. Jerk ≤ 5 m/s³ | S1 (g) | aysmax is constant over 10–130 km/h, so test one range |
| R79 Annex 8, 3.2.2; R171 Annex 4, 4.2.5.1.1.1.2 | Maximum a_y | The curve requires > aysmax + 0.3 m/s². Disable curve deceleration | a_y within the R79 5.6.2.1.1 limits and jerk ≤ 5 m/s³ | S1b (a, b, c), ACC ignores LateralLimits | Run until the vehicle has been on the arc for about 7 s to cover the 2 s measurement window in 5.6.2.1.1 |
| R79 Annex 8, 3.2.5 | Lane departure warning | The curve requires aysmax + 0.1 to + 0.4 m/s² | Warn by the time the front tire crosses the marking and continue assistance | S1b (f) | Warning uses `lateral_limit_reached` |
| R79 Annex 8, 3.1, 3.2.3, 3.2.4 | CSF warning, override force, hands off | — | — | None | ADAS Functions, Lateral Controller, EPS |
| R79 Annex 8, 3.3.1, 3.3.2 | ESF with an adjacent-lane vehicle | An adjacent-lane vehicle approaches unintentionally (3.3.1); intentional lane change (3.3.2) | Stay in the original lane and warn no later than intervention onset | S7 (a, b, c, d, e), S8 (a, b, c, d, e) | 3.3.1: S7 and S8 (a, b, e); 3.3.2: S8 (c, d). ADAS Functions is responsible for the warning |
| R79 Annex 8, 3.3.3 to 3.3.5 | ESF with objects in the road, missing markings, or incorrect response | — | — | None | Outside the ELK function and the project's ODD |
| R171 Annex 4, 4.2.4.1, 4.2.5.1.1.2 | Lane position, extended tests | Standard S-curve and multiple curvatures and speeds. At least one case exceeds declared a_y. Include markings, road edges, and a single marking | Stay in the lane with stable motion | S1 (f), S14 (e), F04, F21 | R171 requires ≥ 90% of tests to pass (Annex 3 Appendix 4). The project requires all tests to pass |
| R171 5.3.7.1.1.1, 5.3.7.1.3 | Adjust speed to curvature | — | A speed strategy is defined and can be described | S14 | Software Architectural Design Section 6.2 |
| EU 2021/646 Annex I Part 2, 5.3.3; 3.6.2 | ELK lane keep | Solid marking, left and right. 72 ± 1 km/h. Drift arc R ≥ 1200 m followed by hands off. v_lat 0.2 and 0.5 ± 0.05 m/s | DTLM stays within the −0.3 m departure limit | S5 (a, f) | Section 3.6.2 gives v_lat ranges of 0.2–0.5 m/s up to 100 km/h and 0.2–0.3 m/s above 100 km/h |
| EU 2021/646 Annex I Part 2, 5.3.2 | ELK override | Driver overrides during intervention | Steering assistance does not drop abruptly after override | S9 (c) | EPS is responsible for force ≤ 50 N |
| EU 2021/646 Annex I Part 2, 4.3; Euro NCAP LSS 7.2.6 | LDW | — | — | None | ADAS Functions is responsible for the warning |
| Euro NCAP LSS 7.2.3, 7.2.5; SA 4.3.2 | LKA with dashed and solid markings | 72 km/h, drift arc R = 1200 m, v_lat 0.2–0.6 m/s in 0.1 m/s steps, both sides | DTLE ≥ −0.3 m | S4 |  |
| Euro NCAP LSS 7.2.4.1, 7.2.4.2; SA 4.3.3 | ELK with a road edge or solid marking | Passenger-side road edge alone, or a dashed center marking with no marking at the edge. Solid marking on either side. v_lat 0.2–0.6 m/s in 0.1 m/s steps | DTLE ≥ −0.1 m for road edges and ≥ −0.3 m for markings | S5, S6 |  |
| Euro NCAP LSS 7.2.4.3; SA 4.3.3.4 | ELK with an oncoming vehicle | Other vehicle 1.5 m from the inner edge of the center marking, with 10% overlap without intervention. Driver side, v_lat 0.2–0.6 m/s | No collision | S7 |  |
| Euro NCAP LSS 7.2.4.4; SA 4.3.3.4 | ELK with an overtaking vehicle | Both at 72 km/h, and 80 versus 72 km/h. Unintentional drift v_lat 0.2–0.6 m/s. Intentional drift with turn indicator at 1.0 ± 0.5 s, v_lat 0.5–0.7 m/s, and arc R = 800 m | No collision | S8 |  |
| Euro NCAP LDC 3.2.1, 3.2.2 | Oncoming and overtaking car ELK (2026) | Oncoming at equal speed, 50–100 km/h, v_lat 0.3–0.6. Overtaking at +10 km/h, v_lat 0.2–0.7, or 0.5–0.7 with turn signal on | No collision | S33 | Use speeds within the ELK ODD (70 km/h and up). Also test 0.4 with the turn signal on |
| Euro NCAP LDC 3.2.3, 5.2.3.1 | Oncoming motorcycle ELK | Motorcycle center 1.0 m from inner marking edge, 50–100 km/h, v_lat 0.3–0.6, 110% contact point | No collision and clearance > 0.3 m | S31 | Same as above |
| Euro NCAP LDC 3.2.4, 5.2.3.1 | Overtaking motorcycle ELK | Motorcycle +10 km/h, 1.0 m from marking, v_lat 0.2–0.7, 25% contact point | No collision and clearance > 0.3 m | S32 | Same as above |
| Euro NCAP LDC 3.1.3, 5.2.2.1 | Road-edge ELK (2026) | Passenger side, 50–100 km/h, v_lat 0.2–0.7 | DTLE ≥ −0.1 m | S34 (a, b, c) | Use speeds from 70 km/h. The team adds nearby barrier cases (d, e, f) |
| R171 Annex 4, 4.2.5.2.4 | Lead-vehicle braking | 50 km/h, braking up to 4 m/s², center offset up to 0.5 m. Also test on a curve | No inappropriate change in control behavior | S35 (a, b) | Score lateral behavior |
| R171 Annex 4, 4.2.5.2.5 | Lead-vehicle cut-out | 70 versus 50 km/h, 1.5 m/s², TTC 3 s to a stationary object | Same as above | S35 (e, f) | Object ahead travels at 20 km/h because the stand-in ACC does not brake for stationary objects |
| R171 Annex 4, 4.2.5.2.6 | Vehicle cut-in | 50 versus 10 km/h, TTC 0 s. 120 versus 70 km/h, TTC 1.5 s | Same as above | S35 (c, d, g) | TTC 3 s or more because the stand-in ACC decelerates by at most 3 m/s² |
| R79 Annex 8, 2.4 | Measuring a_y and jerk | At the center of gravity, sample at ≥ 100 Hz. Apply a fourth-order Butterworth filter with 0.5 Hz cutoff. Jerk is a 0.5 s moving average of the derivative | — | Closed-loop LCC, LKA, and ELK | Score Trajectory. Report vehicle measurements for information (Section 8.2) |

Record each protocol matrix row in `*.protocol.xosc` and run it in regression and full. Euro NCAP uses both sides for markings, the passenger side for road edges, and the driver side for target vehicles. The Euro NCAP matrix uses a width of 3.7 m between inner boundary edges per Section 6.1.3.1, with the same geometry across profiles. The EU matrix uses both sides and v_lat of 0.2 and 0.5 m/s. Anchors and coverage samples use separate distributions. The Euro NCAP LDC matrix for S31–S34 runs in full and uses 70–100 km/h (up to 120 km/h for overtaking), d2 from CA 002 2.1, and standard contact points.

### 5.2 Functional, logical, and concrete scenarios {#benchmark-scenario-levels}

The three PEGASUS scenario levels also form the framework of ISO 34502.

| Level | Definition | Location |
|---|---|---|
| Functional | Written description of the road, ego vehicle, other vehicles, faults, and pass criteria | Section 5 tables |
| Logic | Range of values for each parameter | `benchmark/scenarios/` contains ASAM OpenSCENARIO XML scenarios (`.xosc`) with `ParameterDeclarations`, parameter ranges (`ParameterValueDistribution` with `DistributionRange` or `DistributionSet`), and ASAM OpenDRIVE roads (`.xodr`) |
| Concrete | One value for every parameter | Generated from the logical scenario. Variants a, b, c, and so on in Section 5 are concrete anchors with fixed IDs |

| Group | Common parameters | Range |
|---|---|---|
| Road | Lane width and boundary type on each side | 2.5–5.5 m (Software Requirements Specification Section 5). Dashed, solid, and double markings, and road edges |
| Ego vehicle | Speed and vehicle profile | Operating range of the function (ADAS Function Specification Section 7). VP-0 to VP-5 |
| Sensors and timing | Lane model noise and camera latency | F01; Q1 |
| Longitudinal module | ACC mode | Reads or ignores LateralLimits |

Scenario-specific parameters (radius, v_lat, other vehicles, and so on) and their ranges are declared in the scenario files. Where a protocol specifies a range, use the test points in Section 5.1.

**Selecting concrete cases**

1. Anchors. Use every variant in Section 5.
2. Boundaries. Use each parameter at the minimum and maximum of its range with the other parameters at nominal values.
3. Pairwise. Use all pairs of minimum, nominal, and maximum values for any two parameters.
4. Random. Use Latin hypercube sampling within the ranges with a fixed seed. Use four points per parameter with more than one value, including vehicle profile, up to 24 points (team agreement).

| Suite | Coverage | When to run |
|---|---|---|
| Smoke | Anchors, VP-0, one seed | On every code change |
| Regression | Anchors and boundaries, with profiles as listed below. One seed, or two per test cell with noise | For each major planner change and before closing a trade study |
| Full | All four selection methods, with profiles and seeds as listed below | Before each baseline |

Regression runs only the anchors for S29–S43, F27, and F28. Boundary cases, protocol matrices, and sampled cases for these IDs run in full (team agreement).

Vehicle profiles for Regression and Full, and seed counts for Full (team agreement):

| Case type | Profile | Seeds with noise, Full |
|---|---|---|
| Scenario anchors, protocol grids, and combined cases (Section 6.2) | VP-0 through VP-5 | 10 |
| Fault anchors (Section 6) | Boundary profile set (Section 4.4) | 10 |
| Boundary, pairwise, and Latin hypercube samples | Treat vehicle profile as a sampling parameter: VP-0 through VP-5 for scenarios, and the boundary profile set for faults. Use one profile per point. Pairwise sampling covers every pair of parameter values, including profile | 2 |
| Faults triggered by a planner phase (Section 6) | One profile per case, cycling through VP-0 to VP-5 | 2 |

- Scenario anchors retain all six profiles to reveal nonmonotonic behavior across profiles.
- Fault cases use the boundary profiles because the profiles vary only along the dimensions listed in Section 4.4.

These suites define test depth. Section 5.3 defines the aspects tested. Each aspect can run at any of the three depths.

### 5.3 Test suites by aspect {#benchmark-aspects}

Each concrete case has two labels, difficulty and expected outcome. The test team assigns them using the Software Requirements Specification and the ADAS Function Specification. The aspect suites select cases by these labels.

**Difficulty.** If a case fits several levels, use the highest. The evaluator derives difficulty from the case parameters:

- L1 uses exact range endpoints: lane width 2.5 or 5.5 m, vehicle width 2.5 m, speed 10 or 130 km/h with LCC, and 70 or 130 km/h with LKA or ELK.
- L2 requests LCC when required a_y at peak road curvature (v²·κ) exceeds aysmax.
- L3: One fault, or a swept simulator setting differs from the scenario value (Q1 through Q4). L4: Two or more faults. Count fault definitions (F codes and G combinations), rather than individual injection commands.
- L5 enables the LCC view-range condition, with view range divided by speed below `t_view_hwa`.

| Level | Case conditions | Examples |
|---|---|---|
| L0 | Inside the ODD, away from its limits, with no faults and required a_y ≤ aysmax | S1 (a), S4 (a) |
| L1 | At least one parameter is at the limit of the ODD or function range, such as lane width, speed, vehicle width, or lookahead time | S19 (a) |
| L2 | Inside the ODD, with required steering authority above the function's limit | S1b, S14 |
| L3 | One fault from Section 6 | F01 to F22, Q1 to Q4 |
| L4 | Fault combination from Section 6.2 | G01 (rainy night) |
| L5 | Outside the ODD or the function's operating range | Q4 with lookahead below `t_view_hwa` |

**Expected outcome.** Record the code from the second column in the scenario.

| Result | Code | Observable output |
|---|---|---|
| Drive | `drive` | A valid path from the planner handling the requested function each cycle except during intervals allowed by the requirements. For LCC, `lcc_mode` is other than NONE. For LKA and ELK, select `active_function` per PP-SWR-030 |
| Drive with limits | `drive_limited` | Same as Drive, with flags set as required, including `lateral_limit_reached` (PP-SWR-007) and `lane_too_narrow` (PP-SWR-063) |
| Refuse | `refuse` | Do not start the function (PP-SWR-047, 089, 146), or set `path_valid = false` and `lcc_mode` and `active_function` to NONE within the requirement's time limit (PP-SWR-124, 142 through 145) |

Score both directions.

- **Missed refusal.** If the planner keeps driving in a Refuse case, fail the case's requirement.
- **Unwarranted refusal.** In a Steering or Limited steering case, fail PP-SWR-030 or PP-SWR-067 if `active_function` differs from the PP-SWR-030 selection for LKA/ELK, or `lcc_mode` is NONE while LCC is in REQUEST, and none of PP-SWR-124 or 142 through 145 applies.
- Score unnecessary refusals cycle by cycle. For LKA and ELK, start scoring when the planner starts the intervention for that REQUEST and stop at COMPLETED. Score failures to start an intervention at the case level.
- Exclude the cycle immediately after the selected function changes (PP-SWR-038). Also exclude periods when an input required for the path is unusable (PP-SWR-124, 142, 145) and the 1 s after input recovery (the upper bound of `T_coast`, Software Requirements Specification Section 7). Loss of a required input ends the ongoing LKA or ELK intervention; after recovery, count that function again only when it starts for a new REQUEST (PP-SWR-045).

**Aspects**

| Suite | Question | Coverage |
|---|---|---|
| B0 Conformance | Does the planner satisfy the call contract? | Section 11. Run before any other suite. Uses no scenarios |
| B1 Nominal | Does it drive correctly under nominal conditions? | L0 |
| B2 Regulatory | Does it pass the protocol tests? | Protocol grid in Section 5.1 |
| B3 Performance limit | Does it behave correctly at the ODD boundary and beyond steering authority limits? | L1, L2 |
| B4 Robustness | Does it behave correctly under sensor, timing, and integrity faults? | L3, L4 |
| B5 Degradation and refusal | Does it degrade and refuse at the right times while avoiding unnecessary refusals? | Drive with limits and Refuse cases, L5, and S10 |
| B6 Comfort | Is the path smooth? | Driver experience performance targets (Section 8.2) on B1 cases |
| B7 Flexibility | Does the same build and calibration work on all vehicles? | Section 8.3 |
| B8 Compute | How long does the planner take to compute? | PP-SWR-016 on every case |

## 6. Fault injection {#benchmark-faults}

Inject each fault at three times. Time faults by frame capture timestamp. The lane model sends no flag (PP-ASM-009). Generate the Requirement column as in Section 5.

| Injection time | Trigger | Host cases |
|---|---|---|
| LCC steering steadily | Scheduled fault start time | S1 (a, c) |
| LKA or ELK activation | First cycle in which InterventionStatus reports the function's phase as ACTIVE | S4 (a), S5 (a). F01, F02, F04, F06, and F20 also use S6 (a), S7 (b), S8 (b), and S21 (a). F26 uses S6 (a) and S20 (d, e) |
| During the intervention | 0.2 s after activation (team agreement) | Same as the row above |

- Read injection timing from the planner's observable output. If the planner never enters ACTIVE, skip injection, still score the intervention requirement, and report the fault condition as not scored. It does not count as a faulted pass.
- Faults that last for the entire case (F13, F14, F18) do not use a time trigger.

| ID | Group | Fault | Level or form | Requirement |
|---|---|---|---|---|
| F01 | Lane model | c0 and c1 noise | a) daytime σ_c0 = 0.03 m, σ_c1 = 0.002; b) × 1.5; c) night or rain × 2.5 | PP-SWR-120 |
| F02 | Lane model | c0 jump without a flag | The entire lane model jumps in one frame. a) 0.3 m. b) 0.6 m. c) 1.0 m. In a–c, hold for 1 s before returning. d) 0.6 m, return after one frame. e) 0.6 m, hold | PP-SWR-121 |
| F03 | Lane model | Misidentified adjacent-lane marking | a) left marking jumps to L2 in one frame; b) as a, lasting 0.5 s; c) both markings jump to the adjacent lane with no lane change flag; d) old marking or crack offset by 0.5 m, lasting 2 s; e) as a, during ELK | PP-SWR-050, 122 (closed loop) |
| F04 | Lane model | Loss of one marking | a) Immediate loss on the left. b) Immediate loss on the right. c) Left-side confidence falls to 0 over 2 s. d) Right-side confidence falls to 0 over 2 s. e) Loss while lane width changes | PP-SWR-050, 092, 123 (a–d, closed loop) |
| F05 | Lane model | Loss of all boundaries: both ego-lane markings, adjacent-lane markings, and road edges | a) reconstruct for 0.5 s, then lose them; b) reconstruct for 1 s, then lose them; c) lose them for 0.5 s, then recover; d) loss mid-curve at R = 500 m | PP-SWR-043, 124 |
| F06 | Lane model | Incorrect curvature | All markings. a) c2 +0.0005 1/m on a straight road. b) −0.0005 1/m in a curve. c) c3 +4·10⁻⁶ 1/m², with the same curvature error as a at 40 m. d) As a, for 2 s. e) As a, during curve entry. Cases a, b, c, and e last 1 s | PP-SWR-125 |
| F07 | IMU | Noise | a) yaw-rate σ = 0.07 °/s, a_y σ = 0.004 m/s²; b) 0.14 °/s and 0.008 m/s² | PP-SWR-135 (a, b, closed loop) |
| F08 | IMU | Bias yaw rate | a) 0.1 °/s; b) 0.3 °/s; c) 1 °/s (uncompensated raw sensor) | PP-SWR-136 (a, b, closed loop) |
| F09 | Timing | Latency | Sweeps in Section 6.1 |  |
| F10 | Timing | Jitter, message loss | a) single loss; b) burst of 2; c) burst of 5; d) jitter ±20 ms | PP-SWR-126 |
| F11 | Timing | Late or out of order | Message arrives after a newer message | PP-SWR-127 |
| F12 | Timing | Transmission stops | Stop each input for longer than its timeout, then resume transmission (recovery) | PP-SWR-043 (Lane Model), 044 (Lane Model, recovery), 045 (Lane Model, recovery), 046 (v_y, in S5), 124 (Lane Model), 140 (Perception, in S3), 141 (Perception, in S5), 142 (IMU, speed, steering angle), 144 (v_y), 145 (FunctionRequests) |
| F13 | Timing | Camera slower than planner | 20 Hz versus 40 Hz, always present | PP-SWR-128 |
| F14 | Timing | Loss of clock synchronization | a) drift ±20 ppm; b) ±100 ppm; c) loss of gPTP for 10 s | PP-SWR-137 (a, b, c, closed loop) |
| F15 | Message integrity | Counter repeats, skips, or is stuck. A skip omits `count` sender values and subsequent messages retain the offset | Each channel; g) lane model skips 2, increment 3 within the limit | PP-SWR-129 (repeat, increment within limit), 130 (increment beyond limit, stuck) |
| F16 | Message integrity | Invalid flag | `valid = false`, qualifier FAULT | PP-SWR-130 (a, c), 142 (b) |
| F17 | Message integrity | CRC sai | Khung CAN | PP-SWR-130, 142 |
| F18 | Message integrity | CAN quantization | Per DBC scaling factor, always present | PP-SWR-139 (closed loop) |
| F19 | Timing | Future timestamp | a) lane model +5 ms; b) +15 ms; c) +50 ms; d) one frame at +50 ms; e) ObjectList +15 ms | PP-SWR-132 |
| F20 | Ego-motion | Invalid result | a) once; b) continuously; c) every other cycle; d) as b, during LKA | PP-SWR-043, 143 |
| F21 | Lane model | Both ego-lane markings lost, other boundaries remain | a) L2 and R2 remain, confidence ≥ `conf_inferred`. b) Only L2 remains. c) Only the right road edge outside the ego-lane corridor remains, for 5 s. d) As a, on a curve with R = 500 m. e) As a, with confidence between `conf_ego` and `conf_inferred` | PP-SWR-047, 050, 124 (e), 147 (a–d), 148 (a–d, closed loop) |
| F22 | Lane model | Short or changing view range without a flag | Enable the LCC view-range condition (Section 4.8) with host speed 25 m/s. a) All markings limited to 30 m for 0.5 s, shorter than `t_view_hold`, so LCC stays in control. b) R1 alone limited to 40 m through case end. c) All markings limited to 40 m for 2 s on curve entry. d) Alternate 30 m and nominal range frame by frame for 2 s. e) Report 150 m with the same polynomial and extrapolate beyond observed range for 1 s on curve entry. f) All markings limited to 15 m for 3 s (0.6 s look-ahead). LCC leaves REQUEST after `t_view_hold` and then resumes | PP-SWR-017 (e), 042 (f), 050, 149 (a, b, c, d, e, f, closed loop) |
| F23 | Message integrity | Out-of-range LongitudinalPlan | Inject values outside Interface Control Document 5.7 for 0.5 s. a) `v` = 3.4·10³⁸ m/s at every point (near the upper float32 limit). b) `v` = 500 m/s. c) `a` = 50 m/s². d) `v` = −5 m/s at point 30 only | PP-SWR-156 |
| F24 | Lane model | Hazard-side boundary jumps outward during intervention | Move the boundary on the drift side outward without a flag. a) 0.3 m. b) 0.6 m. c) 1.0 m. Hold a–c for 1 s, then restore. d) 0.6 m, restore after one frame. e) Gradually move 0.5 m over 0.5 s. Run on S4a, S5a, S6a, and S20a at intervention onset and 0.2 s later. Also run b and d on S20d/e at 0.2 s after ACTIVE. For ROAD_EDGE cases, verify that the planner receives the changed edge frame on the correct side during ROAD_EDGE ELK | PP-SWR-032, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 093 (a–e, closed loop), 094 (closed loop) |
| F25 | LeadTarget | LeadTarget fault during following | On S22a, inject from the LCC FOLLOW event with 0.2 s default delay. Also run b on S22b at 1.65 s after entering FOLLOW. Score the cumulative 30 m limit after LeadTarget recovers. Report not scored if a faulted frame fails to reach the planner. a) Drop one frame. b) Stop publishing beyond timeout. c) `id` jumps to an adjacent-lane vehicle. d) Triple position and heading noise. e) Change vehicle class to MOTORCYCLE | PP-SWR-170 (b on S22b), 171 (b on S22b), 172 (b on S22b, c), 173 (b on S22b), 176 (a, b, d) |
| F26 | Lane model | Unstable drift-side road edge during ELK | Road edge only. a) c0 noise σ = 0.05 m for 3 s. b) σ = 0.15 m. c) Outward jump 0.3 m every second frame for 2 s. d) Loss for 0.2 s. e) Loss for 1 s. f) Inward jump 0.5 m for 1 s. g) Confidence drops to 0.4 in 0.25 s intervals. h) Gradual outward drift 1.5 m over 5 s. Levels by team agreement | PP-SWR-032, 084 (closed loop), 085 (closed loop), 086 (closed loop), 090, 094 (closed loop) |
| F27 | Lane model | Overlapping old and temporary markings and road lettering | No flag. a) Left marking jumps inward 0.5 m every second frame for 2 s. b) As a, in 0.5 s intervals for 3 s. c) Both markings shift 0.5 m in 0.5 s intervals for 4 s. d) Both drift 0.6 m over 3 s and return immediately. e) Left marking shifts 0.3 m for 0.1 s, repeating every 0.5 s. f) As a, right marking. Levels by team agreement | PP-SWR-050, 051 (closed loop), 121 |
| F28 | Lane model | Poor visibility from tunnel transitions, glare, overpass shadows, standing water, worn markings, and heavy rain | a) Tunnel entry with nighttime noise and 40 m view for 4 s. b) Tunnel exit with all boundaries predicted for 0.2 s, then lost, 0.8 s total. c) Left marking lost for 0.3 s each second. d) Glare with noise and 20 m view for 2 s. e) Both ego-lane markings lost for 1.5 s. f) Confidence of both markings declines over 3 s. g) Heavy rain with noise and 30 m view for 4 s. Levels by team agreement | PP-SWR-050, 051 (closed loop), 120 (a, d, g), 123 (c, closed loop), 124 (b), 147 (e, f), 148 (e, f, closed loop), 149 (a, d, g, closed loop) |

### 6.1 Latency and view-range sweeps

Actual latency (mentor) and view range (PP-ASM-020) are unknown, so sweep multiple levels. Vary only simulator settings and keep the planner configuration fixed.

| ID | Sweep | Level | Requirement |
|---|---|---|---|
| Q1 | Camera latency (lane model, objects) | 0 / 50 / 100 / 150 / 200 / 300 ms, each with ±20 ms jitter | PP-SWR-012, 013, 131 (300 ms), 133 (200 ms) |
| Q2 | Filtered yaw-rate latency not reported to the planner | 0 / 25 / 50 / 100 ms | PP-SWR-138 (0–50 ms, closed loop) |
| Q3 | FunctionRequests latency | 20 / 40 / 60 ms. At 60 ms, the message exceeds the 45 ms maximum age in the Interface Control Document. The planner shall treat it as missing | PP-SWR-038, 048 |
| Q4 | Camera view range | End points 10 / 20 / 40 / 80 / 126 m and start points 0 / 5 / 10 m. Run on S1 (a, c, f) and S14 (a, e). Include lookahead times below `t_view_hwa` to evaluate the algorithm's capability. Run `python3 -m eval.matrix Q4` | PP-SWR-017, 050, 151 |

### 6.2 Fault combinations

1. Inject one fault at a time. The runner uses the host cases listed at the start of Section 6. Open-loop runs use anchors S1 (a, c), S4 (a, c), S5 (a, c), S7 (a, b), and faults F01, F02, F04, and F06 on S1 (a, c), S4 (a), S5 (a), and S7 (b), with VP-0. Run the rest closed loop. Use all fault levels on the host cases in Section 6.
2. Combined cases have fixed IDs:

| ID | Ca | Faults and conditions | Host cases |
|---|---|---|---|
| G01 | Rainy night | F01 (c), F04 (a), μ = 0.5, camera latency of 150 ms | S1 (c), S4 (c) |

### 6.3 IDs without traceability to planner requirements {#benchmark-trace-exempt}

| ID | Rationale |
|---|---|
| S10 | Tests the ADAS Functions module: no unintended activation while the vehicle travels near the marking without drifting. Used to select `tlc_lka` (Section 7) |
| F09 | Groups the latency sweeps; traceability is in Q1, Q2, and Q3 |

## 7. Calibration sweeps {#test-calibration}

| ID | Parameter | Sweep method | Selection basis |
|---|---|---|---|
| P1 | Planner calibration parameters (Software Architectural Design Section 11) | Sweep each parameter over its range with the others at their initial values, then sweep combinations around the best set | Meet all requirements on all profiles, then use performance targets in the priority order in Section 9 |
| P2 | ADAS Functions module `tlc_lka` | 0.6 / 1.0 / 1.5 s on S4 through S8 and S10 | Compare minimum DTLE (S4–S8) with the number of unintended activations (S10, target 0) |
| P3 | Other ADAS Functions calibration parameters | Same as P1 | Same as P2 |
| P4 | `T_end_margin` (T9), `trail_fit_max` (T12) | As P1, on S4, S5, S12, S20, S22 and F01, F02, F25 | Same as P1 |

Select on the tuning set and score on the test set. Use one calibration set for all profiles.

## 8. Pass criteria and metrics {#test-criteria}

### 8.1 Requirements: pass or fail {#benchmark-pass-fail}

A requirement passes when it passes in every scenario, variant, seed, and profile specified in the Verification column of the Software Requirements Specification.

A case run on another anchor counts as a run of that anchor and is also scored against its scope.

- For faults on a host case (Sections 6 and 6.2), combine the scope of the host case and each fault.
- For a variant listed as another anchor in Section 5, including S12 (a–d), S13 (a–c), and S14 (a, c), add that anchor's scope.
- Sampled cases in Section 5.2 retain their own scope because their parameters differ from the anchor.

| Metric | Measurement | Threshold | Requirement |
|---|---|---|---|
| Minimum DTLE | Minimum over the intervention from the outer edge of the front tire to the inner edge of the marking or to the road edge | ≥ −0.3 m (LKA and solid-marking ELK), ≥ −0.1 m (road-edge ELK) | PP-SWR-086, 091 |
| Clearance to adjacent-lane vehicle | Minimum lateral distance between the vehicles during ELK triggered by the adjacent-lane vehicle, only while their longitudinal extents overlap, including front and rear overhangs. Do not score an intervention with no alongside period | ≥ 0.3 m | PP-SWR-088 |
| DLC relative to actual lane | Minimum on each side. For PP-SWR-051, measure only when actual free space on each side is ≥ `free_space_min` | ≥ 0 | PP-SWR-051, 060, 122, 123, 148 |
| At COMPLETED | Actual DLC on both sides and actual center offset at the tick when LKA or ELK reports COMPLETED | DLC ≥ 0 and center offset ≤ 2·`d_end` | PP-SWR-084 |
| DLC reversal | Recovery starts when actual DLC on `side` first rises 0.02 m above its recorded minimum. After that point, measure the largest drop from the attained DLC peak | ≤ 0.1 m | PP-SWR-094 |
| Boundary jump during intervention | Actual DLC on both sides and DTLE in F24 | As PP-SWR-085 and 086 | PP-SWR-093 |
| Opposite-side DLC | Minimum DLC on the opposite side from intervention onset through the 1 s EPS handover after COMPLETED or cancellation. End the window at the next independent intervention | ≥ 0 | PP-SWR-085 |
| `lane_too_narrow` in a narrow lane | When actual free space on each side is < `free_space_min`, measure the fraction of valid-path cycles reporting `lane_too_narrow` | = 1 | PP-SWR-063 |
| a_y, added a_y, jerk | Measure on Trajectory for the function in control. Compute required a_y from actual lane curvature at the path point. Average jerk over 0.5 s | Per PP-SWR-001, 003, 110 to 115 | PP-SWR-001, 003, 110 through 115 |
| Wheel angle and steering wheel rate | On the path | Per the profile's VehicleConfig | PP-SWR-116, 117 |
| Continuity | Differences in lateral position, heading, and curvature between consecutive paths every cycle. Evaluate the new path within the reported lane model view range, transforming to t0 using actual vehicle motion. If no lane model is available, use the entire path | By the new path’s `time_from_start`: 0–1 s: ≤ 0.05 m, 0.005 rad, 0.0003 1/m; 1–2 s: ≤ 0.1 m, 0.01 rad, 0.0006 1/m; after 2 s: ≤ 0.2 m, 0.02 rad, 0.0012 1/m | PP-SWR-100 through 102 |
| Observed horizon | Compare `observed_horizon_s` with the time when the path leaves the reported lane model view range, on every cycle with a valid path and a lane model | ≤ 0.1 s | PP-SWR-018 |
| Start of the intervention path | At the start tick, compare rear-axle position and v_lat with ground truth in the lane frame | ≤ 0.1 m and ≤ 0.1 m/s | PP-SWR-080 |
| Completion | Track DLC, center offset, v_lat at the front axle, direction of travel at the rear axle center relative to lane heading, and added a_y of the applied path at each tick. Thresholds are `d_end` = 0.10 m and `v_lat_end` = 0.15 m/s (mentor) | Report COMPLETED for the correct function within 0.5 s after the tick when `T_end_hold` is met, and not before that tick | PP-SWR-032, 090 |
| Late ELK REQUEST | Measure front-tire DLC at the requested-side marking when the planner receives REQUEST. S8 late injects the request based on the nominal trajectory and verifies the condition using vehicle ground truth in SIL | Do not start ELK if DLC < −0.3 m | PP-SWR-089 |
| Requested-side marking unreliable | Status and confidence of the ego-lane marking on `side` in the lane model received when LKA or marking-based ELK starts | Do not start if the marking is not a reliable lane boundary | PP-SWR-092 |
| Fault response | Time when `path_valid` or `active_function` changes | Per requirement, timing error ≤ one cycle | PP-SWR-124, 142 through 145, 147 |
| Output and intervention selection | Event-based LccStatus and InterventionStatus values, `planner_id`, and LKA/ELK `Trajectory.header.valid` when NONE | Theo requirement | PP-SWR-010 through 015, 019, 030 through 047, 180 |
| Lead vehicle following | Compare per-cycle `lcc_mode` against entry V1 through V6 and maintenance M1 through M6 from ground truth in the original lane frame. Measure cycles to exit FOLLOW after an M condition fails | Correct `lcc_mode`, with FOLLOW exit within one cycle | PP-SWR-170 through 177 |
| Large-vehicle offset with traffic in the opposite lane | Measure over 0–1 s of the path with exactly one large vehicle alongside. If the opposite lane is empty and gap is sufficient, also measure the largest mean offset in the avoidance direction | 065 ≤ 0.02 m with a vehicle alongside or about to draw alongside on the opposite side. 066 maximum ≤ 0.12 m and mean reaches ≥ 0.08 m when space permits | PP-SWR-065, 066 |
| Sustained LCC centering | In nominal S1 and S2 with LCC in control for at least 1 s before case end, measure maximum actual center offset of the rear axle center over the last 1 s | ≤ 0.10 m | PP-SWR-071 |
| Limit flag at marking contact | `lateral_limit_reached` when a front tire starts to overlap a marking, with LCC in control and maximum required a_y > aysmax | true | PP-SWR-007 |
| Center offset near a large vehicle | Mean path deviation from actual lane center over 0–1 s, positive away from the large vehicle with the least clearance. Score cycles with LCC in control and a large vehicle alongside at clearance < `gap_truck_min`. For 055 take the minimum when no large vehicle is alongside on the opposite side. For 058 use the minimum at the first cycle the large vehicle draws alongside. For 056 take the maximum deviation toward the large vehicle. Longitudinal body extent runs from rear axle − 1 m to front axle + 1 m | 055, 058: > 0; 056: ≤ 0 | PP-SWR-055, 056, 058 |

SIL approximates the outer edge of the front tire using half of `vehicle_width` at the front axle. Including the mirrors in the width makes DLC and DTLE conservative by about 0.1–0.15 m. When investigating an S6 failure within this band, check the geometric approximation. Apply the thresholds specified in the requirements.

Additional scoring rules:

- Exclude `driver_override` from PP-SWR-051 scoring because the driver is steering.
- PP-SWR-039 and 040: use `pose.y` at Trajectory point 0 because `base_link` is at the vehicle’s position at t0.
- PP-SWR-153: each point’s v and a lie between the same-index LongitudinalPlan value and the value shifted by message age (Interface Control Document 5.7 specifies the common time grid). PP-SWR-154: v is constant and within 0.2 m/s of actual speed (team agreement), and a = 0.
- PP-SWR-034 and 041: score after COMPLETED while the function remains in REQUEST. PP-SWR-036, 037, and 042: score 0.5 s after the PP-SWR-038 exempt cycle when the function leaves REQUEST.
- PP-SWR-057 includes clearance to barriers and guardrails while LCC is steering.
- PP-SWR-061: score path pairs using frames from the 1 s after the lane model switches to the new lane.
- PP-SWR-091: score cases where actual EPS delay exceeds the VehicleConfig value, up to 100 ms.
- PP-SWR-062: in ODD boundary cases (label L1), score against all other requirements evaluated in the run.

A case expected to intervene must deliver REQUEST to the planner and produce a path for the corresponding function. If either is missing, fail the case and report the missing step. Exception: if the ego-lane marking on `side` in the lane model received by the planner is not a reliable boundary throughout the REQUEST, not starting is correct under PP-SWR-092.

Exclude the initial cycle of each LKA or ELK intervention from pairwise scoring for PP-SWR-100 through 102. Score PP-SWR-080 and 049 at that tick per PP-SWR-031. For PP-SWR-049 actual vehicle curvature is simulator yaw rate divided by vehicle speed. Exclude path pairs from PP-SWR-100 through 102 and 061 when `driver_override = true`, or when LKA or ELK is in REQUEST for LCC path pairs (see Consecutive paths). PP-SWR-039 still applies. Both paths in a pair must come from the same planner and have `Trajectory.header.valid = true`. Resume continuity scoring in the first cycle after override and on subsequent pairs.

### 8.2 Performance targets: measurement and ranking {#benchmark-metrics}

No pass thresholds. Report the worst value across all seeds and the degradation relative to the noise-free baseline.

| Metric | Measurement | Preferred direction | Target |
|---|---|---|---|
| Lateral deviation | Path relative to actual lane center, over 0–1 s | Smaller | PP-SWR-050 |
| LCC added a_y | Maximum during recentering or center offset | Smaller | PP-SWR-002 |
| LCC path lateral jerk | Peak and RMS | Smaller | PP-SWR-004 |
| Added lateral deviation due to latency | Q1 relative to zero latency for the same case, seed, and profile. Compute with `python3 -m eval.sweep_delta Q1 --key camera_latency_ms --base 0` | Smaller | PP-SWR-013 |
| Computation time | Host wall clock: mean, p95, p99, maximum | Smaller | PP-SWR-016 |
| Warning lead time | Minimum time from the limit flag being set until required a_y at the vehicle position exceeds aysmax | Longer | PP-SWR-064 |
| Time to clear the flag | Maximum time from maximum required a_y dropping below aysmax until the flag clears | Shorter | PP-SWR-008 |
| Recentering time | From LCC taking control to lateral offset ≤ 0.1 m | Shorter | PP-SWR-053 |
| Clearance during center offset | Minimum lateral distance from the actual vehicle body at the rear and front axles to the edge of the large vehicle while alongside | Larger | PP-SWR-057 |
| Return time after a large vehicle passes | From the end of the alongside interval until the actual vehicle's lateral deviation is ≤ 0.1 m | Shorter | PP-SWR-059 |
| LKA and ELK duration | From intervention path start to COMPLETED | Shorter | PP-SWR-081, 082 |
| LKA DTLE | As in Section 8.1 | Larger | PP-SWR-087 |
| Incorrect curvature | Lateral deviation over 2–3 s divided by the deviation of a path following the erroneous lane model exactly | Smaller | PP-SWR-125 |
| RMS steering wheel rate | Closed loop | Smaller | Secondary metric for PP-SWR-004 |
| Vehicle a_y | Maximum while LCC is steering in closed loop, measured as described below | Smaller | PP-SWR-068 |
| Vehicle lateral jerk | Maximum while LCC is steering in closed loop, measured as described below | Smaller | PP-SWR-069 |
| Vehicle DLC | Minimum across both sides relative to the actual lane while LCC is steering and actual free space on each side ≥ `free_space_min`, in closed loop | Larger | PP-SWR-070 |

Computation time is CPU time of the planner-calling thread on the development machine, including the SIL adapter and excluding operating-system preemption (PP-PR-061). These measurements describe the development host. Compare runs only on the same host.

S31–S34 report informational measures without pass thresholds per Euro NCAP LDC 5.2.1.1.1. Compare peak steering-wheel rate over a 0.1 s window against 20–40 °/s for v_lat 0.2–0.6 m/s, when steering-wheel angle changes by at least 5° at speeds ≥ 70 km/h. Compare rear-axle distance to the drift-side boundary 2 s after minimum DLC with the distance at case start.

ADAS Functions module metrics (calibration selection in P2 and P3): number of unintended activations in S10; difference in activation timing between modes A and B.

For S7 and S8, report whether the test vehicle collided with the target per Euro NCAP SA 4.3.3.4. For LKA and ELK, report a_y and jerk from vehicle ground truth using R79 Annex 8, 2.4. Both results are informational.

Measure vehicle a_y and jerk while LCC is steering per R79 Annex 8, 2.4 (PP-SWR-068, 069). Use lateral acceleration at the center of gravity from 1 kHz ground truth, filtered with a causal fourth-order Butterworth filter at 0.5 Hz initialized at steady state. Jerk is a 0.5 s moving average of its derivative.

Also report the longest period with a_y above aysmax + 0.3 m/s² using the same measurement. Compare with R79 5.6.2.1.1 (at most 2 s above aysmax + 0.3 and never above min(1.4·aysmax, 3.3) m/s²). This measure is informational pending a linked requirement.

### 8.3 Flexibility {#benchmark-flexibility}

- **Test set.** The assignment's minimum set, plus S2, S3, S5, S6, and S19, on VP-0 through VP-5. Use the same build and calibration set. In Regression and Full, run fault cases on the boundary profile set (Section 5.2).
- **Score.** (1) Requirement pass rate per profile, which must be 100% on all profiles. (2) Variation of each performance target across profiles: maximum, minimum, and worst profile. Compute variation on cases with at least two profiles.
- **Presentation.** Profile × metric table, marking the worst profile for each metric. Use only cases run on every profile in the run when reporting each profile’s worst value.

### 8.4 Severity and verdict {#benchmark-severity}

Derive the severity of each failure from the Software Requirements Specification Type column. Do not assign severity per case.

| Level | Applies to | Rationale |
|---|---|---|
| BLOCKER | Requirements of type Safety or with a safety goal, requirements of type Interface, failures of C1 or C2 (Section 11), and planner execution failures | A safety goal is violated or the receiver cannot use the output |
| MAJOR | Requirements of type Regulatory without a safety goal | Fails type approval |
| MINOR | Requirements of type Functional without a safety goal | Incorrect function behavior without a safety goal violation |
| — | Performance target | Measure and rank only (Section 8.2) |

- One failure on any case, profile, or seed suffices, as in Section 8.1.
- Planner execution failures include a process stopping during `pp_init` or `pp_step`, a call failing to return, and NaN or infinity in the output. Report simulator and evaluator errors separately and leave the affected case unscored.

| Verdict | When | Meaning |
|---|---|---|
| Fail | At least one BLOCKER failure | Vehicle integration is prohibited |
| Regulatory failure | No BLOCKER failures and at least one MAJOR failure | Type approval has not been achieved |
| Pass within the tested scope | No BLOCKER or MAJOR failures | This verdict does not establish safety. List any MINOR failures |

- Set the Integration-ready flag if C3 passes (Section 11).
- The report does not declare the planner safe (Section 3).

## 9. Ranking and comparison {#test-ranking}

### 9.1 Comparing techniques within one planner {#technique-comparison}

| Step | Criterion |
|---|---|
| 1a | Compare Section 8.1 requirements against the delivered technique as baseline. Disqualify a technique that fails any requirement the baseline passes for the same case, profile, and seed, even if it is smoother. List failures shared with the baseline and include them in the Section 8.4 conclusion |
| 1b | Compare LCC steering time (`path_valid = true` and `lcc_mode` other than NONE). Disqualify a technique if LCC steering time is more than one cycle shorter than baseline on any run. If a technique cannot produce a path, LCC stops steering and comfort is unmeasured during that interval |
| 2 | Safety performance targets are vehicle DLC (PP-SWR-070), clearance (057), and LKA DTLE (087) |
| 3 | Lane tracking and driver comfort targets are lateral deviation (050), vehicle a_y and jerk (068, 069), added a_y, path jerk, time to recenter and return, and intervention duration |
| 4 | Flexibility: variation across profiles |
| 5 | Use computation time to compare hardware cost. Also report maximum time, state sizes (`pp_lcc_state_size`, `pp_lkaelk_state_size`), and library size as unranked values |

- Use lateral deviation (050) in step 3. Vehicle DLC (070) directly measures clearance to the lane boundary, while departure from lane center is a proxy. A path that shifts inward on a curve can still yield greater DLC.
- Determine wins, losses, and ties for steps 2 through 5 using the paired comparison rule and tolerances in Section 9.2.
- Candidates: duration-based quintic or clothoid; Frenet sampling (Werling 2010); QP or MPC (Software Detailed Design). Run each technique with its own best calibration set (Section 7).
- Report results in a comparison table and reject at least one technique with a quantitative rationale (assignment). Generate the comparison from each technique’s suite results using `python3 -m eval.techniques`.
- Python computation time is for comparing techniques only and does not establish that a technique can run on an ECU.

### 9.2 Comparing planners {#planner-comparison}

- Include every planner submitted as a C library that passes C1 and C2 (Section 11).
- Compare the planners directly against each other.
- Run every planner with the same benchmark version, concrete cases, profiles, and seeds.

| Tier | Measure | Ranking |
|---|---|---|
| 1 | Verdict from Section 8.4 | Rank Pass within the tested scope first, followed by Regulatory failure and Fail. Among planners with a Fail verdict, fewer failed BLOCKER requirements ranks higher |
| 2 | Euro NCAP LSS score and pass rates for MAJOR and MINOR requirements | Higher Euro NCAP score first. Break ties with the higher mean pass rate |
| 3 | Performance targets in the four groups from Section 9.1, steps 2 to 5 | Pairwise win score within each group. Proceed to the next group only on a tie |

**Euro NCAP LSS score** (Euro NCAP SA v10.4.1, Sections 4.3.2, 4.3.3.6).

| Test | Scenario | Points |
|---|---|---|
| LKA with a dashed marking | S4 | 0.25 |
| LKA with a solid marking | S4 | 0.25 |
| ELK with only a road edge | S6 | 0.25 |
| ELK with a dashed center marking and no marking at the road edge | S6 | 0.25 |
| ELK with a solid marking | S5 | 0.50 |
| ELK with an oncoming vehicle | S7 | 0.50 |
| ELK with an overtaking vehicle | S8 | 0.50 |

- Award the points for a row when every corresponding case in the protocol grid (Section 5.1) meets the protocol criteria, as in Euro NCAP's scoring by combination.
- Score each profile separately. Use the lowest profile score as the planner score, with one calibration set across vehicles.
- Scoring eligibility conditions (ESC and default ELK enablement) and HMI points are the responsibility of other modules and are outside this scoring scope.

- A protocol grid row passes if there are no planner case-level failures and PP-SWR-086 passes (S4, S5, S6), or if there is no collision under SA 4.3.3.4 (S7, S8) and there are no planner case-level failures. Planner execution or evaluator errors fail the grid row. An assessment row with no grid rows earns no points.

**Pass rate.** For each requirement, divide passing runs by runs that score the requirement. Average across requirements with equal weights.

**Pairwise win score**

- Pair runs by concrete case, profile, and seed. For flexibility, pair by concrete case and seed and use the variation across profiles.
- For each performance target and pair of planners, compute the difference for each matched unit in the preferred direction specified in Section 8.2.
- Planner A wins against B if the 95% confidence interval of the mean paired difference lies wholly in A's favor and the absolute mean difference is at least the metric tolerance below. Bootstrap by unit with 10,000 resamples and a fixed seed (team agreement). Otherwise record a tie. The tolerance filters negligible differences that would otherwise count as wins because the near-deterministic simulator yields narrow intervals.
- Flexibility compares variation across profiles for the safety, lane-tracking, and driver comfort targets. Lower variation is better, with the original metric tolerance. Report absolute values only for targets outside the groups in Section 9.1.
- Report insufficient data and record a tie for any metric with fewer than four shared units.

| Metric | Dung sai |
|---|---|
| Vehicle DLC (PP-SWR-070), clearance (057), LKA DTLE (087) | 0.01 m |
| Lateral deviation (050) | 0.005 m |
| Vehicle a_y (068), added a_y (002) | 0.10 m/s²; 0.05 m/s² |
| Vehicle lateral jerk (069), path jerk (004) | 0.10 m/s³ |
| RMS steering-wheel rate (secondary metric for 004) | 5% of the smaller value |
| Time to recenter, return time, intervention duration (053, 059, 081, 082) | 0.1 s |
| p99 computation time (016) | 10% of the smaller value |

Tolerances are by team agreement. 0.1 s equals four 25 ms cycles. The 5% and 10% tolerances are relative because an absolute scale is unavailable or because development-host timing is noisy.
- A planner's score in a group is wins minus losses across all metrics in that group and all other planners (Copeland's method). Metrics have equal weight.

## 10. Results presentation {#test-reporting}

| Type | Content |
|---|---|
| Verdict | At the start of the report, give the verdict from Section 8.4 and the Integration-ready flag. For a Fail verdict, list every BLOCKER failure with its requirement ID, safety goal, case ID, profile, seed, first failure time, and MCAP file |
| Planner comparison | Report the verdict, Euro NCAP score, pass rate, pairwise win score per group, and absolute values for all metrics (Section 9.2) |
| Summary table | One row per technique: requirement pass or fail and worst value of each performance target across all seeds |
| Time series | d(t) of the path and vehicle with both lane boundaries; a_y; jerk; function in control; timing of function transitions and fault injection |
| Continuity | Differences between consecutive paths by cycle, with threshold lines |
| Theo v_lat | Minimum DTLE by v_lat for S4–S8, as in Euro NCAP |
| Latency sweep | Metric by latency level, one curve per technique |
| Flexibility | Profile × metric table |
| Computation time | Histogram with p95 and p99 |

## 11. Planner conformance {#planner-conformance}

- A planner under test is a C11 library conforming to `interfaces/c/pp_planner.h` (Interface Control Document Section 4, PP-ADR-013). The test team receives the built library and its `pp_version` string.
- Suite B0 checks what can be observed through the call contract. Algorithms, internal state, code structure, and MISRA compliance are outside its scope.

| Level | Check | Source | On failure |
|---|---|---|---|
| C1 API | Provide `pp_state_size`, `pp_init`, `pp_step`, and `pp_version` with planner prefixes (`pp_lcc_`, `pp_lkaelk_`). Build from `pp_types.h` for the same schema version, matching struct sizes and layouts to the generated header. Operate with state memory aligned to `PP_STATE_ALIGNMENT` | Interface Control Document Section 4 | Fail. Skip other suites |
| C2 Contract | `pp_init` does not return OK when VehicleConfig is missing or out of range. In that case no cycle publishes Trajectory. Each `pp_step` fills every output. Counters, timestamps, enum values, array sizes, and the 31 points over 0–3 s follow the Interface Control Document. Outputs contain no NaN or infinity. Missing inputs, `valid = false`, or values at the ends of a range do not stop the planner. `pp_version` returns a stable string with the version, commit, and calibration set ID | Interface Control Document Sections 4, 6. PP-SWR-010, 011, 014, 146 | Fail. Skip other suites |
| C3 Integration | The same input sequence produces bitwise identical output. Two interleaved instances give the same output as separate runs. The planner stays within its state memory, checked with guard bytes at each end. The symbol table contains no dynamic allocation, file reads, or system clock reads | Interface Control Document Section 4, PP-ADR-013 | Run other suites and leave the Integration-ready flag unset |

C2 input range endpoints. Keep the headers valid so the planner processes the payload.

| Input | Range | Source |
|---|---|---|
| CAN signals: IMU, steering angle, and speed | CAN encoding ranges converted to SI: yaw rate ±327.68 °/s, a_x and a_y ±32.768 m/s², steering wheel angle and rate ±3276.8 ° and °/s, speed 0–655.35 km/h | Interface Control Document 5.3 |
| `confidence`, `existence_probability`, `num_objects`, enum | 0–1, 0–32, and the smallest and largest defined enum values, respectively | Interface Control Document 5.1, 5.2 |
| Remaining fields | Type ranges: float32 ±FLT_MAX, unsigned integers from 0 to their maximum | Interface Control Document 4 |

## 12. Evaluator checks {#evaluator-check}

- The benchmark is a verification tool, so demonstrate that it detects faults (ISO 26262-8:2018, Section 11). Section 11 of the Simulation Handbook covers tool confidence for the evaluator and other tools.
- The test side maintains a set of bait planners. Each is an independently written C library conforming to `pp_planner.h` with one deliberate fault. Reference planner PM-00 steers to lane center for LCC, LKA, and ELK and has no deliberate faults.
- Run scenario-based faulty planners (PM-01 through PM-04 and PM-10) on two cases. A defect is detected if the faulty planner fails the specified requirement at the expected severity and PM-00 passes that requirement on the same case.
- Use the benchmark only when it reports the expected requirement and severity for every stub below. Additional failures do not affect this check.
- Rerun the faulty planner stubs after any change to `sim/`, `eval/`, or `benchmark/`.

| ID | Deliberate defect | Expected finding |
|---|---|---|
| PM-01 | Add a 0.3 m lateral jump to the path every 40 cycles | PP-SWR-100; BLOCKER |
| PM-02 | Leave a_y unconstrained by aysmax | PP-SWR-001; BLOCKER |
| PM-03 | Keep `path_valid = true` when ego-motion is invalid | PP-SWR-143; BLOCKER |
| PM-04 | Always set `path_valid = false` while LCC is in REQUEST | PP-SWR-067 (unwarranted refusal), BLOCKER |
| PM-05 | LccStatus counter does not increment | C2 (PP-SWR-014); BLOCKER |
| PM-06 | Publish Trajectory even when `pp_init` reports invalid VehicleConfig | C2 (PP-SWR-146); BLOCKER |
| PM-07 | Store state in a global variable | C3 |
| PM-08 | Write beyond the end of state memory | C3 |
| PM-09 | Read the system clock | C3 |
| PM-10 | Offset the LKA and ELK path by 1.5 m toward the marking the vehicle is drifting toward | PP-SWR-086; BLOCKER |

## 13. Unit and unit integration testing {#uts-scope}

- **Purpose.** Specify the software unit (SWU) tests and SWU integration tests for both path planners. Each case traces to the design it verifies.
- **Scope.** C unit tests in `tests/planner/c/`, run with `ctest` against libraries built from `planner/`. Covers units T1 through T12 from Software Detailed Design and shared numerical routines.
- **Outside Sections 13–16.** SWC verification through the interfaces ([Sections 3–12](#test-principles)), Python SIL contract checks (`tests/planner/test_sil_contract.py`), the simulator, and the evaluator.

### 13.1 References {#uts-references}

| Document | Use |
|---|---|
| [Software Detailed Design](report.html?doc=path-planner-software-detailed-design&lang=en) | Unit algorithms and interfaces (Section 3.1) |
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Requirements directly checked by a case |
| [Black-box SWC verification](#test-principles) | Benchmark principles |
| `tests/planner/c/pp_test.h` | Assertion macros `PP_CHECK` and `PP_CHECK_NEAR` |

### 13.2 Test principles {#uts-principles}

- **Internal access.** Unit tests may call internal functions and inspect internal state. The benchmark uses only SWC verification results under [Section 3](#test-principles).
- **Case format.** Given input, state, and calibration, when the unit function is called, then check the expected output or state using the tolerance in `PP_CHECK_NEAR`.
- **Case types.** N nominal, B boundary, I invalid input, S state transition, F fault and recovery, and Num numerical accuracy, float32 limits, and determinism.
- **Calibration.** Use the delivered calibration set (`calibration.yaml`) unless a case specifies otherwise. Review cases that depend on any changed calibration parameter.
- **Pass criteria.** Every check in the file passes (`PP_TEST_RESULT` returns 0). CI runs all tests on each push.
- **Test timing.** Specify new cases before or alongside code for a new unit or a unit design change.

### 13.3 Test environment {#uts-environment}

| Item | Content |
|---|---|
| Build | `cmake -S planner -B build/planner`, with `PP_BUILD_TESTS=ON` (default). T7 contract cases and `test_lcc_step` run for each `PP_T7` value |
| Run | `ctest --test-dir build/planner --output-on-failure` |
| Compiler | C11, with warning flags from `planner/CMakeLists.txt` (`-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wshadow`) |
| Planner state | Storage is supplied by the test, as it is by the production caller |

## 14. Unit test cases {#uts-cases}

### 14.1 T1 Latency compensation and input checks {#uts-t1}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T1-01 | `test_input_check: first_message_is_accepted_when_valid` | N | Accept and use the first valid message | T1; PP-SWR-129 |
| UT-T1-02 | `test_input_check: same_delivery_is_not_new` | B | Rechecking the same delivery does not count it as a new message | T1 |
| UT-T1-03 | `test_input_check: steps_within_the_limit_are_accepted` | B | Accept a counter increment no greater than MaxDeltaCounter | T1; PP-SWR-129 |
| UT-T1-04 | `test_input_check: counter_wraps` | B | Accept counter wrap from 255 to 0 as an increment of 1 | T1; PP-SWR-129 |
| UT-T1-05 | `test_input_check: repeated_or_stuck_counter_is_lost` | I | Treat a repeated or frozen counter as message loss | T1; PP-SWR-130 |
| UT-T1-06 | `test_input_check: wrong_sequence_is_lost_then_resynchronised` | F | Treat an excessive counter jump as loss, then resynchronize on the next message | T1; PP-SWR-130 |
| UT-T1-07 | `test_input_check: invalid_message_keeps_the_sequence` | I | Treat a message with `valid = false` as lost while continuing to track the counter | T1; PP-SWR-130 |
| UT-T1-08 | `test_input_check: resync_after_timeout` | F | Accept the first message after a loss exceeds the timeout | T1 |
| UT-T1-09 | `test_latency: no_motion_keeps_line` | N | Transform lane model with zero ego-motion and preserve the markings | T1 |
| UT-T1-10 | `test_latency: translation` | N | Ego forward motion translates the markings by the corresponding distance | T1 |
| UT-T1-11 | `test_latency: rotation` | N | Ego yaw rotates the markings by the inverse angle | T1 |
| UT-T1-12 | `test_latency: short_view_range_is_dropped` | B | Discard a marking if the remaining view range after transformation is too short | T1 |
| UT-T1-13 | `test_latency: repeated_move_keeps_the_view_range` | Num | Repeated transforms introduce no additional view-range shrinkage from rounding | T1 |
| UT-T1-14 | `test_latency: move_under_three_metres_fails` | B | Report transform failure when less than 3 m of marking remains | T1 |

### 14.2 T2 Reference line and T3 Reference shaping {#uts-t2}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T2-01 | `centre_between_lines` | N | Reliable L1 and R1 yield a midpoint centerline and width equal to marking separation | T2 |
| UT-T2-02 | `one_line_uses_remembered_width` | S | With one marking, derive the center from that marking and the memorized width | T2 |
| UT-T2-03 | `no_trusted_line` | I | No reliable marking means no reference line from ego-lane markings | T2 |
| UT-T2-04 | `width_memory_filters_and_rejects` | F | Filter noisy measured width and reject out-of-range values | T2 |
| UT-T2-05 | `lane_too_narrow` | B | Free space per side below `free_space_min` sets `lane_too_narrow = true` | T2; PP-SWR-063 |
| UT-T2-06 | `walk_straight_and_arc_continuation` | N | Evaluate beyond the view range with a continuous circular arc | T2 |
| UT-T2-07 | `walk_curve` | Num | Position and heading along a curve match the polynomial | T2 |
| UT-T2-08 | `sampled_walk_matches_cubic` | Num | Travel along equivalent sampled and polynomial geometry gives the same result | T2; PP-TS-005 |
| UT-T2-09 | `sampled_project_matches_cubic` | Num | Projection onto sampled geometry and its matching polynomial gives the same result | T2; PP-TS-005 |
| UT-T2-10 | `sampled_line_without_range_ahead` | B | Handle a sampled array with no segment ahead of the ego vehicle | T2 |
| UT-T2-11 | `wrong_slots_need_two_matching_markings` | I | Correct markings in the wrong L1 or R1 slots only when both match | T2 |
| UT-T2-12 | `crossed_marking_changes_slot` | S | Assign markings to the correct slots after the vehicle crosses a marking | T2 |
| UT-T2-13 | `inferred_centre_uses_remembered_offsets` | S | When L1 and R1 are lost, infer center from other boundaries using memorized distances | T2; PP-SWR-147 |
| UT-T2-14 | `rejected_ego_line_coasts_before_inference` | F | Inconsistent ego-lane markings are rejected and COAST precedes inference | T2; PP-SWR-124 |
| UT-T2-15 | `inference_needs_a_known_boundary` | I | Without a memorized offset for any boundary, no center is inferred | T2; PP-SWR-148 |
| UT-T2-16 | `jump_of_one_line_is_rejected` | F | Reject a marking whose c0 jumps by more than `k_jump`·σ | T2; PP-SWR-121 |
| UT-T2-17 | `shape_jump_is_rejected_without_a_c0_jump` | F | Reject a shape change beyond the threshold even if c0 is unchanged | T2; PP-SWR-125 |
| UT-T2-18 | `jump_of_both_lines_coasts_then_is_accepted` | S | When both markings jump, enter COAST and accept them after `T_confirm` | T2; PP-SWR-122 |
| UT-T2-19 | `flickering_jump_is_never_accepted` | F | Never accept a marking that keeps jumping back and forth | T2 |
| UT-T2-20 | `return_after_a_change_is_taken_at_once` | S | Accept immediate return to a prior marking position after a change | T2 |
| UT-T2-21 | `shape_change_cannot_slip_in_while_the_memory_ages` | F | Reject gradual shape change as the stored geometry ages | T2 |
| UT-T2-22 | `noisy_frame_does_not_hold_back_the_next_one` | F | Accept a good frame immediately after one noisy frame | T2 |
| UT-T2-23 | `slow_drift_within_the_check_is_taken` | B | Accept a slowly drifting marking within the consistency threshold | T2 |
| UT-T2-24 | `coast_ends_after_t_coast` | B | Discard the reference line when COAST reaches `T_coast` | T2; PP-SWR-124 |
| UT-T2-25 | `return_after_a_long_fault_is_taken_at_once` | F | Accept returning markings immediately after a prolonged fault | T2 |
| UT-T2-26 | `old_position_ends_when_its_range_is_behind_the_car` | B | Discard the prior marking position once it is behind the vehicle | T2 |
| UT-T2-27 | `width_outside_the_odd_keeps_the_stable_line` | I | With width outside 2.5–5.5 m, retain the more stable marking | T2; ODD |

All cases are in `test_reference_line`. See [Section 16](#uts-coverage) for the dedicated T3 `ref_rate` coverage gap.

### 14.3 T4 Stitching and continuity {#uts-t4}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T4-01 | `move_old` | N | Transform the previous path into the new `base_link` using ego-motion and verify point positions | T4 |
| UT-T4-02 | `sample_on_curve_stays_on_the_arc` | Num | Samples of a transformed circular path remain on the arc | T4 |
| UT-T4-03 | `old_path_not_usable` | I | Unusable previous path yields no blending and λ = 1 | T4 |
| UT-T4-04 | `start_from_old_path_or_reset` | B | Select the previous path or vehicle as the initial state for deviations below and above `stitch_reset` | T4; PP-SWR-100 |
| UT-T4-05 | `start_curvature_gives_lateral_acceleration` | N | Initial curvature yields initial d̈ = v²·κ | T4 |
| UT-T4-06 | `blend_limits_the_jump` | B | Blend a deviating new path to keep cycle-to-cycle changes within limits | T4; PP-SWR-100 |
| UT-T4-07 | `blend_limit_of_a_far_change` | B | Changes in the far segment respect the limit for the interval beyond 2 s | T4; PP-SWR-100 |
| UT-T4-08 | `blend_ignores_change_beyond_view` | B | Changes beyond the view range are excluded from the blending limit | T4; PP-SWR-100 |
| UT-T4-09 | `soft_weight` | Num | Between `stitch_soft_min` and `stitch_reset`, the soft blend weight matches the formula | T4 |
| UT-T4-10 | `soft_start_blends_every_component` | N | Soft initialization blends d, ḋ, and d̈ | T4 |

### 14.4 T5 Curvature fusion {#uts-t5}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T5-01 | `first_measurement_initialises` | S | With no prior, the first measurement initializes κ and variance | T5 |
| UT-T5-02 | `outlier_gets_a_tenth_of_the_weight` | F | Reduce the weight by a factor of 10 if the measurement deviates by more than `k_jump`·σ | T5; PP-SWR-125 |
| UT-T5-03 | `predict_shifts_by_distance` | N | Ego travel Δs shifts the κ grid by Δs and increases variance | T5 |
| UT-T5-04 | `fit_recovers_line` | Num | A linear κ over s recovers the correct a and b | T5 |
| UT-T5-05 | `yaw_rate_only_above_5_mps` | B | Ignore yaw rate below 5 m/s | T5 |

### 14.5 T6 Lateral state and T11 Output {#uts-t6}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T6-01 | `test_output: lateral_state_offset_and_heading` | N | An offset and heading error relative to lane center yield d0 and heading error with the correct signs and magnitudes | T6 |
| UT-T11-01 | `test_output: speed_profile_constant_and_shifted` | N | A constant and time-shifted LongitudinalPlan yields the correct v(t) at all 31 points | T11 |
| UT-T11-02 | `test_output: points_on_straight_centre` | N | A straight centered path has 31 points along x at 0.1 s intervals | T11 |
| UT-T11-03 | `test_output: points_follow_curve_with_offset` | N | An offset path on a curve follows the curve at the specified offset | T11 |
| UT-T11-04 | `test_output: output_rejects_position_outside_float32` | Num | Positions outside the float32 range prevent valid path publication | T11 |
| UT-T11-05 | `test_version: version_names_build` | N | Version string includes the commit and calibration set ID | T11; R79 Annex 6, 3.3.5 |

### 14.6 T7 Path generation {#uts-t7}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T7-01 | `test_quintic: boundary_conditions` | Num | The quintic satisfies d, ḋ, and d̈ at both endpoints | T7 |
| UT-T7-02 | `test_quintic: holds_after_duration` | B | Hold the end value beyond T | T7 |
| UT-T7-03 | `test_quintic: rejects_zero_duration` | I | Reject T = 0 | T7 |
| UT-T7-04 | `test_quintic: grid` | N | Sample exactly 31 points on the 0.1 s grid | T7 |
| UT-T7-05 | `test_qp: recentre_without_overshoot` | N | QP recenters an offset vehicle without overshoot | T7 C; target PP-SWR-053 |
| UT-T7-06 | `test_qp: curve_at_limit_keeps_the_hard_limit` | B | When the curve requires exactly the limit, path a_y remains within the hard limit | T7 C; PP-SWR-001 |
| UT-T7-07 | `test_qp: curve_beyond_limit_assists_at_the_limit` | B | When the curve requires more than the limit, path a_y remains near the limit | T7 C; PP-SWR-006 |
| UT-T7-08 | `test_qp: continuity_with_old_path` | N | QP path is continuous with the previous path when available | T7 C; PP-SWR-100 |
| UT-T7-09 | `test_qp: deterministic` | Num | Repeated identical inputs produce bit-identical outputs | T7 C |
| UT-T7-10 | `test_intervention: measured_edge_needs_association_with_ego_lane` | I | ELK excludes a measured road edge unassociated with the ego lane | T7 |
| UT-T7-11 | `test_intervention: profile_advances_from_original_start_time` | N | Sample a multicycle intervention from its original start time | T7 |
| UT-T7-12 | `test_intervention: chosen_candidate_is_not_cut_by_t10` | N | An intervention path within limits requires no T10 clipping | T7, T10, and PP-SWR-110 through 115 |
| UT-T7-13 | `test_intervention: outward_start_is_arrested_then_returns_slowly` | S | With outward drift, arrest it and return to center over `T_return` | T7; PP-TS-026 V4; PP-SWR-094 |
| UT-T7-14 | `test_t7_contract: path_starts_at_start_and_moves_to_target` | N | On a straight road with 0.3 m offset, point 0 is at the vehicle, the last point is closer to target, x increases, and all values are finite | T7 contract |
| UT-T7-15 | `test_t7_contract: on_target_stays_on_target` | B | When the vehicle is already at the target offset, remain within 1 mm of it | T7 contract |
| UT-T7-16 | `test_t7_contract: reset_makes_output_depend_on_input_only` | S | After `pp_t7_reset`, including on uninitialized storage, identical inputs produce a bit-identical path | T7 contract |
| UT-T7-17 | `test_t7_contract: non_finite_start_fails_and_recovers` | F | An initial NaN produces no path. The next cycle behaves as after reset | T7 contract |
| UT-T7-18 | `test_intervention: object_return_is_feasible_and_not_postponed` | N | For oncoming-vehicle ELK with outward drift, return stays within the jerk limit each cycle and the path encroaches by at most another 0.1 m | T7; PP-SWR-088, 115 |

### 14.7 T8 Offset {#uts-t8}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T8-01 | `truck_centred_in_right_lane_moves_left` | N | Large vehicle centered in the right lane produces a leftward offset | T8; PP-SWR-055 |
| UT-T8-02 | `truck_on_the_left_moves_right_by_offset_truck_even_when_very_close` | B | A very close large vehicle on the left produces the exact `offset_truck` to the right | T8; PP-SWR-055 |
| UT-T8-03 | `narrow_lane_limits_the_offset` | B | A narrow lane caps the offset at available space minus `dlc_offset_min` | T8 |
| UT-T8-04 | `vehicle_on_the_other_side_blocks_the_offset` | S | An approaching vehicle in the opposite lane inhibits offset | T8; PP-SWR-065 |
| UT-T8-05 | `far_truck_no_offset` | B | A distant large vehicle produces no offset | T8 |
| UT-T8-06 | `trucks_both_sides_balance` | N | Large vehicles on both sides produce a clearance-balancing offset | T8 |
| UT-T8-07 | `rate_limit_and_return_without_object_list` | F | Loss of ObjectList returns the offset to zero under a rate limit | T8; PP-SWR-140 |
| UT-T8-08 | `ghost_sized_object_ignored` | I | Ignore objects with implausible dimensions | T8 |

### 14.8 T9 Intervention selection {#uts-t9}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T9-01 | `test_selection: completion_waits_and_belongs_to_its_function` | S | Report COMPLETED for the correct function after the termination conditions hold for `T_end_hold` | T9; PP-SWR-032, 090 |
| UT-T9-02 | `test_selection: late_request_needs_a_new_one_and_long_ones_go_on` | S | After COMPLETED, a later intervention requires a new request. A sustained request continues | T9; PP-SWR-034, 035 |
| UT-T9-03 | `test_selection: invalid_path_blocks_current_request` | F | An invalid path inhibits the current request | T9; PP-SWR-030 |
| UT-T9-04 | `test_intervention: aligns_vehicle_state_with_completion_tick` | Num | Extrapolate VehicleStateEstimate older than t0 to the correct tick | T9; PP-TS-012 |
| UT-T9-05 | `test_intervention: end_condition_needs_the_car_near_the_centre` | B | Offset beyond `d_end` prevents termination. A yawed body traveling parallel to the lane qualifies. Lateral motion of the rear axle does not qualify | T9; PP-SWR-032, 084 |
| UT-T9-06 | `test_intervention: corridor_holds_a_jump_away_and_takes_one_toward_the_car` | F | Retain the corridor when the boundary jumps outward. Accept an inward jump | T9; PP-SWR-093 |

### 14.9 T10 Feasibility and limits {#uts-t10}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T10-01 | `check` | N | Calculate a_y, added a_y, jerk, and road-wheel angle for a known path | T10 |
| UT-T10-02 | `curve_support` | B | When the curve requires more than aysmax, path a_y remains ≥ aysmax − `epsilon_ay` | T10; PP-SWR-006 |
| UT-T10-03 | `cut_to_aysmax_and_integrate_again` | B | Clip κ when the path exceeds a limit, then reintegrate d(t) | T10; PP-SWR-001 |
| UT-T10-04 | `hwa_path_ceiling_follows_margin` | B | With `ay_margin_hwa` and the limit flag, the LCC cap is aysmax plus the margin, or aysmax when the flag is set | T10; PP-SWR-001; PP-TS-020 |
| UT-T10-05 | `point0_curvature_is_cut_too` | B | Clip an out-of-limit point 0 while preserving position | T10 |
| UT-T10-06 | `jerk_is_limited` | B | Clip excessive jerk | T10; PP-SWR-003 |
| UT-T10-07 | `jerk_stays_below_limit_after_float32` | Num | Jerk remains below the limit after float32 conversion | T10; PP-SWR-003 |
| UT-T10-08 | `steering_wheel_rate_is_limited` | B | Clip steering-wheel rate beyond VehicleConfig limits | T10; PP-SWR-117 |
| UT-T10-09 | `path_within_limits_is_untouched` | N | Preserve a path within limits | T10 |
| UT-T10-10 | `flag_hysteresis_and_confirmation` | S | Near the required a_y threshold, set and clear the flag per `delta_ay` and `T_flag` | T10; PP-SWR-007; target 008, 064 |
| UT-T10-11 | `curve_limit` | N | A curve within view yields correct LateralLimits `v_max` and `distance` | T10; PP-SWR-151 |
| UT-T10-12 | `ay_need_max_within_view` | B | Exclude the path outside the view range from required a_y | T10 |

All cases are in `test_feasibility`.

### 14.10 T12 Lead-vehicle following {#uts-t12}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-T12-01 | `all_conditions_met_follows_the_lead` | N | Loss of markings with an eligible lead enters FOLLOW | T12; PP-SWR-170 |
| UT-T12-02 | `each_entry_condition_blocks` | B | Inhibit FOLLOW when each entry condition is missing in turn | T12; PP-SWR-171 |
| UT-T12-03 | `no_follow_without_original_centre_or_trail` | I | Inhibit FOLLOW without an original lane center or lead-vehicle trail | T12 |
| UT-T12-04 | `keep_conditions_while_following` | S | Exit FOLLOW when a maintenance condition fails. At the 30 m limit, prevent re-entry until both markings are reliable | T12; PP-SWR-171, 172 |
| UT-T12-05 | `trail_survives_bad_frames_and_follows_the_acc_target` | F | Several bad LeadTarget frames preserve the trail for the correct ACC target | T12 |
| UT-T12-06 | `path_within_the_limit_of_the_original_centre` | B | Deviation beyond the limit in 0–1 s inhibits following. Farther deviation is accepted | T12; PP-ASM-026 |

### 14.11 Shared numerical routines {#uts-math}

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| UT-M-01 | `fit_recovers_exact_cubic` | Num | Recover exact coefficients from samples of a cubic | `pp_math.c` |
| UT-M-02 | `fit_needs_four_samples` | I | Report fit failure with fewer than four samples | `pp_math.c` |
| UT-M-03 | `solve4_singular` | I | Report a singular 4×4 system without dividing by zero | `pp_math.c` |
| UT-M-04 | `derivatives` | Num | Calculate the correct first and second derivatives of the polynomial | `pp_math.c` |

## 15. Unit integration test cases {#uts-integration}

Call `pp_lcc_step` or `pp_lkaelk_step` with constructed inputs and verify outputs through the interface.

| ID | Test | Type | Given → When → Then | Traceability |
|---|---|---|---|---|
| IT-L-01 | `test_lcc_step: lcc_path_from_car_to_centre` | N | With LCC in REQUEST and ego offset, generate a path from the vehicle to lane center | T1–T11; PP-SWR-052 |
| IT-L-02 | `test_lcc_step: no_lane_model_means_no_path` | I | Without a lane model, set `path_valid = false` | PP-SWR-043 |
| IT-L-03 | `test_lcc_step: stale_lane_model` | F | A stale lane model yields no path | PP-SWR-124 |
| IT-L-04 | `test_lcc_step: lcc_not_requested` | S | With LCC outside REQUEST, set `lcc_mode = NONE` | T9 |
| IT-L-05 | `test_lcc_step: chassis_fault_invalidates_lcc_and_fresh_inputs_restore_it` | F | Invalid chassis inputs cancel the path. Valid inputs restore it | PP-SWR-142 |
| IT-L-06 | `test_lcc_step: function_requests_timeout_and_recovery` | F | FunctionRequests timeout disables the function. Fresh requests restore operation | PP-SWR-145 |
| IT-L-07 | `test_lcc_step: longitudinal_plan_range` | I | Ignore out-of-range LongitudinalPlan | PP-SWR-156 |
| IT-L-08 | `test_lcc_step: driver_override_path_starts_at_car` | S | During driver override, start the path from the vehicle | PP-SWR-039 |
| IT-L-09 | `test_lcc_step: lka_request_makes_the_lcc_path_start_at_the_car` | S | When LKA is requested, start the LCC path from the vehicle | PP-SWR-040 |
| IT-L-10 | `test_lcc_step: lcc_mode_follows_the_state_of_the_lane` | S | Changes in marking status yield the correct LANE, INFERRED, and COAST `lcc_mode` | PP-SWR-177 |
| IT-L-11 | `test_lcc_step: follow_the_lead_when_both_lines_are_lost` | S | Loss of both markings with a lead vehicle enters FOLLOW | PP-SWR-170 |
| IT-L-12 | `test_lcc_step: no_follow_when_a_condition_fails` | B | A failed following condition inhibits FOLLOW | PP-SWR-171 |
| IT-K-01 | `test_lkaelk_step: no_lane_model_means_no_path` | I | Without a lane model, no intervention path is produced | PP-SWR-043 |
| IT-K-02 | `test_lkaelk_step: stale_lane_model` | F | A stale lane model yields no path | PP-SWR-124 |
| IT-K-03 | `test_lkaelk_step: no_request_sends_an_invalid_trajectory` | S | With no request, set Trajectory `valid = false` | PP-SWR-043 |
| IT-K-04 | `test_lkaelk_step: chassis_fault_blocks_a_request_until_it_is_made_again` | F | A chassis fault during intervention inhibits intervention until a new request | PP-SWR-142 |
| IT-K-05 | `test_lkaelk_step: function_requests_timeout_invalidates_the_path` | F | FunctionRequests timeout cancels the path | PP-SWR-145 |
| IT-K-06 | `test_lkaelk_step: interventions_can_switch_and_cancel_in_one_cycle` | S | Switch from LKA to ELK, or cancel, within one cycle | PP-SWR-030, 036 |
| IT-K-07 | `test_lkaelk_step: active_lka_can_coast_on_last_ego_reference` | F | Loss of markings while LKA is ACTIVE triggers COAST on the last reference line | PP-SWR-124 |
| IT-K-08 | `test_lkaelk_step: elk_road_edge_keeps_path_on_cancellation_tick` | B | Road-edge ELK still supplies a path in the cancellation cycle | PP-SWR-036 |

## 16. Coverage and gaps {#uts-coverage}

| Unit | Cases | Types covered | Gaps |
|---|---|---|---|
| T1 | 14 | N, B, I, F, Num | — |
| T2 | 27 | All six types | — |
| T3 | 0 | — | Dedicated `ref_rate` coverage, including when yaw bias rotates memorized geometry (PP-TS-028) |
| T4 | 10 | N, B, I, Num | F case for invalid ego-motion |
| T5 | 5 | N, B, S, F, Num | — |
| T6 | 1 | N | B case near a marking, and v_lat during drift |
| T7 | 18 | All six types | — |
| T8 | 8 | N, B, I, S, F | — |
| T9 | 6 | B, S, F, Num | N case for a full LKA intervention |
| T10 | 12 | N, B, S, Num | I case for VehicleConfig boundary values |
| T11 | 5 | N, Num | Output counter wraparound case |
| T12 | 6 | N, B, I, S, F | — |

- Code coverage on 2026-11-23 at commit 54307f1 includes only unit and unit integration tests (Clang source-based coverage, `llvm-cov`). Uncovered branches identify new test cases. There is no percentage target.

| File | Line | Branch |
|---|---|---|
| `curvature.c` | 83/83 (100%) | 30/38 (79.0%) |
| `feasibility.c` | 160/163 (98.2%) | 59/66 (89.4%) |
| `follow.c` | 210/217 (96.8%) | 132/162 (81.5%) |
| `generators/qp.c` | 292/294 (99.3%) | 122/140 (87.1%) |
| `generators/quintic.c` | 45/45 (100%) | 9/10 (90.0%) |
| `input_check.c` | 23/25 (92.0%) | 32/34 (94.1%) |
| `intervention.c` | 282/295 (95.6%) | 139/182 (76.4%) |
| `latency.c` | 85/86 (98.8%) | 32/38 (84.2%) |
| `lateral_state.c` | 10/10 (100%) | 1/2 (50.0%) |
| `offset.c` | 98/108 (90.7%) | 57/78 (73.1%) |
| `output.c` | 81/81 (100%) | 19/20 (95.0%) |
| `pp_core.c` | 318/329 (96.7%) | 162/226 (71.7%) |
| `pp_lcc.c` | 238/278 (85.6%) | 122/178 (68.5%) |
| `pp_lkaelk.c` | 178/188 (94.7%) | 123/142 (86.6%) |
| `pp_math.c` | 107/109 (98.2%) | 44/46 (95.7%) |
| `reference_line.c` | 573/584 (98.1%) | 237/270 (87.8%) |
| `selection.c` | 85/87 (97.7%) | 63/70 (90.0%) |
| `stitching.c` | 175/177 (98.9%) | 50/56 (89.3%) |
| Total | 3582/3698 (96.9%) | 1834/2502 (73.3%) |

- To measure coverage again, build `planner/` with `CMAKE_C_FLAGS="-fprofile-instr-generate -fcoverage-mapping"`, run `ctest` with `LLVM_PROFILE_FILE`, merge with `llvm-profdata merge`, and report with `llvm-cov report`.
- Static analysis on 2026-11-23 ran `clang --analyze` (Apple Clang) on 18 files in `planner/src/` at commit 54307f1. It reported 2 `core.NullDereference` warnings.

| Location | Analyzer path | Assessment | Resolution |
|---|---|---|---|
| `pp_core.c:277` (T5) | `in->lane_model` is NULL while `lane_ok` is assumed true | Unreachable at runtime. `lane_ok` can be true only when `lane_model` is non-NULL. The analyzer loses track when the frame field pointer is passed to T2 | Add a defensive check |
| `pp_lkaelk.c:86` (T7) | `in->function_requests` is NULL at intervention onset | Unreachable at runtime. Intervention requires usable FunctionRequests | Add a defensive check |

- MISRA C:2012 check on 2026-11-23 used the cppcheck 2.22 `misra.py` add-on without rule text. It reported 334 occurrences across 13 rules on 18 `planner/src/` files at commit 54307f1.

| Rule | Category | Occurrences | Assessment |
|---|---|---|---|
| 7.3 | Required | 202 | False positive. The reported lines declare `const pp_calibration_t *cal` and contain no literal with an `l` suffix |
| 10.8 | Required | 57 | Confirmed. A compound expression is cast to another type, most often in `generators/qp.c`. Cast individual operands |
| 15.5 | Advisory | 40 | The function has multiple `return` statements. Keep and document a deviation |
| 12.1 | Advisory | 17 | Add parentheses to clarify operator precedence |
| 9.3 | Required | 3 | Fix partially initialized arrays in `curvature.c`, `intervention.c`, and `reference_line.c` |
| 8.9 | Advisory | 3 | Move file-scope variables used by one function into that function |
| 11.5 | Advisory | 3 | Cast from `void *` to an object pointer in caller-provided storage. Deviation per PP-ADR-013 |
| 1.4 | Required | 2 | C11 `_Static_assert` and `_Alignof`. Deviation per PP-ADR-013 (C11 selection) |
| 11.3 | Required | 2 | Cast storage pointer to the state type. Document a deviation and verify alignment with `_Static_assert` and at initialization |
| 15.7 | Required | 2 | Add a final `else` to `else if` chains in `feasibility.c` and `reference_line.c` |
| 10.7 | Required | 1 | Fix `pp_core.c:71`, where `%` is applied to a compound expression |
| 11.6 | Required | 1 | `pp_core.c:35` casts a pointer to `uintptr_t` to check alignment. Document a deviation |
| 14.1 | Required | 1 | False positive. The loop counter is `uint32_t`. `double` is used only in the body |

- Run `cppcheck --dump` on each file and then `python3 misra.py *.dump`. On this host, `--addon=misra` produced no output.
- Requirement IDs in Traceability are for reference. See [Section 8.1](#benchmark-pass-fail) for requirement pass and fail criteria.

## Appendix A. Data sources {#test-appendix}

- [autotijd.be, Volkswagen Golf 1.5L eTSI 115 hp](https://autotijd.be/en/dimensions/volkswagen/golf/15l-etsi-115-hp): width 1789 mm without mirrors, 2073 mm with mirrors; used only for the width difference attributable to mirrors.
- [ISO 15622:2018, preview](https://cdn.standards.iteh.ai/samples/71515/46b6e07bde1f4c6f91cd143563bdc70f/ISO-15622-2018.pdf); [Euro NCAP LSS Test Protocol v4.3](https://cdn.euroncap.com/cars/assets/euro_ncap_lss_test_protocol_v43_f2ddd5f6d6.pdf); Bosch SMI230, 2018 product brief.

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 0.4 | 2026-11-09 | Vehicle model, Longitudinal speed row: all scenarios with HWA run with the ACC stub enabled |
| 0.5 | 2026-11-10 | Added S19 and F21; F05 is loss of all boundaries; moved the ACC stub from the Software Architectural Design |
| 1.0 | 2026-11-10 | Restructured as the Software Qualification Test Specification, baseline BL1. Added vehicle profiles VP-0 through VP-5 with sources and scored flexibility; separated pass criteria (requirements) from ranking metrics (performance targets); added calibration sweeps P1 through P3; removed real-log replay (no logs), status labels, and open items |
| 1.1 | 2026-11-10 | Lateral Controller stub: separated sampling times for κ and errors, recorded the source of K, and specified that the controller signals that control has stopped while EPS hands steering back |
| 1.2 | 2026-11-10 | Section 4.2 runs the planner in the simulator through the SIL adapter (PP-ADR-013) |
| 1.3 | 2026-11-10 | Section 4.6 measures e_ψ for the Lateral Controller stub against the direction of vehicle motion, per the meaning of `pose.yaw` in Interface Control Document 6.1 |
| 1.4 | 2026-11-11 | Section 4.5 includes v_y from VehicleStateEstimate in ego-motion per Interface Control Document 5.5 |
| 1.5 | 2026-11-11 | Specified initial state in curves, EPS at startup, camera range and delay, and the 100 m clothoid. Added S1b e (60 m clothoid). Specified S2 measurement at HWA takeover, speed, and variant b heading direction. Specified F02, F04, and F06 fault shapes |
| 1.6 | 2026-11-11 | Section 8 scores PP-SWR-007 at tire contact with the marking. Added warning lead time (PP-SWR-064) and flag clear time (PP-SWR-008) per Software Requirements Specification 1.3 |
| 1.7 | 2026-11-11 | Section 4.7 specifies the set-speed and curve-envelope tracking laws and the LateralLimits timeout |
| 1.8 | 2026-11-11 | Section 5.1 maps R79 Annex 8, R171 Annex 4, EU 2021/646, and Euro NCAP tests to scenarios. Added anchors S1 f and g, S1b f, S5 f, and S14 e. Section 5.2 specifies the three scenario levels, ASAM OpenSCENARIO and OpenDRIVE formats, concrete case selection, and smoke, regression, and full suites |
| 1.9 | 2026-11-11 | Section 8.2 reports vehicle a_y and jerk per R79 Annex 8, 2.4 for information |
| 1.10 | 2026-11-11 | Section 8.1 scores PP-SWR-051 only with sufficient actual free space and adds a row for PP-SWR-063, per Software Requirements Specification 1.4 |
| 1.11 | 2026-11-11 | S1b d uses a 40 m visible range throughout the run on a flat road |
| 1.12 | 2026-11-11 | Section 4.5 specifies ObjectList detection ranges and `existence_probability`. Section 8.1 scores PP-SWR-055, 056, and 058 per Software Requirements Specification 1.5. Section 8.2 specifies metrics for targets 057 and 059 |
| 1.13 | 2026-11-11 | Section 4 adds driver, traffic, road boundaries, and a two-mode LKA and ELK stub. Section 8 adds the DLC window, DTLE geometry, missing-intervention cases, and closed-loop LKA and ELK metrics |
| 1.14 | 2026-11-12 | F21(c) uses a road edge outside the ego-lane corridor per PP-SWR-047 and PP-TS-007 |
| 1.15 | 2026-11-12 | Specified driver input, target vehicles, S4–S8 anchors, and the protocol grids. Added measurement windows, completion conditions, and the late ELK REQUEST case |
| 1.16 | 2026-11-12 | Section 4.5 specifies separate view ranges and scenario-controlled start and end points for each marking. Section 6 adds F22 (view-range fault) and Q4 (view-range sweep) |
| 1.17 | 2026-11-12 | Section 4.8 adds the HWA view-range condition to the simulator. Section 6 enables it for F22, sets 30 m for variant b, adds variant f (HWA hands back control and then resumes), and runs Q4 through `eval.matrix` |
| 1.18 | 2026-11-12 | Section 5.3 adds aspect suites B0–B8, difficulty labels L0–L5, expected outcomes, and scoring in both directions. Section 8.4 adds severity and verdicts. Section 9 separates technique comparison (9.1) from planner comparison (9.2). Section 10 puts the verdict at the start of the report. Section 11 adds planner conformance. Section 12 checks the evaluator with faulty planner stubs |
| 1.19 | 2026-11-12 | Section 8.1 scores continuity within the reported lane model view range (Software Requirements Specification 1.9) and adds the `observed_horizon_s` metric (PP-SWR-018) |
| 1.20 | 2026-11-12 | Section 8.1 makes the `observed_horizon_s` metric one-sided, per Software Requirements Specification 1.10 |
| 1.21 | 2026-11-12 | Section 11 specifies both input range endpoints for C2, using CAN encoding ranges for CAN signals |
| 1.22 | 2026-11-12 | Section 4.1 records MCAP for failed runs and reproduces passing runs from the manifest |
| 1.23 | 2026-11-12 | Section 9.2 adds Euro NCAP grid row pass criteria and the flexibility group, and records ties when there are fewer than two matched units |
| 1.24 | 2026-11-12 | Section 5.3 scores unnecessary refusal cycle by cycle and specifies the exclusion window after input recovery |
| 1.25 | 2026-11-12 | Section 5.3 derives difficulty from case parameters |
| 1.26 | 2026-11-12 | Section 6.1 treats the 60 ms Q3 case as stale FunctionRequests (PP-SWR-048, PP-PR-023) |
| 1.27 | 2026-11-12 | Section 8.2 specifies how to compute PP-SWR-013 from Q1 results |
| 1.28 | 2026-11-12 | Added the case environment (4.1), lane model reindexing (4.5), and following-gap measurement (4.7). Count faults by definition (5.3), inject them at three times relative to planner phases (6), and add G01 (6.2). Generate the comparison table with `eval.techniques` (9.1). PM-00 supports LKA and ELK, PM-10 is added, and each scenario-based faulty planner runs on two cases (12) |
| 1.29 | 2026-11-12 | Added EPS driver override and per-case delay (4.6), phase-triggered steering and FunctionRequests, lane changes, and cases requiring no intervention (4.8). S15 places barriers 0.5 m from the markings, and S16 times repeated drifts from COMPLETED (5). G01 illustrates L4 (5.3). Added scoring rules for 034 to 042, 051 during override, 057, 061, 062, 091, 153, and 154 (8.1) |
| 1.30 | 2026-11-12 | Section 8.4 changes the verdict labels to Fail, Regulatory failure, and Pass within the tested scope, and adds the Meaning column. Sections 3, 9.2, 10, and 11 use the new labels. The previous label Blocked was unclear to report readers |
| 1.31 | 2026-11-13 | Section 4.4 defines boundary profiles. Section 5.2 defines profiles and seeds for Regression and Full, plus the Latin hypercube sample count by parameter count. Sections 4.1 and 8.3 follow these rules. Previously, both suites repeated each sample on six profiles with multiple seeds, and Regression was larger than Full |
| 1.32 | 2026-11-13 | Section 4.1 runs up to 4 parallel processes from forkserver. Section 8.2 measures parallel computation time and compares only runs with the same process count. Section 4.2 points to 8.2. The benchmark runs faster with unchanged deterministic results |
| 1.33 | 2026-11-13 | Section 6 adds F23, out-of-range LongitudinalPlan (PP-SWR-156, PP-PR-024) |
| 1.34 | 2026-11-13 | Section 8.1 scores a case run on another anchor against the full scope of that anchor. Previously, faults on host cases and S12 omitted the host's scope, so lane departure went uncounted (PP-TS-015) |
| 1.35 | 2026-11-13 | Section 5 converts S8b c to an intervention case, adds f for safe clearance, and updates Section 4.8 accordingly (PP-PR-027). Section 8.1 removes the intervention-duration metric and scoring for obsolete PP-SWR-083 (PP-TS-016) |
| 1.36 | 2026-11-13 | Section 8.2 measures clearance to an adjacent vehicle only while both vehicles are alongside, per PP-SWR-088 in Software Requirements Specification 1.15 (PP-PR-029) |
| 1.37 | 2026-11-13 | Section 8.1 excludes continuity scoring during driver override (Software Requirements Specification 1.16, PP-TS-017) |
| 1.38 | 2026-11-14 | Section 5.1 identifies scenario variants for both R79 adjacent-vehicle ESF test points; B2 runs those cases (PP-PR-042) |
| 1.39 | 2026-11-14 | Section 8.1 adds PP-SWR-092 scoring. A REQUEST toward an unreliable marking does not require an intervention path (Software Requirements Specification 1.18, PP-PR-038) |
| 1.40 | 2026-11-14 | F15 counter skips retain their offset in subsequent messages; added g for a skip within MaxDeltaCounter (PP-PR-035) |
| 1.41 | 2026-11-14 | Score PP-SWR-032 as COMPLETED within 0.5 s after `T_end_hold` (SRS 1.20, PP-TS-018 V1) |
| 1.42 | 2026-11-14 | Section 5.3 treats loss of required path inputs as terminating active LKA or ELK when scoring PP-SWR-030. PP-PR-053 found that the previous scoring conflicted with PP-SWR-045 (F20 a) |
| 1.43 | 2026-11-16 | Section 8.1 scores continuity at ≤ 0.2 m, 0.02 rad, and 0.0012 1/m per SRS 1.21. Increase PM-01 path jump from 0.1 to 0.3 m so it still exceeds the threshold. The mentor relaxed PP-SWR-100 through 102 |
| 1.44 | 2026-11-16 | Section 8.1 scores continuity over the three SRS 1.22 time segments, comparing each point with its segment’s limits |
| 1.45 | 2026-11-16 | Section 5.1 increases S1b a and b to 17 s and c to 15 s (from 13 s and 12 s), keeping the vehicle on the arc for about 7 s. PP-PR-056 found the old cases ended while vehicle a_y remained above aysmax + 0.3, preventing scoring against the 2 s interval in R79 5.6.2.1.1. Changed after seeing PP-TS-020 results and reran all options |
| 1.46 | 2026-11-17 | Section 8.1 scores PP-SWR-031 per SRS 1.23 and adds the PP-SWR-049 measurement (PP-PR-062) |
| 1.47 | 2026-11-18 | Split into two planners (PP-ADR-016). Section 4 adds the stand-in arbitrator, LeadTarget sensor model, and following stand-in. Section 5 adds S20 (ELK in a curve), S21 (drift with adjacent traffic), and S22 and S23 (following), and updates S3 and S9 for the 10 cm offset and stand-in arbitrator. Section 6 adds F24 (boundary jump) and F25 (LeadTarget fault). Section 8.1 adds COMPLETED scoring with `d_end`, DLC reversal, lead-vehicle following, offset with opposite-lane traffic, and per-planner path pairs. PM-04 now references PP-SWR-067. Reason is the mentor's product change on 18 November (SRS 1.24). Update scenarios, runner, bait planners, and adapters in `benchmark/`, `eval/`, and `sim/`. Earlier baseline results are no longer directly comparable |
| 1.48 | 2026-11-18 | S9a adds independent LCC and LKA/ELK runs. S22b extends marking loss to score PP-SWR-173. F24 expands host cases and verifies delivery of a faulted frame. F25 injects after FOLLOW entry. |
| 1.49 | 2026-11-18 | In Section 6, an event-triggered fault that never injects does not count as a pass under fault (PP-PR-069). |
| 1.50 | 2026-11-19 | Section 4 points to the Simulation Handbook for model assumptions, domains of use, and validation. Section 4.1 records that real-time mode remains pending (PP-PR-068). Section 4.2 enables ECU clock drift only in F14 and cases with `realism`. Section 12 points to tool confidence in the Simulation Handbook. |
| 1.51 | 2026-11-23 | Regenerate Section 5 Requirement traceability from SRS 1.26 (PP-SWR-094 in S4b, S7, S8, S8b, S12, S13, S16, S21). Score PP-SWR-001 at aysmax + 0.3 m/s² (PP-PR-077, PP-TS-020). Section 8.2 uses CPU time of the planner-calling thread (PP-PR-061). SIL receive handling passes through `valid = false` messages (PP-PR-036). Section 6 scores F16 (b) against PP-SWR-142 in place of PP-SWR-130 (SRS 1.27). Section 4.8 adds LCC entry checks in the stand-in ADAS Functions module (PP-PR-003). Section 5 adds S19 (f), a lane that narrows while LCC is in control |
| 1.52 | 2026-11-23 | Regenerate Section 5 traceability from SRS 1.28. Section 8.2 adds vehicle a_y, lateral jerk, and DLC (PP-SWR-068, 069, 070) and uses R79 Annex 8, 2.4 for 068 and 069. Section 9.1 gates step 1 against the delivered technique and on LCC steering time. Vehicle DLC enters the safety group, lateral deviation moves to lane tracking and driver comfort, and step 5 adds peak time, state size, and library size to hardware-cost reporting. Section 9.2 requires a practical tolerance for a win and records a tie with fewer than four shared units. PP-TS-031 found that center deviation was a safety proxy that predetermined results for techniques cutting inside a curve, techniques that stop steering looked smoother, and near-determinism yielded narrow confidence intervals. Affects `eval/compare.py`, `eval/techniques.py`, `eval/metrics.py`, and all subsequent rankings |
| 1.53 | 2026-11-24 | Section 5 adds tuning-only S24 short curves. The technique comparison tuning split lacked short curves (S1 f and S14 e were evaluation only). See PP-TS-031 |
| 1.54 | 2026-11-24 | Section 5 adds S24 b, also short in duration (2.5 s at 72 km/h). S24 a is short in distance but lasts 4.25 s (PP-TS-031) |
| 1.55 | 2026-11-26 | Section 4.7 limits stand-in ACC speed by visibility and flags exceedance in reports (PP-TS-034). F22 b and c use 40 m in place of 30 m so that LCC steering is still exercised with `t_view_hwa` = 1.5 s |
| 1.56 | 2026-11-26 | Section 7 adds P4 sweep for `T_end_margin` and `trail_fit_max` (PP-PR-073, 074) |
| 1.57 | 2026-11-26 | Add F24 to two curved road-edge cases and F25b on S22b. Update scoring of LCC centering, large-vehicle avoidance target, DLC reversal, and COMPLETED coverage |
| 1.58 | 2026-11-26 | Add S25 through S28 to full with four anchors per family. Record lead-target switches during marking loss and the timing of curvature reversal during an intervention |
| 1.59 | 2026-11-26 | Extend the benchmark per phases A, B, and C with S29–S41 and F26–F28. Add S6, S7, S8, and S21 as phase-triggered fault hosts, open-loop runs for key anchors and faults, the Euro NCAP LDC v1.2 matrix, informational steering metrics, and simulator mechanisms in Sections 4.5, 4.7, and 4.8. Section 6.2 item 1 records the runner's actual scope |
| 1.60 | 2026-11-27 | Add S42 with ego in the far-left lane on a road that goes from four lanes to three |
| 1.61 | 2026-11-27 | Move the hairpin from S41c into the S43 family. Limit S41 to S-bends and add more turn angles to both families |
| 1.63 | 2026-11-28 | Merge the unit and unit integration test specification into Sections 13–16, including coverage and static analysis results |

### Unit Test Specification revision history {#uts-revision-history}

Section numbers in the table below refer to the standalone PP-UTS versions.

| Version | Date | Content |
|---|---|---|
| 1.0 | 2026-11-23 | Initial issue with principles, environment, 111 unit cases and 20 unit integration cases traced to Software Detailed Design, and per-unit coverage |
| 1.1 | 2026-11-23 | Section 7 adds Clang Static Analyzer results, per-file code coverage, and cppcheck MISRA C:2012 checks |
| 1.2 | 2026-11-23 | Sections 4 and 5.6 add four T7 contract cases (UT-T7-14 through 17) for each generator (PP-TS-031 phase 1) |
| 1.3 | 2026-11-26 | Add UT-T7-18 (PP-PR-084), extend UT-T9-05 and UT-T12-04 (PP-TS-032, 033), and apply UT-T12-06 to the 0–1 s segment (PP-PR-074) |
