import json
import math
import sys
from dataclasses import dataclass

import pytest

from eval import conclusion, metrics


def _run(criteria=(), issues=(), scope=None, **extra):
    result = {"criteria": [{"id": i, "metric": "m", "value": v, "limit": "<= 1", "passed": False,
                            "applicable": True, "first_fail_s": t} for i, v, t in criteria],
              "issues": list(issues), "case_failures": [x["text"] for x in issues]}
    return {"case": "S1a", "profile": "VP-0", "seed": 1, "result": result, "scope": scope,
            "mcap": "x.mcap", "rerun": "cmd", **extra}


def test_levels_give_the_three_conclusions():
    passed = conclusion.conclude([_run()])
    assert passed["verdict"] == conclusion.NO_BLOCKER and passed["verdict_passed"] is True
    c = conclusion.conclude([_run([("PP-SWR-100", 0.1, 3.2)])])
    assert c["verdict"] == conclusion.BLOCKED
    row = c["failures"][0]
    assert (row["requirement"], row["safety_goals"], row["first_fail_s"], row["mcap"]) == \
        ("PP-SWR-100", ["SG-04"], 3.2, "x.mcap")


def test_minor_only_is_no_blocker():
    from eval import severity
    functional = next(i for i, t in severity.requirement_types().items() if t == "Functional")
    c = conclusion.conclude([_run([(functional, 1.0, None)])])
    assert c["verdict"] == conclusion.NO_BLOCKER and c["counts"]["MINOR"] == 1


def test_only_failures_in_scope_count():
    c = conclusion.conclude([_run([("PP-SWR-100", 0.1, 1.0)], scope=["PP-SWR-001"])])
    assert c["verdict"] == conclusion.NO_BLOCKER
    assert [f["requirement"] for f in c["out_of_scope"]] == ["PP-SWR-100"]


def test_case_issues_execution_and_not_judged():
    issues = [{"kind": "requirement", "requirement": "PP-SWR-030", "text": "LKA: thiếu path", "first_fail_s": None},
              {"kind": "not_judged", "requirement": None, "text": "LKA: thiếu REQUEST", "first_fail_s": None}]
    c = conclusion.conclude([_run(issues=issues), {"case": "S2a", "seed": 1, "execution": "Lỗi thực thi: signal 11"},
                             {"case": "S3a", "seed": 1, "error": "KeyError"}])
    assert c["verdict"] == conclusion.BLOCKED
    assert {f["requirement"] for f in c["failures"]} == {"PP-SWR-030", "execution"}
    assert len(c["not_judged"]) == 2
    text = "\n".join(conclusion.markdown(c, "lib"))
    assert text.startswith("# Kết luận: Không đạt\n") and "## Trượt BLOCKER" in text and "## Ca không được chấm" in text


@pytest.mark.parametrize(("records", "planned", "errors", "missing"), [
    ([{"case": "S2a", "seed": 1, "error": "UnknownCalibration"}], 1, 1, 0),
    ([_run(), {"case": "S2a", "seed": 1, "error": "UnknownCalibration"}], 2, 1, 0),
    ([_run()], 2, 0, 1),
    ([], 0, 0, 0),
])
def test_incomplete_suite_does_not_pass(records, planned, errors, missing):
    c = conclusion.conclude(records, planned_runs=planned)
    assert (c["verdict"], c["errors"], c["missing_runs"]) == (conclusion.INCONCLUSIVE, errors, missing)
    assert c["counts"] == {"BLOCKER": 0, "MAJOR": 0, "MINOR": 0}


@pytest.mark.parametrize(("args", "worker_results", "errors", "missing", "exit_code"), [
    ([], [{"case": "S1a", "seed": 1, "error": "UnknownCalibration"}] * 2, 2, 0, 1),
    (["--max-runs", "1"], [_run(failed=[], failed_out_of_scope=[])], 0, 1, 0),
    ([], [_run(failed=[], failed_out_of_scope=[])], 0, 1, 1),
])
def test_suite_writes_inconclusive_verdict(tmp_path, monkeypatch, args, worker_results, errors, missing, exit_code):
    from eval import presentation, suite

    out = tmp_path / "suite"
    runs = [{"case": "S1a", "seed": seed} for seed in (1, 2)]
    source = {"suite": "regression", "runs": runs, "inputs": {}, "definition": {}}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(source), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["suite", str(manifest), "--out", str(out), "--skip-b0", *args])
    monkeypatch.setattr(suite, "verify_manifest", lambda _: (source, {"S1a": {}}))
    monkeypatch.setattr(suite.planner_choice, "from_args", lambda _: None)
    monkeypatch.setattr(suite.provenance, "make", lambda *_: {})
    version = "pp_lcc 1.0.0 commit e8867b3 calibration 8f2aa8b2cc99"
    monkeypatch.setattr(suite.provenance, "library_infos",
                        lambda *a, **kw: [{"family": "lcc", "pp_version": version, "sha256": "a" * 64}])
    calibration_reads = []

    def resolve(version):
        calibration_reads.append(version)
        return {"free_space_min": 0.1}

    def isolated(tasks, jobs):
        assert calibration_reads == [version]
        for task in tasks:
            assert task[-1] == suite.ScoringCalibration(version, {"free_space_min": 0.1}, None)
        return iter(worker_results)

    monkeypatch.setattr(suite.calibration, "for_version", resolve)
    monkeypatch.setattr(suite, "results", isolated)
    monkeypatch.setattr(presentation, "suite_sections", lambda *a: [])

    if exit_code:
        with pytest.raises(SystemExit) as ex:
            suite.main()
        assert ex.value.code == exit_code
    else:
        suite.main()
    recorded = json.loads((out / "conclusion.json").read_text())
    summary = json.loads((out / "summary.json").read_text())
    assert recorded["errors"] == summary["errors"] == errors
    assert recorded["missing_runs"] == missing
    assert summary["partial"] is bool(missing)
    assert recorded["verdict"] == summary["verdict"] == conclusion.INCONCLUSIVE
    assert recorded["verdict_passed"] is False
    assert (out / "report.md").read_text().startswith(f"# Kết luận: {conclusion.INCONCLUSIVE}\n")


def test_b0_blocks_and_sets_the_integrable_flag():
    b0 = {"checks": [{"id": "C2.counter", "status": "fail", "level": "C2", "title": "t", "detail": "d"}],
          "blocked": True, "integrable": False}
    c = conclusion.conclude([], b0)
    assert c["verdict"] == conclusion.BLOCKED and c["integrable"] is False and c["b0_blocked"]
    ok = conclusion.conclude([], {"checks": [], "blocked": False, "integrable": True})
    assert ok["integrable"] is True and ok["verdict"] == conclusion.NO_BLOCKER


def test_nan_in_an_output_is_an_execution_fault():
    @dataclass
    class Point:
        x: float

    @dataclass
    class Cycle:
        t0_us: int
        trajectory: object
        path_status: object = None
        lateral_limits: object = None

    assert metrics.execution_fault([Cycle(25_000, (Point(1.0),))]) is None
    t, field = metrics.execution_fault([Cycle(25_000, (Point(1.0),)), Cycle(50_000, (Point(math.nan),))])
    assert (round(t, 6), field) == (0.05, "trajectory[0].x")


def test_nonfinite_matches_reference_walk():
    from dataclasses import dataclass, field
    import numpy as np
    from eval import metrics

    def reference(value, path):
        if isinstance(value, float):
            return None if np.isfinite(value) else path
        if hasattr(value, "__dataclass_fields__"):
            for name in value.__dataclass_fields__:
                found = reference(getattr(value, name), f"{path}.{name}")
                if found:
                    return found
        elif isinstance(value, (list, tuple)):
            for i, item in enumerate(value):
                found = reference(item, f"{path}[{i}]")
                if found:
                    return found
        return None

    @dataclass
    class Empty:
        pass

    @dataclass
    class Point:
        x: float
        tags: tuple = ()

    @dataclass
    class Msg:
        points: list = field(default_factory=list)
        e: Empty = field(default_factory=Empty)
        n: int = 3
        a: object = None

    bad = [float("nan"), float("inf"), -float("inf"), np.float64("nan"), np.float64(np.inf)]
    good = [0.0, -0.0, 1e308, np.float64(2.5), np.float32(np.nan), 7, "nan"]
    for value in bad + good:
        for msg in (value, Msg([Point(1.0), Point(value)]), Msg(a=(Point(0.0, (1.0, value)),)), [Empty(), value]):
            assert metrics._nonfinite(msg, "m") == reference(msg, "m")


def test_failures_carry_the_over_sight_label():
    from eval import conclusion
    run = {"case": "c", "profile": "VP-0", "seed": 1,
           "result": {"info": {"over_sight_share": 0.5},
                      "criteria": [{"id": "PP-SWR-051", "applicable": True, "passed": False, "value": -0.1,
                                    "limit": ">= 0", "metric": "DLC"}]}}
    c = conclusion.conclude([run])
    assert c["over_sight_runs"] == 1 and c["failures"][0]["over_sight_share"] == 0.5
    assert any("quá tốc độ theo tầm nhìn" in line for line in conclusion.markdown(c, simulator="s"))
