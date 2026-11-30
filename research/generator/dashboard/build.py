"""Static, printable SIL regression comparison. Input is comparison.json from bench/regression.py."""

import argparse
from collections import Counter
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
CANDIDATES = ("quintic_duration", "qp_jerk_admm_mlp_warmstart")
LABELS = ("Quintic", "QP + MLP Warmstart")
COLORS = ("#216ca5", "#b45030")
STATUSES = ("passed", "failed", "not_judged", "execution", "error")
STRINGS = {
    "vi": {
        "title": "So sánh generator T7", "draft": "NHÁP", "official": "CHÍNH THỨC",
        "empty": "Chưa có kết quả regression ghép cặp.",
        "run": "Lần chạy", "coverage": "Cặp đã kiểm / kế hoạch",
        "suite": "Kết luận suite", "passed": "Đạt", "failed": "Trượt",
        "not_judged": "Chưa kết luận", "execution": "Lỗi thực thi", "error": "Lỗi đánh giá",
        "pair_matrix": "Trạng thái của từng cặp", "both_passed": "Cùng đạt", "both_failed": "Cùng trượt",
        "only_base_passed": "Chỉ Quintic đạt", "only_candidate_passed": "Chỉ QP + MLP Warmstart đạt",
        "other_pair": "Có ca chưa chấm hoặc lỗi", "b0": "B0 · Conformance", "integrable": "Tích hợp được",
        "yes": "Có", "no": "Không", "active": "Cặp có LCC lái ở cả hai lượt",
        "active_note": "Mỗi lượt trong nhóm này có ít nhất một chu kỳ LCC lái.",
        "timing_note": "Thời gian tính p99 gồm chi phí SIL adapter và cả hai planner khi chạy cùng ca.",
        "fallback_note": "Telemetry fallback tắt trong lần đo. Tần suất fallback chưa có dữ liệu.",
        "performance": "Chỉ số trên các cặp có đủ dữ liệu",
        "metric": "Chỉ số", "pairs": "Số cặp", "delta": "Trung vị Δ",
        "median": "Trung vị", "spread": "Phân bố Δ",
        "definition": "Δ = QP + MLP Warmstart − Quintic, tính riêng cho từng cặp.",
        "distribution": "Mỗi điểm là một cặp. Đường thẳng đứng đánh dấu Δ = 0.",
        "groups": "Kết quả theo vehicle profile và loop", "profile": "Vehicle profile", "loop": "Loop",
        "changes": "Thay đổi kết quả theo requirement",
        "requirement": "Requirement", "resolved": "Hết trượt", "introduced": "Trượt mới", "shared": "Cùng trượt",
        "requirement_note": "So sánh theo cặp có kết quả đánh giá cho cả hai generator.",
        "unchanged": "Các cặp đã đánh giá không có requirement trượt trong phạm vi chấm.",
        "manifest": "SHA-256 của concrete manifest", "open": "Vòng hở", "closed": "Vòng kín",
        "language": "English",
        "training": "Theo dữ liệu huấn luyện của MLP", "unseen": "Chưa thấy khi huấn luyện",
        "seen": "Đã thấy khi huấn luyện", "unknown": "Không rõ", "all_pairs": "Mọi cặp",
        "training_note": "Nhãn theo hồ sơ huấn luyện ghi cạnh trọng số: unseen là cặp không trùng kịch bản huấn luyện "
                         "hay chọn epoch ở mức cùng ca, cùng anchor hoặc cùng hình học (đường chỉ có đoạn thẳng "
                         "tính là đã thấy). Cặp thiếu hồ sơ là unknown và không bao giờ được tính là unseen.",
        "training_missing": "Không dùng được hồ sơ huấn luyện", "level": "Mức trùng",
        "timing_ok": "Thời gian tính đo ở hai thời điểm; probe máy tương đương nhưng chỉ để tham khảo.",
        "timing_bad": "Thời gian tính của hai ứng viên KHÔNG so sánh được: đo ở hai thời điểm, máy khác tải",
        "resumed": "Ứng viên dùng lại từ lần chạy trước", "system": "Trượt cấp hệ thống (ADAS-LE), không tính vào planner",
        "pairs_with_system": "Cặp có trượt cấp hệ thống",
        "PP-SWR-070": "DLC nhỏ nhất", "PP-SWR-068": "Gia tốc ngang",
        "PP-SWR-069": "Jerk ngang", "PP-SWR-050": "Lệch ngang của path 0–1 s, lớn nhất", "PP-SWR-016": "Thời gian tính p99",
    },
    "en": {
        "title": "T7 generator comparison", "draft": "DRAFT", "official": "OFFICIAL",
        "empty": "Paired regression results are pending.",
        "run": "Run", "coverage": "Verified pairs / planned",
        "suite": "Suite verdict", "passed": "Passed", "failed": "Failed",
        "not_judged": "Not judged", "execution": "Execution fault", "error": "Evaluation error",
        "pair_matrix": "Paired outcomes", "both_passed": "Both passed", "both_failed": "Both failed",
        "only_base_passed": "Only Quintic passed", "only_candidate_passed": "Only QP + MLP Warmstart passed",
        "other_pair": "Not judged or errored", "b0": "B0 · Conformance", "integrable": "Integrable",
        "yes": "Yes", "no": "No", "active": "Pairs with LCC driving in both runs",
        "active_note": "Each run in this subset has at least one LCC driving cycle.",
        "timing_note": "Planner timing p99 includes the SIL adapter and both planners when run together.",
        "fallback_note": "Fallback telemetry was disabled for measurement. Fallback frequency is unavailable.",
        "performance": "Metrics with values for both generators",
        "metric": "Metric", "pairs": "Pairs", "delta": "Median Δ",
        "median": "Median", "spread": "Distribution of Δ",
        "definition": "Δ = QP + MLP Warmstart − Quintic, calculated within each pair.",
        "distribution": "Each dot is one pair. The vertical line marks Δ = 0.",
        "groups": "Results by vehicle profile and loop", "profile": "Vehicle profile", "loop": "Loop",
        "changes": "Requirement outcomes across pairs",
        "requirement": "Requirement", "resolved": "Resolved", "introduced": "New failures", "shared": "Failed both",
        "requirement_note": "Counts use pairs with evaluation results for both generators.",
        "unchanged": "No evaluated pair failed an in-scope requirement.",
        "manifest": "Concrete manifest SHA-256", "open": "Open loop", "closed": "Closed loop",
        "language": "Tiếng Việt",
        "training": "By MLP training data", "unseen": "Unseen in training",
        "seen": "Seen in training", "unknown": "Unknown", "all_pairs": "All pairs",
        "training_note": "Labels follow the training provenance stored next to the weights: unseen means the pair matches "
                         "no training or epoch-selection scenario at exact-case, anchor or geometry level (roads "
                         "with straight segments only count as seen). A pair without provenance is unknown and is "
                         "never counted as unseen.",
        "training_missing": "Training provenance unavailable", "level": "Overlap level",
        "timing_ok": "Compute time was measured at two different times; the machine probes agree but the numbers stay indicative.",
        "timing_bad": "Compute times of the two candidates are NOT comparable: measured at different times under different load",
        "resumed": "Candidate reused from an earlier run", "system": "System-level failures (ADAS-LE), not counted for the planner",
        "pairs_with_system": "Pairs with a system-level failure",
        "PP-SWR-070": "Minimum DLC", "PP-SWR-068": "Lateral acceleration",
        "PP-SWR-069": "Lateral jerk", "PP-SWR-050": "Maximum path offset from lane center, 0–1 s", "PP-SWR-016": "Planner timing p99",
    },
}

STYLE = """
:root{color-scheme:light;--ink:#18252e;--muted:#536371;--line:#d6dfe5;--bg:#f4f7f8;--paper:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:1rem/1.5 system-ui,sans-serif}
main{max-width:72rem;margin:auto;padding:3rem 2rem}
header{border-top:6px solid #216ca5;margin-bottom:1.5rem;padding-top:1rem}
header a{float:right;color:#216ca5;text-underline-offset:3px}
h1{font-size:clamp(2.2rem,6vw,4rem);line-height:1.05;letter-spacing:-.04em;margin:.2rem 0 .8rem}
h2{letter-spacing:-.02em;margin:0 0 .5rem}
p{margin:.4rem 0 .65rem} code{overflow-wrap:anywhere}
.flag{font-size:.8rem;color:#784021;font-weight:700;letter-spacing:.08em}
.meta,.footnote{font-size:.86rem;color:var(--muted)}
section{background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:1rem 0;padding:1.4rem;overflow:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:left;vertical-align:top;border-bottom:1px solid var(--line);padding:.55rem .65rem}
tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
thead th{font-size:.86rem;color:var(--muted);font-weight:650}
.numeric{text-align:right}
svg{display:block;min-width:8rem;width:100%;height:2.1rem}
@media(max-width:38rem){main{padding:1rem}section{padding:.85rem}}
@media print{body{background:white}main{max-width:none;padding:0}header a{display:none}section{break-inside:avoid}tr{break-inside:avoid}}
"""


def table(headers, rows):
    thead = "".join(f"<th scope='col'>{escape(str(item))}</th>" for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{thead}</tr></thead><tbody>{body}</tbody></table>"


def section(title, content):
    return f"<section><h2>{escape(title)}</h2>{content}</section>"


def verdict(data, text, lang):
    translations = {"Không đạt": "Fail", "Không đạt quy định": "Regulatory fail",
                    "Đạt trong phạm vi đã thử": "Pass within tested scope"}
    rows = []
    for name, label, color in zip(CANDIDATES, LABELS, COLORS):
        info = data["candidates"][name]
        counts = Counter(pair["results"][name]["status"] for pair in data["pairs"])
        result = info["summary"]["verdict"]
        if lang == "en":
            result = translations.get(result, result)
        version = next((v["pp_version"] for v in info["libraries"] if v["family"] == "lcc"), "")
        caption = (f"<strong style='color:{color}'>{label}</strong><br><code>{name}</code>"
                   f"<br><small class='meta'>{escape(version or '')}</small>")
        rows.append([caption, escape(result), *(counts[s] for s in STATUSES)])
    return table(["Generator", text["suite"], *(text[s] for s in STATUSES)], rows)


def fmt(value):
    return f"{value:.4g}"


def distribution(points, unit):
    values = [value for value, _ in points]
    limit = max(abs(v) for v in values) or 1
    dots = []
    for i, (value, pair) in enumerate(sorted(points, key=lambda point: point[0])):
        title = escape(f"{pair['case']} · seed {pair['seed']} · {pair['profile']} · Δ {fmt(value)} {unit}")
        dots.append(f'<circle cx="{100 + 94 * value / limit:.1f}" cy="{7 + i % 5 * 5}" r="1.6">'
                    f"<title>{title}</title></circle>")
    tooltip = f"{fmt(min(values))} … {fmt(max(values))} {unit}"
    return (f'<svg viewBox="0 0 200 34" role="img" aria-label="{escape(tooltip)}">'
            f'<title>{escape(tooltip)}</title><path d="M100 0v34" stroke="#83939f" />'
            f'<g fill="#216ca5" fill-opacity=".35">{"".join(dots)}</g></svg>')


def timing_warning(data):
    """Chỉ số thời gian tính không so sánh được khi hai ứng viên đo ở hai thời điểm khác tải máy."""
    timing = data.get("timing")
    return {"PP-SWR-016"} if timing and not timing.get("comparable") else set()


def performance(metrics, runs, text, warn=()):
    rows = []
    for rid, (label, unit) in metrics.items():
        available = []
        for pair in runs:
            a, b = (pair["results"][name]["metrics"].get(rid) for name in CANDIDATES)
            if a is not None and b is not None:
                available.append((a, b, pair))
        mark = " ⚠" if rid in warn else ""
        metric = f"{escape(text.get(rid, label))} [{escape(unit)}]{mark}<br><small>{escape(rid)}</small>"
        if not available:
            rows.append([metric, 0, "—", "—", "—", "—"])
            continue
        a, b, _ = zip(*available)
        delta = [(y - x, p) for x, y, p in available]
        rows.append([metric, len(available), fmt(median(a)), fmt(median(b)),
                     fmt(median(v for v, _ in delta)), distribution(delta, unit)])
    return (f'<p class="footnote">{text["definition"]} {text["distribution"]} {text["timing_note"]}</p>'
            + table([text["metric"], text["pairs"], *(f"{label} · {text['median']}" for label in LABELS),
                     text["delta"], text["spread"]], rows))


def b0(data, text):
    rows = []
    for name, label in zip(CANDIDATES, LABELS):
        check = data["candidates"][name].get("b0")
        if check:
            levels = [text["passed" if check["levels"][key] == "pass" else "failed"] for key in ("C1", "C2", "C3")]
            rows.append([label, *levels, text["yes" if check["integrable"] else "no"]])
        else:
            rows.append([label, "—", "—", "—", "—"])
    return table(["Generator", "C1", "C2", "C3", text["integrable"]], rows)


def pair_outcomes(pairs, text):
    groups = {("passed", "passed"): "both_passed", ("failed", "failed"): "both_failed",
              ("passed", "failed"): "only_base_passed", ("failed", "passed"): "only_candidate_passed"}
    counts = Counter(tuple(pair["results"][name]["status"] for name in CANDIDATES) for pair in pairs)
    keys = list(groups)
    labels = [text[groups[k]] for k in keys] + [text["other_pair"]]
    row = [counts[k] for k in keys] + [sum(n for k, n in counts.items() if k not in groups)]
    return table(labels, [row])


def groups(data, text):
    counts = {}
    for pair in data["pairs"]:
        key = (pair["profile"], pair["loop"])
        group = counts.setdefault(key, {name: Counter() for name in CANDIDATES})
        for name in CANDIDATES:
            group[name][pair["results"][name]["status"]] += 1
    rows = []
    for (profile, loop), group in sorted(counts.items()):
        cells = [escape(profile), escape(text.get(loop, loop)), sum(group[CANDIDATES[0]].values())]
        for name in CANDIDATES:
            cells.append(" · ".join(f'{text[status]} {group[name][status]}' for status in STATUSES if group[name][status]))
        rows.append(cells)
    return table([text["profile"], text["loop"], text["pairs"], *LABELS], rows)


def requirements(data, text):
    ceased, new, both = Counter(), Counter(), Counter()
    left, right = CANDIDATES
    for pair in data["pairs"]:
        a, b = pair["results"][left], pair["results"][right]
        if a["status"] not in ("passed", "failed") or b["status"] not in ("passed", "failed"):
            continue
        x, y = set(a["requirements"]), set(b["requirements"])
        ceased.update(x - y)
        new.update(y - x)
        both.update(x & y)
    ids = sorted(ceased.keys() | new.keys() | both.keys())
    if not ids:
        return f'<p>{text["unchanged"]}</p>'
    rows = [[escape(rid), ceased[rid], new[rid], both[rid]] for rid in ids]
    return (f'<p class="footnote">{text["requirement_note"]}</p>'
            + table([text[k] for k in ("requirement", "resolved", "introduced", "shared")], rows))


def status_counts(pairs, text):
    rows = []
    for name, label, color in zip(CANDIDATES, LABELS, COLORS):
        counts = Counter(pair["results"][name]["status"] for pair in pairs)
        rows.append([f"<strong style='color:{color}'>{label}</strong>", *(counts[s] for s in STATUSES)])
    return table(["Generator", *(text[s] for s in STATUSES)], rows)


def training(data, text):
    info = data.get("training_overlap") or {}
    pairs = data["pairs"]

    def label_of(pair):
        return (pair.get("training") or {}).get("label", "unknown")

    parts = [f'<p class="footnote">{text["training_note"]}</p>']
    if not info.get("available"):
        parts.append(f'<p><strong>{text["training_missing"]}</strong>: {escape(str(info.get("reason")))}</p>')
    levels = Counter((pair.get("training") or {}).get("level") for pair in pairs)
    parts.append(table([text["level"], text["pairs"]],
                       [[escape(str(k or "—")), v] for k, v in sorted(levels.items(), key=lambda i: str(i[0]))]))
    for key, title in (("unseen", "unseen"), ("seen", "seen"), (None, "all_pairs"), ("unknown", "unknown")):
        subset = pairs if key is None else [p for p in pairs if label_of(p) == key]
        if key == "unknown" and not subset:
            continue
        block = f'<h3>{text[title]} · {len(subset)}</h3>'
        if subset:
            block += status_counts(subset, text) + pair_outcomes(subset, text)
            if key != "unknown":
                block += performance(data["metrics"], subset, text, timing_warning(data))
        parts.append(block)
    return "".join(parts)


def timing_block(data, text):
    timing = data.get("timing")
    if not timing:
        return ""
    if timing.get("comparable"):
        note = text["timing_ok"]
    else:
        note = f'{text["timing_bad"]} ({escape("; ".join(timing.get("reasons", [])))}).'
    probes = ", ".join(f"{escape(n)} {v:.1f} ms" for n, v in (timing.get("probe_median_ms") or {}).items() if v)
    return f'<p class="footnote">{note} Probe: {probes}</p>'


def system_block(data, text):
    rows = []
    for name, label in zip(CANDIDATES, LABELS):
        ids = Counter(rid for pair in data["pairs"] for rid in pair["results"][name].get("system") or [])
        rows.append([label, sum(1 for pair in data["pairs"] if pair["results"][name].get("system")),
                     escape(", ".join(f"{k} ×{v}" for k, v in sorted(ids.items())) or "—")])
    if not any(row[1] for row in rows):
        return ""
    return section(text["system"], table(["Generator", text["pairs_with_system"], "ADAS-LE"], rows))


def render(data, lang):
    text = STRINGS[lang]
    other = "index.en.html" if lang == "vi" else "index.html"
    lang_link = f'<a href="{other}" lang="{"en" if lang == "vi" else "vi"}">{text["language"]}</a>'
    header = f"{lang_link}<h1>{text['title']}</h1>"
    if data is None:
        body = f'<header>{header}</header><p>{text["empty"]}</p><p><code>{"</code> · <code>".join(CANDIDATES)}</code></p>'
    else:
        state = text["official"] if data["official"] else text["draft"]
        run = escape(data["run_id"])
        digest = escape(data["generation_sha256"])
        total = len(data["pairs"])
        active = [pair for pair in data["pairs"]
                  if all((result.get("lcc_driving_cycles") or 0) > 0 for result in pair["results"].values())]
        body = (f'<header>{header}<p class="flag">SIL REGRESSION · {state}</p>'
                f'<p>{text["coverage"]} <strong>{total} / {data["planned_pairs"]}</strong></p>'
                f'<p class="meta">{text["run"]} <code>{run}</code><br>'
                f'{text["manifest"]} <code>{digest}</code></p></header>'
                + section(text["suite"], verdict(data, text, lang))
                + section(text["b0"], b0(data, text))
                + section(text["training"], training(data, text))
                + section(text["pair_matrix"], pair_outcomes(data["pairs"], text))
                + section(text["performance"], performance(data["metrics"], data["pairs"], text, timing_warning(data)))
                + section(text["active"], f'<p>{len(active)} / {total} · {text["active_note"]}</p>'
                          + performance(data["metrics"], active, text, timing_warning(data)))
                + section(text["groups"], groups(data, text))
                + section(text["changes"], requirements(data, text))
                + system_block(data, text)
                + "".join(f'<p class="footnote">{text["resumed"]}: <code>{escape(n)}</code></p>'
                          for n in data.get("resumed") or [])
                + timing_block(data, text)
                + f'<p class="footnote">{text["fallback_note"]}</p>')
    return (f'<!doctype html><html lang="{lang}"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{text["title"]}</title><style>{STYLE}</style><body><main>{body}</main></body></html>\n')


def write(out, data=None):
    if data is not None and (data.get("format") not in (1, 2) or data.get("suite") != "regression"
                             or set(data.get("candidates", {})) != set(CANDIDATES)):
        raise ValueError("Expected paired SIL regression data for the two T7 candidates")
    out.mkdir(parents=True, exist_ok=True)
    # Dựng cả hai trang trước, rồi thay từng file bằng rename: lỗi giữa chừng không để lại trang dở.
    pages = [(filename, render(data, lang)) for lang, filename in (("vi", "index.html"), ("en", "index.en.html"))]
    staged = []
    try:
        for filename, html in pages:
            temp = out / f".{filename}.tmp"
            temp.write_text(html, encoding="utf-8")
            staged.append((temp, out / filename))
        for temp, final in staged:
            os.replace(temp, final)
    finally:
        for temp, _ in staged:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Build a static T7 regression dashboard from paired evidence")
    parser.add_argument("comparison", type=Path, help="comparison.json from bench/regression.py")
    parser.add_argument("--out", type=Path, help="Default: dashboard/ alongside the comparison.json")
    args = parser.parse_args()
    raw = args.comparison.read_bytes()
    data = json.loads(raw)
    if data.get("official"):
        manifest = json.loads(args.comparison.with_name("manifest.json").read_bytes())
        if (manifest.get("comparison_sha256") != sha256(raw).hexdigest()
                or manifest.get("run_id") != data["run_id"]
                or set(manifest.get("artifacts", {})) != set(CANDIDATES)):
            parser.error("Official comparison does not match its recorded manifest")
    write(args.out or args.comparison.parent / "dashboard", data)


if __name__ == "__main__":
    main()
