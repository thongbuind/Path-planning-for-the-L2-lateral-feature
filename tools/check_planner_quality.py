"""Check production C complexity and coverage for one planner build."""

import argparse
import csv
import json
import shlex
import subprocess
from pathlib import Path

CCN_LIMIT = 10
NESTING_LIMIT = 4
COVERAGE_LIMITS = {"lines": 90, "branches": 80}
CONTROL_STATEMENTS = {"IfStmt", "ForStmt", "WhileStmt", "DoStmt", "SwitchStmt"}


def nesting(node: dict, depth: int = 0) -> int:
    kind = node.get("kind")
    level = depth + (kind in CONTROL_STATEMENTS)
    children = node.get("inner", ())
    deepest = level
    for index, child in enumerate(children):
        # An else-if continues the same selection.
        else_if = (kind == "IfStmt" and node.get("hasElse") and index == len(children) - 1
                   and child.get("kind") == "IfStmt")
        deepest = max(deepest, nesting(child, depth if else_if else level))
    return deepest


def compiled_nesting(source: Path, database: Path) -> dict:
    levels = {}
    for entry in json.loads(database.read_text()):
        directory = Path(entry["directory"])
        file = (directory / entry["file"]).resolve()
        if file.suffix != ".c" or not file.is_relative_to(source):
            continue
        command = entry.get("arguments") or shlex.split(entry["command"])
        output = command.index("-o")
        command[output:output + 2] = []
        command.remove("-c")
        command[1:1] = ["-Xclang", "-ast-dump=json", "-fsyntax-only"]
        ast = json.loads(subprocess.check_output(command, cwd=directory))
        for declaration in ast["inner"]:
            if declaration["kind"] != "FunctionDecl" or "includedFrom" in declaration.get("loc", {}):
                continue
            for child in declaration.get("inner", ()):
                if child["kind"] == "CompoundStmt":
                    levels[file, declaration["name"]] = nesting(child)
    return levels


def check_complexity(source: Path, commands: Path, report: Path) -> bool:
    import lizard

    levels = compiled_nesting(source, commands)
    passed = True
    seen = set()
    with report.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(("file", "line", "function", "ccn", "nesting", "nloc", "parameters"))
        for file in sorted(source.rglob("*.c")):
            for function in lizard.analyze_file(str(file)).function_list:
                key = (file, function.name)
                seen.add(key)
                level = levels.get(key)
                ccn = function.cyclomatic_complexity
                location = file.relative_to(source)
                writer.writerow((location, function.start_line, function.name, ccn, level,
                                 function.nloc, function.parameter_count))
                if level is None or ccn > CCN_LIMIT or level > NESTING_LIMIT:
                    print(f"{location}:{function.start_line} {function.name}: CCN {ccn}, nesting {level}")
                    passed = False
    for file, name in sorted(levels.keys() - seen):
        print(f"{file.relative_to(source)}: missing Lizard result for {name}")
        passed = False
    print(f"{len(seen)} functions checked (CCN ≤ {CCN_LIMIT}, nesting ≤ {NESTING_LIMIT})")
    return passed and bool(seen)


def check_coverage(source: Path, report: Path) -> bool:
    data = json.loads(report.read_text())
    files = {Path(record["filename"]).resolve(): record["summary"]
             for export in data["data"] for record in export["files"]
             if Path(record["filename"]).resolve().is_relative_to(source)}
    missing = sorted(set(source.rglob("*.c")) - files.keys())
    for file in missing:
        print(f"Missing coverage for {file.relative_to(source)}")
    passed = bool(files) and not missing
    for metric, limit in COVERAGE_LIMITS.items():
        count = sum(summary[metric]["count"] for summary in files.values())
        covered = sum(summary[metric]["covered"] for summary in files.values())
        percent = 100 * covered / count if count else 0
        print(f"{metric}: {percent:.2f}% ({covered}/{count}, minimum {limit}%)")
        passed = passed and count > 0 and 100 * covered >= limit * count
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    checks = parser.add_subparsers(dest="check", required=True)
    complexity = checks.add_parser("complexity")
    complexity.add_argument("source", type=Path)
    complexity.add_argument("commands", type=Path)
    complexity.add_argument("report", type=Path)
    coverage = checks.add_parser("coverage")
    coverage.add_argument("source", type=Path)
    coverage.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.check == "complexity":
        passed = check_complexity(args.source.resolve(), args.commands, args.report)
    else:
        passed = check_coverage(args.source.resolve(), args.report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
