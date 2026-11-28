# Week 3 Mentor Report

| Field | Value |
|---|---|
| Document ID | `PP-MR` |
| Version | 1.8 |
| Status | BL1 |
| Author | thongbui |
| Reviewer |   |
| Last updated | 2026-11-27 |

## 1. Project overview {#summary-scope}

The project has two C11 path planners running in Software-in-the-Loop (SIL). The LCC planner keeps the vehicle in its lane and can follow the lead vehicle's trail when lane markings are lost. The LKA/ELK planner generates an intervention path when the vehicle drifts. Each planner runs independently at 40 Hz. The system arbitrator selects the path sent to the Lateral Controller. SIL uses a test arbitrator.

Both libraries passed B0 integration. The 26 November `full` suite completed **7,322 runs across six vehicle profiles** with a **Fail** verdict. The two most frequent blocker failures were the vehicle drifting back toward the hazard side after LKA/ELK had begun to recover, and wheels crossing the lane boundary while LCC was required to keep the vehicle in lane.

## 2. Technical Documents {#summary-requests}

| Document | Contents |
|---|---|
| [ADAS Function Specification](technical-documents/?doc=adas-function-specification&lang=en) | Conditions for LCC, LKA, and ELK requests, driver override, and warnings. |
| [Software Requirements Specification](technical-documents/?doc=path-planner-software-requirements-specification&lang=en) | ODD, limits, requirements for each planner, and verification methods for each `PP-SWR`. |
| [Interface Control Document](technical-documents/?doc=path-planner-interface-control-document&lang=en) | The two C API families, shared and planner-specific inputs, and each planner's outputs. |
| [Software Architectural Design](technical-documents/?doc=path-planner-software-architectural-design&lang=en) · [Software Detailed Design](technical-documents/?doc=path-planner-software-detailed-design&lang=en) | Processing sequence every 25 ms. Algorithms T1–T12, state, and calibration parameters. |
| [Architecture Decision Records](technical-documents/?doc=path-planner-architecture-decision-records&lang=en) | Rationale for splitting the planners, following the lead vehicle's trail, and using a two-phase intervention path. |
| [Hazard Analysis and Risk Assessment](technical-documents/?doc=path-planner-hazard-analysis-and-risk-assessment&lang=en) | Hazards, safety goals, proposed ASILs, and SOTIF triggering conditions. |
| [Software Qualification Test Specification](technical-documents/?doc=path-planner-software-qualification-test-specification&lang=en) · [Unit and unit integration testing](technical-documents/?doc=path-planner-software-qualification-test-specification&lang=en#uts-scope) | SIL scenarios, fault injection, and pass criteria by requirement. Tests for individual C units and their integration. |

## 3. Framework {#summary-system}

| Component | Purpose |
|---|---|
| Interface and SIL adapter | Generate C headers and Python types from a shared schema. Load `libpp_lcc` and `libpp_lkaelk` through `ctypes` and allocate separate state for each planner. |
| Case generation | Select variants, vehicle profiles, and seeds from OpenSCENARIO and OpenDRIVE for `smoke`, `regression`, or `full`. The manifest records the cases and library identities so the configuration can be replayed or used to compare builds. |
| Execution and scoring | Run B0 before the suite. Score each planner using the inputs and outputs defined in the Interface Control Document, plus simulated vehicle measurements when a criterion needs ground truth. Reports identify the `PP-SWR`, case, seed, and time of failure when measurable. |
| Results review | The Workbench can run a case, replay it, or compare two runs. The runner saves MCAP logs for in-scope failures so the timeline can be inspected. The CLI, suite runner, and Workbench share the execution core. |

[Simulation Workbench](simulation/?lang=en) · [Simulation Runbook (VI)](https://github.com/thongbuind/Path-planning-for-the-L2-lateral-feature/blob/main/docs/vi/simulation-runbook.md)

## 4. Software-in-the-Loop (SIL) {#summary-sil}

- **Open loop.** The vehicle follows prescribed motion, giving planner builds the same inputs so their paths can be compared directly.
- **Closed loop.** The test arbitrator selects the LKA/ELK path when an intervention is active and the trajectory is valid. It uses the LCC path on other cycles. The test Lateral Controller and EPS steer a bicycle vehicle model. The evaluator measures DLC and vehicle response from ground truth. Path jerk and continuity are measured from the planner output.
- **Inputs and vehicle profiles.** The scheduler uses a 1 ms step. SIL simulates latency, noise, message loss, and counter/CRC faults. Mode B uses ground truth to generate requests for planner scoring. Mode A uses simulated signals to check activation timing. VP-0 through VP-5 share one calibration and pass their vehicle parameters through `VehicleConfig`.
- **Test longitudinal module.** ACC reads `LateralLimits` to slow down before a curve and returns `LongitudinalPlan`. When using lateral limits, ACC also caps speed based on visibility. Driver speed override cases still run and are labelled when they exceed the visibility-based speed.

The nine models in the Simulation Handbook have yet to be validated against real vehicle data. The results below apply to the SIL configuration used in the run. [Simulation Handbook (VI)](https://github.com/thongbuind/Path-planning-for-the-L2-lateral-feature/blob/main/docs/vi/simulation-handbook.md#15-validation-hb-validation)

## 5. Path Planner {#summary-design}

Both planners check inputs, compensate for lane model latency using ego-motion, build a reference line, generate and stitch the path, and check feasibility. Each outputs a `Trajectory` of 31 points over 3 s, with `observed_horizon_s` marking the part within the observation range.

| Planner | Behavior | Planner-specific outputs |
|---|---|---|
| LCC | A quintic path holds or returns to lane center. When a large vehicle is in the adjacent lane, the path can shift within the available corridor. The planner sends a speed limit to the longitudinal module for curves. | `LccStatus`, `LateralLimits` |
| LCC with missing lane markings | With one marking left, use the remembered lane width. With a reliable adjacent marking or road edge, infer lane center. When boundaries are unavailable and the lead vehicle qualifies, build a reference line from the car or truck's trail. The FOLLOW limit is 30 m cumulatively per marking-loss episode. If lead following is unavailable, the planner can reuse the previous path during COAST. | `lcc_mode`, `follow_distance` in `LccStatus` |
| LKA/ELK | Select LKA or ELK from the ADAS requests. When the vehicle is drifting outward, the quintic path first arrests the drift, then returns the vehicle to lane center. The planner sets the corridor at intervention start and confirms boundary jumps before moving the corridor outward. It reports `COMPLETED` once the stability conditions have held long enough. | `InterventionStatus` with separate phases for LKA and ELK |

## 6. Benchmark {#summary-verification}

The current suite covers lane keeping, lead following, interventions, handovers, and input faults, with test grids based on UN R79, UN R171, EU ELKS, and Euro NCAP within planner scope. The Vietnam road cases include lanes shared by cars and motorcycles, trucks encroaching into the lane, roads with only road edges, and mountain roads with short visibility. S42 checks lane keeping and the `lane_too_narrow` flag as the ego lane tapers to zero. S42 was outside the scope of the 26 November run. [Scenario catalogue](technical-documents/?doc=path-planner-software-qualification-test-specification&lang=en#benchmark-scenarios)

The 26 November `full` run used both libraries at commit `8151e17`, calibration `9639a9e96d39`, and the `quintic_duration` LCC generator. The verdict was **Fail**, with **527 in-scope failed runs**, **4 unscored runs**, and **0 execution errors**. The evaluator recorded **137 blocker violations** and **433 minor violations**. A run can fail more than one criterion. The four unscored runs were LCC-only S9(a) runs where the conditions for scoring `PP-SWR-181` were unmet. [Benchmark dashboard](benchmark/?lang=en)

The run record is `20261126-1612-suite-full-8151e17`. The SIL report lists the simulator and evaluator as `8151e17-dirty`. The archived manifest records `dirty: false`.

| Result | Measurements and cases for review |
|---|---|
| B0 · Integration | Both libraries passed the mandatory checks. Determinism and interleaving checks produced bit-identical outputs across 400 cycles. `C1.layout` could not verify the schema version from the libraries. |
| `PP-SWR-094` · DLC after recovery starts | **87 blocker violations.** After recovery began, DLC on the intervention side dropped again by more than 0.10 m from the best value reached. Many failures were in S32 and S33, the ELK groups with motorcycles or cars in the adjacent lane. |
| `PP-SWR-051` · Lane keeping when conditions apply | **31 blocker violations.** DLC fell below zero in S29 mixed lanes, S41 mountain roads, and some cases with incorrect markings or visibility. |
| `PP-SWR-171` · Lead-following conditions | **16 blocker violations.** LCC reported FOLLOW when a condition for entering or remaining in FOLLOW was unmet. |
| `PP-SWR-032` and `PP-SWR-090` · LKA/ELK completion | **176 minor violations** for late `COMPLETED` and **87 minor violations** for early completion under the run's criteria. |
| B8 · Compute time on the SIL host | 5.78 million cycles, including adapter time. Histogram upper bounds were p95 ≤ 1.58 ms and p99 ≤ 2.51 ms. The longest sample was about 1,260 ms. |

## 7. Research {#summary-research}

The research register records cases and seeds needed to reproduce issues (`PP-PR`), along with alternatives, criteria, and comparison results (`PP-TS`). [Research register](https://github.com/thongbuind/Path-planning-for-the-L2-lateral-feature/blob/main/research/register.md)

| Question | Result or design decision in use |
|---|---|
| LCC generator (`PP-TS-031`) | The SIL build uses `quintic_duration`. In the study's test set, the QP variants had 6–7 failed runs against 10 for the quintic baseline. In open-loop S14(e), QP at 150 iterations differed by up to 0.23 m from the 1,000-iteration reference. |
| Completion conditions (`PP-TS-032`, `PP-PR-073`) | The completion angle uses the direction of motion of the rear axle center. `COMPLETED` timing under lane model noise remains open. |
| Lead following after marking loss (`PP-TS-033`, `PP-PR-074`) | The 30 m limit accumulates across interrupted FOLLOW periods. F25(d) still has cases of late re-entry into FOLLOW with noisy LeadTarget data. |
