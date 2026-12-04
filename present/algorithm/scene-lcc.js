"use strict";
/*
 * Phase 1 · HWA / LCC · Quintic vs QP (MLP warm start) — Bản tối giản
 * - Phần 1 · Thuật toán (2 slide song song): Quintic bên trái, QP + MLP bên phải.
 * - Phần 2 · Hiệu năng (4 slide số liệu thật 41ec63f):
 *     Slide 2: Điều kiện bình thường (B1)
 *     Slide 3: Edge Cases (B2–B5)
 *     Slide 4: Tổng quan 905 cặp LCC
 *     Slide 5: Thời gian tính (Violin KDE)
 */

const sections = {
  lcc: {
    planner: "Phase 1 · HWA / LCC",
    title: "Quintic vs QP",
    detail: "Đa thức giải đóng & Tối ưu có ràng buộc",
    color: "q",
    say: "Phase 1 trình bày hai thuật toán của HWA / LCC planner: Quintic giải đóng và QP khởi tạo bằng MLP warm start. Phần 1 đối chiếu bản chất thuật toán; Phần 2 tổng hợp hiệu năng từ 1.908 cặp hồi quy thật.",
  },
  elk: {
    planner: "Phase 2 · LKA / ELK",
    title: "Quintic 2 pha",
    detail: "Chặn đà trôi và đưa xe về tâm",
    color: "e",
    say: "Phase 2 tách riêng cho LKA / ELK planner. Phần 1 giải thích vì sao một quintic đơn không đủ, cách tách hai pha và nhánh về tâm hai tốc độ cho ELK xe làn bên. Phần 2 là kết quả từ PP-TS-026, PP-TS-030 và bộ kiểm đầy đủ 26/11.",
  },
};

function addSectionTitle(scene, section) {
  const { planner, title, detail, color, say } = section;
  scene.intro(say);
  scene.add(
    '<div class="section-title" style="--accent:' + cvar(color) + '">' +
    '<div class="opening-kicker" style="margin-bottom:8px">' + planner + '</div>' +
    '<h2>' + title + '</h2>' +
    '<div class="opening-detail">' + detail + '</div>' +
    '</div>',
    { x: 160, y: 290, in: -1, out: 0, delay: .08, dur: .5, cls: "instant-exit" }
  );
}

(() => {
  const R = DATA.reg41;
  const S = Deck.scene("lcc", "Phase 1 · HWA / LCC");
  addSectionTitle(S, sections.lcc);

  const hold = "instant-exit";
  const cue = (step, delay = 0) => 'data-in="' + step + '" style="--d:' + delay + 's"';
  const legendHead =
    '<div class="legend" style="font-size:19px;gap:24px">' +
      '<span><i class="sw q"></i>Quintic</span>' +
      '<span><i class="sw p"></i>QP + MLP</span>' +
    '</div>';

  /* ================================================================
   * SLIDE 0: Phần 1 · Thuật toán (1/2) — Song song tối giản
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 1 · Thuật toán (1/2)", "Quintic vs QP + MLP (40 Hz)", "q"),
    { x: 80, y: 44, in: 0, out: 1, cls: hold });

  const D0 = 1.0, V0 = 0.35;
  const del0 = -D0 - V0, del1 = -V0;
  const c3 = 0.5 * (20 * del0 - 8 * del1), c4 = 0.5 * (-30 * del0 + 14 * del1), c5 = 0.5 * (12 * del0 - 6 * del1);
  const qd = t => D0 + V0 * t + t * t * t * (c3 + t * (c4 + t * c5));

  const Pq = new Plot({ w: 660, h: 390, x: [0, 1], y: [-0.25, 1.3], l: 56, r: 28, t: 36, b: 80 });
  const qPlotSvg =
    Pq.frame({ xt: [[0, "0"], [0.5, "0,5T"], [1, "T"]], yt: [[0, "d★"], [1, "d₀"]], xl: "t", yl: "d(t)", baseline: 0 }) +
    curve(Pq.d(series(0, 1, 80, qd)), "q", { step: "0", dur: 1.0 }) +
    dot(Pq.X(0), Pq.Y(D0), "q", { r: 7, step: "0", delay: .15 }) +
    dot(Pq.X(1), Pq.Y(0), "q", { r: 7, step: "0", delay: .45 }) +
    txt(Pq.X(0.04), Pq.Y(D0) - 18, "(d₀, ḋ₀, d̈₀)", "labs fade", "start", cue("0", .25) + ' style="fill:var(--q)"') +
    txt(Pq.X(0.98), Pq.Y(0) - 24, "(d★, 0, 0)", "labs fade", "end", cue("0", .55) + ' style="fill:var(--q)"');

  S.add(
    '<div style="width:696px;display:flex;flex-direction:column;gap:22px">' +
      '<div style="font-size:28px;font-weight:700;color:var(--q)">Quintic · Đa thức bậc 5</div>' +
      svg(Pq.w, Pq.h, qPlotSvg, "Quỹ đạo đa thức bậc năm") +
      '<div class="card" style="padding:22px 26px">' +
        '<div style="font-size:24px;font-weight:650">d(t) = c₀ + c₁t + … + c₅t⁵</div>' +
        '<div style="font-size:19px;color:var(--muted);margin-top:6px">Giải đóng 3×3 · 0 vòng lặp</div>' +
      '</div>' +
    '</div>',
    { x: 80, y: 186, in: 0, out: 1, cls: hold }
  );

  const s5 = x => 10 * x ** 3 - 15 * x ** 4 + 6 * x ** 5;
  const dNewFn = t => 0.62 * (1 - s5(t));
  const dOldFn = t => 0.62 * (1 - 0.42 * t ** 2);
  const Pp = new Plot({ w: 660, h: 390, l: 56, r: 46, t: 36, b: 80, x: [0, 1], y: [-0.15, 0.84] });
  const pPlotSvg =
    Pp.frame({ xt: [[0, "0"], [0.5, "H/2"], [1, "H = N·Δt"]], yt: [[0, "d★"], [0.62, "d₀"]], xl: "N=30", yl: "d(t)", baseline: 0 }) +
    '<path class="ln ref thin fade" ' + cue("0", .3) + ' style="stroke-dasharray:6 6" d="M' + Pp.X(0) + " " + Pp.Y(0.75) + "H" + Pp.X(1) + '"/>' +
    '<path class="ln ref thin fade" ' + cue("0", .3) + ' style="stroke-dasharray:6 6" d="M' + Pp.X(0) + " " + Pp.Y(-0.08) + "H" + Pp.X(1) + '"/>' +
    txt(Pp.X(1) - 6, Pp.Y(0.75) - 10, "±eᵢ", "labs fade", "end", cue("0", .35)) +
    curve(Pp.d(series(0, 1, 70, dOldFn)), "ref dash", { draw: false, step: "0", delay: .4 }) +
    curve(Pp.d(series(0, 1, 90, dNewFn)), "p", { step: "0", delay: .5, dur: 1.0 }) +
    txt(Pp.X(0.74), Pp.Y(dOldFn(0.74)) - 14, "d cũ", "labs fade", "start", cue("0", .65)) +
    txt(Pp.X(0.32), Pp.Y(dNewFn(0.32)) + 26, "d★", "labs fade", "end", cue("0", .8) + ' style="fill:var(--p);font-weight:700"');

  S.add(
    '<div style="width:696px;display:flex;flex-direction:column;gap:22px">' +
      '<div style="font-size:28px;font-weight:700;color:var(--p)">QP + MLP Warmstart</div>' +
      svg(Pp.w, Pp.h, pPlotSvg, "Quỹ đạo QP trong hành lang") +
      '<div class="card" style="padding:22px 26px">' +
        '<div style="font-size:24px;font-weight:650">min Σ (wⱼjᵢ² + w_d|dᵢ−d★|² + w_o|dᵢ−dᵢᶜᵘ̃|²)</div>' +
        '<div style="font-size:19px;color:var(--muted);margin-top:6px">Ép hành lang ±eᵢ · MLP khởi tạo + ADMM</div>' +
      '</div>' +
    '</div>',
    { x: 824, y: 186, in: 0, out: 1, cls: hold }
  );

  /* ================================================================
   * SLIDE 1: Phần 1 · Thuật toán (2/2) — Cơ chế giữ biên
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 1 · Thuật toán (2/2)", "Kẹp hậu kỳ vs Ép biên trực tiếp", "p"),
    { x: 80, y: 44, in: 1, out: 2, cls: hold });

  const AYK = new Plot({ w: 660, h: 420, x: [0, 1], y: [0, 1.32], l: 74, r: 28, t: 36, b: 80 });
  const ayLim = 0.85;
  const ptsAyCand = series(0, 1, 80, t => 0.45 + 0.72 * Math.pow(Math.sin(Math.PI * t), 1.4));
  const ptsAyClamp = ptsAyCand.map(([t, y]) => [t, Math.min(ayLim, y)]);
  const ayConcept =
    AYK.frame({ xt: [[0, "0"], [0.5, "0,5T"], [1, "T"]], yt: [[ayLim, "a_ysmax"]], xl: "t / T", yl: "a_y", baseline: 0 }) +
    curve(AYK.d([[0, ayLim], [1, ayLim]]), "lim", { draw: false }) +
    curve(AYK.d(ptsAyCand), "q", { step: "1", dur: 0.9 }) +
    curve(AYK.d(ptsAyClamp), "bad", { step: "1", delay: .4, dur: 0.9 }) +
    txt(AYK.X(0.5), AYK.Y(1.22), "ứng viên Quintic", "labs fade", "middle", cue("1", .3) + ' style="fill:var(--q)"') +
    txt(AYK.X(0.5), AYK.Y(ayLim) + 34, "T10 kẹp → lệch đích", "labs fade", "middle", cue("1", .7) + ' style="fill:var(--bad)"');

  S.add(
    '<div style="width:696px;display:flex;flex-direction:column;gap:24px">' +
      '<div style="font-size:28px;font-weight:700;color:var(--q)">Quintic · Kẹp hậu kỳ T10</div>' +
      '<div class="fs" style="font-size:17px">' +
        '<span>Quét T += ΔT</span><i>→</i><span>Kiểm tra a_y, j</span><i>→</i><span class="bad">T10 kẹp cứng</span>' +
      '</div>' +
      svg(AYK.w, AYK.h, ayConcept, "Quintic vượt trần bị T10 kẹp") +
    '</div>',
    { x: 80, y: 186, in: 1, out: 2, cls: hold }
  );

  const archSvg =
    '<g class="fade" ' + cue("1", .2) + '>' +
      '<rect x="10" y="70" width="174" height="94" rx="16" fill="var(--surface)"/>' +
      txt(97, 112, "28 đặc trưng", "lab", "middle", 'style="font-size:19px"') +
      txt(97, 140, "trạng thái + làn", "labs", "middle") +
      '<path d="M184 117H232" stroke="var(--n)" stroke-width="2.5"/><polygon points="240,117 229,111 229,123" fill="var(--n)"/>' +
      '<rect x="240" y="70" width="182" height="94" rx="16" fill="#eda10018" stroke="var(--n)" stroke-width="2"/>' +
      txt(331, 112, "MLP (2×32)", "lab", "middle", 'style="font-size:19px;fill:#a87100"') +
      txt(331, 140, "OOD ≤ 5σ", "labs", "middle") +
      '<path d="M422 117H470" stroke="var(--p)" stroke-width="2.5"/><polygon points="478,117 467,111 467,123" fill="var(--p)"/>' +
      '<rect x="478" y="70" width="174" height="94" rx="16" fill="#eb683418" stroke="var(--p)" stroke-width="2"/>' +
      txt(565, 112, "ADMM K=25", "lab", "middle", 'style="font-size:19px;fill:var(--p)"') +
      txt(565, 140, "ép biên trực tiếp", "labs", "middle") +
      '<rect x="240" y="216" width="182" height="72" rx="14" fill="#fff" stroke="var(--hair)" stroke-dasharray="5 4"/>' +
      txt(331, 248, "Fallback: d cũ", "labs", "middle", 'style="font-weight:650"') +
      txt(331, 270, "ngoài 5σ", "labs", "middle") +
      '<path d="M422 252H565V172" fill="none" stroke="var(--quiet)" stroke-width="1.8" stroke-dasharray="5 4"/>' +
    '</g>';

  S.add(
    '<div style="width:696px;display:flex;flex-direction:column;gap:24px">' +
      '<div style="font-size:28px;font-weight:700;color:var(--p)">QP + MLP · Ép biên trực tiếp</div>' +
      '<div class="fs" style="font-size:17px">' +
        '<span>MLP OOD 5σ</span><i>→</i><span class="accent" style="border-color:var(--p)">ADMM K=25</span><i>→</i><span>Thỏa biên + d cũ</span>' +
      '</div>' +
      svg(660, 420, archSvg, "Kiến trúc MLP warm start và ADMM") +
    '</div>',
    { x: 824, y: 186, in: 1, out: 2, cls: hold }
  );

  /* ================================================================
   * SLIDE 2: Phần 2 · Hiệu năng (1/4) — Điều kiện bình thường (B1)
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 2 · Hiệu năng (1/4)", "Điều kiện bình thường (B1)", "q", true),
    { x: 80, y: 44, in: 2, out: 3, cls: hold });
  S.add(legendHead, { x: 1210, y: 66, in: 2, out: 3, cls: hold });

  const b1 = R.b1;
  const b1ScatterSvg = (() => {
    const XL = 92, XR = 1400, YB = 548, YT = 38;
    const sx = ay => XL + Math.min(3.0, Math.max(0.0, ay)) / 3.0 * (XR - XL);
    const sy = off => YB - Math.min(0.85, Math.max(0.0, off)) / 0.85 * (YB - YT);
    const yLim = sy(0.5), xLim = sx(2.8);
    let o =
      '<rect x="' + XL + '" y="' + YT + '" width="' + (xLim - XL).toFixed(1) + '" height="' + (yLim - YT).toFixed(1) + '" fill="#d03b3b" fill-opacity=".06"/>' +
      '<rect x="' + xLim.toFixed(1) + '" y="' + YT + '" width="' + (XR - xLim).toFixed(1) + '" height="' + (YB - YT).toFixed(1) + '" fill="#d03b3b" fill-opacity=".08"/>';
    [0, 0.5, 1, 1.5, 2, 2.5, 3].forEach(t => {
      const x = sx(t);
      o += '<line x1="' + x.toFixed(1) + '" y1="' + YT + '" x2="' + x.toFixed(1) + '" y2="' + YB + '" stroke="#edeaf2" stroke-width="1.5"/>';
      o += txt(x.toFixed(1), YB + 30, t % 1 ? fmt(t, 1) : String(t), "labs", "middle", 'style="font-size:17px"');
    });
    [0, 0.2, 0.4, 0.5, 0.6, 0.8].forEach(t => {
      const y = sy(t);
      o += '<line x1="' + XL + '" y1="' + y.toFixed(1) + '" x2="' + XR + '" y2="' + y.toFixed(1) + '" stroke="#edeaf2" stroke-width="1.5"/>';
      o += txt(XL - 14, (y + 6).toFixed(1), t === 0.5 ? "0,50" : (t ? fmt(t, 1) : "0"), "labs", "end", 'style="font-size:17px"');
    });
    o += '<line x1="' + XL + '" y1="' + YB + '" x2="' + XR + '" y2="' + YB + '" stroke="#c9c5d6" stroke-width="2"/>' +
      '<line x1="' + XL + '" y1="' + YT + '" x2="' + XL + '" y2="' + YB + '" stroke="#c9c5d6" stroke-width="2"/>' +
      '<line x1="' + XL + '" y1="' + yLim.toFixed(1) + '" x2="' + XR + '" y2="' + yLim.toFixed(1) + '" stroke="#1d1d1f" stroke-width="1.8" stroke-dasharray="7 6"/>' +
      txt(XL + 14, (yLim - 10).toFixed(1), "0,50 m", "labs", "start", 'style="font-size:16px;font-weight:650;fill:var(--muted)"') +
      '<line x1="' + xLim.toFixed(1) + '" y1="' + YT + '" x2="' + xLim.toFixed(1) + '" y2="' + YB + '" stroke="#1d1d1f" stroke-width="1.8" stroke-dasharray="7 6"/>' +
      txt((xLim - 12).toFixed(1), YT + 22, "2,8 m/s²", "labs", "end", 'style="font-size:16px;font-weight:650;fill:var(--muted)"');

    b1.pts.forEach(([qa, qd, pa, pd]) => {
      const x1 = sx(qa), y1 = sy(qd), x2 = sx(pa), y2 = sy(pd);
      if (Math.hypot(x2 - x1, y2 - y1) > 5) {
        o += '<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '" stroke="#817c8d" stroke-opacity=".38" stroke-width="1.5"/>';
      }
    });
    b1.pts.forEach(([qa, qd]) => {
      o += '<circle cx="' + sx(qa).toFixed(1) + '" cy="' + sy(qd).toFixed(1) + '" r="5.5" fill="var(--q)" fill-opacity=".60" stroke="#fff" stroke-width="1"/>';
    });
    b1.pts.forEach(([, , pa, pd]) => {
      o += '<circle cx="' + sx(pa).toFixed(1) + '" cy="' + sy(pd).toFixed(1) + '" r="5.5" fill="var(--p)" fill-opacity=".68" stroke="#fff" stroke-width="1"/>';
    });

    o += txt(XR, YB + 62, "a_y [m/s²]", "labs", "end", 'style="font-size:18px;font-weight:640;fill:var(--muted)"') +
      txt(XL, YT - 14, "Lệch tâm [m]", "labs", "start", 'style="font-size:18px;font-weight:640;fill:var(--muted)"');
    return svg(1440, 624, o, "Ma trận a_y và độ lệch tâm B1");
  })();

  S.add(
    '<div style="width:1440px;display:flex;flex-direction:column;gap:8px">' +
      '<div style="font-size:20px;font-weight:620;color:var(--muted)">a_y vs Độ lệch tâm · ' + b1.pts.length + ' case LCC</div>' +
      b1ScatterSvg +
    '</div>',
    { x: 80, y: 176, in: 2, out: 3, cls: hold }
  );

  /* ================================================================
   * SLIDE 3: Phần 2 · Hiệu năng (2/4) — Edge Cases (B2–B5)
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 2 · Hiệu năng (2/4)", "Edge Cases (B2–B5)", "p", true),
    { x: 80, y: 44, in: 3, out: 4, cls: hold });
  S.add(legendHead, { x: 1210, y: 66, in: 3, out: 4, cls: hold });

  const edgeRows = [
    ["PP-SWR-051 · Min DLC", "BLOCKER lấn vạch", "15 trượt", "12 trượt", "−3 BLOCKER"],
    ["PP-SWR-050 · Lệch tâm", "B2 p95", "3,87 m", "2,44 m", "−37%"],
    ["PP-SWR-003 · Path jerk", "B5 p95", "2,51 m/s³", "1,91 m/s³", "−24%"],
    ["PP-SWR-100 · Liên tục", "B5 p50", "0,277", "0,225", "−19%"],
  ];

  S.add(
    '<div class="card" style="width:880px;height:620px;padding:30px 36px;display:flex;flex-direction:column;justify-content:space-between">' +
      '<div style="display:grid;grid-template-columns:1.5fr .7fr .7fr .8fr;font-size:16px;font-weight:640;color:var(--muted);padding-bottom:14px;border-bottom:1.5px solid var(--hair)">' +
        '<span>Chỉ số trọng yếu</span><span style="color:var(--q)">Quintic</span><span style="color:var(--p)">QP + MLP</span><span style="text-align:right">Cải thiện</span>' +
      '</div>' +
      edgeRows.map(([t, s, qv, pv, b], i) =>
        '<div style="display:grid;grid-template-columns:1.5fr .7fr .7fr .8fr;align-items:center;padding:24px 0;' + (i < 3 ? 'border-bottom:1px solid var(--hair)' : '') + '">' +
          '<div><b style="font-size:21px">' + t + '</b><div style="font-size:16px;color:var(--muted)">' + s + '</div></div>' +
          '<div style="font-size:24px;font-weight:700;color:var(--q)">' + qv + '</div>' +
          '<div style="font-size:24px;font-weight:700;color:var(--p)">' + pv + '</div>' +
          '<div style="text-align:right"><span class="planner-pill" style="border:0;background:#23855618;color:var(--good);font-size:16px;font-weight:700">' + b + '</span></div>' +
        '</div>'
      ).join("") +
    '</div>',
    { x: 80, y: 184, in: 3, out: 4, cls: hold }
  );

  const ed = R.edge;
  S.add(
    '<div style="width:520px;height:620px;display:flex;flex-direction:column;gap:20px">' +
      '<div class="tile" style="padding:28px 30px;flex:1;justify-content:center">' +
        '<div style="font-size:16px;font-weight:650;color:var(--muted);margin-bottom:6px">PHẠM VI T7 · ' + ed.n.toLocaleString("vi-VN") + ' EDGE CASES</div>' +
        '<div class="big" style="color:var(--p);font-size:58px">' + ed.qLccFail + ' → ' + ed.pLccFail + '<small>trượt T7</small></div>' +
        '<div class="sub" style="font-size:19px;color:var(--good);font-weight:620">✓ 0 ca trượt mới phát sinh</div>' +
      '</div>' +
      '<div class="card" style="padding:26px 30px;flex:1;display:flex;flex-direction:column;justify-content:center;gap:14px">' +
        '<div style="font-size:16px;font-weight:650;color:var(--muted)">CA ĐƯỢC QP GIẢI QUYẾT</div>' +
        '<div style="display:flex;flex-wrap:wrap;gap:10px">' +
          '<span class="planner-pill" style="background:#fff">S14-e · DLC (−0,47 m → ≥ 0)</span>' +
          '<span class="planner-pill" style="background:#fff">S30-d · DLC (−0,14 m → ≥ 0)</span>' +
          '<span class="planner-pill" style="background:#fff">S19-f · Biên ODD (062)</span>' +
        '</div>' +
      '</div>' +
    '</div>',
    { x: 1000, y: 184, in: 3, out: 4, cls: hold }
  );

  /* ================================================================
   * SLIDE 4: Phần 2 · Hiệu năng (3/4) — Tổng quan 905 cặp LCC
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 2 · Hiệu năng (3/4)", "Tổng quan 905 cặp LCC", "q", true),
    { x: 80, y: 44, in: 4, out: 5, cls: hold });
  S.add(legendHead, { x: 1210, y: 66, in: 4, out: 5, cls: hold });

  const wtlSvg = (() => {
    const XL = 195, W = 440;
    let o =
      txt(XL, 20, "← QP tốt hơn", "labs", "start", 'style="font-size:14px;font-weight:700;fill:var(--p)"') +
      txt(XL + W / 2, 20, "Ngang nhau", "labs", "middle", 'style="font-size:14px;font-weight:600;fill:var(--quiet)"') +
      txt(XL + W, 20, "Quintic tốt hơn →", "labs", "end", 'style="font-size:14px;font-weight:700;fill:var(--q)"');
    R.overview.forEach((row, i) => {
      const y = 52 + i * 74, w1 = row.pWin * W, w2 = row.tie * W, w3 = row.qWin * W;
      o += txt(0, y + 13, row.label, "labs", "start", 'style="font-size:16.5px;font-weight:650;fill:var(--ink)"') +
        txt(0, y + 32, row.id, "labs", "start", 'style="font-size:13.5px"') +
        '<rect class="growx" ' + cue("4", .06 * i) + ' x="' + XL + '" y="' + y + '" width="' + w1.toFixed(1) + '" height="28" rx="4" fill="var(--p)"/>' +
        '<rect x="' + (XL + w1).toFixed(1) + '" y="' + y + '" width="' + w2.toFixed(1) + '" height="28" fill="#e4e2ec"/>' +
        '<rect class="growx" ' + cue("4", .06 * i) + ' x="' + (XL + w1 + w2).toFixed(1) + '" y="' + y + '" width="' + w3.toFixed(1) + '" height="28" rx="4" fill="var(--q)"/>';
      if (row.pWin >= 0.10) o += txt((XL + w1 / 2).toFixed(1), y + 19, Math.round(row.pWin * 100) + "%", "labs", "middle", 'style="font-size:13.5px;font-weight:700;fill:#fff"');
      if (row.tie >= 0.14) o += txt((XL + w1 + w2 / 2).toFixed(1), y + 19, Math.round(row.tie * 100) + "%", "labs", "middle", 'style="font-size:13.5px;font-weight:620;fill:#48484a"');
      if (row.qWin >= 0.06) o += txt((XL + w1 + w2 + w3 / 2).toFixed(1), y + 19, Math.round(row.qWin * 100) + "%", "labs", "middle", 'style="font-size:13px;font-weight:700;fill:#fff"');
    });
    return svg(645, 480, o, "Tỷ lệ thắng hòa thua theo từng cặp");
  })();

  const qnSvg = (() => {
    const rows = R.overview.filter(r => r.id !== "PP-SWR-051");
    const XL = 155, XR = 545;
    const nx = pct => XL + Math.min(125, Math.max(0, pct)) / 125 * (XR - XL);
    const x100 = nx(100);
    let o = '<rect x="' + x100.toFixed(1) + '" y="26" width="' + (XR - x100).toFixed(1) + '" height="410" fill="#d03b3b" fill-opacity=".07"/>';
    [0, 25, 50, 75, 100].forEach(p => {
      const x = nx(p);
      o += '<line x1="' + x.toFixed(1) + '" y1="26" x2="' + x.toFixed(1) + '" y2="436" stroke="' + (p === 100 ? "var(--ink)" : "#edeaf2") + '" stroke-width="' + (p === 100 ? "1.8" : "1.3") + '"' + (p === 100 ? ' stroke-dasharray="5 4"' : "") + '/>';
      o += txt(x.toFixed(1), 458, p + "%", "labs", "middle", 'style="font-size:13.5px;font-weight:' + (p === 100 ? "700;fill:var(--bad)" : "500") + '"');
    });
    o += txt(x100.toFixed(1), 18, "Ngưỡng 100%", "labs", "middle", 'style="font-size:13.5px;font-weight:700;fill:var(--bad)"');

    rows.forEach((row, i) => {
      const yTop = 58 + i * 78;
      o += txt(0, yTop + 12, row.label, "labs", "start", 'style="font-size:16.5px;font-weight:650;fill:var(--ink)"') +
        txt(0, yTop + 30, "ngưỡng " + fmt(row.limit, 1), "labs", "start", 'style="font-size:13px"');
      [[0, row.q, "var(--q)"], [18, row.p, "var(--p)"]].forEach(([dy, stats, col]) => {
        const [p25, p50, p75, p95] = stats.map(v => 100 * v / row.limit);
        const yy = yTop + dy;
        o += '<line x1="' + nx(p25).toFixed(1) + '" y1="' + yy + '" x2="' + nx(p95).toFixed(1) + '" y2="' + yy + '" stroke="' + col + '" stroke-width="2.5" stroke-opacity=".55"/>' +
          '<rect x="' + nx(p25).toFixed(1) + '" y="' + (yy - 5.5) + '" width="' + Math.max(4, nx(p75) - nx(p25)).toFixed(1) + '" height="11" rx="4" fill="' + col + '" fill-opacity=".32" stroke="' + col + '" stroke-width="1.2"/>' +
          '<circle cx="' + nx(p50).toFixed(1) + '" cy="' + yy + '" r="5" fill="' + col + '" stroke="#fff" stroke-width="1.5"/>' +
          '<line x1="' + nx(p95).toFixed(1) + '" y1="' + (yy - 5) + '" x2="' + nx(p95).toFixed(1) + '" y2="' + (yy + 5) + '" stroke="' + col + '" stroke-width="2.5" stroke-linecap="round"/>';
        if (p95 > 115) o += txt(XR + 6, yy + 4, "p95: " + Math.round(p95) + "%", "labs", "start", 'style="font-size:12px;font-weight:700;fill:' + col + '"');
      });
    });
    return svg(650, 480, o, "Phân vị quy chuẩn theo ngưỡng an toàn");
  })();

  S.add(
    '<div class="card" style="width:724px;height:620px;display:flex;flex-direction:column">' +
      '<div style="font-size:20px;font-weight:650;margin-bottom:8px">Thắng / Hòa / Thua từng cặp</div>' +
      '<div style="flex:1;display:flex;align-items:center">' + wtlSvg + '</div>' +
    '</div>',
    { x: 80, y: 184, in: 4, out: 5, cls: hold }
  );
  S.add(
    '<div class="card" style="width:696px;height:620px;display:flex;flex-direction:column">' +
      '<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px">' +
        '<div style="font-size:20px;font-weight:650">Phân vị % ngưỡng</div>' +
        '<span style="font-size:14.5px;color:var(--muted)">● p50 · ▬ IQR · | p95</span>' +
      '</div>' +
      '<div style="flex:1;display:flex;align-items:center">' + qnSvg + '</div>' +
    '</div>',
    { x: 824, y: 184, in: 4, out: 5, cls: hold }
  );

  /* ================================================================
   * SLIDE 5: Phần 2 · Hiệu năng (4/4) — Thời gian tính (Violin)
   * ================================================================ */
  S.add(slideHead("HWA / LCC", "Phần 2 · Hiệu năng (4/4)", "Thời gian tính mỗi chu kỳ", "p", true),
    { x: 80, y: 44, in: 5, out: 6, cls: hold });
  S.add(legendHead, { x: 1210, y: 66, in: 5, out: 6, cls: hold });

  const tm = R.timing;
  const violinSvg = (() => {
    const Y0 = 365, Y1 = 32, YMAX = 1.6, XL = 84, XR = 680, cxQ = 255, cxP = 515;
    const my = ms => Y0 - Math.min(YMAX, Math.max(0, ms)) / YMAX * (Y0 - Y1);
    const violinPath = (pts, cx, hw) => {
      const act = pts.filter(([, w]) => w > 0);
      if (!act.length) return "";
      const core = [[Math.max(0, act[0][0] - 0.03), 0], ...act, [Math.min(YMAX, act[act.length - 1][0] + 0.03), 0]];
      const right = core.map(([y, w]) => [(cx + w * hw).toFixed(2), my(y).toFixed(2)]);
      const left = core.slice().reverse().map(([y, w]) => [(cx - w * hw).toFixed(2), my(y).toFixed(2)]);
      const all = [...right, ...left];
      return "M" + all[0][0] + "," + all[0][1] + " " + all.slice(1).map(([x, y]) => "L" + x + "," + y).join(" ") + " Z";
    };
    let o = "";
    [0, 0.25, 0.5, 0.75, 1, 1.25, 1.5].forEach(t => {
      const y = my(t);
      o += '<line x1="' + XL + '" y1="' + y.toFixed(1) + '" x2="' + XR + '" y2="' + y.toFixed(1) + '" stroke="#edeaf2" stroke-width="1.5"/>';
      o += txt(XL - 12, (y + 5).toFixed(1), t ? String(t).replace(".", ",") : "0", "labs", "end", 'style="font-size:15px"');
    });
    o += txt(XL - 12, 18, "[ms]", "labs", "end", 'style="font-size:14px;font-weight:620"') +
      '<line x1="' + XL + '" y1="' + Y0 + '" x2="' + XR + '" y2="' + Y0 + '" stroke="#c9c5d6" stroke-width="2"/>' +
      '<line x1="' + XL + '" y1="' + Y1 + '" x2="' + XL + '" y2="' + Y0 + '" stroke="#c9c5d6" stroke-width="2"/>' +
      '<path class="grow" ' + cue("5", .1) + ' style="transform-origin:' + cxQ + 'px ' + Y0 + 'px" d="' + violinPath(tm.qKde, cxQ, 102) + '" fill="var(--q)" fill-opacity=".20" stroke="var(--q)" stroke-width="2.5" stroke-linejoin="round"/>' +
      txt(cxQ, 404, "Quintic", "lab", "middle", 'style="font-size:21px;font-weight:660;fill:var(--q)"') +
      '<path class="grow" ' + cue("5", .2) + ' style="transform-origin:' + cxP + 'px ' + Y0 + 'px" d="' + violinPath(tm.pKde, cxP, 102) + '" fill="var(--p)" fill-opacity=".20" stroke="var(--p)" stroke-width="2.5" stroke-linejoin="round"/>' +
      txt(cxP, 404, "QP + MLP", "lab", "middle", 'style="font-size:21px;font-weight:660;fill:var(--p)"');
    return svg(700, 425, o, "Phân bố mật độ thời gian tính");
  })();

  S.add(
    '<div class="card" style="width:826px;height:620px;display:flex;flex-direction:column">' +
      '<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px">' +
        '<div style="font-size:20px;font-weight:650">Phân bố mật độ thời gian tính [ms]</div>' +
        '<span style="font-size:15px;color:var(--muted)">1,41 triệu chu kỳ</span>' +
      '</div>' +
      '<div style="flex:1;display:flex;align-items:center">' + violinSvg + '</div>' +
    '</div>',
    { x: 80, y: 184, in: 5, out: 6, cls: hold }
  );

  S.add(
    '<div style="width:586px;height:620px;display:flex;flex-direction:column;gap:20px">' +
      '<div class="tile" style="padding:26px 30px;flex:1;justify-content:center">' +
        '<div class="big" style="color:var(--q);font-size:66px">' + fmt(tm.qMed, 2) + '<small>ms</small></div>' +
        '<div class="cap" style="font-size:22px">Quintic · Trung vị</div>' +
        '<div class="sub" style="font-size:18px">p95 = ' + fmt(tm.qP95, 2) + ' ms · p99 = ' + fmt(tm.qP99, 2) + ' ms</div>' +
      '</div>' +
      '<div class="tile" style="padding:26px 30px;flex:1;justify-content:center">' +
        '<div class="big" style="color:var(--p);font-size:66px">' + fmt(tm.pMed, 2) + '<small>ms</small></div>' +
        '<div class="cap" style="font-size:22px">QP + MLP · Trung vị</div>' +
        '<div class="sub" style="font-size:18px">p95 = ' + fmt(tm.pP95, 2) + ' ms · p99 = ' + fmt(tm.pP99, 2) + ' ms (+' + fmt(tm.pMed - tm.qMed, 2) + ' ms)</div>' +
      '</div>' +
      '<div style="font-size:16px;color:var(--quiet);padding:0 4px">Chiếm &lt; 4% ngân sách chu kỳ 25 ms (40 Hz) · gồm SIL adapter.</div>' +
    '</div>',
    { x: 934, y: 184, in: 5, out: 6, cls: hold }
  );

  /* ================================================================
   * LỜI THOẠI (Script cột trái)
   * ================================================================ */
  S.step(
    "Phần 1, Thuật toán HWA / LCC đặt song song hai phương án ở 40 Hz. Bên trái, Quintic dùng đa thức bậc năm giải đóng hệ 3×3 không cần lặp. Bên phải, QP chia tầm nhìn H thành N=30 khoảng jerk hằng, tối ưu quỹ đạo ngay trong hành lang ±eᵢ với khởi tạo từ mạng MLP."
  );
  S.step(
    "Về cơ chế kiểm biên: Quintic quét tăng thời lượng T rồi giao cho tầng hậu kỳ T10 kẹp a_ysmax và j_max, nên trên cua gắt path dễ lệch đích. Ngược lại, QP tuyến tính hoá a_y quanh đường cũ và ép trực tiếp ràng buộc biên trong 25 vòng ADMM nhờ warm start MLP 0,08 ms (hoặc lùi về d cũ nếu OOD ngoài 5σ)."
  );
  S.step(
    "Phần 2, Hiệu năng trên 1.908 cặp hồi quy thật (41ec63f). Ở điều kiện bình thường B1 (737 runs), hai thuật toán ổn định ngang nhau quanh a_y 0,07 m/s² và lệch tâm 0,10 m; QP giảm một nửa số lỗi T7 (4 → 2, giải quyết hết ca né xe 066) và kéo đuôi lệch p95 từ 0,498 m xuống 0,400 m. 14 ca trượt chung thuộc LKA/ELK."
  );
  S.step(
    "Trên tập Edge Cases B2–B5 (1.197 runs), 4 chỉ số bộc lộ rõ sự khác biệt là Min DLC 051, Lệch tâm tối đa 050, Biên a_y / Jerk 068–003 và Liên tục giữa 2 chu kỳ 100. QP không phát sinh lỗi mới, giải quyết 3 ca BLOCKER lấn vạch (S14-e, S30-d) và 1 ca biên ODD (S19-f), đồng thời giảm 37% lệch tâm p95 ở B2."
  );
  S.step(
    "Nhìn tổng quan trên 905 cặp LCC active: cán cân từng cặp cho thấy QP cải thiện ở 55% ca jerk path, 41% ca a_y và 39% ca jerk xe; hòa 76% ở độ liên tục; và chấp nhận đánh đổi nhẹ ở lệch tâm danh định (16% vs 25%). Trên phân vị quy chuẩn, a_y và liên tục là hai chỉ số áp sát ngưỡng 100%."
  );
  S.step(
    "Về thời gian tính trên 1,41 triệu chu kỳ đo cả luồng gọi SIL: Quintic đạt trung vị 0,64 ms và QP + MLP đạt 0,89 ms — chỉ chênh 0,25 ms và đều chiếm dưới 4% ngân sách chu kỳ 25 ms ở 40 Hz."
  );
})();
