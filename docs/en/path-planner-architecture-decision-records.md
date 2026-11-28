# Architecture Decision Records

| Item | Content |
|---|---|
| Document ID | `PP-ADR` |
| Version | 1.8 |
| Status | BL1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-18 |

## 1. Purpose and scope {#adr-scope}

- **Purpose.** Record the options considered, decisions, and consequences behind the two path planners described in Software Architectural Design.
- **Scope.** Design decisions for the LCC and LKA/ELK planners.

## 2. References {#adr-references}

| Document | Use |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Requirements and assumptions addressed by the decisions |
| [Software Architectural Design](report.html?doc=path-planner-software-architectural-design&lang=en) | Design details with references to the PP-ADRs |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en) | Test cases for comparing the alternatives |
| Nygard (2011), Documenting Architecture Decisions | Decision record format |
| Werling et al. (2010); Apollo (Baidu) | References for PP-ADR-001, 004 |

## 3. Conventions {#adr-format}

| Item | Convention |
|---|---|
| ID | Assign `PP-ADR-nnn` sequentially. Do not renumber or reuse IDs |
| Content | Five parts: context, alternatives considered, decision, consequences (benefits and trade-offs), and related items |
| Superseding a decision | Keep the old decision, note "superseded by PP-ADR-…" in its Decision row, and record the new decision in a new section |

## 4. Decision index {#adr-list}

| ID | Decision |
|---|---|
| PP-ADR-001 | Separate the lateral and longitudinal modules and exchange constraints |
| PP-ADR-002 | Compensate latency using the capture timestamp |
| PP-ADR-003 | Use two data-age thresholds: monitor and reject |
| PP-ADR-004 | Trajectory stitching with a gradual transition to the measured state as deviation increases |
| PP-ADR-005 | Share one lateral-state calculation with the ADAS Functions module |
| PP-ADR-006 | Check boundary consistency in the planner |
| PP-ADR-007 | Use three layers of noise mitigation based on the previous path |
| PP-ADR-008 | Set the center offset from the clearance to a large vehicle and limit it to actual free space |
| PP-ADR-009 | Follow the previous path for up to `T_coast`, then mark the path invalid |
| PP-ADR-010 | Compensate post-planner latency in the Lateral Controller |
| PP-ADR-011 | Infer the lane center from adjacent-lane markings and road edges in the planner |
| PP-ADR-012 | Use one calibration set for all vehicles |
| PP-ADR-013 | Use a C11 planner library with a C API and separate platform adapters |
| PP-ADR-014 | Calculate the lateral state independently in the planner and the ADAS Functions module |
| PP-ADR-015 | Report separate LKA and ELK phases in PathStatus |
| PP-ADR-016 | Separate LCC and LKA/ELK planners with a company-owned arbitrator |
| PP-ADR-017 | Retain LKA and ELK as distinct functions within the LKA/ELK planner |
| PP-ADR-018 | Follow the lead vehicle using a virtual reference line fitted to its trail |
| PP-ADR-019 | Update the intervention corridor asymmetrically when boundaries jump |
| PP-ADR-020 | Offset 10 cm for one large vehicle and balance clearances for two |
| PP-ADR-021 | Arrest lateral drift, then return gradually to lane center during LKA and ELK |

## 5. Decisions {#adr-decisions}

### PP-ADR-001 Separate the lateral and longitudinal modules and exchange constraints {#adr-001}

| Item | Content |
|---|---|
| Context | A cut-in and a curve beyond LCC's steering authority require both lateral and longitudinal responses. The path planner handles the lateral response only |
| Alternatives | A) One combined lateral and longitudinal planner. B) Two modules exchanging constraints through LateralLimits and LongitudinalPlan. C) Two modules without an exchange |
| Decision | B. The longitudinal module is the simulator's ACC stub, fixed across all planner versions. Retain C as the comparison baseline in S14 (mentor) |
| Consequences | Benefit: resembles a real vehicle; the longitudinal module can slow down before a curve. Trade-off: two additional interfaces; each side uses a message from the previous cycle, adding 25 ms of latency; a fallback is needed when LongitudinalPlan is lost |
| Related items | PP-SWR-009, 150 to 155; Software Architectural Design Section 6.1; S14 |

### PP-ADR-002 Compensate latency using the capture timestamp {#adr-002}

| Item | Content |
|---|---|
| Context | Lane model latency is 100 ± 20 ms (PP-ASM-001). Without compensation, the reference deviates by 0.25 m at 25 m on a curve with R = 250 m |
| Alternatives | A) No compensation. B) Compensate nominal latency: 0.05 m of deviation remains at 25 m due to jitter. C) Compensate from the capture timestamp using ego-motion |
| Decision | C |
| Consequences | Benefit: latency need not be known in advance; residual error comes only from ego-motion. Trade-off: depends on ego-motion and clock synchronization; an ego-motion fault invalidates the path immediately |
| Related items | PP-SWR-012, 013, 143; PP-ASM-001, 012, 013; Software Architectural Design Appendix A.1 |

### PP-ADR-003 Use two data-age thresholds: monitor and reject {#adr-003}

| Item | Content |
|---|---|
| Context | Actual latency is unknown (mentor). A single 170 ms threshold would mark every frame stale if actual latency were 200 ms |
| Alternatives | A) A single 170 ms threshold. B) Monitor at 170 ms (keep using the input and log it) and reject at 250 ms (treat the input as invalid) |
| Decision | B |
| Consequences | Benefit: the feature stays available when actual latency is slightly higher than assumed; logs reveal actual latency. Trade-off: the rejection threshold must be reset if measured latency is higher |
| Related items | PP-SWR-131 to 134; PP-ASM-001, 002; Software Architectural Design Appendix A.2 |

### PP-ADR-004 Trajectory stitching with a gradual transition to the measured state as deviation increases {#adr-004}

| Item | Content |
|---|---|
| Context | Starting the path from the measured state passes noise directly into it. Starting from the previous path is inaccurate once the vehicle has deviated |
| Alternatives | A) Start from the measured state each cycle. B) Start from the corresponding point on the previous path. C) Use B near the previous path and A beyond `stitch_reset`. D) Blend B and A by deviation, using only B below `stitch_soft_min`, only A at or beyond `stitch_reset`, and linear interpolation between them |
| Decision | Select D (PP-TS-021, 2026-11-16). The previous decision was C, as in Apollo trajectory stitching. Always use A at LKA or ELK onset |
| Consequences | Benefits are continuity under nominal conditions, accurate initialization at large deviations, and no toggling between A and B near the threshold. When the vehicle deviates from the previous path, some lane-model error propagates into the new path (S-curve, PP-PR-004). At LKA or ELK onset, the new path starts independently of the previous path. Steering remains continuous because initial curvature comes from the vehicle (PP-SWR-049) |
| Related items | PP-SWR-031, 049, 080, 100. Software Architectural Design Section 4.2. PP-TS-021 and PP-PR-062 |

### PP-ADR-005 Share one lateral-state calculation with the ADAS Functions module {#adr-005}

| Item | Content |
|---|---|
| Context | The ADAS Functions module (for TLC) and the planner (for intervention paths) need the same measured lateral state |
| Alternatives | A) Share a function with the same inputs. B) Have the planner calculate it independently. C) Have the ADAS Functions module publish the state in a message |
| Decision | A. Superseded by PP-ADR-014 |
| Consequences | Both modules use the same value and share a library dependency. B can produce inconsistent results (TLC of 1.0 s versus 1.3 s). C adds about 20 ms of latency and leaves the planner to calculate TLC for LCC |
| Related items | PP-SWR-080; Software Architectural Design Section 4.2 |

### PP-ADR-006 Check boundary consistency in the planner {#adr-006}

| Item | Content |
|---|---|
| Context | The lane model does not publish a c0 jump flag (PP-ASM-009); the Mobileye CAN protocol also has no such flag |
| Alternatives | A) Rely on a lane model flag. B) Check each boundary at two time scales in the planner: frame by frame against the previous frame transformed using ego-motion, and on a slower scale using parallelism and lane width |
| Decision | B. If a flag becomes available later, use it only as a secondary source |
| Consequences | Benefit: no dependency on the camera vendor; one mechanism for c0 jumps, misidentified markings, and lane widening. Trade-off: extra logic and calibration parameters; genuine lane changes are recognized after `T_confirm` |
| Related items | PP-SWR-060, 121, 122; PP-ASM-009; Software Architectural Design Section 4 |

### PP-ADR-007 Use three layers of noise mitigation based on the previous path {#adr-007}

| Item | Content |
|---|---|
| Context | The filtered lane model still fluctuates slightly (PP-ASM-011). A path that follows each frame causes the steering wheel to oscillate as well |
| Alternatives | A) Filter the sensor data again in the planner. B) Start from the previous path, rate-limit reference changes, and penalize jerk |
| Decision | B |
| Consequences | Benefit: smooth paths under noise without duplicating the lane model's work. Trade-off: slower response to genuine lane changes; the Software Qualification Test Specification measures both effects |
| Related items | PP-SWR-120; target PP-SWR-050; Software Architectural Design Section 4.1 |

### PP-ADR-008 Set the center offset from the clearance to a large vehicle and limit it to actual free space {#adr-008}

| Item | Content |
|---|---|
| Context | LCC offsets the lane center for a large vehicle in an adjacent lane (assignment). The path shall avoid shifting toward the widened side of a lane (mentor). The planner must support lane widths of 2.5–5.5 m and vehicles up to 2.5 m wide |
| Alternatives | A) Use clearance to the raw road edge and a fixed offset of ±0.3 m. B) Balance clearances on both sides, using the reference line's lane boundary on an unoccupied side. C) Shift away from the large vehicle by the shortfall from `gap_truck_min`. Balance the clearances when there are large vehicles on both sides. B and C both limit the offset to actual free space |
| Decision | Select C (2026-11-11), replacing B. See Software Architectural Design Section 6 for o_lim = max(0, min(`offset_max`, s − `dlc_offset_min`)), where s = (W_lane − W_vehicle) / 2. A large vehicle centered in its lane can have more clearance than the lane boundary. In this case B produces no offset or shifts toward the large vehicle. PP-ADR-020 supersedes the single-large-vehicle case (2026-11-18) |
| Consequences | The path shifts away from the large vehicle, with a larger offset at smaller clearances. Lane widening does not pull the path toward that side. The path stays centered with large vehicles on both sides. It works for every lane and vehicle and respects PP-SWR-051. This adds `gap_truck_min` and depends on reference line quality. A wide vehicle in a narrow lane has little room to shift |
| Related items | PP-SWR-051, 055, 056, 060, 062; target 057; Software Architectural Design Section 6 |

### PP-ADR-009 Follow the previous path for up to `T_coast`, then mark the path invalid {#adr-009}

| Item | Content |
|---|---|
| Context | When no reliable boundary remains, the vehicle's position in the lane depends solely on ego-motion, which accumulates error. No regulation specifies a duration; R79 5.6.2.2.3 only requires that steering assistance not be removed suddenly |
| Alternatives | Follow the previous path for 0.5 s, 1 s, 2 s, or 3 s. With a yaw-rate bias of 0.3 °/s at 25 m/s, the respective deviations are 0.02, 0.06, 0.25, and 0.56 m |
| Decision | `T_coast` ≤ 1 s, initially 1 s |
| Consequences | Benefit: small deviation relative to the free space in the lane. Trade-off: including the 1 s for which the lane model already reconstructs the markings (PP-ASM-010), there are about 2 s without measured markings |
| Related items | PP-SWR-124; PP-ASM-008, 010; Software Architectural Design Appendix A.4 |

### PP-ADR-010 Compensate post-planner latency in the Lateral Controller {#adr-010}

| Item | Content |
|---|---|
| Context | About 66 ms elapse between path publication and wheel response (Software Architectural Design Section 3.3) |
| Alternatives | A) Have the planner advance the path by the post-planner latency. B) Have the Lateral Controller read the path at the current time plus actuation latency, using `header.stamp_us` and `time_from_start` |
| Decision | B |
| Consequences | Benefit: the two modules do not compensate the same latency twice; the planner does not need to know EPS latency. Trade-off: the Lateral Controller team must use the timestamp correctly (PP-ASM-017) |
| Related items | PP-SWR-012; PP-ASM-007, 014, 017; Software Architectural Design Section 3.3 |

### PP-ADR-011 Infer the lane center from adjacent-lane markings and road edges in the planner {#adr-011}

| Item | Content |
|---|---|
| Context | The lane model publishes markings for three lanes and road edges. Both ego-lane markings can disappear while adjacent-lane markings or road edges are still measured (mentor) |
| Alternatives | A) Follow the previous path for `T_coast`, then mark it invalid, ignoring other boundaries. B) Have the lane model reconstruct the ego-lane markings and publish PREDICTED. C) Infer the lane center from all remaining reliable boundaries in the planner and fuse the estimates by variance; inference requires confidence `conf_inferred` > `conf_ego` |
| Decision | Select C (mentor). Only LCC steers on an inferred lane center. LKA and ELK require reliable ego-lane markings (mentor) |
| Consequences | LCC continues after losing ego-lane markings. The design extends the one-marking-plus-memorized-width mechanism and retains all consistency checks in the planner. A lane center inferred from outer boundaries is less accurate and becomes incorrect if the adjacent lane changes width while markings are lost. A discards available information. B hides the distinction between measured and reconstructed markings |
| Related items | PP-SWR-047, 124, 147, 148; PP-ADR-006, 009; Software Architectural Design Section 4 |

### PP-ADR-012 Use one calibration set for all vehicles {#adr-012}

| Item | Content |
|---|---|
| Context | The system must integrate into any passenger car, including models that have not been released yet |
| Alternatives | A) One calibration set per vehicle. B) One shared calibration set; the planner obtains vehicle information only through VehicleConfig |
| Decision | B |
| Consequences | Benefit: no recalibration when integrating a new vehicle; demonstrates that the planner generalizes. Trade-off: the shared set can be less optimal for individual vehicles; all formulas must be parameterized by VehicleConfig |
| Related items | PP-SWR-062, 116, 117; Software Architectural Design Section 11; Software Qualification Test Specification (flexibility) |

### PP-ADR-013 Use a C11 planner library with a C API and separate platform adapters {#adr-013}

| Item | Content |
|---|---|
| Context | The mentor needs to integrate the planner into a real system for verification. The target platform is unknown (PP-ASM-019). The benchmark must evaluate the code that will be delivered |
| Alternatives | A) Python. B) Prototype in Python, then port to C. C) C11 with a C API and a separate adapter per platform. D) C++17 |
| Decision | C. Apply a subset of MISRA C:2012. The caller supplies state memory. The planner uses no dynamic allocation, file reads, or global variables. Calibration is generated as a constant struct at build time. The simulator calls the same library through the SIL adapter |
| Consequences | Platforms with C support can call the planner (AUTOSAR Classic, Adaptive, Linux, QNX, ROS 2). SIL and the target run the same source code with deterministic execution time. Algorithm trials take longer than in Python. Calibration changes require a rebuild. Free tools can check only part of MISRA C:2012 |
| Related items | PP-ASM-019, Interface Control Document Section 4, Software Detailed Design Section 3 |

### PP-ADR-014 Calculate the lateral state independently in the planner and the ADAS Functions module {#adr-014}

| Item | Content |
|---|---|
| Context | The assignment requires an end-to-end path planner. It must integrate into a real system (PP-ADR-013) where another team supplies the ADAS Functions module |
| Alternatives | A) Share a function with the ADAS Functions module (PP-ADR-005). B) Have the planner calculate the state from its own inputs. C) Have the ADAS Functions module publish the state in a message |
| Decision | B. The ADAS Functions module computes its own state as specified in ADAS Function Specification Section 5. Each module implements the same formulas independently |
| Consequences | The planner has no code dependency on the other module. The ADAS Functions stub in the simulator is independent of the planner. The module's TLC and the planner's lateral-state estimate can disagree (for example, 1.0 s versus 1.3 s). The planner must tolerate the discrepancy. PP-SWR-080 is still evaluated against the vehicle's actual state |
| Related items | Supersedes PP-ADR-005. See PP-ADR-013, PP-SWR-080, Software Architectural Design Section 4.2, and Software Detailed Design Section 9 |

### PP-ADR-015 Report separate LKA and ELK phases in PathStatus {#adr-015}

| Item | Content |
|---|---|
| Context | When ELK reaches COMPLETED, T9 can select LKA if it is in REQUEST under PP-SWR-033. The ADAS Functions module must identify which function just completed |
| Alternatives | A) Use a shared phase with `active_function`. B) Use a separate phase for each function |
| Decision | Select B. PathStatus contains `lka_phase` and `elk_phase`. From Interface Control Document 1.13 they belong to the LKA/ELK planner's InterventionStatus (PP-ADR-016). Each phase stays COMPLETED until its corresponding request leaves REQUEST |
| Consequences | One message can report ELK COMPLETED and LKA ACTIVE. The sender and receiver must use the same schema version |
| Related items | PP-TS-011, PP-SWR-032, 033, 041, Interface Control Document Section 6.2 |

### PP-ADR-016 Separate LCC and LKA/ELK planners with a company-owned arbitrator {#adr-016}

| Item | Content |
|---|---|
| Context | On 2026-11-18 the mentor removed the arbitrator from the internship scope because the company already has one. The team will deliver two planners for integration. The first handles LCC and the second handles LKA and ELK |
| Alternatives | A) One planner for all three functions, with internal arbitration (previous design). B) Two independent C11 libraries, with the company's arbitrator selecting the path. C) Two planners in one library with two APIs |
| Decision | Select B. The libraries share source for input checks and T2, T4, T6, T10, and T11. They are built separately and have independent runtime state and call contracts (`pp_lcc_`, `pp_lkaelk_`). PP-ASM-022 covers path selection. Each planner must work when the other is inactive (PP-SWR-181) |
| Consequences | This matches the company's integration model, allows independent testing, and removes inter-function arbitration from the planners. It requires two sets of schemas, APIs, and adapters, and the LCC path must be available from the actual vehicle position at any time (PP-SWR-039, 040). Both compute times add within one cycle. Earlier benchmark results are no longer directly comparable |
| Related items | PP-ASM-022 and PP-SWR-019, 039, 040, 180, 181. Software Architectural Design Section 3 and Interface Control Document Sections 4 and 6 |

### PP-ADR-017 Retain LKA and ELK as distinct functions within the LKA/ELK planner {#adr-017}

| Item | Content |
|---|---|
| Context | The mentor proposed merging LKA and ELK given the time remaining. LKA is CSF (R79 2.3.4.2 c). Lane-marking and road-edge ELK are CSF under ELKS (EU 2021/646). ELK for adjacent-lane traffic is ESF (R79 2.3.4.3 a). Euro NCAP scores two separate test sets (LSS 7.2.4 and 7.2.5). Both functions already have separate documentation, source code, and tests |
| Alternatives | A) Merge the functions and use one trigger threshold. B) Keep them separate and prioritize ELK over LKA within one planner |
| Decision | Select B (2026-11-18). Apply the mentor's 10 cm and 0.15 m/s termination thresholds to both functions (PP-ASM-028) |
| Consequences | This reflects function behavior and the referenced standards, preserves existing tests and documents, and keeps separate lateral acceleration limits, jerk limits, DTLE, and phases. It adds a small selection step (ELK > LKA) and retains separate `T_lka` and `T_elk` parameters |
| Related items | PP-SWR-030 through 041 and 110 through 115. Software Architectural Design Sections 5 and 7, and ADAS Function Specification Sections 3 and 9 |

### PP-ADR-018 Follow the lead vehicle using a virtual reference line fitted to its trail {#adr-018}

| Item | Content |
|---|---|
| Context | The mentor limits LCC lead-vehicle following to 30 m after loss of both ego-lane markings. Inputs are lead-vehicle center, bumper-to-bumper distance, heading, and relative velocity. In a curve, the lead vehicle's y offset in `base_link` can reach 3.0 m at 30 m (R = 150 m) |
| Alternatives | A) Fit a Hermite segment from the ego vehicle to the current lead position. B) Store a position history, transform it using ego-motion, and fit a polynomial to the trail. C) Follow the previous path until `T_coast` expires |
| Decision | Select B and evaluate entry and maintenance against the original lane center. A cuts inside the curve, while the trail follows the lead vehicle's actual route. C permits at most 1 s of following (PP-ADR-009) |
| Consequences | The path follows the lead vehicle's route without requiring a vehicle model for the lead. The trail uses a fixed-size buffer (`trail_n`) and must be recorded while lane markings are still available. Fit quality depends on lead position noise. Following is limited to 30 m |
| Related items | PP-SWR-170 through 178 and PP-ASM-024, 025, 027. Software Architectural Design Section 6.3 and Software Detailed Design Section 5.1 (T12) |

### PP-ADR-019 Update the intervention corridor asymmetrically when boundaries jump {#adr-019}

| Item | Content |
|---|---|
| Context | The mentor noted that a road edge can appear to jump outward in the lane model. This first steers the vehicle back into the lane and then pulls it out. The intervention path is sampled on each cycle's reference line, so it shifts with a boundary jump. The new termination thresholds (10 cm and 0.15 m/s) are evaluated on the same reference line |
| Alternatives | A) Keep the per-cycle reference line and rely on T2 jump filtering. B) Latch the corridor at onset, accept inward motion after `corridor_toward` and outward motion after `T_confirm`, and filter accepted boundaries with `corridor_tau`. C) Freeze the corridor for the entire intervention |
| Decision | Select B. In A, T2 accepts a real change after `T_confirm`, by which time the path has already moved. C cannot track real lane changes |
| Consequences | An outward jump does not pull the vehicle outward, lane-model noise does not steer the vehicle, real inward shifts are followed quickly, and COMPLETED is not reported in error. A true widening still guides the vehicle toward the previous center for at least `T_confirm`. The design adds corridor state |
| Related items | PP-SWR-084, 093, 094. Software Architectural Design Section 7.2 and Software Detailed Design T9 step 7 |

### PP-ADR-020 Offset 10 cm for one large vehicle and balance clearances for two {#adr-020}

| Item | Content |
|---|---|
| Context | PP-ADR-008 sets the offset from the clearance shortfall relative to `gap_truck_min`. On 2026-11-18 the mentor requested a 10 cm offset away from a truck if no vehicle is approaching in the opposite adjacent lane |
| Alternatives | A) Retain PP-ADR-008. B) Apply a fixed 10 cm offset with a large vehicle on one side and zero offset with vehicles on both sides. C) For one large vehicle, offset by 10 cm if no vehicle is approaching in the opposite lane. For two, retain clearance balancing from PP-ADR-008 |
| Decision | Select C. Supersede PP-ADR-008 for one large vehicle. Retain balancing for two because the mentor did not specify that case and balancing never shifts toward the side with less clearance (PP-SWR-056) |
| Consequences | This follows the mentor's decision and still handles two trucks. A 10 cm offset may leave less than `gap_truck_min` when a single large vehicle is very close. Safety on the opposite side takes priority (PP-SWR-065) |
| Related items | PP-SWR-055, 056, 065, 066 and Software Architectural Design Section 6 |

### PP-ADR-021 Arrest lateral drift, then return gradually to lane center during LKA and ELK {#adr-021}

| Item | Content |
|---|---|
| Context | With lane center as the target, a short quintic returns the vehicle quickly, overshoots, and then corrects. Intervention-side DLC drops again by more than 0.1 m, failing PP-SWR-094 |
| Alternatives | A) Retain one quintic. B) Use one longer quintic. C) Use two phases, arresting drift over `T_lka` or `T_elk`, then returning to center over `T_return` |
| Decision | Select C with 1.25 s for LKA drift arrest, 0.75 s for ELK drift arrest, and 4 s to return to center, per PP-TS-026 V4. For ELK triggered by adjacent-lane traffic, return to center in 2 s to maintain clearance (PP-SWR-088). A and B still fail PP-SWR-094 in many cases. B also lets the vehicle get closer to the marking |
| Consequences | The vehicle avoids centerline overshoot while arresting drift quickly. Time to COMPLETED increases by about 1–2 s, worsening targets 081 and 082. Adds `T_return` |
| Related items | PP-SWR-085, 086, 088, 094, targets 081 and 082, PP-TS-026, and Software Detailed Design Section 10 |

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 1.0 | 2026-11-10 | Restructured as Architecture Decision Records, baseline BL1. All decisions are final; PP-ADR-008 limits the offset to actual free space; PP-ADR-009 uses `T_coast` ≤ 1 s; added PP-ADR-012; removed status labels and open items |
| 1.1 | 2026-11-10 | Added PP-ADR-013 for the C11 library, C API, and separate platform adapters |
| 1.2 | 2026-11-10 | Added PP-ADR-014 for independent lateral-state calculation in the planner. Superseded PP-ADR-005 |
| 1.3 | 2026-11-11 | Selected C in PP-ADR-008, superseding B. The offset is based on the clearance shortfall from `gap_truck_min` |
| 1.4 | 2026-11-12 | Added PP-ADR-015 for separate LKA and ELK phases in PathStatus |
| 1.5 | 2026-11-16 | PP-ADR-004 selects D over C and blends the previous path with the measured state based on deviation. PP-TS-021 (20261116-1748-study-PP-TS-021-8726b80) showed that with C the vehicle stays just below `stitch_reset` and the controller adds a_y (PP-PR-056). A lower threshold makes the path switch each cycle |
| 1.6 | 2026-11-17 | PP-ADR-004 records the effect at LKA or ELK onset per SRS 1.23 (PP-PR-062) |
| 1.7 | 2026-11-18 | Add PP-ADR-016 through 020 for the planner split, distinct LKA and ELK functions, lead-vehicle following, the intervention corridor, and the 10 cm offset (partially superseding PP-ADR-008). Move PP-ADR-015 to InterventionStatus. Reason is the mentor's product change on 18 November (SRS 1.24) |
| 1.8 | 2026-11-18 | Add PP-ADR-021. In PP-ADR-019, filter corridor noise and require an inward shift to persist for `corridor_toward`, per PP-TS-026 and PP-PR-071, 072 |
