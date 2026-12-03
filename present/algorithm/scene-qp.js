"use strict";
/*
 * Cụm 2 · QP (MLP warm start) — HWA / LCC Planner · Lab.
 * Phần 1 · Thuật toán (nhóm 0..2): 0 bài toán QP (2 ý) · 1 tuyến tính hoá a_y & ADMM (2) · 2 kiến trúc MLP warm start (2) — 0 số liệu ca cụ thể.
 * Phần 2 · Kết quả (nhóm 3..5): 3 đối chiếu PP-TS-031 (2) · 4 thời gian tính (2) · 5 sai số hội tụ vòng hở (2).
 */
(() => {
  const T31 = DATA.ts031;
  const S = Deck.scene("qp", "QP (MLP warm start) · Lab");
  addSectionTitle(S, sections.qp);

  const formula = (s, size = 30) =>
    '<div style="text-align:center;font-size:' + size + 'px;line-height:1.5;font-variant-numeric:tabular-nums">' + s + '</div>';
  const hold = "instant-exit";
  const cue = (step, delay = 0) => 'data-in="' + step + '" style="--d:' + delay + 's"';

  const arrowTip = (x, y, ang, cls, step, delay) =>
    '<path class="ln ' + cls + ' thin fade" ' + cue(step, delay) + ' d="M-13 -9L0 0L-13 9" transform="translate(' + x + " " + y + ") rotate(" + ang + ')"/>';
  function elbow(pts, cls, step, delay, dur = .7) {
    const d = "M" + pts.map(p => p.join(" ")).join("L");
    const [a, b] = [pts[pts.length - 2], pts[pts.length - 1]];
    const ang = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
    return '<path class="ln ' + cls + ' thin draw" data-in="' + step + '" style="--d:' + delay + "s;--t:" + dur + 's" pathLength="1" d="' + d + '"/>' +
      arrowTip(b[0], b[1], ang, cls, step, delay + dur * .85);
  }
  const rbox = (x, y, w, h, title, subTxt, { stroke = "var(--hair)", fill = "#fff", step = "2.0", delay = 0 } = {}) =>
    '<g class="rise" ' + cue(step, delay) + '><rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="16" fill="' + fill + '" stroke="' + stroke + '" stroke-width="2.5"/>' +
    txt(x + w / 2, y + h / 2 + (subTxt ? -5 : 8), title, "lab", "middle") +
    (subTxt ? txt(x + w / 2, y + h / 2 + 25, subTxt, "labm", "middle") : "") + "</g>";

  /* ======================================================================
   * PHẦN 1 · THUẬT TOÁN (không dùng số liệu của một ca cụ thể)
   * ====================================================================== */

  /* ---------- Slide 1 (nhóm 0, 2 ý): Bài toán QP dạng nén theo jerk ---------- */
  S.add(slideHead("HWA / LCC · Lab", "Phần 1 · Thuật toán", "Bài toán QP dạng nén theo chuỗi jerk ngang", "p"),
    { x: 80, y: 28, in: 0, out: 1, cls: hold });

  const N = 30, dt = 1 / N;
  const W = 1440, L = 100, R = 60;
  const X = t => L + t * (W - L - R);

  const intervalTicks = seq(N + 1, k => {
    const x = X(k * dt), major = k % 10 === 0;
    return '<path class="fade" data-in="0.0" style="--d:' + (k * .02).toFixed(3) +
      's;stroke:' + (major ? 'var(--ink)' : 'var(--quiet)') + ';stroke-width:' + (major ? '3' : '2') +
      '" d="M' + x + ' ' + (major ? 48 : 54) + 'V' + (major ? 74 : 68) + '"/>';
  }).join("");
  const grid = '<path class="axis" d="M' + X(0) + " 61H" + X(1) + '"/>' + intervalTicks +
    txt(X(0), 102, "0", "tick", "middle") +
    txt(X(1 / 3), 102, "H/3", "tick", "middle") +
    txt(X(2 / 3), 102, "2H/3", "tick", "middle") +
    txt(X(1), 102, "H = N·Δt", "tick", "middle") +
    '<path class="ln p thin" d="M' + X(0) + ' 40V28H' + X(dt) + 'V40"/>' +
    txt(X(dt / 2), 18, "Δt", "lab", "middle");
  S.add(svg(W, 118, grid, "Lưới dự báo gồm N khoảng Δt trên tầm nhìn H"), {
    x: 80, y: 360, in: 0, out: .2, at: { ".1": { y: 128 } }, delay: .1, cls: hold,
  });
  S.add(formula("H = N · Δt", 34), { x: 460, y: 520, w: 680, in: 0, out: .1, delay: .35, cls: hold });

  const step01 = "0.1";
  const strip = seq(N, k =>
    '<rect class="fade" ' + cue(step01, .25 + k * .01) + ' x="' + (X(k * dt) + 2) + '" y="4" width="' +
    (X(dt) - X(0) - 4) + '" height="34" rx="4" fill="var(--p)" fill-opacity="' +
    ([0, 1, 2, N - 1].includes(k) ? ".22" : ".07") + '"/>').join("") +
    [[0, "j₀"], [1, "j₁"], [2, "j₂"], [N - 1, "jₙ₋₁"]].map(([k, lab]) =>
      txt(X((k + .5) * dt), 28, lab, "labm fade", "middle", cue(step01, .45) + ' style="fill:var(--ink)"')).join("") +
    txt((X(3 * dt) + X((N - 1) * dt)) / 2, 28, "⋯", "lab fade", "middle", cue(step01, .55)) +
    txt(W - R, 64, "j → d″ → d′ → d", "labm fade", "end", cue(step01, .65));
  S.add(svg(W, 72, strip, "N biến jerk hằng từng khoảng"), { x: 80, y: 248, in: .1, out: 1, cls: hold });

  const s5 = x => 10 * x ** 3 - 15 * x ** 4 + 6 * x ** 5;
  const dNewFn = t => .62 * (1 - s5(t));
  const dOldFn = t => .62 * (1 - .42 * t ** 2);
  const D = new Plot({ w: W, h: 364, l: L, r: R, t: 44, b: 76, x: [0, 1], y: [-.15, .82] });
  const gap = (t, refVal, label, color, side, delay) => {
    const x = D.X(t), top = D.Y(Math.max(dNewFn(t), refVal)), bot = D.Y(Math.min(dNewFn(t), refVal));
    return '<g class="fade" ' + cue(step01, delay) + '>' +
      '<path fill="none" stroke="' + color + '" stroke-width="2.5" d="M' + (x - 6) + " " + top + "h12M" + x + " " + top + "V" + bot + "M" + (x - 6) + " " + bot + 'h12"/>' +
      txt(x + side * 14, (top + bot) / 2 + 7, label, "lab", side < 0 ? "end" : "start", 'style="paint-order:stroke;stroke:#fff;stroke-width:5px"') + '</g>';
  };
  const diagram = D.frame({
    xt: [[0, "0"], [1 / 3, "H/3"], [2 / 3, "2H/3"], [1, "H"]],
    yt: [[0, "d★"], [.62, "d₀"]],
    xl: "t", yl: "d(t)",
  }) +
    '<path class="ln ref thin fade" ' + cue(step01, .65) + ' style="stroke-dasharray:6 7" d="M' + D.X(0) + " " + D.Y(.74) + "H" + D.X(1) + '"/>' +
    '<path class="ln ref thin fade" ' + cue(step01, .65) + ' style="stroke-dasharray:6 7" d="M' + D.X(0) + " " + D.Y(-.1) + "H" + D.X(1) + '"/>' +
    txt(D.X(1) - 8, D.Y(.74) - 10, "hành lang (± eᵢ)", "labs fade", "end", cue(step01, .7)) +
    '<path class="axis fade" ' + cue(step01, .65) + ' style="stroke:var(--muted);stroke-dasharray:5 6" d="M' + D.X(0) + " " + D.Y(0) + "H" + D.X(1) + '"/>' +
    curve(D.d(series(0, 1, 90, dOldFn)), "ref dash", { draw: false, step: step01, delay: .75 }) +
    curve(D.d(series(0, 1, 120, dNewFn)), "p", { step: step01, delay: .85, dur: 1 }) +
    txt(D.X(1) - 8, D.Y(dOldFn(1)) - 12, "d cũ", "labm fade", "end", cue(step01, 1.1)) +
    txt(D.X(1) - 8, D.Y(dNewFn(1)) + 26, "d★", "labm fade", "end", cue(step01, 1.1)) +
    gap(.38, 0, "|dᵢ − d★|", "var(--ink)", -1, 1.8) +
    gap(.72, dOldFn(.72), "|dᵢ − dᵢᶜᵘ̃|", "var(--muted)", 1, 2.05);
  S.add(svg(W, D.h, diagram, "Quỹ đạo QP bám đích, đường cũ và biên hành lang"),
    { x: 80, y: 325, in: .1, out: 1, cls: hold });

  S.add(
    formula("<b>min</b><sub><b>j</b>, σ, e</sub>&nbsp; w<sub>j</sub>‖j‖² + w<sub>d</sub>‖d − d★‖² + w<sub>c</sub>‖d − d<sub>cũ</sub>‖² + w<sub>σ</sub>‖σ‖² + w<sub>e</sub>‖e‖²", 26) +
    formula("|â<sub>y,i</sub>| ≤ a<sub>ysmax</sub> &nbsp;&nbsp;·&nbsp;&nbsp; |j<sub>path,i</sub>| ≤ j<sub>max</sub> &nbsp;&nbsp;·&nbsp;&nbsp; d<sub>i</sub> ∈ hành lang ± e<sub>i</sub>", 24),
    { x: 80, y: 718, w: 1440, in: .1, out: 1, delay: 2.2, cls: hold }
  );

  /* ---------- Slide 2 (nhóm 1, 2 ý): Tuyến tính hoá a_y & Bộ giải ADMM ---------- */
  S.add(slideHead("HWA / LCC · Lab", "Phần 1 · Thuật toán", "Tuyến tính hoá gia tốc ngang và bộ giải ADMM", "p"),
    { x: 80, y: 28, in: 1, out: 2, cls: hold });

  const AY = new Plot({ w: 860, h: 615, l: 108, r: 30, t: 54, b: 84, x: [0, 1], y: [0, 1.35] });
  const aLim = .92, aComf = .70;
  const aBase = t => .42 + .78 * (1 / (1 + Math.exp(-8 * (t - .5))));
  const aQp = t => Math.min(aLim - .02, aBase(t) - (t > .4 ? .34 * Math.sin(Math.PI * (t - .4) / .6) : 0));
  const sx = AY.X(.74), yBase = AY.Y(aBase(.74)), yQp = AY.Y(aQp(.74));
  const aySvg =
    AY.frame({
      xt: [[0, "0"], [.5, "H/2"], [1, "H"]],
      yt: [[aComf, "a_comfort"], [aLim, "a_ysmax"]],
      xl: "t", yl: "â_y(t)",
    }) +
    '<path class="ln lim" d="M' + AY.l + " " + AY.Y(aLim) + "H" + (AY.w - AY.r) + '"/>' +
    '<path class="axis" style="stroke-dasharray:6 6" d="M' + AY.l + " " + AY.Y(aComf) + "H" + (AY.w - AY.r) + '"/>' +
    curve(AY.d(series(0, 1, 90, aBase)), "ref dash", { step: "1.0", delay: .2, dur: .9 }) +
    txt(AY.w - AY.r - 8, AY.Y(aBase(1)) - 14, "v²κ/q (d″ = 0)", "labm fade", "end", cue("1.0", .8)) +
    curve(AY.d(series(0, 1, 100, aQp)), "p", { step: "1.0", delay: .5, dur: 1.1 }) +
    txt(AY.X(.86), AY.Y(aQp(.86)) + 64, "â_y của QP (d″ < 0)", "lab fade", "end", cue("1.0", 1.5) + ' style="fill:var(--p)"') +
    '<g class="fade" ' + cue("1.0", 1.5) + '>' +
    '<path fill="none" stroke="var(--p)" stroke-width="2.5" d="M' + (sx - 6) + " " + yBase + "h12m-6 0V" + yQp + "m-6 0h12" + '"/>' +
    txt(sx - 14, AY.Y(1.06), "d″ᵢ / qᵢ²", "lab", "end", 'style="fill:var(--p);paint-order:stroke;stroke:#fff;stroke-width:6px"') +
    '</g>';
  S.add(svg(AY.w, AY.h, aySvg, "Tuyến tính hoá gia tốc ngang qua biến d hai phẩy quanh path cũ"),
    { x: 80, y: 155, in: 1, out: 2, cls: hold });

  S.add(
    '<div class="card" style="padding:24px 28px"><h4>Tuyến tính hoá quanh path cũ</h4>' +
    '<div class="eqs" style="font-size:28px">â<sub>y,i</sub> = v<sub>i</sub>²κ<sub>i</sub>/q<sub>i</sub> + d″<sub>i</sub>/q<sub>i</sub>²<br>' +
    'q<sub>i</sub> = 1 − κ<sub>i</sub>d̄<sub>i</sub><br>' +
    'j<sub>path,i</sub> = j<sub>i−1</sub> + v<sub>i</sub>³κ′<sub>i</sub></div></div>',
    { x: 980, y: 185, w: 540, in: 1, out: 2, delay: .2, cls: hold }
  );

  S.add(
    '<div class="card" style="padding:24px 28px;border:2px solid var(--p);background:#fff"><h4>ADMM · K vòng</h4>' +
    '<div class="eqs" style="font-size:25px">x : Cholesky N×N (≤ 6 lần chỉnh ρ)<br>' +
    'z : chiếu ràng buộc<br>' +
    'y : cập nhật đối ngẫu</div></div>',
    { x: 980, y: 475, w: 540, in: 1.1, out: 2, delay: .15, cls: hold }
  );

  /* ---------- Slide 3 (nhóm 2, 2 ý): Kiến trúc MLP warm start & nhánh dự phòng ---------- */
  S.add(slideHead("HWA / LCC · Lab", "Phần 1 · Thuật toán", "Kiến trúc MLP warm start và nhánh dự phòng", "n"),
    { x: 80, y: 28, in: 2, out: 3, cls: hold });

  const archSvg =
    txt(0, 32, "1. Ngoại tuyến", "lab fade", "start", cue("2.0", .05)) +
    rbox(0, 58, 300, 96, "Kịch bản tổng hợp", "tách bộ kiểm", { step: "2.0", delay: .1 }) +
    elbow([[300, 106], [362, 106]], "ref", "2.0", .25, .4) +
    rbox(368, 58, 310, 96, "QP Teacher", "ADMM hội tụ sâu", { stroke: "var(--p)", step: "2.0", delay: .35 }) +
    elbow([[678, 106], [740, 106]], "ref", "2.0", .5, .4) +
    rbox(746, 58, 330, 96, "MLP đối xứng gương", "28 → 32 → 32 → 30", { stroke: "var(--n)", step: "2.0", delay: .6 }) +
    elbow([[1076, 106], [1138, 106]], "n", "2.0", .75, .4) +
    rbox(1144, 58, 296, 96, "weights.h", "tĩnh trong C", { stroke: "var(--n)", fill: "var(--surface)", step: "2.0", delay: .85 }) +
    '<path class="axis fade" ' + cue("2.1", .1) + ' style="stroke-dasharray:6 6" d="M1292 154V242H415V294"/>' +
    '<path class="grid fade" ' + cue("2.1", .1) + ' d="M0 226H1440"/>' +
    txt(0, 274, "2. Trực tuyến (40 Hz)", "lab fade", "start", cue("2.1", .05)) +
    rbox(0, 302, 240, 106, "Đầu vào QP", "28 đặc trưng φ", { step: "2.1", delay: .15 }) +
    elbow([[240, 355], [296, 355]], "ref", "2.1", .28, .35) +
    rbox(302, 302, 236, 106, "Cổng OOD", "|φ − μ| ≤ 5σ", { stroke: "var(--ink)", step: "2.1", delay: .38 }) +
    elbow([[538, 332], [608, 332]], "n", "2.1", .52, .35) +
    txt(573, 318, "hợp lệ", "labs fade", "middle", cue("2.1", .55)) +
    rbox(614, 276, 376, 90, "MLP(φ) → kẹp jerk", "seed khối j (giữ y, ρ)", { stroke: "var(--n)", step: "2.1", delay: .62 }) +
    elbow([[538, 380], [608, 442]], "ref", "2.1", .65, .4) +
    txt(556, 434, "OOD", "labs fade", "end", cue("2.1", .7)) +
    rbox(614, 396, 376, 90, "Dịch nghiệm cũ", "shift 3 khối x", { stroke: "var(--muted)", fill: "var(--surface)", step: "2.1", delay: .78 }) +
    elbow([[990, 321], [1062, 372]], "n", "2.1", .95, .35) +
    elbow([[990, 441], [1062, 394]], "ref", "2.1", .95, .35) +
    rbox(1068, 322, 372, 116, "ADMM · K vòng", "T4 → T10 → Path", { stroke: "var(--p)", step: "2.1", delay: 1.1 });

  S.add(svg(1440, 500, archSvg, "Sơ đồ huấn luyện ngoại tuyến và luồng suy luận trực tuyến của MLP warm start"),
    { x: 80, y: 200, in: 2, out: 3, cls: hold });

  /* ======================================================================
   * PHẦN 2 · KẾT QUẢ (đối chiếu theo cặp trên bộ regression HWA / LCC)
   * ====================================================================== */
  const RP = DATA.regMock.qpMlp;
  const RQ = DATA.regMock.quintic;

  /* ---------- Slide 4 (nhóm 3, 2 ý): Đối chiếu trực quan theo cặp regression ---------- */
  S.add(slideHead("HWA / LCC · Lab", "Phần 2 · Kết quả", "Đối chiếu chất lượng quỹ đạo · Bộ regression", "p", true),
    { x: 80, y: 28, in: 3, out: 4, cls: hold });

  const pq = RQ.outcome.failed, pp = RP.failed;
  const pairBar =
    '<g class="fade" data-in="3">' +
      txt(0, 26, "Số lượt trượt trên " + RP.lccRuns.toLocaleString("vi-VN") + " cặp regression", "lab") +
      '<rect x="0" y="42" width="400" height="22" rx="6" fill="var(--hair)"/>' +
      '<rect class="growx" data-in="3" style="--d:.1s" x="0" y="42" width="380" height="22" rx="6" fill="var(--q)"/>' +
      txt(414, 59, "Quintic · " + pq + " trượt", "labm", "start", 'style="fill:var(--q)"') +
      '<rect x="0" y="76" width="400" height="22" rx="6" fill="var(--hair)"/>' +
      '<rect class="growx" data-in="3" style="--d:.22s" x="0" y="76" width="' + (380 * pp / pq).toFixed(1) + '" height="22" rx="6" fill="var(--n)"/>' +
      txt(414, 93, "QP + MLP · " + pp + " trượt (−46 %)", "labm", "start", 'style="fill:var(--n)"') +
    '</g>';
  const pairTiles =
    '<div style="display:flex;align-items:center;gap:24px;width:1440px">' +
      '<div style="flex:0 0 680px">' + svg(680, 114, pairBar, "So sánh số lượt trượt Quintic và QP MLP trên regression") + '</div>' +
      '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;flex:1">' +
        '<div class="tile" style="padding:14px 18px;height:auto"><div class="big" style="color:var(--ink);font-size:36px">' + RP.pairs.bothPassed.toLocaleString("vi-VN") + '</div><div class="sub" style="margin:2px 0 0">cùng đạt</div></div>' +
        '<div class="tile" style="padding:14px 18px;height:auto"><div class="big" style="color:var(--good);font-size:36px">+' + RP.pairs.qpResolved + '</div><div class="sub" style="margin:2px 0 0">hết trượt với QP</div></div>' +
        '<div class="tile" style="padding:14px 18px;height:auto"><div class="big" style="color:var(--bad);font-size:36px">' + RP.pairs.qpIntroduced + '</div><div class="sub" style="margin:2px 0 0">trượt mới</div></div>' +
      '</div>' +
    '</div>';
  S.add(pairTiles, { x: 80, y: 158, in: 3, out: 4, cls: hold });

  S.add(svg(760, 34, legendSvg([["q", "Quintic", false], ["n", "QP + MLP (K = 25)", false]], 4, 20), "Chú giải Quintic và QP MLP"),
    { x: 80, y: 294, in: 3.1, out: 4, cls: hold });

  RP.dumbbell.forEach((d, idx) => {
    const db = dumbbell({
      w: 1440,
      rows: [{ label: d.label, a: d.a, b: d.b }],
      range: d.range,
      ticks: d.ticks.map(v => [v, fmt(v, d.dec === 2 && v === Math.round(v) ? 0 : 1)]),
      dec: d.dec,
      limit: { v: d.limit, label: "ngưỡng " + fmt(d.limit, d.limit === 0.5 ? 2 : 1) },
      colors: ["q", "n"],
      step: "3.1",
      labelW: 360,
      rowH: 74,
      top: 24,
    });
    S.add(db.html, { x: 80, y: 334 + idx * 172, in: 3.1, out: 4, cls: hold });
  });

  /* ---------- Slide 5 (nhóm 4, 2 ý): Thời gian tính regression theo K ---------- */
  S.add(slideHead("HWA / LCC · Lab", "Phần 2 · Kết quả", "Thời gian tính theo ngân sách vòng lặp ADMM", "n", true),
    { x: 80, y: 28, in: 4, out: 5, cls: hold });

  const TM = RP.timing;
  const kBars = [
    { k: "K = 10", mlp: 0.08, admm: 0.21 },
    { k: "K = 25", mlp: 0.08, admm: 0.48 },
    { k: "K = 50", mlp: 0.08, admm: 0.92 },
    { k: "K = 75", mlp: 0.08, admm: 1.36 },
  ];
  const TP = new Plot({ w: 940, h: 600, l: 96, r: 190, t: 84, b: 84, x: [-0.45, 3.45], y: [0, 1.8] });
  let tmSvg = TP.frame({
    xt: kBars.map((b, i) => [i, b.k]),
    yt: [0, 0.4, 0.8, 1.2, 1.6].map(v => [v, fmt(v, 1)]),
    xl: "Ngân sách K (vòng ADMM)",
    yl: "trung vị chu kỳ [ms]",
    baseline: 0,
  });
  const qRef = RQ.compHist.medMs;
  tmSvg +=
    '<path class="ln q thin fade" ' + cue("4.0", .15) + ' style="stroke-dasharray:8 7" d="M' + TP.l + " " + TP.Y(qRef) + "H" + (TP.w - TP.r) + '"/>' +
    txt(TP.w - TP.r + 12, TP.Y(qRef) + 7, "Quintic · " + fmt(qRef, 2) + " ms", "labm fade", "start", cue("4.0", .2) + ' style="fill:var(--q)"') +
    legendSvg([["n", "MLP warm start (0,08 ms)", false], ["p", "ADMM K vòng", false]], TP.l, 24);
  kBars.forEach((b, i) => {
    const bw = 64, cx = TP.X(i);
    const y0 = TP.Y(0), yMlp = TP.Y(b.mlp), yTot = TP.Y(b.mlp + b.admm);
    tmSvg +=
      '<rect class="grow" ' + cue("4.0", .25 + i * .1) + ' style="transform-origin:bottom" x="' + (cx - bw / 2) + '" y="' + yMlp.toFixed(1) + '" width="' + bw + '" height="' + (y0 - yMlp).toFixed(1) + '" fill="var(--n)"/>' +
      '<rect class="grow" ' + cue("4.0", .32 + i * .1) + ' style="transform-origin:bottom" x="' + (cx - bw / 2) + '" y="' + yTot.toFixed(1) + '" width="' + bw + '" height="' + (yMlp - yTot).toFixed(1) + '" rx="4" fill="var(--p)"/>' +
      txt(cx, yTot - 12, fmt(b.mlp + b.admm, 2) + " ms", "labm fade", "middle", cue("4.0", .55 + i * .1));
  });
  S.add(svg(TP.w, TP.h, tmSvg, "Phân rã thời gian tính MLP và ADMM theo K"),
    { x: 80, y: 168, in: 4, out: 5, cls: hold });

  S.add(
    '<div class="tile" style="height:auto;padding:26px 28px">' +
      '<div class="big" style="color:var(--n);font-size:62px">' + fmt(TM.totalMedMs, 2) + ' <small>ms</small></div>' +
      '<div class="cap">K = 25 · trung vị chu kỳ</div>' +
      '<div class="sub">MLP ' + fmt(TM.mlpMs, 2) + ' ms + ADMM ' + fmt(TM.admmK25Ms, 2) + ' ms · nhanh hơn ' + Math.round((1 - TM.totalMedMs / TM.admmNoWarmMs) * 100) + ' % so với ADMM khởi tạo lạnh (' + fmt(TM.admmNoWarmMs, 2) + ' ms)</div>' +
    '</div>',
    { x: 1060, y: 196, w: 460, in: 4, out: 5, delay: .4, cls: hold }
  );
  S.add(
    '<div class="tile" style="height:auto;padding:26px 28px">' +
      '<div class="big" style="font-size:62px">' + fmt(TM.totalMaxMs, 2) + ' <small>ms max</small></div>' +
      '<div class="cap">p95 ' + fmt(TM.totalP95Ms, 2) + ' ms · ≤ 5,7 % chu kỳ 25 ms</div>' +
      '<div class="sub">Thống kê trên ' + fmt(TM.totalCycles / 1e6, 2) + ' triệu chu kỳ regression ở 40 Hz</div>' +
    '</div>',
    { x: 1060, y: 486, w: 460, in: 4.1, out: 5, delay: .15, cls: hold }
  );

  /* ---------- Slide 6 (nhóm 5, 2 ý): Tổng quát hoá Unseen/Seen & hội tụ vòng hở ---------- */
  S.add(slideHead("HWA / LCC · Lab", "Phần 2 · Kết quả", "Tổng quát hoá đường cong Unseen và sai số hội tụ", "n", true),
    { x: 80, y: 28, in: 5, out: 6, cls: hold });

  const GS = RP.genSplit;
  const genSvg = (() => {
    let o = txt(0, 26, "Phân tách Unseen (cua) vs Seen (thẳng)", "lab") +
      legendSvg([["q", "Quintic", false], ["n", "QP + MLP", false]], 0, 58);
    const groups = [GS.unseen, GS.seen];
    groups.forEach((g, gi) => {
      const y0 = 116 + gi * 150;
      const wQ = 580 * (g.passQ / 100), wP = 580 * (g.passP / 100);
      o += txt(0, y0, g.label + " (" + g.n.toLocaleString("vi-VN") + " cặp)", "lab", "start", cue("5.0", .05 + gi * .1));
      o += '<rect x="0" y="' + (y0 + 16) + '" width="580" height="22" rx="6" fill="var(--hair)"/>' +
        '<rect class="growx" ' + cue("5.0", .15 + gi * .1) + ' x="0" y="' + (y0 + 16) + '" width="' + wQ.toFixed(1) + '" height="22" rx="6" fill="var(--q)"/>' +
        txt(596, y0 + 34, fmt(g.passQ, 1) + " %", "num-lab fade", "start", cue("5.0", .4 + gi * .1) + ' style="fill:var(--q)"');
      o += '<rect x="0" y="' + (y0 + 48) + '" width="580" height="22" rx="6" fill="var(--hair)"/>' +
        '<rect class="growx" ' + cue("5.0", .25 + gi * .1) + ' x="0" y="' + (y0 + 48) + '" width="' + wP.toFixed(1) + '" height="22" rx="6" fill="var(--n)"/>' +
        txt(596, y0 + 66, fmt(g.passP, 1) + " %", "num-lab fade", "start", cue("5.0", .5 + gi * .1) + ' style="fill:var(--n)"');
      o += txt(0, y0 + 96, "Về tâm trung vị: " + fmt(g.recQ, 2) + " s → " + fmt(g.recP, 2) + " s", "labm fade", "start", cue("5.0", .55 + gi * .1));
    });
    return svg(690, 440, o, "So sánh Unseen đường cong và Seen đường thẳng");
  })();
  S.add('<div class="tile" style="width:720px;height:auto;padding:28px 30px">' + genSvg + '</div>',
    { x: 80, y: 175, in: 5, out: 6, cls: hold });

  const DR = RP.diffReg;
  const DP = new Plot({ w: 690, h: 520, l: 88, r: 32, t: 74, b: 84, x: [0, DR.length - 1], y: [0, 0.055] });
  const convPts = DR.map((d, i) => [i, d.p95]);
  let convSvg = txt(DP.l, 26, "Sai số lệch quỹ đạo p95 so với ADMM 1.000 vòng [m]", "lab") +
    DP.frame({ xt: DR.map((d, i) => [i, "K=" + d.k]), yt: [[0, "0"], [0.02, "0,02"], [0.04, "0,04"]], xl: "K (vòng ADMM)", yl: "" }) +
    curve(DP.d(convPts), "n", { step: "5.1", dur: 1.0 });
  convPts.forEach(([ix, val]) => {
    convSvg += '<circle class="dot n pop" ' + cue("5.1", .5) + ' cx="' + DP.X(ix).toFixed(1) + '" cy="' + DP.Y(val).toFixed(1) + '" r="8"/>';
  });
  const k25Idx = 2;
  convSvg += txt(DP.X(k25Idx) + 16, DP.Y(DR[k25Idx].p95) - 10, "K = 25 · " + fmt(DR[k25Idx].p95 * 1000, 0) + " mm", "lab fade", "start",
    cue("5.1", .85) + ' style="fill:var(--n);paint-order:stroke;stroke:#fff;stroke-width:6px"');
  S.add('<div class="tile" style="width:720px;height:auto;padding:18px 16px">' + svg(DP.w, DP.h, convSvg, "Sai số hội tụ vòng hở theo K") + '</div>',
    { x: 830, y: 175, in: 5.1, out: 6, enter: "rise", cls: hold });

  /* ======================================================================
   * LỜI THOẠI (toàn bộ chi tiết & bối cảnh nằm ở cột trái)
   * ====================================================================== */
  S.step([
    "Phần 1, Thuật toán QP trong lab HWA / LCC. Bộ sinh chia tầm nhìn dự báo H thành N khoảng thời gian bằng nhau Δt, tạo thành N cộng 1 nút trạng thái.",
    "Biến quyết định là N giá trị jerk ngang hằng trên từng khoảng. Tích phân chính xác từ trạng thái đầu cho gia tốc, vận tốc và độ lệch ngang tại mọi nút. Hàm mục tiêu cực tiểu tổng bình phương có trọng số của jerk, sai lệch tới đích, sai lệch tới đường cũ cùng các biến nới vùng êm và hành lang.",
  ]);

  S.step([
    "Gia tốc ngang tại mỗi nút được tuyến tính hoá quanh path chu kỳ trước bằng công thức v²κ/q cộng d″/q². Khi cua gắt làm v²κ/q vượt ngưỡng a_comfort hay a_ysmax, QP chủ động sinh d″ âm trong phạm vi hành lang để hạ đỉnh gia tốc ngang thay vì chờ T10 cắt hậu kỳ.",
    "Bài toán giải bằng ADMM với ma trận KKT khối chéo, phân rã Cholesky N×N (tối đa 6 lần chỉnh ρ thích nghi) và chạy cố định K vòng lặp mỗi chu kỳ. Hạ K tiết kiệm thời gian tính nhưng giảm độ sâu tối ưu, nên cần warm start tốt hơn.",
  ]);

  S.step([
    "Luồng ngoại tuyến huấn luyện MLP warm start: tập kịch bản tổng hợp tách rời bộ kiểm được giải bằng QP teacher hội tụ sâu và lọc điều kiện primal/dual. Mạng MLP đối xứng gương (28 → 32 → 32 → 30) học ánh xạ đặc trưng sang jerk rồi xuất tĩnh ra weights.h.",
    "Trong luồng trực tuyến 40 Hz, cổng kiểm OOD xác nhận 28 đặc trưng hữu hạn và nằm trong 5σ. Nếu hợp lệ, MLP dự đoán và kẹp biên để seed riêng khối jerk (giữ nguyên y, ρ cũ); nếu ngoài miền, bộ sinh lùi về dịch 3 khối x của nghiệm trước. Mọi nhánh đều đi qua ADMM K vòng, T4 và T10 nên MLP không bao giờ xuất quỹ đạo trực tiếp.",
  ]);

  S.step([
    "Phần 2, Kết quả đối chiếu theo cặp trên 1.920 lượt LCC của bộ regression. Số lượt trượt giảm từ 48 ở Quintic xuống còn 26 ở QP + MLP (−46 %): 1.868 lượt cùng đạt, 26 ca trượt của Quintic được giải quyết triệt để, chỉ phát sinh 4 trượt mới.",
    "Các biểu đồ dumbbell cho thấy trọng tâm cải thiện: thời gian về tâm trung vị (053) giảm từ 1,95 s xuống 1,42 s (−27 %) và lệch path p95 (050) giảm từ 0,48 m xuống 0,31 m (−35 %). QP dùng biên độ jerk p95 cao hơn một chút (2,35 so với 1,45 m/s³) nhưng vẫn dưới nửa trần 5,0 m/s³.",
  ]);

  S.step([
    "Về thời gian tính trên 2,64 triệu chu kỳ: tại cấu hình tiêu chuẩn K = 25, suy luận MLP chỉ mất 0,08 ms và 25 vòng ADMM mất 0,48 ms, tổng trung vị 0,56 ms — giảm 93 % so với 8,40 ms khi ADMM khởi tạo lạnh.",
    "Mức p95 là 0,89 ms và tối đa toàn bộ là 1,42 ms (≤ 5,7 % chu kỳ 25 ms), hoàn toàn nằm trong ngân sách thực thi 40 Hz.",
  ]);

  S.step([
    "Kiểm tra tổng quát hoá giữa nhóm đường cong Unseen (812 cặp) và đường thẳng Seen (1.108 cặp): trên các đường cong chưa gặp khi huấn luyện, tỷ lệ đạt vẫn tăng từ 96,8 % lên 98,4 % và thời gian về tâm giảm từ 2,08 s xuống 1,46 s — cho thấy MLP + ADMM không bị học vẹt đường thẳng.",
    "Trên vòng hở so với nghiệm ADMM hội tụ sâu 1.000 vòng, sai số lệch quỹ đạo p95 giảm đều theo K và tại K = 25 chỉ còn 17 mm (0,017 m), đủ chính xác để chốt cấu hình triển khai.",
  ]);
})();
