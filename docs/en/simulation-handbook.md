# Simulation Handbook

| Item | Content |
|---|---|
| Document ID | `SIM-HB` |
| Version | 1.1 |
| Status | v1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-26 |

## 1. Purpose and scope {#hb-scope}

- **Purpose.** Document the credibility of the Path Planning simulator and evaluator, including capabilities, assumptions, verification, and outstanding validation. The structure follows UN R171 Annex 5 §4.1.
- **Intended use.** Detect requirement-level failures in either path planner, compare planner versions, and provide evidence of readiness for integration (B0).
- **Excluded uses.** Type approval, estimation of real-vehicle capability or ECU WCET, and conclusions for vehicles or conditions beyond the individual model domains in Section 9.
- **Scope.** Simulator (`sim/`), SIL adapter, evaluator (`eval/`), execution core (`execution/`), and Workbench. The SUT comprises `libpp_lcc` and `libpp_lkaelk` (PP-ADR-016).
- **Out of scope.** Planner requirements are in Software Requirements Specification. Test design is in Software Qualification Test Specification.
- **Contents.** Sections 3 through 9 describe the tools. Sections 10 through 16 assess credibility. Section 17 states the conclusion. Section 18 specifies tool requirements (`SIM-REQ`).

## 2. References {#hb-references}

| Document | Use |
|---|---|
| UN R171 (OJ L 2025/1899) §8.2.1, Annex 3 §4.2, and Annex 5. Text in `docs/reference/standards/un-r171-oj-l-2025-1899.txt` | Credibility assessment framework, including its five attributes, M&S management, verification, validation, and uncertainty |
| ISO 26262-8:2018 Section 11 | Tool confidence (TI, TD, and TCL). The project standards library does not hold an official copy. Section 11 uses the team's interpretation |
| ISO 21448:2022 | Limits on conclusions arising from unknown hazardous scenarios |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en) | Planner test configuration (Section 4), pass criteria (Section 8), and evaluator self-check (Section 12) |
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=en) | Planner requirements as the source of all criteria |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=en) | Sole interface observable to the evaluator |
| Roy, C. J. (2005), Review of code and solution verification procedures for computational simulation, Journal of Computational Physics 205(1), 131–156 | Code verification, calculation verification |
| ASAM OpenSCENARIO XML 1.3.1, OpenDRIVE 1.8.1 | Scenario and road formats |

## 3. M&S management {#hb-management}

| Item | Rule |
|---|---|
| Toolchain version | Simulator, evaluator, adapter, and execution core use the same Git commit. Each planner library has a `pp_version()` string (name, version, commit, and calibration set ID) and a SHA-256 checksum |
| Result provenance | Each result contains `manifest.json` with the command, commit, working-tree cleanliness, SHA-256 and `pp_version` of each library, SHA-256 of all benchmark and calibration files, seed, Python and NumPy versions, and `simulator` (Section 6) |
| Case and behavior identity | `case_hash` (ResolvedCase under `c14n/1`) and `behavior_checksum/2` (Section 6) |
| Review before using results | Official `--record` runs require a clean working tree and libraries built from that commit. Before establishing a baseline, run `eval.selfcheck` (bait planners), `eval.golden check`, `tools/trace.py`, and CI |
| Simulator or evaluator changes | For behavior changes, file a `PP-PR` problem report, record old and new checksums, and regenerate the golden baseline. For behavior-preserving changes, retain the same `behavior_checksum` |
| Historical results | Preserve in `research/runs/`. Compare `behavior_checksum` within the same version |

The platform design uses the following decisions.

| Decision | Rationale |
|---|---|
| CLI, web, and suite use the same execution function and result format | A single execution path, checked with `behavior_checksum` |
| Re-score through deterministic rerun and use MCAP for playback only | MCAP rounds to six digits. Traces for every suite run would occupy about 15 GB |
| Runs are independent of the browser tab and bundles are immutable | Closing the tab preserves the run and completed results remain intact |
| One local server and worker processes without a database | One user on an 8 GB machine |
| Keep the custom MCAP writer and omit esmini | Foxglove can read the writer's output. Replacing the writer and adopting esmini do not address the current test questions |
| Planner output has no debug channel | Black-box scoring uses the interface to explain behavior |
| Increase vehicle, sensor, and stand-in model detail as required by the test question | Visual fidelity alone does not establish credibility |

## 4. Experience and competence {#hb-competence}

| Role | Person | Notes |
|---|---|---|
| Build the tools | thongbui | One person |
| Validate and verify the tools | thongbui | Same person as the developer, with no independent reviewer |
| Use the tools to evaluate the planner | thongbui. The mentor reviews reports |  |

The following controls address the concentration of roles in one person.

- Bait planners contain ten deliberate faults (PM-01 through PM-10). The evaluator must detect them before results are used (Section 12).
- The 14-case golden set has fixed `behavior_checksum` values. Behavior-preserving changes must retain them.
- CI runs on a different host and operating system from the development environment.
- The mentor reviews the results and this handbook.

## 5. Input data provenance {#hb-inputs}

Section 9 documents each parameter source. The table summarizes sources by data type.

| Data | Source | Notes |
|---|---|---|
| Dimensions, mass, and turning radius for VP-1 through VP-4 | Published manufacturer specifications | VP-0 uses typical values. VP-5 is a boundary profile |
| Tire stiffness, moment of inertia, steering ratio, and actuator latency | team agreement | No real-vehicle data. Use the same values for all profiles |
| IMU noise | Bosch SMI230 (2018 product brief) | Raw sensor values provide an upper bound for the filtered signal |
| Noise in camera, ObjectList, speed, steering angle, and v_y | team agreement | Production camera measurements are unavailable (PP-ASM-020) |
| LKA and ELK scenario conditions | Euro NCAP LSS Test Protocol v4.3, EU 2021/646 Annex I Part 2, UN R79 Annex 8, UN R171 Annex 4 | Local copies under `docs/reference/standards/` |
| Stand-in ACC behavior | ISO 15622:2018 | Remaining values by team agreement |
| Planner calibration | `planner/calibration/calibration.yaml`, SHA-256 recorded in the manifest |  |
| Scenarios, roads, and faults | `benchmark/` (OpenSCENARIO 1.3.1, OpenDRIVE 1.8.1), SHA-256 recorded in the manifest |  |

Parameters based on team agreement include tire stiffness, I_z, steering ratio, actuator latency, EPS constants, camera view range from 0 to 80 m, and all stand-in parameters. Sweep multiple levels where possible (Q1 through Q4) and record them in Section 16.

## 6. Output data provenance {#hb-outputs}

Each case run produces a bundle under `build/runs/<run_id>/`.

| File | Content |
|---|---|
| `manifest.json` | Provenance (Section 3), `bundle` (`run_id`, `parent_run_id`, `case_hash`, `behavior_checksum`, schema version, `time_domains`, and `recipe`), and `simulator` (commit, checksum version, model list, and validation status) |
| `resolved-case.json` | The Scenario actually received by the simulator in `c14n/1`, with SHA-256 of every input file |
| `evaluation.json` | Criteria, performance targets, issues, and evaluator commit |
| `execution.json` | Status, failure class, `complete`, and missing required files |
| `trace.mcap` | Foxglove playback log rounded to six digits, for inspection only |
| `frames.ndjson.gz` | Live run frame stream for replay |
| `worker.log`, `SHA256SUMS` | Worker stdout and stderr. Checksums of all files are written last |

| Rule | Content |
|---|---|
| Ghi bundle | Write to a temporary directory and rename it after writing `SHA256SUMS`. Keep the result immutable |
| `case_hash` | SHA-256 of canonical Scenario under `c14n/1`, with sorted keys, floats serialized using `repr`, and NaN disallowed |
| `behavior_checksum/2` | Hash all RunLog data except computation time and inputs using IEEE-754 binary64 for floats. The same case, seed, libraries, commit, and host give the same checksum independent of process count, observers, and playback rate |
| Seed | `numpy.random.SeedSequence.spawn` gives each channel its own stream for deterministic reruns |
| Clock domains | Timestamps use the shared `sim` domain except planner `stamp_us` and `rx_us`, which use `adas`, and `lane_capture_us`, which uses `camera` (`manifest.bundle.time_domains`) |
| Official run | `--record` copies the manifest and results into `research/runs/<run-id>/` and adds an entry to `research/runs/INDEX.md` |

## 7. Toolchain {#hb-toolchain}

| Layer | Package | Role |
|---|---|---|
| Shared execution core | `execution/` | Worker processes, timeout, cancellation, bundles, and `c14n`. Standard-library imports only |
| Server | `workbench/` | Local API on `127.0.0.1`, independent of SUT code |
| Simulator | `sim/` | 1 ms scheduler, ECU clocks, channels, vehicle model, sensors, stand-ins, and faults |
| Adapter SIL | `adapters/sil/` | Load the two C libraries via ctypes using layouts from `interfaces/c/pp_planner.h` |
| Evaluator | `eval/` | Criteria, conclusions, reports, bait planners, golden checks, and studies |
| Scenario | `benchmark/` | OpenSCENARIO, OpenDRIVE, faults, and suites |
| User interface | `web/simulation/` | Static UI sends HTTP requests without code imports |

`tests/test_import_rules.py` enforces import rules.

| Component | SUT or stand-in |
|---|---|
| LCC planner, LKA/ELK planner | Actual SUT C libraries |
| Arbitrator | Test-side stand-in (PP-ASM-022) |
| ADAS Functions (LKA, ELK, and lead-vehicle following) and driver | Stand-in |
| Lateral Controller, EPS, ACC | Stand-in |
| Vehicle, sensors, channels, and clocks | Model |

Each run executes deterministically in a single process with a 1 ms step. Closed loop sends the path through the controller and EPS to the vehicle model. Open loop follows a prescribed ego trajectory. Multiprocess real-time operation is pending. Development uses macOS arm64, Python 3.13, and NumPy 2.x. CI uses Ubuntu.

A run resolves the case (`resolve`), simulates it (`simulate`), evaluates it (`evaluate`), and writes a bundle (`write`).

## 8. Capability matrix {#hb-capability}

| Item | Supported capabilities |
|---|---|
| Scenario | 28 families: S1, S1b, S2, S3, S3b, S4, S4b, S5, S6, S6b, S7, S8, S8b, S8c, S9 through S17, and S19 through S23. Each defines anchors, ranges, and variants |
| Fault | 24 faults, F01 through F08 and F10 through F25 (lane model, IMU, channels, clocks, ego-motion, LeadTarget, and others). Faults can be combined and triggered by planner events |
| Vehicle profile | 6 profiles, VP-0 through VP-5 |
| Road | OpenDRIVE 1.8.1 subset covering curves, variable lane widths, solid, dashed and double markings, road edges, and barriers |
| Scenario | OpenSCENARIO 1.3.1 subset with one ego vehicle and `pp:*` project extensions |
| Loop mode | Closed loop and open loop |
| Workbench | Run one case, reopen a suite case, replay, and create child runs. Compare two suites or campaigns. One supervisor handles campaigns of up to 40 runs (Section 18, SIM-REQ-091 through 096) |
| Traffic | Scripted vehicles operate independently of the ego vehicle |
| Environment | Road friction μ, ObjectList noise, camera latency, crosswind, and road bank |
| Evaluator | Software Requirements Specification criteria, performance targets, B0 checks, and bait-planner self-checks |

The following capabilities are outside the tool's current scope.

| Unsupported capability | Limit on conclusions |
|---|---|
| Traffic vehicles responding to ego | Bidirectional traffic interactions are outside the evidence |
| Multi-ego OpenSCENARIO, complex conditions, and intersections | Only cases expressed in the supported subset are covered |
| Multiprocess real-time operation | Operating-system jitter is outside the verification scope |
| Load transfer, suspension, rough surfaces, and hard braking | Validity is limited to the low a_y regime of LCC, LKA, and ELK (Section 9.1) |
| Re-scoring from MCAP | Re-score using a deterministic rerun |
| Campaign | Up to 40 runs, via Workbench only. Coverage omits realized conditions because run results do not record which faults actually injected |
| Bit-identical behavior across operating systems | Compare `behavior_checksum` on the same host only |

## 9. Per-model assumptions, limits, and sources of uncertainty {#hb-models}

Each model documents the six items in `SIM-REQ-120`. Manifests and reports include validation status for all nine models (`SIM-REQ-121`).

### 9.1 Vehicle model {#hb-model-vehicle}

| Item | Content |
|---|---|
| Purpose | Generate closed-loop vehicle motion as ground truth for DLC, a_y, and center offset |
| Assumption | Dynamic bicycle model with states x, y, ψ, v_y, and r. Linear tires F = C·α with each axle limited to μ·F_z. RK4 with 1 ms step. l_f = l_r = half the wheelbase. Blend toward kinematics below 3 m/s. Longitudinal speed is an input |
| Parameter source | Published specifications for VP-1 through VP-4. C_f = 100,000 and C_r = 140,000 N/rad at 2000 kg, I_z = 0.83·m·l_f·l_r, steering ratio 15, and actuation delay 50 ms by team agreement (Software Qualification Test Specification Section 4.4) |
| Domain of use | Low a_y for LCC, LKA, and ELK up to roughly aysmax, speed from 3 m/s to 130 km/h, and μ from 0.5 to 1.0. Load transfer, suspension, rough surfaces, hard braking, and strong tire saturation are outside the model domain |
| Verification | `test_steady_state_yaw_rate` checks r = v·δ / (L + K·v²) at relative error 1e-3. See RK4 convergence in Section 13 and parameter sensitivity in Section 14 |
| Validation | Validation pending real-vehicle data |

### 9.2 Stand-in Lateral Controller and EPS {#hb-model-controller}

| Item | Content |
|---|---|
| Purpose | Convert a path to a steering angle in closed loop using the same settings for all planner versions |
| Assumption | 100 Hz controller with δ = L·κ + K·v²·κ + k_y·e_y + k_ψ·e_ψ and a 0.5 s look-ahead point. EPS tracks the requested angle with a pure `actuator_delay`, first-order lag τ = 0.1 s, and rate and angle limits. If a path is older than 75 ms or invalid, hold the last command and release steering authority within 1 s. The stand-in takes an angle command. Production L2 EPS uses torque |
| Parameter source | Team agreement. K comes from the vehicle model. Tune k_y and k_ψ once and then freeze them |
| Domain of use | Valid paths at the specified rate. Driver torque below `torque_override` or scripted by the case |
| Verification | `tests/sim/stand_ins/test_lateral_controller.py` (12 tests). S1a measured vehicle center offset of 0.009 m |
| Validation | Specification-based stand-in. Validation awaits a production component for comparison |

### 9.3 Stand-in ACC {#hb-model-acc}

| Item | Content |
|---|---|
| Purpose | Supply LongitudinalPlan and longitudinal speed to the LCC planner and close the longitudinal loop |
| Assumption | Modes are OFF, CRUISE, FOLLOW, and CURVE_LIMIT. The acceleration command is the minimum from three control laws. Cap effective set speed by visibility (Software Qualification Test Specification Section 4.7). Acceleration spans −3.0 to +1.5 m/s² and jerk is ≤ 2.5 m/s³. AEB is outside the model. Actuation uses 0.1 s delay and first-order lag with τ = 0.3 s |
| Parameter source | Structure and 1.8 s following headway from ISO 15622:2018 Sections 6.1 and 6.2. Visibility-based speed matches UN R157 reference points. Gains and limits by team agreement |
| Domain of use | Drive along the scenario road with same-direction targets |
| Verification | `tests/sim/stand_ins/test_acc.py` (18 test) |
| Validation | Specification-based stand-in. Validation awaits a production component for comparison |

### 9.4 Stand-in driver and ADAS Functions {#hb-model-adas}

| Item | Content |
|---|---|
| Purpose | Produce lane drift, FunctionRequests (LCC, LKA, and ELK), and LeadTarget for planner evaluation |
| Assumption | The stand-in driver applies a drift trajectory and then releases control input. LKA and ELK stand-ins evaluate DLC, TLC, intent, and hazard. Mode B uses ideal signals and Mode A uses received messages. The lead-vehicle following stand-in publishes LeadTarget from ground truth. Cases that need no stand-in use scripted requests |
| Parameter source | Euro NCAP LSS 7.2.2 through 7.2.5, EU 2021/646 Annex I Part 2 5.3.3.1, and ADAS Function Specification. Remaining values by team agreement |
| Domain of use | Cases specified in Software Qualification Test Specification Section 5. The model covers those cases, with production lane-departure detection outside its domain |
| Verification | `tests/sim/stand_ins/test_adas_function.py`, `test_driver.py`, `test_hwa_view_gate.py`, `tests/sim/test_adas_harness.py` |
| Validation | Specification-based stand-in. Validation awaits a production component for comparison |

### 9.5 Stand-in arbitrator {#hb-model-arbitrator}

| Item | Content |
|---|---|
| Purpose | Select the LCC or LKA/ELK path for closed-loop operation |
| Assumption | Select LKA/ELK when `active_function` is other than NONE and `Trajectory.header.valid = true`. Otherwise select LCC (PP-ASM-022). Switching has zero modeled latency |
| Parameter source | Team assumption. Confirmation of the company's production arbitration rule is pending |
| Domain of use | Path-switching conclusions apply only to the assumed rule |
| Verification | `test_arbitrator_picks_lka_elk_only_while_it_drives_with_a_valid_trajectory` and `test_arbitrator_reports_none_when_lcc_is_not_driving` (`tests/sim/test_follow_mechanisms.py`), and case S5 a |
| Validation | Validation awaits confirmation of the production selection rule |

### 9.6 Camera and lane model {#hb-model-camera}

| Item | Content |
|---|---|
| Purpose | Generate the lane model received by the planner, including faults |
| Assumption | Transform visible lane geometry into `base_link` and fit a cubic to each marking and road edge. Nominal view is 0 to 80 m per marking. Capture-to-publication delay is 100 ms. Report σ_c0 = 0.03 m and σ_c1 = 0.002 (F01 a). Report absent markings as LOST. All scenarios have a noiseless baseline |
| Parameter source | Team agreement pending production camera measurements (PP-ASM-020). Starting at 0 m is optimistic because the hood obscures the near road. The 100 ms delay is below the 120 ms worst case in PP-ASM-001. Sweep other levels in Q1 |
| Domain of use | OpenDRIVE road subset (Section 8). Image-dependent effects such as glare, faded markings, and visual recognition errors are outside the model |
| Verification | `tests/sim/test_sensors.py`, `tests/sim/test_road.py`, and `tests/sim/test_lane_widening.py`. F01 through F06 exercise the evaluator |
| Validation | Validation awaits production camera logs with ground truth |

### 9.7 Object sensor and traffic {#hb-model-objects}

| Item | Content |
|---|---|
| Purpose | Generate ObjectList and LeadTarget for S7, S8, S22, S23, and other traffic cases |
| Assumption | Transform scripted objects into `base_link`. Detection range is 150 m ahead and 80 m behind. Add noise in x, y, vx, vy, and dimensions. Drop 2% of frames and produce ghosts at 0.05 per second. Rain multiplies σ by 1.5. Traffic vehicles follow the scenario independently |
| Parameter source | Team agreement. S7 and S8 targets synchronized per Euro NCAP LSS 7.2.4.3 and 7.2.4.4 |
| Domain of use | Scripted vehicles on the same road, without bidirectional interaction |
| Verification | `tests/sim/test_traffic.py`, `tests/sim/test_follow_mechanisms.py` |
| Validation | Validation awaits production sensor logs |

### 9.8 ECU clocks, channels, and timing faults {#hb-model-timing}

| Item | Content |
|---|---|
| Purpose | Present vehicle-like latency, jitter, packet loss, and clock offset in planner timestamps |
| Assumption | The scheduler uses a 1 ms step and fixed ordering. Channels add delay, uniform jitter, and loss probability. Receivers retain the latest message and check counter, CRC, and qualifier. The virtual CAN bus follows the DBC. ECU clocks have up to ±100 ppm drift, ±10 ms initial offset, and gPTP-like synchronization every 125 ms with ±50 µs error |
| Parameter source | Team agreement (Software Qualification Test Specification Sections 4.2 and 4.3) |
| Domain of use | **Nominal cases use ideal clocks and unquantized CAN** (`realism` off). Clock drift, synchronization loss, and CAN quantization are limited to F14, F15 through F19, and cases enabling `pp:can_bus` or `pp:realism` |
| Verification | `tests/sim/test_runtime.py`, `test_faults.py`, and `test_fault_mechanisms.py`, plus F10 through F19 |
| Validation | Validation awaits real-vehicle timing logs |

### 9.9 Fault injector {#hb-model-faults}

| Item | Content |
|---|---|
| Purpose | Inject lane model, IMU, channel, clock, ego-motion, and LeadTarget faults at scenario times or planner events |
| Assumption | The test side defines fault shapes and selects levels from datasheets or sweeps. Event triggers include `lka_active`, `elk_active`, and `lcc_follow` |
| Parameter source | Bosch SMI230 for IMU noise. Remaining values by team agreement |
| Domain of use | Catalogued faults F01 through F25. Unknown faults are outside coverage |
| Verification | `fault_hits` counts actual injections per run. If a fault does not inject, dependent criteria are `not_judged` (SIM-REQ-062). Covered by `test_fault_never_injected_is_not_judged_as_passed` |
| Validation | Physical-model validation does not apply. Verify with `fault_hits` and `not_judged` |

## 10. Criticality assessment {#hb-criticality}

UN R171 Annex 5 §3.5.5 evaluates the consequences of a decision based on incorrect results and the influence of simulation results on the decision. Use the consequence severity levels in Software Qualification Test Specification Section 8.4.

| Component | Influence on planner conclusion | Consequence of error | Level |
|---|---|---|---|
| Evaluator (criteria and conclusions) | Significant because it determines pass or fail | BLOCKER (Safety): Significant | Full |
| Vehicle model, Lateral Controller, and EPS | Significant in closed loop | Significant for Safety requirements | Verification complete. Validation pending |
| Stand-in arbitrator | Significant in closed loop | Significant for LCC, LKA, and ELK transitions | Verified against PP-ASM-022. Production rule unconfirmed |
| Camera and lane-model faults | Moderate | Significant for ELK and LKA cases | Partial verification and sensitivity analysis |
| ECU clocks, channels, and timing faults | Moderate | Significant for timing-fault cases | Partial |
| Object sensor and traffic | Moderate cho S7, S8 | Moderate | Partial |
| Fault injector | Significant because an injection failure can produce a false pass | Significant | Full (`fault_hits`, `NEVER_S`) |
| Supervisor, bundle, provenance | Minor for behavior, significant for traceability | Moderate | Lifecycle and checksum tests |
| MCAP writer | Negligible because it serves inspection only | Minor | Round-trip test (`tests/sim/test_mcap.py`) |
| UI workbench | Negligible because it does not determine the verdict (SIM-REQ-080) | Minor | Full assessment unnecessary |

## 11. Tool confidence {#hb-tool-confidence}

ISO 26262-8:2018 Section 11 defines tool impact and tool error detection. TI1 means the tool cannot allow an error into the product, while TI2 means it can. TD1 denotes high confidence in detection, while TD3 denotes low confidence. Without the official standard to verify the TCL table, the assessment below uses the team's interpretation.

| Tool | TI | Rationale | Tool error detection measures | TD | TCL |
|---|---|---|---|---|---|
| Evaluator | TI2 | A tool error could pass an incorrect planner | PM-01 through PM-10 bait planners and boundary cases with hand-calculated values | TD2 because the checks cover only ten deliberate fault types | TCL2 |
| Simulator (vehicle and sensor models) | TI2 | A model error could mask a planner fault | Analytical cases and sanity checks. Production data is unavailable | TD3 | TCL3. Qualification is outstanding, so conclusions apply only within the scope tested |
| Fault injector | TI2 | An injection failure could produce a false pass | `fault_hits`, actual injection time, and `not_judged` issue | TD1 | TCL1 |
| Supervisor, bundle, provenance | TI2 | Incorrect library provenance links evidence to the wrong build | SHA-256, deterministic rerun checksum, and `SHA256SUMS` | TD1 | TCL1 |
| `tools/trace.py` | TI2 | Missing traceability can make an untested requirement appear tested | Orphan warnings and review | TD2 | TCL2 |
| UI workbench | TI1 | Outside verdict calculation | — | — | TCL1 |

The qualification method for TCL2 and TCL3 is software tool validation using bait planners (Section 12) and analytical cases (Sections 12 and 13).

## 12. Code verification {#hb-code-verification}

Sections 13 and 14 already cover solver convergence and parameter sensitivity under the same framework. The table lists the remaining checks at commit `36c5c25` and later.

| Item (Annex 5 §3.6.2) | Evidence | Result |
|---|---|---|
| Unit tests for the simulator, evaluator, execution core, and Workbench | `python -m pytest` | 548 tests in 53 files passed, including from a clean clone |
| Planner unit tests | `ctest --test-dir build/planner` | 17/17 passed |
| Analytical case | `test_steady_state_yaw_rate` checks r = v·δ / (L + K·v²) and a_y = v·r | Agreement within relative error 1e-3 for r and 2e-3 for a_y |
| Solver convergence | Section 13 | Order 4.0 for yaw rate and a_y |
| Package boundaries | `tests/test_import_rules.py` | Passed |
| Evaluator detects deliberate faults | `eval.selfcheck --jobs 2` on 19 November 2026 | All 10 bait planners flagged against the correct requirement and severity. PM-00 (reference) failed PP-SWR-006, 039, 080, and 090, and passed all requirements associated with the ten deliberate faults |
| Planner conformance | `eval.conformance` | C1 and C2 passed and Ready for integration. `C1.layout` cannot be checked from the library file |
| Determinism | `eval.golden check` with `--jobs 1`, 2, and 4 | 14 cases and 41 results, with matching checksums for all trajectories |
| Sanity check (§3.6.2 c) | Steady-state a_y ≈ v·r in `test_steady_state_yaw_rate`. Actual DLC is calculated from road geometry | Partial. Some quantities lack independent cross-checks |
| Parameter sweep for instability regions (§3.6.2 b) | Q1 through Q4 sweep camera latency, yaw-rate latency, FunctionRequests latency, and view range. Section 14 sweeps vehicle parameters by ±20% | Partial. Vehicle model parameters have yet to be swept for instability |

## 13. Calculation verification {#hb-calculation}

Run `python3 -m eval.verify_sim calculation` at commit `36c5c25` with planner libraries built from `e3158a5` and seed 1. Reference solutions use a finer step of 1/16 ms for the standalone vehicle model and 0.25 ms for closed loop.

**Standalone vehicle model (RK4, three open-loop inputs).** Steering angle is held constant within each millisecond as in the simulator's 1 ms step, so differences isolate solver error.

| Input | Position [m] | Heading [rad] | Yaw rate [rad/s] | a_y [m/s²] | Observed order for yaw rate and a_y |
|---|---|---|---|---|---|
| Steady-state cornering, 8 s | 2.1e-11 | 5.4e-13 | 3.0e-13 | 1.5e-11 | 4.0 |
| Steering step of 0.02 rad, 6 s | 1.7e-12 | 8.0e-14 | 5.1e-13 | 1.9e-11 | 4.0 |
| 0.4 Hz sinusoidal steering, 10 s | 3.8e-12 | 7.9e-14 | 3.5e-13 | 2.0e-11 | 4.0 |

At 1 ms, position and heading differences are at 64-bit floating-point rounding levels (at most 2.5e-11 m at all steps for position), so their convergence order is unobservable. Yaw rate and a_y show order 4.0. Halving the step reduces error by a factor of 16, consistent with RK4.

**Closed loop (both planners), with steps of 1, 0.5, and 0.25 ms.** Sensor and component phases are drawn on the same 1 ms grid at every step size so events coincide. Only the number of physics substeps changes.

| Case (tracked criterion) | Distance from 0.25 ms reference at 1 ms [mm] | Distance from reference at 0.5 ms [mm] | Criterion at 1, 0.5, and 0.25 ms [m] | Estimated 1 ms error [mm] |
|---|---|---|---|---|
| S1a (PP-SWR-051, DLC) | 0.105 | 0.035 | 0.78916; 0.78914; 0.78913 | 0.14 |
| S1c (PP-SWR-051, DLC) | 0.767 | 0.256 | 0.74791; 0.74791; 0.74791 | 1.0 |
| S5a (PP-SWR-086, DTLE) | 1.05 | 0.35 | 0.04391; 0.04454; 0.04486 | 1.4 |

- All in-scope requirements passed for all three cases at all three step sizes, giving the same conclusion.
- The 1 ms distance is exactly three times the 0.5 ms distance, indicating first-order closed-loop error, below the fourth order of standalone RK4. The cause remains unisolated. Holding steering constant during a step is a candidate explanation.
- First-order extrapolation estimates the 1 ms error as 4/3 of the measured distance, below 1.5 mm and below 1% of criterion margin.
- Coverage is three cases and one seed. Sensor and planner periods are fixed by design, so their sampling errors are outside this measurement.

## 14. Sensitivity {#hb-sensitivity}

Run `python3 -m eval.verify_sim sensitivity` at commit `36c5c25` with libraries from `e3158a5` and seed 1. Scale each vehicle model parameter by 0.8 and 1.2 over three cases, for 24 runs. The planner still receives nominal VehicleConfig. Primary metrics are minimum DLC (PP-SWR-051) for S1a and S1c, and minimum DTLE (PP-SWR-086) for S5a. Nominal values are 0.78916 m, 0.74791 m, and 0.04391 m.

| Parameter | Ca | Δ primary metric at ×0.8 [mm] | Δ primary metric at ×1.2 [mm] | Maximum trajectory deviation [m] |
|---|---|---|---|---|
| Front tire stiffness C_f | S1a | −2.5 | +1.0 | 0.008 |
| Front tire stiffness C_f | S1c | −9.3 | +4.9 | 0.028 |
| Front tire stiffness C_f | S5a | −0.5 | −0.9 | 0.145 |
| Rear tire stiffness C_r | S1a | −3.7 | +2.1 | 0.003 |
| Rear tire stiffness C_r | S1c | −14.1 | +9.1 | 0.028 |
| Rear tire stiffness C_r | S5a | −4.7 | −0.5 | 0.107 |
| Moment of inertia I_z | S1a | +0.5 | −0.5 | 0.002 |
| Moment of inertia I_z | S1c | +0.2 | −0.4 | 0.012 |
| Moment of inertia I_z | S5a | +2.4 | −3.5 | 0.009 |
| Actual EPS latency | S1a | +0.2 | −0.2 | 0.001 |
| Actual EPS latency | S1c | +0.1 | 0.0 | 0.005 |
| Actual EPS latency | S5a | +1.1 | −1.2 | 0.008 |

- Conclusions stayed the same. Every in-scope requirement that passed nominally passed in all 24 runs.
- Tire stiffness has the largest effect. The primary metric changes by up to 14 mm and the S5a ELK trajectory deviates by up to 0.145 m. I_z and actual EPS latency change the primary metric by at most 3.5 mm.
- Results cover three cases at one seed, with large margins (DLC 0.75 m versus 0, DTLE 0.044 m versus −0.3 m). Sensitivity near the thresholds remains unknown. The ±20% levels are unsourced (PP-TS-023). Independent front and rear stiffness changes alter understeer coefficient K.

## 15. Validation {#hb-validation}

The project has no real-vehicle data. Validation is pending for the models in Section 9. Agreement between simulators alone cannot establish agreement with a real vehicle.

Future validation requires the following data.

| Data | Validation use |
|---|---|
| Target-vehicle steady-state circle and steering step response | Vehicle model (tire stiffness, I_z, and K) |
| Camera logs with ground truth | Lane-model error versus distance, view range, and latency |
| EPS demand and response logs | Delay, rate limit, and time constant |
| ECU clock and channel latency logs | Timing model |
| System arbitration rule | Stand-in arbitrator |

Define validation measures of performance (MoP) and correlation thresholds per Annex 5 §3.6.5.2 and §3.6.5.5 once data are available.

## 16. Uncertainty {#hb-uncertainty}

| Source | Type | Current handling | Notes |
|---|---|---|---|
| Sensor noise, jitter, packet loss, and startup phase | Aleatory | Seeded, with multiple seeds for noisy matrix cells (Software Qualification Test Specification Section 5.2) | Stochastic modeling preserves deterministic reruns (`SeedSequence.spawn`) |
| Unsourced parameters | Epistemic | Sweep multiple levels when possible (Q1 through Q4) and assess sensitivity in Section 14 | Tire stiffness, I_z, and EPS latency were swept only by ±20% in three cases |
| Model structure (bicycle, linear tires, and stand-ins) | Epistemic | None | See assumptions and domains in Section 9 |
| Common steering characteristics across vehicle profiles | Epistemic | None | Flexibility evidence covers one set of steering characteristics. Sweeps over sourced K, steering ratio, and actuator latency ranges are pending (PP-TS-023) |
| Ideal clocks in nominal cases | Epistemic | Only F14 and `realism` cases use clock drift | Timing conclusions apply only to fault cases |
| System arbitration rule | Epistemic | One fixed rule | Path-switching conclusions apply only to the assumed rule |
| Discretization error | Numerical | Measured in Section 13 |  |
| Differences across operating systems | Numerical | Compare `behavior_checksum` on the same host only | CI compares two runs within the same job only |

## 17. Credibility conclusion {#hb-conclusion}

Assess the five attributes from Annex 5 §1.1.

| Attribute | Conclusion | Evidence |
|---|---|---|
| Capability | Supported within Section 8 scope | Capability matrix, 28 scenario families, 24 faults, and 6 profiles |
| Accuracy | Pending assessment | No real-vehicle data (Section 15) |
| Correctness | Partial | Verification in Sections 12 through 14 and bait planners. Simulator remains unqualified under ISO 26262-8 (TCL3) |
| Usability | Supported | Runbook, `PP-TS` and `PP-PR` workflows, CI, and golden set |
| Fit for purpose | Supported by rationale | A Fail conclusion is meaningful within the model domain. A Pass applies only to the conditions tested and does not establish safety |

## 18. Platform requirements {#hb-requirements}

These requirements apply to the test platform. Appendix A lists the tool designer's selected parameter values.

| ID | Requirement | Verification | Status | Evidence |
|---|---|---|---|---|
| SIM-REQ-001 | The platform shall run every ResolvedCase through the same execution function for CLI, web, and suite requests | Test that checksums match across the three entry points on the golden set | Pass | `eval.golden check` on 19 November 2026. 14 cases, 41 results from runner, suite, and live. All routes match the runner checksum |
| SIM-REQ-002 | The platform shall assign a previously unused `run_id` to each execution | Test | Pass | `test_run_ids_are_unique` |
| SIM-REQ-003 | When an observer disconnects, the platform shall continue the run to a terminal state | Test | Pass | `test_observer_leaving_does_not_stop_the_run`, `test_run_survives_a_closed_tab_and_reconnect_resumes` |
| SIM-REQ-004 | On a cancel request, the platform shall stop only the run with the specified `run_id` | Test | Pass | `test_cancel_stops_only_that_run` |
| SIM-REQ-005 | On cancel, the platform shall move the run to CANCELLED within T_cancel + 1 s | Test | Pass | `test_cancel_kills_a_worker_that_ignores_sigterm`. Measured on 18 November 2026, reached CANCELLED in 0.11 s |
| SIM-REQ-006 | If the worker exits with a nonzero status or is killed by a signal, the platform shall record FAILED with one failure class: `SUT_EXECUTION`, `SIM_ERROR`, `EVAL_ERROR`, or `INFRA` | Test | Pass | `test_failures_are_classified`, `test_external_kill_is_infra`, `test_planner_crash_is_sut_execution` |
| SIM-REQ-007 | If a run exceeds T_timeout, the platform shall stop the worker and record TIMED_OUT | Test | Pass | `test_timeout`, `test_paused_time_is_not_counted_against_the_timeout` |
| SIM-REQ-008 | The platform shall record all worker stderr and out-of-protocol stdout in the run's `worker.log` | Test | Pass | `test_worker_log_keeps_stderr_and_stray_stdout` |
| SIM-REQ-009 | While N_max runs are RUNNING or PAUSED, the platform shall keep new runs QUEUED | Test | Pass | `test_queue_respects_max_running` |
| SIM-REQ-010 | When an observer reconnects with `from = s`, the platform shall send every event with `seq` greater than s | Test | Pass | `test_reconnect_resumes_after_the_last_seq` |
| SIM-REQ-011 | On a repeated creation request with the same `Idempotency-Key`, the platform shall return the existing `run_id` | Test | Pass | `test_idempotency_key_returns_the_same_run`, `test_idempotency_key` |
| SIM-REQ-012 | If the worker no longer exists, the platform shall update run state within T_state | Test | Pass | `test_external_kill_is_infra`. Measured on 18 November 2026, state updated in 0.11 s |
| SIM-REQ-020 | For every terminal run state, the platform shall leave a bundle conforming to bundle schema v1 | Test | Pass | `test_completed_run_leaves_a_complete_verified_bundle`, `test_complete_bundle_from_the_live_worker` |
| SIM-REQ-021 | The platform shall write the bundle into a temporary directory and rename it to the final name only after writing `SHA256SUMS` | Test | Pass | Temporary-directory write in `execution/bundle.py`. `test_recovery_finalizes_only_own_stale_folders` |
| SIM-REQ-022 | If a run is incomplete, `execution.json` shall contain `complete = false`, the reason, and the required files still missing | Test | Pass | `test_planner_crash_is_sut_execution` verifies `complete` is false and written files are retained |
| SIM-REQ-023 | The manifest shall record `run_id`, `parent_run_id`, `case_hash`, `behavior_checksum`, SHA-256 and version string for each SUT library, commit and working-tree status, Python and NumPy versions, and schema versions | Inspection, Test | Pass | `test_complete_bundle_from_the_live_worker` |
| SIM-REQ-024 | The platform shall not modify any file in a bundle after its final rename | Test | Pass | `execution.bundle.verify` after each run. `test_completed_run_leaves_a_complete_verified_bundle` |
| SIM-REQ-025 | The platform shall compute `case_hash` from the ResolvedCase canonicalized under `c14n/1` | Test | Pass | `test_c14n_is_independent_of_key_order_and_keeps_float_bits`, `test_case_hash_ignores_name_and_notes_only` |
| SIM-REQ-026 | The evaluator shall not score rounded display values | Inspection | Pass | Inspection confirms the evaluator reads RunLog in memory without reading MCAP back (`eval/metrics.py`) |
| SIM-REQ-027 | The evaluator shall not substitute zero or a valid value for a missing value | Test | Partial | Inspection confirms a criterion has `applicable = false` when its measurement is missing. A dedicated input-loss test is pending |
| SIM-REQ-028 | Every timestamp in a bundle shall identify its clock domain (`sim`, `camera`, or `adas`) | Inspection, Test | Pass | `manifest.bundle.time_domains`. `test_complete_bundle_from_the_live_worker` checks that every listed field is present in `trace.mcap` |
| SIM-REQ-029 | If a rerun from `recipe` produces a different `case_hash`, the platform shall stop and report that the case changed | Test | Pass | `test_rerun_reproduces_the_checksum_and_stops_on_a_changed_case` |
| SIM-REQ-040 | Two runs on the same host with the same ResolvedCase, seed, SHA-256 of all SUT libraries, and simulator commit shall yield the same `behavior_checksum` | Test on the golden set | Pass | `eval.golden check` matches the baseline recorded on 18 November 2026 on the same host and with the same libraries |
| SIM-REQ-041 | `behavior_checksum` shall be independent of parallel process count and process creation method | Test with `--jobs 1` and `--jobs 4` | Pass | `eval.golden check` with `--jobs 1`, `--jobs 2`, and `--jobs 4` matches the same baseline |
| SIM-REQ-042 | Observer presence shall not affect `behavior_checksum` | Test | Pass | The live route with an observer and runner route without one match checksums on the golden set |
| SIM-REQ-043 | Playback rate and pausing shall not affect `behavior_checksum` | Test at 0.5× and maximum speed, with pause and resume | Pass | Measured on 17 November 2026. Live runs at maximum, 2×, and 4× with pausing and speed changes match checksums. Golden uses maximum speed for the live route |
| SIM-REQ-044 | The observer shall not run between the two clock reads used to time SUT computation | Inspection | Pass | Inspection of `sim/harness.py` shows the observer is called after the cycle is logged, outside the planner timing interval |
| SIM-REQ-045 | Stochastic models shall draw random values from streams derived independently from the run seed | Inspection, Test | Pass | `test_seeds_are_reproducible` |
| SIM-REQ-060 | The evaluator shall score using only SUT interface outputs, computation time, and simulator ground truth | Inspection | Pass | `test_python_import_rules` verifies that `eval` does not import `planner` |
| SIM-REQ-061 | If the test side fails to meet a case precondition, the evaluator shall report `not_judged` for the affected criterion | Test | Pass | `test_case_issues_execution_and_not_judged` |
| SIM-REQ-062 | If a configured fault is not injected during a run, the evaluator shall report `not_judged` for dependent criteria | Test | Pass | `test_fault_never_injected_is_not_judged_as_passed` |
| SIM-REQ-063 | The evaluator shall exclude runs classified as `SIM_ERROR`, `EVAL_ERROR`, or `INFRA` from the pass rate | Test | Partial | Evaluator errors and planner execution errors are excluded from the pass rate (`test_case_issues_execution_and_not_judged`). Workbench `SIM_ERROR` and `INFRA` runs lack `evaluation.json`. A dedicated suite pass-rate test is pending |
| SIM-REQ-064 | The platform shall use benchmark results only after self-check detects all bait planners per Software Qualification Test Specification Section 12 | Test | Pass | `eval.selfcheck` on 19 November 2026 flagged all 10 bait planners against the correct requirement and severity. See `test_suite_matches_the_table_of_section_12` and `test_conformance_baits_are_detected` |
| SIM-REQ-065 | When a time-based criterion fails, the evaluator shall record `first_fail_s` | Test | Partial | The criterion records `first_fail_s` (`test_conclusion.py`). Manual verification on 18 November 2026 found that seeking to the first failure differed by at most half a planner cycle. An automated seek test is pending |
| SIM-REQ-080 | Workbench shall display the evaluation from the bundle without computing a verdict | Inspection | Pass | Inspected on 18 November 2026 and checked in the browser on 19 November 2026. The conclusion and evaluator information come from the bundle's `evaluation.json` |
| SIM-REQ-081 | When the user opens a recorded run for inspection, Workbench shall not execute the SUT | Test | Partial | Measurement on 18 November 2026 found playback created no worker. An automated test is pending |
| SIM-REQ-082 | When the user reopens a case to rerun it, Workbench shall show whether the new `behavior_checksum` matches the original | Demonstration | Pass | `test_rerun_with_the_same_behaviour_matches`, `test_rerun_with_another_behaviour_is_reported` |
| SIM-REQ-083 | Workbench shall label the source of each scene and chart value as truth or perception | Inspection | Pass | Inspected on 18 November 2026 and rechecked on 19 November 2026 in the Investigate view during playback |
| SIM-REQ-084 | Workbench shall not plot a missing value as zero | Inspection | Pass | Inspection on 18 November 2026 |
| SIM-REQ-085 | Workbench shall display execution state and evaluation conclusion in separate locations | Inspection | Pass | Inspected on 18 November 2026 and rechecked on 19 November 2026. The run list has separate Execution and Conclusion columns |
| SIM-REQ-086 | Workbench shall calculate displayed clearance using the lane width at the vehicle position | Test | Pass | `test_clearance_follows_a_lane_that_widens` |
| SIM-REQ-087 | Workbench shall not display a steering contribution ratio without a physical quantity defining it | Inspection | Pass | `test_steering_share_is_never_invented` |
| SIM-REQ-088 | Workbench shall place the lane-model overlay using vehicle pose at the camera frame's global sample time | Test | Pass | `test_lane_model_is_placed_at_the_global_capture_time` |
| SIM-REQ-089 | Workbench shall display the identity of every SUT library in a run or suite | Test | Partial | Measurement on 18 November 2026 confirmed both libraries are displayed. An automated test is pending |
| SIM-REQ-090 | When a SUT has multiple components, Workbench shall display each component's status outputs | Inspection | Pass | Inspected on 18 November 2026 and rechecked on 19 November 2026. Investigate shows each planner's outputs and the stand-in arbitrator |
| SIM-REQ-091 | When comparing two suite runs or campaigns, Workbench shall list all environment differences (SUT libraries, calibration, commit, inputs, operating system, Python, and NumPy) before the comparison results | Test, Inspection | Pass | `test_the_environments_are_listed_before_the_result`. Browser check on 19 November 2026 found the two environment panels before the summary |
| SIM-REQ-092 | Workbench shall pair by case and seed for suites or by configuration for campaigns. Classify each requirement in a matched pair as newly failing, resolved, or still failing. Report one-sided runs and differing `case_hash` values separately and exclude them from comparison | Test | Pass | `test_a_suite_comparison_classifies_every_requirement`, `test_two_campaigns_compare_by_configuration`, `test_kinds_are_not_mixed` |
| SIM-REQ-093 | When the user creates a campaign, Workbench shall freeze its run list, submit every run to the same supervisor, limit concurrency to N_max, and report each run's execution state | Test | Pass | `test_a_campaign_runs_through_the_one_supervisor_and_reports_each_run`, `test_a_matrix_expands_to_its_product_and_is_bounded`, `test_a_bad_campaign_is_refused` |
| SIM-REQ-094 | When the user cancels a campaign, Workbench shall cancel all unfinished runs in that campaign and leave other runs running | Test | Pass | `test_cancelling_a_campaign_leaves_other_runs_alone` |
| SIM-REQ-095 | For each campaign, Workbench shall report designed, scheduled, completed, and scoreable run counts and indicate that realized conditions are unmeasured | Test | Pass | `test_a_campaign_runs_through_the_one_supervisor_and_reports_each_run`. `condition_observed` is `null` |
| SIM-REQ-096 | Workbench shall protect campaign runs from retention cleanup until the campaign is deleted and prevent deleting a campaign with active or queued runs | Test | Pass | `test_repeat_makes_a_new_campaign_with_the_same_list_and_delete_unpins`, `test_delete_is_refused_while_a_run_is_active` |
| SIM-REQ-100 | The platform shall install and run on Linux and macOS without Docker using the README and runbook commands | Demonstration | Partial | A clean macOS clone on 19 November 2026 completed all Simulation Runbook commands (build, ctest, B0, golden, pytest, and smoke). Linux verification awaits CI |
| SIM-REQ-101 | Each push to `main` shall run the planner build, pytest, import rules, and B0 conformance in CI | Inspection | Partial | `.github/workflows/tests.yml` defines the build, C tests, pytest including import rules, B0, and golden. GitHub execution is pending |
| SIM-REQ-102 | The platform shall remove the oldest unpinned run when `build/runs` exceeds N_keep runs or S_max | Test | Pass | `test_retention_keeps_newest_and_pinned` |
| SIM-REQ-103 | The platform shall preserve pinned runs | Test | Pass | `test_retention_keeps_newest_and_pinned` |
| SIM-REQ-104 | The platform shall not write run data into any directory published by `web/build-static.cjs` | Inspection | Pass | `test_static_build_copies_only_the_placeholder`. Run data reside in `build/runs` |
| SIM-REQ-105 | The server shall listen only on `127.0.0.1` and reject state-changing requests with an unrecognized Origin | Inspection, Test | Pass | `test_foreign_origin_is_refused`. Inspection confirms binding only to `127.0.0.1` |
| SIM-REQ-106 | The published site shall not include internal planner code | Test | Pass | `test_placeholder_has_no_internal_codes`, `test_workbench_screens_do_not_show_internal_codes` |
| SIM-REQ-120 | Each simulator model shall have a Simulation Handbook entry documenting purpose, assumptions, parameter sources, domain of use, completed verification, and validation status | Inspection | Pass | Section 9 covers nine models. See `test_handbook_has_an_entry_for_every_model` |
| SIM-REQ-121 | Every report with a SUT conclusion shall include the simulator version and validation status of the models used | Inspection | Pass | `eval/credibility.py`; `test_every_conclusion_names_the_simulator` |
| SIM-REQ-122 | If a run uses parameters outside a model's declared domain, the evaluation shall flag a warning | Test | Pending | Priority P2. Machine-readable domains are pending |
| SIM-REQ-140 | The `execution/` core shall not import `interfaces`, `planner`, `adapters`, `sim`, `eval`, `benchmark`, or `workbench` | Test import rules | Pass | `test_python_import_rules` |
| SIM-REQ-141 | The Workbench server shall not import packages specific to any SUT | Test import rules | Pass | `test_python_import_rules` |
| SIM-REQ-142 | Adding a new SUT shall require no changes to `execution/` or `workbench/` | Analysis | Pass | Analysis in Simulation Runbook Section 10 lists the five additions. `test_python_import_rules` prevents `execution/` and `workbench/` from importing SUT packages |

## Appendix A. Tool parameters {#hb-appendix}

| Parameter | Meaning | Initial value | Range | Source |
|---|---|---|---|---|
| N_max | Maximum concurrent runs | 2 | 1–4 | Team agreement. Cap based on Software Qualification Test Specification Section 4.1 (8 GB, up to 4 processes) |
| T_timeout | Maximum run wall-clock time, excluding time in PAUSED | 6 × simulation duration + 30 s. Default 1800 s | — | team agreement |
| T_cancel | Grace period for worker exit after SIGTERM before SIGKILL | 2 s | 1–10 s | team agreement |
| T_state | Maximum time for run state to reflect worker exit | 5 s | 1–10 s | team agreement |
| N_keep | Unpinned runs retained in `build/runs` | 50 | ≥ 10 | team agreement |
| S_max | Maximum size of `build/runs` | 2 GB | ≥ 0.5 GB | team agreement |

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 1.0 | 2026-11-19 | Initial issue follows UN R171 Annex 5 §4.1. Covers nine models and validation status, criticality, tool confidence, verification, sensitivity, and 64 platform requirements including Workbench comparisons and campaigns |
| 1.1 | 2026-11-26 | Section 9.3 adds visibility-based speed limiting to the stand-in ACC (PP-TS-034) |
