# Software Requirements Specification

| Item | Content |
|---|---|
| Document ID | `PP-SRS` |
| Version | 1.35 |
| Status | BL1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-27 |

## 1. Purpose and scope {#req-scope}

- **Purpose.** Specify what both path planners shall achieve as observed through their inputs, outputs, and the vehicle's actual motion in the simulator.
- **Scope.** Two planners for three L2/L2+ lateral functions. The LCC planner handles LCC (HWA), and the LKA/ELK planner handles LKA and ELK. Each planner shall operate correctly when the other is inactive.
- **Out of scope.** The company's arbitrator for path selection, lane model, perception, ADAS Functions module (intervention decisions), Lateral Controller, EPS, and longitudinal module. The Lateral Controller and EPS are responsible for the R79 override force limit of ≤ 50 N.
- **Contents:**

| Type | Meaning | Item |
|---|---|---|
| Requirement | Mandatory, verified as pass or fail. Uses "shall" or "shall not" | 8 |
| Performance target | Measured and ranked, without a pass threshold. Uses "should" | 9 |
| Calibration parameter | A value selected by the designer. This document specifies limits only; initial values and sweep ranges are in the Software Architectural Design | 7 |

## 2. References {#req-references}

| Document | Use |
|---|---|
| G1 assignment (`G1_Path_Planning.pdf`) | Functions, 20–50 Hz rate, continuity limits between consecutive paths, mandatory scenarios |
| [UN Regulation No 79, OJ L 2025/3](https://upload.wikimedia.org/wikipedia/commons/f/f3/OJ_L_202500003_of_2025_-_EN_English.pdf) | ACSF B1 aysmax and jerk, CSF intervention duration, no sudden removal of steering assistance |
| [EU 2021/646 (ELKS)](https://lawplayer.com/eu/act/32021R0646) | Permitted lane marking encroachment for ELK |
| [Euro NCAP LSS Test Protocol v4.3](https://cdn.euroncap.com/cars/assets/euro_ncap_lss_test_protocol_v43_f2ddd5f6d6.pdf), [Assessment Protocol SA v10.4.1](https://cdn.euroncap.com/cars/assets/euro_ncap_assessment_protocol_sa_collision_avoidance_v1041_fafe1dd418.pdf) | DTLE, distance to an adjacent-lane vehicle |
| [ISO 11270:2014](https://standards.iteh.ai/catalog/standards/iso/808a3e9d-fc87-4892-85d1-6087e2ee3370/iso-11270-2014) | LKA jerk |
| [QCVN 09:2015/BGTVT](https://thongtinphapluat.bacgiang.gov.vn/documents/249229/997340/1501942804616_101671520818_VanBanGoc_QCVN%2009.signed.pdf/ada7de78-f0dd-4174-b0a5-1f8a63115728) | Maximum vehicle width |
| ISO 26262, ISO 21448 | Safety requirement, SOTIF |
| EARS (Mavin et al., 2009) | Requirement sentence patterns |
| [Software Architectural Design](report.html?doc=path-planner-software-architectural-design&lang=en), [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=en), [ADAS Function Specification](report.html?doc=adas-function-specification&lang=en), [Hazard Analysis and Risk Assessment (HARA)](report.html?doc=path-planner-hazard-analysis-and-risk-assessment&lang=en), [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en) | How requirements are met, schemas, when to intervene, safety goals, and verification methods |

## 3. Conventions {#req-conventions}

| Item | Convention |
|---|---|
| ID | `PP-SWR-nnn` is shared by requirements and performance targets, assigned in blocks as shown below. Assumptions use `PP-ASM-nnn` (Section 6). Do not renumber or reuse IDs; mark withdrawn entries `obsolete` |
| Type | Safety (with safety goal SG in the HARA), Regulatory, Functional, Interface, Performance |
| Verification | Test, Analysis, Inspection, Demonstration. Tests are open loop by default and measure Trajectory; "Test, closed loop" measures the vehicle in the simulator. S, F, and Q IDs are in the Software Qualification Test Specification; variants are in parentheses; "all scenarios", "all faults". This column is the sole source of traceability |
| Calibration parameter | Written as `parameter_name`. Tests use the values in the active calibration set |
| ODD | All requirements shall be met throughout the ODD in Section 5 using the same calibration set |
| Baseline | BL1 is version 1.0. After BL1, changing a requirement or assumption requires recording the reason, listing affected items (`tools/trace.py`), and incrementing the version |

| ID range | Block |
|---|---|
| 001–009 | LCC lateral acceleration limits |
| 010–029 | Output and cycle |
| 030–049 | Intervention selection (LKA/ELK planner) |
| 050–079 | LCC |
| 080–099 | LKA, ELK |
| 100–119 | Limits, continuity, feasibility |
| 120–149 | Fault tolerance |
| 150–169 | Interface with the longitudinal module |
| 170–189 | LCC lead-vehicle following and arbitrator integration |

## 4. Definitions {#req-definitions}

| Quantity | Definition |
|---|---|
| Cycle | 25 ms (40 Hz) |
| Function in control | `active_function` in InterventionStatus (NONE, LKA, ELK). LCC is in control when `lcc_mode` in LccStatus is other than NONE |
| Arbitrator | Company component that selects one planner's path for the Lateral Controller. Outside scope (PP-ASM-022) |
| `lcc_mode` | LCC planner mode. NONE indicates LCC is outside REQUEST or the path is invalid. LANE tracks the lane center from ego-lane markings, INFERRED tracks the inferred lane center, FOLLOW tracks the lead vehicle, and COAST tracks the previous path after loss of all boundaries |
| Actual lane | The lane occupied by the vehicle, according to simulator ground truth. In a mixed car and motorcycle lane, the part intended for cars |
| Lateral path deviation | Maximum lateral distance between the path and the actual lane center, measured at the same longitudinal position over the 0–1 s segment of the path, unless the requirement specifies a different segment |
| Path a_y | v²·κ at each Trajectory point, where v = `longitudinal_velocity` and κ = `curvature` |
| Required a_y | v²·κ of the actual lane center at the corresponding point on the path |
| Lane model view range | The segment the simulated camera actually observes on both lane boundaries in use. Exclude any reported extension beyond the observed segment |
| Maximum required a_y | Maximum required a_y over 0–3 s, considering only the portion within the lane model's visible range |
| Added a_y | Path a_y minus required a_y at the same point |
| Path lateral jerk | Time derivative of path a_y with a 0.5 s moving average |
| Consecutive paths | Two paths from the same planner, both with `Trajectory.header.valid = true`. Compare over their common time interval at points of the new path within the range reported for the lane model frame used in that cycle. If no lane model is available, use the entire path. Transform the previous path into the new path's base_link using actual ego-motion. Exclude LCC path pairs whose new path is generated with `driver_override = true` or while LKA or ELK is in REQUEST. The LCC path follows the vehicle in these cases (PP-SWR-039) |
| Reliable lane boundary | L1 and R1 markings: status MEASURED, confidence ≥ `conf_ego`. L2 and R2 markings or road edges, when used to infer the lane center: status MEASURED, confidence ≥ `conf_inferred` |
| DLC | As in ADAS Function Specification Section 5, calculated using the actual lane and actual vehicle position |
| DTLE | Minimum distance from the outer edge of the tire to the inner edge of the lane marking during an intervention; negative means the marking has been crossed (Euro NCAP) |
| Free space on each side | (actual lane width − vehicle width including mirrors) / 2 |
| Large vehicle | Object in an adjacent lane with width ≥ 2.3 m |
| Alongside | The longitudinal extent of the other vehicle overlaps the ego vehicle body |
| Clearance to a large vehicle | Lateral distance from the ego vehicle body, including mirrors, when centered in the actual lane, to the nearest edge of the large vehicle |
| Termination conditions | DLC ≥ 0 on both sides, center offset ≤ `d_end`, magnitude of v_lat ≤ `v_lat_end`, magnitude of the angle between the rear axle center's direction of travel and the lane heading ≤ `heading_end`, and magnitude of added a_y ≤ `ay_add_end` |
| Center offset | Lateral distance from the rear axle center (origin of `base_link`) to the lane center, measured using the actual lane and actual vehicle position |
| Original lane center | Last reference line with reliable L1 and R1 markings, transformed using actual ego-motion and extrapolated beyond the observed segment at the final curvature |
| Lead vehicle | Object whose `LeadTarget.id` equals `LongitudinalPlan.target_id` |
| Vehicle about to draw alongside | Object in an adjacent lane whose longitudinal extent already overlaps the ego vehicle or will overlap it within `ttc_offset_start` |

## 5. Operating conditions (ODD) {#req-odd}

| Condition | Value | Source |
|---|---|---|
| Functions | LCC (HWA), LKA, and ELK. See ADAS Function Specification for speed ranges and activation conditions | — |
| Loss of ego-lane markings | After losing both lane markings, LCC follows a truck or passenger car at a gap of 2–50 m when ego speed is below 60 km/h, for up to 30 m (Section 8.13) | mentor |
| Road | Lane markings or road edges. Lane width 2.5–5.5 m, including mixed car and motorcycle lanes of 4.5 m | mentor (PP-ASM-015) |
| Vehicle | All passenger cars with width ≤ 2.5 m including mirrors. Vehicle parameters are read from VehicleConfig | QCVN 09:2015/BGTVT 2.1.1.1 b (PP-ASM-016) |
| Calibration | One calibration set for all vehicles | team agreement |
| Rate | 40 Hz | mentor |

**Observation limit on curve entry.** If the speed at curve detection would require braking from before the camera view range, the planner still applies PP-SWR-005 to 007 and publishes the limit to the longitudinal controller. In S14(a) at 130 km/h, entering an R = 200 m curve with a_y ≤ 2.5 m/s² requires slowing to about 80.5 km/h. At constant deceleration of 2–3 m/s² this requires about 134–201 m, while the nominal view range is 80 m. PP-SWR-051 still applies on cycles satisfying its conditions (PP-PR-007, option B).

## 6. Assumptions and dependencies {#req-assumptions}

Each row identifies the requirements that depend on the assumption and how to recheck it once a real vehicle is available.

| ID | Assumption | Affects | How to recheck | Source |
|---|---|---|---|---|
| PP-ASM-001 | Lane model latency from camera capture to publication is 100 ± 20 ms | PP-SWR-013, 131, 133, 134 | Measure elapsed time from the capture timestamp to receipt; use the 99.9th percentile | team agreement |
| PP-ASM-002 | ObjectList latency is the same as the lane model's | PP-SWR-131, 133 | Same as PP-ASM-001 | team agreement |
| PP-ASM-003 | Chassis CAN frame latency is about 5 ms, excluding filter latency | Software Architectural Design Section 3.3 | Measure on the bus | team agreement |
| PP-ASM-004 | Yaw-rate filter latency is unknown. The planner assumes 0 if it is not provided | PP-SWR-138 | Cross-correlate raw and filtered signals | mentor |
| PP-ASM-005 | VehicleStateEstimate latency is about 10 ms | PP-SWR-080, 144 | Measure timestamp to receipt time | team agreement |
| PP-ASM-006 | FunctionRequests latency is about 20 ms | PP-SWR-038 | Measure timestamp to receipt time | team agreement |
| PP-ASM-007 | Trajectory and planner status transmission latency (LccStatus, InterventionStatus) is about 1 ms | Software Architectural Design Section 3.3 | Measure on the bus | team agreement |
| PP-ASM-008 | The IMU signal reaching the planner is already filtered for bias and noise upstream | PP-SWR-124, 135, 136 | Measure residual bias and noise while stationary and driving straight | mentor |
| PP-ASM-009 | The lane model does not publish a c0 jump flag | PP-SWR-121 | Read the production lane model protocol | team agreement |
| PP-ASM-010 | When both markings are lost, the lane model reconstructs them for up to 1 s, then reports them lost | PP-SWR-124 | Read the lane model specification | team agreement |
| PP-ASM-011 | Residual lane model noise: σ_c0 = 0.03 m, σ_c1 = 0.002 in daytime; 2.5 times the daytime level at night or in rain | PP-SWR-080, 120 | Measure on the vehicle with ground truth | team agreement |
| PP-ASM-012 | Clock offset is up to ±10 ms before first synchronization and ±50 µs after gPTP synchronization | PP-SWR-132, 137 | Measure at startup and during operation | team agreement |
| PP-ASM-013 | Ego-motion returns Δx, Δy, and Δψ between any two timestamps within the most recent 0.5 s | PP-SWR-012, 131 | Agree on the interface with the ego-motion team | team agreement |
| PP-ASM-014 | Nominal EPS actuation latency is 50 ms | PP-SWR-091 | Measure the EPS step response | team agreement |
| PP-ASM-015 | Lane width on Vietnamese roads is 2.5–5.5 m, including mixed car and motorcycle lanes of 4.5 m | PP-SWR-062, 063 | Measure on the test route | mentor |
| PP-ASM-016 | Vehicle width including mirrors does not exceed 2.5 m | PP-SWR-062, 063 | Read VehicleConfig | QCVN 09:2015/BGTVT 2.1.1.1 b |
| PP-ASM-017 | The Lateral Controller compensates post-planner latency by reading path points using `header.stamp_us` and `time_from_start` (PP-ADR-010) | PP-SWR-012, 086, 091 | Confirm with the Lateral Controller team | team agreement |
| PP-ASM-018 | ASIL ratings for safety requirements follow the safety department's confirmation review of the HARA | All Safety requirements | Safety department review outcome | team agreement |
| PP-ASM-019 | The target platform (ECU, operating system, middleware, coding standard) is unknown. The planner requires only a C11 compiler (PP-ADR-013) | All requirements, through implementation | Ask the mentor for the target platform and coding standard | team agreement |
| PP-ASM-021 | The Lateral Controller uses pure pursuit with a maximum lookahead of 0.6 s and computes steering commands using only the path through `observed_horizon_s` | PP-SWR-018, 100, 101, 102 | Confirm with the Lateral Controller team. An MPC controller that uses the full path would invalidate this assumption | team agreement, based on Autoware pure pursuit (maximum lookahead distance of 15 m, about 0.6 s at 90 km/h) |
| PP-ASM-020 | The lane model view range varies by marking and frame. Actual start and end points are unknown. The benchmark uses a nominal 0–80 m and sweeps end points from 10 to 126 m | PP-SWR-017, 149, 151 | Read the distributions of `line start distance` and `line end distance` in real vehicle logs | team agreement |
| PP-ASM-022 | The company arbitrator selects the LKA/ELK path when `InterventionStatus.active_function` is other than NONE and `Trajectory.header.valid = true`. Otherwise it selects the LCC path. Each planner runs without knowledge of the selected path | PP-SWR-039, 040, 180 | Agree on the selection rule and switching latency with the arbitrator team | mentor (company owns the arbitrator). Selection rule by team agreement |
| PP-ASM-023 | The ADAS Functions module detects lane departure and issues LKA and ELK requests as specified in ADAS Function Specification. These responsibilities are upstream of the planner | PP-SWR-030, 031, 047 | Ask the mentor about the company's lane-departure detection module | mentor (planner only activates after lane departure is detected). Allocation by team agreement |
| PP-ASM-024 | Perception publishes LeadTarget with vehicle class, center position, bumper-to-bumper gap, heading, and relative velocity at 20 Hz, with the same latency as ObjectList (PP-ASM-002) | PP-SWR-170 through 177 | Agree on the message and vehicle classes with the perception team | mentor (content). Rate and latency by team agreement |
| PP-ASM-025 | Measure lead-vehicle following conditions V3 and V4 in the original lane frame rather than along the `base_link` axes. In a curve with R = 150 m, a lead vehicle 30 m ahead already has y = 3.0 m in `base_link` | PP-SWR-170, 171 | Ask the mentor how to measure both conditions | team agreement |
| PP-ASM-026 | Cap the 0.8 m threshold in M1 at the free space on each side minus `dlc_offset_min` so the following path stays within a narrow lane | PP-SWR-172 | Ask the mentor | team agreement |
| PP-ASM-027 | When both ego-lane markings are lost and a reliable adjacent-lane boundary or road edge remains, the LCC planner uses the inferred lane center (PP-ADR-011) and inhibits lead-vehicle following | PP-SWR-147, 148, 170 | Confirm the order of precedence with the mentor | team agreement |
| PP-ASM-028 | The mentor's 10 cm and 0.15 m/s termination thresholds apply to both LKA and ELK | PP-SWR-032, 084, 090 | Ask the mentor | team agreement |
| PP-ASM-029 | When the LCC path is at its lateral acceleration limit, the Lateral Controller keeps measured vehicle a_y at most 0.3 m/s² − `ay_margin_hwa` above path a_y so vehicle a_y remains within R79 5.6.2.1.1 | PP-SWR-001, 051; SG-01 | PP-TS-027 in SIL measures vehicle a_y filtered per R79 Annex 8, 2.4 while the path is at its limit | R79 5.6.2.1.1 and team agreement (PP-TS-020) |

## 7. Calibration parameter limits {#req-calibration-limits}

Only parameters referenced by requirements are listed here. The full catalog, initial values, and sweep ranges are in the Software Architectural Design.

| Parameter | Meaning | Limit | Basis for the limit |
|---|---|---|---|
| `conf_ego` | Minimum confidence of L1 and R1 markings | 0–1 | — |
| `conf_edge` | Minimum confidence of a directly measured road edge for ELK | 0–1 | PP-SWR-047 |
| `conf_inferred` | Minimum confidence of a boundary used to infer the lane center | > `conf_ego` | Inference adds the error of the stored offset |
| `T_coast` | Time to follow the previous path when no reliable lane boundary remains | 0–1 s | Analysis: dead-reckoning deviation of 0.06 m after 1 s (Software Architectural Design Appendix A.4) |
| `free_space_min` | Minimum free space per side for LCC availability | ≥ 0 m | PP-SWR-051 |
| `epsilon_ay` | Amount by which path a_y may be below aysmax when required a_y exceeds aysmax | 0–2.5 m/s² | — |
| `ay_margin_hwa` | Amount by which LCC path a_y may exceed aysmax | 0–0.3 m/s² | R79 5.6.2.1.1 (PP-SWR-001). Remaining margin is allocated to the controller (PP-ASM-029) |
| `gap_truck_min` | Clearance below which LCC offsets from a large vehicle | > 0 m | — |
| `d_end` | Center offset threshold for termination | 0–0.10 m | mentor (terminate within 10 cm of lane center) |
| `v_lat_end` | v_lat threshold for termination | 0–0.15 m/s | mentor (terminate below 0.15 m/s v_lat) |
| `heading_end`, `ay_add_end` | Heading error and added a_y thresholds for termination | ≥ 0 | — |
| `offset_truck` | Lane-center offset for one large vehicle | 0–0.10 m | mentor (10 cm) |
| `follow_lat_max` | Maximum lateral separation between ego and lead vehicles for FOLLOW entry | > 0 m | mentor (tunable) |
| `follow_vlat_max` | Maximum lead-vehicle lateral speed for FOLLOW entry | > 0 m/s | mentor (tunable) |
| `follow_dist_margin` | Margin below the 30 m limit in M5 to account for distance error from ego-motion | 0–2 m | team agreement |
| `T_end_hold` | Time for which the termination conditions must hold continuously before reporting COMPLETED | ≥ 0 s | — |
| `T_end_margin` | Additional hold time because the planner evaluates termination on estimated states | 0–0.4 s, below the 0.5 s in PP-SWR-032 | team agreement |
| `T_return`, `T_return_object` | Time to return to lane center after arresting drift. The second duration applies to ELK triggered by adjacent-lane traffic | > 0 s | team agreement (PP-TS-026) |

## 8. Requirements {#req-requirements}

### 8.1 Output and cycle {#req-output}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-010 | Each planner shall publish Trajectory and its own status each cycle. The LCC planner publishes LccStatus and LateralLimits. The LKA/ELK planner publishes InterventionStatus | Test: all scenarios | Interface | mentor |
| PP-SWR-011 | Trajectory shall follow the format in the Interface Control Document: 31 points at 0.1 s intervals, spanning 0–3 s, frame_id = base_link | Inspection | Interface | team agreement (Autoware Trajectory) |
| PP-SWR-012 | Trajectory `header.stamp_us` shall be the time represented by the path, with lane model latency compensated | Inspection; Test: Q1 | Interface | team agreement |
| PP-SWR-014 | `header.counter` shall increment by 1 after every message and wrap over 0–255 | Inspection; Test: all scenarios | Interface | team agreement |
| PP-SWR-018 | `Trajectory.observed_horizon_s` shall be no more than 0.1 s later than the point in time when the path leaves the view range reported by the lane model frame used in that cycle | Test: all scenarios | Interface | team agreement |
| PP-SWR-017 | The planner shall accept a lane model with any `view_range_end > view_range_start` for each marking and road edge. A view range beyond 126 m shall not invalidate the input | Test: F22 (e), Q4 | Interface | team agreement |
| PP-SWR-015 | The planner shall record computation time for every cycle | Inspection | Interface | team agreement |
| PP-SWR-019 | `Trajectory.planner_id` shall identify the planner that published the message | Inspection | Interface | team agreement |

### 8.2 Intervention selection and path stitching {#req-arbitration}

PP-SWR-030 through 038, 041, 045 through 047, and 049 apply to the LKA/ELK planner. PP-SWR-039, 040, and 042 apply to the LCC planner. PP-SWR-043, 044, and 048 apply to both. The company's arbitrator selects between paths (PP-ASM-022).

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-030 | The LKA/ELK planner shall select the function in control in priority order ELK > LKA, considering only functions with state = REQUEST | Test: S9 (a) | Safety, SG-01 | team agreement |
| PP-SWR-031 | When the function in control changes in the LKA/ELK planner, the path shall meet PP-SWR-100 through 102 except in the first cycle of each LKA or ELK intervention. PP-SWR-080 and 049 apply in that cycle | Test: S9, S8c (d) | Safety, SG-04 | assignment. Exception scope by team agreement (PP-PR-062) |
| PP-SWR-032 | When the LKA or ELK termination conditions have held continuously for `T_end_hold`, the planner shall set that function’s phase to COMPLETED within 0.5 s | Test: S4, S4b, S5, S6, S20, S21, F24, S28, F26, S31, S32, S33, S34, S36 (d, e) | Functional | mentor (10 cm and 0.15 m/s termination thresholds, PP-ASM-028) and team agreement (PP-TS-018). Intervention remains below the 10 s limit in UN R79 5.1.6.1.2.1 |
| PP-SWR-033 | After COMPLETED, the planner shall select the function in control according to PP-SWR-030 from the functions still in REQUEST, excluding the one just marked COMPLETED. If no function remains, select NONE | Test: S9 (b) | Functional | team agreement |
| PP-SWR-034 | If the function just marked COMPLETED remains in REQUEST, the planner shall not start a new intervention for that function until its state leaves REQUEST and returns to it | Test: S16 (a, b) | Functional | team agreement |
| PP-SWR-035 | Each new LKA or ELK intervention shall have the same limits as the first, regardless of the number of prior interventions | Test: S16 (c, d, e) | Functional | team agreement |
| PP-SWR-036 | When the intervening function leaves REQUEST mid-intervention, the planner shall transition from the current state to the function selected under PP-SWR-030 from those still in REQUEST | Test: S9 (d), S8c (d) | Functional | team agreement |
| PP-SWR-037 | When the intervening function leaves REQUEST mid-intervention through a valid message and no eligible function remains, the planner shall report `active_function = NONE` with `path_valid = true` if the required inputs remain valid | Test: S9 (d), S8c (d) | Safety, SG-02 | team agreement |
| PP-SWR-038 | The planner shall reflect changes in FunctionRequests in its output within one cycle of receiving the message | Test: S9, Q3 | Functional | team agreement |
| PP-SWR-039 | While `driver_override = true` or either LKA or ELK is in REQUEST, the LCC path shall start within 0.05 m laterally of the current vehicle position | Test: S9 (a, c), S17 | Safety, SG-04, SG-05 | team agreement. For LKA and ELK, the arbitrator can select the LCC path at any time (PP-ASM-022) |
| PP-SWR-040 | When `driver_override` becomes false or both LKA and ELK leave REQUEST while LCC is in REQUEST, the LCC path shall start within 0.05 m laterally of the vehicle position at that time | Test: S9 (a, c), S17 | Safety, SG-04, SG-05 | team agreement |
| PP-SWR-041 | The planner shall keep each function's phase at COMPLETED until that function leaves REQUEST | Test: S16 (a, b) | Functional | team agreement |
| PP-SWR-042 | When LCC leaves REQUEST, the LCC planner shall set `lcc_mode = NONE` and keep `path_valid = true` | Test: S9 (e), F22 (f) | Safety, SG-02 | team agreement |
| PP-SWR-043 | While `path_valid = false`, the LCC planner's `lcc_mode` and the LKA/ELK planner's `active_function` shall equal NONE | Test: F05, F12 (Lane Model), F20 | Functional | team agreement |
| PP-SWR-044 | When inputs recover after `path_valid = false`, the start of the new path shall match the vehicle's actual lateral state within the tolerances in PP-SWR-080 | Test: F12 (Lane Model, recovery) | Functional | team agreement |
| PP-SWR-045 | After input recovery, the planner shall start an LKA or ELK intervention only after the state of that function leaves REQUEST and returns to it | Test: F12 (Lane Model, recovery) | Safety, SG-01 | team agreement |
| PP-SWR-046 | If VehicleStateEstimate becomes invalid during LKA or ELK intervention, the planner shall continue that intervention path until it ends | Test: F12 (v_y, on S5) | Safety, SG-03 | team agreement |
| PP-SWR-047 | While the lane center can only be inferred from boundaries outside the ego lane, the planner shall not select LKA or ELK. Road-edge ELK is allowed if the hazard-side boundary of the ego lane is a MEASURED edge with confidence ≥ `conf_edge` and a reliable opposite boundary or stored lane width is available | Test: F21 | Safety, SG-01 | mentor, with the scope of road-edge ELK clarified by the team in PP-TS-007 |
| PP-SWR-048 | If the age of FunctionRequests (t0 minus `header.stamp_us`) exceeds 45 ms, the planner shall treat the message as missing, including for the PP-SWR-145 timeout | Test: Q3 | Safety | Interface Control Document 4 (maximum age of 45 ms) |
| PP-SWR-049 | In the first cycle of each LKA or ELK intervention, curvature at the initial path point shall differ from actual vehicle curvature (yaw rate divided by speed) by at most 0.0003 1/m | Test: S4, S4b, S5, S6, S7, S8, S9, S16, S28, S31, S32, S33, S34, S36 (d, e) | Safety, SG-04 | assignment (function changes shall not cause a step in the steering command). Limit matches the 0–1 s segment of PP-SWR-102 by team agreement |

### 8.3 LCC lateral acceleration limits {#req-hwa-lateral-limit}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-001 | While LCC is in control, path a_y shall be ≤ aysmax + 0.3 m/s² at every point, with aysmax = 2.5 m/s² | Test: S1, S1b, S12 (a), S41, S43 | Regulatory, SG-01 | R79 5.6.2.1.1 (+0.3 m/s²), 5.6.2.1.3 (≤ 3 m/s²); PP-TS-020 |
| PP-SWR-003 | While LCC is in control, path lateral jerk shall be ≤ 5 m/s³ | Test: S1, S41, S43 | Regulatory, SG-01 | R79 5.6.2.1.3 c |
| PP-SWR-005 | If maximum required a_y > aysmax while LCC is in control, the LCC planner shall keep `path_valid = true` and `lcc_mode` other than NONE | Test: S1b, S41 (f) | Regulatory, SG-02 | R79 5.6.2.2.3 |
| PP-SWR-006 | If required a_y > aysmax at any point on the 0–1 s path segment while LCC is in control, path a_y at that point shall be ≥ aysmax − `epsilon_ay` | Test: S1b, S41 (f) | Regulatory, SG-02 | R79 5.6.2.2.3 (assistance within available capability). The team set `epsilon_ay` |
| PP-SWR-007 | When a front tire begins to overlap a lane marking while LCC is in control and maximum required a_y > aysmax, `lateral_limit_reached` shall already be true | Test, closed loop: S1b, S41 (f) | Regulatory, SG-01 | R79 5.6.2.2.3; Annex 8, 3.2.5.2 |
| PP-SWR-009 | The LCC planner shall publish the same `lateral_limit_reached` value in LccStatus and LateralLimits in the same cycle | Inspection; Test: S14 | Interface | team agreement |

### 8.4 LCC lane centering and offset {#req-hwa-centering}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-051 | While LCC is in control, maximum required a_y ≤ aysmax, and free space on each side ≥ `free_space_min`, DLC on both sides shall be ≥ 0 | Test, closed loop: S1, S25, S26, S29, S30 (g, h), S35, S36 (a, b, c), S37, S38, S40, S41, S42, S43, F27, F28 | Regulatory, SG-01 | R79 5.6.2.1.1 |
| PP-SWR-052 | When LCC takes control with the vehicle up to 0.5 m from lane center, `lcc_mode` shall remain other than NONE throughout recentering | Test: S2 | Functional | team agreement |
| PP-SWR-054 | While LCC is in REQUEST and vehicle speed is 0–60 km/h, the planner shall continue to publish a valid LCC path | Test: S11 | Functional | team agreement |
| PP-SWR-055 | While exactly one large vehicle is alongside in an adjacent lane with clearance < `gap_truck_min`, and no vehicle in the opposite adjacent lane is alongside or about to draw alongside, the path shall offset from the actual lane center away from the large vehicle | Test: S3, S36 (a, b, c), S38 | Functional | assignment. Opposite-lane condition from the mentor |
| PP-SWR-056 | While a large vehicle is alongside with clearance < `gap_truck_min`, the path shall not be offset from the actual lane center toward the large vehicle with the smallest clearance | Test: S3, S3b, S15, S35 (g), S36 (a, b, c), S37, S38 | Safety, SG-01 | mentor |
| PP-SWR-058 | When a large vehicle in an adjacent lane is approaching, the path shall begin shifting before the large vehicle draws alongside | Test: S3, S36 (a, b, c), S38 (a, b) | Functional | assignment |
| PP-SWR-065 | While a large vehicle is alongside in one adjacent lane and a vehicle below the large-vehicle threshold is alongside or about to draw alongside in the opposite lane, lateral path deviation from the actual lane center shall be ≤ 0.02 m | Test: S3b (b), S15 (c) | Functional | mentor (offset only when no vehicle is approaching in the opposite lane). Tolerance by team agreement |
| PP-SWR-066 | When the path offsets for exactly one large vehicle (PP-SWR-055), maximum lateral deviation over 0–1 s shall be ≤ 0.12 m. When free space on each side accommodates a 0.10 m offset plus `dlc_offset_min`, at least one path while alongside shall have a mean offset ≥ 0.08 m over that segment, away from the large vehicle | Test: S3, S3b (a, d), S36 (a, b, c), S38 (a, b) | Functional | mentor (10 cm). Tolerance of 0.02 m by team agreement |
| PP-SWR-067 | When LCC is in REQUEST, `path_valid = true`, and none of the conditions in PP-SWR-124 or 142 through 145 applies, the LCC planner shall set `lcc_mode` to a mode other than NONE | Test: S1, S2, S11, S25, S26, S29, S35, S41, S43 | Safety, SG-02 | team agreement (formerly part of PP-SWR-030) |
| PP-SWR-071 | Under nominal conditions, once LCC has recentered the vehicle, the rear axle center shall remain within 0.10 m of the actual lane center | Test, closed loop: S1, S2 | Functional | mentor (lane centering). Tolerance by team agreement |

### 8.5 LCC lane geometry changes and ODD {#req-hwa-lane-change}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-060 | When one lane boundary widens outward (emergency stopping lane, branch, or added lane), DLC relative to the actual lane boundary on the widening side shall be ≥ 0 | Test, closed loop: S6b | Safety, SG-01 | mentor |
| PP-SWR-061 | When the lane model switches to a new lane, the path shall satisfy PP-SWR-100 to 102 | Test: S17 | Safety, SG-04 | team agreement |
| PP-SWR-062 | All requirements in Section 8 shall be met throughout the ODD in Section 5 using the same calibration set | Test: S19 | Functional | team agreement |
| PP-SWR-063 | When free space on each side is less than `free_space_min`, the LCC planner shall set `lane_too_narrow = true` in LccStatus | Test: S19 (b, f), S42 | Safety, SG-01 | team agreement |

### 8.6 LKA and ELK {#req-intervention}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-080 | When LKA or ELK starts intervening, the start of the path shall match the vehicle's actual lateral state within position error ≤ 0.1 m and v_lat error ≤ 0.1 m/s | Test: S4, S5, S6, S28, S31, S32, S33, S34, S36 (d, e) | Functional | assignment, with tolerances set by the team |
| PP-SWR-083 | obsolete (1.14, PP-TS-016): R79 5.1.6.1.2.1 and EU 2021/646 Annex I 3.6.4.1.1 permit interventions longer than 10 s and require an audible warning | — | Safety, SG-01 | R79 5.1.6.1.2.1, Annex 8 3.1.1.1; EU 2021/646 Annex I 3.6.4.1.1 |
| PP-SWR-084 | When LKA or ELK reports COMPLETED, DLC on both sides shall be ≥ 0 and center offset shall be ≤ 2·`d_end` | Test, closed loop: S4, S5, S6, S20, F24, S28, F26, S31, S32, S33, S34, S36 (d, e) | Functional | assignment (DLC) and mentor (`d_end`). Factor of 2 allows for estimation error by team agreement |
| PP-SWR-085 | After an LKA or ELK intervention, minimum DLC on the opposite side shall be ≥ 0 | Test, closed loop: S4, S4b, S5, S6, S7, S8, S8b (c, d, e), S20, S21, F24, S28, F26, S31, S32, S33, S34, S36 (d, e) | Safety, SG-01 | assignment |
| PP-SWR-086 | Minimum DTLE during an intervention shall be ≥ −0.3 m for LKA and solid-marking ELK, and ≥ −0.1 m for road-edge ELK | Test, closed loop: S4, S5, S6, S20, F24, S28, F26, S34 | Regulatory, SG-03 | Euro NCAP Assessment 4.3.2, 4.3.3.3; EU 2021/646 3.6.2 |
| PP-SWR-088 | During an ELK intervention for an adjacent-lane vehicle, minimum lateral clearance to that vehicle while the vehicles are alongside shall be ≥ 0.3 m | Test, closed loop: S7, S8, S8b (c, d, e), S21, S31, S32, S33, S36 (d, e) | Regulatory, SG-03 | Euro NCAP SA 4.3.3.4 (no impact) is the minimum; the team adopted the stricter 0.3 m from LSS 7.4.7 |
| PP-SWR-089 | If ELK is requested when the front tire is already more than 0.3 m beyond the marking on the requested side, the planner shall not start that ELK intervention | Test: S8 | Safety, SG-01 | team agreement |
| PP-SWR-090 | The planner shall not report COMPLETED until the termination conditions have held continuously for `T_end_hold` | Test: S4, S4b, S5, S6, S20, S21, F24, S28, F26, S31, S32, S33, S34, S36 (d, e) | Functional | team agreement |
| PP-SWR-091 | When EPS latency is up to 100 ms, minimum DTLE shall still satisfy PP-SWR-086 | Test, closed loop: S13 (a, b) | Safety, SG-03 | team agreement |
| PP-SWR-092 | If LKA, or ELK for a reason other than a road edge, is requested toward a side where the ego-lane marking is not a sufficiently reliable lane boundary in the lane model received by the planner, the planner shall not start that intervention | Test: F04 | Safety, SG-01 | EU 2021/646 recital 6, Annex I 3.6.2 (visible markings); Euro NCAP LSS 7.2.6 |
| PP-SWR-093 | If the reported hazard-side boundary of the current lane jumps 0.3–1.0 m outward from the actual boundary during LKA or ELK intervention, PP-SWR-085 and 086 shall remain satisfied | Test, closed loop: F24 (a–e) | Safety, SG-01 | mentor (an outward boundary jump first pushes the vehicle back into the lane, then pulls it outward) |
| PP-SWR-094 | During LKA or ELK intervention, once actual DLC on `side` has increased by at least 0.02 m from its minimum measured since intervention onset, DLC shall not decrease by more than 0.10 m from the maximum attained since that recovery point | Test, closed loop: S4, S4b, S5, S6, S7, S8, S8b (c, d, e), S12 (b, c, d), S13, S16, S20, S21, F24, S28, F26, S31, S32, S33, S34, S36 (d, e) | Safety, SG-01 | mentor (vehicle is pushed inward, then pulled outward). The 0.10 m limit is approximately 3·σ_c0 in daytime (PP-ASM-011). Recovery threshold of 0.02 m by team agreement |

There is no duration cutoff. An LKA or ELK intervention ends on COMPLETED (PP-SWR-032), withdrawal of REQUEST (PP-SWR-036, 037), driver override, or loss of the conditions for continuation (PP-SWR-046, 047). The ADAS Function block provides an audible warning for interventions longer than 10 s (ADAS Function Specification Section 10).

### 8.7 Limits, continuity, feasibility {#req-limits}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-100 | While `path_valid = true`, lateral deviation between consecutive paths shall be ≤ 0.05 m over 0–1 s, ≤ 0.1 m over 1–2 s, and ≤ 0.2 m after 2 s of the path | Test: all scenarios, all faults | Safety, SG-04 | team agreement (0–2 s); mentor (after 2 s) |
| PP-SWR-101 | While `path_valid = true`, heading difference between consecutive paths shall be ≤ 0.005 rad over 0–1 s, ≤ 0.01 rad over 1–2 s, and ≤ 0.02 rad after 2 s of the path | Test: all scenarios, all faults | Safety, SG-04 | team agreement (0–2 s); mentor (after 2 s) |
| PP-SWR-102 | While `path_valid = true`, curvature difference between consecutive paths shall be ≤ 0.0003 1/m over 0–1 s, ≤ 0.0006 1/m over 1–2 s, and ≤ 0.0012 1/m after 2 s of the path | Test: all scenarios, all faults | Safety, SG-04 | team agreement (0–2 s); mentor (after 2 s) |
| PP-SWR-110 | While LKA is in control, path a_y shall be ≤ 3.0 m/s² | Test: S4, S4b, S28 (a, b) | Safety, SG-01 | team agreement |
| PP-SWR-111 | While ELK is in control, path a_y shall be ≤ 4.0 m/s² | Test: S5, S6, S7, S8, S8b (c, d, e), S20, S21, S28 (c, d), S31, S32, S33, S34, S36 (d, e) | Safety, SG-01 | team agreement |
| PP-SWR-112 | While LKA is in control, added a_y shall be ≤ 1.5 m/s² | Test: S4, S4b, S28 (a, b) | Safety, SG-01 | team agreement |
| PP-SWR-113 | While ELK is in control, added a_y shall be ≤ 3.0 m/s² | Test: S5, S6, S7, S8, S8b (c, d, e), S20, S21, S28 (c, d), S31, S32, S33, S34, S36 (d, e) | Safety, SG-01 | team agreement |
| PP-SWR-114 | While LKA is in control, path lateral jerk shall be ≤ 5 m/s³ | Test: S4, S4b, S28 (a, b) | Safety, SG-01 | ISO 11270, section number to be verified |
| PP-SWR-115 | While ELK is in control, path lateral jerk shall be ≤ 10 m/s³ | Test: S5, S6, S7, S8, S8b (c, d, e), S20, S21, S28 (c, d), S31, S32, S33, S34, S36 (d, e) | Safety, SG-01 | team agreement |
| PP-SWR-116 | `front_wheel_angle` at every path point shall be ≤ `max_wheel_angle` from VehicleConfig | Test: all scenarios | Safety | VehicleConfig |
| PP-SWR-117 | The steering wheel rate derived from the path (rate of change of `front_wheel_angle` times `steering_ratio`) shall be ≤ `max_steering_wheel_rate` from VehicleConfig | Test: all scenarios | Safety | VehicleConfig |

Basis for steering authority limits: R79 does not limit CSF a_y. ELK at 4.0 m/s² leaves margin below the grip limit of about 4.9 m/s² on a wet road at μ = 0.5. The team agreed on the LKA limits and the added a_y limits.

### 8.8 Fault tolerance: lane model {#req-lane-faults}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-120 | When lane model c0 and c1 noise reaches nighttime levels (2.5 times the daytime level), the path shall satisfy the active function's jerk limit and PP-SWR-100 to 102 | Test: F01, F28 (a, d, g) | Safety, SG-01 | team agreement |
| PP-SWR-121 | When c0 jumps by 0.3–1.0 m in one frame, the path shall satisfy PP-SWR-100 to 102 | Test: F02, F27 | Safety, SG-04 | assignment |
| PP-SWR-149 | When the lane model view range briefly shortens, differs by marking, varies by frame, or is reported beyond the actually observed segment, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F22 (a, b, c, d, e, f), F28 (a, d, g) | Safety, SG-01 | assignment (detection range is a quality signal) |
| PP-SWR-122 | When the lane model misidentifies an adjacent-lane marking, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F03, S29 | Safety, SG-01 | team agreement |
| PP-SWR-123 | When the lane model loses one marking, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F04 (a–d), F28 (c) | Safety, SG-01 | team agreement |
| PP-SWR-124 | When no reliable lane boundary remains (ego-lane marking, adjacent marking, or road edge), or the lane model is invalid, the planner shall keep `path_valid = true` for `T_coast` and then set `path_valid = false` within one cycle of expiry. The LCC planner shall defer the start of `T_coast` while in `lcc_mode = FOLLOW` (PP-SWR-170 through 173) | Test: F05, F21 (e), F12 (Lane Model), F28 (b) | Safety, SG-02 | team agreement |
| PP-SWR-147 | When the lane model loses both ego-lane markings but at least one other reliable lane boundary remains, the planner shall keep `path_valid = true` | Test: F21 (a–d), F28 (e, f), S30 (g, h), S40 | Functional | mentor |
| PP-SWR-148 | When the lane model loses both ego-lane markings but at least one other reliable lane boundary remains, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F21 (a–d), F28 (e, f), S30 (g, h), S40 | Safety, SG-01 | team agreement |

### 8.9 Fault tolerance: timing and integrity {#req-timing-faults}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-126 | When messages are lost individually or in bursts, or have ±20 ms jitter, the path shall satisfy PP-SWR-100 to 102 and the active function's jerk limit | Test: F10 | Safety, SG-04 | team agreement |
| PP-SWR-127 | When messages arrive late or out of order, the path shall satisfy PP-SWR-100 to 102 | Test: F11 | Safety, SG-04 | team agreement |
| PP-SWR-128 | While the camera publishes at 20 Hz and the planner runs at 40 Hz, the path shall satisfy PP-SWR-100 to 102 every cycle | Test: all scenarios, F13 | Safety, SG-04 | team agreement |
| PP-SWR-129 | If a pub/sub message is duplicated, or its counter increments by no more than MaxDeltaCounter in Interface Control Document Section 3 relative to the previous received message, the output shall match the fault-free case with the same seed | Test: F15 (repeat, increment within limit) | Safety | AUTOSAR PRS E2E R22-11 [PRS_E2E_00591] (OK, OKSOMELOST) |
| PP-SWR-130 | If the counter stalls or increments by more than MaxDeltaCounter, a pub/sub message has valid = false, or a CAN frame has an invalid CRC, the output shall match the corresponding message-loss case | Test: F15 (excessive jump, frozen counter), F16 (a, c), F17 | Safety | AUTOSAR PRS E2E R22-11 [PRS_E2E_00591] (REPEATED, WRONGSEQUENCE); team agreement |
| PP-SWR-131 | If the age of the lane model or ObjectList exceeds 250 ms, the planner shall treat that input as invalid | Test: Q1 (300 ms) | Safety | team agreement |
| PP-SWR-132 | If an input timestamp is more than 10 ms in the future, the planner shall treat that input as invalid | Test: F19 | Safety | team agreement |
| PP-SWR-133 | While the age of the lane model or ObjectList is within 170–250 ms, the planner shall continue using that input | Test: Q1 (200 ms) | Functional | team agreement |
| PP-SWR-134 | The planner shall log the number of lane model and ObjectList frames with an age greater than 170 ms | Inspection | Functional | team agreement |

Basis: 170 ms = maximum assumed latency of 120 ms (PP-ASM-001) plus 50 ms; 250 ms = maximum latency swept in the benchmark (200 ms) plus 50 ms; 10 ms = maximum clock offset before initial synchronization (PP-ASM-012).

### 8.10 Fault tolerance: invalid input {#req-invalid-input}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-140 | If ObjectList is invalid, the LCC planner shall return the LCC center offset to zero while meeting PP-SWR-001, 003, and 100 through 102 | Test: F12 (Perception, on S3) | Safety | team agreement |
| PP-SWR-141 | If ObjectList is invalid, the LKA/ELK planner shall still perform any requested ELK intervention | Test: F12 (Perception, on S5) | Safety, SG-03 | team agreement |
| PP-SWR-142 | If the IMU, speed, or steering angle is invalid, including when the CAN frame reports the FAULT qualifier, the planner shall set `path_valid = false` within one cycle | Test: F12 (IMU, speed, steering angle), F16 (b), F17 | Safety | team agreement |
| PP-SWR-143 | If ego-motion is invalid, the planner shall set `path_valid = false` within one cycle | Test: F20 | Safety | team agreement |
| PP-SWR-144 | If VehicleStateEstimate is invalid, the planner shall not start a new LKA or ELK intervention | Test: F12 (v_y) | Safety | team agreement |
| PP-SWR-145 | If FunctionRequests exceeds the 75 ms timeout, each planner shall set its `lcc_mode` or `active_function` to NONE and set `path_valid = false` within one cycle | Test: F12 (FunctionRequests) | Safety | team agreement |
| PP-SWR-146 | If VehicleConfig is missing at startup, the planner shall not publish Trajectory | Demonstration | Safety | team agreement |

### 8.11 Fault tolerance: vehicle signals and clocks {#req-signal-faults}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-135 | When IMU noise is up to twice the datasheet level, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F07 (a, b) | Safety | Bosch SMI230 datasheet |
| PP-SWR-136 | When yaw-rate bias is up to 0.3 °/s, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F08 (a, b) | Safety | team agreement |
| PP-SWR-137 | When clock drift is up to ±100 ppm or gPTP synchronization is lost for up to 10 s, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: F14 (a, b, c) | Safety | team agreement |
| PP-SWR-138 | When filtered yaw rate is delayed by up to 50 ms without that delay being reported to the planner, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: Q2 (0–50 ms) | Safety | team agreement |
| PP-SWR-139 | While CAN signals are quantized according to the DBC scaling factor, PP-SWR-051 and 100 to 102 shall still be met | Test, closed loop: all scenarios, F18 | Safety | team agreement |

### 8.12 Interface with the longitudinal module {#req-longitudinal}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-150 | The LCC planner shall publish LateralLimits every cycle | Test: S14 | Interface | team agreement |
| PP-SWR-151 | `LateralLimits.v_max` shall equal √(aysmax / κ_max) within 5%, where κ_max is the maximum curvature of the actual lane center over the lane model's view range, limited to 126 m | Test: S14, Q4 | Interface | team agreement |
| PP-SWR-152 | `LateralLimits.distance` shall equal the longitudinal distance to the point with κ_max, with error ≤ 5 m | Test: S14 | Interface | team agreement |
| PP-SWR-153 | When LongitudinalPlan is valid, Trajectory `longitudinal_velocity` and `acceleration` shall be taken from LongitudinalPlan | Test: S14 | Interface | team agreement |
| PP-SWR-154 | If LongitudinalPlan is missing or exceeds its 75 ms timeout, Trajectory shall use the current speed held constant with acceleration set to 0 | Test: S14 (d) | Interface | team agreement |
| PP-SWR-155 | If LongitudinalPlan is missing or exceeds its 75 ms timeout, the planner shall keep `path_valid = true` | Test: S14 (d) | Safety | team agreement |
| PP-SWR-156 | If `v` or `a` at any LongitudinalPlan point is outside the range specified in Interface Control Document 5.7, including NaN or infinity, the planner shall treat the message as missing | Test: F23 | Interface | Interface Control Document 5.3, 5.7 |

### 8.13 LCC lead-vehicle following {#req-follow}

After loss of both ego-lane markings and all other reliable boundaries, the LCC planner follows the lead vehicle in preference to coasting on the previous path. The entry and maintenance conditions come from the mentor. Software Architectural Design Section 6.3 specifies path generation.

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-170 | When LCC is in REQUEST, neither L1 nor R1 is reliable, no other reliable lane boundary remains, and all conditions V1 through V6 and M1 through M6 below are met, the LCC planner shall set `lcc_mode = FOLLOW` within one cycle | Test: S22 (a, c, d, e), F25 (b on S22b), S27, S30 (a, c, e, j, l, m, n), S39 (c, d) | Functional | mentor |
| PP-SWR-171 | If any of V1 through V6 or M1 through M6 is unmet, the LCC planner shall not set `lcc_mode = FOLLOW` | Test: S22 (b), S23 (a–e), F25 (b on S22b), S27, S30 (b, d, f, g, h, i, k), S39 (a, b) | Safety, SG-01 | mentor |
| PP-SWR-172 | When `lcc_mode = FOLLOW` and any of M1 through M6 ceases to hold, the LCC planner shall leave FOLLOW within one cycle | Test: S22 (b, c, e), F25 (b on S22b, c), S27, S30 (c, e), S39 (a, b) | Safety, SG-01 | mentor |
| PP-SWR-173 | When the LCC planner leaves FOLLOW and the lane model still has no reliable boundary, PP-SWR-124 shall apply with `T_coast` starting on exit from FOLLOW | Test: S22 (b), F25 (b on S22b), S27, S30 (c, e), S39 (a, b) | Safety, SG-02 | team agreement |
| PP-SWR-174 | When both L1 and R1 become reliable again during `lcc_mode = FOLLOW`, `lcc_mode` shall return to LANE and the path shall meet PP-SWR-100 through 102 | Test: S22 (a), S27, S30 (l) | Safety, SG-04 | team agreement |
| PP-SWR-175 | While `lcc_mode = FOLLOW`, the path shall meet PP-SWR-001, 003, 051, and 100 through 102 | Test, closed loop: S22 (a, c, d), S27, S30 (a, j, l, m, n), S39 (c, d) | Safety, SG-01 | team agreement |
| PP-SWR-176 | If LeadTarget is invalid (missing, timed out, stale, or out of range), the LCC planner shall inhibit FOLLOW entry and exit FOLLOW within one cycle if active | Test: F25 (a, b, d), S27 | Safety, SG-01 | team agreement |
| PP-SWR-177 | `LccStatus.lcc_mode` shall identify the mode used to generate the path in that cycle | Test: S22, S23, S27, S30, S39 | Interface | team agreement |

**Lead-vehicle following entry conditions** (mentor).

| # | Condition | Notes |
|---|---|---|
| V1 | The lead vehicle is a truck or passenger car (`LeadTarget.classification` is TRUCK or CAR) |  |
| V2 | `LeadTarget.gap` is within [2 m, 50 m] | Measured from the ego vehicle's front bumper to the lead vehicle's rear bumper |
| V3 | Lateral separation between ego and lead vehicles < `follow_lat_max` (1.0 m) | Measured relative to the original lane center (PP-ASM-025) |
| V4 | Lead-vehicle lateral speed < `follow_vlat_max` (0.6 m/s) | Measured relative to the original lane center (PP-ASM-025) |
| V5 | `LeadTarget.id` equals `LongitudinalPlan.target_id` | The lead vehicle is the ACC target |
| V6 | Both ego-lane markings are lost while LCC is in control | A reliable adjacent-lane boundary or road edge inhibits following (PP-ASM-027) |

**Lead-vehicle following maintenance conditions** (mentor). Entry also requires all six conditions.

| # | Condition | Notes |
|---|---|---|
| M1 | Lateral path deviation from the original lane center < 0.8 m | Also capped by free space on each side minus `dlc_offset_min` (PP-ASM-026) |
| M2 | Both ego-lane markings remain lost and a valid following path exists |  |
| M3 | Ego speed < 60 km/h | `ESC_Speed` |
| M4 | Steering-wheel angle < 20° | `SAS_Steering` |
| M5 | Cumulative distance traveled in FOLLOW since L1 and R1 were last both reliable < 30 m | Integrate ego-motion |
| M6 | The lead vehicle is still a truck or passenger car with the same `id` |  |

### 8.14 Arbitrator integration {#req-arbitrator}

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-180 | While the LKA/ELK planner has `active_function = NONE`, its `Trajectory.header.valid` shall be false | Test: S9 | Interface | mentor (LKA/ELK activates only for lane departure) |
| PP-SWR-181 | Each planner shall meet all its requirements while the other planner is inactive | Inspection; Test: S9 | Interface | mentor (both planners integrate into the company's system) |

## 9. Performance targets {#req-targets}

There are no pass thresholds. The Software Qualification Test Specification measures these metrics to select a calibration set and compare techniques in this priority order: safety, regulatory compliance, driver experience, and computation time.

| ID | Requirement | Verification | Type | Source |
|---|---|---|---|---|
| PP-SWR-050 | Lateral path deviation should be small throughout the ODD and under lane model faults | Test: S1 (a, b, d, e), S6b, S11, S19, F03, F04, F21, F22, Q4, S25, S26, F27, F28, S29, S35, S40, S41, S43 | Performance | assignment |
| PP-SWR-002 | Maximum added a_y during LCC recentering or offsetting should be low | Test: S2, S3 | Performance | team agreement |
| PP-SWR-004 | Path lateral jerk while LCC is in control should be low | Test: S1 | Performance | team agreement |
| PP-SWR-008 | The time from when maximum required a_y drops below aysmax until `lateral_limit_reached` clears should be short | Test: S1 (a, b, d, e) | Performance | team agreement |
| PP-SWR-013 | Additional lateral deviation relative to the zero-latency case should be small when camera latency is 0–200 ms with ±20 ms jitter | Test: Q1 | Performance | team agreement |
| PP-SWR-016 | The 99th percentile of computation time per cycle should be low | Test: all scenarios | Performance | team agreement |
| PP-SWR-064 | The time from when `lateral_limit_reached` is set until required a_y at the vehicle's position exceeds aysmax should be long | Test: S1b | Performance | team agreement |
| PP-SWR-053 | The time from LCC taking control with the vehicle up to 0.5 m off center to a lateral offset ≤ 0.1 m should be short | Test: S2 | Performance | team agreement |
| PP-SWR-057 | Minimum lateral clearance from the vehicle body to objects on either side while offsetting the center should be large | Test: S3, S3b, S15 | Performance | team agreement |
| PP-SWR-059 | The time from when the rear of the large vehicle has passed to lateral deviation ≤ 0.1 m should be short | Test: S3 | Performance | team agreement |
| PP-SWR-068 | While LCC is in control, peak vehicle a_y should be low | Test, closed loop: S1, S1b, S14 | Performance | team agreement |
| PP-SWR-069 | While LCC is in control, peak vehicle lateral jerk should be low | Test, closed loop: S1, S1b, S14 | Performance | team agreement |
| PP-SWR-070 | While LCC is in control, minimum vehicle DLC across both sides should be high | Test, closed loop: S1, S1b, S2, S3, S25, S26, S29, S35, S36 (a, b, c), S37, S38, S40, S41, S43 | Performance | team agreement |
| PP-SWR-081 | The time from the start of the LKA intervention path to COMPLETED should be short | Test: S4 | Performance | team agreement |
| PP-SWR-082 | The time from the start of the ELK intervention path to COMPLETED should be short | Test: S5, S6, S7, S8, S8b (c, d, e), S20, S21, S31, S32, S33, S34, S36 (d, e) | Performance | team agreement |
| PP-SWR-087 | Minimum LKA DTLE should be large | Test, closed loop: S4 | Performance | team agreement |
| PP-SWR-125 | When lane model c2 is incorrect, the ratio of the path's lateral deviation over 2–3 s to the deviation of a path that follows the erroneous lane model exactly should be small | Test: F06 | Performance | assignment |
| PP-SWR-178 | While `lcc_mode = FOLLOW`, lateral deviation between the path and the actual lead-vehicle trail at the same longitudinal position should be small | Test: S22 (a, c, d) | Performance | team agreement |

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 1.0 | 2026-11-10 | Restructured as the Software Requirements Specification, baseline BL1. Separated requirements, performance targets, and calibration parameter limits; added the ODD (lane width 2.5–5.5 m, vehicle width ≤ 2.5 m including mirrors) and the Type column with safety goals; closed all previous open items (added PP-SWR-041 to 047, 063, and PP-ASM-017, 018); removed status labels and the open items section |
| 1.1 | 2026-11-10 | Added PP-ASM-019. The target platform is unknown and the planner requires only a C11 compiler |
| 1.2 | 2026-11-11 | Restricted PP-SWR-006 to the 0–1 s segment of the path. At long range, the lane model's cubic polynomial underestimates the curvature of short clothoids (6–11% at 72 m), so the planner cannot guarantee the requirement there. The vehicle follows the near segment, and the far segment is replanned each cycle |
| 1.3 | 2026-11-11 | Aligned PP-SWR-007 with R79. The flag must be set when a front tire starts to touch the marking. The old requirement measured against `T_flag` itself, so increasing `T_flag` could make it pass. Moved PP-SWR-008 to the performance targets and added PP-SWR-064 for warning lead time. Removed `delta_ay` and `T_flag` from Section 7. Updated the sources for PP-SWR-006 and `epsilon_ay` |
| 1.4 | 2026-11-11 | PP-SWR-051 applies only when free space on each side is ≥ `free_space_min`. The ODD permits a 2.5 m vehicle in a 2.5 m lane (PP-SWR-062), in which case a vehicle cannot maintain DLC ≥ 0. Report `lane_too_narrow` (PP-SWR-063) to make HWA unavailable. Requirements that refer to PP-SWR-051 (122, 123, 135 to 139, 148) inherit this condition |
| 1.5 | 2026-11-11 | Rewrote PP-SWR-055 and 056 using the clearance to a large vehicle and `gap_truck_min`. Defined alongside and clearance to a large vehicle. Added `gap_truck_min` to Section 7. Comparing clearance to the vehicle with clearance to the lane boundary could leave the path centered or shift it toward a large vehicle centered in the adjacent lane |
| 1.6 | 2026-11-12 | PP-SWR-032 and 041 separate the LKA and ELK phases. PP-SWR-036 and 037 reselect per 030 on cancellation. PP-SWR-047 distinguishes direct boundaries from boundaries outside the ego lane. Section 4 uses the magnitude of added a_y for completion. Clarified sources for 080, 083, 088, and 114 |
| 1.7 | 2026-11-12 | Added lane model view range to the definitions, PP-SWR-017 for accepting view ranges, PP-SWR-149 for view-range faults (F22), and PP-ASM-020. PP-SWR-151 caps the range at 126 m. PP-SWR-050 and 151 include the Q4 sweep. The planner must work across view ranges beyond the nominal 80 m |
| 1.8 | 2026-11-12 | Added F22 (f) to PP-SWR-042 and 149. A sustained loss of view range causes HWA to hand back control and then become available again |
| 1.9 | 2026-11-12 | PP-SWR-100 to 102 evaluate the path within the reported lane model view range, as defined under consecutive paths. Added PP-SWR-018 (`observed_horizon_s`) and PP-ASM-021. Beyond the view range the path is extrapolated. Enforcing continuity there can prevent tracking the lane when the view range is short (PP-PR-021, PP-TS-014). This affects all requirements that depend on PP-SWR-100 to 102 (031, 061, 120 to 128, 135 to 139, 148, 149), Interface Control Document 6.1, Software Detailed Design T4, and Software Qualification Test Specification 8.1 |
| 1.10 | 2026-11-12 | PP-SWR-018 now specifies only an upper bound. When the planner follows the previous reference line after a c0 jump (F02), it may conservatively report a shorter observed horizon than the lane model would indicate. The evaluator cannot observe when the planner follows the previous line. Changed after run 20261112-1240-matrix-M1-1bfd184 |
| 1.11 | 2026-11-12 | PP-ASM-021 specifies the controller type and a maximum lookahead of 0.6 s so the ADAS Functions module’s view-range thresholds can be verified |
| 1.12 | 2026-11-12 | Added PP-SWR-048 to treat FunctionRequests older than 45 ms as missing. Q3 at 60 ms exceeds the Interface Control Document’s maximum age. PP-PR-023 identified the missing planner response requirement |
| 1.13 | 2026-11-13 | Added PP-SWR-156 to treat out-of-range LongitudinalPlan messages as missing. B0 C2 failed because a plan near the upper float32 limit produced infinite Trajectory values (PP-PR-024). Verified by F23 |
| 1.14 | 2026-11-13 | Make PP-SWR-083 obsolete and add a note in Section 8.6 per PP-TS-016. R79 and EU 2021/646 require a warning once intervention exceeds 10 s. Cutting at 10 s conflicts with SG-02 and SG-03. S8b (c) becomes an intervention case for PP-SWR-082, 085, 111, 113, and 115 (PP-PR-027). Affects Hazard Analysis and Risk Assessment Section 4, Software Architectural Design, Software Detailed Design T7 and T9, Software Qualification Test Specification Sections 5 and 8.1, and Mentor Report |
| 1.15 | 2026-11-13 | PP-SWR-088 applies only while the vehicles are alongside. Add S8b (c, d, e) to Verification and apply the definition of alongside to all vehicles. Lateral clearance while the other vehicle is still behind does not indicate collision risk. S8b (c, d, e) exercise ELK for adjacent-lane traffic (PP-PR-029). Affects Software Qualification Test Specification Section 8.2 and the evaluator |
| 1.16 | 2026-11-13 | Exclude driver override from consecutive-path comparisons. PP-SWR-039 and 100 cannot both hold while the driver steers. R79 5.6.4.3 gives priority to the driver (PP-TS-017, PP-PR-032). Affects PP-SWR-100 through 102 and dependent requirements, Software Qualification Test Specification Section 8.1, and the evaluator |
| 1.17 | 2026-11-14 | Section 5 records the high-speed curve-entry observation limit (PP-PR-007 option B); PP-SWR-051 scope remains unchanged |
| 1.18 | 2026-11-14 | Add PP-SWR-092 to inhibit LKA and lane-marking ELK onset toward an unreliable ego-lane marking. EU 2021/646 does not require ELKS if no marking is present. Production systems do not intervene toward an unrecognized marking. The earlier behavior appeared only in Software Detailed Design (PP-PR-038). Affects Software Qualification Test Specification Sections 5 (F04) and 8.1, Software Detailed Design T9, and the evaluator |
| 1.19 | 2026-11-14 | PP-SWR-129 and 130 accept a counter jump within MaxDeltaCounter as a usable message and treat larger jumps or a frozen counter as message loss. PP-PR-035 resolves ambiguity in the earlier text using AUTOSAR E2E Profile 5 states. Affects Interface Control Document 1.11 Sections 3 and 4, Software Detailed Design T1, F15 (add g), and the evaluator |
| 1.20 | 2026-11-14 | PP-SWR-032 reports COMPLETED within 0.5 s after the conditions have held for `T_end_hold`. PP-TS-018 V1 allows this delay because the planner sees estimated states and cannot report at the exact true-motion tick. Early completion still fails PP-SWR-090. Affects PP-SWR-032 and S4, S5, S12, and S13 |
| 1.21 | 2026-11-16 | Relax PP-SWR-100 through 102 per the mentor, from 0.05 to 0.2 m, 0.005 to 0.02 rad, and 0.0003 to 0.0012 1/m, by the same factor of 4. Replace the assignment with the mentor as the source. The mentor raised PP-SWR-100 to 0.2 m and 101 and 102 were scaled accordingly. Affects dependent requirements (031, 061, 120 through 128, 135 through 139, 148, 149), Software Qualification Test Specification Section 8.1, Software Detailed Design T4, and Software Architectural Design A.3. PP-SWR-039 and 040 stay at 0.05 m and now differ from 100 |
| 1.22 | 2026-11-16 | Split PP-SWR-100 through 102 into three path-time segments. Retain 0.05 m, 0.005 rad, and 0.0003 1/m over 0–1 s, double the limits over 1–2 s, and use the mentor limits after 2 s (SRS 1.21). The controller looks ahead within the first segment (PP-ASM-021). At 25 m/s, a deviation of 0.2 m at 15 m changes a_y about 1.1 m/s² in one cycle, versus about 0.28 m/s² for 0.05 m (PP-TS-019). Affects the items in 1.21, Software Qualification Test Specification Section 8.1, Software Detailed Design T4, Software Architectural Design A.3, and Mentor Report |
| 1.23 | 2026-11-17 | PP-SWR-031 applies the exception to the first cycle of every LKA or ELK intervention and removes the condition that the vehicle deviates from the previous path by more than 0.1 m or 0.1 m/s. PP-SWR-049 requires the initial path curvature to match actual vehicle curvature. PP-PR-062 found that blending with the previous function's outward path while deviation was within tolerance delayed ELK correction (DTLE down to −0.54 m). The assignment requires no step in steering command. Affects PP-SWR-031, 049, 080, 100 through 102, Software Qualification Test Specification Section 8.1, T4, and T7 |
| 1.24 | 2026-11-18 | Split into the LCC planner (LCC, also known as HWA) and the LKA/ELK planner. The company's arbitrator selects between paths (PP-ASM-022). Keep LKA and ELK separate with ELK > LKA in the LKA/ELK planner. Add center offset ≤ `d_end` = 10 cm and `v_lat_end` = 0.15 m/s to termination per the mentor. Update PP-SWR-084 for a lane-center target. Apply a 10 cm offset for one large vehicle when no vehicle is approaching in the opposite lane, and preserve clearance balancing for two (PP-SWR-055, 065, 066). Add PP-SWR-093 and 094 (boundary jumps), 170 through 178 (lead-vehicle following), 180, 181, 019, and 067 (LCC steering in REQUEST, formerly PP-SWR-030). Extend PP-SWR-039 and 040 with the LKA and LCC REQUEST case. Add PP-ASM-022 through 028. Reason is the mentor's product change on 18 November. Affects all requirements using HWA, `active_function`, or PathStatus and the Interface Control Document, Software Architectural Design, Software Detailed Design, ADAS Function Specification, Hazard Analysis and Risk Assessment, Software Qualification Test Specification, and Mentor Report |
| 1.25 | 2026-11-18 | Add limits for `T_end_margin`, `T_return`, and `T_return_object` in Section 7. Requirements are unchanged. See PP-TS-026 and PP-PR-072 |
| 1.26 | 2026-11-23 | PP-SWR-001 raises the LCC path a_y limit from aysmax to aysmax + 0.3 m/s² under R79 5.6.2.1.1. Section 7 adds `ay_margin_hwa` (0–0.3 m/s²) and PP-ASM-029. PP-TS-020 selected V1a because the path needs spare lateral acceleration to recenter the vehicle when the curve itself requires aysmax. PP-SWR-094 verification now covers all LKA and ELK scenarios (S4b, S7, S8, S8b, S12, S13, S16, S21) because the requirement applies to every intervention (PP-PR-077). Affects PP-SWR-001, 051, 094, Software Architectural Design Sections 6.2, 9, 11, Software Detailed Design T10, Software Qualification Test Specification Section 5, and `calibration.yaml` |
| 1.27 | 2026-11-23 | PP-SWR-130 retains communication errors (counter, CRC) and pub/sub `valid = false`. PP-SWR-142 adds the FAULT qualifier and F16 (b). PP-PR-036 distinguishes sensor-reported faults from E2E-protected communication faults and calls for immediate handling before timeout. Affects PP-SWR-130, 142, Software Qualification Test Specification Section 6 (F16), and `sim/faults/channel.py`. PP-SWR-063 adds S19 (f), a narrowing lane while LCC is in control. S19 (b) now rejects LCC engagement per ADAS Function Specification Section 7 (PP-PR-003) |
| 1.28 | 2026-11-23 | Add performance targets PP-SWR-068 (peak vehicle a_y), 069 (peak vehicle lateral jerk), and 070 (minimum vehicle DLC). PP-TS-031 requires measures from actual vehicle motion for generator comparison. Feasibility limits cap path peaks, making them poor differentiators. Clearance to the lane boundary measures safety directly, while lane-center deviation (PP-SWR-050) serves as a proxy. Requirements are unchanged. Affects Software Qualification Test Specification Sections 8.2, 9.1, 9.2, and the evaluator |
| 1.29 | 2026-11-26 | Use the rear axle center's direction of travel for termination heading. PP-TS-032 found that sideslip made the previous body-heading condition unattainable in a tight curve (PP-PR-093). M5 applies the 30 m limit to the entire interval of ego-lane marking loss (PP-TS-033, PP-PR-091). Affects PP-SWR-032, 084, 090, 094, 170 through 173, Software Detailed Design T9 and T12, the planner, and the evaluator |
| 1.30 | 2026-11-26 | Section 7 adds `follow_dist_margin`. PP-PR-091 found that ego-motion underestimated distance, causing travel to exceed 30 m. Affects PP-SWR-171 and 172 and the planner |
| 1.31 | 2026-11-26 | Extend verification per the mentor. PP-SWR-071 scores sustained lane centering, 066 scores the offset target, and 094 measures from the start of recovery. Extend scoring for 032 and 090 and add F25 on S22b for the cumulative FOLLOW limit |
| 1.32 | 2026-11-26 | Extend existing verification to S25 through S28. Add car and motorcycle corridors, an ending adjacent lane, a lead-vehicle change during lane marking loss, and intervention across a curvature reversal |
| 1.33 | 2026-11-26 | Extend verification to S29–S41 and F26–F28 from Software Qualification Test Specification 1.59 (mixed lanes, lead-vehicle following boundaries, Euro NCAP LDC v1.2, R171 Annex 4, Vietnamese roads). Requirements are unchanged. Affects the Verification column of 41 requirements, the runner, and the evaluator |
| 1.34 | 2026-11-27 | Add S42 to verification of PP-SWR-051 and PP-SWR-063 when the ego lane ends |
| 1.35 | 2026-11-27 | Extend LCC verification to the S43 hairpins and move the S-bend above aysmax to S41f |
