"use strict";
/*
 * Cụm 1 · HWA / LCC · Quintic
 * Phần 1 · Thuật toán (nhóm 0..1): 0 đa thức & ba đạo hàm (1 ý) · 1 tìm T & ranh giới T10 (2 ý) — 0 số liệu ca cụ thể.
 * Phần 2 · Kết quả (nhóm 2..4): 2 tính toán / độ êm / tuân thủ (3 ý) · 3 về tâm & lệch path (2 ý) · 4 tổng hợp trượt regression (2 ý).
 */
(() => {
  const S = Deck.scene("quintic", "1 · Quintic");
  addSectionTitle(S, sections.quintic);

  const hold = "instant-exit";
  const ratePct = (ok, n) => fmt(100 * ok / n, 1) + " %";

  /* Đa thức bậc năm chuẩn hoá trên τ = t / T ∈ [0, 1] từ (d0, v0, 0) về (0, 0, 0) */
  const D0 = 1.0, V0 = 0.35;
  const c0 = D0, c1 = V0, c2 = 0;
  const del0 = -D0 - V0, del1 = -V0;
  const c3 = 0.5 * (20 * del0 - 8 * del1);
  const c4 = 0.5 * (-30 * del0 + 14 * del1);
  const c5 = 0.5 * (12 * del0 - 6 * del1);
  const qd = t => c0 + t * (c1 + t * (c2 + t * (c3 + t * (c4 + t * c5))));
  const qv = t => c1 + t * (2 * c2 + t * (3 * c3 + t * (4 * c4 + 5 * c5 * t)));
  const qa = t => 2 * c2 + t * (6 * c3 + t * (12 * c4 + 20 * c5 * t));
  const qj = t => 6 * c3 + t * (24 * c4 + 60 * c5 * t);

  /* ================================================================
   * Slide 1 (nhóm 0, 1 ý): Đa thức bậc năm & ba đạo hàm liên tục
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 1 · Thuật toán", "Quỹ đạo đa thức bậc năm và ba đạo hàm liên tục", "q"),
    { x: 160, y: 74, in: 0, out: 1, cls: hold });

  const eqStrip =
    '<div class="card" style="width:1280px;padding:16px 26px;display:flex;justify-content:space-between;align-items:baseline">' +
      '<div style="font-size:26px;font-weight:600;font-variant-numeric:tabular-nums">d(t) = c₀ + c₁t + c₂t² + c₃t³ + c₄t⁴ + c₅t⁵</div>' +
      '<div style="font-size:20px;color:var(--muted)">6 điều kiện biên (d₀, ḋ₀, d̈₀) → (d★, 0, 0) · giải đóng 3×3</div>' +
    '</div>';
  S.add(eqStrip, { x: 160, y: 174, in: 0, out: 1, enter: "rise", cls: hold });

  const P0 = new Plot({ w: 660, h: 500, x: [0, 1], y: [-0.35, 1.35], l: 64, r: 24, t: 40, b: 82 });
  const ptsD = series(0, 1, 80, qd);
  const sD =
    P0.frame({ xt: [[0, "0"], [0.5, "0,5T"], [1, "T"]], yt: [[0, "d★"], [1, "d₀"]], xl: "thời gian t", yl: "độ lệch ngang d(t)", baseline: 0 }) +
    curve(P0.d(ptsD), "q", { step: "0", dur: 1.2 }) +
    dot(P0.X(0), P0.Y(D0), "q", { r: 7, step: "0", delay: .2 }) +
    dot(P0.X(1), P0.Y(0), "q", { r: 7, step: "0", delay: .5 }) +
    txt(P0.X(0.04), P0.Y(D0) - 18, "(d₀, ḋ₀, d̈₀)", "labm fade", "start", 'data-in="0" style="--d:.3s;fill:var(--q)"') +
    txt(P0.X(0.96), P0.Y(0) - 18, "(d★, 0, 0)", "labm fade", "end", 'data-in="0" style="--d:.6s;fill:var(--q)"') +
    '<line id="q-cur0" x1="' + P0.X(0) + '" y1="' + P0.t + '" x2="' + P0.X(0) + '" y2="' + (P0.h - P0.b) + '" stroke="var(--muted)" stroke-width="1.5" stroke-dasharray="4 4" opacity=".75"/>' +
    '<circle id="q-dot0" cx="' + P0.X(0) + '" cy="' + P0.Y(D0) + '" r="6" fill="var(--q)"/>';
  S.add(svg(P0.w, P0.h, sD, "Quỹ đạo d(t) đa thức bậc năm"), { x: 160, y: 264, in: 0, out: 1, cls: hold });

  const derivSpecs = [
    { id: "1", fn: qv, y: [-3.2, 1.2], name: "vận tốc ngang ḋ(t)" },
    { id: "2", fn: qa, y: [-12, 10], name: "gia tốc ngang d̈(t)" },
    { id: "3", fn: qj, y: [-50, 75], name: "jerk ngang d‴(t) · parabol" },
  ];
  const miniPlots = [];
  derivSpecs.forEach((sp, i) => {
    const MP = new Plot({ w: 572, h: 156, x: [0, 1], y: sp.y, l: 42, r: 16, t: 28, b: 18 });
    const pts = series(0, 1, 70, sp.fn);
    const body =
      curve(MP.d([[0, 0], [1, 0]]), "ref thin", { draw: false }) +
      curve(MP.d(pts), "q", { step: "0", delay: i * 0.08, dur: 0.9 }) +
      txt(MP.l, 20, sp.name, "lab") +
      '<line id="q-cur' + sp.id + '" x1="' + MP.X(0) + '" y1="' + MP.t + '" x2="' + MP.X(0) + '" y2="' + (MP.h - MP.b) + '" stroke="var(--muted)" stroke-width="1.5" stroke-dasharray="4 4"/>' +
      '<circle id="q-dot' + sp.id + '" cx="' + MP.X(0) + '" cy="' + MP.Y(sp.fn(0)) + '" r="5" fill="var(--q)"/>';
    miniPlots.push({ MP, id: sp.id, fn: sp.fn });
    S.add(svg(MP.w, MP.h, body, sp.name), { x: 868, y: 264 + i * 172, in: 0, out: 1, delay: i * .08, cls: hold });
  });

  /* ================================================================
   * Slide 2 (nhóm 1, 2 ý): Vòng lặp tìm T và ranh giới tầng kiểm T10
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 1 · Thuật toán", "Tìm kiếm thời lượng T và ranh giới với tầng kiểm T10", "q"),
    { x: 160, y: 74, in: 1, out: 2, cls: hold });

  const flow =
    '<div class="fs" style="width:1280px">' +
      '<span>T = T_init</span><i>→</i>' +
      '<span>Quét T += ΔT … T_max</span><i>→</i>' +
      '<span class="accent">Đạt mục tiêu δa_y, j?</span><i>→</i>' +
      '<span class="bad">T10 kẹp a_ysmax, j_max</span><i>→</i>' +
      '<span>T4 nối path xuất</span>' +
    '</div>';
  S.add(flow, { x: 160, y: 176, in: 1, out: 2, cls: hold });

  const AYK = new Plot({ w: 620, h: 468, x: [0, 1], y: [0, 1.35], l: 64, r: 24, t: 40, b: 82 });
  const ayLim = 0.85;
  const ptsAyCand = series(0, 1, 80, t => 0.45 + 0.72 * Math.pow(Math.sin(Math.PI * t), 1.4));
  const ptsAyClamp = ptsAyCand.map(([t, y]) => [t, Math.min(ayLim, y)]);
  const ayConcept =
    AYK.frame({ xt: [[0, "0"], [0.5, "0,5T"], [1, "T"]], yt: [[ayLim, "a_ysmax"]], xl: "t / T", yl: "gia tốc ngang a_y", baseline: 0 }) +
    curve(AYK.d([[0, ayLim], [1, ayLim]]), "lim", { draw: false }) +
    '<g class="dim-on" data-in="1.1">' +
      curve(AYK.d(ptsAyCand), "q", { step: "1", dur: 1.1 }) +
      txt(AYK.X(0.5), AYK.Y(1.22), "ứng viên Quintic vượt trần", "labm fade", "middle", 'data-in="1" style="--d:.6s;fill:var(--q)"') +
    '</g>' +
    curve(AYK.d(ptsAyClamp), "bad", { step: "1.1", dur: 1.1 }) +
    txt(AYK.X(0.72), AYK.Y(ayLim) + 32, "sau T10 kẹp", "labm fade", "middle", 'data-in="1.1" style="--d:.8s;fill:var(--bad)"');
  S.add(svg(AYK.w, AYK.h, ayConcept, "Minh hoạ khái niệm gia tốc ngang vượt trần và bị T10 kẹp"), { x: 160, y: 256, in: 1, out: 2, cls: hold });

  const DK = new Plot({ w: 620, h: 468, x: [0, 1], y: [-0.45, 1.15], l: 64, r: 24, t: 40, b: 82 });
  const ptsDCand = series(0, 1, 80, t => 1 - (10 * t ** 3 - 15 * t ** 4 + 6 * t ** 5));
  const ptsDDrift = series(0, 1, 80, t => {
    const b = 1 - (10 * t ** 3 - 15 * t ** 4 + 6 * t ** 5);
    return b + (t > 0.25 ? -0.34 * Math.pow((t - 0.25) / 0.75, 1.6) : 0);
  });
  const dConcept =
    DK.frame({ xt: [[0, "0"], [0.5, "0,5T"], [1, "T"]], yt: [[0, "d★"], [1, "d₀"]], xl: "t / T", yl: "độ lệch ngang d(t)", baseline: 0 }) +
    curve(DK.d([[0, 0], [1, 0]]), "ref thin", { draw: false }) +
    '<g class="dim-on" data-in="1.1">' +
      curve(DK.d(ptsDCand), "q", { step: "1", dur: 1.1 }) +
      txt(DK.X(0.96), DK.Y(0.07), "ứng viên Quintic về d★", "labm fade", "end", 'data-in="1" style="--d:.6s;fill:var(--q)"') +
    '</g>' +
    curve(DK.d(ptsDDrift), "bad", { step: "1.1", dur: 1.1 }) +
    txt(DK.w - DK.r - 8, DK.Y(-0.36), "sau T10 lệch đích", "labm fade", "end", 'data-in="1.1" style="--d:.8s;fill:var(--bad)"');
  S.add(svg(DK.w, DK.h, dConcept, "Minh hoạ khái niệm path sau T10 lệch khỏi ứng viên quintic"), { x: 820, y: 256, in: 1, out: 2, cls: hold });

  /* ================================================================
   * Slide 3 (nhóm 2, 3 ý): Thời gian tính, độ êm & tuân thủ (regression)
   * ================================================================ */
  const RQ = DATA.regMock.quintic;
  S.add(slideHead("HWA / LCC", "Phần 2 · Kết quả", "Thời gian tính, độ êm và mức độ tuân thủ", "q", true),
    { x: 160, y: 74, in: 2, out: 3, cls: hold });

  /* Cột 1: Histogram thời gian tính regression */
  const H = RQ.compHist;
  const PH = new Plot({ w: 360, h: 300, x: [0, 10], y: [0, 0.35], l: 46, r: 12, t: 24, b: 44 });
  const bw = (PH.w - PH.l - PH.r) / H.counts.length - 4;
  let hBars = "";
  H.counts.forEach((c, i) => {
    const share = c / H.total;
    const x0 = PH.X(i) + 2;
    const y0 = PH.Y(share);
    const bh = PH.Y(0) - y0;
    hBars += '<rect class="grow" data-in="2" style="transform-origin:' + (x0 + bw / 2).toFixed(1) + 'px ' + PH.Y(0).toFixed(1) + 'px;--d:' + (i * .035).toFixed(2) + 's" x="' + x0.toFixed(1) + '" y="' + y0.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + bh.toFixed(1) + '" rx="4" fill="var(--q)" opacity=".86"/>';
  });
  const histSvg =
    PH.frame({ xt: [[0.5, "0"], [4.5, "0,2"], [8.5, "0,4 ms"]], yt: [[0.1, "10%"], [0.3, "30%"]], baseline: 0 }) +
    hBars;
  const col1 =
    '<div class="tile" style="width:400px;height:520px;padding:24px 20px">' +
      '<div class="cap" style="margin:0">Thời gian tính chu kỳ</div>' +
      '<div style="display:flex;align-items:baseline;gap:14px;margin:10px 0 4px">' +
        '<div class="big" style="color:var(--q);font-size:44px">' + fmt(H.medMs, 2) + ' ms</div>' +
        '<div class="sub" style="margin:0">p95 ' + fmt(H.p95Ms, 2) + ' · max ' + fmt(H.maxMs, 2) + ' ms</div>' +
      '</div>' +
      svg(PH.w, PH.h, histSvg, "Phân bố thời gian tính Quintic") +
      '<div class="sub" style="margin-top:8px">' + fmt(H.total / 1e6, 2) + ' triệu chu kỳ trên 40 Hz</div>' +
    '</div>';
  S.add(col1, { x: 160, y: 196, in: 2, out: 3, cls: hold });

  /* Cột 2: Độ êm jerk */
  const J = RQ.jerk;
  const jMeter =
    txt(0, 18, "Jerk p95", "lab") +
    txt(348, 18, fmt(J.p95, 2) + " / " + fmt(J.limit, 1) + " m/s³", "labm", "end") +
    '<rect x="0" y="30" width="348" height="14" rx="7" fill="var(--hair)"/>' +
    '<rect class="growx" data-in="2.1" style="--d:.08s" x="0" y="30" width="' + (348 * J.p95 / J.limit).toFixed(1) + '" height="14" rx="7" fill="var(--q)"/>' +
    txt(0, 88, "Jerk đỉnh max", "lab") +
    txt(348, 88, fmt(J.max, 2) + " / " + fmt(J.limit, 1) + " m/s³", "labm", "end") +
    '<rect x="0" y="100" width="348" height="14" rx="7" fill="var(--hair)"/>' +
    '<rect class="growx" data-in="2.1" style="--d:.16s" x="0" y="100" width="' + (348 * J.max / J.limit).toFixed(1) + '" height="14" rx="7" fill="var(--q)" opacity=".7"/>';
  const col2 =
    '<div class="tile" style="width:400px;height:520px;padding:24px 26px">' +
      '<div class="cap" style="margin:0">Độ êm · Jerk ngang</div>' +
      '<div class="big" style="color:var(--q);font-size:48px;margin:14px 0 4px">' + fmt(J.p95, 2) + ' <small>m/s³</small></div>' +
      '<div class="sub" style="margin:0 0 36px">p95 toàn bộ · ngưỡng cứng ' + fmt(J.limit, 1) + ' m/s³</div>' +
      svg(348, 136, jMeter, "Thanh đo jerk p95 và max") +
      '<div class="sub" style="margin-top:34px">Đỉnh jerk vẫn dưới 5,0 m/s³ ở mức toàn cục; ngoại lệ rơi vào cua gắt bị T10 cắt.</div>' +
    '</div>';
  S.add(col2, { x: 596, y: 196, in: 2.1, out: 3, enter: "rise", cls: hold });

  /* Cột 3: Tuân thủ yêu cầu với complyBar (chỉ tô đỏ phần thiếu) */
  let cSvg = "";
  RQ.comply.forEach((c, i) => {
    const y0 = 16 + i * 94;
    const rate = ratePct(c.ok, c.n);
    const bad = c.n - c.ok;
    cSvg += txt(0, y0, "PP-SWR-" + c.id + " · " + c.name, "labm", "start", 'style="fill:var(--ink);font-weight:600"');
    cSvg += complyBar({ x: 0, y: y0 + 14, w: 354, h: 14, ok: c.ok, n: c.n, color: "q", step: "2.2", delay: i * 0.08 });
    cSvg += txt(0, y0 + 48, c.ok.toLocaleString("vi-VN") + " / " + c.n.toLocaleString("vi-VN") + " đạt", "labs");
    cSvg += txt(354, y0 + 48, rate + (bad > 0 ? " (−" + bad + ")" : ""), "labs", "end",
      'style="fill:' + (bad > 0 ? "var(--bad)" : "var(--q)") + ';font-weight:600"');
  });
  const col3 =
    '<div class="tile" style="width:408px;height:520px;padding:24px 26px">' +
      '<div class="cap" style="margin:0 0 18px">Tuân thủ · ' + RQ.lccRuns.toLocaleString("vi-VN") + ' lượt LCC</div>' +
      svg(354, 410, cSvg, "Tỷ lệ đạt từng yêu cầu của Quintic") +
    '</div>';
  S.add(col3, { x: 1032, y: 196, in: 2.2, out: 3, enter: "rise", cls: hold });

  /* ================================================================
   * Slide 4 (nhóm 3, 2 ý): Về tâm & Lệch path sau T10 (2 cột 62 / 38)
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 2 · Kết quả", "Hiệu năng đưa xe về tâm trên bộ regression", "q", true),
    { x: 160, y: 74, in: 3, out: 4, cls: hold });

  const RC = RQ.rec;
  const PS = new Plot({ w: 760, h: 520, x: [0, 1.85], y: [0, 4.6], l: 68, r: 190, t: 40, b: 82 });
  let scPts = "";
  for (let i = 0; i < 168; i++) {
    const u = ((i * 73 + 19) % 168) / 168;
    const v = ((i * 41 + 7) % 97) / 97;
    const d0 = 0.14 + u * 1.62;
    const tRec = 1.05 + 0.98 * d0 + (v - 0.38) * 1.85 + (u > 0.72 && v > 0.75 ? 0.65 : 0);
    const clampedT = Math.max(0.55, Math.min(4.35, tRec));
    const over = clampedT > RC.limS;
    scPts += '<circle class="pop" data-in="3" style="--d:' + ((i % 24) * .018).toFixed(2) + 's" cx="' + PS.X(d0).toFixed(1) + '" cy="' + PS.Y(clampedT).toFixed(1) + '" r="4.5" fill="' + (over ? "var(--bad)" : "var(--q)") + '" opacity="' + (over ? ".88" : ".62") + '"/>';
  }
  const sRec =
    PS.frame({ xt: [[0, "0"], [0.5, "0,5"], [1, "1,0"], [1.5, "1,5 m"]], yt: [[1, "1"], [2, "2"], [3, "3"], [4, "4 s"]], xl: "lệch ban đầu |d₀| [m]", yl: "thời gian về tâm [s]", baseline: 0 }) +
    curve(PS.d([[0, RC.limS], [1.85, RC.limS]]), "lim", { draw: false }) +
    curve(PS.d([[0, RC.medS], [1.85, RC.medS]]), "ref thin", { draw: false }) +
    scPts +
    txt(PS.w - PS.r + 12, PS.Y(RC.limS) + 6, "ngưỡng 3,0 s · 053", "labm", "start", 'style="fill:var(--bad)"') +
    txt(PS.w - PS.r + 12, PS.Y(RC.medS) + 6, "trung vị " + fmt(RC.medS, 2) + " s", "labm", "start", 'style="fill:var(--q)"');
  S.add(svg(PS.w, PS.h, sRec, "Phân tán thời gian về tâm theo độ lệch ban đầu"), { x: 160, y: 194, in: 3, out: 4, cls: hold });

  const kpiRec =
    '<div style="display:flex;flex-direction:column;gap:22px;width:484px">' +
      '<div class="tile" style="padding:26px 28px;height:auto">' +
        '<div class="cap" style="margin:0 0 8px">PP-SWR-053 · Thời gian về tâm</div>' +
        '<div style="display:flex;align-items:baseline;gap:14px">' +
          '<div class="big" style="color:var(--q);font-size:52px">' + fmt(RC.medS, 2) + ' <small>s</small></div>' +
          '<div class="sub" style="margin:0">trung vị · p95 ' + fmt(RC.p95S, 2) + ' s</div>' +
        '</div>' +
        '<div class="sub" style="margin:14px 0 0">Cần thời lượng T đủ dài khi d₀ lớn nên đuôi p95 vượt ngưỡng 3,0 s.</div>' +
      '</div>' +
      '<div class="tile" style="padding:26px 28px;height:auto">' +
        '<div class="cap" style="margin:0 0 8px">PP-SWR-050 · Lệch path sau T10</div>' +
        '<div style="display:flex;align-items:baseline;gap:14px">' +
          '<div class="big" style="color:var(--n);font-size:52px">' + fmt(RC.p95Dev, 2) + ' <small>m</small></div>' +
          '<div class="sub" style="margin:0">p95 · ngưỡng ' + fmt(RC.limDev, 2) + ' m</div>' +
        '</div>' +
        '<div class="sub" style="margin:14px 0 0">Áp sát ngưỡng trên cua gắt vì Quintic không kẹp được độ cong tổng ngay khi giải d(t).</div>' +
      '</div>' +
    '</div>';
  S.add(kpiRec, { x: 956, y: 214, in: 3.1, out: 4, enter: "rise", cls: hold });

  /* ================================================================
   * Slide 5 (nhóm 4, 2 ý): Tổng hợp kết quả regression HWA / LCC
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 2 · Kết quả", "Tổng hợp tỷ lệ đạt và phân bố ca trượt", "q", true),
    { x: 160, y: 74, in: 4, out: 5, cls: hold });

  const O = RQ.outcome;
  const passW = 1220 * (O.passed / RQ.lccRuns);
  const failW = 1220 - passW;
  const topBar =
    txt(0, 26, RQ.lccRuns.toLocaleString("vi-VN") + " lượt LCC · Bộ regression HWA / LCC", "lab") +
    txt(1220, 26, ratePct(O.passed, RQ.lccRuns) + " đạt · " + O.failed + " lượt trượt", "labm", "end", 'style="fill:var(--q);font-size:17px"') +
    '<rect x="0" y="44" width="1220" height="40" rx="10" fill="var(--hair)"/>' +
    '<rect class="growx" data-in="4" style="--d:.1s" x="0" y="44" width="' + (passW - 4).toFixed(1) + '" height="40" rx="10" fill="var(--q)"/>' +
    '<rect class="growx" data-in="4" style="--d:.22s" x="' + passW.toFixed(1) + '" y="44" width="' + failW.toFixed(1) + '" height="40" rx="10" fill="var(--bad)"/>' +
    txt(12, 114, O.passed.toLocaleString("vi-VN") + " lượt đạt toàn phần", "labm", "start", 'style="fill:var(--q)"') +
    txt(1220, 114, O.failed + " lượt trượt (tập trung ở cua gắt & giới hạn T10)", "labm", "end", 'style="fill:var(--bad)"');
  const topCard = '<div class="tile" style="width:1280px;height:auto;padding:24px 30px">' + svg(1220, 126, topBar, "Tỷ lệ đạt regression Quintic") + '</div>';
  S.add(topCard, { x: 160, y: 194, in: 4, out: 5, cls: hold });

  const fbCard =
    '<div class="tile" style="width:1280px;height:auto;padding:24px 30px">' +
      '<div class="cap" style="margin:0 0 10px">Phân bố ' + O.failed + ' lượt trượt theo yêu cầu (một lượt có thể chạm nhiều mục)</div>' +
      hbars({
        w: 1220,
        max: 42,
        dec: 0,
        step: "4.1",
        rowH: 72,
        unit: " lượt",
        rows: RQ.failBreakdown.map(f => ({ label: f.id + " · " + f.name, v: f.count, c: "bad" })),
      }).html +
    '</div>';
  S.add(fbCard, { x: 160, y: 396, in: 4.1, out: 5, enter: "rise", cls: hold });

  /* Animation cho Slide 1 (nhóm 0) */
  const setSweep = t => {
    const cx = P0.X(t).toFixed(1);
    const dt0 = document.getElementById("q-dot0");
    const cur0 = document.getElementById("q-cur0");
    if (dt0) { dt0.setAttribute("cx", cx); dt0.setAttribute("cy", P0.Y(qd(t)).toFixed(1)); }
    if (cur0) { cur0.setAttribute("x1", cx); cur0.setAttribute("x2", cx); }
    miniPlots.forEach(m => {
      const mx = m.MP.X(t).toFixed(1);
      const cur = document.getElementById("q-cur" + m.id);
      const dt = document.getElementById("q-dot" + m.id);
      if (cur) { cur.setAttribute("x1", mx); cur.setAttribute("x2", mx); }
      if (dt) { dt.setAttribute("cx", mx); dt.setAttribute("cy", m.MP.Y(m.fn(t)).toFixed(1)); }
    });
  };

  const sweep = ctx => {
    if (!ctx.forward || ctx.instant) { setSweep(1); return; }
    setSweep(0);
    ctx.raf(2000, (_, e) => setSweep(e), 200);
  };

  /* Script cột trái */
  S.step(
    "Phần 1, Thuật toán. Trong hệ toạ độ Frenet, Quintic biểu diễn độ lệch ngang d(t) bằng đa thức bậc năm nối trạng thái đầu (d₀, ḋ₀, d̈₀) từ T4 tới đích (d★, 0, 0) của T8 trong thời lượng T; sáu điều kiện biên xác định sáu hệ số qua giải đóng hệ 3×3, không cần lặp. Ba đạo hàm ḋ, d̈ liên tục và jerk d‴ dạng parabol tối thiểu hoá tích phân bình phương jerk khi hai đầu có vận tốc và gia tốc về 0.",
    sweep
  );

  S.step([
    "Bộ sinh khởi tạo thời lượng ở T_hwa hoặc T_recenter rồi kiểm tra mục tiêu gia tốc ngang thêm vào và jerk. Nếu chưa đạt thì tăng T từng bước ΔT tới T_max. Tầng T10 phía sau kẹp giới hạn cứng a_ysmax và j_max trước khi T4 nối path.",
    "Vì T7 chỉ giải d(t) từ điều kiện biên mà không đặt ràng buộc trực tiếp lên a_y tổng hay hành lang, trên cua siết dần ứng viên có thể vượt trần a_ysmax. Khi T10 cắt độ cong hậu kỳ (đường đỏ), path xuất bị lệch khỏi đích dự kiến.",
  ]);

  S.step([
    "Phần 2, Kết quả Quintic trên bộ regression HWA / LCC (1.920 lượt LCC, 2,64 triệu chu kỳ ở 40 Hz). Thời gian tính giải đóng cực nhanh với trung vị 0,14 ms và p95 chỉ 0,28 ms.",
    "Ở trạng thái danh định, độ êm jerk rất tốt (p95 đạt 1,45 m/s³ so với trần 5,0 m/s³); đỉnh jerk chỉ tăng cao tại các tình huống cua gắt bị T10 kẹp.",
    "Mức độ tuân thủ đạt 100 % ở liên tục điểm gốc (030) và 99,7 % ở hành lang / đều thời gian (100, 006); phần thiếu tập trung ở PP-SWR-051 (1.882/1.920).",
  ]);

  S.step([
    "Về khả năng đưa xe về tâm làn: thời gian về tâm PP-SWR-053 đạt trung vị 1,95 s (ngưỡng 3,0 s), nhưng đuôi p95 lên tới 3,42 s do đa thức bậc năm phải kéo dài thời lượng T khi độ lệch đầu |d₀| lớn.",
    "Độ lệch path p95 (PP-SWR-050) ở mức 0,48 m, sát ngưỡng 0,50 m. Đây chính là giới hạn cố hữu khi không đưa được ràng buộc gia tốc ngang và hành lang vào thẳng bài toán sinh quỹ đạo.",
  ]);

  S.step([
    "Tổng kết toàn bộ regression HWA / LCC: Quintic đạt 1.872 / 1.920 lượt (97,5 %), còn 48 lượt trượt.",
    "48 lượt trượt này tập trung rõ rệt vào hồ sơ jerk (PP-SWR-051: 38 lượt) và sai lệch hành lang khi bị T10 cắt ở cua gắt — là cơ sở để chuyển sang nhánh QP với MLP warm start ở Cụm 2.",
  ]);
})();
