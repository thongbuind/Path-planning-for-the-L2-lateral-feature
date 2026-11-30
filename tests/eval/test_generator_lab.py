"""Active generator registry, draft bench and calibration overrides."""

import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from eval import sweep

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "research" / "generator"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_registry_matches_the_two_dashboard_candidates():
    from research.generator.dashboard import build
    entries = yaml.safe_load((LAB / "registry.yaml").read_text(encoding="utf-8"))["generators"]
    assert set(entries) == set(build.CANDIDATES)
    for name, entry in entries.items():
        assert entry["cmake"] == {"PP_T7": name}


def test_quick_bench_refuses_test_seeds_and_lines():
    quick = load(LAB / "bench" / "quick.py", "quick_bench")
    suite = sweep.load_suite("PP-T7")
    chosen = quick.runs_for("quick", suite)
    assert len(chosen) == 11 and {seed for _, seed in chosen} <= {1, 2}
    assert len(quick.runs_for("tuning", suite)) == 28
    quick.QUICK = ((["S1", "f"], (3,)),)
    with pytest.raises(SystemExit):
        quick.runs_for("quick", suite)
    assert quick.label_of("x", {}, False) == "x" and quick.label_of("x", {"a": 1.0}, True).startswith("x-tm-")


def test_sweep_writes_lab_calibration_values(tmp_path):
    name = "qp_jerk_admm_mlp_warmstart"
    cal_set = sweep.CalSet(name, {"qp_iters": 30}, (("PP_T7", name),))
    args = sweep._lab_calibration(cal_set, {"qp_iters": 30}, tmp_path)
    assert args == [f"-DPP_T7_QP_CALIBRATION={tmp_path / 'qp.yaml'}"]
    assert yaml.safe_load((tmp_path / "qp.yaml").read_text())["calibration"]["qp_iters"]["value"] == 30
    assert sweep._lab_calibration(cal_set, {}, tmp_path) == []
    with pytest.raises(KeyError):
        sweep._lab_calibration(cal_set, {"qp_other": 1.0}, tmp_path)
    with pytest.raises(KeyError):
        sweep._lab_calibration(sweep.CalSet("b", {"x": 1.0}), {"x": 1.0}, tmp_path)


def test_regression_validates_concrete_manifest_and_run_keys(tmp_path):
    load(LAB / "bench" / "quick.py", "quick_bench")
    regression = load(LAB / "bench" / "regression.py", "regression")
    name = "quintic_duration"
    expected = {("case_1", 2): ("VP-0", "closed")}
    manifest = {"target": "regression", "generation": {"sha256": "sha"},
                "libraries": [{"family": "lcc", "build": {"t7": name}}], "summary": {"executed": 1}}
    regression.dump(tmp_path / "manifest.json", manifest)
    regression.dump(tmp_path / "conformance.json", {"levels": {"C1": "pass"}, "blocked": False, "integrable": True})
    row = {"case": "case_1", "seed": 2, "profile": "VP-0", "loop": "closed", "case_hash": "expected",
           "failed": [], "scope": [], "result": {"scored": True, "issues": [], "targets": []}}
    results = tmp_path / "results.jsonl"
    results.write_text(json.dumps(row) + "\n", encoding="utf-8")
    _, records = regression.records_at(tmp_path, expected, "sha", name)
    assert records[("case_1", 2)][1]["status"] == "passed"
    with pytest.raises(ValueError, match="different concrete manifest"):
        regression.records_at(tmp_path, expected, "other", name)
    with pytest.raises(ValueError, match="profile or loop mismatch"):
        regression.records_at(tmp_path, {("case_1", 2): ("VP-1", "open")}, "sha", name)
    with pytest.raises(ValueError, match="unexpected or duplicate"):
        regression.records_at(tmp_path, {("case_1", 3): ("VP-0", "closed")}, "sha", name)
    results.write_text((json.dumps(row) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="unexpected or duplicate"):
        regression.records_at(tmp_path, expected, "sha", name)
