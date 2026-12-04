(() => {
  'use strict';
  const PP = window.PP;

  const AHEAD_M = 96;
  const CAR_X = 0.14;
  const CAR_FRONT = 0.9, CAR_REAR = 0.95;
  const PAINT_HALF = 0.075;
  const JUNCTION_LAT_M = 30;       // Ca có giao lộ: thu nhỏ để thấy ít nhất 30 m mỗi bên.
  const SIGNAL_COLOR = { red: '#ff5d5d', yellow: '#ffc34d', green: '#3ddc84', off: '#6b7280' };

  const cv = document.getElementById('scene');
  const ctx = cv.getContext('2d');
  const mm = document.getElementById('minimap');
  const mctx = mm.getContext('2d');

  let W = 0, H = 0, dpr = 1, S = 8, UX = 0, VY = 0;
  let C = {};
  let cur = null, curK = -1;
  let road = null, sHint = -1;
  let ego = { x: 0, y: 0, c: 1, s: 0, yaw: 0 };
  let rain = [];
  let dragView = null;

  function readColors() {
    const cs = getComputedStyle(document.documentElement);
    const g = (n) => cs.getPropertyValue(n).trim();
    C = {
      sky: g('--scr-sky'), ground: g('--scr-ground'), road: g('--scr-road'), paint: g('--scr-paint'), lm: g('--scr-lm'), edge: g('--scr-edge'),
      text: g('--scr-text'), text2: g('--scr-text-2'),
      algQ: g('--scr-alg-quintic') || '#60A5FA',
      carQFill: g('--scr-car-quintic-fill') || 'rgba(96,165,250,0.30)',
      carQStroke: g('--scr-car-quintic-stroke') || '#93C5FD',
      algQp: g('--scr-alg-qp') || '#2DD4BF',
      carQpFill: g('--scr-car-qp-fill') || 'rgba(45,212,191,0.30)',
      carQpStroke: g('--scr-car-qp-stroke') || '#5EEAD4',
      fn: [g('--scr-fn-none') || '#7D8491', g('--scr-fn-lcc') || '#7EA6E0', g('--scr-fn-lka') || '#F5B041', g('--scr-fn-elk') || '#F472B6'],
      rawA: g('--scr-raw-a') || '#4dd0e1', rawP: g('--scr-raw-p') || '#ffb74d', rawBad: g('--scr-raw-bad') || '#ff5d73',
    };
  }

  function resize() {
    const r = cv.parentElement.getBoundingClientRect();
    dpr = Math.min(2, window.devicePixelRatio || 1);
    W = Math.max(10, Math.round(r.width));
    H = Math.max(10, Math.round(r.height));
    cv.width = Math.round(W * dpr);
    cv.height = Math.round(H * dpr);
    fitScale();
    UX = W * CAR_X;
    VY = H / 2;
    mm.width = Math.round(190 * dpr);
    mm.height = Math.round(104 * dpr);
    rain = Array.from({ length: 110 }, () => ({ x: Math.random(), y: Math.random(), l: 8 + Math.random() * 14, v: 0.7 + Math.random() * 0.9 }));
    if (cur && curK >= 0) render(cur, curK); else clear();
  }

  function fitScale() {
    S = W / AHEAD_M;
    if (cur && cur.jn && H) S = Math.min(S, (H / 2) / JUNCTION_LAT_M);
  }

  // Đổi từ khung trục sau (x tiến, y trái) sang điểm ảnh SVG.
  const Q = (x, y) => [UX + x * S, VY - y * S];
  const toEgo = (wx, wy) => {
    const rx = wx - ego.x, ry = wy - ego.y;
    return [rx * ego.c + ry * ego.s, -rx * ego.s + ry * ego.c];
  };

  function setCase(d) {
    cur = d;
    curK = -1;
    road = d.road;
    sHint = -1;
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (let i = 0; i < road.x.length; i++) {
      x0 = Math.min(x0, road.x[i]); x1 = Math.max(x1, road.x[i]);
      y0 = Math.min(y0, road.y[i]); y1 = Math.max(y1, road.y[i]);
    }
    const J = d.jn;
    if (J) {
      // Tâm và bán kính của mỗi nguyên thủy, để bỏ qua những cái ở xa; ca khác không có J.
      J._b = J.p.map((p) => {
        let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity;
        for (const run of p[4]) for (let i = 0; i < run.length; i += 2) {
          a0 = Math.min(a0, run[i]); a1 = Math.max(a1, run[i]); b0 = Math.min(b0, run[i + 1]); b1 = Math.max(b1, run[i + 1]);
        }
        return [(a0 + a1) / 2, (b0 + b1) / 2, Math.hypot(a1 - a0, b1 - b0) / 2];
      });
      for (const ring of [J.surf || [], ...J.isl]) for (let i = 0; i < ring.length; i += 2) {
        x0 = Math.min(x0, ring[i]); x1 = Math.max(x1, ring[i]); y0 = Math.min(y0, ring[i + 1]); y1 = Math.max(y1, ring[i + 1]);
      }
      J._heads = J.heads.map((hd) => ({ id: hd[0], leg: hd[1], x: hd[2], y: hd[3] }));
    }
    d._mm = { x0, x1, y0, y1 };
    fitScale();
  }

  function clear() {
    if (!W) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = C.ground;
    ctx.fillRect(0, 0, W, H);
    mctx.setTransform(1, 0, 0, 1, 0, 0);
    mctx.clearRect(0, 0, mm.width, mm.height);
  }

  function roadPt(s, off) {
    const n = road.x.length;
    const i = PP.clamp(Math.floor(s), 0, n - 2), f = PP.clamp(s - i, 0, 1);
    const x = road.x[i] + (road.x[i + 1] - road.x[i]) * f;
    const y = road.y[i] + (road.y[i + 1] - road.y[i]) * f;
    const th = road.th[i] + (road.th[i + 1] - road.th[i]) * f;
    return [x - off * Math.sin(th), y + off * Math.cos(th)];
  }

  function scan(x, y, lo, hi) {
    let best = lo, bd = Infinity;
    for (let i = lo; i <= hi; i++) {
      const dx = road.x[i] - x, dy = road.y[i] - y, dd = dx * dx + dy * dy;
      if (dd < bd) { bd = dd; best = i; }
    }
    return [best, bd];
  }
  // Tìm quanh vị trí của frame trước; khi phát lại sang vị trí xa, tìm lại toàn bộ đường.
  function nearestS(x, y) {
    const n = road.x.length;
    let r = sHint >= 0 ? scan(x, y, Math.max(0, sHint - 40), Math.min(n - 1, sHint + 60)) : null;
    if (!r || r[1] > 15 * 15) r = scan(x, y, 0, n - 1);
    sHint = r[0];
    return r[0];
  }

  function strip(o1, o2, s0, s1, step) {
    const A = [], B = [];
    s0 = Math.max(0, s0); s1 = Math.min(road.len, s1);
    for (let s = s0; s <= s1 + 1e-6; s += step) {
      const a = toEgo(...roadPt(s, o1)), b = toEgo(...roadPt(s, o2));
      A.push(Q(a[0], a[1])); B.push(Q(b[0], b[1]));
    }
    return [A, B];
  }
  function polyPath(A, B) {
    if (A.length < 2) return false;
    ctx.moveTo(A[0][0], A[0][1]);
    for (let i = 1; i < A.length; i++) ctx.lineTo(A[i][0], A[i][1]);
    for (let i = B.length - 1; i >= 0; i--) ctx.lineTo(B[i][0], B[i][1]);
    ctx.closePath();
    return true;
  }

  function extents() {
    let lo = Infinity, hi = -Infinity;
    for (const l of road.lines) if (l) { lo = Math.min(lo, l.o); hi = Math.max(hi, l.o); }
    for (const e of road.edges) if (e) { lo = Math.min(lo, e.o); hi = Math.max(hi, e.o); }
    if (!isFinite(lo)) { lo = -road.w / 2; hi = road.w / 2; }
    if (!road.lines[0] && !road.edges[0]) hi += road.w;
    if (!road.lines[3] && !road.edges[1]) lo -= road.w;
    return [lo - 0.5, hi + 0.5];
  }
  function viewLine(s) {
    const [lo, hi] = extents();
    const halfWidth = (hi - lo) / 2;
    return [Q(...toEgo(...roadPt(s, hi + halfWidth))), Q(...toEgo(...roadPt(s, lo - halfWidth)))];
  }
  const isDash = (t) => /DASH/i.test(t || '');
  const isDouble = (t) => /DOUBLE/i.test(t || '');
  // Vạch thật và vạch lane model dùng chung pha nét đứt tính theo s.
  const DASH_PERIOD = 12, DASH_ON = 4;

  function asphalt(sA, sB) {
    if (!road.ext) { const [lo, hi] = extents(); return strip(lo, hi, sA, sB, 2); }
    const A = [], B = [];
    for (let s = Math.max(0, sA); s <= Math.min(road.len, sB) + 1e-6; s += 2) {
      const i = Math.min(road.ext.lo.length - 1, Math.floor(s));
      const a = toEgo(...roadPt(s, road.ext.lo[i] - 0.5)), b = toEgo(...roadPt(s, road.ext.hi[i] + 0.5));
      A.push(Q(a[0], a[1])); B.push(Q(b[0], b[1]));
    }
    return [A, B];
  }

  function drawEdge(e, sA, sB) {
    ctx.beginPath();
    let first = true;
    for (let s = Math.max(0, sA); s <= Math.min(road.len, sB); s += 2) {
      const q = toEgo(...roadPt(s, e.o)), p = Q(q[0], q[1]);
      (first ? ctx.moveTo : ctx.lineTo).call(ctx, p[0], p[1]);
      first = false;
    }
    ctx.strokeStyle = C.edge;
    if (/CURB|BARRIER|GUARD|WALL/i.test(e.t)) { ctx.lineWidth = 3.4; ctx.globalAlpha = 0.95; ctx.setLineDash([]); }
    else { ctx.lineWidth = 2.2; ctx.globalAlpha = 0.8; ctx.setLineDash([1, 6]); }
    ctx.stroke();
    ctx.setLineDash([]); ctx.globalAlpha = 1;
  }

  function paintStrips(ln, lost, sA, sB) {
    const dash = isDash(ln.t) || lost, dbl = isDouble(ln.t) && !lost;
    const half = lost ? 0.04 : dbl ? 0.05 : PAINT_HALF;
    const offs = dbl ? [ln.o - 0.14, ln.o + 0.14] : [ln.o];
    ctx.beginPath();
    let any = false;
    for (const o of offs) {
      if (dash) {
        const on = lost ? 1.2 : DASH_ON;
        for (let s = Math.floor(sA / DASH_PERIOD) * DASH_PERIOD; s < sB; s += DASH_PERIOD) {
          const a = Math.max(s, sA), b = Math.min(s + on, sB);
          if (b - a < 0.2) continue;
          const [pl, pr] = strip(o - half, o + half, a, b, 1);
          any = polyPath(pl, pr) || any;
        }
      } else {
        const [pl, pr] = strip(o - half, o + half, sA, sB, 1);
        any = polyPath(pl, pr) || any;
      }
    }
    if (any) { ctx.fillStyle = C.paint; ctx.globalAlpha = lost ? 0.6 : 1; ctx.fill(); ctx.globalAlpha = 1; }
  }

  function footS(wx, wy, hint) {
    const n = road.x.length;
    let r = null;
    if (hint != null) {
      const lo = Math.max(0, Math.round(hint) - 8), hi = Math.min(n - 1, Math.round(hint) + 8);
      r = scan(wx, wy, lo, hi);
      if ((r[0] === lo && lo > 0) || (r[0] === hi && hi < n - 1)) r = null;
    }
    if (r === null) r = scan(wx, wy, 0, n - 1);
    const i = r[0], j = Math.min(i + 1, n - 1);
    const dx = road.x[j] - road.x[i], dy = road.y[j] - road.y[i], L = dx * dx + dy * dy;
    const u = L > 0 ? PP.clamp(((wx - road.x[i]) * dx + (wy - road.y[i]) * dy) / L, -1, 1) : 0;
    return i + u;
  }

  function strokeDashed(E, hintS, dash, onLen) {
    ctx.beginPath();
    let prevS = null, prev = null, open = false, hint = null;
    for (const e of E) {
      const wx = ego.x + e[0] * ego.c - e[1] * ego.s, wy = ego.y + e[0] * ego.s + e[1] * ego.c;
      const s = dash ? footS(wx, wy, hint) : 0;
      hint = s;
      const p = Q(e[0], e[1]);
      if (prev) {
        const on = !dash || (((prevS + s) / 2) % DASH_PERIOD + DASH_PERIOD) % DASH_PERIOD < onLen;
        if (on) { if (!open) ctx.moveTo(prev[0], prev[1]); ctx.lineTo(p[0], p[1]); open = true; } else open = false;
      }
      prev = p; prevS = s;
    }
    ctx.stroke();
  }

  function paintPoly(ln, lost, sE) {
    const dash = isDash(ln.t) || lost;
    ctx.strokeStyle = C.paint; ctx.lineCap = 'butt'; ctx.lineJoin = 'round';
    ctx.lineWidth = lost ? 1 : Math.max(1.2, 0.15 * S);
    ctx.globalAlpha = lost ? 0.6 : 1;
    for (const seg of ln.segs) {
      const E = [];
      for (let j = 0; j < seg.length; j += 2) {
        const e = toEgo(seg[j], seg[j + 1]);
        if (e[0] > -45 && e[0] < 140) E.push(e);
      }
      if (E.length > 1) strokeDashed(E, sE, dash, lost ? 1.2 : DASH_ON);
    }
    ctx.globalAlpha = 1;
  }

  // Trạng thái đèn theo id tín hiệu ở khung k (khung đổi pha mới mang sg).
  function signalStates(d, k) {
    const out = {};
    const i = d.sgk ? d.sgk[k] : -1;
    if (i == null || i < 0) return out;
    for (const ctl of d.sg[i]) for (const [id, st] of ctl[2]) out[id] = /red/i.test(st) ? 'red' : /yellow|amber/i.test(st) ? 'yellow' : /green/i.test(st) ? 'green' : 'off';
    return out;
  }

  function ringPath(flat) {
    for (let i = 0; i < flat.length; i += 2) {
      const q = Q(...toEgo(flat[i], flat[i + 1]));
      if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]);
    }
    ctx.closePath();
  }
  function runPath(run, off) {
    const E = [];
    for (let i = 0; i < run.length; i += 2) E.push(toEgo(run[i], run[i + 1]));
    for (let i = 0; i < E.length; i++) {
      let p = E[i];
      if (off) {
        const a = E[Math.max(0, i - 1)], b = E[Math.min(E.length - 1, i + 1)];
        const tx = b[0] - a[0], ty = b[1] - a[1], n = Math.hypot(tx, ty) || 1;
        p = [p[0] - off * ty / n, p[1] + off * tx / n];
      }
      const q = Q(p[0], p[1]);
      if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]);
    }
  }

  // Giao lộ: mặt đường lái được (vòng gờ, trừ đảo giữa), rồi mọi vạch và gờ của cả bốn nhánh.
  function drawJunction(d, k) {
    const J = d.jn;
    if (J.surf) {
      ctx.beginPath();
      ringPath(J.surf);
      J.isl.forEach(ringPath);
      ctx.fillStyle = C.road; ctx.fill('evenodd');
    }
    const states = signalStates(d, k), legState = {};
    for (const hd of J._heads) if (states[hd.id]) legState[hd.leg] = states[hd.id];
    ctx.lineCap = 'butt'; ctx.lineJoin = 'round';
    J.p.forEach((p, n) => {
      const b = J._b[n];
      if (Math.hypot(b[0] - ego.x, b[1] - ego.y) - b[2] > 150) return;
      const klass = J.cls[p[1]], lt = J.lt[p[2]], w = p[3];
      ctx.strokeStyle = C.paint; ctx.globalAlpha = 1; ctx.setLineDash([]);
      if (klass === 'curb' || klass === 'curb_return') { ctx.strokeStyle = C.edge; ctx.lineWidth = 3.4; ctx.globalAlpha = 0.95; }
      else if (klass === 'crosswalk_bar') { ctx.lineWidth = Math.max(2, w * S); ctx.globalAlpha = 0.85; }
      else if (klass === 'stop_line') { ctx.lineWidth = Math.max(2.5, w * S); if (legState[p[0]]) ctx.strokeStyle = SIGNAL_COLOR[legState[p[0]]]; }
      else ctx.lineWidth = Math.max(1.2, w * S);
      const offs = klass === 'centre_line' && lt === 'DOUBLE' ? [-0.14, 0.14] : [0];
      ctx.beginPath();
      for (const run of p[4]) for (const off of offs) runPath(run, off);
      ctx.stroke();
    });
    ctx.globalAlpha = 1;
    for (const hd of J._heads) {
      const q = Q(...toEgo(hd.x, hd.y));
      ctx.fillStyle = SIGNAL_COLOR[states[hd.id] || 'off'];
      ctx.strokeStyle = '#0e1116'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(q[0], q[1], 5, 0, 6.2832); ctx.fill(); ctx.stroke();
    }
  }

  // Phát hiện thô của camera, tọa độ thế giới. Nhãn thật chỉ để tô màu và chọn kiểu điểm.
  function drawRaw(d, k) {
    const J = d.jn, ri = d.rawk ? d.rawk[k] : -1;
    if (!J || !PP.layers.raw || ri == null || ri < 0) return;
    const perp = new Set(['left', 'right']);
    ctx.lineJoin = 'round';
    for (const det of d.raw[ri][1]) {
      const [leg, , , flags, slot, used, pts] = det;
      const bad = (flags & 3) !== 0, col = bad ? C.rawBad : perp.has(J.legs[leg]) ? C.rawP : C.rawA;
      const fit = slot === 1 || slot === 2;
      const Qs = [];
      for (let i = 0; i < pts.length; i += 2) Qs.push(Q(...toEgo(pts[i], pts[i + 1])));
      ctx.strokeStyle = col; ctx.fillStyle = col; ctx.globalAlpha = slot >= 0 ? 0.5 : 0.3; ctx.lineWidth = 1;
      ctx.beginPath(); Qs.forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]))); ctx.stroke();
      Qs.forEach((q, j) => {
        const u = (used >> j) & 1;
        ctx.globalAlpha = slot >= 0 ? 1 : 0.6;
        ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 1.6;
        if (flags & 1) {            // nhận nhầm: dấu x
          ctx.beginPath(); ctx.moveTo(q[0] - 3, q[1] - 3); ctx.lineTo(q[0] + 3, q[1] + 3); ctx.moveTo(q[0] + 3, q[1] - 3); ctx.lineTo(q[0] - 3, q[1] + 3); ctx.stroke();
        } else if (flags & 2) {     // biên cong: hình thoi rỗng
          ctx.beginPath(); ctx.moveTo(q[0], q[1] - 3.6); ctx.lineTo(q[0] + 3.6, q[1]); ctx.lineTo(q[0], q[1] + 3.6); ctx.lineTo(q[0] - 3.6, q[1]); ctx.closePath(); ctx.stroke();
        } else {
          ctx.beginPath(); ctx.arc(q[0], q[1], 2, 0, 6.2832); ctx.fill();
        }
        if (u) {                    // điểm thực sự vào phép fit: vòng trắng cho L1 và R1, vòng xám cho slot khác
          ctx.globalAlpha = 1; ctx.lineWidth = fit ? 1.8 : 1;
          ctx.strokeStyle = fit ? '#ffffff' : C.text2;
          ctx.beginPath(); ctx.arc(q[0], q[1], fit ? 5 : 4, 0, 6.2832); ctx.stroke();
        }
      });
    }
    ctx.globalAlpha = 1;
  }

  function drawRoad(d, k, sE) {
    const sA = sE - 40, sB = sE + 130;
    const jn = !!d.jn;   // Ca có giao lộ: vạch thật lấy từ hình học giao lộ thay cho vạch của chuỗi ego.
    if (jn) drawJunction(d, k);
    else {
      ctx.beginPath();
      const [A, B] = asphalt(sA, sB);
      if (polyPath(A, B)) { ctx.fillStyle = C.road; ctx.fill(); }
    }

    const view = dragView != null ? dragView : (d.view[k] != null ? d.view[k] : 80);
    const nf = d.faults.length, lostNow = new Set();
    for (let i = 0; i < nf; i++) {
      const f = d.faults[i];
      if (f.lost && d.fa[k * nf + i]) f.lost.forEach((j) => lostNow.add(j));
    }

    if (!jn) for (const e of road.edges) if (e) drawEdge(e, sA, sB);

    ctx.beginPath();
    for (let s = Math.max(0, sA); s <= Math.min(road.len, sB); s += 2) {
      const e = toEgo(...roadPt(s, 0)), p = Q(e[0], e[1]);
      (s === Math.max(0, sA) ? ctx.moveTo : ctx.lineTo).call(ctx, p[0], p[1]);
    }
    ctx.strokeStyle = C.text2; ctx.globalAlpha = 0.45; ctx.lineWidth = 1; ctx.setLineDash([1, 7]); ctx.stroke();
    ctx.setLineDash([]); ctx.globalAlpha = 1;

    road.lines.forEach((ln, i) => {
      if (!ln || jn) return;
      const slot = ln.i ?? i;
      const lost = lostNow.has(slot);
      if (ln.segs) paintPoly(ln, lost, sE); else paintStrips(ln, lost, sA, sB);
      if (lost) {
        const m = toEgo(...roadPt(sE + 33, ln.o));
        const p = Q(m[0], m[1]);
        ctx.font = '600 11px ui-sans-serif, system-ui, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillStyle = C.lm;
        ctx.globalAlpha = 0.95;
        ctx.fillText((document.documentElement.lang === 'en' ? 'lane model lost marking ' : 'lane model mất vạch ') + ['L2', 'L1', 'R1', 'R2'][slot], p[0], p[1] + (slot < 2 ? -13 : 22));
        ctx.globalAlpha = 1;
      }
    });

    // Đường giới hạn theo pháp tuyến của tim đường tại khoảng nhìn.
    const viewS = sE + view;
    if (viewS >= 0 && viewS <= road.len) {
      const [left, right] = viewLine(viewS);
      ctx.strokeStyle = C.text2;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([3, 4]);
      ctx.beginPath(); ctx.moveTo(...left); ctx.lineTo(...right); ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  // Tọa độ thế giới của lane model dựa trên pose lúc chụp. Vạch PREDICTED vẽ mờ hơn.
  function drawLaneModel(d, k, sE) {
    const li = d.lmk[k];
    if (li < 0) return;
    ctx.strokeStyle = C.lm; ctx.lineJoin = 'round'; ctx.lineCap = 'butt';
    for (const ln of d.lm[li].ls) {
      // Nội suy điểm từ lưới 4 m xuống 0,5 m để pha nét đứt khớp với vạch thật.
      const W0 = [];
      const pts = ln.pts;
      for (let j = 0; j + 3 < pts.length; j += 2) {
        const m = Math.max(1, Math.round(Math.hypot(pts[j + 2] - pts[j], pts[j + 3] - pts[j + 1]) / 0.5));
        for (let q = 0; q < m; q++) W0.push([pts[j] + (pts[j + 2] - pts[j]) * q / m, pts[j + 1] + (pts[j + 3] - pts[j + 1]) * q / m]);
      }
      W0.push([pts[pts.length - 2], pts[pts.length - 1]]);
      const E = W0.map((p) => toEgo(p[0], p[1]));
      ctx.globalAlpha = ln.p ? 0.5 : 0.95;
      ctx.lineWidth = ln.t === 'E' ? 3 : ln.t === 'G' ? 2.2 : 1.7;
      if (ln.t === 'D') {
        strokeDashed(E, sE, true, DASH_ON);
      } else if (ln.t === 'B') {
        for (const sg of [-1, 1]) {
          const F = E.map((e, i) => {
            const a = E[Math.max(0, i - 1)], b = E[Math.min(E.length - 1, i + 1)];
            const tx = b[0] - a[0], ty = b[1] - a[1], n = Math.hypot(tx, ty) || 1;
            return [e[0] - sg * 0.17 * ty / n, e[1] + sg * 0.17 * tx / n];
          });
          strokeDashed(F, sE, false, 0);
        }
      } else {
        if (ln.t === 'U') ctx.setLineDash([1, 4]);
        else if (ln.t === 'G') ctx.setLineDash([1, 6]);
        strokeDashed(E, sE, false, 0);
        ctx.setLineDash([]);
      }
    }
    ctx.globalAlpha = 1;
  }

  function drawAlgPath(d, k, stream, color, showSecText, lineWidth = 2.5, dotRadius = 3.5, activeAlpha = 1) {
    const alt = stream.alt && stream.alt[k];
    const ex = stream.ego.x[k], ey = stream.ego.y[k], eyaw = stream.ego.yaw[k];
    const c = Math.cos(eyaw), s = Math.sin(eyaw);
    if (alt) {
      ctx.globalAlpha = 0.42;
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([5, 5]);
      ctx.beginPath();
      for (let i = 0; i < 31; i++) {
        const px = alt[2 * i] / 100, py = alt[2 * i + 1] / 100;
        const e = toEgo(ex + px * c - py * s, ey + px * s + py * c), p = Q(e[0], e[1]);
        if (i) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]);
      }
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;
    }
    if (!stream.tv[k]) return;
    const fn = stream.fn[k];
    const base = k * 62;
    const pts = [];
    for (let i = 0; i < 31; i++) {
      const px = stream.traj[base + 2 * i] / 100, py = stream.traj[base + 2 * i + 1] / 100;
      pts.push(toEgo(ex + px * c - py * s, ey + px * s + py * c));
    }
    const merge = stream.merge?.[k];
    if (merge) drawMergeFootprint(d, merge, pts, color);
    const M = pts.map((p) => Q(p[0], p[1]));
    ctx.globalAlpha = fn === 0 ? Math.min(0.55, activeAlpha) : activeAlpha;
    ctx.strokeStyle = color;
    ctx.lineWidth = lineWidth;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    M.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.font = '600 11px ui-sans-serif, system-ui, sans-serif';
    ctx.textAlign = 'center';
    for (const sec of [1, 2, 3]) {
      const p = M[sec * 10];
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(p[0], p[1], dotRadius, 0, 6.2832); ctx.fill();
      ctx.strokeStyle = '#0e1116'; ctx.lineWidth = 1.25; ctx.stroke();
      if (showSecText) {
        ctx.fillStyle = C.text;
        ctx.globalAlpha = 0.92;
        ctx.fillText(sec + ' s', p[0], p[1] - 11);
        ctx.globalAlpha = 1;
      }
    }
  }

  function drawPath(d, k) {
    if (!d.qp) {
      const fnColor = C.fn[d.fn[k]] || C.fn[0];
      drawAlgPath(d, k, d, fnColor, true, 2.5, 3.5, 1);
      return;
    }
    const dual = Boolean(PP.sceneState.show.quintic && PP.sceneState.show.qp);
    if (PP.sceneState.show.quintic) {
      drawAlgPath(d, k, d, C.algQ, true, dual ? 5.0 : 2.5, dual ? 4.6 : 3.5, dual ? 0.9 : 1);
    }
    if (PP.sceneState.show.qp) {
      drawAlgPath(d, k, d.qp, C.algQp, !PP.sceneState.show.quintic, dual ? 2.2 : 2.5, dual ? 2.8 : 3.5, dual ? 0.98 : 1);
    }
  }

  function drawMergeFootprint(d, merge, points, color) {
    const length = d.veh.wb + CAR_FRONT + CAR_REAR;
    const offset = (d.veh.wb + CAR_FRONT - CAR_REAR) / 2;
    ctx.globalAlpha = 0.17;
    const boxes = points.map(([x, y], i) => {
      const yaw = merge.yaw[i];
      return rectPath(x + offset * Math.cos(yaw), y + offset * Math.sin(yaw), yaw, length, d.veh.w);
    });
    fillPoly(boxes[0], color);
    for (let i = 1; i < boxes.length; i++) {
      const before = boxes[i - 1], after = boxes[i];
      fillPoly([before[0], before[1], after[2], after[3]], color);
    }
    ctx.globalAlpha = 1;
    if (!merge.stop) return;
    const [x, y] = Q(...toEgo(...merge.stop));
    ctx.strokeStyle = C.text;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.fillStyle = C.text;
    ctx.font = '11px ui-sans-serif, system-ui, sans-serif';
    ctx.fillText('Điểm dừng', x + 8, y + 14);
  }

  function rectPath(cx, cy, yaw, L, Wd) {
    const c = Math.cos(yaw), s = Math.sin(yaw), hl = L / 2, hw = Wd / 2;
    return [[-hl, -hw], [hl, -hw], [hl, hw], [-hl, hw]].map(([lx, ly]) => Q(cx + lx * c - ly * s, cy + lx * s + ly * c));
  }
  function fillPoly(p, fill, stroke) {
    ctx.beginPath();
    p.forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])));
    ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 1; ctx.stroke(); }
  }

  function drawVehicleBody(d, stream, k, fill, stroke, lineWidth, insetL = 0, insetW = 0) {
    const wb = d.veh.wb, L = Math.max(1.2, wb + CAR_FRONT + CAR_REAR - insetL), Wd = Math.max(0.8, d.veh.w * 0.93 - insetW);
    const cx = (wb + CAR_FRONT - CAR_REAR) / 2;
    const ang = stream.whl[k];
    const pos = toEgo(stream.ego.x[k], stream.ego.y[k]);
    const dyaw = stream.ego.yaw[k] - ego.yaw;
    const cd = Math.cos(dyaw), sd = Math.sin(dyaw);
    const localToEgo = (lx, ly) => [pos[0] + lx * cd - ly * sd, pos[1] + lx * sd + ly * cd];
    if (!insetL && !insetW) {
      for (const [ax, wyaw] of [[0, 0], [wb, ang]]) {
        for (const sg of [-1, 1]) {
          const [wx, wy] = localToEgo(ax, sg * (Wd / 2 - 0.05));
          fillPoly(rectPath(wx, wy, dyaw + wyaw, 0.7, 0.26), 'rgba(11,13,17,.55)');
        }
      }
    }
    const [bcx, bcy] = localToEgo(cx, 0);
    ctx.beginPath();
    rectPath(bcx, bcy, dyaw, L, Wd).forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])));
    ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
    ctx.strokeStyle = stroke; ctx.lineWidth = lineWidth; ctx.stroke();
    if (!insetL && !insetW) {
      const [fcx, fcy] = localToEgo(wb - 0.35, 0);
      fillPoly(rectPath(fcx, fcy, dyaw, 1.1, Wd * 0.82), 'rgba(14,17,22,.32)');
      const [rcx, rcy] = localToEgo(-CAR_REAR + 0.35, 0);
      fillPoly(rectPath(rcx, rcy, dyaw, 0.5, Wd * 0.78), 'rgba(14,17,22,.32)');
      const o = Q(pos[0], pos[1]);
      ctx.fillStyle = '#0e1116';
      ctx.beginPath(); ctx.arc(o[0], o[1], 2.2, 0, 6.2832); ctx.fill();
    }
  }

  function drawEgo(d, k) {
    if (!d.qp) {
      drawVehicleBody(d, d, k, 'rgba(255,255,255,.15)', '#d0d5e0', 1.5, 0, 0);
      return;
    }
    const dual = Boolean(PP.sceneState.show.quintic && PP.sceneState.show.qp);
    const sameSpot = dual && Math.hypot(d.ego.x[k] - d.qp.ego.x[k], d.ego.y[k] - d.qp.ego.y[k]) < 1.2;
    if (PP.sceneState.show.quintic) {
      drawVehicleBody(d, d, k, C.carQFill, C.carQStroke, dual ? 2.0 : 1.6, 0, 0);
    }
    if (PP.sceneState.show.qp) {
      drawVehicleBody(d, d.qp, k, C.carQpFill, C.carQpStroke, dual ? 1.8 : 1.6, sameSpot ? 0.28 : 0, sameSpot ? 0.20 : 0);
    }
  }

  // Ca có giao lộ: người đi bộ (tròn), xe hai bánh (vàng), xe tải, ô tô; vạch nhỏ chỉ hướng đầu xe.
  function drawActor(e, yaw, len, wid, kind) {
    const walker = kind === 'OTHER' && Math.max(len, wid) < 1.2;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    if (walker) {
      const q = Q(e[0], e[1]), r = Math.max(3, 0.35 * S);
      ctx.fillStyle = '#e8c872'; ctx.strokeStyle = 'rgba(0,0,0,.45)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(q[0], q[1], r, 0, 6.2832); ctx.fill(); ctx.stroke();
    } else {
      fillPoly(rectPath(e[0] + 0.12, e[1] - 0.12, yaw, len + 0.3, wid + 0.2), 'rgba(0,0,0,.35)');
      const fill = kind === 'MOTORCYCLE' ? '#d9a441' : kind === 'TRUCK' || len > 8 ? '#6b7485' : '#8a93a3';
      fillPoly(rectPath(e[0], e[1], yaw, len, wid), fill, 'rgba(0,0,0,.3)');
    }
    const hl = walker ? 0.5 : len / 2;
    const a = Q(e[0], e[1]), b = Q(e[0] + hl * c, e[1] + hl * s);
    ctx.strokeStyle = '#0e1116'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
  }

  function drawTraffic(d, k) {
    const nobj = d.tr.dims.length;
    for (let i = 0; i < nobj; i++) {
      const o = (k * nobj + i) * 3;
      const e = toEgo(d.tr.pos[o], d.tr.pos[o + 1]);
      const yaw = d.tr.pos[o + 2] - Math.atan2(ego.s, ego.c);
      const [len, wid] = d.tr.dims[i];
      if (d.tr.kinds) { drawActor(e, yaw, len, wid, d.tr.kinds[i]); continue; }
      fillPoly(rectPath(e[0] + 0.12, e[1] - 0.12, yaw, len + 0.3, wid + 0.2), 'rgba(0,0,0,.35)');
      fillPoly(rectPath(e[0], e[1], yaw, len, wid), len > 8 ? '#6b7485' : '#8a93a3', 'rgba(0,0,0,.3)');
    }
  }

  function drawRain() {
    const t = performance.now() / 1000;
    ctx.strokeStyle = 'rgba(205,214,230,.20)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (const r of rain) {
      const y = ((r.y + t * r.v * 0.9) % 1.15) * H - 20;
      const x = ((r.x - t * 0.05 * r.v) % 1.05) * W;
      ctx.moveTo(x, y); ctx.lineTo(x - 3, y + r.l);
    }
    ctx.stroke();
  }

  function drawScale() {
    const x0 = W * 0.5 - 10 * S, y = H - 22;
    ctx.strokeStyle = C.text2; ctx.lineWidth = 1.5; ctx.lineCap = 'butt';
    ctx.beginPath();
    ctx.moveTo(x0, y - 4); ctx.lineTo(x0, y); ctx.lineTo(x0 + 20 * S, y); ctx.lineTo(x0 + 20 * S, y - 4);
    ctx.stroke();
    ctx.fillStyle = C.text2;
    ctx.font = '11px ui-sans-serif, system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('20 m', x0 + 10 * S, y - 7);
  }

  function drawMini(d, k) {
    const w = mm.width / dpr, h = mm.height / dpr;
    mctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    mctx.clearRect(0, 0, w, h);
    const b = d._mm, pad = 12;
    const sc = Math.min((w - 2 * pad) / Math.max(1, b.x1 - b.x0), (h - 2 * pad) / Math.max(1, b.y1 - b.y0));
    const ox = (w - (b.x1 - b.x0) * sc) / 2, oy = (h + (b.y1 - b.y0) * sc) / 2;
    const X = (x) => ox + (x - b.x0) * sc, Y = (y) => oy - (y - b.y0) * sc;
    mctx.lineCap = 'round'; mctx.lineJoin = 'round';
    if (d.jn && d.jn.surf) {   // Hình dạng cả bốn nhánh giao lộ.
      mctx.beginPath();
      for (const ring of [d.jn.surf, ...d.jn.isl]) {
        for (let i = 0; i < ring.length; i += 2) (i ? mctx.lineTo : mctx.moveTo).call(mctx, X(ring[i]), Y(ring[i + 1]));
        mctx.closePath();
      }
      mctx.fillStyle = 'rgba(255,255,255,.12)'; mctx.fill('evenodd');
    }
    mctx.strokeStyle = 'rgba(255,255,255,.28)'; mctx.lineWidth = 3;
    mctx.beginPath();
    for (let i = 0; i < road.x.length; i += 2) (i ? mctx.lineTo : mctx.moveTo).call(mctx, X(road.x[i]), Y(road.y[i]));
    mctx.stroke();
    const drawMiniStream = (stream, color, showTrail) => {
      if (showTrail) {
        mctx.strokeStyle = color; mctx.globalAlpha = 0.55; mctx.lineWidth = 1.5;
        mctx.beginPath();
        for (let i = 0; i <= k; i += 6) (i ? mctx.lineTo : mctx.moveTo).call(mctx, X(stream.ego.x[i]), Y(stream.ego.y[i]));
        mctx.stroke(); mctx.globalAlpha = 1;
      }
      if (stream.tv[k]) {
        const c = Math.cos(stream.ego.yaw[k]), s = Math.sin(stream.ego.yaw[k]), base = k * 62;
        mctx.strokeStyle = color; mctx.lineWidth = 2.4;
        mctx.beginPath();
        for (let i = 0; i < 31; i += 2) {
          const px = stream.traj[base + 2 * i] / 100, py = stream.traj[base + 2 * i + 1] / 100;
          (i ? mctx.lineTo : mctx.moveTo).call(mctx, X(stream.ego.x[k] + px * c - py * s), Y(stream.ego.y[k] + px * s + py * c));
        }
        mctx.stroke();
      }
      mctx.fillStyle = color; mctx.strokeStyle = '#0e1116'; mctx.lineWidth = 2;
      mctx.beginPath(); mctx.arc(X(stream.ego.x[k]), Y(stream.ego.y[k]), 3.8, 0, 6.2832); mctx.stroke(); mctx.fill();
    };
    const nobj = d.tr.dims.length;
    mctx.fillStyle = 'rgba(255,255,255,.55)';
    for (let i = 0; i < nobj; i++) {
      const o = (k * nobj + i) * 3;
      mctx.fillRect(X(d.tr.pos[o]) - 2, Y(d.tr.pos[o + 1]) - 2, 4, 4);
    }
    if (d.qp) {
      if (PP.sceneState.show.qp) drawMiniStream(d.qp, C.algQp, true);
      if (PP.sceneState.show.quintic) drawMiniStream(d, C.algQ, true);
    } else {
      drawMiniStream(d, C.fn[d.fn[k]] || C.fn[0], true);
    }
  }

  function render(d, k) {
    if (!d || !W || k < 0 || k >= d.n) return;
    cur = d; curK = k;
    if (d.qp) {
      const yq = d.ego.yaw[k], yqp = d.qp.ego.yaw[k];
      const myaw = Math.atan2(Math.sin(yq) + Math.sin(yqp), Math.cos(yq) + Math.cos(yqp));
      ego = {
        x: (d.ego.x[k] + d.qp.ego.x[k]) * 0.5,
        y: (d.ego.y[k] + d.qp.ego.y[k]) * 0.5,
        c: Math.cos(myaw),
        s: Math.sin(myaw),
        yaw: myaw,
      };
    } else {
      const yaw = d.ego.yaw[k];
      ego = { x: d.ego.x[k], y: d.ego.y[k], c: Math.cos(yaw), s: Math.sin(yaw), yaw };
    }
    const sE = nearestS(ego.x, ego.y);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = C.ground;
    ctx.fillRect(0, 0, W, H);
    drawRoad(d, k, sE);
    drawLaneModel(d, k, sE);
    drawRaw(d, k);
    drawTraffic(d, k);
    drawPath(d, k);
    drawEgo(d, k);
    if (d.env && d.env.rain && !PP.reduceMotion) drawRain();
    drawScale();
    drawMini(d, k);
  }

  function nearestViewPoint(x, y) {
    const sE = nearestS(ego.x, ego.y);
    let best = null, distance = Infinity;
    for (let v = 5; v <= 120 && sE + v <= road.len; v++) {
      const p = Q(...toEgo(...roadPt(sE + v, 0)));
      const dist = Math.hypot(p[0] - x, p[1] - y);
      if (dist < distance) { distance = dist; best = v; }
    }
    return best;
  }
  function point(e) { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
  cv.addEventListener('pointerdown', (e) => {
    if (!cur || curK < 0 || !PP.scene.canAdjustView || !PP.scene.canAdjustView()) return;
    const [x, y] = point(e), sE = nearestS(ego.x, ego.y);
    const view = cur.view[curK];
    if (view == null || sE + view > road.len) return;
    const [a, b] = viewLine(sE + view);
    const dx = b[0] - a[0], dy = b[1] - a[1], len = dx * dx + dy * dy;
    const t = len ? PP.clamp(((x-a[0])*dx + (y-a[1])*dy) / len, 0, 1) : 0;
    if (Math.hypot(x - a[0] - t*dx, y - a[1] - t*dy) > 14) return;
    dragView = view; cv.setPointerCapture(e.pointerId); e.preventDefault();
  });
  cv.addEventListener('pointermove', (e) => {
    if (dragView == null) return;
    const value = nearestViewPoint(...point(e));
    if (value != null) { dragView = value; render(cur, curK); }
  });
  function finishDrag(e, cancelled) {
    if (dragView == null) return;
    const value = dragView; dragView = null;
    if (!cancelled && PP.scene.onAdjustView) PP.scene.onAdjustView(value);
    render(cur, curK);
  }
  cv.addEventListener('pointerup', (e) => finishDrag(e, false));
  cv.addEventListener('pointercancel', (e) => finishDrag(e, true));
  PP.layers = { raw: false };
  PP.sceneState = { show: { quintic: true, qp: true } };
  PP.scene = { setCase, render, clear, resize, readColors, signalStates };
  PP.reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  readColors();
  window.addEventListener('resize', resize);
})();
