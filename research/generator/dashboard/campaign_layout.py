"""PP-TS-031 presentation layout for the two current SIL regression candidates."""

from html import escape
from importlib import import_module
from statistics import mean, median

_TEMPLATE = "research.studies.PP-TS-031-t7-generator-campaign.dashboard"
template = import_module(f"{_TEMPLATE}.build")
translate = import_module(f"{_TEMPLATE}.i18n_en").translate
COLORS = template.COLOR["quintic"], template.COLOR["mlp"]
STYLE = template.STYLE + """
.lang{position:absolute;right:64px;top:23px;color:var(--text2);font-size:13px}
.chart-grid{display:grid;grid-template-columns:1fr 1fr;gap:32px}
.chart-grid h3{font-size:14.5px;margin:0 0 4px}
.chart-grid svg,.ir svg{max-width:100%;height:auto}
.note{font-size:13px;color:var(--text2);margin:6px 0}
.footnote,.meta{font-size:13px;color:var(--text2)}
.subsection{margin-top:14px}
.subsection h3{margin:0 0 4px}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
td,th{text-align:left;padding:7px 9px;border-bottom:1px solid var(--hair)}
th{color:var(--text2);font-size:12px}
td svg{width:100%;max-width:200px;height:29px}
@media print{.lang{display:none}.page:last-child{break-after:auto;page-break-after:auto}}
"""


def localized_svg(svg, vi):
    if vi:
        return svg
    return (translate(f"</style>{svg}")[0].removeprefix("</style>")
            .replace("lớn hơn là tốt hơn", "larger is better")
            .replace("nhỏ hơn là tốt hơn", "smaller is better"))


def cover_diagram(vi):
    q, m = COLORS
    qp = template.COLOR["qp"]
    degree = "đa thức bậc 5" if vi else "degree-5 polynomial"
    initial = "jerk khởi tạo" if vi else "initial jerk"
    duration = "Chọn thời lượng T" if vi else "Duration search"
    limits = "Giới hạn gia tốc ngang và jerk" if vi else "Lateral acceleration and jerk limits"
    return f'''<svg width="740" height="200" viewBox="0 0 740 200" role="img" aria-label="Quintic, QP + MLP warm start">
<rect x="0" y="10" width="160" height="78" rx="14" fill="{template.hex_rgba(q, .14)}" stroke="{q}" stroke-width="2"/>
{template.T(80, 47, "Quintic", 14.5, "ink", "middle", 680)}
{template.T(80, 64, degree, 11.5, anchor="middle")}
<line x1="160" x2="206" y1="49" y2="49" stroke="{template.GREY}" stroke-width="2"/>
<path d="M214 49 l-9 -5 v10 z" fill="{template.GREY}"/>
<rect x="214" y="10" width="526" height="78" rx="14" fill="var(--surface)"/>
{template.T(230, 32, "QUINTIC", 11.5, weight=700, fill=q)}
<rect x="230" y="42" width="494" height="38" rx="10" fill="#fff" stroke="{q}" stroke-width="1.8"/>
{template.T(477, 58, duration, 12.5, "ink", "middle", 640)}
{template.T(477, 72, limits, 11.5, anchor="middle")}
<rect x="0" y="112" width="160" height="78" rx="14" fill="{template.hex_rgba(qp, .14)}" stroke="{qp}" stroke-width="2"/>
{template.T(80, 149, "QP", 14.5, "ink", "middle", 680)}
{template.T(80, 166, "ADMM", 11.5, anchor="middle")}
<line x1="160" x2="206" y1="151" y2="151" stroke="{template.GREY}" stroke-width="2"/>
<path d="M214 151 l-9 -5 v10 z" fill="{template.GREY}"/>
<rect x="214" y="112" width="526" height="78" rx="14" fill="var(--surface)"/>
{template.T(230, 134, "+ MLP", 11.5, weight=700, fill="#a87100")}
<rect x="230" y="144" width="494" height="38" rx="10" fill="#fff" stroke="{m}" stroke-width="1.8"/>
{template.T(477, 160, "Warm start", 12.5, "ink", "middle", 640)}
{template.T(477, 174, initial, 11.5, anchor="middle")}
</svg>'''


def intro(title, size, label, lede, right):
    return (f'<div class="ig"><div class="il"><div class="bar"></div><div class="k">{escape(label)}</div>'
            f'<h1 style="--fs:{size}px">{title}</h1><p>{escape(lede)}</p></div><div class="ir">{right}</div></div>')


def cover(data, lang, names, empty):
    vi = lang == "vi"
    title = "Tổng<br>quan" if vi else "Over<br>view"
    label = "Mở đầu" if vi else "Introduction"
    lede = ("Hai generator T7 đặt cạnh nhau trên cùng bộ regression SIL."
            if vi else "Two T7 generators side by side on the same SIL regression suite.")
    read = ("Mỗi điểm ở trang tổng quan là trung bình của một generator. "
            "Các trang sau vẽ từng lượt. Mỗi biểu đồ chỉ dùng cặp có số liệu ở cả hai bên."
            if vi else "Each overview point is a mean for one generator. The following pages plot individual runs. "
            "Each chart uses pairs with measurements on both sides.")
    status = empty
    heading = "Cấu hình so sánh" if vi else "Compared configurations"
    if data and "unpaired_results" in data:
        heading = "Cấu hình đã chạy" if vi else "Tested configurations"
        read = ("Các trang số liệu dùng kết quả riêng của từng suite. Mỗi chấm là một lượt có số đo."
                if vi else "The charts use each suite’s own results. Each dot is one run with a measurement.")
        status = ("Runner không xác nhận kết quả ghép cặp." if vi else "The runner did not validate the paired results.")
    elif data:
        status = f'{len(data["pairs"]):,} / {data["planned_pairs"]:,} ' + ("cặp" if vi else "pairs")
        if snapshot := data.get("snapshot"):
            status += (f' · Ảnh chụp {snapshot["captured_at"]}' if vi else
                       f' · Snapshot at {snapshot["captured_at"]}')
    candidates = "".join(f"<li>{escape(name)}</li>" for name in names)
    cards = template.card("Cách đọc" if vi else "How to read", f'<p class="cap">{read}</p>')
    cards += template.card(heading,
                           f'<ul class="cap" style="margin:0;padding-left:18px">{candidates}</ul>'
                           f'<p class="note">{escape(status)}</p>')
    other = "index.en.html" if vi else "index.html"
    return (f'<a class="lang" href="{other}">{"English" if vi else "Tiếng Việt"}</a>'
            + intro(title, 150, label, lede, cover_diagram(vi) + f'<div class="cards">{cards}</div>'))


def candidate_intro(index, lang):
    vi = lang == "vi"
    label = f'{"Phần" if vi else "Part"} {index + 1} / 2'
    if index == 0:
        context = template.Ctx({"configs": {"quintic_duration": {}}},
                               {"configs": {"quintic_duration": {}}}, None,
                               {"id": "quintic", "refs": [], "rows": []})
        _, title, lede, right = template.intro_page(context)
        if not vi:
            lede = "A degree-5 polynomial connects the vehicle’s current state to the lateral target."
        return intro(title, 116, label, lede, localized_svg(right, vi))
    lede = ("MLP dự đoán jerk khởi tạo cho ADMM. QP tiếp tục giải bài toán có ràng buộc."
            if vi else "The MLP predicts the initial jerk sequence. ADMM solves the constrained QP.")
    stages = ((("Đầu vào", "state, lane, offset"), ("Dựng QP", "trọng số, ràng buộc"),
               ("Khởi tạo", "jerk dự đoán"), ("Giải ADMM", "cập nhật nghiệm"), ("Path", "tích phân jerk"))
              if vi else (("Inputs", "state, lane, offset"), ("Build QP", "weights, constraints"),
                          ("Initialise", "predicted jerk"), ("Solve ADMM", "update solution"), ("Path", "integrate jerk")))
    qp, mlp = template.COLOR["qp"], COLORS[1]
    graphic = ['<svg width="740" height="290" viewBox="0 0 740 290" role="img" aria-label="QP + MLP warm start">']
    graphic.append(template.T(0, 22, "MỘT CHU KỲ CỦA QP" if vi else "ONE QP CYCLE", 11.5, weight=700, fill=qp))
    for i, (stage, detail) in enumerate(stages):
        x = i * 153
        if i:
            graphic.append(f'<path d="M{x - 25} 81H{x - 7}M{x - 7} 76L{x} 81L{x - 7} 86Z" stroke="{qp}" fill="{qp}"/>')
        graphic.append(f'<rect x="{x}" y="44" width="128" height="74" rx="13" fill="{template.hex_rgba(qp, .14)}" stroke="{qp}" stroke-width="2"/>')
        graphic.append(template.T(x + 64, 78, stage, 13, "ink", "middle", 650))
        graphic.append(template.T(x + 64, 97, detail, 11, anchor="middle"))
    graphic.append(f'<rect x="302" y="40" width="136" height="82" rx="16" fill="none" stroke="{mlp}" stroke-width="2.4" stroke-dasharray="6 4"/>'
                   f'<path d="M370 176V132M365 132L370 125L375 132Z" stroke="{mlp}" fill="{mlp}"/>'
                   f'<rect x="284" y="176" width="172" height="68" rx="13" fill="{template.hex_rgba(mlp, .22)}" stroke="{mlp}" stroke-width="2"/>')
    graphic.append(template.T(370, 204, "MLP 2 × 32", 14, "ink", "middle", 650))
    graphic.append(template.T(370, 223, "ReLU · " + ("dự đoán jerk" if vi else "predicts jerk"), 11, anchor="middle"))
    graphic.append("</svg>")
    init = ("Dùng chuỗi jerk do MLP dự đoán để khởi tạo nghiệm QP."
            if vi else "Use the MLP’s predicted jerk sequence to initialise the QP solution.")
    fallback = ("Khi MLP không dùng được, generator có thể khởi tạo từ nghiệm dịch theo thời gian."
                if vi else "When the MLP cannot be used, the generator can initialise from the time-shifted solution.")
    cards = template.card("Warm start", f'<p class="cap">{init}</p>')
    cards += template.card("Khởi tạo dự phòng" if vi else "Fallback initialisation", f'<p class="cap">{fallback}</p>')
    return intro("QP +<br>MLP", 160, label, lede, "".join(graphic) + f'<div class="cards">{cards}</div>')


def legend(labels):
    marks = (template.glyph(template.alg_mark(8, 8, "circle", 6, COLORS[0], False)),
             template.glyph(template.alg_mark(8, 8, "diamond", 5.5, COLORS[1], False)))
    return '<div class="legend">' + "".join(f"<span>{mark}{escape(name)}</span>" for mark, name in zip(marks, labels)) + "</div>"


def overview_chart(data, candidates, names, x, y, vi):
    pairs = data["pairs"]
    def value(pair, candidate, spec):
        rid, _, _ = spec
        result = pair["results"][candidate]
        if rid == "failed":
            return 100.0 * (result["status"] == "failed") if result["status"] in ("passed", "failed") else None
        return result["metrics"].get(rid)

    matched = [[value(pair, name, spec) for name in candidates for spec in (x, y)] for pair in pairs]
    matched = [row for row in matched if None not in row]
    if not matched:
        return '<p class="note">' + ("Chưa đủ dữ liệu ghép cặp." if vi else "No paired measurements yet.") + "</p>"
    avg = [mean(cell) for cell in zip(*matched)]
    points = [{"name": names[i], "col": COLORS[i], "shape": shape, "size": size,
               "x": avg[2*i], "y": avg[2*i+1], "xi": None, "yi": None}
              for i, (shape, size) in enumerate((("circle", 10), ("diamond", 6)))]
    specs = [{"label": spec[1], "better": spec[2]} for spec in (x, y)]
    chart = localized_svg(template.scatter2d(points, *specs, H=420), vi)
    return chart + f'<p class="note">n = {len(matched):,} ' + ("cặp" if vi else "pairs") + "</p>"


def strip_charts(data, candidates, index, specs, vi):
    panels = []
    candidate = candidates[index]
    for rid, title, unit, better in specs:
        if rid not in data["metrics"]:
            continue
        if "unpaired_results" in data:
            samples = [(run["result"]["metrics"][rid], run["profile"]) for run in data["unpaired_results"][candidate]
                       if rid in run["result"]["metrics"]]
            available = [value for value, _ in samples]
        else:
            pairs = [pair for pair in data["pairs"]
                     if all(rid in pair["results"][name]["metrics"] for name in candidates)]
            samples = [(pair["results"][candidate]["metrics"][rid], pair["profile"]) for pair in pairs]
            available = [pair["results"][name]["metrics"][rid] for name in candidates for pair in pairs]
        if not available:
            continue
        values = [value for value, _ in samples]
        summary = median(values) if rid == "PP-SWR-016" else mean(values)
        worst = min(values) if better == "high" else max(values)
        lo, hi = min(0, min(available)), max(0, max(available))
        padding = max((hi - lo) * .045, .001)
        hi += padding
        if lo < 0:
            lo -= padding
        direction = ("lớn hơn là tốt hơn" if better == "high" else "nhỏ hơn là tốt hơn") if vi else (
            "larger is better" if better == "high" else "smaller is better")
        plot = {"mean": summary, "worst": worst, "txt": template.vf(summary), "samples": samples}
        panel = {"title": title, "sub": f"{rid} · {unit}", "dirn": direction, "lo": lo, "hi": hi,
                 "ticks": template.nice_ticks(lo, hi, 4), "n": f"n = {len(samples):,}", "get": lambda _, p=plot: p}
        if rid == "PP-SWR-070":
            panel.update(limit=0, limit_label="chạm vạch" if vi else "touching line", wash=(lo, 0))
        panels.append(panel)
    if not panels:
        return '<p class="note">' + ("Chưa có số đo." if vi else "No measurements available.") + "</p>"
    graphic = template.multiples([{"name": "", "ref": False}], panels, COLORS[index], row_h=145)
    graphic = localized_svg(graphic, vi)
    if specs[0][0] == "PP-SWR-016":
        graphic = graphic.replace(">trung bình<", ">trung vị<").replace(">mean<", ">median<")
    key = template.legend(COLORS[index], "dots", "mean")
    key = localized_svg(key, vi)
    if specs[0][0] == "PP-SWR-016":
        key = key.replace(">trung bình<", ">trung vị<").replace(">mean<", ">median<")
    return key + graphic


def failure_marks(runs, color, vi):
    if not runs:
        return ""
    per_line, left, pitch, row_height = 470, 88, 2.2, 20
    groups = (len(runs) + per_line - 1) // per_line
    height = groups * row_height
    caption = "Kết quả từng lượt theo thứ tự trong suite" if vi else "Outcome of each run in suite order"
    colors = {"passed": "#e5e5eb", "failed": color}
    labels = (("Đạt", "Trượt", "Chưa chấm hoặc lỗi") if vi else ("Passed", "Failed", "Not judged or errored"))
    legend = []
    for label, fill in zip(labels, (*colors.values(), "#909097")):
        mark = template.glyph(f'<rect x="4" y="2" width="8" height="12" rx="2" fill="{fill}"/>')
        legend.append(f"<span>{mark}{label}</span>")
    marks = []
    for offset in range(0, len(runs), per_line):
        chunk = runs[offset:offset + per_line]
        y = offset // per_line * row_height
        marks.append(template.T(left - 12, y + 12, f"{offset + 1}–{offset + len(chunk)}", 11, anchor="end"))
        for i, run in enumerate(chunk):
            fill = colors.get(run["result"]["status"], "#909097")
            marks.append(f'<rect x="{left + i * pitch:.1f}" y="{y + 4}" width="1.75" height="10" fill="{fill}"/>')
    return (f'<div class="legend">{"".join(legend)}<span>{caption}</span></div>'
            f'<svg width="{template.CW}" height="{height}" viewBox="0 0 {template.CW} {height}"'
            f' role="img" aria-label="{caption}">{"".join(marks)}</svg>')


def page(content, color, footer, number, count):
    return (f'<section class="page" style="--c:{color}">{content}<div class="ft">'
            f'<span>{escape(footer)}</span><span>{number} / {count}</span></div></section>')


def data_page(label, title, content):
    return (f'<div><div class="kick"><i></i>{escape(label)}</div><h2>{escape(title)}</h2></div>'
            f'<div class="body">{content}</div>')
