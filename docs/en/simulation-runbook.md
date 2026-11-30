# Simulation Runbook

| Item | Content |
|---|---|
| Document ID | `SIM-RB` |
| Version | 1.2 |
| Status | v1 |
| Author | thongbui |
| Reviewer | thongbui |
| Last updated | 2026-11-23 |

## 1. Purpose and scope {#rb-scope}

- **Purpose.** Install, run, and use the Path Planning simulator, evaluator, and Workbench, from a clean clone through the three main workflows.
- **Scope.** Installation and setup checks. Workflows H1 (assess planner quality), H2 (inspect the platform design), and H3 (investigate unexpected behavior). Also covers saving and restoring results, handover, adding a SUT, troubleshooting, and backlog.
- **Out of scope.** Tool credibility is covered in the [Simulation Handbook](simulation-handbook.md). Planner requirements and tests are covered in the Software Requirements Specification and Software Qualification Test Specification.

## 2. References {#rb-references}

| Document | Use |
|---|---|
| `README.md` | Starting point and source tree |
| [Simulation Handbook](simulation-handbook.md) | Models, assumptions, verification, validation, and platform requirements |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=en) | Scenarios, faults, pass criteria, and conclusions |
| `research/README.md` | Official runs, `PP-TS`, and `PP-PR` |
| `benchmark/README.md`, `benchmark/AUTHORING.md` | Authoring scenarios and faults |

## 3. Installation {#rb-install}

Requires Python 3 (tested with 3.13), CMake 3.20 or later, and a C11 compiler. Run on Linux or macOS without Docker. A machine with 8 GB RAM is sufficient. The longest runs use about 420 MB each.

```bash
git clone <repository-url> g1-path-planning
cd g1-path-planning
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt matplotlib
python -m eval.fetch_schemas
cmake -S planner -B build/planner -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE="$VIRTUAL_ENV/bin/python"
cmake --build build/planner
```

`eval.fetch_schemas` downloads the ASAM XSDs and verifies their SHA-256 checksums. These files are outside Git. The build produces `build/planner/libpp_lcc` and `build/planner/libpp_lkaelk` (`.dylib` on macOS, `.so` on Linux).

## 4. Verify the installation {#rb-check}

| Command | Expected result |
|---|---|
| `ctest --test-dir build/planner --output-on-failure` | 17/17 C tests pass |
| `python -m pytest -q` | All tests pass (about 2 minutes) |
| `python -m eval.conformance` | C1 and C2 pass. C3 supplies the Ready for integration flag |
| `python -m eval.golden record --jobs 2` followed by `python -m eval.golden check --jobs 2` | All runs match their checksums |
| `python -m eval.selfcheck --jobs 2` | Every bait planner is flagged against the intended requirement (`build/selfcheck/summary.md`) |

The golden baseline is specific to the host, planner libraries, Python version, and NumPy version used to record it. Run `record` first on a new host or with a new library. Compare `behavior_checksum` within a single operating system.

## 5. H1. Assess planner quality {#rb-h1}

About 15 minutes.

| Step | Action | Result |
|---|---|---|
| 1 | `python -m eval.run_full --suite smoke --jobs 2 --out build/benchmark/planner-smoke` (a few minutes) | `report.html`, `suite/report.md`, `suite/conclusion.json` |
| 2 | Open `build/benchmark/planner-smoke/report.html` | Conclusion per Software Qualification Test Specification Section 8.4, Ready for integration flag, and BLOCKER failures by requirement with case, profile, seed, and first failure time. Report information shows the simulator version and model validation status |
| 3 | Run `python3 -m workbench.server` and open `http://127.0.0.1:8793/` | Workbench |
| 4 | On Suite and regression, select the run. Under Investigate a failure, click Reopen for a failing case | A new run repeats the case from frozen inputs, compares `behavior_checksum` with the suite record, and reports whether it matches |
| 5 | Open the new run, go to Investigate, and click Replay from start | Scene, signals, and criteria share a timeline. Source labels distinguish simulator ground truth, planner inputs, each planner's outputs, and the stand-in arbitrator |
| 6 | Open Credibility | Golden set, evaluator self-check, and verification. See Simulation Handbook for model records |
| 7 | On Compare and campaign, go to Compare two runs, select the baseline and candidate suites, and click Compare | Shows each run's environment (libraries, calibration, commit, input set, and host), followed by new, resolved, and persistent failures and runs with changed behavior. Each row can be reopened in the candidate |

The latest official project run is available in `research/runs/`. Its `report.md` was used for review.

Use `smoke` to exercise the workflow, `regression` to check regressions, and `full` for the broadest case set. Use a new output directory for each run. The suite records MCAP for failed cases by default. Use `--mcap none` if scores and reports suffice.

To evaluate another planner, add `--planner <library-directory>`. Use a separate clone with `planner/calibration/calibration.yaml` matching the build under test. The evaluator reads `value` and `unit` for the parameters used in scoring.

## 6. H2. Inspect the platform design {#rb-h2}

| Step | Xem | Evidence |
|---|---|---|
| 1 | Class diagram in Simulation Handbook Section 7 | The shared execution core is separate from the path planner package |
| 2 | `tests/test_import_rules.py` | Tests enforce package boundaries |
| 3 | `python -m eval.selfcheck --jobs 2` | The evaluator must detect deliberately introduced faults before use |
| 4 | A bundle under `build/runs/<run_id>/` with `manifest.json`, `resolved-case.json`, and `SHA256SUMS` | Every result traces back to the code, libraries, and inputs |
| 5 | CI in the repository's Actions tab | Automated gate for every push |
| 6 | Simulation Handbook Section 18 and Add a new SUT in this document | The method can be reused for other functions |

## 7. H3. Investigate unexpected behavior {#rb-h3}

| Step | Action | Result |
|---|---|---|
| 1 | On New run, select a scenario, fault, and vehicle, then click Run planner | The run receives a `run_id` and enters the queue or starts running |
| 2 | Close the tab, reopen it later, and go to Runs | The run is still running or has completed |
| 3 | Open the completed run and click Replay | Replay reads the bundle without running the planner again |
| 4 | On Child runs and hypotheses, click Create child run and change one parameter | The new run has a `parent_run_id` |
| 5 | Identify incorrect behavior | Open a problem report per `research/README.md` and record the `run_id` |

### Campaign

Use a campaign to run a group of scenarios, faults, vehicles, and seeds, then compare the results with a rerun after changing the planner.

| Step | Action | Result |
|---|---|---|
| 1 | On Compare and campaign, go to Campaign, enter a name, and select scenarios, faults, vehicles, and seeds | The run count appears immediately (up to 40) |
| 2 | Click Create and run campaign | The run list is frozen. The same supervisor runs several cases concurrently and queues the rest |
| 3 | Close and reopen the tab | The campaign continues. The progress view updates every 2 seconds |
| 4 | Read Coverage for designed, scheduled, completed, and scoreable cases | Coverage of conditions that actually occurred has yet to be measured |
| 5 | Cancel the campaign if needed | Cancellation applies only to runs in this campaign |
| 6 | After changing and rebuilding the planner or calibration, click Rerun on current build | A new campaign uses the same frozen list |
| 7 | Click Compare with original campaign | The Compare tab pairs runs by configuration across both campaigns |

Campaign runs are pinned to prevent cleanup. Click Delete campaign when it is no longer needed.

Read Execution for run completion and Conclusion for criterion-level pass or fail. The failure timestamp identifies where to look. Establish the cause with a control run.

## 8. Official runs {#rb-official}

| Action | Command | Notes |
|---|---|---|
| Commit all changes |  | `--record` requires a clean working tree |
| Rebuild both libraries from that commit | `cmake --build build/planner` | The `pp_version` string includes the commit |
| Record the golden baseline | `python -m eval.golden record --jobs 2` | After every rebuild |
| Check the evaluator | `python -m eval.selfcheck --jobs 2` and `python -m eval.conformance` |  |
| Run regression | `python -m eval.run_full --suite regression --jobs 4 --record --artifact-dir "$SUITE_ARTIFACT_DIR"` | About 40 minutes and 420 MB per process |

Set `SUITE_ARTIFACT_DIR` to writable shared storage outside the repository. Use `build/run-artifacts/` for local trials. `research/runs/<run-id>/` holds `manifest.json`, `summary.json`, `report.md`, and `conclusion.json`. The manifest records the ZIP filename and SHA-256. The ZIP contains per-case results, B0, and the exact resolved case set that ran. Record the run ID in `research/runs/INDEX.md`. Cite only official runs in documentation and reports.

### Restore a suite

```bash
python -m eval.run_artifacts "research/runs/<run-id>" --artifact-dir "$SUITE_ARTIFACT_DIR"
```

The command verifies SHA-256, rebuilds both language dashboards, and places the suite under `build/benchmark/<run-id>/`. Open `report.html`, select the suite in Workbench, or pass `suite/` to `eval.compare`. See `web/README.md` to export a suite under `build/benchmark/` to the static site. The original run's MCAP files, figures, and diagnostic logs remain in its local run directory.

### Clean up local results

1. Stop any run that is writing results. Use `du -sh build/benchmark/* web/dist` to identify the largest directories.
2. Read `suite/summary.json` and the end of `run.log`. Keep any suite needed for comparison or handover. Verify artifact restoration for official suites you need to keep before cleaning the original run directory.
3. Keep `build/runs/` and `build/campaigns/` while using Workbench. Pinned runs are listed in `build/runs/.pinned.json`. Clean benchmark directories individually after inventorying them. Regenerate `web/dist/` with `node web/build-static.cjs`.

## 9. Two-library planner handover {#rb-handover}

The SUT for handover is the pair `libpp_lcc` and `libpp_lkaelk` built from the same commit.

```bash
cd build/planner
shasum -a 256 libpp_lcc.* libpp_lkaelk.* > SHA256SUMS      # macOS; Linux: sha256sum
```

| Check | How |
|---|---|
| Same commit | Both libraries' `pp_version` strings contain the same commit and calibration set ID |
| Same build as evaluated | SHA-256 matches `libraries[].sha256` in the latest official run's `manifest.json` |
| Linux build | CI builds the `.so` libraries and attaches them to the Tests workflow run as `planner-libraries`. Linux and macOS builds use different compilers and have different checksums |
| Load into the evaluator | `python -m eval.run_full --suite smoke --planner <thư mục có hai thư viện>` |

The Linux build has its own smoke and B0 results. The official regression results use the macOS build.

The test catalog accompanies the handover so other teams can create planner tests without the team's libraries.

```bash
python -m eval.catalog --suite regression --out build/catalog
```

| File | Content |
|---|---|
| `planner-test-catalog.md`, `.csv`, `.json` | One row per anchor. Given covers the description, host case, profile, and loop mode. When is shared. Then lists requirements in scoring scope. Open-loop Then lists criteria that can be evaluated along a prescribed vehicle trajectory. A requirements table lists their statements and severities |
| `benchmark/scenarios/`, `benchmark/faults/`, `benchmark/roads/` | OpenSCENARIO and OpenDRIVE for each ID. Generate self-contained cases with `eval.generate` |

## 10. Add a new SUT {#rb-new-sut}

A new SUT such as ACC or Lane Change Assist needs five items. Reuse the execution core, bundles, run lifecycle, server, `PP-TS` and `PP-PR` workflows, `tools/trace.py`, and the bait-planner method.

| Item | What to implement | Example |
|---|---|---|
| Interface | SUT C header, data types, and interface document | `interfaces/c/pp_planner.h`, `pp_types.h` |
| Adapter | Load the library via ctypes, verify `pp_version`, and wrap `init` and `step` | `adapters/sil/sil_planner.py` |
| Harness | Simulation loop with scheduler, channels, sensors, and stand-ins for the new SUT. Reuse `sim/runtime`, `sim/vehicle`, `sim/world`, and `sim/faults/channel.py` | `sim/harness.py` |
| Scenarios and faults | OpenSCENARIO, OpenDRIVE, faults, and suites | `benchmark/` |
| Criterion | SUT requirements in a separate Software Requirements Specification, criteria in `eval/`, and severity based on Type | `eval/metrics.py`, `eval/severity.py` |

Create bait planners specific to the SUT in `eval/bait/`, register new models in `eval/credibility.py` and Simulation Handbook Section 9, and configure a separate Workbench worker command. Decouple `sim/runtime/channel.py` from the `Received` type in `interfaces` before adding a second SUT.

## 11. Troubleshooting {#rb-trouble}

| Symptom | Common cause | Resolution |
|---|---|---|
| Missing XSD files or failing `openx` tests | `eval.fetch_schemas` has not run | `python -m eval.fetch_schemas` |
| Golden check reports an unusable baseline | Different host, library, or Python version from the recording environment | Run `python -m eval.golden record`, then `check` |
| Port 8793 is in use | Another Workbench instance is running | `python3 -m workbench.server --port <cổng>` |
| The run reports a bundle from a working tree with uncommitted changes | The run started before committing | The run is replayable, with incomplete commit provenance. Commit and rerun if evidence is needed |
| `--record` refuses to run | The working tree is dirty or the libraries were built from a commit other than HEAD | Commit, rebuild, and record a new golden baseline |
| Artifact restoration fails | Missing ZIP or SHA-256 mismatch | Check the ZIP filename in `manifest.json` and retrieve the matching archive |
| Suite runs out of RAM | Too many processes | `--jobs 2` |
| `behavior_checksum` differs between hosts | Different operating systems or compilers | Compare on the same host only |

## 12. Backlog {#rb-backlog}

| Item | Estimate (person-days, approximately ±50%) | Start when |
|---|---|---|
| Have `eval.suite` write a bundle for each run | 2 to 3 | Playback is needed for every suite case |
| Support campaigns of more than 40 runs and overnight queues | 2 to 3 | A workload exceeds one batch |
| Record faults actually injected in run results to measure campaign coverage of realized conditions | 2 to 3 | All five coverage levels are needed |
| Sweep K, steering ratio, and actuator latency over sourced ranges (PP-TS-023) | 3 to 5, plus runtime | A source provides ranges for vehicle characteristics |
| Replace the custom writer with the official MCAP library | 2 | Compression, chunking, or seeking is needed |
| Cross-check geometry with esmini | 5 to 10 | Evidence for the OpenDRIVE subset is needed |
| Real-time multiprocess mode (PP-PR-068) | 10 or more | Operating-system jitter needs verification |
| Decouple `Received` from `sim/runtime/channel.py` | 1 | Before the second SUT |
| Add a second SUT using the shared core | 10 to 15 | A second function needs verification |
| Support multiple users with access control, quotas, and backups | 10 or more | A second user needs access |
| Declare machine-readable model domains (SIM-REQ-122) | 3 to 4 | Out-of-domain run warnings are needed |
| Validate models against real vehicle data | Depends on data | Data becomes available (Simulation Handbook Section 15) |

## Revision history {#revision-history}

| Version | Date | Content |
|---|---|---|
| 1.1 | 2026-11-21 | Add suite result recording, restoration, and cleanup |
| 1.0 | 2026-11-19 | Initial issue covering installation and checks, three workflows, comparison and campaigns, official runs, handover, adding a SUT, troubleshooting, and backlog |
| 1.2 | 2026-11-23 | Section 9 adds the handover test catalog (`eval.catalog`) |
