(() => {
  'use strict';
  const PP = window.PP;
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.getElementById('chart');
  const plot = document.getElementById('plot');
  const tip = document.getElementById('tip');
  const legend = document.getElementById('legend');
  const tablebox = document.getElementById('tablebox');

  const GUT_L = 160, GUT_R = 44, GAP = 14;
  const mk = (n, a, p) => {
    const e = document.createElementNS(NS, n);
    for (const k in a || {}) e.setAttribute(k, a[k]);
    if (p) p.appendChild(e);
    return e;
  };

  let d = null, G = null, H = null, R = null;
  let mode = 'chart', curK = -1, dragging = false, tableRows = 0, legendKey = '';
  const dom = { vals: {}, valsQp: {}, dots: [], dotsQp: [], cur: null, hov: null };

  function niceTicks(lo, hi, want) {
    const span = hi - lo;
    if (!(span > 0)) return [lo];
    const raw = span / want, mag = Math.pow(10, Math.floor(Math.log10(raw))), nm = raw / mag;
    const step = (nm < 1.5 ? 1 : nm < 3 ? 2 : nm < 7 ? 5 : 10) * mag;
    const out = [];
    for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(9));
    return out;
  }

  function panelsOf() {
    const sr = d.veh.sr || 15;
    const free = ((d.road.w - d.veh.w) / 2) * 100;
    const lim = d.lim_ay || d.lim_ay_qp;
    const ayRefs = [];
    if (lim) {
      ayRefs.push({ y: lim[0], t: 'R79 liên tục', below: true }, { y: lim[1] });
      if (R.ay[0] < -lim[0]) ayRefs.push({ y: -lim[0] }, { y: -lim[1] });
    }
    return [
      { key: 'off', name: 'Lệch tâm làn · truth', unit: 'cm', sym: true, get: (s, k) => s.off[k] * 100, fmt: (x) => PP.fs(x, 0), refs: [{ y: free, t: 'mép làn' }, { y: -free }] },
      { key: 'ay', name: 'a_y xe, lọc R79 · truth', unit: 'm/s²', get: (s, k) => s.ayf[k], fmt: (x) => PP.f(x, 2), refs: ayRefs },
      { key: 'st', name: 'Góc vô lăng · truth', unit: '°', sym: true, get: (s, k) => s.whl[k] * sr * 180 / Math.PI, fmt: (x) => PP.fs(x, 1) },
    ];
  }
  function initRanges() {
    const free = ((d.road.w - d.veh.w) / 2) * 100;
    R = { off: [-free * 1.15, free * 1.15], ay: [-1, 1], st: [-6, 6] };
  }
  // Khi dữ liệu vượt dải, dựng lại khung để các điểm cũ dùng cùng thang mới.
  function grow(key, v, sym, zero, cap) {
    if (v == null || !isFinite(v)) return false;
    const r = R[key];
    let ch = false;
    if (v > r[1] && !(cap && r[1] >= cap)) { r[1] = Math.max(v * 1.2, r[1] * 1.6); if (cap) r[1] = Math.min(r[1], cap); ch = true; if (sym) r[0] = -r[1]; }
    if (!zero && v < r[0]) { r[0] = Math.min(v * 1.2, r[0] * 1.6); ch = true; if (sym) r[1] = -r[0]; }
    return ch;
  }

  function makeBandState() {
    return { curFn: -1, band: null, bandX0: 0, bandLabel: null };
  }

  function build() {
    if (!d || !R) return;
    const w = plot.clientWidth, h = plot.clientHeight;
    if (w < 50 || h < 50) return;
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.textContent = '';
    dom.vals = {}; dom.valsQp = {}; dom.dots = []; dom.dotsQp = [];

    const hasQp = Boolean(d.qp);
    let P = panelsOf();
    for (let k = 0; k < d.n; k++) {
      P.forEach((p) => {
        grow(p.key, p.get(d, k), p.sym, p.zero, p.cap);
        if (hasQp && k < d.qp.off.length) grow(p.key, p.get(d.qp, k), p.sym, p.zero, p.cap);
      });
    }
    const ayLim = d.lim_ay || d.lim_ay_qp;
    if (ayLim) grow('ay', ayLim[1] + 0.3, false);
    P = panelsOf();
    P.forEach((p) => { p.lo = R[p.key][0]; p.hi = R[p.key][1]; });

    const nF = Math.min(3, d.faults.length);
    const rowsTop = nF ? nF * 15 + 3 : 0, bandH = hasQp ? 26 : 16, axisH = 18;
    const headH = rowsTop + bandH + 8;
    const avail = h - headH - axisH - GAP * (P.length - 1);
    const ph = Math.max(28, avail / P.length);
    const x0 = GUT_L, x1 = w - GUT_R, T = d.dur;
    const X = (t) => x0 + (t / T) * (x1 - x0);
    G = { w, h, x0, x1, X, T, P, ph, headH, nF, by: rowsTop, bandH, bottom: headH + P.length * ph + (P.length - 1) * GAP, hasQp };
    H = { q: makeBandState(), qp: makeBandState(), fe: [] };
    d.faults.forEach((f) => { f.t0 = null; f.t1 = null; });

    H.gWash = mk('g', {}, svg);
    H.gF = mk('g', {}, svg);
    H.gB = mk('g', {}, svg);
    if (nF) mk('text', { x: 0, y: 11 }, svg).textContent = 'Lỗi tiêm';
    mk('text', { x: 0, y: G.by + (hasQp ? 16 : 12) }, svg).textContent = 'Chức năng';
    if (hasQp) {
      mk('text', { class: 'row-alg', x: x0 - 6, y: G.by + 9, style: 'fill:var(--alg-quintic)' }, H.gB).textContent = 'Q';
      mk('text', { class: 'row-alg', x: x0 - 6, y: G.by + 23, style: 'fill:var(--alg-qp)' }, H.gB).textContent = 'QP';
    }

    P.forEach((p, i) => {
      const yt = headH + i * (ph + GAP), yb = yt + ph;
      const Y = (v) => yb - ((v - p.lo) / (p.hi - p.lo)) * ph;
      p.Y = Y; p.yt = yt; p.yb = yb;
      p.qEl = null; p.qDd = ''; p.segFn = -1; p.prevPt = null;
      p.qpEl = null; p.qpDd = '';
      mk('rect', { class: 'panel-bg', x: x0, y: yt, width: Math.max(0, x1 - x0), height: ph, rx: 4 }, svg);
      mk('text', { class: 'p-name', x: 0, y: yt + 12 }, svg).textContent = p.name;
      if (hasQp) {
        dom.vals[p.key] = mk('text', { class: 'p-val-q', x: 0, y: yt + 26 }, svg);
        dom.valsQp[p.key] = mk('text', { class: 'p-val-qp', x: 0, y: yt + 40 }, svg);
      } else {
        dom.vals[p.key] = mk('text', { class: 'p-val', x: 0, y: yt + 28 }, svg);
      }
      const gridG = mk('g', {}, svg);
      niceTicks(p.lo, p.hi, ph < 60 ? 2 : 3).forEach((v) => {
        const yy = Math.round(Y(v)) + 0.5;
        mk('line', { class: Math.abs(v) < 1e-9 ? 'zero' : 'grid', x1: x0, x2: x1, y1: yy, y2: yy }, gridG);
        const labelY = Math.max(yt + 11, Math.min(yb - 1, yy + 3.5));
        mk('text', { class: 'tick-t', x: x1 + 6, y: labelY }, gridG).textContent = PP.f(v, Math.abs(v) < 10 && v % 1 ? 1 : 0);
      });
      mk('text', { x: x1 + 6, y: yt - 4, style: 'font-size:9.5px' }, svg).textContent = p.unit;
      (p.refs || []).forEach((r) => {
        if (r.y < p.lo || r.y > p.hi) return;
        const yy = Math.round(Y(r.y)) + 0.5;
        mk('line', { class: 'lim', x1: x0, x2: x1, y1: yy, y2: yy }, svg);
        if (r.t) mk('text', { class: 'lim-t', x: x0 + 4, y: r.below ? yy + 11 : yy - 3 }, svg).textContent = r.t;
      });
      p.gs = mk('g', {}, svg);
    });

    const ay = G.bottom + 13;
    const step = [1, 2, 5, 10].find((s) => T / s <= 11) || 10;
    for (let t = 0; t <= T + 1e-6; t += step) mk('text', { class: 'axis-t', x: X(t), y: ay }, svg).textContent = PP.f(t, 0) + ' s';

    dom.hov = mk('line', { class: 'hov', y1: 0, y2: G.bottom, x1: -9, x2: -9, style: 'display:none' }, svg);
    dom.cur = mk('line', { class: 'cur', y1: 0, y2: G.bottom, x1: x0, x2: x0, style: 'display:none' }, svg);
    P.forEach((p) => {
      dom.dots.push(mk('circle', { class: 'dot-m', r: hasQp ? 5.0 : 4.5, cx: x0, cy: p.yb, style: 'fill:var(--alg-quintic);display:none' }, svg));
      if (hasQp) dom.dotsQp.push(mk('circle', { class: 'dot-m', r: 3.0, cx: x0, cy: p.yb, style: 'fill:var(--alg-qp);display:none' }, svg));
    });

    legendOf();
    for (let k = 0; k < d.n; k++) addPoint(k);
    setCursor(curK);
  }

  function faultEl(i) {
    if (H.fe[i]) return H.fe[i];
    const f = d.faults[i], e = {};
    const whole = f.plan && f.plan[0] === 0 && f.plan[1] == null;
    if (!whole) e.wash = mk('rect', { class: 'wash', y: 0, height: G.bottom }, H.gWash);
    if (i < 3) {
      e.bar = mk('rect', { class: 'fbar', y: i * 15 + 0.5, height: 13, rx: 3 }, H.gF);
      mk('title', {}, e.bar).textContent = f.label;
    }
    H.fe[i] = e;
    return e;
  }
  function updFault(i) {
    const f = d.faults[i], e = faultEl(i);
    const xa = G.X(f.t0), wd = Math.max(2, G.X(Math.min(G.T, f.t1)) - xa);
    if (e.wash) { e.wash.setAttribute('x', xa); e.wash.setAttribute('width', wd); }
    if (e.bar) {
      e.bar.setAttribute('x', xa + 0.5); e.bar.setAttribute('width', Math.max(1, wd - 1));
      if (!e.text && wd > f.short.length * 5.8 + 14) {
        e.text = mk('text', { class: 'fbar-t', x: xa + 7, y: i * 15 + 10.5 }, H.gF);
        e.text.textContent = f.short;
      }
    }
  }

  function pushBand(st, fn, x, xe, bandY, bandH, showText, lccFill) {
    const newRun = fn !== st.curFn;
    if (newRun) {
      st.bandX0 = x;
      const fill = fn === 1 && lccFill ? lccFill : `var(${PP.FN_VAR[fn]})`;
      st.band = mk('rect', { x: x + 1, y: bandY, width: 1, height: bandH, rx: 2, style: `fill:${fill}` }, H.gB);
      st.bandLabel = null;
      st.curFn = fn;
    }
    const bw = Math.max(1, xe - st.bandX0 - 2);
    st.band.setAttribute('width', bw);
    if (showText && fn && !st.bandLabel && bw > (bandH <= 13 ? 32 : 40)) {
      st.bandLabel = mk('text', { class: bandH <= 13 ? 'seg-t-sm' : 'seg-t', x: st.bandX0 + (bandH <= 13 ? 6 : 8), y: bandY + bandH - (bandH <= 13 ? 3 : 4.5) }, H.gB);
      st.bandLabel.textContent = PP.FN[fn];
    }
  }

  function addPoint(k) {
    const t = d.t[k], x = G.X(t), xe = G.X(Math.min(G.T, t + d.dt));
    const hasQp = G.hasQp && k < d.qp.off.length;

    G.P.forEach((p) => {
      const v = p.get(d, k);
      if (v != null && isFinite(v)) {
        const y = p.Y(PP.clamp(v, p.lo, p.hi));
        if (G.hasQp) {
          if (!p.qEl) {
            p.qDd = 'M' + x.toFixed(1) + ' ' + y.toFixed(1);
            p.qEl = mk('path', { class: 'ser', style: 'stroke:var(--alg-quintic);stroke-width:3.4;opacity:0.9' }, p.gs);
          } else p.qDd += 'L' + x.toFixed(1) + ' ' + y.toFixed(1);
          p.qEl.setAttribute('d', p.qDd);
        } else {
          const fn = d.fn[k];
          if (fn !== p.segFn || !p.qEl) {
            p.qDd = (p.prevPt ? 'M' + p.prevPt[0].toFixed(1) + ' ' + p.prevPt[1].toFixed(1) + 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
            p.qEl = mk('path', { class: 'ser', style: `stroke:var(${PP.FN_VAR[fn]});stroke-width:2` }, p.gs);
            p.segFn = fn;
          } else {
            p.qDd += 'L' + x.toFixed(1) + ' ' + y.toFixed(1);
          }
          p.qEl.setAttribute('d', p.qDd);
          p.prevPt = [x, y];
        }
      }
      if (hasQp) {
        const vqp = p.get(d.qp, k);
        if (vqp != null && isFinite(vqp)) {
          const yqp = p.Y(PP.clamp(vqp, p.lo, p.hi));
          if (!p.qpEl) {
            p.qpDd = 'M' + x.toFixed(1) + ' ' + yqp.toFixed(1);
            p.qpEl = mk('path', { class: 'ser', style: 'stroke:var(--alg-qp);stroke-width:1.65;opacity:1' }, p.gs);
          } else p.qpDd += 'L' + x.toFixed(1) + ' ' + yqp.toFixed(1);
          p.qpEl.setAttribute('d', p.qpDd);
        }
      }
    });

    if (G.hasQp) {
      pushBand(H.q, d.fn[k], x, xe, G.by, 12, true, 'var(--alg-quintic)');
      if (hasQp) pushBand(H.qp, d.qp.fn[k], x, xe, G.by + 14, 12, true, 'var(--alg-qp)');
    } else {
      pushBand(H.q, d.fn[k], x, xe, G.by, G.bandH, true);
    }
    legendOf();

    const nf = d.faults.length;
    for (let i = 0; i < nf; i++) {
      if (!d.fa[k * nf + i]) continue;
      const f = d.faults[i];
      if (f.t0 == null) f.t0 = t;
      f.t1 = t + d.dt;
      updFault(i);
    }
  }

  function push(k) {
    if (!d || !G) return;
    const hasQp = Boolean(d.qp && k < d.qp.off.length);
    let changed = false;
    G.P.forEach((p) => {
      if (grow(p.key, p.get(d, k), p.sym, p.zero, p.cap)) changed = true;
      if (hasQp && grow(p.key, p.get(d.qp, k), p.sym, p.zero, p.cap)) changed = true;
    });
    if (mode !== 'chart') { tableTick(k); return; }
    if (changed) build(); else addPoint(k);
    tableTick(k);
  }

  function legendOf(force) {
    if (!d) return;
    const seen = new Set(d.fn);
    if (d.qp) d.qp.fn.forEach((f) => seen.add(f));
    const key = [d.qp ? 1 : 0, seen.has(1) ? 1 : 0, seen.has(2) ? 1 : 0, seen.has(3) ? 1 : 0, d.faults.length ? 1 : 0, (d.lim_ay || d.lim_ay_qp) ? 1 : 0].join(',');
    if (!force && key === legendKey) return;
    legendKey = key;
    legend.textContent = '';
    const add = (cls, text) => {
      const s = document.createElement('span');
      const i = document.createElement('i');
      i.className = cls;
      s.appendChild(i);
      s.appendChild(document.createTextNode(text));
      legend.appendChild(s);
    };
    if (d.qp) {
      add('alg-quintic', 'Quintic');
      add('alg-qp', 'QP (MLP)');
      if (seen.has(2)) add('fn-box lka', 'LKA');
      if (seen.has(3)) add('fn-box elk', 'ELK');
    } else {
      if (seen.has(1)) add('hwa', 'LCC');
      if (seen.has(2)) add('lka', 'LKA');
      if (seen.has(3)) add('elk', 'ELK');
      if (!seen.has(1) && !seen.has(2) && !seen.has(3)) add('', 'NONE');
    }
    if (d.faults.length) add('wash', 'Lỗi đang tiêm');
    if (d.lim_ay || d.lim_ay_qp) add('lim', 'Giới hạn');
  }

  function setCursor(k) {
    curK = k;
    if (!d || !G || !dom.cur) return;
    const ok = k >= 0 && k < d.n;
    dom.cur.style.display = ok ? '' : 'none';
    dom.dots.forEach((c) => { c.style.display = ok ? '' : 'none'; });
    dom.dotsQp.forEach((c) => { c.style.display = ok ? '' : 'none'; });
    if (!ok) return;
    const x = G.X(d.t[k]);
    const hasQp = Boolean(d.qp && k < d.qp.off.length);
    const singleFill = `var(${PP.FN_VAR[d.fn[k]] || '--fn-none'})`;
    dom.cur.setAttribute('x1', x); dom.cur.setAttribute('x2', x);
    G.P.forEach((p, i) => {
      const v = p.get(d, k);
      dom.dots[i].setAttribute('cx', x);
      dom.dots[i].setAttribute('cy', v == null ? p.yb : p.Y(PP.clamp(v, p.lo, p.hi)));
      if (!G.hasQp) dom.dots[i].style.fill = singleFill;
      if (hasQp) {
        const vqp = p.get(d.qp, k);
        dom.dotsQp[i].setAttribute('cx', x);
        dom.dotsQp[i].setAttribute('cy', vqp == null ? p.yb : p.Y(PP.clamp(vqp, p.lo, p.hi)));
        dom.vals[p.key].textContent = 'Q ' + (v == null ? '—' : p.fmt(v)) + ' ' + p.unit;
        dom.valsQp[p.key].textContent = 'QP ' + (vqp == null ? '—' : p.fmt(vqp)) + ' ' + p.unit;
      } else {
        dom.vals[p.key].textContent = (v == null ? '—' : p.fmt(v)) + ' ' + p.unit;
      }
    });
    if (mode === 'table') markRow(k);
  }

  function frameAt(ev) {
    const r = svg.getBoundingClientRect();
    const x = ev.clientX - r.left;
    const t = ((x - G.x0) / (G.x1 - G.x0)) * d.dur;
    return { x, t, k: PP.clamp(Math.round((t - d.t[0]) / d.dt), 0, d.n - 1) };
  }
  function showTip(ev) {
    if (!d || !G || mode !== 'chart' || !d.n) return;
    const { x, t, k } = frameAt(ev);
    if (x < G.x0 - 4 || x > G.x1 + 4 || t > d.t[d.n - 1] + 0.03) return hideTip();
    dom.hov.style.display = '';
    dom.hov.setAttribute('x1', G.X(d.t[k])); dom.hov.setAttribute('x2', G.X(d.t[k]));
    tip.textContent = '';
    const head = document.createElement('div');
    head.className = 'tt';
    head.textContent = 't = ' + PP.f(d.t[k], 2) + ' s';
    tip.appendChild(head);
    const hasQp = Boolean(d.qp && k < d.qp.off.length);
    const rowSingle = (cls, name, val) => {
      const r = document.createElement('div');
      r.className = 'r';
      const a = document.createElement('span');
      const i = document.createElement('i');
      i.className = cls;
      a.appendChild(i); a.appendChild(document.createTextNode(name));
      const b = document.createElement('b');
      b.textContent = val;
      r.appendChild(a); r.appendChild(b);
      tip.appendChild(r);
    };
    const rowPair = (name, vq, vqp) => {
      const r = document.createElement('div');
      r.className = 'r';
      const a = document.createElement('span');
      a.textContent = name;
      const p = document.createElement('span');
      p.className = 'pair';
      const bq = document.createElement('b'); bq.className = 'vq'; bq.textContent = vq;
      const sep = document.createTextNode('·');
      const bqp = document.createElement('b'); bqp.className = 'vqp'; bqp.textContent = vqp;
      p.appendChild(bq); p.appendChild(sep); p.appendChild(bqp);
      r.appendChild(a); r.appendChild(p);
      tip.appendChild(r);
    };
    if (hasQp) {
      rowPair('Chức năng', PP.FN[d.fn[k]], PP.FN[d.qp.fn[k]]);
      G.P.forEach((p) => {
        const qv = p.get(d, k), qpv = p.get(d.qp, k);
        rowPair(p.name.replace(' · truth', ''), (qv == null ? '—' : p.fmt(qv)), (qpv == null ? '—' : p.fmt(qpv)) + ' ' + p.unit);
      });
    } else {
      const fnCls = ['', 'hwa', 'lka', 'elk'][d.fn[k]] || '';
      rowSingle(fnCls, 'Chức năng', PP.FN[d.fn[k]]);
      G.P.forEach((p) => rowSingle(fnCls, p.name, p.get(d, k) == null ? '—' : p.fmt(p.get(d, k)) + ' ' + p.unit));
    }
    const nf = d.faults.length, act = [];
    for (let i = 0; i < nf; i++) if (d.fa[k * nf + i]) act.push(d.faults[i].short);
    if (act.length) {
      const e = document.createElement('div');
      e.className = 'tt';
      e.style.margin = '4px 0 0';
      e.textContent = 'Lỗi: ' + act.join(', ');
      tip.appendChild(e);
    }
    tip.hidden = false;
    const pw = plot.clientWidth, tw = tip.offsetWidth, th = tip.offsetHeight;
    let lx = x + 16;
    if (lx + tw > pw - 4) lx = x - tw - 16;
    tip.style.left = Math.max(4, lx) + 'px';
    tip.style.top = Math.max(0, Math.min(plot.clientHeight - th - 4, (ev.clientY - svg.getBoundingClientRect().top) - th / 2)) + 'px';
  }
  function hideTip() {
    tip.hidden = true;
    if (dom.hov) dom.hov.style.display = 'none';
  }

  svg.addEventListener('pointermove', (ev) => {
    if (!d || !G || !d.n) return;
    if (dragging && PP.charts.onSeek) PP.charts.onSeek(frameAt(ev).k);
    showTip(ev);
  });
  svg.addEventListener('pointerleave', () => { if (!dragging) hideTip(); });
  svg.addEventListener('pointerdown', (ev) => {
    if (!d || !G || !d.n) return;
    dragging = true;
    svg.setPointerCapture(ev.pointerId);
    if (PP.charts.onSeek) PP.charts.onSeek(frameAt(ev).k);
  });
  const endDrag = (ev) => { dragging = false; try { svg.releasePointerCapture(ev.pointerId); } catch (e) {   } };
  svg.addEventListener('pointerup', endDrag);
  svg.addEventListener('pointercancel', endDrag);

  function tableHead() {
    const t = document.createElement('table');
    const tr = document.createElement('tr');
    ['Thời điểm', 'Chức năng', 'Lệch tâm (cm)', 'DLC nhỏ nhất (cm)', 'a_y lọc (m/s²)', 'Vô lăng (°)', 'Thời gian tính (ms)']
      .forEach((h) => { const th = document.createElement('th'); th.textContent = h; tr.appendChild(th); });
    const thead = document.createElement('thead'); thead.appendChild(tr); t.appendChild(thead);
    t.appendChild(document.createElement('tbody'));
    tablebox.textContent = '';
    tablebox.appendChild(t);
    tableRows = 0;
  }
  function addRow(sec) {
    const k = Math.min(d.n - 1, Math.max(0, Math.round((sec - d.t[0]) / d.dt)));
    const sr = d.veh.sr || 15;
    const r = document.createElement('tr');
    const hasQp = Boolean(d.qp && k < d.qp.off.length);
    const pair = (a, b) => (hasQp ? `${a} / ${b}` : a);
    const qp = d.qp;
    [
      PP.f(sec, 0) + ' s',
      pair(PP.FN[d.fn[k]], hasQp ? PP.FN[qp.fn[k]] : ''),
      pair(PP.fs(d.off[k] * 100, 0), hasQp ? PP.fs(qp.off[k] * 100, 0) : ''),
      pair(PP.f(Math.min(d.dl[k], d.dr[k]) * 100, 0), hasQp ? PP.f(Math.min(qp.dl[k], qp.dr[k]) * 100, 0) : ''),
      pair(PP.f(d.ayf[k], 2), hasQp ? PP.f(qp.ayf[k], 2) : ''),
      pair(PP.fs(d.whl[k] * sr * 180 / Math.PI, 1), hasQp ? PP.fs(qp.whl[k] * sr * 180 / Math.PI, 1) : ''),
      pair(PP.f(d.cms[k], 2), hasQp ? PP.f(qp.cms[k], 2) : ''),
    ].forEach((c) => { const td = document.createElement('td'); td.textContent = c; r.appendChild(td); });
    tablebox.querySelector('tbody').appendChild(r);
  }
  function tableTick(k) {
    const s = Math.floor(d.t[k]);
    while (tableRows <= s) addRow(tableRows++);
  }
  function markRow(k) {
    const rows = tablebox.querySelectorAll('tbody tr');
    const idx = Math.min(rows.length - 1, Math.floor(d.t[Math.max(0, k)] || 0));
    rows.forEach((r, i) => r.classList.toggle('now', i === idx));
  }

  function setMode(m) {
    mode = m;
    svg.style.display = m === 'chart' ? '' : 'none';
    tablebox.hidden = m !== 'table';
    legend.style.visibility = m === 'chart' ? '' : 'hidden';
    hideTip();
    if (m === 'table') { if (d) { tableHead(); for (let k = 0; k < d.n; k++) tableTick(k); markRow(curK); } } else build();
  }

  PP.charts = {
    onSeek: null,
    init(newCase) {
      d = newCase; curK = -1; legendKey = '';
      initRanges();
      legend.textContent = '';
      tableHead();
      if (mode === 'chart') build();
    },
    reset() { d = null; G = null; R = null; curK = -1; legendKey = ''; svg.textContent = ''; legend.textContent = ''; tablebox.textContent = ''; hideTip(); },
    push,
    setCursor,
    setMode,
    finish() { if (d && mode === 'chart') build(); legendOf(true); },
    resize() { if (d && mode === 'chart') build(); },
  };
  if (window.ResizeObserver) new ResizeObserver(() => PP.charts.resize()).observe(plot);
})();
