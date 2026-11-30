"""Chạy hai generator T7 trên cùng concrete manifest của regression SIL."""

import argparse
from collections import Counter
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from quick import OUT, REGISTRY, ROOT, cmake_of
import slots

from eval import generate, provenance, run_artifacts, suite, sweep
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


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    return path


def read(path):
    return json.loads(path.read_bytes())


def official_preflight(manifest):
    provenance.preflight(manifest)
    changes = subprocess.check_output(
        ["git", "status", "--porcelain", "--", "research/generator"], cwd=ROOT, text=True)
    if changes:
        raise SystemExit("Not an official run: commit the changes in research/generator first")


def records_at(folder, expected, generation_hash, name):
    report = read(folder / "manifest.json")
    if report["target"] != SUITE or report["generation"]["sha256"] != generation_hash:
        raise ValueError(f"{name}: suite used a different concrete manifest")
    library = next((lib for lib in report["libraries"] if lib["family"] == "lcc"), None)
    if not library or library["build"].get("t7") != name or library["build"].get("t7_telemetry"):
        raise ValueError(f"{name}: LCC library does not identify the requested generator and build")
    summary = report["summary"]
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
        return {"status": "error", "detail": row["error"], "requirements": [], "metrics": {}}
    if "execution" in row:
        return {"status": "execution", "detail": row["execution"], "requirements": [], "metrics": {}}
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
    return {"status": status, "requirements": requirements, "metrics": metrics,
            "lcc_driving_cycles": result.get("info", {}).get("lcc_driving_cycles"),
            "lcc_requested_cycles": result.get("info", {}).get("lcc_requested_cycles")}


def assemble(manifest, generation_hash, expected, reports, candidates, *, planned, official):
    base, candidate = dashboard.CANDIDATES
    runs = []
    for (case, seed), (profile, loop) in expected.items():
        key = (case, seed)
        left_hash, left = candidates[base][key]
        right_hash, right = candidates[candidate][key]
        if left_hash and right_hash and left_hash != right_hash:
            raise ValueError(f"Resolved case hash differs for {key}")
        runs.append({"case": case, "seed": seed, "profile": profile, "loop": loop,
                     "results": {base: left, candidate: right}})
    return {"format": 1, "suite": SUITE, "run_id": manifest["run_id"],
            "commit": manifest["git"]["commit"], "official": official,
            "generation_sha256": generation_hash, "planned_pairs": planned,
            "metrics": TARGETS,
            "fallback_telemetry": False,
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


def rebuild_draft(folder):
    manifest = read(folder / "manifest.json")
    if manifest["kind"] != "generator-pair" or manifest.get("artifacts"):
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
    data = assemble(manifest, generation_hash, expected, reports, records,
                    planned=manifest["paired"]["planned"], official=False)
    comparison = dump(folder / "comparison.json", data)
    manifest["comparison_sha256"] = provenance.sha256(comparison)
    manifest["status"] = "complete"
    provenance.write(manifest, folder)
    write_summary(folder, data)
    publish_dashboard(folder, data)


def publish_dashboard(folder, data):
    dashboard.write(folder / "dashboard", data)
    if len(data["pairs"]) == data["planned_pairs"]:
        dashboard.write(ROOT / "research/generator/dashboard", data)


def write_summary(folder, data):
    lines = ["# So sánh generator T7 trên regression SIL", "",
             f"- Hồ sơ `{data['run_id']}`",
             f"- Concrete manifest SHA-256 `{data['generation_sha256']}`",
             f"- Cặp đã đối chiếu {len(data['pairs'])}/{data['planned_pairs']}", "",
             "| Generator | Kết luận suite | Đạt | Trượt | Chưa kết luận | Lỗi thực thi | Lỗi đánh giá |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for name, report in data["candidates"].items():
        count = Counter(pair["results"][name]["status"] for pair in data["pairs"])
        verdict = report["summary"]["verdict"]
        cells = [str(count[key]) for key in ("passed", "failed", "not_judged", "execution", "error")]
        lines.append(f"| `{name}` | {verdict} | " + " | ".join(cells) + " |")
    path = folder / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Pair the two T7 generators on complete SIL regression")
    parser.add_argument("--jobs", type=int, default=1, help="Concurrent SIL workers within the lab slot limit")
    parser.add_argument("--plan-only", action="store_true", help="Count cases and pairs without build or SIL")
    parser.add_argument("--max-runs", type=int, help="Draft run of the same manifest prefix for both generators")
    parser.add_argument("--assemble", type=Path, help="Rebuild the comparison from a completed draft run")
    parser.add_argument("--concrete", type=Path, help="Reuse a concrete manifest matching the current regression plan")
    parser.add_argument("--out", type=Path, help="New output directory (default: unique directory in build/lab/regression)")
    parser.add_argument("--record", action="store_true", help="Record a complete pair from a clean working tree")
    parser.add_argument("--artifact-dir", type=Path, help="Shared directory for the two official suite archives")
    args = parser.parse_args()
    if args.assemble:
        if args.record or args.plan_only or args.max_runs is not None or args.out is not None or args.concrete:
            parser.error("--assemble rebuilds an existing draft comparison in place")
        rebuild_draft(args.assemble)
        return 0
    if not 1 <= args.jobs <= slots.total():
        parser.error(f"--jobs must be between 1 and {slots.total()}")
    if args.max_runs is not None and (args.max_runs < 1 or args.record):
        parser.error("--max-runs must be positive and cannot be combined with --record")
    if args.record and not args.artifact_dir:
        parser.error("--record requires --artifact-dir")

    configs = {name: {**cmake_of(name), "Python3_EXECUTABLE": sys.executable} for name in dashboard.CANDIDATES}
    plan = generate.plan(SUITE)
    planned = len(plan["runs"])
    selected = min(planned, args.max_runs) if args.max_runs is not None else planned
    print(f"{SUITE}: {len(plan['cases'])} concrete cases, {selected}/{planned} runs per generator", flush=True)
    if args.plan_only:
        return 0
    if selected != planned and not args.concrete:
        plan["runs"] = plan["runs"][:selected]
        chosen = {run["case"] for run in plan["runs"]}
        plan["cases"] = [case for case in plan["cases"] if case["id"] in chosen]
    manifest = provenance.make("generator-pair", SUITE, {"jobs": args.jobs, "cmake": configs})
    manifest["inputs"][str(REGISTRY.relative_to(ROOT))] = provenance.sha256(REGISTRY)
    if args.record:
        official_preflight(manifest)
        run_artifacts.prepare_store(args.artifact_dir)
    if args.out is None:
        root = OUT / SUITE
        root.mkdir(parents=True, exist_ok=True)
        folder = Path(tempfile.mkdtemp(prefix="paired-", dir=root))
    else:
        folder = args.out.resolve()
        folder.mkdir(parents=True, exist_ok=False)
    print(f"Regression output: {folder}", flush=True)

    with slots.hold(args.jobs, "paired regression"):
        if args.concrete:
            concrete = args.concrete.resolve()
            plan = verify_concrete(concrete, plan)
        else:
            concrete = generate.materialize(plan, folder / "concrete")
        generation_hash = provenance.sha256(concrete)
        manifest["generation"] = {"manifest": str(concrete), "sha256": generation_hash, "definition": plan["definition"]}
        manifest["paired"] = {"planned": planned, "selected": selected, "partial": selected != planned}
        dump(folder / "manifest.json", {**manifest, "status": "running"})
        expected = expected_runs(plan, selected)
        reports, records = {}, {}
        for name, config in configs.items():
            candidate = folder / name
            library = sweep._build(sweep.CalSet(name, {}, tuple(config.items())), candidate, source=sweep.LAB_DIR)
            suite_dir = candidate / "suite"
            command = [sys.executable, "-m", "eval.suite", str(concrete), "--planner", str(library),
                       "--out", str(suite_dir), "--jobs", str(args.jobs), "--continue-after-b0", "--mcap", "none"]
            if args.concrete and selected < planned:
                command += ["--max-runs", str(selected)]
            completed = subprocess.run(command, cwd=ROOT)
            if completed.returncode not in (0, 1) or not (suite_dir / "generation.json").is_file():
                raise ValueError(f"{name}: SIL suite did not finish")
            reports[name], records[name] = records_at(suite_dir, expected, generation_hash, name)
        if provenance.sha256(concrete) != generation_hash:
            raise ValueError("Concrete manifest changed during the comparison")
        # Kiểm lại cả hash của từng XOSC và XODR sau khi hai generator đã chạy.
        suite.verify_manifest(concrete)

    manifest["libraries"] = [{**lib, "external": False} for r in reports.values() for lib in r["libraries"]]
    manifest["candidates"] = {name: {"summary": r["summary"],
                                    "libraries": [lib["sha256"] for lib in r["libraries"]]}
                              for name, r in reports.items()}
    if any(r["git"]["commit"] != manifest["git"]["commit"] for r in reports.values()):
        raise ValueError("Suite commit differs from the paired comparison")
    manifest["status"] = "complete"
    data = assemble(manifest, generation_hash, expected, reports, records, planned=planned, official=args.record)
    if args.record:
        official_preflight(manifest)
        if (provenance.git_state()["commit"] != manifest["git"]["commit"]
                or plan["inputs"] != provenance.input_files()
                or any(r["inputs"] != plan["inputs"] for r in reports.values())
                or provenance.sha256(REGISTRY) != manifest["inputs"][str(REGISTRY.relative_to(ROOT))]):
            raise ValueError("Repository or benchmark inputs changed during the comparison")
        if any(r["summary"]["errors"] for r in reports.values()):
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
