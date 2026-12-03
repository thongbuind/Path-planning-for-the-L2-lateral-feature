"""Active generator registry, draft bench and calibration overrides."""

import importlib.util
import json
import socket
import sys
from pathlib import Path

import pytest
import yaml

from eval import sweep

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "research" / "generator"


sys.path.insert(0, str(LAB / "bench"))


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


# --- Tests dưới đây dùng dữ liệu giả, không build và không chạy simulation. ---

CANDIDATES = ("quintic_duration", "qp_jerk_admm_mlp_warmstart")


@pytest.fixture
def regression():
    load(LAB / "bench" / "quick.py", "quick_bench")
    return load(LAB / "bench" / "regression.py", "regression")


def sig(kinds=("straight",), kappa=(0.0,), length=(500.0,), v=20.0, lane=3.5, profile="VP-0"):
    return {"kinds": list(kinds), "kappa": list(kappa), "length": list(length), "v": v, "lane": lane,
            "profile": profile, "offset": 0.0, "heading": 0.0, "traffic": []}


CURVE = dict(kinds=("straight", "arc", "straight"), kappa=(0.0, 0.004, 0.0), length=(100.0, 300.0, 900.0))


def fake_provenance(tmp_path, weights_bytes=b"weights", declared=None):
    import overlap
    weights = tmp_path / "weights.h"
    weights.write_bytes(weights_bytes)
    record = {"format": overlap.FORMAT, "weights_sha256": declared or overlap.sha256_file(weights),
              "manifest_sha256": "m", "scenarios": [
                  {"id": "t", "split": "train", "signature": sig(**CURVE, v=30.0)},
                  {"id": "o", "split": "ood", "signature": sig(kinds=("straight", "arc"), kappa=(0.0, 0.01),
                                                                length=(50.0, 400.0))}]}
    path = tmp_path / "training_provenance.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return path, weights


def test_overlap_levels_and_labels(tmp_path):
    import overlap
    path, weights = fake_provenance(tmp_path)
    data, why = overlap.load_provenance(path, weights)
    assert why is None
    trained = overlap.trained_signatures(data)
    assert len(trained) == 1  # Tập ngoài miền không tính là đã huấn luyện.
    assert overlap.level(sig(**CURVE, v=30.0), trained) == "exact"
    assert overlap.level(sig(**CURVE, v=30.0, lane=3.55), trained) == "anchor"
    assert overlap.level(sig(**CURVE, v=15.0), trained) == "geometry"
    assert overlap.level(sig(kinds=("straight", "arc", "straight"), kappa=(0.0, 0.02, 0.0),
                             length=(100.0, 300.0, 900.0)), trained) == "none"
    assert overlap.level(sig(), [sig()]) == "exact"
    assert overlap.level(sig(v=10.0), [sig()]) == "geometry_straight"
    runs = [{"case": "a", "seed": 1}, {"case": "b", "seed": 1}, {"case": "c", "seed": 1}]
    signatures = {"a": sig(**CURVE, v=15.0), "b": sig(kappa=(0.0,), kinds=("arc",), length=(200.0,)), "c": None}
    labels = overlap.label_runs({}, runs, data, None, signatures)
    assert [labels[("a", 1)]["label"], labels[("b", 1)]["label"], labels[("c", 1)]["label"]] == [
        "seen", "unseen", "unknown"]
    assert labels[("c", 1)]["why"]


def test_provenance_for_other_weights_makes_every_pair_unknown(tmp_path):
    import overlap
    path, weights = fake_provenance(tmp_path, declared="0" * 64)
    data, why = overlap.load_provenance(path, weights)
    assert data is None and "weights" in why
    labels = overlap.label_runs({}, [{"case": "a", "seed": 1}], data, why, {"a": sig()})
    assert labels[("a", 1)]["label"] == "unknown" and labels[("a", 1)]["label"] != "unseen"
    assert overlap.summary(labels)["labels"] == {"unseen": 0, "seen": 0, "unknown": 1}
    assert overlap.load_provenance(tmp_path / "missing.json", weights)[0] is None


def test_exclusion_rule_matches_curved_geometry_at_another_speed():
    import overlap
    plan = [sig(**CURVE, v=25.0)]
    assert overlap.excluded(sig(**CURVE, v=31.0), plan)
    assert not overlap.excluded(sig(kinds=("straight", "arc", "straight"), kappa=(0.0, 0.01, 0.0),
                                    length=(100.0, 300.0, 900.0), v=25.0), plan)
    assert not overlap.excluded(sig(v=31.0), [sig(v=25.0)])  # Đường thẳng: cần cùng tốc độ và làn.
    assert overlap.excluded(sig(v=25.2), [sig(v=25.0)])


def test_preflight_refusals_are_listed_before_any_build(regression, monkeypatch, tmp_path):
    monkeypatch.setattr(regression, "free_gib", lambda path: 0.5)
    monkeypatch.setattr(regression, "forkserver_problem", lambda: "sandbox blocks the forkserver")
    monkeypatch.setattr(regression, "git_problems", lambda: ["working tree has uncommitted changes"])
    monkeypatch.setattr(regression.overlap, "WEIGHTS", tmp_path / "absent.h")
    monkeypatch.setattr(regression, "cmake_of", lambda name: {"PP_T7": name, "PP_T7_TELEMETRY": "ON"})
    problems, warnings = regression.preflight(True, tmp_path)
    text = "\n".join(problems)
    for expected in ("GiB free", "forkserver", "uncommitted", "absent.h", "telemetry"):
        assert expected in text
    assert warnings and "unknown" in warnings[0]


def test_preflight_accepts_a_clean_environment(regression, monkeypatch, tmp_path):
    monkeypatch.setattr(regression, "free_gib", lambda path: 50.0)
    monkeypatch.setattr(regression, "forkserver_problem", lambda: None)
    problems, _ = regression.preflight(False, None)
    assert problems == []


def test_forkserver_probe_reports_a_blocked_socket(regression, monkeypatch):
    monkeypatch.delenv("PP_START_METHOD", raising=False)

    def blocked(*args, **kwargs):
        raise PermissionError(1, "Operation not permitted")

    monkeypatch.setattr(socket, "socket", blocked)
    assert "forkserver" in regression.forkserver_problem()
    monkeypatch.setenv("PP_START_METHOD", "spawn")
    assert regression.forkserver_problem() is None


def suite_folder(tmp_path, regression, **summary):
    name = "quintic_duration"
    manifest = {"target": "regression", "generation": {"sha256": "sha"},
                "libraries": [{"family": "lcc", "build": {"t7": name}}],
                "summary": {"executed": 1, **summary}}
    regression.dump(tmp_path / "manifest.json", manifest)
    regression.dump(tmp_path / "conformance.json", {"levels": {"C1": "pass"}, "blocked": False, "integrable": True})
    row = {"case": "case_1", "seed": 2, "profile": "VP-0", "loop": "closed", "case_hash": "h", "failed": [],
           "scope": [], "result": {"scored": True, "issues": [], "targets": []}}
    (tmp_path / "results.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    return name, {("case_1", 2): ("VP-0", "closed")}


def test_incomplete_or_mismatched_results_never_pass(regression, tmp_path):
    name, expected = suite_folder(tmp_path, regression, partial=True)
    with pytest.raises(ValueError, match="partial"):
        regression.records_at(tmp_path, expected, "sha", name)
    name, expected = suite_folder(tmp_path, regression, executed=0)
    with pytest.raises(ValueError, match="did not execute all"):
        regression.records_at(tmp_path, expected, "sha", name)
    name, expected = suite_folder(tmp_path, regression, executed=2)
    with pytest.raises(ValueError, match="missing 1 runs"):
        regression.records_at(tmp_path, {**expected, ("case_1", 3): ("VP-0", "closed")}, "sha", name)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    manifest["libraries"][0]["build"]["t7_telemetry"] = "1"
    regression.dump(tmp_path / "manifest.json", manifest)
    with pytest.raises(ValueError, match="does not identify"):
        regression.records_at(tmp_path, expected, "sha", name)


def test_lane_end_system_result_is_shown_but_not_a_planner_failure(regression):
    row = {"case": "S42a", "seed": 1, "profile": "VP-0", "loop": "closed", "failed": [], "scope": ["PP-SWR-051"],
           "result": {"scored": True, "issues": [], "targets": [], "info": {},
                      "system": [{"requirement": "ADAS-LE-003", "text": "x", "first_fail_s": 4.0}]}}
    record = regression.compact(row)
    assert record["status"] == "passed" and record["requirements"] == [] and record["system"] == ["ADAS-LE-003"]
    assert regression.compact({**row, "result": {**row["result"], "system": None}})["system"] == []


def candidate_ctx(**changes):
    ctx = {"run_id": "r", "generation_sha256": "g", "selected": 1, "planned": 1, "inputs_sha256": "i",
           "code_sha256": "c", "commit": "abc", "official": False, "official_eligible": True, "jobs": 1,
           "timing": {}}
    return {**ctx, **changes}


@pytest.fixture
def finished(regression, tmp_path, monkeypatch):
    """Thư mục của một ứng viên đã xong, với B0 và thư viện giả."""
    name, expected = "quintic_duration", {("case_1", 2): ("VP-0", "closed")}
    suite_dir = tmp_path / name / "suite"
    suite_dir.mkdir(parents=True)
    suite_folder(suite_dir, regression)
    manifest = json.loads((suite_dir / "manifest.json").read_text())
    manifest["generation"]["sha256"] = "g"
    regression.dump(suite_dir / "manifest.json", manifest)
    build = tmp_path / name / "build"
    build.mkdir()
    regression.lib_file(build).write_bytes(b"library")
    report = {"libraries": [{"family": "lcc", "pp_version": "pp_lcc 0.3.0"}]}
    done = regression.done_record(name, tmp_path, candidate_ctx(), report, regression.provenance.sha256(regression.lib_file(build)))
    regression.dump(tmp_path / name / "done.json", done)
    monkeypatch.setattr(regression.conformance, "run",
                        lambda planner: {"levels": {"C1": "pass"}, "blocked": False, "integrable": True})
    return name, expected, tmp_path


def test_resume_reuses_a_finished_candidate_only_when_everything_matches(regression, finished):
    name, expected, folder = finished
    assert regression.reusable(name, folder, candidate_ctx(), expected)[0]
    for change in ({"generation_sha256": "other"}, {"inputs_sha256": "other"}, {"code_sha256": "other"},
                   {"commit": "other"}, {"selected": 2}, {"run_id": "other"}):
        ok, why = regression.reusable(name, folder, candidate_ctx(**change), expected)
        assert not ok, change


def test_resume_refuses_changed_library_results_b0_and_unfinished(regression, finished, monkeypatch):
    name, expected, folder = finished
    assert not regression.reusable("qp_jerk_admm_mlp_warmstart", folder, candidate_ctx(), expected)[0]
    monkeypatch.setattr(regression.conformance, "run",
                        lambda planner: {"levels": {"C1": "fail"}, "blocked": True, "integrable": False})
    assert regression.reusable(name, folder, candidate_ctx(), expected) == (False, "B0 differs")
    monkeypatch.undo()
    regression.lib_file(folder / name / "build").write_bytes(b"rebuilt differently")
    assert regression.reusable(name, folder, candidate_ctx(), expected) == (False, "library missing or changed")


def test_resume_of_an_official_run_needs_an_official_eligible_candidate(regression, finished):
    name, expected, folder = finished
    assert regression.reusable(name, folder, candidate_ctx(official=True), expected)[0]
    done = json.loads((folder / name / "done.json").read_text())
    regression.dump(folder / name / "done.json", {**done, "official_eligible": False})
    ok, why = regression.reusable(name, folder, candidate_ctx(official=True), expected)
    assert not ok and "official" in why
    assert regression.reusable(name, folder, candidate_ctx(official=False), expected)[0]


def fake_data(regression, pairs=2, planned=2, official=False, labels=("unseen", "seen"), system=()):
    def result(status, rids=()):
        return {"status": status, "requirements": list(rids), "metrics": {"PP-SWR-016": 1.5}, "system": list(system),
                "lcc_driving_cycles": 10}
    return {"format": 2, "suite": "regression", "run_id": "r", "official": official, "generation_sha256": "g",
            "planned_pairs": planned, "metrics": regression.TARGETS, "fallback_telemetry": False,
            "training_overlap": {"available": True, "reason": None, "weights_sha256": "w" * 64,
                                 "trained_scenarios": 120},
            "timing": {"comparable": False, "reasons": ["probe differs 1.40x between the two runs"],
                       "probe_median_ms": {n: 8.0 for n in CANDIDATES}},
            "resumed": ["quintic_duration"],
            "candidates": {n: {"summary": {"verdict": "Fail", "errors": 0}, "libraries": [
                {"family": "lcc", "pp_version": "pp_lcc x"}], "b0": {"levels": {"C1": "pass", "C2": "pass", "C3": "pass"},
                                                                     "blocked": False, "integrable": True}}
                           for n in CANDIDATES},
            "pairs": [{"case": f"c{i}", "seed": 1, "profile": "VP-0", "loop": "closed",
                       "training": {"label": labels[i % len(labels)], "level": None},
                       "results": {CANDIDATES[0]: result("passed"), CANDIDATES[1]: result("failed", ["PP-SWR-050"])}}
                      for i in range(pairs)]}


def test_dashboard_shows_unseen_seen_all_and_never_mixes_unknown(regression):
    from research.generator.dashboard import build
    data = fake_data(regression, pairs=3, planned=3, labels=("unseen", "seen", "unknown"), system=("ADAS-LE-003",))
    html = build.render(data, "vi")
    for text in ("Chưa thấy khi huấn luyện · 1", "Đã thấy khi huấn luyện · 1", "Mọi cặp · 3", "Không rõ · 1",
                 "ADAS-LE-003", "KHÔNG so sánh được", "⚠"):
        assert text in html
    assert "Unseen in training · 1" in build.render(data, "en")


def test_partial_failed_or_draft_runs_do_not_replace_the_lab_dashboard(regression, tmp_path, monkeypatch):
    monkeypatch.setattr(regression, "ROOT", tmp_path)
    lab = tmp_path / "research/generator/dashboard"
    run = tmp_path / "run"
    partial = fake_data(regression, pairs=1, planned=2)
    assert "partial" in regression.refuses_to_publish(partial)
    regression.publish_dashboard(run, partial)
    assert (run / "dashboard" / "index.html").is_file() and not lab.exists()
    broken = fake_data(regression)
    broken["candidates"][CANDIDATES[0]]["summary"]["errors"] = 3
    assert "errors" in regression.refuses_to_publish(broken)
    full = fake_data(regression)
    assert regression.refuses_to_publish(full) is None
    regression.publish_dashboard(run, full)
    assert (lab / "index.html").is_file() and (lab / "index.en.html").is_file()
    official = fake_data(regression, official=True)
    regression.publish_dashboard(run, official)
    assert "CHÍNH THỨC" in (lab / "index.html").read_text(encoding="utf-8")
    assert "official dashboard" in regression.refuses_to_publish(full)


def test_dashboard_write_leaves_old_pages_when_rendering_fails(regression, tmp_path, monkeypatch):
    from research.generator.dashboard import build
    build.write(tmp_path, fake_data(regression))
    before = (tmp_path / "index.html").read_text(encoding="utf-8")
    broken = fake_data(regression)
    broken["pairs"][0]["results"].pop(CANDIDATES[0])
    with pytest.raises(KeyError):
        build.write(tmp_path, broken)
    assert (tmp_path / "index.html").read_text(encoding="utf-8") == before
    assert not list(tmp_path.glob(".*.tmp"))


def test_timing_is_not_comparable_when_the_machine_changed(regression):
    probe = lambda ms: {"probe_ms": ms, "load1": 0.5}  # noqa: E731
    same = {n: {"before": probe(8.0), "after": probe(8.2), "jobs": 2} for n in CANDIDATES}
    assert regression.timing_context(same, {n: 2 for n in CANDIDATES})["comparable"]
    loaded = {CANDIDATES[0]: {"before": probe(8.0), "after": probe(8.1)},
              CANDIDATES[1]: {"before": probe(11.5), "after": probe(11.0)}}
    result = regression.timing_context(loaded, {n: 2 for n in CANDIDATES})
    assert not result["comparable"] and "probe differs" in result["reasons"][0]
    assert not regression.timing_context(same, {CANDIDATES[0]: 1, CANDIDATES[1]: 2})["comparable"]


def test_regression_modules_stay_out_of_the_shipped_build():
    """Build giao không nhắc tới lab, và Quintic của lab biên dịch từ bản sao riêng."""
    shipped = [
        ROOT / "planner_ver_Quintic" / "CMakeLists.txt",
        ROOT / "planner_ver_Quintic" / "cmake" / "planner.cmake",
        ROOT / "planner_ver_QP" / "CMakeLists.txt",
        ROOT / "planner_ver_QP" / "cmake" / "planner.cmake",
    ]
    for path in shipped:
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            if "research/generator" in line:  # Chỉ được nhắc trong thông báo lỗi, không trong đường dẫn nguồn.
                assert line.strip().startswith("message(FATAL_ERROR"), line
    lab = (LAB / "CMakeLists.txt").read_text(encoding="utf-8")
    assert "quintic_duration/src" in lab and "planner/src/generators/quintic_duration" not in lab
    assert "t7_common.c" not in lab


def run_main(regression, monkeypatch, tmp_path, argv, fail_on=None):
    """Chạy regression.main() với build và SIL giả: kiểm luồng, preflight, resume và xuất bản, không simulation."""
    import copy
    plan = {"format": 1, "suite": "regression", "definition": {}, "inputs": {}, "runs": [{"case": "c1", "seed": 1}],
            "cases": [{"id": "c1", "source": "x", "parameters": {"profile": "VP-0"}, "file": "cases/c1.xosc"}]}
    calls = {"suite": [], "build": [], "publish": []}
    commit = regression.provenance.git_state()["commit"]

    def materialize(manifest, out):
        out.mkdir(parents=True)
        return regression.dump(out / "manifest.json", manifest)

    def build(cal_set, folder, source=None):
        calls["build"].append(cal_set.name)
        library = folder / "build"
        library.mkdir(parents=True, exist_ok=True)
        regression.lib_file(library).write_bytes(b"library " + cal_set.name.encode())
        return library

    def run_suite(name, folder, concrete, library, args, selected, planned):
        calls["suite"].append(name)
        if name == fail_on:
            raise RuntimeError("suite crashed")
        out = folder / name / "suite"
        out.mkdir(parents=True)
        generation = regression.provenance.sha256(concrete)
        regression.dump(out / "manifest.json", {
            "target": "regression", "generation": {"sha256": generation}, "git": {"commit": commit},
            "inputs": {}, "libraries": [{"family": "lcc", "pp_version": f"pp_lcc {name}", "sha256": "s" + name,
                                         "build": {"t7": name}}],
            "summary": {"executed": 1, "errors": 0, "partial": False, "verdict": "Pass"}})
        regression.dump(out / "conformance.json", {"levels": {"C1": "pass"}, "blocked": False, "integrable": True})
        regression.dump(out / "generation.json", {})
        row = {"case": "c1", "seed": 1, "profile": "VP-0", "loop": "closed", "case_hash": "h", "failed": [],
               "scope": [], "result": {"scored": True, "issues": [], "targets": []}}
        (out / "results.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
        return out

    monkeypatch.setattr(regression.generate, "plan", lambda name: copy.deepcopy(plan))
    monkeypatch.setattr(regression.generate, "materialize", materialize)
    monkeypatch.setattr(regression.suite, "verify_manifest", lambda path: (json.loads(Path(path).read_text()), {}))
    monkeypatch.setattr(regression.sweep, "_build", build)
    monkeypatch.setattr(regression, "run_suite", run_suite)
    monkeypatch.setattr(regression, "build_identity_problems", lambda *a, **k: [])
    monkeypatch.setattr(regression, "preflight", lambda record, artifact_dir: ([], []))
    monkeypatch.setattr(regression, "machine_state", lambda: {"time": "t", "load1": 0.1, "probe_ms": 8.0})
    monkeypatch.setattr(regression, "publish_dashboard", lambda folder, data: calls["publish"].append(data))
    monkeypatch.setattr(regression.conformance, "run",
                        lambda planner: {"levels": {"C1": "pass"}, "blocked": False, "integrable": True})
    monkeypatch.setattr(regression.slots, "DIR", tmp_path / "slots")
    monkeypatch.setattr(sys, "argv", ["regression.py", *argv])
    try:
        regression.main()
    finally:
        calls["manifest"] = json.loads((tmp_path / "run" / "manifest.json").read_text())
    return calls


def test_crash_of_the_second_candidate_keeps_the_first_and_resume_reuses_it(regression, monkeypatch, tmp_path):
    run = tmp_path / "run"
    with pytest.raises(RuntimeError, match="suite crashed"):
        run_main(regression, monkeypatch, tmp_path, ["--out", str(run)], fail_on=CANDIDATES[1])
    manifest = json.loads((run / "manifest.json").read_text())
    assert manifest["status"] == "failed" and "suite crashed" in manifest["error"]
    assert (run / CANDIDATES[0] / "done.json").is_file() and not (run / CANDIDATES[1] / "done.json").exists()
    assert not (run / "comparison.json").exists()  # Lần chạy hỏng không có kết quả, không có dashboard.
    # Cả hai thư viện được build trước khi chạy ứng viên nào.
    calls = run_main(regression, monkeypatch, tmp_path, ["--resume", str(run)])
    assert calls["suite"] == [CANDIDATES[1]] and calls["build"] == [CANDIDATES[1]]
    assert calls["manifest"]["status"] == "complete" and calls["manifest"]["resumes"]
    data = json.loads((run / "comparison.json").read_text())
    assert data["resumed"] == [CANDIDATES[0]] and len(data["pairs"]) == 1 and len(calls["publish"]) == 1
    assert data["pairs"][0]["training"]["label"] in ("seen", "unseen", "unknown")


def test_resume_refuses_a_complete_run_and_changed_code(regression, monkeypatch, tmp_path):
    run = tmp_path / "run"
    calls = run_main(regression, monkeypatch, tmp_path, ["--out", str(run)])
    assert calls["suite"] == list(CANDIDATES) and calls["build"] == list(CANDIDATES)
    assert json.loads((run / "comparison.json").read_text())["resumed"] == []
    with pytest.raises(SystemExit, match="interrupted or failed"):
        run_main(regression, monkeypatch, tmp_path, ["--resume", str(run)])
    manifest = json.loads((run / "manifest.json").read_text())
    regression.dump(run / "manifest.json", {**manifest, "status": "failed", "code_sha256": "stale"})
    with pytest.raises(SystemExit, match="changed since the original run"):
        run_main(regression, monkeypatch, tmp_path, ["--resume", str(run)])


def test_code_change_during_the_run_fails_it(regression, monkeypatch, tmp_path):
    values = iter(["a", "b"])
    monkeypatch.setattr(regression, "code_fingerprint", lambda: next(values))
    with pytest.raises(ValueError, match="not comparable"):
        run_main(regression, monkeypatch, tmp_path, ["--out", str(tmp_path / "run")])
    assert json.loads((tmp_path / "run" / "manifest.json").read_text())["status"] == "failed"


def test_nothing_is_built_when_preflight_fails(regression, monkeypatch, tmp_path):
    built = []
    monkeypatch.setattr(regression, "preflight", lambda record, artifact_dir: (["only 0.1 GiB free"], []))
    monkeypatch.setattr(regression.sweep, "_build", lambda *a, **k: built.append(a))
    monkeypatch.setattr(sys, "argv", ["regression.py", "--out", str(tmp_path / "run")])
    with pytest.raises(SystemExit, match="nothing was built"):
        regression.main()
    assert built == [] and not (tmp_path / "run").exists()
