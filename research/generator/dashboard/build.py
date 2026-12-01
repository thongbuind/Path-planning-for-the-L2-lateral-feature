"""Static, printable SIL regression comparison. Input is comparison.json from bench/regression.py."""

import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import sys
from statistics import median
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
if not __package__:
    sys.path.insert(0, str(HERE.parents[2]))
from research.generator.dashboard import campaign_layout as layout
CANDIDATES = ("quintic_duration", "qp_jerk_admm_mlp_warmstart")
LABELS = ("Quintic", "QP + MLP Warmstart")
COLORS = layout.COLORS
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

def table(headers, rows):
    thead = "".join(f"<th scope='col'>{escape(str(item))}</th>" for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{thead}</tr></thead><tbody>{body}</tbody></table>"


def section(title, content):
    return f'<div class="subsection"><h3>{escape(title)}</h3>{content}</div>'


def verdict(data, text, lang):
    translations = {"Không đạt": "Fail", "Không đạt quy định": "Regulatory fail",
                    "Đạt trong phạm vi đã thử": "Pass within tested scope"}
    rows = []
    for name, label, color in zip(CANDIDATES, LABELS, COLORS):
        info = data["candidates"][name]
        counts = Counter(pair["results"][name]["status"] for pair in data["pairs"])
        result = info["summary"].get("verdict") or "—"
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


def requirement_pages(data, text):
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
        return [f'<p>{text["unchanged"]}</p>']
    rows = [[escape(rid), ceased[rid], new[rid], both[rid]] for rid in ids]
    headers = [text[k] for k in ("requirement", "resolved", "introduced", "shared")]
    return [f'<p class="footnote">{text["requirement_note"]}</p>' + table(headers, rows[i:i + 12])
            for i in range(0, len(rows), 12)]


def status_counts(pairs, text):
    rows = []
    for name, label, color in zip(CANDIDATES, LABELS, COLORS):
        counts = Counter(pair["results"][name]["status"] for pair in pairs)
        rows.append([f"<strong style='color:{color}'>{label}</strong>", *(counts[s] for s in STATUSES)])
    return table(["Generator", *(text[s] for s in STATUSES)], rows)


def training_pages(data, text):
    info = data.get("training_overlap") or {}
    pairs = data["pairs"]

    def label_of(pair):
        return (pair.get("training") or {}).get("label", "unknown")

    summary = f'<p class="footnote">{text["training_note"]}</p>'
    if not info.get("available"):
        reason = info.get("reason")
        summary += f'<p><strong>{text["training_missing"]}</strong>{": " + escape(str(reason)) if reason else ""}</p>'
    levels = Counter((pair.get("training") or {}).get("level") for pair in pairs)
    summary += table([text["level"], text["pairs"]],
                     [[escape(str(k or "—")), v] for k, v in sorted(levels.items(), key=lambda i: str(i[0]))])
    parts = [(text["training"], summary)]
    for key, title in (("unseen", "unseen"), ("seen", "seen"), (None, "all_pairs"), ("unknown", "unknown")):
        subset = pairs if key is None else [p for p in pairs if label_of(p) == key]
        if key == "unknown" and not subset:
            continue
        block = ""
        if subset:
            block += status_counts(subset, text) + pair_outcomes(subset, text)
            if key != "unknown":
                block += performance(data["metrics"], subset, text, timing_warning(data))
        parts.append((f'{text[title]} · {len(subset)}', block))
    return parts


def timing_block(data, text):
    if data.get("snapshot"):
        note = ("Chưa có đủ probe tải máy của cả hai ứng viên để so sánh thời gian tính."
                if text is STRINGS["vi"] else
                "Comparing compute times requires the completed machine-load probes for both generators.")
        return f'<p class="footnote">{note}</p>'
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


def candidate_pages(data, lang, specs, add, pages):
    vi = lang == "vi"
    unpaired = "unpaired_results" in data
    for index, (name, label, color) in enumerate(zip(CANDIDATES, LABELS, COLORS)):
        pages.append((layout.candidate_intro(index, lang), color))
        part = f'{"Phần" if vi else "Part"} {index + 1} · {label}'
        for title, metric_ids in (
            ("An toàn và bám làn" if vi else "Safety and lane keeping",
             ("PP-SWR-070", "PP-SWR-068", "PP-SWR-050")),
            ("Độ êm" if vi else "Smoothness", ("PP-SWR-069",)),
            ("Thời gian tính" if vi else "Compute time", ("PP-SWR-016",)),
        ):
            chart = layout.strip_charts(data, CANDIDATES, index, [(rid, *specs[rid]) for rid in metric_ids], vi)
            if metric_ids == ("PP-SWR-016",) and not unpaired:
                chart += timing_block(data, STRINGS[lang])
            add(part, title, chart, color)
        if unpaired:
            runs = data["unpaired_results"][name]
            fails = Counter(rid for row in runs for rid in row["result"]["requirements"])
            title = "Trượt requirement" if vi else "Requirement failures"
            rows = [[escape(rid), count] for rid, count in sorted(fails.items(), key=lambda item: (-item[1], item[0]))]
            headers = ["Requirement", "Lượt trượt" if vi else "Failed runs"]
            if not rows:
                rows = [["—", "0"]]
            add(part, title, layout.failure_marks(runs, color, vi) + table(headers, rows[:10]), color)
            for offset in range(10, len(rows), 12):
                add(part, title, table(headers, rows[offset:offset + 12]), color)


def suite_status_page(data, lang):
    vi = lang == "vi"
    snapshot = data["snapshot"]
    state = snapshot["state"]
    if "changed during the comparison" in snapshot["error"]:
        reason = ("Mã nguồn thay đổi trong lúc chạy. Runner dừng ở bước đối chiếu cuối."
                  if vi else "Source code changed during the run. The runner stopped at the final comparison check.")
    else:
        reason = ("Runner chưa xác nhận kết quả ghép cặp." if vi else "The runner did not validate the paired results.")
    coverage = "Lượt đã ghi / kế hoạch" if vi else "Runs recorded / planned"
    tiles = []
    rows = []
    text = STRINGS[lang]
    for name, label, color in zip(CANDIDATES, LABELS, COLORS):
        count = snapshot["executed"][name]
        tiles.append(f'<div class="tile"><div class="n" style="color:{color}">{count:,}'
                     f'<small>/ {data["planned_pairs"]:,}</small></div>'
                     f'<div class="l">{label} · {coverage}</div></div>')
        summary = data["candidates"][name]["summary"]
        rows.append([label, *(summary.get(key, "—") for key in
                             ("failed", "not_judged", "execution_faults", "errors"))])
    legend = ("Số đếm trong bảng lấy từ báo cáo tổng kết của từng suite."
              if vi else "The table uses each suite’s final summary counts.")
    return (f'<p class="note">{escape(reason)} <code>{escape(state)}</code></p>'
            f'<div class="cards">{"".join(tiles)}</div><p class="note">{legend}</p>'
            + table(["Generator", *(text[key] for key in ("failed", "not_judged", "execution", "error"))], rows)
            + section(text["b0"], b0(data, text)))


def render(data, lang):
    text = STRINGS[lang]
    vi = lang == "vi"
    colors = (layout.template.INK, *layout.COLORS)
    pages = [(layout.cover(data, lang, LABELS, text["empty"]), colors[0])]

    def add(label, title, content, color=colors[0]):
        pages.append((layout.data_page(label, title, content), color))

    if data is None:
        run_label = "SIL REGRESSION"
    else:
        state = text["official"] if data["official"] else text["draft"]
        run_label = f'SIL REGRESSION · {state} · {data["run_id"]}'
        overview = "Tổng quan" if vi else "Overview"
        evidence = "Kết quả regression" if vi else "Regression evidence"
        specs = {
            "PP-SWR-070": ("DLC nhỏ nhất" if vi else "Minimum DLC", "m", "high"),
            "PP-SWR-068": ("Gia tốc ngang cực đại" if vi else "Peak lateral acceleration", "m/s²", "low"),
            "PP-SWR-050": ("Lệch path so với tâm làn" if vi else "Path offset from lane centre", "m", "low"),
            "PP-SWR-069": ("Jerk ngang cực đại" if vi else "Peak lateral jerk", "m/s³", "low"),
            "PP-SWR-016": ("Thời gian tính p99" if vi else "Compute time p99", "ms", "low"),
        }

    if data and "unpaired_results" in data:
        status = "Đối chiếu ghép cặp chưa được xác nhận" if vi else "Paired comparison not validated"
        add(overview, status, suite_status_page(data, lang))
        candidate_pages(data, lang, specs, add, pages)
        run_label += f" · {status}"
    elif data:
        run_label += f' · {len(data["pairs"]):,}/{data["planned_pairs"]:,}'

        def chart_spec(rid):
            title, unit, better = specs[rid]
            return rid, f"{title} [{unit}]", better

        def scatter(title, x, y):
            graphic = layout.overview_chart(data, CANDIDATES, LABELS, x, y, vi)
            return f'<div><h3>{escape(title)}</h3>{graphic}</div>'

        safety = chart_spec("PP-SWR-070")
        jerk = chart_spec("PP-SWR-069")
        lateral = chart_spec("PP-SWR-050")
        scatter_legend = layout.legend(LABELS)
        scatter_legend += ('<p class="note">Mỗi điểm là trung bình trên cùng tập cặp của biểu đồ.</p>' if vi else
                           '<p class="note">Each point is the mean over the same matched pairs for that chart.</p>')
        charts = scatter("An toàn × độ êm" if vi else "Safety × smoothness", safety, jerk)
        charts += scatter("Bám làn × độ êm" if vi else "Lane keeping × smoothness", lateral, jerk)
        add(overview, "An toàn, bám làn và độ êm" if vi else "Safety, lane keeping and smoothness",
            scatter_legend + f'<div class="chart-grid">{charts}</div>')

        if (data.get("timing") or {}).get("comparable"):
            pace = scatter("Độ êm × thời gian tính" if vi else "Smoothness × compute time",
                           jerk, chart_spec("PP-SWR-016"))
        else:
            pace = '<div>' + section(text["pair_matrix"], pair_outcomes(data["pairs"], text)) + timing_block(data, text) + '</div>'
        reliability = "Tỷ lệ trượt trong phạm vi [%]" if vi else "In-scope failure rate [%]"
        charts = scatter("Độ tin cậy × an toàn" if vi else "Reliability × safety",
                         ("failed", reliability, "low"), safety) + pace
        add(overview, "Độ tin cậy và thời gian tính" if vi else "Reliability and compute time",
            scatter_legend + f'<div class="chart-grid">{charts}</div>')

        candidate_pages(data, lang, specs, add, pages)

        progress = ""
        if snapshot := data.get("snapshot"):
            progress = " · ".join(f'{label}: {snapshot["executed"][name]:,}/{data["planned_pairs"]:,}'
                                  for name, label in zip(CANDIDATES, LABELS))
            note = ("Số đạt và trượt chỉ tính trên các cặp đã đối chiếu."
                    if vi else "Pass and fail counts use only matched pairs.")
            if snapshot["excluded"]:
                note += (f' Loại {snapshot["excluded"]} lượt thiếu hash ca.' if vi else
                         f' Excluded {snapshot["excluded"]} runs with no case hash.')
            progress = f'<p>{escape(progress)}</p><p class="footnote">{escape(note)}</p>'
        add(evidence, text["suite"], progress + verdict(data, text, lang)
            + section(text["b0"], b0(data, text)) + system_block(data, text))
        add(evidence, text["performance"], performance(data["metrics"], data["pairs"], text, timing_warning(data))
            + timing_block(data, text))
        active = [pair for pair in data["pairs"]
                  if all((result.get("lcc_driving_cycles") or 0) > 0 for result in pair["results"].values())]
        add(evidence, text["active"], f'<p>{len(active)} / {len(data["pairs"])} · {text["active_note"]}</p>'
            + performance(data["metrics"], active, text, timing_warning(data)))
        add(evidence, text["groups"], groups(data, text))
        for content in requirement_pages(data, text):
            add(evidence, text["changes"], content)
        for title, content in training_pages(data, text):
            add(text["training"], title, content)
        add(evidence, text["run"], f'<p>{text["manifest"]} <code>{escape(data["generation_sha256"])}</code></p>'
            + "".join(f'<p class="footnote">{text["resumed"]}: <code>{escape(n)}</code></p>'
                      for n in data.get("resumed") or [])
            + f'<p class="footnote">{text["fallback_note"]}</p>')
    body = "".join(layout.page(content, color, run_label, i, len(pages))
                   for i, (content, color) in enumerate(pages, 1))
    return (f'<!doctype html><html lang="{lang}"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=1280">'
            f'<title>{text["title"]}</title><style>{layout.STYLE}</style><body>{body}</body></html>\n')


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


def read_snapshot(folder):
    """Read finished JSONL rows without asking the regression runner to finalize the suite."""
    sys.path.insert(0, str(HERE.parent / "bench"))
    import regression

    manifest = regression.read(folder / "manifest.json")
    if manifest["kind"] != "generator-pair" or manifest["target"] != "regression":
        raise ValueError("Expected a paired-generator regression folder")
    generation = manifest["generation"]
    concrete = Path(generation["manifest"])
    if sha256(concrete.read_bytes()).hexdigest() != generation["sha256"]:
        raise ValueError("Concrete manifest changed since the run began")
    plan = regression.read(concrete)
    expected = regression.expected_runs(plan, manifest["paired"]["selected"])
    reports, records, executed = {}, {}, {}
    for name in CANDIDATES:
        suite = folder / name / "suite"
        report_path = suite / "manifest.json"
        results_path = suite / "results.jsonl"
        b0_path = suite / "conformance.json"
        reports[name] = regression.read(report_path) if report_path.exists() else {"summary": {}, "libraries": []}
        reports[name]["b0"] = regression.read(b0_path) if b0_path.exists() else None
        records[name] = {}
        if results_path.exists():
            with results_path.open(encoding="utf-8") as stream:
                for line in stream:
                    if not line.endswith("\n"):
                        break  # The running suite may still be writing its last row.
                    row = json.loads(line)
                    key = row["case"], row["seed"]
                    if key not in expected or key in records[name]:
                        raise ValueError(f"{name}: unexpected or duplicate run {key}")
                    case_hash = row.get("case_hash")
                    if case_hash and (row["profile"], row["loop"]) != expected[key]:
                        raise ValueError(f"{name}: profile or loop mismatch for {key}")
                    records[name][key] = case_hash, regression.compact(row)
        executed[name] = len(records[name])

    snapshot = {
        "captured_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%d/%m/%Y %H:%M"),
        "executed": executed, "state": manifest["status"], "error": manifest.get("error") or "",
    }
    if manifest["status"] in ("failed", "interrupted"):
        return {
            "format": 2, "suite": "regression", "run_id": manifest["run_id"], "official": False,
            "planned_pairs": manifest["paired"]["planned"], "snapshot": snapshot, "metrics": regression.TARGETS,
            "candidates": reports, "pairs": [],
            "unpaired_results": {
                name: [{"profile": expected[key][0], "result": result}
                       for key, (_, result) in records[name].items()] for name in CANDIDATES
            },
        }

    left, right = (records[name] for name in CANDIDATES)
    common = left.keys() & right.keys()
    matched = {key: value for key, value in expected.items() if key in common and left[key][0] and right[key][0]}
    labels, training_info = regression.training_labels(plan, matched)
    data = regression.assemble(
        manifest, generation["sha256"], matched, reports, records, planned=manifest["paired"]["planned"],
        official=False, labels=labels, training=training_info,
        timing={"comparable": False, "reasons": []},
    )
    data["snapshot"] = {**snapshot, "excluded": len(common) - len(matched)}
    return data


def main():
    parser = argparse.ArgumentParser(description="Build a static T7 regression dashboard from paired evidence")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("comparison", nargs="?", type=Path, help="comparison.json from bench/regression.py")
    source.add_argument("--snapshot", type=Path, help="Paired regression run folder with in-progress results")
    parser.add_argument("--out", type=Path, help="Output folder (defaults to a dashboard next to the source)")
    args = parser.parse_args()
    if args.snapshot:
        data = read_snapshot(args.snapshot)
        write(args.out or args.snapshot / "dashboard-snapshot", data)
        if "unpaired_results" in data:
            print(f'Suite-only dashboard: {data["snapshot"]["executed"]} (comparison {data["snapshot"]["state"]})')
        else:
            print(f'{len(data["pairs"])}/{data["planned_pairs"]} matched pairs')
        return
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
