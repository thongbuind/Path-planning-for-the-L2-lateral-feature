"""Chạy hai generator T7 trên cùng concrete manifest của regression SIL (khoảng 4 giờ trên máy 8 GB).

Thứ tự: kiểm điều kiện (preflight, chưa build) -> build cả hai thư viện và kiểm danh tính -> chạy lần lượt từng ứng
viên -> đối chiếu từng cặp -> dựng dashboard. Hướng dẫn đầy đủ ở research/generator/README.md.

- Ứng viên xong thì ghi `<ứng viên>/done.json`. Chạy lỗi giữa chừng thì `--resume <thư mục>` dùng lại ứng viên đã
  xong khi manifest, input, mã nguồn, thư viện, commit và B0 đều trùng đúng; ứng viên dở dang được chạy lại từ đầu.
- Lần chạy dở hoặc lỗi không bao giờ thay dashboard của lab (manifest.json ghi status failed hoặc interrupted).
- Mỗi cặp có nhãn seen/unseen/unknown theo hồ sơ huấn luyện MLP (bench/overlap.py).
"""

import argparse
from collections import Counter
import json
import math
import os
import re
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import yaml

from quick import OUT, REGISTRY, ROOT, cmake_of
import slots
import overlap

from eval import conformance, generate, provenance, run_artifacts, suite, sweep
from research.generator.dashboard import build as dashboard

SUITE = "regression"
# Tên và đơn vị phải trùng target của eval.metrics, kể cả khi một ID có nhiều target.
TARGETS = {
    "PP-SWR-070": ("DLC nhỏ nhất của xe ở hai phía khi LCC lái", "m"),
    "PP-SWR-068": ("a_y lớn nhất của xe khi LCC lái (R79 Annex 8, 2.4)", "m/s²"),
    "PP-SWR-069": ("Jerk ngang lớn nhất của xe khi LCC lái (R79 Annex 8, 2.4)", "m/s³"),
    "PP-SWR-050": ("Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất", "m"),
    "PP-SWR-016": ("Thời gian tính p99", "ms"),
}
REQUIREMENT = re.compile(r"PP-SWR-\d+")
# Chỗ trống tối thiểu: concrete manifest ~50 MB, mỗi ứng viên build ~30 MB và kết quả vài trăm MB (ước từ các lần
# chạy nháp). 3 GiB khi bắt đầu (gấp ~4 lần nhu cầu, vì ổ này thường đầy), 1 GiB trước mỗi ứng viên.
MIN_FREE_START_GIB = 3.0
MIN_FREE_BETWEEN_GIB = 1.0
# Thời gian tính của hai ứng viên đo ở hai thời điểm. Probe cố định (probe_ms) dao động ±8 % khi máy rảnh nên
# lệch trên 20 % giữa hai ứng viên là máy đã đổi tải: thời gian tính không so sánh được.
PROBE_RATIO = 1.20
CODE_DIRS = ("planner_ver_Quintic", "planner_ver_QP", "planner_old", "interfaces", "sim", "adapters", "eval", "research/generator")
CODE_SUFFIXES = {".c", ".h", ".py", ".yaml", ".yml", ".cmake", ".txt", ".json"}
CODE_SKIP = {"__pycache__", "dashboard", "tests"}
STATUS_PARTIAL = ("running", "interrupted", "failed")
SUFFIX = ".dylib" if sys.platform == "darwin" else ".so"


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    return path


def read(path):
    return json.loads(Path(path).read_bytes())


# ------------------------------------------------------------------ preflight

def code_fingerprint() -> str:
    """Hash mã chạy (planner, interfaces, sim, adapters, eval, lab; không tính tests, README, dashboard). Hai ứng
    viên chỉ so sánh được nếu mã không đổi giữa hai lần chạy."""
    import hashlib
    digest = hashlib.sha256()
    for name in CODE_DIRS:
        for path in sorted((ROOT / name).rglob("*")):
            parts = set(path.relative_to(ROOT).parts)
            if parts & CODE_SKIP or not path.is_file() or path.suffix not in CODE_SUFFIXES:
                continue
            digest.update(f"{path.relative_to(ROOT)}\0{provenance.sha256(path)}\n".encode())
    return digest.hexdigest()


def forkserver_problem() -> str | None:
    """eval.isolation dùng forkserver, cần bind được socket AF_UNIX trong thư mục tạm. Một số sandbox chặn việc
    này (PermissionError ở multiprocessing/forkserver.py, lần nháp refactor-draft-20261128): lỗi của môi trường,
    không phải của mã. Môi trường như vậy chạy được với PP_START_METHOD=spawn."""
    if os.environ.get("PP_START_METHOD") == "spawn":
        return None
    try:
        with tempfile.TemporaryDirectory(prefix="pp-fs-") as folder:
            with socket.socket(socket.AF_UNIX) as sock:
                sock.bind(str(Path(folder) / "s"))
    except OSError as error:
        return (f"Cannot bind a unix socket in {tempfile.gettempdir()} ({error}). The sandbox blocks the forkserver "
                f"of eval.isolation; run outside it, or set PP_START_METHOD=spawn")
    return None


def lib_file(folder: Path, family: str = "lcc") -> Path:
    return folder / f"libpp_{family}{SUFFIX}"


def inputs_hash(manifest: dict) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(manifest["inputs"], sort_keys=True).encode()).hexdigest()


def current_inputs() -> dict:
    """Hash input của benchmark cùng registry, đúng như ghi trong manifest lúc bắt đầu."""
    inputs = provenance.input_files()
    inputs[str(REGISTRY.relative_to(ROOT))] = provenance.sha256(REGISTRY)
    return inputs


def free_gib(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / 2 ** 30


def git_problems() -> list[str]:
    """Điều kiện cây làm việc của lần chạy chính thức (cùng luật với provenance.official_problems)."""
    state = provenance.git_state()
    problems = []
    if not state["commit"]:
        problems.append("not in a git repository")
    if state["dirty"]:
        problems.append("working tree has uncommitted changes outside research/: commit first, or run without --record")
    lab = subprocess.run(["git", "status", "--porcelain", "--", "research/generator"], cwd=ROOT,
                         capture_output=True, text=True).stdout.strip()
    if lab:
        problems.append("research/generator has uncommitted changes: commit first, or run without --record")
    return problems


def preflight(record: bool, artifact_dir: Path | None) -> tuple[list[str], list[str]]:
    """(lỗi, cảnh báo). Chạy trước mọi build; lỗi thì dừng ngay và liệt kê hết."""
    problems, warnings = [], []
    try:
        entries = {name: cmake_of(name) for name in dashboard.CANDIDATES}
    except SystemExit as error:
        entries = {}
        problems.append(str(error))
    for name, cmake in entries.items():
        if cmake != {"PP_T7": name}:
            problems.append(f"registry.yaml: {name} must configure only PP_T7={name} (got {cmake}); "
                            f"telemetry and study switches would make the pair incomparable")
    extra = set(yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))["generators"]) - set(dashboard.CANDIDATES)
    if extra:
        problems.append(f"registry.yaml lists generators that are not candidates: {sorted(extra)}")
    for path in (overlap.WEIGHTS, sweep.BASE_CALIBRATION, sweep.LAB_DIR / "qp/solver/calibration/qp.yaml",
                 sweep.LAB_DIR / "qp/warmstart/generator.yaml", sweep.LAB_DIR / "CMakeLists.txt", provenance.SRS):
        if not path.is_file():
            problems.append(f"missing {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    try:
        for path in (sweep.BASE_CALIBRATION, sweep.LAB_DIR / "qp/solver/calibration/qp.yaml"):
            if path.is_file() and not isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict):
                problems.append(f"{path.relative_to(ROOT)} is not a calibration mapping")
    except Exception as error:  # noqa: BLE001
        problems.append(f"calibration does not parse: {error}")
    for tool in ("cmake", "cc"):
        if shutil.which(tool) is None:
            problems.append(f"{tool} not found")
    free = free_gib(OUT)
    if free < MIN_FREE_START_GIB:
        problems.append(f"only {free:.1f} GiB free under build/lab, need {MIN_FREE_START_GIB:g} GiB")
    if artifact_dir is not None and record and shutil.which("df"):
        try:
            if free_gib(artifact_dir) < MIN_FREE_START_GIB:
                problems.append(f"less than {MIN_FREE_START_GIB:g} GiB free in the artifact directory")
        except OSError as error:
            problems.append(f"artifact directory unusable: {error}")
    fork = forkserver_problem()
    if fork:
        problems.append(fork)
    if record:
        problems += git_problems()
    data, reason = overlap.load_provenance()
    if data is None:
        warnings.append(f"training provenance unusable ({reason}): every pair will be labelled unknown")
    return problems, warnings


# ------------------------------------------------------------------ máy và thời gian

def probe_ms() -> float:
    """Tải cố định ~40 ms (vòng lặp Python và nhân ma trận), lấy nhỏ nhất của 5 lần: thước đo tốc độ máy lúc đó."""
    a = np.random.default_rng(0).normal(size=(96, 96))
    best = math.inf
    for _ in range(5):
        start = time.perf_counter()
        total = 0.0
        for i in range(60000):
            total += (i * 0.5) % 7.0
        for _ in range(150):
            _ = a @ a
        best = min(best, time.perf_counter() - start)
    return best * 1000.0


def machine_state() -> dict:
    return {"time": provenance.now(), "load1": os.getloadavg()[0], "probe_ms": statistics.median(probe_ms() for _ in range(3))}


def timing_context(contexts: dict, jobs: dict) -> dict:
    """Đánh giá xem thời gian tính (PP-SWR-015, 016) của hai ứng viên có so sánh được không."""
    medians = {}
    for name, ctx in contexts.items():
        values = [ctx[key]["probe_ms"] for key in ("before", "after") if ctx.get(key)]
        medians[name] = statistics.median(values) if values else None
    left, right = (medians.get(name) for name in dashboard.CANDIDATES)
    reasons = []
    if left is None or right is None:
        reasons.append("no probe")
    elif max(left, right) / min(left, right) > PROBE_RATIO:
        reasons.append(f"probe differs {max(left, right) / min(left, right):.2f}x between the two runs")
    if len(set(jobs.values())) > 1:
        reasons.append("different --jobs")
    spread = [abs(ctx["after"]["probe_ms"] / ctx["before"]["probe_ms"] - 1.0) for ctx in contexts.values()
              if ctx.get("before") and ctx.get("after")]
    if spread and max(spread) > PROBE_RATIO - 1.0:
        reasons.append("machine speed changed during a run")
    return {"candidates": contexts, "probe_median_ms": medians, "comparable": not reasons, "reasons": reasons,
            "probe_ratio_limit": PROBE_RATIO}


# ------------------------------------------------------------------ kết quả của từng ứng viên

def records_at(folder, expected, generation_hash, name, complete=True):
    report = read(folder / "manifest.json")
    if report["target"] != SUITE or report["generation"]["sha256"] != generation_hash:
        raise ValueError(f"{name}: suite used a different concrete manifest")
    library = next((lib for lib in report["libraries"] if lib["family"] == "lcc"), None)
    if not library or library["build"].get("t7") != name or library["build"].get("t7_telemetry"):
        raise ValueError(f"{name}: LCC library does not identify the requested generator and build")
    summary = report["summary"]
    if summary.get("partial") and complete:
        raise ValueError(f"{name}: suite reports itself as partial")
    if summary["executed"] != len(expected):
        raise ValueError(f"{name}: suite did not execute all {len(expected)} selected runs")
    records = {}
    with (folder / "results.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            key = (row["case"], row["seed"])
            if key not in expected or key in records:
                raise ValueError(f"{name}: unexpected or duplicate run {key}")
            profile, loop = expected[key]
            if "error" not in row and "execution" not in row:
                if (row["profile"], row["loop"]) != (profile, loop):
                    raise ValueError(f"{name}: profile or loop mismatch for {key}")
                if not row.get("case_hash"):
                    raise ValueError(f"{name}: missing resolved case hash for {key}")
            records[key] = (row.get("case_hash"), compact(row))
    if len(records) != len(expected):
        raise ValueError(f"{name}: missing {len(expected) - len(records)} runs")
    b0 = read(folder / "conformance.json")
    report["b0"] = {key: b0[key] for key in ("levels", "blocked", "integrable")}
    return report, records


def compact(row):
    if "error" in row:
        return {"status": "error", "detail": row["error"], "requirements": [], "metrics": {}, "system": []}
    if "execution" in row:
        return {"status": "execution", "detail": row["execution"], "requirements": [], "metrics": {}, "system": []}
    result = row["result"]
    if row["failed"]:
        status = "failed"
    elif not result["scored"] or any(issue["kind"] == "not_judged" for issue in result["issues"]):
        status = "not_judged"
    else:
        status = "passed"
    requirements = sorted({rid for item in row["failed"] for rid in REQUIREMENT.findall(item)
                           if rid in row["scope"]})
    metrics = {}
    for target in result["targets"]:
        rid, value = target["id"], target["value"]
        if (TARGETS.get(rid) != (target["metric"], target["unit"])
                or rid not in row["scope"] or value is None or not math.isfinite(value)):
            continue
        metrics[rid] = value
    # Tiêu chí cấp hệ thống (ADAS-LE) chỉ để hiển thị: không vào status, requirement hay kết luận của planner.
    system = sorted({str(item.get("requirement")) for item in result.get("system") or [] if isinstance(item, dict)})
    return {"status": status, "requirements": requirements, "metrics": metrics, "system": system,
            "lcc_driving_cycles": result.get("info", {}).get("lcc_driving_cycles"),
            "lcc_requested_cycles": result.get("info", {}).get("lcc_requested_cycles")}


def training_labels(plan, expected, runs=None):
    """Nhãn seen/unseen/unknown của từng cặp, và mô tả hồ sơ huấn luyện."""
    provenance_data, reason = overlap.load_provenance()
    chosen = runs if runs is not None else [{"case": c, "seed": s} for c, s in expected]
    labels = overlap.label_runs(plan, chosen, provenance_data, reason)
    info = {"available": provenance_data is not None, "reason": reason, "summary": overlap.summary(labels)}
    if provenance_data is not None:
        info.update(weights_sha256=provenance_data["weights_sha256"], manifest_sha256=provenance_data["manifest_sha256"],
                    exclusion=provenance_data.get("exclusion"),
                    trained_scenarios=sum(1 for s in provenance_data["scenarios"] if s["split"] in ("train", "validation")))
    return labels, info


def assemble(manifest, generation_hash, expected, reports, candidates, *, planned, official, labels=None, training=None,
             timing=None, resumed=()):
    base, candidate = dashboard.CANDIDATES
    runs = []
    for (case, seed), (profile, loop) in expected.items():
        key = (case, seed)
        left_hash, left = candidates[base][key]
        right_hash, right = candidates[candidate][key]
        if left_hash and right_hash and left_hash != right_hash:
            raise ValueError(f"Resolved case hash differs for {key}")
        item = (labels or {}).get(key) or {"label": overlap.UNKNOWN, "level": None}
        runs.append({"case": case, "seed": seed, "profile": profile, "loop": loop,
                     "training": {"label": item["label"], "level": item["level"]},
                     "results": {base: left, candidate: right}})
    return {"format": 2, "suite": SUITE, "run_id": manifest["run_id"],
            "commit": manifest["git"]["commit"], "official": official,
            "generation_sha256": generation_hash, "planned_pairs": planned,
            "metrics": TARGETS,
            "fallback_telemetry": False,
            "training_overlap": training, "timing": timing, "resumed": list(resumed),
            "candidates": {name: {"summary": r["summary"], "libraries": r["libraries"], "b0": r["b0"]}
                           for name, r in reports.items()},
            "pairs": runs}


def verify_concrete(reused, plan):
    materialized, _ = suite.verify_manifest(reused)
    raw_cases = [{k: v for k, v in case.items() if k not in ("sha256", "road_sha256")}
                 for case in materialized["cases"]]
    if {**materialized, "cases": raw_cases} != plan:
        raise ValueError("Existing concrete manifest does not match the current regression plan and inputs")
    return materialized


def expected_runs(plan, selected):
    cases = {case["id"]: case for case in plan["cases"]}
    return {(run["case"], run["seed"]): (cases[run["case"]]["parameters"]["profile"],
                                         cases[run["case"]].get("loop", "closed"))
            for run in plan["runs"][:selected]}


def refuses_to_publish(data) -> str | None:
    """Lý do không được ghi lên dashboard của lab; None nếu được. Dashboard của lab chỉ nhận lần chạy đủ cặp,
    không lỗi đánh giá, và không ghi đè dashboard chính thức bằng bản nháp."""
    if len(data["pairs"]) != data["planned_pairs"]:
        return f"partial run ({len(data['pairs'])}/{data['planned_pairs']} pairs)"
    if any(r["summary"].get("errors") for r in data["candidates"].values()):
        return "evaluation errors in the suite"
    if any(r["summary"].get("partial") for r in data["candidates"].values()):
        return "a suite reports itself as partial"
    if not data["official"]:
        existing = ROOT / "research/generator/dashboard/index.html"
        if existing.is_file() and dashboard.STRINGS["vi"]["official"] in existing.read_text(encoding="utf-8"):
            return "a draft would replace the official dashboard"
    return None


def publish_dashboard(folder, data):
    dashboard.write(folder / "dashboard", data)
    reason = refuses_to_publish(data)
    if reason is None:
        dashboard.write(ROOT / "research/generator/dashboard", data)
    else:
        print(f"Lab dashboard not updated: {reason}", flush=True)
    return reason


def write_summary(folder, data):
    lines = ["# So sánh generator T7 trên regression SIL", "",
             f"- Hồ sơ `{data['run_id']}`",
             f"- Concrete manifest SHA-256 `{data['generation_sha256']}`",
             f"- Cặp đã đối chiếu {len(data['pairs'])}/{data['planned_pairs']}"]
    training = data.get("training_overlap") or {}
    if training.get("available"):
        lines.append(f"- Hồ sơ huấn luyện MLP: trọng số `{training['weights_sha256'][:16]}`, "
                     f"{training['trained_scenarios']} kịch bản huấn luyện/chọn epoch")
    else:
        lines.append(f"- Hồ sơ huấn luyện MLP không dùng được ({training.get('reason')}): mọi cặp là unknown")
    for name in data.get("resumed") or []:
        lines.append(f"- Ứng viên `{name}` dùng lại từ lần chạy trước (--resume)")
    timing = data.get("timing") or {}
    if timing:
        lines.append("- Thời gian tính (PP-SWR-015, 016): " + (
            "đo ở hai thời điểm với probe tương đương, vẫn chỉ để tham khảo" if timing.get("comparable")
            else "KHÔNG so sánh được (" + "; ".join(timing.get("reasons", [])) + ")"))
    for label in (overlap.UNSEEN, overlap.SEEN, "all"):
        pairs = [p for p in data["pairs"] if label == "all" or p["training"]["label"] == label]
        lines += ["", f"## {label}: {len(pairs)} cặp", "",
                  "| Generator | Kết luận suite (toàn bộ) | Đạt | Trượt | Chưa kết luận | Lỗi thực thi | Lỗi đánh giá |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for name, report in data["candidates"].items():
            count = Counter(pair["results"][name]["status"] for pair in pairs)
            cells = [str(count[key]) for key in ("passed", "failed", "not_judged", "execution", "error")]
            lines.append(f"| `{name}` | {report['summary']['verdict']} | " + " | ".join(cells) + " |")
    unknown = sum(1 for p in data["pairs"] if p["training"]["label"] == overlap.UNKNOWN)
    if unknown:
        lines += ["", f"{unknown} cặp có nhãn unknown (không đủ hồ sơ): không tính vào unseen."]
    system = {name: sum(1 for p in data["pairs"] if p["results"][name].get("system")) for name in data["candidates"]}
    if any(system.values()):
        lines += ["", "Trượt cấp hệ thống (ADAS-LE), không tính vào kết luận của planner: "
                  + ", ".join(f"`{n}` {c} cặp" for n, c in system.items())]
    path = folder / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# ------------------------------------------------------------------ dựng lại, chạy lại

def rebuild_draft(folder):
    manifest = read(folder / "manifest.json")
    if manifest["kind"] != "generator-pair" or manifest.get("artifacts") or manifest.get("status") != "complete":
        raise ValueError("Expected a completed local draft regression pair")
    concrete = Path(manifest["generation"]["manifest"])
    generation_hash = provenance.sha256(concrete)
    if generation_hash != manifest["generation"]["sha256"]:
        raise ValueError("Concrete manifest SHA-256 differs from the draft run")
    plan, _ = suite.verify_manifest(concrete)
    expected = expected_runs(plan, manifest["paired"]["selected"])
    reports, records = {}, {}
    for name in dashboard.CANDIDATES:
        reports[name], records[name] = records_at(folder / name / "suite", expected, generation_hash, name)
    if any(r["git"]["commit"] != manifest["git"]["commit"] for r in reports.values()):
        raise ValueError("Suite commit differs from the draft comparison")
    labels, training = training_labels(plan, expected)
    old = read(folder / "comparison.json") if (folder / "comparison.json").is_file() else {}
    data = assemble(manifest, generation_hash, expected, reports, records,
                    planned=manifest["paired"]["planned"], official=False, labels=labels, training=training,
                    timing=old.get("timing"), resumed=old.get("resumed", ()))
    comparison = dump(folder / "comparison.json", data)
    manifest["comparison_sha256"] = provenance.sha256(comparison)
    provenance.write(manifest, folder)
    write_summary(folder, data)
    publish_dashboard(folder, data)


def done_record(name, folder, ctx, report, library_sha):
    suite_dir = folder / name / "suite"
    return {"format": 1, "candidate": name, "run_id": ctx["run_id"], "generation_sha256": ctx["generation_sha256"],
            "selected": ctx["selected"], "planned": ctx["planned"], "inputs_sha256": ctx["inputs_sha256"],
            "code_sha256": ctx["code_sha256"], "commit": ctx["commit"], "library_sha256": library_sha,
            "pp_version": next(lib["pp_version"] for lib in report["libraries"] if lib["family"] == "lcc"),
            "results_sha256": provenance.sha256(suite_dir / "results.jsonl"),
            "conformance_sha256": provenance.sha256(suite_dir / "conformance.json"),
            "suite_manifest_sha256": provenance.sha256(suite_dir / "manifest.json"),
            "official_eligible": ctx["official_eligible"], "jobs": ctx["jobs"], "timing": ctx["timing"],
            "finished": provenance.now()}


def reusable(name, folder, ctx, expected) -> tuple[bool, str]:
    """Ứng viên đã xong dùng lại được khi mọi thứ trùng đúng. Trả (được, lý do)."""
    marker = folder / name / "done.json"
    if not marker.is_file():
        return False, "not finished"
    try:
        done = read(marker)
        suite_dir = folder / name / "suite"
        for key in ("run_id", "generation_sha256", "selected", "planned", "inputs_sha256", "code_sha256", "commit"):
            if done.get(key) != ctx[key]:
                return False, f"{key} differs"
        if ctx["official"] and not done.get("official_eligible"):
            return False, "was not eligible for an official run (dirty tree or build)"
        library = lib_file(folder / name / "build")
        if not library.is_file() or provenance.sha256(library) != done["library_sha256"]:
            return False, "library missing or changed"
        for field, file in (("results_sha256", "results.jsonl"), ("conformance_sha256", "conformance.json"),
                            ("suite_manifest_sha256", "manifest.json")):
            if provenance.sha256(suite_dir / file) != done[field]:
                return False, f"{file} changed"
        records_at(suite_dir, expected, ctx["generation_sha256"], name)
        from adapters.sil.sil_planner import PlannerLibraries
        fresh = conformance.run(PlannerLibraries.at(library.parent))
        old = read(suite_dir / "conformance.json")
        if any(fresh[key] != old[key] for key in ("levels", "blocked", "integrable")):
            return False, "B0 differs"
    except (OSError, ValueError, KeyError) as error:
        return False, str(error)
    return True, "all match"


from adapters.sil.sil_planner import LCC, LKAELK  # noqa: E402


def build_identity_problems(libraries: dict, record: bool, commit: str | None) -> list[str]:
    """Kiểm thư viện vừa build trước khi chạy: đúng generator, không telemetry, cùng commit, không dirty khi --record."""
    problems, commits = [], set()
    for name, build_dir in libraries.items():
        for family in ("lcc", "lkaelk"):
            path = lib_file(build_dir, family)
            if not path.is_file():
                problems.append(f"{name}: {path.name} was not built")
                continue
            info = provenance.library_info(path, family=LCC if family == "lcc" else LKAELK)
            build = info["build"]
            if not build:
                problems.append(f"{name}: {path.name} has no pp_version")
                continue
            commits.add(build.get("commit"))
            if family == "lcc":
                if build.get("t7") != name:
                    problems.append(f"{name}: LCC library reports t7={build.get('t7')}")
                if build.get("t7_telemetry"):
                    problems.append(f"{name}: built with telemetry (timing would be wrong)")
            if record and build.get("dirty"):
                problems.append(f"{name}: {path.name} built from uncommitted sources")
            if commit and not commit.startswith(build.get("commit") or "-"):
                problems.append(f"{name}: {path.name} built from {build.get('commit')}, HEAD is {commit[:7]}")
    if len(commits) > 1:
        problems.append(f"the two candidates were built from different commits: {sorted(map(str, commits))}")
    return problems


def mark(folder, manifest, status, error=None):
    update = {**manifest, "status": status}
    if error:
        update["error"] = str(error)[:2000]
    dump(folder / "manifest.json", update)


def run_suite(name, folder, concrete, library, args, selected, planned):
    candidate = folder / name
    suite_dir = candidate / "suite"
    if suite_dir.exists():  # Lần dở dang trước: giữ lại để xem, không dùng.
        shutil.move(suite_dir, candidate / f"suite.incomplete-{int(time.time())}")
    command = [sys.executable, "-m", "eval.suite", str(concrete), "--planner", str(library),
               "--out", str(suite_dir), "--jobs", str(args.jobs), "--continue-after-b0", "--mcap", "none"]
    if args.concrete and selected < planned:
        command += ["--max-runs", str(selected)]
    log = candidate / "suite.stderr.log"
    # Build lab gộp nhiều tệp calibration nên mã calibration không khớp tệp nào; chấm mọi ứng viên theo
    # cùng bộ tham số requirement của Quintic để so sánh trên cùng mặt bằng.
    env = {**os.environ}
    env.setdefault("PP_CALIBRATION", str(ROOT / "planner_ver_Quintic" / "calibration" / "calibration.yaml"))
    with log.open("w", encoding="utf-8") as stderr:
        completed = subprocess.run(command, cwd=ROOT, stderr=stderr, env=env)
    if completed.returncode not in (0, 1) or not (suite_dir / "generation.json").is_file():
        tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:])
        hint = ""
        if "forkserver" in tail and "PermissionError" in tail:
            hint = ("\nThe sandbox blocked the multiprocessing forkserver socket. This is the environment, not the code: "
                    "run outside the sandbox or set PP_START_METHOD=spawn.")
        raise ValueError(f"{name}: SIL suite did not finish (exit {completed.returncode}). Last stderr lines "
                         f"({log}):\n{tail}{hint}")
    sys.stderr.write(log.read_text(encoding="utf-8", errors="replace"))
    return suite_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Pair the two T7 generators on complete SIL regression")
    parser.add_argument("--jobs", type=int, default=1, help="Concurrent SIL workers within the lab slot limit")
    parser.add_argument("--plan-only", action="store_true", help="Count cases, pairs and seen/unseen labels without build or SIL")
    parser.add_argument("--max-runs", type=int, help="Draft run of the same manifest prefix for both generators")
    parser.add_argument("--assemble", type=Path, help="Rebuild the comparison from a completed draft run")
    parser.add_argument("--resume", type=Path, help="Continue an interrupted run in its folder, reusing finished candidates")
    parser.add_argument("--concrete", type=Path, help="Reuse a concrete manifest matching the current regression plan")
    parser.add_argument("--out", type=Path, help="New output directory (default: unique directory in build/lab/regression)")
    parser.add_argument("--record", action="store_true", help="Record a complete pair from a clean working tree")
    parser.add_argument("--artifact-dir", type=Path, help="Shared directory for the two official suite archives")
    args = parser.parse_args()
    if args.assemble:
        if args.record or args.plan_only or args.max_runs is not None or args.out is not None or args.concrete or args.resume:
            parser.error("--assemble rebuilds an existing draft comparison in place")
        rebuild_draft(args.assemble)
        return 0
    if args.resume and (args.out is not None or args.concrete or args.max_runs is not None or args.plan_only):
        parser.error("--resume continues the run in its folder; it takes no --out, --concrete, --max-runs or --plan-only")
    if not 1 <= args.jobs <= slots.total():
        parser.error(f"--jobs must be between 1 and {slots.total()}")
    if args.max_runs is not None and (args.max_runs < 1 or args.record):
        parser.error("--max-runs must be positive and cannot be combined with --record")
    if args.record and not args.artifact_dir:
        parser.error("--record requires --artifact-dir")

    plan = generate.plan(SUITE)
    planned = len(plan["runs"])
    selected = min(planned, args.max_runs) if args.max_runs is not None else planned
    print(f"{SUITE}: {len(plan['cases'])} concrete cases, {selected}/{planned} runs per generator", flush=True)
    if args.plan_only:
        _, info = training_labels(plan, expected_runs(plan, selected))
        counts = info["summary"]["labels"]
        print(f"Training overlap labels: unseen {counts['unseen']}, seen {counts['seen']}, unknown {counts['unknown']}"
              + ("" if info["available"] else f" ({info['reason']})"))
        return 0

    problems, warnings = preflight(args.record, args.artifact_dir)
    for text in warnings:
        print(f"Warning: {text}", flush=True)
    if problems:
        raise SystemExit("Preflight failed, nothing was built:\n  - " + "\n  - ".join(problems))
    if args.record:
        try:
            run_artifacts.prepare_store(args.artifact_dir)
        except (OSError, ValueError) as error:
            raise SystemExit(f"Preflight failed, nothing was built:\n  - cannot use --artifact-dir: {error}")

    configs = {name: {**cmake_of(name), "Python3_EXECUTABLE": sys.executable} for name in dashboard.CANDIDATES}
    code_hash = code_fingerprint()
    if args.resume:
        folder = args.resume.resolve()
        manifest = read(folder / "manifest.json")
        if manifest.get("kind") != "generator-pair" or manifest.get("status") not in STATUS_PARTIAL:
            raise SystemExit("--resume needs the folder of an interrupted or failed generator-pair run")
        if manifest.get("official_requested") != bool(args.record):
            raise SystemExit("--resume must use --record exactly when the original run did")
        if manifest["git"]["commit"] != provenance.git_state()["commit"]:
            raise SystemExit("HEAD changed since the original run: start a new run")
        if manifest["inputs"] != current_inputs() or manifest.get("code_sha256") != code_hash:
            raise SystemExit("Benchmark inputs or code changed since the original run: start a new run")
        selected, planned = manifest["paired"]["selected"], manifest["paired"]["planned"]
        concrete = Path(manifest["generation"]["manifest"])
        partial = selected != planned
        if partial and not manifest["paired"].get("concrete_reused"):
            plan["runs"] = plan["runs"][:selected]
            chosen = {run["case"] for run in plan["runs"]}
            plan["cases"] = [case for case in plan["cases"] if case["id"] in chosen]
        plan = verify_concrete(concrete, plan)
        generation_hash = provenance.sha256(concrete)
        if generation_hash != manifest["generation"]["sha256"]:
            raise SystemExit("Concrete manifest changed since the original run")
        manifest["resumes"] = [*manifest.get("resumes", []), provenance.now()]
        args.concrete = concrete if manifest["paired"].get("concrete_reused") else None
    else:
        if selected != planned and not args.concrete:
            plan["runs"] = plan["runs"][:selected]
            chosen = {run["case"] for run in plan["runs"]}
            plan["cases"] = [case for case in plan["cases"] if case["id"] in chosen]
        manifest = provenance.make("generator-pair", SUITE, {"jobs": args.jobs, "cmake": configs})
        manifest["inputs"] = current_inputs()
        manifest["code_sha256"] = code_hash
        manifest["official_requested"] = bool(args.record)
        if args.record:
            problems = provenance.official_problems(manifest)
            if problems:
                raise SystemExit("Not an official run:\n  - " + "\n  - ".join(problems))
        if args.out is None:
            root = OUT / SUITE
            root.mkdir(parents=True, exist_ok=True)
            folder = Path(tempfile.mkdtemp(prefix="paired-", dir=root))
        else:
            folder = args.out.resolve()
            folder.mkdir(parents=True, exist_ok=False)
        concrete = None
    print(f"Regression output: {folder}", flush=True)

    reports, records, contexts, resumed = {}, {}, {}, []
    try:
        with slots.hold(args.jobs, "paired regression"):
            if concrete is None:
                if args.concrete:
                    concrete = args.concrete.resolve()
                    plan = verify_concrete(concrete, plan)
                else:
                    concrete = generate.materialize(plan, folder / "concrete")
                generation_hash = provenance.sha256(concrete)
                manifest["generation"] = {"manifest": str(concrete), "sha256": generation_hash,
                                          "definition": plan["definition"]}
                manifest["paired"] = {"planned": planned, "selected": selected, "partial": selected != planned,
                                      "concrete_reused": bool(args.concrete)}
            expected = expected_runs(plan, selected)
            labels, training = training_labels(plan, expected)
            mark(folder, manifest, "running")
            ctx = {"run_id": manifest["run_id"], "generation_sha256": generation_hash, "selected": selected,
                   "planned": planned, "inputs_sha256": inputs_hash(manifest), "code_sha256": code_hash,
                   "commit": manifest["git"]["commit"], "official": bool(args.record), "jobs": args.jobs}
            todo = {}
            for name in configs:
                ok, why = reusable(name, folder, ctx, expected) if args.resume else (False, "new run")
                if ok:
                    resumed.append(name)
                    print(f"{name}: finished earlier, reused ({why})", flush=True)
                else:
                    if args.resume:
                        print(f"{name}: will run ({why})", flush=True)
                    todo[name] = configs[name]
            # Build mọi ứng viên cần chạy trước khi chạy ứng viên nào: build hỏng thì lộ ra ngay, không sau 2 giờ.
            built = {}
            for name, config in todo.items():
                if free_gib(OUT) < MIN_FREE_BETWEEN_GIB:
                    raise ValueError("disk space ran low before the build")
                built[name] = sweep._build(sweep.CalSet(name, {}, tuple(config.items())), folder / name,
                                           source=sweep.LAB_DIR)
            for name in resumed:
                built[name] = folder / name / "build"
            problems = build_identity_problems(built, bool(args.record), manifest["git"]["commit"])
            if problems:
                raise ValueError("Build identity check failed:\n  - " + "\n  - ".join(problems))
            for name in configs:
                suite_dir = folder / name / "suite"
                if name in resumed:
                    done = read(folder / name / "done.json")
                    contexts[name] = done["timing"]
                    reports[name], records[name] = records_at(suite_dir, expected, generation_hash, name)
                    continue
                if free_gib(OUT) < MIN_FREE_BETWEEN_GIB:
                    raise ValueError(f"disk space ran low before {name}")
                library = built[name]
                timing = {"before": machine_state(), "jobs": args.jobs}
                run_suite(name, folder, concrete, library, args, selected, planned)
                timing["after"] = machine_state()
                reports[name], records[name] = records_at(suite_dir, expected, generation_hash, name)
                library_file = lib_file(library)
                ctx["timing"] = timing
                ctx["official_eligible"] = (not git_problems()
                                            and not build_identity_problems({name: library}, True, ctx["commit"]))
                contexts[name] = timing
                dump(folder / name / "done.json",
                     done_record(name, folder, ctx, reports[name], provenance.sha256(library_file)))
                print(f"{name}: finished and recorded", flush=True)
            if provenance.sha256(concrete) != generation_hash:
                raise ValueError("Concrete manifest changed during the comparison")
            # Kiểm lại cả hash của từng XOSC và XODR sau khi hai generator đã chạy.
            suite.verify_manifest(concrete)
            if code_fingerprint() != code_hash:
                raise ValueError("Code under planner/, interfaces/, sim/, adapters/, eval/ or research/generator "
                                 "changed during the comparison; the two candidates are not comparable")
    except BaseException as error:
        mark(folder, manifest, "interrupted" if isinstance(error, KeyboardInterrupt) else "failed", repr(error))
        print(f"Run not complete ({type(error).__name__}). Finished candidates are kept: resume with\n"
              f"  python3 research/generator/bench/regression.py --resume {folder} --jobs {args.jobs}"
              + (" --record --artifact-dir <dir>" if args.record else ""), file=sys.stderr, flush=True)
        raise

    manifest["libraries"] = [{**lib, "external": False} for r in reports.values() for lib in r["libraries"]]
    manifest["candidates"] = {name: {"summary": r["summary"],
                                    "libraries": [lib["sha256"] for lib in r["libraries"]]}
                              for name, r in reports.items()}
    if any(r["git"]["commit"] != manifest["git"]["commit"] for r in reports.values()):
        mark(folder, manifest, "failed", "Suite commit differs from the paired comparison")
        raise ValueError("Suite commit differs from the paired comparison")
    manifest["status"] = "complete"
    timing = timing_context(contexts, {name: c.get("jobs") for name, c in contexts.items()})
    data = assemble(manifest, generation_hash, expected, reports, records, planned=planned, official=args.record,
                    labels=labels, training=training, timing=timing, resumed=resumed)
    if args.record:
        problems = git_problems() + provenance.official_problems(manifest)
        if (problems or provenance.git_state()["commit"] != manifest["git"]["commit"]
                or plan["inputs"] != provenance.input_files()
                or any(r["inputs"] != plan["inputs"] for r in reports.values())
                or provenance.sha256(REGISTRY) != manifest["inputs"][str(REGISTRY.relative_to(ROOT))]):
            mark(folder, manifest, "failed", "repository or benchmark inputs changed")
            raise ValueError("Repository or benchmark inputs changed during the comparison: " + "; ".join(problems))
        if any(r["summary"]["errors"] for r in reports.values()):
            mark(folder, manifest, "failed", "evaluation errors")
            raise ValueError("Repair evaluation errors before recording the comparison")
        manifest["artifacts"] = {
            name: run_artifacts.pack(args.artifact_dir, {**report, "run_id": manifest["run_id"] + "-" + short},
                                     folder / name / "suite", concrete)
            for short, (name, report) in zip(("quintic", "mlp"), reports.items())
        }
    comparison = dump(folder / "comparison.json", data)
    manifest["comparison_sha256"] = provenance.sha256(comparison)
    files = {"comparison.json": comparison, "report.md": write_summary(folder, data)}
    if args.record:
        dest = provenance.record(manifest, files, f"{selected}/{planned} cặp đã đối chiếu")
        print(f"Recorded: {dest}", flush=True)
    provenance.write(manifest, folder)
    publish_dashboard(folder, data)
    print(f"Dashboard: {folder / 'dashboard' / 'index.html'}", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as error:
        for output in (error.stdout, error.stderr):
            if output:
                print(output.decode(errors="replace"), file=sys.stderr, end="")
        raise SystemExit(error.returncode) from error
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
