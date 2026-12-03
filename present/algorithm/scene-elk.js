"use strict";
/*
 * Cụm 3 · Quintic 2 pha (LKA / ELK Planner · Tách độc lập khỏi HWA / LCC).
 * Phần 1 · Thuật toán (nhóm 0..1): 0 vì sao 1 quintic không đủ (3 ý) · 1 tách 2 pha & nhánh 2 tốc độ (3 ý) — 0 số liệu ca cụ thể.
 * Phần 2 · Kết quả (nhóm 2..4): 2 PP-TS-026 & regression 18/11 (2) · 3 PP-TS-030 hai tốc độ (2) · 4 full 26/11 (2).
 */
(() => {
  const E = DATA.elk, F26 = DATA.full26;
  const S = Deck.scene("elk", "Quintic 2 pha · LKA / ELK");
  addSectionTitle(S, sections.elk);

  const cue = (step, delay = 0) => 'data-in="' + step + '" style="--d:' + delay + 's"';
  const th = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ".");

  /* Hàm giải quintic khái niệm (chuẩn hoá, chỉ vẽ hình tổng quát, không số đo ca cụ thể) */
  const qs = (d0, v0, a0, d1, v1, Tq) => {
    const m = [
      [Tq ** 3, Tq ** 4, Tq ** 5],
      [3 * Tq ** 2, 4 * Tq ** 3, 5 * Tq ** 4],
      [6 * Tq, 12 * Tq ** 2, 20 * Tq ** 3],
    ];
    const b = [d1 - d0 - v0 * Tq - .5 * a0 * Tq * Tq, v1 - v0 - a0 * Tq, -a0];
    for (let i = 0; i < 3; i++) {
      for (let k = i + 1; k < 3; k++) {
        const f = m[k][i] / m[i][i];
        for (let j = i; j < 3; j++) m[k][j] -= f * m[i][j];
        b[k] -= f * b[i];
      }
    }
    const c = [0, 0, 0];
    for (let i = 2; i >= 0; i--) {
      c[i] = (b[i] - m[i].slice(i + 1).reduce((s, v, j) => s + v * c[i + 1 + j], 0)) / m[i][i];
    }
    const [c3, c4, c5] = c;
    return {
      p: t => d0 + v0 * t + .5 * a0 * t * t + c3 * t ** 3 + c4 * t ** 4 + c5 * t ** 5,
      v: t => v0 + a0 * t + 3 * c3 * t * t + 4 * c4 * t ** 3 + 5 * c5 * t ** 4,
    };
  };

  /* ======================================================================
   * PHẦN 1 · THUẬT TOÁN (không dùng số liệu của một ca cụ thể)
   * ====================================================================== */
  const D0 = .60, V0 = .62, EDGE = .80;
  const T1 = .75, TRET = 3.8, TFAST = 1.45, DMID = .22;
  const PEAK = D0 + .4 * V0 * T1;
  const VMID = -1.5 * DMID / TRET;
  const tHorizon = 5.0;

  const qShort = qs(D0, V0, 0, 0, 0, 1.9);
  const qLong = qs(D0, V0, 0, 0, 0, 3.0);
  const qP1 = qs(D0, V0, 0, PEAK, 0, T1);
  const qP2Std = qs(PEAK, 0, 0, 0, 0, TRET);
  const qFastRev = qs(DMID, -VMID, 0, PEAK, 0, TFAST);
  const qP2Fast = {
    p: t => qFastRev.p(TFAST - t),
    v: t => -qFastRev.v(TFAST - t),
  };
  const qP2Slow = qs(DMID, VMID, 0, 0, 0, 2.5);

  const EPl = new Plot({ w: 920, h: 615, l: 112, r: 30, t: 54, b: 84, x: [-.3, tHorizon], y: [-.12, 1.02] });
  const VPl = new Plot({ w: 480, h: 450, l: 64, r: 24, t: 62, b: 84, x: [-.3, tHorizon], y: [-1.05, .75] });

  /* ---------- Slide 1 (nhóm 0, 3 ý): Vì sao một quintic không đủ ---------- */
  S.add(slideHead("LKA / ELK", "Phần 1 · Thuật toán", "Vì sao một đa thức Quintic không đủ cho can thiệp", "e"),
    { x: 80, y: 28, in: 0, out: 1, cls: "instant-exit" });

  const s0Curves = [
    { id: "s0-short", idea: 1, start: 0, end: 1.9, q: qShort, delay: .25, dur: 1.25, style: "stroke:var(--muted)" },
    { id: "s0-long", idea: 2, start: 0, end: 3.0, q: qLong, delay: .25, dur: 1.5, style: "stroke:#827990;stroke-dasharray:10 8" },
  ];
  const clipRects = (axis, list, p) => list.map(c => {
    const key = axis + "-" + c.id;
    const dStr = p.d(series(c.start, c.end, 120, t => c.q[axis === "d" ? "p" : "v"](t - c.start)));
    const overEdge = axis === "d" && c.id === "s0-long"
      ? '<path class="ln" style="stroke:var(--bad)" clip-path="url(#elk-over-edge)" d="' + dStr + '"/>' : "";
    return '<defs><clipPath id="' + key + '"><rect id="' + key + '-rev" width="0" height="' + p.h + '"/></clipPath></defs>' +
      '<g clip-path="url(#' + key + ')"><path class="ln ' + (c.style ? "thin" : "e") + '" style="' + (c.style || "") + '" d="' + dStr + '"/>' + overEdge + '</g>';
  }).join("");

  const s1Curves = [
    { id: "s1-p1", idea: 0, start: 0, end: T1, q: qP1, delay: .2, dur: .85, style: "" },
    { id: "s1-p2", idea: 1, start: T1, end: T1 + TRET, q: qP2Std, delay: .2, dur: 1.8, style: "" },
    { id: "s1-fast", idea: 2, start: T1, end: T1 + TFAST, q: qP2Fast, delay: .2, dur: .9, style: "stroke:var(--q)" },
    { id: "s1-slow", idea: 2, start: T1 + TFAST, end: T1 + TFAST + 2.5, q: qP2Slow, delay: 1.1, dur: 1.2, style: "stroke:var(--q);stroke-dasharray:8 7" },
  ];

  /* Slide 1 & 2 dùng chung một cặp trục EPl + VPl (in: 0, out: 2); sang Slide 2 (1.0) lớp Slide 1 mờ xuống còn 0.18 */
  {
    const X = EPl.X.bind(EPl), Y = EPl.Y.bind(EPl);
    let o = EPl.frame({
      xt: [[0, "0"]],
      yt: [[0, "0 (tâm)"], [D0, "d₀"], [EDGE, "d_biên"]],
      xl: "t", yl: "d(t)",
    });
    o += '<path class="ln fade" ' + cue("0.0", .15) + ' style="stroke:var(--bad);stroke-width:3;stroke-dasharray:12 10" d="M' + EPl.l + " " + Y(EDGE) + "H" + X(tHorizon) + '"/>' +
      txt(X(tHorizon) - 6, Y(EDGE) - 12, "biên nguy hiểm", "labm fade", "end", cue("0.0", .25) + ' style="fill:var(--bad)"') +
      '<defs><clipPath id="elk-over-edge"><rect width="' + EPl.w + '" height="' + Y(EDGE) + '"/></clipPath></defs>' +
      '<g class="dim-on" data-in="1.0">' +
        clipRects("d", s0Curves, EPl) +
        dot(X(0), Y(D0), "e", { step: "0.0", delay: .2, r: 9, extra: 'data-out="0.1"' }) +
        '<path class="ln e fade" ' + cue("0.0", .35) + ' data-out="0.1" d="M' + X(0) + " " + (Y(D0) - 14) + "V" + (Y(EDGE) + 16) + 'm-9 10l9 -10 9 10"/>' +
        txt(X(0) + 18, Y((D0 + EDGE) / 2), "trôi ra (sign·ḋ₀ > 0)", "lab fade", "start", cue("0.0", .45) + ' data-out="0.1" style="fill:var(--elk)"') +
        '<path class="ln thin fade" ' + cue("0.1", .2) + ' style="stroke:var(--muted)" d="M' + X(3.3) + " " + Y(.64) + 'h42"/>' +
        txt(X(3.3) + 56, Y(.64) + 7, "1 Quintic ngắn", "lab fade", "start", cue("0.1", .2)) +
        '<path class="ln thin fade" ' + cue("0.2", .2) + ' style="stroke:#827990;stroke-dasharray:10 8" d="M' + X(3.3) + " " + Y(.54) + 'h42"/>' +
        txt(X(3.3) + 56, Y(.54) + 7, "1 Quintic dài", "lab fade", "start", cue("0.2", .2)) +
        txt(X(1.3), Y(.86), "vượt biên", "lab fade", "start", cue("0.2", 1.2) + ' style="fill:var(--bad)"') +
      '</g>' +
      clipRects("d", s1Curves, EPl) +
      '<path class="ln ref thin fade" ' + cue("1.0", .15) + ' style="stroke-dasharray:5 6" d="M' + X(T1) + " " + Y(0) + "V" + Y(PEAK) + '"/>' +
      txt(X(T1), EPl.h - EPl.b + 36, "T₁", "tick fade", "middle", cue("1.0", .15)) +
      dot(X(T1), Y(PEAK), "e", { step: "1.0", delay: .9, r: 10 }) +
      '<path class="ln ref thin fade" ' + cue("1.0", .95) + ' d="M' + X(T1) + " " + (Y(PEAK) - 12) + "V" + (Y(.97) + 8) + '"/>' +
      txt(X(T1) + 12, Y(.97), "d_đỉnh = d₀ + 0,4·ḋ₀·T + 0,05·d̈₀·T²  (ḋ=d̈=0)", "lab fade", "start", cue("1.0", 1.0)) +
      dot(X(T1 + TRET), Y(0), "e", { step: "1.1", delay: 1.8, r: 10 }) +
      txt(X(T1 + TRET), EPl.h - EPl.b + 36, "T₁ + T_ret", "tick fade", "middle", cue("1.1", .2)) +
      txt(X(2.05), Y(.73), "Pha 2 · T_return", "lab fade", "start", cue("1.1", 1.0) + ' style="fill:var(--elk)"') +
      dot(X(T1 + TFAST), Y(DMID), "q", { step: "1.2", delay: 1.05, r: 9 }) +
      txt(X(T1 + TFAST) - 18, Y(.08), "(d_mid, v_mid)", "lab fade", "end", cue("1.2", 1.15) + ' style="fill:var(--q)"') +
      txt(X(4.85), Y(.32), "ELK xe làn bên · 2 tốc độ", "lab fade", "end", cue("1.2", 1.4) + ' style="fill:var(--q)"');

    S.add(svg(EPl.w, EPl.h, o, "So sánh một quintic đơn và phương án hai pha quintic trên cùng hệ trục"),
      { x: 80, y: 165, in: 0, out: 2, cls: "instant-exit" });

    const vp = VPl.frame({ xt: [[0, "0"]], yt: [[0, "0"]], xl: "t", baseline: 0, yl: "ḋ(t)" }) +
      '<g class="dim-on" data-in="1.0">' + clipRects("v", s0Curves, VPl) + '</g>' +
      clipRects("v", s1Curves, VPl) +
      txt(VPl.X(T1), VPl.h - VPl.b + 36, "T₁", "tick fade", "middle", cue("1.0", .15)) +
      txt(0, VPl.h - 14, "v_mid = −1,5·d_mid / T_return", "labm fade", "start", cue("1.2", 1.4) + ' style="fill:var(--q)"');
    S.add(svg(VPl.w, VPl.h, vp, "Vận tốc ngang tương ứng của một quintic và hai pha quintic"),
      { x: 1030, y: 225, in: .1, out: 2, cls: "instant-exit" });
  }

  /* ---------- Slide 2 (nhóm 1, 3 ý): Tách hai pha & nhánh hai tốc độ (tiêu đề) ---------- */
  S.add(slideHead("LKA / ELK", "Phần 1 · Thuật toán", "Tách hai pha Quintic và nhánh về tâm hai tốc độ", "e"),
    { x: 80, y: 28, in: 1, out: 2, cls: "instant-exit" });

  /* ======================================================================
   * PHẦN 2 · KẾT QUẢ (PP-TS-026, PP-TS-030, regressions & full 26/11)
   * ====================================================================== */

  /* ---------- Slide 3 (nhóm 2, 2 ý): PP-TS-026 & regression 18/11 ---------- */
  S.add(slideHead("LKA / ELK", "Phần 2 · Kết quả", "Hiệu quả của tách hai pha · PP-TS-026", "e", true),
    { x: 80, y: 28, in: 2, out: 3, cls: "instant-exit" });

  const TS26 = E.ts026;
  const bars26 = hbars({
    w: 760,
    max: 40,
    dec: 0,
    step: "2.0",
    rowH: 118,
    unit: " lượt",
    rows: [
      { label: "V0 · 1 pha (3 s / 2 s)", v: TS26.V0.test.failedRuns, c: "q", ghost: true },
      { label: "V1 · 1 pha (4 s / 3 s)", v: TS26.V1.test.failedRuns, c: "q", ghost: true },
      { label: "V2 · 2 pha (3 s)", v: TS26.V2.test.failedRuns, c: "e", ghost: true },
      { label: "V4 · 2 pha (4 s · chọn)", v: TS26.V4.test.failedRuns, c: "e" },
    ],
  });
  S.add('<div class="labm" style="margin-bottom:14px">Lượt trượt · bộ kiểm PP-TS-026</div>' + bars26.html,
    { x: 80, y: 175, w: 780, in: 2, out: 3, cls: "instant-exit" });

  const b2p = E.regressions.before2Phase, a2p = E.regressions.after2Phase;
  const tiles26 = [
    { name: "PP-SWR-094", from: b2p.f094, to: a2p.f094 },
    { name: "PP-SWR-085", from: b2p.f085, to: a2p.f085 },
    { name: "PP-SWR-086", from: b2p.f086, to: a2p.f086 },
  ];
  tiles26.forEach((t, i) => {
    S.add(
      '<div class="tile" style="height:auto"><div class="cap" style="color:var(--muted)">' + t.name + '</div>' +
      '<div class="big" style="font-size:74px"><span style="color:var(--bad)">' + t.from + '</span> <span style="color:var(--quiet);font-size:.6em">→</span> <span style="color:var(--good)">' + t.to + '</span> <small>lượt trượt</small></div></div>',
      { x: 920, y: 175 + i * 185, w: 600, in: 2.1, out: 3, delay: .1 + i * .12, cls: "instant-exit" }
    );
  });

  /* ---------- Slide 4 (nhóm 3, 2 ý): PP-TS-030 hai tốc độ ---------- */
  S.add(slideHead("LKA / ELK", "Phần 2 · Kết quả", "Về tâm hai tốc độ cho ELK xe làn bên · PP-TS-030", "e", true),
    { x: 80, y: 28, in: 3, out: 4, cls: "instant-exit" });

  const TS30 = E.ts030;
  const c30 = [520, 810, 1120];
  const r30 = [
    ["V0 · 1 tốc độ (2 s)", TS30.V0.tuning.failedRuns + " / " + TS30.V0.test.failedRuns, "PP-SWR-094", fmt(TS30.V0.test.worst082, 2) + " s", "bad"],
    ["V3 · 1 tốc độ (4 s)", TS30.V3.tuning.failedRuns + " / " + TS30.V3.test.failedRuns, "PP-SWR-088", fmt(TS30.V3.test.worst082, 2) + " s", "bad"],
    ["V1 · 2 tốc độ (2 s + 4 s)", TS30.V1.tuning.failedRuns + " / " + TS30.V1.test.failedRuns, "0 trượt", fmt(TS30.V1.test.worst082, 2) + " s", "ink"],
    ["V2 · 2 tốc độ (1,5 s + 4 s · chọn)", TS30.V2.tuning.failedRuns + " / " + TS30.V2.test.failedRuns, "0 trượt", fmt(TS30.V2.test.worst082, 2) + " s", "good"],
  ];
  const tbl30 =
    txt(0, 28, "PP-TS-030", "lab") +
    txt(c30[0], 28, "Trượt (chỉnh / kiểm)", "labm", "middle") +
    txt(c30[1], 28, "Tiêu chí", "labm", "middle") +
    txt(c30[2], 28, "082 xấu nhất", "labm", "middle") +
    r30.map((r, i) => {
      const y = 94 + i * 70;
      return '<path class="grid" d="M0 ' + (y - 38) + 'H1440"/>' +
        txt(0, y, r[0], "lab", "start", r[4] === "good" ? 'style="fill:var(--elk);font-weight:650"' : "") +
        txt(c30[0], y, r[1], "num-lab", "middle", 'style="fill:var(--' + r[4] + ')"') +
        txt(c30[1], y, r[2], "labm", "middle", r[4] === "bad" ? 'style="fill:var(--bad)"' : "") +
        txt(c30[2], y, r[3], "num-lab", "middle", r[4] === "good" ? 'style="fill:var(--good)"' : "");
    }).join("") +
    '<path class="grid" d="M0 338H1440"/>';

  S.add(svg(1440, 352, tbl30, "Kết quả đối chiếu bốn phương án PP-TS-030"),
    { x: 80, y: 155, in: 3, out: 4, cls: "instant-exit" });

  const b2s = E.regressions.before2Speed, a2s = E.regressions.after2Speed, l26 = E.regressions.latest26;
  const progCards = [
    { lbl: "Trước V2 (23/11)", val: b2s.f094, col: "bad" },
    { lbl: "Sau V2 (23/11)", val: a2s.f094, col: "q" },
    { lbl: "Regression 26/11", val: l26.f094, col: "good" },
  ];
  progCards.forEach((c, i) => {
    S.add(
      '<div class="tile" style="height:auto"><div class="cap" style="font-size:22px;color:var(--muted)">' + c.lbl + '</div>' +
      '<div class="big" style="color:var(--' + c.col + ');font-size:84px">' + c.val + ' <small>lượt 094</small></div></div>',
      { x: 80 + i * 490, y: 550, w: 460, in: 3.1, out: 4, delay: .1 + i * .12, cls: "instant-exit" }
    );
  });

  /* ---------- Slide 5 (nhóm 4, 2 ý): Đánh giá trên full 26/11 & tồn đọng ---------- */
  S.add(slideHead("LKA / ELK", "Phần 2 · Kết quả", "Đánh giá trên bộ đầy đủ 26/11", "e", true),
    { x: 80, y: 28, in: 4, out: 5, cls: "instant-exit" });

  const EC = F26.elkComply;
  const W = 1440, RH = 56, bx = 860, bw = 280;
  const renderElkBars = (items, yStart, st) => items.map(([label, src, id], i) => {
    const [n, ok] = EC[id], cy = yStart + i * RH, d = .18 + i * .12, bad = n - ok;
    return txt(0, cy + 7, label, "lab fade", "start", cue(st, d)) +
      txt(540, cy + 7, src, "labm fade", "start", cue(st, d)) +
      complyBar({ x: bx, y: cy - 6, w: bw, h: 12, ok, n, color: "e", step: st, delay: d + .08 }) +
      txt(W, cy + 8, th(ok) + "/" + th(n) + (bad > 0 ? " (−" + bad + ")" : ""), "num-lab fade", "end", cue(st, d + .45));
  }).join("");

  const passRows = [
    ["Ổn định khi kết thúc", "PP-SWR-084", "PP-SWR-084"],
    ["An toàn phía đối diện", "PP-SWR-085", "PP-SWR-085"],
    ["DTLE & khoảng hở xe làn bên", "PP-SWR-086, 088", "PP-SWR-088"],
    ["Giới hạn a_y, jerk LKA", "PP-SWR-110, 112", "PP-SWR-110"],
    ["Giới hạn a_y, jerk ELK", "PP-SWR-111, 113", "PP-SWR-111"],
  ];
  const openRows = [
    ["Không giảm lại DLC sau hồi phục", "PP-SWR-094 · S32/S33", "PP-SWR-094"],
    ["Không báo COMPLETED muộn", "PP-SWR-032", "PP-SWR-032"],
    ["Không báo COMPLETED sớm", "PP-SWR-090", "PP-SWR-090"],
  ];

  const elkBarsSvg =
    txt(0, 26, "Đạt 100 % · ca danh định", "lab fade", "start", cue("4.0", .05)) +
    renderElkBars(passRows, 74, "4.0") +
    '<path class="grid fade" ' + cue("4.1", .05) + ' d="M0 374H1440"/>' +
    txt(0, 418, "Tồn đọng đang xử lý", "lab fade", "start", cue("4.1", .05)) +
    renderElkBars(openRows, 466, "4.1");

  S.add(svg(W, 630, elkBarsSvg, "Tỷ lệ đạt các yêu cầu LKA và ELK trên bộ đầy đủ 26/11"),
    { x: 80, y: 165, in: 4, out: 5, cls: "instant-exit" });

  /* ======================================================================
   * HOẠT CẢNH CLIP-REVEAL & LỜI THOẠI
   * ====================================================================== */
  const animateReveal = (list, plotD, plotV, ctx, forceState = null) => {
    const immediate = ctx.instant || !ctx.forward || forceState !== null;
    for (const c of list) {
      const clips = [["d", plotD], ["v", plotV]].map(([axis, plot]) => ({
        plot,
        rect: ctx.q("#" + axis + "-" + c.id + "-rev"),
      }));
      const reveal = p => {
        const t = c.start + (c.end - c.start) * p;
        for (const { plot, rect } of clips) {
          if (!rect) continue;
          rect.setAttribute("width", p === 0 ? 0 : Math.max(0, plot.X(t) + (p === 1 ? 4 : 0)));
        }
      };
      if (forceState !== null) { reveal(forceState); continue; }
      reveal(ctx.b > c.idea || (immediate && ctx.b === c.idea) ? 1 : 0);
      if (ctx.b === c.idea && !immediate) ctx.raf(c.dur * 1000, (_, e) => reveal(e), c.delay * 1000);
    }
  };

  const animateElk = ctx => {
    if (ctx.g === 0) {
      animateReveal(s0Curves, EPl, VPl, ctx, null);
      animateReveal(s1Curves, EPl, VPl, ctx, 0);
    } else {
      animateReveal(s0Curves, EPl, VPl, ctx, 1);
      animateReveal(s1Curves, EPl, VPl, ctx, null);
    }
  };

  S.step([
    "Phần 1, Thuật toán Quintic hai pha của LKA / ELK planner (chạy độc lập bằng các unit T1–T7, T9–T11). Khi can thiệp bắt đầu, xe đang lệch d₀ và trôi ra phía biên nguy hiểm với vận tốc ḋ₀ cùng chiều. Bộ sinh luôn bắt đầu từ trạng thái đo (d₀, ḋ₀, d̈₀) và bám hành lang do T9 chốt.",
    "Nếu chỉ dùng một quintic ngắn để kéo xe về tâm, đa thức phải vừa hãm đà trôi ra vừa quay đầu ngay, làm đỉnh vận tốc đảo chiều |ḋ| và jerk |d‴| rất lớn, dễ khiến xe quá lố sang phía bên kia tâm làn.",
    "Ngược lại, nếu kéo dài một quintic cho êm hơn, xe không kịp triệt tiêu vận tốc trôi ra và bánh xe vượt quá biên nguy hiểm.",
  ], animateElk);

  S.step([
    "Giải pháp là tách quỹ đạo can thiệp thành hai pha quintic. Pha 1 chặn đà trong T_lka hoặc T_elk: đưa xe từ trạng thái đo tới đỉnh d_đỉnh và dừng hoàn toàn (ḋ = d̈ = d‴ = 0), triệt tiêu vận tốc trôi ra. Nếu xe đã tự hướng về tâm thì bỏ pha 1; T7 quét lưới ΔT → T_max ưu tiên ứng viên không bị T10 cắt.",
    "Pha 2 đưa xe từ đỉnh đứng yên về tâm làn trong T_return với vận tốc đảo chiều nhỏ, tránh vượt quá tâm làn. Hệ số giữ cố định trên hành lang T9 tới khi ổn định đủ T_end_hold + T_end_margin để báo COMPLETED.",
    "Với ELK do xe ngược chiều hoặc đang vượt ở làn bên, pha 2 tách thành hai tốc độ nối trơn tại (d_mid, v_mid): đoạn nhanh T_return_object dùng quintic đảo thời gian (tự nới nếu vượt jerk) để rời vùng sát xe làn bên sớm, đoạn chậm T_return hạ tốc êm về tâm không quá lố.",
  ], animateElk);

  S.step([
    "Phần 2, Kết quả chính thức từ PP-TS-026 (20261118-1712). So với một pha quintic trượt 34 lượt (V0) và bản kéo dài trượt 32 lượt (V1), phương án hai pha V4 (T_lka 1,25 s, T_elk 0,75 s, T_return 4 s) giảm lượt trượt trên bộ kiểm xuống còn 6 và xoá sạch PP-SWR-094. Đánh đổi là thời gian tới COMPLETED tăng 1–2 s.",
    "Trên regression chính thức ngày 18/11 (edb02b8 → e3158a5, 2.309 lượt), hai pha đưa PP-SWR-094 từ 124 xuống 0, PP-SWR-085 từ 23 xuống 0 và PP-SWR-086 từ 7 xuống 0.",
  ]);

  S.step([
    "Khi mở rộng phạm vi kiểm tra cho ELK xe làn bên trong PP-TS-030 (20261123-1419), một tốc độ nhanh V0 trượt 13/22 lượt PP-SWR-094, còn một tốc độ chậm V3 trượt PP-SWR-088 ở S8b. Phương án V2 về hai tốc độ (1,5 s + 4 s) đạt 0 trượt ở cả bộ chỉnh lẫn bộ kiểm và hoàn tất nhanh nhất (PP-SWR-082 xấu nhất 3,97 s).",
    "Qua chuỗi regression từ 23/11 (54307f1 → 9f2f367) đến 26/11 (d5d960a, 2.310 lượt), số lượt trượt PP-SWR-094 giảm từ 146 xuống 6 rồi còn duy nhất 1 lượt (G01-S4c), trong khi 088, 085 và 086 đều bằng 0.",
  ]);

  S.step([
    "Trên bộ đầy đủ ngày 26/11 (8151e17, 7.322 lượt) sau khi tách hai planner, mọi yêu cầu về trạng thái kết thúc (084), an toàn phía đối diện (085), DTLE và khoảng hở xe làn bên (086, 088), cùng giới hạn a_y và jerk khi can thiệp (110–113) đều đạt 100 % trên ca danh định.",
    "Tồn đọng còn lại tập trung ở nhóm ca mới S32/S33 xe máy hoặc ô tô làn bên cho PP-SWR-094 (2.552/2.618, PP-PR-107, 108) và ngưỡng đóng trạng thái COMPLETED của T9 ở PP-SWR-032 (1.991/2.119) và PP-SWR-090 (2.111/2.186, PP-PR-073, 098).",
  ]);
})();
