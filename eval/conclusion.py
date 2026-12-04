"""Chấm requirement theo phạm vi cột Kiểm chứng của SRS. Lỗi ngoài phạm vi được ghi để tra cứu."""

from eval import credibility, severity

BLOCKED = "Không đạt"
NOT_APPROVED = "Không đạt quy định"
NO_BLOCKER = "Đạt trong phạm vi đã thử"
INCONCLUSIVE = "Không kết luận được"
LEVELS = (severity.BLOCKER, severity.MAJOR, severity.MINOR)


def _row(level, requirement, run, *, first_fail_s=None, value=None, limit="", text=""):
    return {"level": level, "requirement": requirement,
            "safety_goals": severity.safety_goals(requirement), "case": run.get("case"),
            "profile": run.get("profile"), "seed": run.get("seed"), "first_fail_s": first_fail_s,
            "value": value, "limit": limit, "text": text, "mcap": run.get("mcap"), "rerun": run.get("rerun"),
            "over_sight_share": _over_sight(run)}


def _over_sight(run) -> float:
    return float((run.get("result") or {}).get("info", {}).get("over_sight_share", 0.0))


def _level(requirement: str) -> str | None:
    try:
        return severity.level(requirement)
    except KeyError:
        return severity.BLOCKER  # Requirement chưa có trong đặc tả vẫn hiện dưới mức BLOCKER.


level_of = _level


def run_failures(run: dict) -> tuple[list[dict], list[dict], list[str]]:
    if run.get("execution"):
        return [_row(severity.BLOCKER, severity.EXECUTION_FAULT, run, text=run["execution"])], [], []
    if run.get("error"):
        return [], [], [f"Lỗi bên chấm: {run['error']}"]
    result = run["result"]
    scope = None if run.get("scope") is None else set(run["scope"])
    inside, outside, not_judged = [], [], []
    for c in result["criteria"]:
        if not c["applicable"] or c["passed"]:
            continue
        level = _level(c["id"])
        if level is None:
            continue
        row = _row(level, c["id"], run, first_fail_s=c.get("first_fail_s"), value=c["value"],
                   limit=c["limit"], text=c["metric"])
        (inside if scope is None or c["id"] in scope else outside).append(row)
    issues = result.get("issues")
    if issues is None:  # Hồ sơ cũ chỉ có case_failures; chuyển sang định dạng issues để đọc chung.
        issues = [{"kind": "requirement", "requirement": None, "text": t, "first_fail_s": None}
                  for t in result.get("case_failures", [])]
    for issue in issues:
        if issue["kind"] == "not_judged":
            not_judged.append(issue["text"])
        elif issue["kind"] == "execution":
            inside.append(_row(severity.BLOCKER, severity.EXECUTION_FAULT, run,
                               first_fail_s=issue.get("first_fail_s"), text=issue["text"]))
        else:
            requirement = issue.get("requirement") or "?"
            inside.append(_row(_level(requirement) if requirement != "?" else severity.BLOCKER,
                               requirement, run, first_fail_s=issue.get("first_fail_s"), text=issue["text"]))
    return inside, outside, not_judged


def system_failures(run: dict) -> list[dict]:
    """Trượt cấp hệ thống được báo riêng với kết luận của planner."""
    if run.get("execution") or run.get("error"):
        return []
    return [{"requirement": s["requirement"], "case": run.get("case"), "profile": run.get("profile"),
             "seed": run.get("seed"), "first_fail_s": s.get("first_fail_s"), "text": s["text"],
             "mcap": run.get("mcap")} for s in (run.get("result") or {}).get("system", [])]


def b0_failures(b0: dict) -> list[dict]:
    run = {"case": "B0", "profile": None, "seed": None}
    return [_row(severity.BLOCKER, c["id"], run, text=f"{c.get('title', '')}: {c['detail']}".strip(": "))
            for c in b0["checks"] if c["status"] == "fail" and c["level"] in ("C1", "C2")]


def verdict_for(levels: set[str], *, incomplete: bool) -> str:
    if severity.BLOCKER in levels:
        return BLOCKED
    if severity.MAJOR in levels:
        return NOT_APPROVED
    return INCONCLUSIVE if incomplete else NO_BLOCKER


def conclude(runs: list[dict], b0: dict | None = None, *, planned_runs: int | None = None) -> dict:
    failures = b0_failures(b0) if b0 else []
    outside, not_judged, system = [], [], []
    for run in runs:
        system += system_failures(run)
        i, o, n = run_failures(run)
        failures += i
        outside += o
        not_judged += [{"case": run.get("case"), "seed": run.get("seed"), "text": t} for t in n]
    errors = sum(bool(r.get("error")) for r in runs)
    missing = max(0, planned_runs - len(runs)) if planned_runs is not None else 0
    incomplete = bool(errors or missing or (not runs and (planned_runs is not None or b0 is None)))
    verdict = verdict_for({f["level"] for f in failures}, incomplete=incomplete)
    order = {lv: i for i, lv in enumerate(LEVELS)}
    failures.sort(key=lambda f: (order[f["level"]], f["requirement"], str(f["case"]), f["seed"] or 0))
    return {"verdict": verdict, "verdict_passed": verdict == NO_BLOCKER,
            "integrable": None if b0 is None else bool(b0["integrable"]),
            "b0_blocked": bool(b0 and b0["blocked"]),
            "runs": len(runs),
            "errors": errors, "missing_runs": missing,
            "counts": {lv: sum(f["level"] == lv for f in failures) for lv in LEVELS},
            "over_sight_runs": sum(_over_sight(r) > 0 for r in runs),
            "failures": failures, "out_of_scope": outside, "not_judged": not_judged,
            "system_failures": system, "system_failed_runs": len({(f["case"], f["seed"]) for f in system})}


def _fmt(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4g}"
    return str(value)


def markdown(c: dict, planner: str = "", simulator: str | None = None) -> list[str]:
    integrable = {None: "chưa chạy B0", True: "có", False: "không"}[c["integrable"]]
    lines = [f"# Kết luận: {c['verdict']}", ""]
    if planner:
        lines.append(f"- Planner: {planner}")
    lines.append(f"- Simulator: {credibility.simulator_text() if simulator is None else simulator}")
    lines += [f"- Tích hợp được: {integrable}",
              f"- Đã chạy: {c['runs']} lần chạy; trượt BLOCKER {c['counts']['BLOCKER']}, "
              f"MAJOR {c['counts']['MAJOR']}, MINOR {c['counts']['MINOR']}"
              + (f"; {len(c['not_judged'])} ca không được chấm" if c["not_judged"] else ""),
              "- Kết luận chỉ đúng trong phạm vi đã thử, không phải bằng chứng an toàn "
              "(Software Qualification Test Specification 3)."]
    if c.get("errors") or c.get("missing_runs"):
        lines.append(f"- Lỗi bên chấm: {c['errors']} lần chạy. Chưa chạy: {c['missing_runs']} lần.")
    if c.get("system_failures"):
        lines.append(f"- Trượt cấp hệ thống: {len(c['system_failures'])} lỗi ở "
                     f"{c['system_failed_runs']} lần chạy; không tính vào kết luận của planner.")
    if c.get("over_sight_runs"):
        flagged = sum(f.get("over_sight_share", 0) > 0 for f in c["failures"])
        lines.append(f"- LCC lái quá tốc độ theo tầm nhìn (Software Qualification Test Specification 4.7): "
                     f"{c['over_sight_runs']} lần chạy; {flagged} lỗi trượt nằm trong các lần đó.")
    if c["b0_blocked"]:
        lines.append("- B0 trượt C1 hoặc C2: không chạy bộ khác.")
    head = ("| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | "
            "Quá tầm nhìn | Chi tiết | MCAP |")
    for level in LEVELS:
        rows = [f for f in c["failures"] if f["level"] == level]
        if not rows:
            continue
        lines += ["", f"## Trượt {level}", "", head, "|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in rows:
            lines.append(f"| {f['requirement']} | {', '.join(f['safety_goals']) or '—'} | {_fmt(f['case'])} | "
                         f"{_fmt(f['profile'])} | {_fmt(f['seed'])} | {_fmt(f['first_fail_s'])} | "
                         f"{_fmt(f['value'])} | {f['limit'] or '—'} | "
                         f"{format(f.get('over_sight_share', 0), '.0%') if f.get('over_sight_share') else '—'} | "
                         f"{f['text'].replace('|', '/')} | {f['mcap'] or '—'} |")
    if c["not_judged"]:
        lines += ["", "## Ca không được chấm", "", "| Ca | Seed | Lý do |", "|---|---|---|"]
        lines += [f"| {n['case']} | {_fmt(n['seed'])} | {n['text'].splitlines()[0].replace('|', '/')} |"
                  for n in c["not_judged"]]
    if c.get("system_failures"):
        lines += ["", "## Trượt cấp hệ thống", "",
                  "| Mã kiểm tra | Ca | Profile | Seed | Trượt đầu tiên [s] | Chi tiết | MCAP |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| {f['requirement']} | {_fmt(f['case'])} | {_fmt(f['profile'])} | {_fmt(f['seed'])} | "
                  f"{_fmt(f['first_fail_s'])} | {f['text'].replace('|', '/')} | {f['mcap'] or '—'} |"
                  for f in c["system_failures"]]
    if c["out_of_scope"]:
        lines += ["", "## Trượt ngoài phạm vi chấm của ca (thông tin, không tính vào kết luận)", "",
                  "| Mức | Requirement | Ca | Seed | Giá trị | Ngưỡng |", "|---|---|---|---|---|---|"]
        lines += [f"| {f['level']} | {f['requirement']} | {_fmt(f['case'])} | {_fmt(f['seed'])} | "
                  f"{_fmt(f['value'])} | {f['limit'] or '—'} |" for f in c["out_of_scope"]]
    return lines
