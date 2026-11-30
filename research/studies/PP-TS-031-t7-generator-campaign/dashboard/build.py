"""Sinh dashboard T7 (PP-TS-031): một file HTML tĩnh dạng PDF, 1280 × 720 px mỗi trang.

Bốn phần: Quintic, QP, Quintic + Driver model, QP + MLP. Mỗi phần mở bằng trang giới thiệu (tên thuật toán chiếm 1/3
bên trái, hình và công thức ở 2/3 bên phải), rồi các trang số liệu. Biểu đồ vẽ từng lượt của phần test (mỗi chấm một
lượt, đọc từ results.json của lần chạy chính thức), kèm vạch trung bình. Chỉ dùng chỉ số đo từ 50 lượt trở lên.
Phần sau có thêm hàng xám của phần trước ở những chỗ phần này sinh ra để giải bài toán còn tồn tại của phần trước.
Trục của mỗi chỉ số giống nhau ở mọi phần (trừ trang profile) để lật trang so được bằng mắt.

Không script, không animation, không tải gì từ mạng. In bằng "Lưu thành PDF" (khổ trang khai báo trong @page).

    python3 -m eval.campaign PP-TS-031          # ghi dashboard/techniques.json
    python3 research/generators/dashboard/build.py
"""

import argparse
import html
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PW, PH = 1280, 720          # kích thước trang [px]
CW = PW - 128               # bề rộng vùng nội dung

# Màu theo thực thể, cố định cả dashboard (cùng bộ với tmp_present). Xám: hàng của phần trước.
COLOR = {"quintic": "#2a78d6", "qp": "#eb6834", "driver": "#1baf7a", "mlp": "#eda100"}
GREY = "#86868b"
INK = "#1d1d1f"

STYLE = r"""
@page{size:1280px 720px;margin:0}
:root{color-scheme:light;--bg:#fff;--canvas:#e8e8ed;--surface:#f5f5f7;--text:#1d1d1f;--text2:#6e6e73;--hair:#0000001a;
--line:#d2d2d7;--grid:#0000000f;--danger:#d70015;--danger-tint:#ff3b3017;
--sans:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html{background:var(--canvas)}
body{margin:0;background:var(--canvas);color:var(--text);font:16px/1.4 var(--sans);-webkit-font-smoothing:antialiased}
.page{width:1280px;height:720px;margin:24px auto;background:var(--bg);position:relative;overflow:hidden;display:flex;
flex-direction:column;padding:44px 64px 0;break-after:page;page-break-after:always;border-radius:6px}
@media print{html,body{background:#fff}.page{margin:0;border-radius:0}}
.kick{display:flex;align-items:center;gap:10px;font-size:14px;font-weight:600;color:var(--text2);letter-spacing:.01em}
.kick i{width:10px;height:10px;border-radius:5px;background:var(--c)}
h2{margin:6px 0 0;font-size:34px;line-height:1.12;font-weight:660;letter-spacing:-.025em}
.lede{margin:6px 0 0;font-size:16px;color:var(--text2)}
.body{flex:1;min-height:0;padding-top:14px}
.ft{display:flex;justify-content:space-between;align-items:center;height:42px;font-size:12px;color:var(--text2);
border-top:1px solid var(--hair);font-variant-numeric:tabular-nums}
svg{display:block;overflow:visible}
svg text{font-family:var(--sans);fill:var(--text2);font-variant-numeric:tabular-nums}
svg .ink{fill:var(--text)}
.legend{display:flex;flex-wrap:wrap;gap:6px 24px;align-items:center;font-size:12.5px;color:var(--text2);margin:0 0 10px}
.legend span{display:inline-flex;align-items:center;gap:7px}
.card{background:var(--surface);border-radius:18px;padding:18px 22px}
.card h4{margin:0 0 8px;font-size:12.5px;font-weight:600;color:var(--text2)}
.eq{font-size:15.5px;line-height:1.7;font-weight:500;color:var(--text);font-variant-numeric:tabular-nums}
.eq small{font-size:13px;font-weight:450;color:var(--text2)}
.eq i{font-family:"Cambria Math","STIX Two Math","Times New Roman",serif;font-style:italic;font-size:1.06em}
sub,sup{font-size:.68em;line-height:0}
.cap{font-size:14px;line-height:1.5;color:var(--text);margin:0}
.cap b{font-weight:640}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.chip{background:var(--surface);border-radius:99px;padding:5px 13px;font-size:13px;color:var(--text)}
.chip b{font-weight:640}
.card .chip{background:#fff}
.tag{font-size:12px;color:var(--text2);margin:0}
/* trang giới thiệu: tên thuật toán 1/3, mô tả 2/3 */
.ig{flex:1;min-height:0;display:grid;grid-template-columns:1fr 2fr;gap:44px;padding-bottom:18px}
.il{display:flex;flex-direction:column;justify-content:center;min-width:0}
.il .bar{width:82px;height:6px;border-radius:3px;background:var(--c);margin-bottom:26px}
.il .k{font-size:15px;font-weight:600;color:var(--text2);margin-bottom:14px}
.il h1{margin:0;font-weight:720;line-height:.92;letter-spacing:-.05em;font-size:var(--fs)}
.il p{margin:26px 0 0;font-size:20px;line-height:1.4;color:var(--text2);max-width:340px}
.ir{display:flex;flex-direction:column;justify-content:center;gap:16px;min-width:0}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.big{display:grid;gap:16px}
.tile{background:var(--surface);border-radius:20px;padding:22px 26px}
.tile .n{font-size:64px;font-weight:700;letter-spacing:-.045em;line-height:1;font-variant-numeric:tabular-nums}
.tile .n small{font-size:.3em;font-weight:600;letter-spacing:0;color:var(--text2);margin-left:8px}
.tile .l{margin-top:10px;font-size:14px;color:var(--text2)}
"""


# ---------- định dạng ----------

def esc(s) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def nf(v, d=2) -> str:
    if v is None or isinstance(v, bool) or v != v:
        return "—"
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def vf(v) -> str:
    if v is None:
        return "—"
    return nf(v, 3 if abs(v) < 0.1 else 2)


def T(x, y, s, size=12, cls="", anchor="start", weight=None, fill=None, extra="") -> str:
    st = ""
    if weight:
        st += f"font-weight:{weight};"
    if fill:
        st += f"fill:{fill};"
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" class="{cls}"'
            f'{f" style=\"{st}\"" if st else ""} {extra}>{s}</text>')


def curve(pts, stroke, width=3, dash="", op=1.0) -> str:
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round"{f" stroke-dasharray=\"{dash}\"" if dash else ""}{f" opacity=\"{op}\"" if op != 1 else ""}/>')


def nice_ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    v, out = math.ceil(lo / step - 1e-9) * step, []
    while v <= hi + step * 1e-9:
        out.append(round(v, 10))
        v += step
    return out


def tick_label(v: float) -> str:
    return nf(v, 0 if float(v).is_integer() else 1)


def hex_rgba(h: str, a: float) -> str:
    h = h.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a:.2f})"


# ---------- dữ liệu ----------

def absval(P: dict, name: str, key: str | None, field: str = "mean"):
    return ((P["configs"].get(name) or {}).get("absolute") or {}).get(key, {}).get(field) if key else None


def metric_key(P: dict, mid: str, contains: str = "") -> str | None:
    return next((f"{m['id']}|{m['metric']}" for m in P["metrics"] if m["id"] == mid and contains in m["metric"]), None)


def grid_band(D: dict, P: dict, name: str, key: str | None):
    """Khoảng min–max của trung bình qua lưới calibration của họ mà `name` là cấu hình mặc định."""
    fam = next((f for f in D["families"] if f.get("grid") and f["default"] == name), None)
    if not fam or not key:
        return None
    vals = [absval(P, n, key) for n in fam["configs"]]
    vals = [v for v in vals if v is not None]
    return (min(vals), max(vals)) if len(vals) >= 2 else None


class Samples:
    """Giá trị từng lượt của phần test, đọc từ results.json và output_diff.json của lần chạy chính thức."""

    def __init__(self, D: dict):
        self.runs: dict[str, list[dict]] = {}
        self.diffs: dict[str, list[dict]] = {}
        for r in D.get("runs", []):
            if "test" not in (r.get("parts") or []) or not r.get("official", True):
                continue
            folder = Path(r.get("folder", ""))
            if not (folder / "results.json").exists():
                folder = HERE.parents[1] / "runs" / r["run_id"]
            if not (folder / "results.json").exists():
                continue
            for e in json.loads((folder / "results.json").read_text(encoding="utf-8")):
                if e.get("part") != "test":
                    continue
                self.runs[e["set"]] = [{
                    "id": (x["run"], x["seed"]), "profile": x.get("profile"), "loop": x.get("loop"),
                    "failed": x.get("failed") or [],
                    "t": {f"{t['id']}|{t['metric']}": t["value"] for t in x.get("targets", []) if t.get("value") is not None},
                } for x in e["runs"]]
            if (folder / "output_diff.json").exists():
                for p in json.loads((folder / "output_diff.json").read_text(encoding="utf-8")).get("pairs", []):
                    if p.get("part") == "test":
                        self.diffs[(p["a"], p["b"])] = p.get("per_run") or []
            break

    def values(self, cfg: str, key: str | None) -> list[tuple[float, str]]:
        return [(r["t"][key], r["profile"]) for r in self.runs.get(cfg, []) if key and key in r["t"]]

    def run_fails(self, cfg: str) -> list[tuple[tuple, list[str]]]:
        return [(r["id"], r["failed"]) for r in self.runs.get(cfg, [])]


SECTIONS = [
    dict(id="quintic", name="Quintic", rows=[("quintic_duration", "Quintic")], refs=[]),
    dict(id="qp", name="QP",
         rows=[("qp_jerk_admm", "150 vòng (mặc định)"), ("qp_jerk_admm_it100", "100 vòng"), ("qp_jerk_admm_it050", "50 vòng"),
               ("qp_jerk_admm_it025", "25 vòng"), ("qp_jerk_admm_it010", "10 vòng")],
         refs=[("quintic_duration", "Quintic · phần 1")]),
    dict(id="driver", name="Quintic + Driver model",
         rows=[("quintic_tangent_point", "Tangent point"), ("quintic_ay_sampling", "Lấy mẫu a_y")],
         refs=[("quintic_duration", "Quintic · phần 1")]),
    dict(id="mlp", name="QP + MLP",
         rows=[("qp_jerk_admm_mlp_warmstart_it010", "Warm start, 10 vòng"), ("qp_jerk_admm_mlp_warmstart_it025", "Warm start, 25 vòng"),
               ("qp_jerk_admm_mlp_warmstart_it050", "Warm start, 50 vòng"), ("qp_jerk_admm_mlp_warmstart_it075", "Warm start, 75 vòng"),
               ("qp_jerk_admm_mlp_weights", "MLP chọn trọng số"), ("mlp_jerk_direct", "MLP trực tiếp (đối chứng)")],
         refs=[("qp_jerk_admm", "QP 150 vòng · phần 2"), ("qp_jerk_admm_it025", "QP 25 vòng · phần 2")]),
]

# Chỉ số: trục cố định chung cho mọi phần. limit: đường đứt; wash: vùng vi phạm.
METRICS = {
    "dlc": dict(mid="PP-SWR-070", contains="", title="Khoảng cách tới vạch", sub="PP-SWR-070 · DLC nhỏ nhất, m",
                dirn="lớn hơn là an toàn hơn", lo=-1.5, hi=0.9, ticks=[-1, -0.5, 0, 0.5], limit=0.0, limit_label="chạm vạch",
                wash=(-1.5, 0.0)),
    "ay": dict(mid="PP-SWR-068", contains="", title="Gia tốc ngang lớn nhất", sub="PP-SWR-068 · của xe, m/s²",
               dirn="nhỏ hơn là êm hơn", lo=0, hi=4.5, ticks=[0, 1, 2, 3, 4], limit=3.0, limit_label="R79: 3"),
    "lat": dict(mid="PP-SWR-050", contains="", title="Lệch tâm làn của path", sub="PP-SWR-050 · lớn nhất 0–1 s, m",
                dirn="nhỏ hơn là sát tâm hơn", lo=0, hi=5.2, ticks=[0, 1, 2, 3, 4, 5]),
    "jr": dict(mid="PP-SWR-004", contains="RMS của path", title="Jerk của path, RMS", sub="PP-SWR-004 · 0–1 s, m/s³",
               dirn="nhỏ hơn là êm hơn", lo=0, hi=1.4, ticks=[0, 0.5, 1]),
    "jp": dict(mid="PP-SWR-004", contains="lớn nhất của path", title="Jerk của path, lớn nhất",
               sub="PP-SWR-004 · trung bình 0,5 s, m/s³", dirn="nhỏ hơn là êm hơn", lo=0, hi=5.5, ticks=[0, 1, 2, 3, 4, 5],
               limit=5.0, limit_label="R79: 5"),
    "jv": dict(mid="PP-SWR-069", contains="", title="Jerk ngang của xe", sub="PP-SWR-069 · lớn nhất, m/s³",
               dirn="nhỏ hơn là êm hơn", lo=0, hi=5.5, ticks=[0, 1, 2, 3, 4, 5], limit=5.0, limit_label="R79: 5"),
    "st": dict(mid="PP-SWR-004", contains="Tốc độ quay", title="Tốc độ quay vô lăng", sub="PP-SWR-004 · RMS, rad/s",
               dirn="nhỏ hơn là êm hơn", lo=0, hi=0.35, ticks=[0, 0.1, 0.2, 0.3]),
}
P99_KEY = "PP-SWR-016|Thời gian tính p99"
PROFILES = ["VP-0", "VP-3", "VP-5"]


# ---------- biểu đồ nhiều ô cùng hàng ----------

def swarm(xs: list[float], r: float, limit: float) -> list[float]:
    """Độ lệch dọc để các chấm cùng hàng không đè nhau (beeswarm), cố định theo dữ liệu."""
    placed: list[tuple[float, float]] = []
    offs = [0.0] * len(xs)
    step = r * 1.8
    for i in sorted(range(len(xs)), key=lambda k: xs[k]):
        pick = None
        for k in range(0, 60):
            y = 0.0 if k == 0 else ((k + 1) // 2) * step * (1 if k % 2 else -1)
            if abs(y) > limit:
                break
            if all((xs[i] - px) ** 2 + (y - py) ** 2 >= (2 * r) ** 2 * .85 for px, py in placed):
                pick = y
                break
        if pick is None:
            pick = limit * (1 if i % 2 else -1) * ((i * 7 % 10) / 10)
        placed.append((xs[i], pick))
        offs[i] = pick
    return offs


def profile_mark(cx: float, cy: float, k: int, color: str, size: float = 1.0, op: float = 1.0, ring: float = 2) -> str:
    o = f' fill-opacity="{op}"' if op != 1 else ""
    st = f'stroke="#fff" stroke-width="{ring}"' if ring else ""
    if k == 0:
        return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{6 * size:.1f}" fill="{color}"{o} {st}/>'
    if k == 1:
        a = 5.5 * size
        return f'<rect x="{cx - a:.1f}" y="{cy - a:.1f}" width="{2 * a:.1f}" height="{2 * a:.1f}" rx="1.5" fill="{color}"{o} {st}/>'
    return (f'<path d="M{cx:.1f} {cy - 7 * size:.1f} L{cx + 6.6 * size:.1f} {cy + 5 * size:.1f} L{cx - 6.6 * size:.1f} {cy + 5 * size:.1f} Z" '
            f'fill="{color}"{o} {st} stroke-linejoin="round"/>')


def multiples(rows: list[dict], panels: list[dict], color: str, *, label_w: int = 0, row_h: int = 44, val_w: int = 50,
              gap: int = 34, width: int = CW) -> str:
    """rows: {name, ref}. panels: {title, sub, dirn, lo, hi, ticks, get(row)->{mean, samples, band, vals, txt}, limit, wash,
    bar, log, n}. Mọi ô dùng chung hàng; nhãn hàng vẽ một lần bên trái; hàng xám (ref) nằm trên, ngăn bằng một vạch."""
    k = len(panels)
    pw = (width - label_w - gap * (k - 1)) / k
    head, n = 80, len(rows)
    ay = head + row_h * n
    tile = n == 1
    H = ay + 40 + (110 if tile else 0)
    s = [f'<svg width="{width}" height="{H:.0f}" viewBox="0 0 {width} {H:.0f}" role="img">']
    nref = sum(1 for r in rows if r.get("ref"))
    for i, r in enumerate(rows):
        s.append(T(label_w - 14, head + row_h * (i + .5) + 4.5, esc(r["name"]), 13, "ink", "end", fill=GREY if r.get("ref") else None))
    if nref and nref < n:
        yy = head + row_h * nref
        s.append(f'<line x1="{label_w - 170}" x2="{width}" y1="{yy}" y2="{yy}" stroke="var(--line)" stroke-dasharray="2 3"/>')
    for j, p in enumerate(panels):
        x0 = label_w + j * (pw + gap)
        x1 = x0 + pw - val_w - 10
        lo, hi = p["lo"], p["hi"]
        if p.get("log"):
            X = lambda v, a=x0, b=x1, l=lo, h=hi: a + (math.log10(min(max(v, l), h)) - math.log10(l)) / (math.log10(h) - math.log10(l)) * (b - a)
        else:
            X = lambda v, a=x0, b=x1, l=lo, h=hi: a + (min(max(v, l), h) - l) / (h - l) * (b - a)
        s.append(T(x0, 15, esc(p["title"]), 14.5, "ink", weight=650))
        s.append(T(x0, 32, esc(p["sub"]), 12))
        s.append(T(x0, 48, esc(p["dirn"]), 12))
        if p.get("wash"):
            a, b = p["wash"]
            s.append(f'<rect x="{X(a):.1f}" y="{head - 6}" width="{X(b) - X(a):.1f}" height="{row_h * n + 6}" fill="var(--danger-tint)"/>')
        for t in p["ticks"]:
            s.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{head - 6}" y2="{ay}" stroke="var(--grid)"/>')
            s.append(T(X(t), ay + 16, tick_label(t), 11.5, anchor="middle"))
        s.append(f'<line x1="{x0}" x2="{x1:.1f}" y1="{ay}" y2="{ay}" stroke="var(--line)"/>')
        if p.get("limit") is not None:
            lx = X(p["limit"])
            s.append(f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{head - 12}" y2="{ay}" stroke="var(--text)" stroke-width="1.4" stroke-dasharray="4 3"/>')
            s.append(T(lx + 5, head - 14, esc(p["limit_label"]), 11.5, "ink"))
        for i, r in enumerate(rows):
            y = head + row_h * (i + .5)
            col = GREY if r.get("ref") else color
            if n > 1:
                s.append(f'<line x1="{x0}" x2="{x1:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--grid)"/>')
            v = p["get"](r)
            if not v:
                s.append(T(x0 + pw, y + 4.5, "—", 14, "ink", "end", 640))
                continue
            if p.get("bar"):
                s.append(f'<rect x="{x0}" y="{y - 6:.1f}" width="{max(X(v["mean"]) - x0, 2):.1f}" height="12" rx="4" fill="{col}"/>')
            else:
                rad = 3.2 if row_h >= 40 else 2.8
                smp = v.get("samples") or []
                half = row_h / 2 - 5
                if v.get("vals"):          # trang profile: mỗi hàng ba làn VP-0, VP-3, VP-5; vạch đen là trung bình của profile
                    lane = row_h / 3
                    for k_, pr in enumerate(PROFILES):
                        yl = y - row_h / 2 + lane * (k_ + .5)
                        mine = [a for a, q in smp if q == pr]
                        rr = min(rad, lane / 2 - 1.2)
                        offs = swarm([X(a) for a in mine], rr, lane / 2 - rr - .5)
                        for a, dy in zip(mine, offs):
                            s.append(f'<circle cx="{X(a):.1f}" cy="{yl + dy:.1f}" r="{rr:.1f}" fill="{col}" fill-opacity=".5"/>')
                        if v["vals"].get(pr) is not None:
                            s.append(f'<rect x="{X(v["vals"][pr]) - 1.6:.1f}" y="{yl - lane * .42:.1f}" width="3.2" height="{lane * .84:.1f}" rx="1.6" '
                                     f'fill="{INK}" stroke="#fff" stroke-width="1"/>')
                        if k_:
                            s.append(f'<line x1="{x0}" x2="{x1:.1f}" y1="{y - row_h / 2 + lane * k_:.1f}" y2="{y - row_h / 2 + lane * k_:.1f}" stroke="var(--grid)" stroke-dasharray="1 3"/>')
                else:
                    xs = [X(a) for a, _ in smp]
                    offs = swarm(xs, rad, half)
                    for x_, dy in zip(xs, offs):
                        s.append(f'<circle cx="{x_:.1f}" cy="{y + dy:.1f}" r="{rad}" fill="{col}" fill-opacity=".5"/>')
                    b = v.get("band")
                    if b:
                        s.append(f'<rect x="{X(b[0]):.1f}" y="{y + row_h / 2 - 5:.1f}" width="{max(X(b[1]) - X(b[0]), 4):.1f}" height="4" rx="2" fill="{col}"/>')
                    s.append(f'<rect x="{X(v["mean"]) - 1.9:.1f}" y="{y - row_h * .4:.1f}" width="3.8" height="{row_h * .8:.1f}" rx="1.9" '
                             f'fill="{INK}" stroke="#fff" stroke-width="1.4"/>')
            s.append(T(x0 + pw, y + 4.5, esc(v["txt"]), 13.5, "ink", "end", 640))
        if p.get("n"):
            s.append(T(x0, ay + 34, esc(p["n"]), 11.5))
        if tile and (v1 := p["get"](rows[0])) and not p.get("bar"):
            ty = ay + 100
            if v1.get("vals"):
                kmin = min(v1["vals"], key=v1["vals"].get)
                kmax = max(v1["vals"], key=v1["vals"].get)
                items = [(vf(v1["vals"][kmin]), f"thấp nhất, {kmin}"), (vf(v1["vals"][kmax]), f"cao nhất, {kmax}")]
            else:
                items = [(vf(v1["mean"]), "trung bình")] + ([(vf(v1["worst"]), "lượt xấu nhất")] if v1.get("worst") is not None else [])
            for q, (num, lab) in enumerate(items):
                s.append(T(x0 + q * (pw - 10) / 2, ty, num, 34, "ink", weight=680, extra='style="letter-spacing:-.03em"'))
                s.append(T(x0 + q * (pw - 10) / 2, ty + 22, lab, 12.5))
        elif tile and p.get("bar") and (v1 := p["get"](rows[0])):
            s.append(T(x0, ay + 100, esc(v1["txt"]), 34, "ink", weight=680, extra='style="letter-spacing:-.03em"'))
            s.append(T(x0, ay + 122, "KB" if "KB" in p["sub"] else "ms", 12.5))
    return "".join(s) + "</svg>"


def glyph(svg: str, w: int = 16) -> str:
    return f'<svg width="{w}" height="16" viewBox="0 0 {w} 16" aria-hidden="true">{svg}</svg>'


def legend(color: str, *items: str, ref: bool = False, extra: str = "") -> str:
    g = {
        "dots": f'<span>{glyph(f"<circle cx=\"5\" cy=\"8\" r=\"3\" fill=\"{color}\" fill-opacity=\".5\"/><circle cx=\"11\" cy=\"6\" r=\"3\" fill=\"{color}\" fill-opacity=\".5\"/><circle cx=\"9\" cy=\"11\" r=\"3\" fill=\"{color}\" fill-opacity=\".5\"/>")}mỗi chấm là một lượt test</span>',
        "mean": f'<span>{glyph(f"<rect x=\"6\" y=\"1\" width=\"4\" height=\"14\" rx=\"2\" fill=\"{INK}\"/>")}trung bình</span>',
        "band": f'<span>{glyph(f"<rect x=\"0\" y=\"6\" width=\"16\" height=\"4\" rx=\"2\" fill=\"{color}\"/>")}khoảng trung bình qua lưới calibration</span>',
        "limit": f'<span>{glyph("<line x1=\"8\" x2=\"8\" y1=\"0\" y2=\"16\" stroke=\"#1d1d1f\" stroke-width=\"1.6\" stroke-dasharray=\"3 2\"/>")}giới hạn</span>',
        "prof": f'<span>mỗi hàng ba làn, từ trên xuống: {", ".join(PROFILES)}</span>',
        "pdots": f'<span>{glyph(f"<circle cx=\"5\" cy=\"8\" r=\"3\" fill=\"{color}\" fill-opacity=\".5\"/><circle cx=\"11\" cy=\"6\" r=\"3\" fill=\"{color}\" fill-opacity=\".5\"/>")}mỗi chấm là một lượt test</span>'
                 f'<span>{glyph(f"<rect x=\"6\" y=\"1\" width=\"4\" height=\"14\" rx=\"2\" fill=\"{INK}\"/>")}trung bình của profile</span>',
        "val": '<span>số bên phải: trung bình</span>',
        "spread": '<span>số bên phải: chênh lớn nhất giữa các profile</span>',
        "bar": f'<span>{glyph(f"<rect x=\"0\" y=\"2\" width=\"16\" height=\"12\" rx=\"4\" fill=\"{color}\"/>")}giá trị</span>',
    }
    out = "".join(g[i] for i in items)
    if ref:
        out += f'<span>{glyph(f"<circle cx=\"8\" cy=\"8\" r=\"5\" fill=\"{GREY}\"/>")}xám: phần trước</span>'
    return f'<div class="legend">{out}{extra}</div>'


# ---------- trang số liệu ----------

class Ctx:
    def __init__(self, D: dict, P: dict, S: Samples, sec: dict):
        self.D, self.P, self.S, self.sec = D, P, S, sec
        self.color = COLOR[sec["id"]]
        self.rows: list[dict] = []
        for ref, lst in ((True, sec["refs"]), (False, sec["rows"])):
            for cfg, name in lst:
                if cfg not in P["configs"]:
                    continue
                fl = P["configs"][cfg].get("flags") or {}
                lost = 0 if ref else (fl.get("lcc_runs_lost") or 0)
                self.rows.append({"cfg": cfg, "name": name + (" †" if lost else ""), "ref": ref, "lost": lost,
                                  "lost_max": fl.get("lcc_cycles_lost_max") or 0})
        self.runs = max((P["configs"][r["cfg"]]["runs"] for r in self.rows), default=0)

    @property
    def has_ref(self) -> bool:
        return any(r["ref"] for r in self.rows)

    @property
    def label_w(self) -> int:
        return 0 if len(self.rows) == 1 else 200

    def lost_note(self) -> str:
        bad = [r for r in self.rows if r["lost"]]
        if not bad:
            return ""
        r = bad[0]
        return (f'<span>† {esc(r["name"].replace(" †", ""))}: LCC lái ít chu kỳ hơn lượt chạy mốc ở {r["lost"]}/{self.runs} lượt '
                f'(nhiều nhất {r["lost_max"]} chu kỳ); chỉ số chỉ tính phần còn lái</span>')

    def key(self, m: str) -> str | None:
        d = METRICS[m]
        return metric_key(self.P, d["mid"], d["contains"])

    def n_of(self, m: str) -> int | None:
        k = self.key(m)
        ns = [(self.P["configs"][r["cfg"]].get("absolute") or {}).get(k, {}).get("n") for r in self.rows]
        ns = [n for n in ns if n]
        return max(ns) if ns else None

    def panel(self, m: str, *, mode: str = "abs") -> dict:
        d = dict(METRICS[m])
        k = self.key(m)
        n = self.n_of(m)
        d["n"] = f"n = {n} lượt" if n else ""
        if mode == "abs":
            def get(r, k=k):
                a = absval(self.P, r["cfg"], k)
                if a is None:
                    return None
                return {"mean": a, "worst": absval(self.P, r["cfg"], k, "worst"), "samples": self.S.values(r["cfg"], k),
                        "band": None if r["ref"] else grid_band(self.D, self.P, r["cfg"], k), "txt": vf(a)}
        else:
            def get(r, k=k):
                bp = (((self.P["configs"][r["cfg"]].get("absolute") or {}).get(k) or {}).get("by_profile")) or {}
                vals = {p: bp.get(p) for p in PROFILES if bp.get(p) is not None}
                if len(vals) < 2:
                    return None
                return {"vals": vals, "samples": self.S.values(r["cfg"], k), "mean": 0,
                        "txt": vf(max(vals.values()) - min(vals.values()))}
            d["dirn"] = "vạch đen gần nhau: ít phụ thuộc xe"

        d["get"] = get
        return d


def prof_row_h(n: int) -> int:
    return 105 if n <= 2 else 90 if n == 3 else 66 if n <= 5 else 52 if n == 6 else 44


def row_h(n: int) -> int:
    return 120 if n == 1 else 96 if n == 2 else 84 if n == 3 else 72 if n == 4 else 58 if n <= 6 else 47 if n <= 8 else 40


def page_strips(c: Ctx, metrics: list[str], *, mode: str = "abs") -> str:
    panels = [c.panel(m, mode=mode) for m in metrics]
    rows = c.rows
    if mode != "abs":   # ba làn mỗi hàng nên chỉ giữ một hàng xám
        rows = [r for r in c.rows if r["ref"]][:1] + [r for r in c.rows if not r["ref"]]
    svg = multiples(rows, panels, c.color, label_w=c.label_w, row_h=row_h(len(rows)) if mode == "abs" else prof_row_h(len(rows)))
    note = c.lost_note()
    if mode != "abs":
        return legend(c.color, "prof", "pdots", "spread", ref=c.has_ref, extra=note) + svg
    items = ["dots", "mean"]
    if any(grid_band(c.D, c.P, r["cfg"], c.key(m)) for r in c.rows if not r["ref"] for m in metrics):
        items.append("band")
    if any(p.get("limit") is not None for p in panels):
        items.append("limit")
    return legend(c.color, *items, "val", ref=c.has_ref, extra=note) + svg


REQ_SHORT = {
    "PP-SWR-006": "a_y path ở cua gắt", "PP-SWR-100": "Path liên tục", "PP-SWR-051": "DLC và a_y",
    "PP-SWR-052": "Giữ LCC khi vào lệch", "PP-SWR-055": "Lệch tránh xe lớn", "PP-SWR-056": "Không lệch về xe lớn",
    "PP-SWR-058": "Dời sớm trước xe lớn", "PP-SWR-173": "Coast sau FOLLOW",
}


def page_failures(c: Ctx) -> str:
    """Mỗi vạch là một lượt test, cùng thứ tự ở mọi hàng; vạch màu là lượt trượt."""
    order = [rid for rid, _ in c.S.run_fails(c.rows[0]["cfg"])] if c.S.runs else []
    if not order:
        return '<p class="tag">Không có dữ liệu từng lượt.</p>'
    n = len(order)
    lab_w, cnt_w = 200, 330
    cell_w = (CW - lab_w - cnt_w - 16) / n
    rh = 40
    codes: dict[str, int] = {}
    s = [f'<svg width="{CW}" height="{rh * len(c.rows) + 28}" viewBox="0 0 {CW} {rh * len(c.rows) + 28}" role="img" aria-label="lượt trượt requirement">']
    nref = sum(1 for r in c.rows if r["ref"])
    for i, r in enumerate(c.rows):
        y = 4 + rh * i
        col = INK if r["ref"] else c.color
        fails = {rid: f for rid, f in c.S.run_fails(r["cfg"])}
        s.append(T(lab_w - 14, y + rh / 2 + 4, esc(r["name"]), 13, "ink", "end", fill=GREY if r["ref"] else None))
        cnt: dict[str, int] = {}
        for k, rid in enumerate(order):
            f = fails.get(rid) or []
            for code in f:
                cnt[code] = cnt.get(code, 0) + 1
                if not r["ref"]:
                    codes[code] = codes.get(code, 0) + 1
            fill = (GREY if r["ref"] else c.color) if f else "#ececf0"
            s.append(f'<rect x="{lab_w + k * cell_w:.1f}" y="{y + 6}" width="{max(cell_w - 1.8, 2):.1f}" height="{rh - 14}" rx="2" fill="{fill}"/>')
        nfail = sum(1 for rid in order if fails.get(rid))
        txt = " · ".join(f"{k.replace('PP-SWR-', '')} ×{v}" for k, v in sorted(cnt.items())) or "không lượt nào trượt"
        s.append(T(lab_w + n * cell_w + 16, y + rh / 2 - 2, f"{nfail} / {n} lượt", 13.5, "ink", weight=640))
        s.append(T(lab_w + n * cell_w + 16, y + rh / 2 + 14, esc(txt), 11.5))
        if nref and i == nref - 1 and nref < len(c.rows):
            s.append(f'<line x1="0" x2="{CW}" y1="{y + rh}" y2="{y + rh}" stroke="var(--line)" stroke-dasharray="2 3"/>')
    s.append(T(lab_w, rh * len(c.rows) + 22, f"mỗi vạch là một lượt test, cùng thứ tự ở mọi hàng", 11.5))
    names = " · ".join(f"<b>{k.replace('PP-SWR-', '')}</b> {esc(REQ_SHORT.get(k, ''))}" for k in sorted(codes))
    lg = (f'<div class="legend"><span>{glyph(f"<rect x=\"2\" y=\"1\" width=\"6\" height=\"14\" rx=\"2\" fill=\"{c.color}\"/>")}lượt trượt ít nhất một requirement</span>'
          f'<span>{glyph("<rect x=\"2\" y=\"1\" width=\"6\" height=\"14\" rx=\"2\" fill=\"#ececf0\"/>")}đạt</span>'
          + (f'<span>{glyph(f"<rect x=\"2\" y=\"1\" width=\"6\" height=\"14\" rx=\"2\" fill=\"{GREY}\"/>")}xám: phần trước</span>' if c.has_ref else "")
          + c.lost_note() + "</div>")
    return lg + "".join(s) + f'</svg><p class="tag" style="margin-top:10px">Mã PP-SWR: {names}</p>'


def page_cost(c: Ctx) -> str:
    def p99(r):
        cost = c.P["configs"][r["cfg"]]["cost"] or {}
        if cost.get("p99_median_ms") is None:
            return None
        return {"mean": cost["p99_median_ms"], "samples": c.S.values(r["cfg"], P99_KEY), "txt": nf(cost["p99_median_ms"], 2)}
    cyc = c.D.get("cycle_ms") or 25.0
    panels = [dict(title="Thời gian tính", sub=f"p99 mỗi chu kỳ, ms; chu kỳ {nf(cyc, 0)} ms", dirn="nhỏ hơn là nhẹ hơn; vạch: trung vị",
                   lo=0.5, hi=40, ticks=[0.5, 1, 2, 5, 10, 25], log=True, get=p99, limit=cyc, limit_label="hết chu kỳ", n=f"n = {c.runs} lượt")]
    for field, title, hi, ticks in (("state_bytes", "Bộ nhớ state (RAM)", 50, [0, 10, 20, 30, 40, 50]),
                                    ("library_bytes", "Thư viện (flash)", 130, [0, 40, 80, 120])):
        def get(r, f=field):
            v = (c.P["configs"][r["cfg"]]["cost"] or {}).get(f)
            return None if v is None else {"mean": v / 1000, "txt": nf(v / 1000, 1)}
        panels.append(dict(title=title, sub="KB", dirn="nhỏ hơn là nhẹ hơn", lo=0, hi=hi, ticks=ticks, get=get, bar=True))
    if any((c.P["configs"][r["cfg"]]["cost"] or {}).get("weights_bytes") for r in c.rows):
        def getw(r):
            v = (c.P["configs"][r["cfg"]]["cost"] or {}).get("weights_bytes")
            return None if v is None else {"mean": v / 1000, "txt": nf(v / 1000, 1)}
        panels.append(dict(title="Trọng số MLP", sub="KB, nằm trong thư viện", dirn="nhỏ hơn là nhẹ hơn", lo=0, hi=130,
                           ticks=[0, 40, 80, 120], get=getw, bar=True))
    leg = legend(c.color, "dots", "mean", ref=c.has_ref,
                 extra="<span>thời gian đo trên laptop với 2 job, không chuyển thẳng sang ECU</span>" + c.lost_note())
    return leg + multiples(c.rows, panels, c.color, label_w=c.label_w, row_h=row_h(len(c.rows)))


def page_iterations(c: Ctx, series: list[tuple[str, str, str, bool]]) -> str:
    """Mỗi chấm nhỏ: lượt vòng hở (lệch lớn nhất của lượt so với nghiệm 1000 vòng). Chấm lớn: lệch trung bình cả chu kỳ."""
    pts = c.P.get("qp_iterations") or []
    W, Hh, L, B, Tp, R = CW, 450, 78, 54, 34, 40
    xlo, xhi = 1.0, 2.1
    ylo, yhi = -5.2, 0.2
    X = lambda v: L + (v - xlo) / (xhi - xlo) * (W - L - R)
    Y = lambda v: Tp + (math.log10(max(v, 1e-5)) - yhi) / (ylo - yhi) * (Hh - B - Tp)
    s = [f'<svg width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}" role="img" aria-label="lệch so với nghiệm 1000 vòng theo p99">']
    for yv, lab in [(1e-5, "10 µm"), (1e-4, "0,1 mm"), (1e-3, "1 mm"), (1e-2, "1 cm"), (1e-1, "10 cm"), (1.0, "1 m")]:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" stroke="var(--grid)"/>' + T(L - 12, Y(yv) + 4, lab, 12, anchor="end"))
    for xv in [1.0, 1.5, 2.0]:
        s.append(f'<line x1="{X(xv):.1f}" x2="{X(xv):.1f}" y1="{Tp}" y2="{Hh - B}" stroke="var(--grid)"/>' + T(X(xv), Hh - B + 20, nf(xv, 1), 12, anchor="middle"))
    s.append(f'<line x1="{L}" x2="{W - R}" y1="{Hh - B}" y2="{Hh - B}" stroke="var(--line)"/>')
    s.append(T((L + W - R) / 2, Hh - 10, "p99 thời gian tính mỗi chu kỳ [ms]", 12.5, anchor="middle"))
    s.append(T(0, 14, "lệch so với nghiệm 1000 vòng, thang log", 12))
    ref = "qp_jerk_admm_it1000_ref"
    for sid, _label, shape, is_ref in series:
        col = GREY if is_ref else c.color
        pp = sorted([p for p in pts if p["series"] == sid], key=lambda p: p["iterations"])
        for p in pp:
            x = X(p["p99_median_ms"])
            pr = c.S.diffs.get((p["config"], ref)) or []
            vals = [d["max_m"] for d in pr if d.get("max_m")]
            offs = swarm([Y(v) for v in vals], 3.2, 14)
            for v, dx in zip(vals, offs):
                s.append(f'<circle cx="{x + dx:.1f}" cy="{Y(v):.1f}" r="3.2" fill="{col}" fill-opacity=".45"/>')
            ym = Y(p["diff_mean_m"])
            if shape == "dia":
                s.append(f'<path d="M{x:.1f} {ym - 8:.1f} L{x + 8:.1f} {ym:.1f} L{x:.1f} {ym + 8:.1f} L{x - 8:.1f} {ym:.1f} Z" fill="{col}" stroke="#fff" stroke-width="2"/>')
            else:
                s.append(f'<circle cx="{x:.1f}" cy="{ym:.1f}" r="6.4" fill="{col}" stroke="#fff" stroke-width="2"/>')
            s.append(T(x, ym - 12 if shape == "dot" else ym + 23, str(p["iterations"]), 12, "ink", "middle", 600, fill=GREY if is_ref else None))
    return "".join(s) + "</svg>"


def iter_block(c: Ctx, series) -> str:
    sh = {"dot": lambda col: f'<circle cx="8" cy="8" r="6" fill="{col}"/>', "dia": lambda col: f'<path d="M8 1 L15 8 L8 15 L1 8 Z" fill="{col}"/>'}
    items = "".join(f'<span>{glyph(sh[shape](GREY if is_ref else c.color))}{esc(label)}</span>' for _, label, shape, is_ref in series)
    leg = (f'<div class="legend">{items}<span>chấm lớn: lệch trung bình</span><span>chấm nhỏ: từng lượt vòng hở (lệch lớn nhất)</span>'
           f'<span>số cạnh chấm: số vòng ADMM</span></div>')
    return leg + page_iterations(c, series)


def page_activation(c: Ctx) -> str:
    tiles = ""
    for r in c.rows:
        if r["ref"]:
            continue
        fam = next((f for f in c.D["families"] if f.get("grid") and f["default"] == r["cfg"]), None)
        names = fam["configs"] if fam else [r["cfg"]]
        shares = [(c.P["configs"][n]["credibility"].get("differs_share") or 0) * 100 for n in names]
        tiles += (f'<div class="tile"><div class="n" style="color:{c.color}">{nf(shares[0], 1)}<small>%</small></div>'
                  f'<div class="l"><b style="color:var(--text)">{esc(r["name"])}</b><br>chu kỳ có path khác quintic, cấu hình mặc định<br>'
                  f'cả {len(names)} cấu hình trong lưới: {nf(min(shares), 1)}–{nf(max(shares), 1)} %</div></div>')
    own = [r for r in c.rows if not r["ref"]]
    n = c.P["configs"][own[0]["cfg"]]["credibility"].get("compared_cycles") or 0
    n_txt = f"{n:,}".replace(",", " ")
    W = CW
    bw = W - 168 - 80
    g = [f'<svg width="{W}" height="{40 + 36 * len(own)}" viewBox="0 0 {W} {40 + 36 * len(own)}" role="img" aria-label="tỉ lệ chu kỳ có tác động">']
    for i, r in enumerate(own):
        v = (c.P["configs"][r["cfg"]]["credibility"].get("differs_share") or 0) * 100
        y = 16 + i * 36
        g.append(T(150, y + 5, esc(r["name"]), 13.5, "ink", "end"))
        g.append(f'<rect x="168" y="{y - 7}" width="{bw}" height="14" rx="5" fill="var(--grid)"/>')
        g.append(f'<rect x="168" y="{y - 7}" width="{max(bw * v / 100, 3):.1f}" height="14" rx="5" fill="{c.color}"/>')
        g.append(T(W - 66, y + 5, nf(v, 1) + " %", 14, "ink", weight=640))
    for t in (0, 50, 100):
        g.append(T(168 + bw * t / 100, 30 + 36 * len(own), f"{t} %", 12, anchor="middle"))
    return (f'<div class="big" style="grid-template-columns:repeat({len(own)},1fr)">{tiles}</div>'
            f'<div style="margin-top:28px">{"".join(g)}</svg></div>'
            f'<p class="tag" style="margin-top:4px">Đếm trên {n_txt} chu kỳ của các lượt vòng hở: so từng chu kỳ với path của quintic_duration cùng đầu vào.</p>')


# ---------- trang giới thiệu thuật toán ----------

def quintic_coeffs(d0, v0, a0, dT, T_):
    A = np.array([[T_**3, T_**4, T_**5], [3 * T_**2, 4 * T_**3, 5 * T_**4], [6 * T_, 12 * T_**2, 20 * T_**3]])
    b = np.array([dT - d0 - v0 * T_ - a0 * T_**2 / 2, -v0 - a0 * T_, -a0])
    a3, a4, a5 = np.linalg.solve(A, b)
    return [d0, v0, a0 / 2, a3, a4, a5]


def qval(co, t, order=0):
    c = np.array(co, dtype=float)
    for _ in range(order):
        c = np.polynomial.polynomial.polyder(c)
    return np.polynomial.polynomial.polyval(t, c)


def s7(x):
    x = np.clip(x, 0, 1)
    return x**4 * (35 - 84 * x + 70 * x**2 - 20 * x**3)


def bump(t, peak, end):
    return np.where(t <= peak, s7(t / peak), s7((end - t) / (end - peak)))


DW, DH = 740, 380   # kích thước hình minh họa ở trang giới thiệu


def lane_axes(x0, x1, yc, ppm, half=1.75) -> str:
    return (f'<line x1="{x0}" x2="{x1}" y1="{yc - half * ppm:.1f}" y2="{yc - half * ppm:.1f}" stroke="var(--line)" stroke-width="2.5"/>'
            f'<line x1="{x0}" x2="{x1}" y1="{yc + half * ppm:.1f}" y2="{yc + half * ppm:.1f}" stroke="var(--line)" stroke-width="2.5"/>'
            f'<line x1="{x0}" x2="{x1}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="var(--line)" stroke-width="1.5" stroke-dasharray="7 6"/>')


def mini(x0, y0, w, h, series, title, color, mark_ends=True) -> str:
    t, v = series
    lo, hi = float(np.min(v)), float(np.max(v))
    pad = (hi - lo) * .15 or 1
    lo, hi = lo - pad, hi + pad
    X = lambda a: x0 + a / t[-1] * w
    Y = lambda a: y0 + h - (a - lo) / (hi - lo) * h
    s = [T(x0, y0 - 10, title, 12, "ink", weight=600)]
    if lo < 0 < hi:
        s.append(f'<line x1="{x0}" x2="{x0 + w}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="var(--line)"/>')
    s.append(f'<line x1="{x0}" x2="{x0}" y1="{y0}" y2="{y0 + h}" stroke="var(--line)"/>')
    s.append(curve([(X(a), Y(b)) for a, b in zip(t, v)], color, 2.6))
    if mark_ends:
        for a, b in ((t[0], v[0]), (t[-1], v[-1])):
            s.append(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="4.4" fill="{color}" stroke="#fff" stroke-width="1.8"/>')
    return "".join(s)


def svg_open(label: str) -> str:
    return f'<svg width="{DW}" height="{DH}" viewBox="0 0 {DW} {DH}" role="img" aria-label="{label}" style="max-width:100%">'


def diagram_quintic(color: str) -> str:
    Tt, spd = 3.5, 25.0
    co = quintic_coeffs(0.7, 0.25, 0.0, 0.0, Tt)
    t = np.linspace(0, Tt, 120)
    d = qval(co, t)
    x0, x1, yc, ppm = 50, 700, 94, 44
    sx = (x1 - x0) / (spd * Tt)
    pts = [(x0 + spd * a * sx, yc - b * ppm) for a, b in zip(t, d)]
    s = [svg_open("quintic nối trạng thái đầu với tâm làn"), lane_axes(x0 - 20, x1 + 20, yc, ppm), curve(pts, color, 4)]
    s.append(f'<circle cx="{pts[0][0]:.1f}" cy="{pts[0][1]:.1f}" r="7" fill="{color}" stroke="#fff" stroke-width="2.5"/>')
    s.append(f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="7" fill="#fff" stroke="{color}" stroke-width="3"/>')
    s.append(T(pts[0][0] + 4, pts[0][1] - 18, "trạng thái đo: d₀, ḋ₀, d̈₀", 13, "ink", weight=600))
    s.append(T(pts[-1][0], pts[-1][1] - 16, "đích: d* , 0, 0", 13, "ink", "end", 600))
    s.append(T(x0 - 20, yc - 1.75 * ppm - 8, "vạch trái", 11.5))
    s.append(T(x0 - 20, yc + 1.75 * ppm + 16, "vạch phải", 11.5))
    by = yc + 1.75 * ppm + 36
    s.append(f'<line x1="{x0}" x2="{x1}" y1="{by}" y2="{by}" stroke="var(--text2)" stroke-width="1.4"/>'
             f'<line x1="{x0}" x2="{x0}" y1="{by - 5}" y2="{by + 5}" stroke="var(--text2)" stroke-width="1.4"/>'
             f'<line x1="{x1}" x2="{x1}" y1="{by - 5}" y2="{by + 5}" stroke="var(--text2)" stroke-width="1.4"/>')
    s.append(T((x0 + x1) / 2, by + 20, "thời lượng T (T_hwa 3,0 s, T_recenter 3,5 s)", 12.5, "ink", "middle", 600))
    mw, mh, my = 200, 56, 292
    s.append(mini(50, my, mw, mh, (t, d), "d(t)  [m]", color))
    s.append(mini(50 + mw + 40, my, mw, mh, (t, qval(co, t, 1)), "ḋ(t)  [m/s]", color))
    s.append(mini(50 + 2 * (mw + 40), my, mw, mh, (t, qval(co, t, 2)), "d̈(t)  [m/s²]", color))
    s.append(T(0, 376, "Minh họa: d₀ = 0,7 m, ḋ₀ = +0,25 m/s, v = 25 m/s; trục ngang phóng đại.", 11))
    return "".join(s) + "</svg>"


def diagram_qp(color: str) -> str:
    Tt, spd = 3.0, 25.0
    co = quintic_coeffs(0.75, 0.0, 0.0, 0.0, Tt)
    t = np.linspace(0, Tt, 120)
    d = qval(co, t)
    x0, x1, yc, ppm = 50, 700, 94, 44
    sx = (x1 - x0) / (spd * Tt)
    pts = [(x0 + spd * a * sx, yc - b * ppm) for a, b in zip(t, d)]
    cor = 0.8
    s = [svg_open("QP trong hành lang"), lane_axes(x0 - 20, x1 + 20, yc, ppm)]
    for sg in (-1, 1):
        s.append(f'<rect x="{x0 - 20}" y="{yc - 1.75 * ppm if sg > 0 else yc + cor * ppm:.1f}" width="{x1 - x0 + 40}" '
                 f'height="{(1.75 - cor) * ppm:.1f}" fill="var(--danger-tint)"/>')
        s.append(f'<line x1="{x0 - 20}" x2="{x1 + 20}" y1="{yc - sg * cor * ppm:.1f}" y2="{yc - sg * cor * ppm:.1f}" stroke="var(--text)" '
                 f'stroke-width="1.4" stroke-dasharray="4 3"/>')
    s.append(T(x1 + 20, yc - cor * ppm - 6, "biên hành lang", 11.5, "ink", "end"))
    s.append(curve(pts, color, 4))
    s.append(f'<circle cx="{pts[0][0]:.1f}" cy="{pts[0][1]:.1f}" r="7" fill="{color}" stroke="#fff" stroke-width="2.5"/>')
    s.append(T(pts[0][0] + 14, pts[0][1] - 12, "d₀", 13, "ink", weight=600))
    s.append(T(x0 - 20, yc + 1.75 * ppm + 16, "hành lang = bề rộng làn − bề rộng xe", 11.5))
    steps = np.arange(30) * 0.1 + 0.05
    jerk = qval(co, steps, 3)
    by0, bh = 276, 70
    sc = bh / 2 / (np.max(np.abs(jerk)) * 1.1)
    bw = (x1 - x0) / 30
    s.append(T(x0, by0 - 12, "biến của QP: jerk j₁ … j₃₀, mỗi bước 0,1 s", 12, "ink", weight=600))
    s.append(f'<line x1="{x0}" x2="{x1}" y1="{by0 + bh / 2}" y2="{by0 + bh / 2}" stroke="var(--line)"/>')
    for i, jv in enumerate(jerk):
        h = jv * sc
        s.append(f'<rect x="{x0 + i * bw + 1.5:.1f}" y="{by0 + bh / 2 - max(h, 0):.1f}" width="{bw - 3:.1f}" height="{abs(h):.1f}" rx="2" fill="{color}" fill-opacity=".75"/>')
    s.append(T(0, 376, "Minh họa: hình dạng quintic làm ví dụ; nghiệm thật do ADMM tìm trong hành lang.", 11))
    return "".join(s) + "</svg>"


def diagram_driver(color: str) -> str:
    Tt, spd, end, peak = 3.0, 25.0, 3.0, 1.5
    co = quintic_coeffs(-0.3, 0.0, 0.0, 0.0, Tt)
    t = np.linspace(0, Tt, 160)
    base = qval(co, t)
    final = base + 0.42 * bump(t, peak, end)
    x0, x1, yc, ppm = 50, 700, 100, 44
    sx = (x1 - x0) / (spd * Tt)
    P_ = lambda arr: [(x0 + spd * a * sx, yc - b * ppm) for a, b in zip(t, arr)]
    s = [svg_open("quintic cộng hiệu chỉnh dạng driver model"), lane_axes(x0 - 20, x1 + 20, yc, ppm)]
    pb, pf = P_(base), P_(final)
    s.append(f'<path d="M{" L".join(f"{x:.1f},{y:.1f}" for x, y in pf)} L{" L".join(f"{x:.1f},{y:.1f}" for x, y in reversed(pb))} Z" fill="{color}" fill-opacity=".14"/>')
    s.append(curve(pb, GREY, 2.6, dash="7 6"))
    s.append(curve(pf, color, 4))
    xp = x0 + spd * peak * sx
    s.append(f'<line x1="{xp:.1f}" x2="{xp:.1f}" y1="{yc - 1.75 * ppm - 10:.1f}" y2="{yc + 1.75 * ppm:.1f}" stroke="var(--text)" stroke-width="1.2" stroke-dasharray="3 3"/>')
    s.append(T(xp + 6, yc - 1.75 * ppm - 14, "t_p: xe tới tiếp điểm", 12, "ink", weight=600))
    s.append(T(x0 - 20, yc - 1.75 * ppm - 14, "vạch trong cua", 12, "ink", weight=600))
    s.append(T(x0 - 20, yc + 1.75 * ppm + 16, "vạch ngoài cua", 11.5))
    s.append(f'<circle cx="{pf[0][0]:.1f}" cy="{pf[0][1]:.1f}" r="7" fill="{color}" stroke="#fff" stroke-width="2.5"/>')
    ly = yc + 1.75 * ppm + 38
    s.append(f'<line x1="{x0 + 8}" x2="{x0 + 52}" y1="{ly}" y2="{ly}" stroke="{GREY}" stroke-width="2.6" stroke-dasharray="7 6"/>')
    s.append(T(x0 + 60, ly + 4, "quintic", 12, "ink"))
    s.append(f'<line x1="{x0 + 150}" x2="{x0 + 194}" y1="{ly}" y2="{ly}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
    s.append(T(x0 + 202, ly + 4, "quintic + A·h(t)", 12, "ink"))
    mw, mh, my = 290, 56, 292
    s.append(mini(50, my, mw, mh, (t, bump(t, peak, end)), "hình dạng h(t): hai nửa smoothstep bậc 7", color, mark_ends=False))
    cx0, cw = 50 + mw + 60, 300
    s.append(T(cx0, my - 10, "ứng viên của lấy mẫu a_y", 12, "ink", weight=600))
    X = lambda a: cx0 + a / end * cw
    Y = lambda a: my + mh / 2 - a / 0.5 * mh / 2
    s.append(f'<line x1="{cx0}" x2="{cx0 + cw}" y1="{my + mh / 2}" y2="{my + mh / 2}" stroke="var(--line)"/>')
    for pk in (0.35, 0.6):
        for sg in (1, -1):
            for amp in (0.15, 0.3):
                s.append(curve([(X(a), Y(sg * amp * b)) for a, b in zip(t, bump(t, pk * end, end))], color, 1.6, op=.35))
    s.append(curve([(X(a), Y(0.3 * b)) for a, b in zip(t, bump(t, 0.6 * end, end))], color, 3))
    s.append(T(0, 376, "Minh họa: d₀ = −0,3 m (phía ngoài), A = 0,42 m. Trục ngang phóng đại.", 11))
    return "".join(s) + "</svg>"


def diagram_mlp(color: str) -> str:
    """Hàng trên: một chu kỳ của QP (kiến trúc gốc). Hàng dưới: MLP và ba chỗ nó thêm vào hoặc thay thế."""
    qpc, mc = COLOR["qp"], COLOR["mlp"]

    def box(x, y, w, h, title, sub="", fill="#f5f5f7", stroke="none", dash=False, ts=13):
        r = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="13" fill="{fill}" stroke="{stroke}" stroke-width="2"'
             f'{" stroke-dasharray=\"6 4\"" if dash else ""}/>')
        r += T(x + w / 2, y + h / 2 + (-3 if sub else 5), title, ts, "ink", "middle", 650)
        if sub:
            r += T(x + w / 2, y + h / 2 + 13, sub, 11, "", "middle")
        return r

    def arrow(x1, y1, x2, y2, col=GREY, w=2):
        # đầu mũi theo hướng đoạn thẳng (ngang hoặc dọc)
        if abs(x2 - x1) >= abs(y2 - y1):
            sg = 1 if x2 > x1 else -1
            return (f'<line x1="{x1}" y1="{y1}" x2="{x2 - 7 * sg}" y2="{y2}" stroke="{col}" stroke-width="{w}"/>'
                    f'<path d="M{x2} {y2} l{-9 * sg} -5 v10 z" fill="{col}"/>')
        sg = 1 if y2 > y1 else -1
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2 - 7 * sg}" stroke="{col}" stroke-width="{w}"/>'
                f'<path d="M{x2} {y2} l-5 {-9 * sg} h10 z" fill="{col}"/>')
    qfill = hex_rgba(qpc, .14)
    wst, g = 128, 25
    cx = [i * (wst + g) + wst / 2 for i in range(5)]
    sy, sh = 36, 74
    s = [svg_open("kiến trúc QP và ba chỗ MLP thêm vào hoặc thay thế")]
    s.append(T(0, 22, "MỘT CHU KỲ CỦA QP", 11.5, "", weight=700, fill=qpc))
    stages = [("Đầu vào", "trạng thái, lane, offset"), ("Dựng bài toán", "trọng số w, ràng buộc"),
              ("Khởi tạo x⁰", "nghiệm chu kỳ trước"), ("ADMM, k vòng", "giải KKT, kẹp, cập nhật"),
              ("Jerk j₁ … j₃₀", "tích phân thành path")]
    hit = {1: True, 2: True, 4: True}     # khâu được MLP thêm vào hoặc thay thế
    for i, (t, sub) in enumerate(stages):
        x = cx[i] - wst / 2
        s.append(box(x, sy, wst, sh, t, sub, qfill, qpc))
        if hit.get(i):
            s.append(f'<rect x="{x - 4}" y="{sy - 4}" width="{wst + 8}" height="{sh + 8}" rx="16" fill="none" stroke="{mc}" stroke-width="2.4" stroke-dasharray="6 4"/>')
        if i < 4:
            s.append(arrow(x + wst, sy + sh / 2, x + wst + g, sy + sh / 2, qpc))
    # ba chỗ của MLP
    cy, ch, cw = 186, 58, 146
    chips = [(cx[1], "② trọng số", "thay w cố định"), (cx[2], "① jerk khởi tạo", "thay nghiệm chu kỳ trước"),
             (667.0, "③ jerk trực tiếp", "bỏ dựng bài toán và ADMM")]
    for x, t, sub in chips:
        s.append(arrow(x, cy, x, sy + sh + 5, mc, 2.4))
        s.append(box(x - cw / 2, cy, cw, ch, t, sub, hex_rgba(mc, .22), mc, ts=13))
    s.append(T(0, cy + 22, "MLP thêm vào", 11.5, "", weight=700, fill="#a87100"))
    s.append(T(0, cy + 38, "hoặc thay thế", 11.5, "", weight=700, fill="#a87100"))
    # nguồn: đặc trưng -> MLP -> ba chip
    by = 272
    s.append(f'<line x1="{chips[0][0]}" x2="{chips[2][0]}" y1="{by}" y2="{by}" stroke="{mc}" stroke-width="2.4"/>')
    for x, _, _ in chips:
        s.append(arrow(x, by, x, cy + ch + 5, mc, 2.4))
    my = 304
    s.append(box(0, my, 134, 56, "28 đặc trưng", "trạng thái, hành lang", ts=13))
    s.append(arrow(134, my + 28, 180, my + 28))
    s.append(box(180, my, 134, 56, "MLP 2 × 32", "ReLU", hex_rgba(mc, .22), mc, ts=13))
    s.append(f'<line x1="247" y1="{my}" x2="247" y2="{by}" stroke="{mc}" stroke-width="2.4"/>')
    s.append(f'<line x1="247" x2="{chips[0][0]}" y1="{by}" y2="{by}" stroke="{mc}" stroke-width="2.4"/>')
    s.append(T(340, my + 22, "một MLP chung, huấn luyện trên nghiệm QP 1000 vòng", 11.5))
    s.append(T(340, my + 40, "① và ② vẫn giải QP; ③ không có QP (đối chứng)", 11.5))
    return "".join(s) + "</svg>"


def card(title: str, body: str) -> str:
    return f'<div class="card"><h4>{esc(title)}</h4>{body}</div>'


def eq(lines: list[str]) -> str:
    return f'<div class="eq">{"<br>".join(lines)}</div>'


def chips(items: list[str]) -> str:
    return '<div class="chips">' + "".join(f'<span class="chip">{i}</span>' for i in items if i) + "</div>"


def admm_card() -> str:
    box = lambda t: f'<span class="chip" style="background:#fff;border-radius:10px">{t}</span>'
    return card("Một vòng ADMM, lặp qp_iters lần (10 đến 150)",
                f'<div class="eq" style="font-size:14px;line-height:2">{box("<i>x</i> ← giải KKT (khối 30 × 30)")}<br>'
                f'{box("<i>z</i> ← kẹp(<i>Ax</i>) vào cận")}<br>{box("<i>y</i> ← <i>y</i> + ρ(<i>Ax</i> − <i>z</i>)")}</div>'
                f'<p class="cap" style="margin-top:6px;font-size:13px">Khởi tạo nóng từ chu kỳ trước.</p>')


def intro_page(c: Ctx) -> tuple[str, str, str]:
    """(cỡ chữ và nội dung h1, lede, nội dung cột phải)."""
    sid, P = c.sec["id"], c.P
    if sid == "quintic":
        v = P["configs"]["quintic_duration"].get("values") or (c.D["configs"]["quintic_duration"].get("values") or {})
        cards = (card("Công thức", eq([
            "<i>d</i>(<i>t</i>) = <i>a</i><sub>0</sub> + <i>a</i><sub>1</sub><i>t</i> + … + <i>a</i><sub>5</sub><i>t</i><sup>5</sup>",
            "<small>đầu</small>  <i>d</i>(0) = <i>d</i><sub>0</sub>, <i>ḋ</i>(0) = <i>v</i><sub>0</sub>, <i>d̈</i>(0) = <i>a</i><sub>0</sub>",
            "<small>cuối</small>  <i>d</i>(<i>T</i>) = <i>d</i>*, <i>ḋ</i>(<i>T</i>) = 0, <i>d̈</i>(<i>T</i>) = 0"]))
                 + card("Cách làm", '<p class="cap">Sáu điều kiện, sáu hệ số, <b>giải đóng</b>, không lặp. Chưa đạt giới hạn a_y hoặc jerk thì tăng <i>T</i> '
                        'từng 0,25 s tới <b>T_max</b>.</p>' + chips([f"T_hwa <b>{nf(v.get('T_hwa', 3.0), 1)} s</b>", f"T_recenter <b>{nf(v.get('T_recenter', 3.5), 1)} s</b>"])))
        return ("--fs:116px", "Quintic", "Một đa thức bậc 5 nối trạng thái hiện tại của xe với tâm làn.", diagram_quintic(c.color) + f'<div class="cards">{cards}</div>')
    if sid == "qp":
        cards = (card("Bài toán", eq([
            "min  <i>w</i><sub>jerk</sub>·Σ<i>j</i>² + <i>w</i><sub>dev</sub>·Σ(<i>d</i> − <i>o</i>)²",
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;+ <i>w</i><sub>cont</sub>·Σ(<i>d</i> − <i>d</i><sub>cũ</sub>)² + …",
            "<small>với</small>  |<i>a<sub>y</sub></i>| ≤ aysmax",
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;|jerk path| ≤ 0,9·jerk<sub>max</sub>",
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;|<i>d</i>| ≤ hành lang"])) + admm_card())
        return ("--fs:250px", "QP", "Tối ưu chuỗi jerk 30 bước, có ràng buộc gia tốc ngang, jerk và hành lang.", diagram_qp(c.color) + f'<div class="cards">{cards}</div>')
    if sid == "driver":
        cards = (card("Công thức", eq([
            "<i>d</i>(<i>t</i>) = <i>d</i><sub>quintic</sub>(<i>t</i>) + <i>A</i>·<i>h</i>(<i>t</i>)",
            "<i>s</i><sub>7</sub>(<i>x</i>) = <i>x</i>⁴(35 − 84<i>x</i> + 70<i>x</i>² − 20<i>x</i>³)",
            "<small><i>h</i> = <i>s</i><sub>7</sub> lên tới đỉnh <i>t</i><sub>p</sub>, rồi xuống 0 tại <i>t</i><sub>cuối</sub></small>"])
                 + chips(["không có QP", "T10 giữ nguyên giới hạn"]))
                 + card("Hai cách chọn đỉnh và biên độ",
                        '<p class="cap" style="margin-bottom:8px"><b>Tangent point</b> (Land và Lee 1994): đỉnh khi xe tới tiếp điểm của tia nhìn trên vạch trong; chỉ đi vào trong cua.</p>'
                        '<p class="cap"><b>Lấy mẫu a_y</b>: chọn ứng viên có a_y dự báo nhỏ nhất, jerk trong dung sai.</p>'))
        return ("--fs:86px;line-height:1", "Quintic +<br>Driver<br>model", "Quintic cộng một hiệu chỉnh ngang như người lái cắt cua.", diagram_driver(c.color) + f'<div class="cards">{cards}</div>')
    wb = (P["configs"].get("qp_jerk_admm_mlp_warmstart_it025", {}).get("cost") or {}).get("weights_bytes")
    cards = (card("Ba chỗ MLP thêm vào hoặc thay thế", eq([
        "① <i>x</i><sup>0</sup> = clip(MLP(<i>φ</i>))   <small>warm start</small>",
        "② (<i>w</i><sub>dev</sub>, <i>w</i><sub>jerk</sub>, <i>a</i><sub>comfort</sub>) = MLP(<i>φ</i>)",
        "③ <i>j</i> = clip(MLP(<i>φ</i>))   <small>không QP</small>"]))
             + card("Huấn luyện", '<p class="cap">140 kịch bản sinh riêng, 9 879 cửa sổ. Nhãn: nghiệm QP 1000 vòng. Không dùng dòng hay seed của bộ kiểm.</p>'
                    + chips([f"trọng số <b>{nf(wb / 1000, 1)} KB</b>" if wb else "", "float32, C11, không heap"])))
    return ("--fs:160px", "QP +<br>MLP", "Giữ khung QP; MLP thêm vào hoặc thay thế một khâu.", diagram_mlp(c.color) + f'<div class="cards">{cards}</div>')


# ---------- tổng quan: biểu đồ 2D giữa các thuật toán ----------

# Mỗi thuật toán một cấu hình đại diện. Màu theo phần, hình theo thuật toán; điểm trùng nhau thì vẽ chồng đồng tâm (to trước, nhỏ sau).
ALGS = [
    ("quintic_duration", "Quintic", "quintic", "circle", 11),
    ("qp_jerk_admm", "QP 150 vòng", "qp", "circle", 11),
    ("quintic_tangent_point", "Tangent point", "driver", "tri", 9.5),
    ("quintic_ay_sampling", "Lấy mẫu a_y", "driver", "square", 6.5),
    ("qp_jerk_admm_mlp_warmstart_it025", "MLP warm start 25 vòng", "mlp", "circle", 7.5),
    ("qp_jerk_admm_mlp_weights", "MLP chọn trọng số", "mlp", "diamond", 7),
    ("mlp_jerk_direct", "MLP trực tiếp †", "mlp", "ring", 8),
]
TOL = {"dlc": 0.01, "ay": 0.1, "jv": 0.1}      # dung sai của study (PP-TS-031, giả thuyết H1)


def alg_mark(x: float, y: float, shape: str, size: float, col: str, ring: bool = True) -> str:
    st = 'stroke="#fff" stroke-width="2"' if ring else ""
    if shape == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size}" fill="{col}" {st}/>'
    if shape == "square":
        return f'<rect x="{x - size:.1f}" y="{y - size:.1f}" width="{2 * size}" height="{2 * size}" rx="1.5" fill="{col}" {st}/>'
    if shape == "diamond":
        return f'<path d="M{x:.1f} {y - size * 1.3:.1f} L{x + size * 1.3:.1f} {y:.1f} L{x:.1f} {y + size * 1.3:.1f} L{x - size * 1.3:.1f} {y:.1f} Z" fill="{col}" {st}/>'
    if shape == "tri":
        return (f'<path d="M{x:.1f} {y - size * 1.15:.1f} L{x + size * 1.1:.1f} {y + size * .85:.1f} L{x - size * 1.1:.1f} {y + size * .85:.1f} Z" '
                f'fill="{col}" {st} stroke-linejoin="round"/>')
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size}" fill="#fff" stroke="{col}" stroke-width="3.2"/>'


def alg_points(D: dict, P: dict, S: Samples, mx: dict, my: dict) -> list[dict]:
    """Mỗi điểm: trung bình và khoảng tứ phân vị (từ từng lượt) theo hai trục."""
    def val(cfg, spec):
        kind = spec["kind"]
        if kind == "metric":
            key = metric_key(P, METRICS[spec["m"]]["mid"], METRICS[spec["m"]]["contains"])
            v = [a for a, _ in S.values(cfg, key)]
            return absval(P, cfg, key), None
        if kind == "p99":
            v = [a for a, _ in S.values(cfg, P99_KEY)]
            return (P["configs"][cfg]["cost"] or {}).get("p99_median_ms"), None
        fails = sum(1 for _, f in S.run_fails(cfg) if f)
        return float(fails), None
    out = []
    for cfg, name, sec, shape, size in ALGS:
        if cfg not in P["configs"]:
            continue
        x, xi = val(cfg, mx)
        y, yi = val(cfg, my)
        if x is None or y is None:
            continue
        out.append({"cfg": cfg, "name": name, "col": COLOR[sec], "shape": shape, "size": size, "x": x, "y": y, "xi": xi, "yi": yi})
    return out


def hand_arrow(ax: float, ay: float, bx: float, by: float, seed: int = 1) -> str:
    """Mũi tên vẽ tay: đường cong nhẹ, nét đôi lệch nhau, đầu mũi hai nét không đều. Tất định theo seed."""
    st = [seed * 9301 + 49297]

    def rnd() -> float:
        st[0] = (st[0] * 9301 + 49297) % 233280
        return st[0] / 233280 * 2 - 1
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    off = ln * (.16 + .06 * rnd()) * (1 if seed % 2 else -1)
    out = []
    for k, (wd, op) in enumerate(((1.7, .9), (1.0, .45))):
        j = 0 if k == 0 else 1.6
        c1 = (ax + dx * .33 + nx * off + rnd() * 2 + j, ay + dy * .33 + ny * off + rnd() * 2 - j)
        c2 = (ax + dx * .68 + nx * off * .8 + rnd() * 2 - j, ay + dy * .68 + ny * off * .8 + rnd() * 2 + j)
        out.append(f'<path d="M{ax + j * .5:.1f},{ay - j * .5:.1f} C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {bx:.1f},{by:.1f}" fill="none" '
                   f'stroke="#3a3a3c" stroke-width="{wd}" stroke-linecap="round" opacity="{op}"/>')
        ex, ey = bx - c2[0], by - c2[1]
        ang = math.atan2(ey, ex)
        for sgn in (1, -1):
            a2 = ang + math.pi + sgn * (math.radians(26) + .08 * rnd())
            ll = 8 + 1.5 * rnd()
            out.append(f'<path d="M{bx:.1f},{by:.1f} L{bx + math.cos(a2) * ll:.1f},{by + math.sin(a2) * ll:.1f}" stroke="#3a3a3c" stroke-width="{wd}" '
                       f'stroke-linecap="round" opacity="{op}"/>')
    return "".join(out)


def _seg_cross(p1, p2, p3, p4) -> bool:
    """Hai đoạn thẳng cắt nhau ở phần trong (không tính đầu mút chung)."""
    def ccw(a, b, c):
        return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2, d3, d4 = ccw(p3, p4, p1), ccw(p3, p4, p2), ccw(p1, p2, p3), ccw(p1, p2, p4)
    return d1 * d2 < -1e-6 and d3 * d4 < -1e-6


def _seg_point(a, b, p) -> float:
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(ax + t * dx - p[0], ay + t * dy - p[1])


def _seg_box(a, b, box) -> bool:
    x, y, w, h = box
    for k in range(0, 21):
        px, py = a[0] + (b[0] - a[0]) * k / 20, a[1] + (b[1] - a[1]) * k / 20
        if x - 2 <= px <= x + w + 2 and y - 2 <= py <= y + h + 2:
            return True
    return False


def scatter2d(pts: list[dict], mx: dict, my: dict, *, W: int = 560, H: int = 450) -> str:
    """Trục thường: gốc ở góc dưới trái, giá trị tăng sang phải và lên trên, bắt đầu từ 0. Mũi tên ở góc chỉ hướng tốt hơn.
    Mỗi thuật toán một nhãn đặt xa, nối bằng mũi tên vẽ tay; mũi tên không cắt nhau, không đi qua chấm hay nhãn khác."""
    L, B, Tp, R = 62, 50, 58, 16
    px0, px1, py0, py1 = L, W - R, Tp, H - B

    def rng(key):
        vals = [p[key] for p in pts]
        lo = 0.0 if min(vals) >= 0 else min(vals) * 1.15
        return lo, max(vals) * 1.12 + (0 if max(vals) else 1)
    xlo, xhi = rng("x")
    ylo, yhi = rng("y")
    xf = lambda v: px0 + (v - xlo) / (xhi - xlo) * (px1 - px0)
    yf = lambda v: py1 - (v - ylo) / (yhi - ylo) * (py1 - py0)
    s = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(mx["label"])} và {esc(my["label"])}">']
    for t in nice_ticks(xlo, xhi, 5):
        s.append(f'<line x1="{xf(t):.1f}" x2="{xf(t):.1f}" y1="{py0}" y2="{py1}" stroke="var(--grid)"/>' + T(xf(t), py1 + 16, nf(t, mx["dec"]) if mx.get("dec") is not None else tick_label(t), 11.5, anchor="middle"))
    for t in nice_ticks(ylo, yhi, 5):
        s.append(f'<line x1="{px0}" x2="{px1}" y1="{yf(t):.1f}" y2="{yf(t):.1f}" stroke="var(--grid)"/>' + T(px0 - 8, yf(t) + 4, nf(t, my["dec"]) if my.get("dec") is not None else tick_label(t), 11.5, anchor="end"))
    s.append(f'<line x1="{px0}" x2="{px1}" y1="{py1}" y2="{py1}" stroke="var(--line)"/><line x1="{px0}" x2="{px0}" y1="{py0}" y2="{py1}" stroke="var(--line)"/>')
    arr = lambda spec, v: ("→", "←") if spec["better"] == "high" else ("←", "→")
    s.append(T((px0 + px1) / 2, H - 8, f'{esc(mx["label"])} · {"lớn hơn là tốt hơn →" if mx["better"] == "high" else "← nhỏ hơn là tốt hơn"}', 12, anchor="middle"))
    ytxt = f'{esc(my["label"])} · {"lớn hơn là tốt hơn →" if my["better"] == "high" else "← nhỏ hơn là tốt hơn"}'
    s.append(f'<text transform="translate(14,{(py0 + py1) / 2:.0f}) rotate(-90)" font-size="12" text-anchor="middle">{ytxt}</text>')
    # thước dung sai của study, vẽ đúng tỉ lệ ở hàng trên biểu đồ
    rx = px0
    for spec, horiz in ((mx, True), (my, False)):
        tol = TOL.get(spec.get("m"))
        if not tol:
            continue
        if horiz:
            w = tol / (xhi - xlo) * (px1 - px0)
            s.append(f'<line x1="{rx:.1f}" x2="{rx + w:.1f}" y1="30" y2="30" stroke="{INK}" stroke-width="3.2"/>' + T(rx + w + 8, 34, f"dung sai ngang {nf(tol, 2)}", 11.5))
            rx += w + 8 + 6.1 * len(f"dung sai ngang {nf(tol, 2)}") + 18
        else:
            h = tol / (yhi - ylo) * (py1 - py0)
            s.append(f'<line x1="{rx:.1f}" x2="{rx:.1f}" y1="8" y2="{8 + h:.1f}" stroke="{INK}" stroke-width="3.2"/>' + T(rx + 8, 24, f"dung sai dọc {nf(tol, 2)}", 11.5))
            rx += 8 + 6.1 * len(f"dung sai dọc {nf(tol, 2)}") + 18
    # góc tốt nhất
    right, top = mx["better"] == "high", my["better"] == "low"
    gx, gy = (px1 - 6, py1 - 8) if right and not top else (px1 - 6, py0 + 16) if right else (px0 + 8, py0 + 16) if top else (px0 + 8, py1 - 8)
    glyph_ = {(True, True): "↗", (True, False): "↘", (False, True): "↖", (False, False): "↙"}[(right, my["better"] == "high")]
    # (x tốt về phải hay trái, y tốt lên trên hay xuống dưới)
    up = my["better"] == "high"
    gy = py0 + 16 if up else py1 - 8
    gx, anc = (px1 - 6, "end") if right else (px0 + 8, "start")
    glyph_ = {(True, True): "↗", (True, False): "↘", (False, True): "↖", (False, False): "↙"}[(right, up)]
    s.append(T(gx, gy, f"tốt hơn {glyph_}" if right else f"{glyph_} tốt hơn", 12, "ink", anc, 650))
    used: list[tuple[float, float, float, float]] = [((gx - 76) if right else gx, gy - 13, 76, 18)]
    markers = [(xf(p["x"]), yf(p["y"]), p["size"]) for p in pts]
    for p in sorted(pts, key=lambda q: -q["size"]):
        s.append(alg_mark(xf(p["x"]), yf(p["y"]), p["shape"], p["size"], p["col"]))
    # nhãn: mỗi thuật toán một nhãn, đặt xa chấm
    fs, lh = 10.5, 13
    arrows: list[tuple[tuple, tuple]] = []
    crowd = lambda i: sum(1 for j in range(len(pts)) if j != i and math.hypot(markers[i][0] - markers[j][0], markers[i][1] - markers[j][1]) < 60)
    for i in sorted(range(len(pts)), key=lambda k: -crowd(k)):
        p = pts[i]
        cx, cy, rad = markers[i]
        w = 5.9 * len(p["name"])
        best = None
        for strict in (True, False):
            for dist in range(100, 300, 20):
                for ang in range(0, 360, 12):
                    dx, dy = math.cos(math.radians(ang)) * dist, math.sin(math.radians(ang)) * dist
                    tx, ty = cx + dx, cy + dy
                    right_ = dx >= 0
                    box = (tx if right_ else tx - w, ty - lh / 2, w, lh)
                    if box[0] < px0 + 4 or box[0] + w > W - 6 or box[1] < py0 + 4 or box[1] + lh > py1 - 4:
                        continue
                    if any(not (box[0] + w + 5 < u[0] or u[0] + u[2] + 5 < box[0] or box[1] + lh + 4 < u[1] or u[1] + u[3] + 4 < box[1]) for u in used):
                        continue
                    A = (box[0] - 5 if right_ else box[0] + w + 5, ty)
                    vx, vy = cx - A[0], cy - A[1]
                    ln = math.hypot(vx, vy) or 1
                    B = (cx - vx / ln * (rad + 5), cy - vy / ln * (rad + 5))
                    if any(math.hypot(mx_ - (box[0] + max(0, min(w, mx_ - box[0]))), my_ - (box[1] + max(0, min(lh, my_ - box[1])))) < ms + 8 for mx_, my_, ms in markers):
                        continue
                    if strict:
                        if any(_seg_point(A, B, (mx_, my_)) < ms + 5 for j, (mx_, my_, ms) in enumerate(markers) if j != i and math.hypot(mx_ - cx, my_ - cy) > 8):
                            continue
                        if any(_seg_cross(A, B, a2, b2) for a2, b2 in arrows) or any(_seg_box(A, B, u) for u in used):
                            continue
                    score = dist + abs(dy) * .35
                    if best is None or score < best[0]:
                        best = (score, box, right_, A, B, ty)
            if best:
                break
        if best is None:
            continue
        _, box, right_, A, B, ty = best
        used.append(box)
        arrows.append((A, B))
        s.append(T(box[0] if right_ else box[0] + w, ty + 3.5, esc(p["name"]), fs, "ink", "start" if right_ else "end", 600))
        s.append(hand_arrow(A[0], A[1], B[0], B[1], seed=i * 7 + 3))
    return "".join(s) + "</svg>"


def alg_legend() -> str:
    items = ""
    for cfg, name, sec, shape, size in ALGS:
        items += f'<span>{glyph(alg_mark(8, 8, shape, min(size, 7) * (.85 if shape != "ring" else .75), COLOR[sec], False), 16)}{esc(name)}</span>'
    return (f'<div class="legend">{items}</div>'
            f'<div class="legend"><span>mỗi điểm là trung bình các lượt test</span>'
            f'<span>hình lồng nhau: kết quả gần như trùng</span>'
            f'<span>† LCC lái ít chu kỳ hơn mốc, chỉ số chỉ tính phần còn lái</span></div>')


OV_CHARTS = [
    (dict(kind="metric", m="dlc", better="high", label="DLC nhỏ nhất của xe [m]", dec=2), dict(kind="metric", m="jv", better="low", label="jerk ngang lớn nhất của xe [m/s³]", dec=1)),
    (dict(kind="metric", m="lat", better="low", label="lệch tâm làn của path [m]", dec=2), dict(kind="metric", m="ay", better="low", label="a_y lớn nhất của xe [m/s²]", dec=1)),
    (dict(kind="p99", better="low", label="p99 thời gian tính [ms]", dec=1), dict(kind="metric", m="jv", better="low", label="jerk ngang lớn nhất của xe [m/s³]", dec=1)),
    (dict(kind="fails", better="low", label="số lượt trượt requirement (trên 64)", dec=0), dict(kind="metric", m="dlc", better="high", label="DLC nhỏ nhất của xe [m]", dec=2)),
]


def page_overview(D: dict, P: dict, S: Samples, i: int, j: int, titles: tuple[str, str]) -> str:
    cells = ""
    for (mx, my), t in zip(OV_CHARTS[i:j], titles):
        pts = alg_points(D, P, S, mx, my)
        cells += f'<div><div style="font-size:14.5px;font-weight:650;margin:0 0 4px">{esc(t)}</div>{scatter2d(pts, mx, my)}</div>'
    return alg_legend() + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:32px">{cells}</div>'


def diagram_overview() -> str:
    q, p, d, m = COLOR["quintic"], COLOR["qp"], COLOR["driver"], COLOR["mlp"]

    def box(x, y, w, h, title, sub, col, fill):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{col}" stroke-width="2"/>'
                + T(x + w / 2, y + h / 2 - 2, title, 14.5, "ink", "middle", 680) + T(x + w / 2, y + h / 2 + 15, sub, 11.5, "", "middle"))

    def row(y, name, sub, col, plus, chips_, ccol):
        o = box(0, y, 160, 78, name, sub, col, hex_rgba(col, .14))
        o += f'<line x1="160" x2="206" y1="{y + 39}" y2="{y + 39}" stroke="{GREY}" stroke-width="2"/><path d="M214 {y + 39} l-9 -5 v10 z" fill="{GREY}"/>'
        o += f'<rect x="214" y="{y}" width="526" height="78" rx="14" fill="#f5f5f7"/>' + T(230, y + 22, plus, 11.5, "", weight=700, fill=ccol if ccol != m else "#a87100")
        n = len(chips_)
        cw = (526 - 32 - 10 * (n - 1)) / n
        for k, (t, sub2) in enumerate(chips_):
            x = 230 + k * (cw + 10)
            o += (f'<rect x="{x:.1f}" y="{y + 32}" width="{cw:.1f}" height="38" rx="10" fill="#fff" stroke="{ccol}" stroke-width="1.8"/>'
                  + T(x + cw / 2, y + 48, t, 12.5, "ink", "middle", 640) + T(x + cw / 2, y + 62, sub2, 10.5, "", "middle"))
        return o
    s = [svg_open("họ thuật toán")]
    s[0] = s[0].replace(f'height="{DH}" viewBox="0 0 {DW} {DH}"', 'height="200" viewBox="0 0 740 200"')
    s.append(row(10, "Quintic", "đa thức bậc 5", q, "+ DRIVER MODEL", [("Tangent point", "đỉnh tại tiếp điểm"), ("Lấy mẫu a_y", "chọn ứng viên theo a_y")], d))
    s.append(row(112, "QP", "ADMM, 10 đến 150 vòng", p, "+ MLP", [("Warm start", "jerk khởi tạo"), ("Chọn trọng số", "w theo tình huống"), ("Trực tiếp †", "không QP, đối chứng")], m))
    return "".join(s) + "</svg>"


def overview_intro() -> tuple[str, str, str, str]:
    rep = "".join(f"<li>{esc(n)}</li>" for _, n, *_ in ALGS)
    cards = (card("Cách đọc", '<p class="cap" style="margin-bottom:8px">Mỗi điểm là <b>trung bình toàn bộ phần test</b> (50 đến 64 lượt) của một thuật toán. '
                  'Trục thường, bắt đầu từ 0; mũi tên ở góc biểu đồ chỉ hướng tốt hơn. Từng lượt xem ở các phần sau.</p><p class="cap">Thước đen là dung sai của study: hai điểm gần nhau hơn thước thì chưa phân biệt được.</p>')
             + card("Cấu hình đại diện", f'<ul class="cap" style="margin:0;padding-left:18px">{rep}</ul>'))
    return ("--fs:150px", "Tổng<br>quan", "Bảy thuật toán đặt cạnh nhau trên cùng phần test.", diagram_overview() + f'<div class="cards">{cards}</div>')


# ---------- ráp trang ----------

class Doc:
    def __init__(self, D: dict, P: dict):
        self.D, self.P = D, P
        self.items: list[tuple] = []   # (kind, section, color, title, lede, body)

    def add(self, c: Ctx, title: str, lede: str, body: str) -> None:
        self.items.append(("data", c.sec["name"], c.color, title, lede, body))

    def add_intro(self, c: Ctx, style: str, h1: str, lede: str, right: str) -> None:
        self.items.append(("intro", c.sec["name"], c.color, h1, lede, (style, right)))

    def add_free(self, kind: str, sec: str, col: str, title: str, lede: str, body) -> None:
        self.items.append((kind, sec, col, title, lede, body))

    def render(self) -> str:
        n = len(self.items)
        first = self.P["configs"].get("quintic_duration") or next(iter(self.P["configs"].values()), {})
        runs, run = first.get("runs"), first.get("run_id", "")
        tag = " · NHÁP" if self.D.get("draft", True) else ""
        out, idx, seen = [], 0, {}
        for k, (kind, sec, col, title, lede, body) in enumerate(self.items, start=1):
            if sec not in seen:
                if sec != "Tổng quan":
                    idx += 1
                seen[sec] = idx
            foot = (f'<div class="ft"><span>{esc(self.D["study"])} · phần test, {runs} lượt mỗi cấu hình · {esc(run)}{tag}</span>'
                    f'<span>{k} / {n}</span></div>')
            if kind == "intro":
                style, right = body
                out.append(f'<section class="page" style="--c:{col}"><div class="ig"><div class="il"><div class="bar"></div>'
                           f'<div class="k">{"Mở đầu" if sec == "Tổng quan" else f"Phần {seen[sec]} / 4"}</div><h1 style="{style}">{title}</h1><p>{esc(lede)}</p></div>'
                           f'<div class="ir">{right}</div></div>{foot}</section>')
            else:
                out.append(f'<section class="page" style="--c:{col}"><div><div class="kick"><i></i>{esc(sec) if sec == "Tổng quan" else f"Phần {seen[sec]} · {esc(sec)}"}</div>'
                           f'<h2>{esc(title)}</h2>{f"<p class=lede>{esc(lede)}</p>" if lede else ""}</div>'
                           f'<div class="body">{body}</div>{foot}</section>')
        return "".join(out)


def build(D: dict) -> str:
    P = D["parts"].get("test") or next(iter(D["parts"].values()))
    S = Samples(D)
    doc = Doc(D, P)
    style, h1, lede, right = overview_intro()
    doc.add_free("intro", "Tổng quan", INK, h1, lede, (style, right))
    doc.add_free("data", "Tổng quan", INK, "An toàn, bám làn và độ êm", "", page_overview(D, P, S, 0, 2, ("An toàn × độ êm", "Bám làn × độ êm")))
    doc.add_free("data", "Tổng quan", INK, "Chi phí và độ tin cậy", "", page_overview(D, P, S, 2, 4, ("Độ êm × thời gian tính", "Độ tin cậy × an toàn")))
    for sec in SECTIONS:
        c = Ctx(D, P, S, sec)
        if not any(not r["ref"] for r in c.rows):
            continue
        style, h1, lede, right = intro_page(c)
        doc.add_intro(c, style, h1, lede, right)
        doc.add(c, "An toàn và bám làn", "", page_strips(c, ["dlc", "ay", "lat"]))
        doc.add(c, "Độ êm", "", page_strips(c, ["jr", "jp", "jv", "st"]))
        doc.add(c, "Linh hoạt giữa vehicle profile", "Cùng một bản build và một bộ calibration chạy trên ba vehicle profile.",
                page_strips(c, ["dlc", "ay", "jv", "lat"], mode="prof"))
        doc.add(c, "Trượt requirement", "", page_failures(c))
        doc.add(c, "Chi phí phần cứng", "", page_cost(c))
        if sec["id"] == "qp":
            doc.add(c, "Số vòng và độ chính xác", "Ít vòng hơn thì nhanh hơn, nhưng lệch khỏi nghiệm hội tụ bao nhiêu?",
                    iter_block(c, [("qp_jerk_admm", "QP khởi tạo nguội", "dot", False),
                                   ("qp_jerk_admm_shift_warmstart", "khởi tạo dịch thời gian", "dia", False)]))
        if sec["id"] == "driver":
            doc.add(c, "Mức tác động của hiệu chỉnh", "Hiệu chỉnh đổi path ở bao nhiêu phần chu kỳ?", page_activation(c))
        if sec["id"] == "mlp":
            doc.add(c, "Số vòng và độ chính xác", "Cùng trục với phần QP; xám là QP khởi tạo nguội của phần 2.",
                    iter_block(c, [("qp_jerk_admm", "QP khởi tạo nguội · phần 2", "dot", True),
                                   ("qp_jerk_admm_mlp_warmstart", "MLP warm start", "dot", False),
                                   ("qp_jerk_admm_mlp_weights", "MLP chọn trọng số", "dia", False)]))
    return doc.render()


def shell(body: str) -> str:
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1280">
<title>Generator T7 của LCC planner</title>
<style>{STYLE}</style>
</head>
<body>
{body}
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the static paged T7 generator dashboard from techniques.json")
    parser.add_argument("--data", type=Path, default=HERE / "techniques.json")
    parser.add_argument("--lang", choices=("vi", "en"), default="vi", help="en: dịch trang đã sinh qua i18n_en.py")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    data = json.loads(args.data.read_text(encoding="utf-8"))
    page = shell(build(data))
    if args.lang == "en":
        import i18n_en
        page, missed = i18n_en.translate(page)
        if missed:
            raise SystemExit("untranslated text:\n" + "\n".join(f"  {m!r}" for m in missed))
    out = args.out or HERE / ("index.html" if args.lang == "vi" else "index.en.html")
    out.write_text(page, encoding="utf-8")
    print(f"{out} ({'draft' if data.get('draft', True) else 'official'})")


if __name__ == "__main__":
    main()
