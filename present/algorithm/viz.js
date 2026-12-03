"use strict";
/* Hàm vẽ SVG dùng chung. Màu theo thực thể: q = Quintic, p = QP, e = Quintic 2 pha (ELK), n = MLP (xem :root trong index.html). */

/* Tên biến màu theo thực thể: "d" giữ alias về --drv (--elk) */
const cvar = c => {
  if (c === "e" || c === "elk") return "var(--elk)";
  if (c === "d") return "var(--drv)";
  return "var(--" + c + ")";
};
const slideHead = (planner, partLabel, title, color, isResult = false) =>
  '<div class="part-tag' + (isResult ? " result" : "") + '" style="--accent:' + cvar(color) + '">' +
  '<span class="pt-dot"></span>' +
  '<span class="pt-planner">' + planner + '</span>' +
  '<span class="pt-sep">·</span>' +
  '<span class="pt-part">' + partLabel + '</span>' +
  '</div><h2 class="slide-h">' + title + '</h2>';
const complyBar = ({ x, y, w, h = 12, ok, n, color, step, delay = 0 }) => {
  const passW = w * (ok / n);
  const bad = n - ok;
  const badW = bad > 0 ? Math.max(8, w - passW) : 0;
  const mainW = bad > 0 ? Math.max(4, w - badW) : passW;
  let out = '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="' + (h / 2) + '" fill="var(--hair)"/>';
  out += '<rect class="growx" data-in="' + step + '" style="--d:' + delay + 's" x="' + x + '" y="' + y + '" width="' + mainW.toFixed(1) + '" height="' + h + '" rx="' + (h / 2) + '" fill="' + cvar(color) + '"/>';
  if (bad > 0) {
    const bx = x + w - badW;
    out += '<rect class="growx" data-in="' + step + '" style="--d:' + (delay + 0.12).toFixed(2) + 's" x="' + bx.toFixed(1) + '" y="' + y + '" width="' + badW.toFixed(1) + '" height="' + h + '" rx="' + (h / 2) + '" fill="var(--bad)"/>';
    out += '<line class="pop" data-in="' + step + '" style="--d:' + (delay + 0.2).toFixed(2) + 's" x1="' + bx.toFixed(1) + '" y1="' + (y - 3) + '" x2="' + bx.toFixed(1) + '" y2="' + (y + h + 3) + '" stroke="var(--bad)" stroke-width="2.5"/>';
  }
  return out;
};
const fmt = (v, d = 2) => Number(v).toFixed(d).replace("-", "−").replace(".", ",");
const pct = (a, b) => { const v = Math.round((b / a - 1) * 100); return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v) + " %"; };
const seq = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const series = (lo, hi, n, f) => seq(n, i => { const x = lo + (hi - lo) * i / (n - 1); return [x, f(x)]; });

/* Nội suy phân vị trong histogram thời gian: 60 bin log từ 1 µs đến 1 s. */
function histQuantileMs(hist, p) {
  const rank = p * hist.reduce((total, count) => total + count, 0);
  let before = 0;
  for (const [k, count] of hist.entries()) {
    if (count && before + count >= rank) return 10 ** (-3 + .1 * (k + (rank - before) / count));
    before += count;
  }
  return NaN;
}

const svg = (w, h, inner, label) =>
  '<svg viewBox="0 0 ' + w + " " + h + '" width="' + w + '" height="' + h + '" role="img" aria-label="' + label + '">' + inner + "</svg>";
const txt = (x, y, s, cls = "lab", anchor = "start", extra = "") =>
  '<text class="' + cls + '" x="' + x + '" y="' + y + '" text-anchor="' + anchor + '" ' + extra + ">" + s + "</text>";

/* Hệ trục: X(v), Y(v) đổi giá trị sang toạ độ SVG */
class Plot {
  constructor({ w, h, l = 100, r = 40, t = 40, b = 84, x, y }) {
    Object.assign(this, { w, h, l, r, t, b, x, y });
  }
  X(v) { return this.l + (v - this.x[0]) / (this.x[1] - this.x[0]) * (this.w - this.l - this.r); }
  Y(v) { return this.h - this.b - (v - this.y[0]) / (this.y[1] - this.y[0]) * (this.h - this.t - this.b); }
  d(pts) { return "M" + pts.map(([a, b]) => this.X(a).toFixed(1) + " " + this.Y(b).toFixed(1)).join("L"); }
  /* Lưới ngang mảnh, nhãn trục, tiêu đề trục. xt, yt: [[giá trị, nhãn], ...] */
  frame({ xt = [], yt = [], xl = "", yl = "", baseline = null }) {
    let o = "";
    for (const [v] of yt) o += '<path class="grid" d="M' + this.l + " " + this.Y(v) + "H" + (this.w - this.r) + '"/>';
    const by = this.Y(baseline ?? this.y[0]);
    o += '<path class="axis" d="M' + this.l + " " + by + "H" + (this.w - this.r) + '"/>';
    for (const [v, s] of yt) o += txt(this.l - 16, this.Y(v) + 7, s, "tick", "end");
    for (const [v, s] of xt) o += txt(this.X(v), this.h - this.b + 36, s, "tick", "middle");
    if (yl) o += txt(this.l, this.t - 16, yl, "labm");
    if (xl) o += txt(this.w - this.r, this.h - 14, xl, "labm", "end");
    return o;
  }
}

/* Đường cong: dùng "draw" nếu muốn vẽ dần (pathLength = 1 để dash theo tỉ lệ) */
const curve = (d, cls, { draw = true, step = null, delay = 0, dur = null, id = "", extra = "" } = {}) =>
  '<path ' + (id ? 'id="' + id + '" ' : "") + 'class="ln ' + cls + (draw ? " draw" : " fade") + '" d="' + d + '" pathLength="1" ' +
  (step !== null ? 'data-in="' + step + '" ' : "") + 'style="--d:' + delay + "s" + (dur ? ";--t:" + dur + "s" : "") + '" ' + extra + "/>";

const dot = (x, y, cls, { r = 11, step = null, delay = 0, extra = "" } = {}) =>
  '<circle class="dot ' + cls + (step !== null ? " pop" : "") + '" cx="' + x + '" cy="' + y + '" r="' + r + '" ' +
  (step !== null ? 'data-in="' + step + '" ' : "") + 'style="--d:' + delay + 's" ' + extra + "/>";

/* Xe nhìn từ trên xuống, tâm tại (0,0), đầu xe hướng +x */
const car = color =>
  '<g><rect x="-36" y="-19" width="72" height="38" rx="11" fill="#fff" stroke="' + color + '" stroke-width="4.5"/>' +
  '<path d="M6 -13h15a5 5 0 0 1 5 5v16a5 5 0 0 1 -5 5h-15z" fill="' + color + '" opacity=".25"/></g>';

/* Mũi tên ống dẫn */
const arrowSvg = (w = 48) =>
  '<svg viewBox="0 0 48 24" width="' + w + '" height="' + w / 2 + '"><path d="M3 12h40m-9-8 9 8-9 8" fill="none" stroke="#9a94a9" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';

/*
 * Thanh ngang: nhãn nằm trên thanh, số ở đầu thanh, một thanh gốc vuông, đầu dữ liệu bo tròn.
 *   rows: [{label, v, c: "q"|"p"|"d"|"n", ghost}]   max: giá trị đầy trục   ref: {v, label} vạch tham chiếu
 */
function hbars({ w, rows, max, dec = 0, step = 0, rowH = 112, ref = null, unit = "" }) {
  const X = v => v / max * (w - 70), top = ref ? 44 : 0, h = top + rows.length * rowH + (ref ? 4 : 0);
  let o = "";
  if (ref) {   // vạch tham chiếu vẽ trước để nằm sau thanh; nhãn ở phía trên
    o += '<path class="ln lim fade" data-in="' + step + '" style="--d:.2s" d="M' + X(ref.v) + " 34V" + (h - 6) + '"/>' +
      txt(X(ref.v), 20, ref.label, "labm fade", "middle", 'data-in="' + step + '" style="--d:.2s"');
  }
  rows.forEach((r, i) => {
    const y0 = top + i * rowH, d = .25 + i * .3, col = cvar(r.c), fo = r.ghost ? ' fill-opacity=".4"' : "";
    o += txt(0, y0 + 26, r.label, "lab fade", "start", 'data-in="' + step + '" style="--d:' + (i * .3) + 's"');
    o += '<rect class="growx" data-in="' + step + '" style="--d:' + d + 's" x="0" y="' + (y0 + 42) + '" width="' + X(r.v) + '" height="40" rx="8" fill="' + col + '"' + fo + "/>";
    o += '<rect x="0" y="' + (y0 + 42) + '" width="12" height="40" fill="' + col + '"' + fo + ' class="fade" data-in="' + step + '" style="--d:' + d + 's"/>';
    const inside = X(r.v) > 150;   // số nằm trong thanh nếu đủ chỗ, không thì ngoài đầu thanh
    o += txt(inside ? X(r.v) - 16 : X(r.v) + 16, y0 + 73, fmt(r.v, dec) + unit, "num-lab fade", inside ? "end" : "start",
      'data-in="' + step + '" style="--d:' + (d + 1.1) + ";" + (inside ? "stroke:none;" : "") + (inside && !r.ghost ? "fill:#fff" : "") + '"');
  });
  return { html: svg(w, h, o, "Thanh ngang " + rows.map(r => r.label + " " + fmt(r.v, dec)).join(", ")), h };
}

/* Chú giải trong biểu đồ: [["q", "ứng viên", false], ["q", "sau T10", true]] (true = nét chấm) */
function legendSvg(items, x, y) {
  let o = "", cx = x;
  for (const [c, name, dotted] of items) {
    o += '<path class="ln ' + c + (dotted ? " dash" : "") + ' thin" d="M' + cx + " " + y + "h34" + '"/>' + txt(cx + 44, y + 7, name, "labm");
    cx += 44 + name.length * 11.5 + 30;
  }
  return o;
}

/*
 * Biểu đồ dumbbell: mỗi hàng là một cặp (a → b). Chấm a đứng yên, chấm b trượt từ vị trí a tới vị trí b,
 * đường nối vẽ theo. Cột phải ghi mức đổi %.
 *   rows: [{label, a, b}]   range: [min, max]   ticks: [[v, nhãn]]   dec: số chữ số thập phân
 *   limit: {v, label}  vạch giới hạn      colors: ["q", "p"]      step: bước bắt đầu hiện chuyển động
 */
function dumbbell({ w, rows, range, ticks, dec = 2, limit = null, colors = ["q", "p"], step = 0, labelW = 330, rowH = 110, top = 24, unit = "", diff = false }) {
  const l = labelW, r = 150, h = top + rows.length * rowH + 64;
  const X = v => l + (v - range[0]) / (range[1] - range[0]) * (w - l - r);
  const axisY = top + rows.length * rowH;
  let o = "";
  for (const [v, s] of ticks) {
    o += '<path class="grid" d="M' + X(v) + " " + (top - 6) + "V" + axisY + '"/>' + txt(X(v), axisY + 38, s, "tick", "middle");
  }
  o += '<path class="axis" d="M' + l + " " + axisY + "H" + (w - r) + '"/>';
  if (limit) {
    o += '<path class="ln lim fade" data-in="' + step + '" style="--d:.2s" d="M' + X(limit.v) + " " + (top - 6) + "V" + axisY + '"/>' +
      txt(X(limit.v), top - 14, limit.label, "labm fade", "middle", 'data-in="' + step + '" style="--d:.2s"');
  }
  rows.forEach((row, i) => {
    /* row.step: hàng này hiện ở ý riêng của nó (mỗi lần bấm một hàng); độ trễ khi đó tính từ lúc ý hiện */
    const st = row.step ?? step, k = row.step === undefined ? i : 0;
    const cy = top + i * rowH + rowH / 2, xa = X(row.a), xb = X(row.b), d0 = .5 + k * .35;
    const left = Math.min(xa, xb), right = Math.max(xa, xb);
    o += txt(l - 24, cy + 8, row.label, "lab fade", "end", 'data-in="' + st + '" style="--d:' + (k * .35) + 's"');
    o += '<path class="ln ' + colors[1] + ' draw" data-in="' + st + '" style="--d:' + d0 + 's;--t:1.2s" pathLength="1" d="M' + xa + " " + cy + "H" + xb + '"/>';
    o += '<circle class="dot ' + colors[0] + ' pop" data-in="' + st + '" style="--d:' + (k * .35) + 's" cx="' + xa + '" cy="' + cy + '" r="13"/>';
    o += '<circle class="dot ' + colors[1] + ' slide-x" data-in="' + st + '" style="--d:' + d0 + "s;--dx:" + (xa - xb) + 'px" cx="' + xb + '" cy="' + cy + '" r="13"/>';
    const aLeft = xa <= xb;
    o += txt(aLeft ? left - 24 : right + 24, cy + 9, fmt(row.a, dec), "num-lab fade", aLeft ? "end" : "start", 'data-in="' + st + '" style="--d:' + (k * .35 + .3) + 's"');
    o += txt(aLeft ? right + 24 : left - 24, cy + 9, fmt(row.b, dec), "num-lab fade", aLeft ? "start" : "end", 'data-in="' + st + '" style="--d:' + (d0 + 1.1) + 's"');
    o += txt(w - 8, cy + 9, diff ? (row.b >= row.a ? "+" : "−") + Math.abs(row.b - row.a) : pct(row.a, row.b), "num-lab fade", "end", 'data-in="' + st + '" style="--d:' + (d0 + 1.3) + 's"');
  });
  return { html: svg(w, h, o, "So sánh " + rows.map(r => r.label).join(", ")), h };
}
