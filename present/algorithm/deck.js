"use strict";
/*
 * Engine trình chiếu: mỗi "cụm" là một sân khấu duy nhất gồm nhiều "bước".
 * Trạng thái của sân khấu là hàm thuần của chỉ số bước, nên tiến, lùi hay nhảy bước đều đúng,
 * và các phần tử giữ nguyên danh tính từ bước này sang bước kế (di chuyển, thu nhỏ, hiện thêm)
 * thay vì cắt cảnh.
 *
 * Phần tử cấp cao:  scene.add(html, {x,y,w,h, in, out, at:{bước:{x,y,w,h,s,op}}, delay, dur, enter, z, id})
 * Hiệu ứng con:     nút bên trong html có data-in / data-out (chỉ số bước, tính từ 0) sẽ được gắn class "on".
 *                   Các class .draw .fade .pop .rise .grow .slide-x trong index.html lo phần chuyển động.
 *                   Độ trễ riêng: style="--d:.6s" (tính từ lúc ý đó hiện). Số đếm lên: <span class="num" data-v="1.24" data-dec="2">.
 * Nhóm và ý:        mỗi nhóm (một "slide") gồm nhiều ý; MỖI LẦN BẤM HIỆN MỘT Ý. Chỉ số "n.b" = nhóm n, ý b (b = 0..9);
 *                   viết "3" là "3.0". in / out / at / data-in / data-out đều nhận dạng "n.b". Trạng thái vẫn là hàm thuần
 *                   của vị trí (nhóm, ý), nên tiến, lùi, nhảy đều đúng.
 * Nhóm:             scene.step(["lời thoại ý 0", "lời thoại ý 1", ...], run)   (một chuỗi = nhóm chỉ có một ý)
 * Slide tiêu đề:   scene.intro(lời thoại), dùng in: -1 và out: 0. Các nhóm nội dung vẫn bắt đầu từ 0.
 *                   run: hàm ctx => {...} dùng chung cho mọi ý, hoặc mảng hàm theo từng ý. ctx.g = nhóm, ctx.b = ý, ctx.instant.
 *                   Hoạt cảnh JS: ctx.raf(thời lượng ms, (u, e) => {...}, trễ ms)
 */
const Deck = (() => {
  const W = 1600, H = 900;
  const viewEl = document.getElementById("view");
  const deckEl = document.getElementById("deck");
  const scenes = [];
  const listeners = [];
  let cur = { s: -1, n: -1 };
  let token = 0;

  /* ---------- tiện ích ---------- */
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = t => ((ax * t + bx) * t + cx) * t, sy = t => ((ay * t + by) * t + cy) * t;
    const dx = t => (3 * ax * t + 2 * bx) * t + cx;
    return x => {
      if (x <= 0) return 0; if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 8; i++) { const e = sx(t) - x; if (Math.abs(e) < 1e-5) break; const d = dx(t); if (Math.abs(d) < 1e-6) break; t -= e / d; }
      return sy(t);
    };
  }
  const ease = bezier(.4, 0, .2, 1);   // cùng đường cong với CSS của .draw
  const fmtNum = (v, dec) => v.toFixed(dec).replace(".", ",");

  function countUp(node, delayMs) {
    const to = parseFloat(node.dataset.v), dec = +(node.dataset.dec || 0), dur = 1300;
    const my = (node.__tok = (node.__tok || 0) + 1);
    node.textContent = fmtNum(0, dec);
    const t0 = performance.now() + delayMs;
    (function tick(now) {
      if (node.__tok !== my) return;
      const u = Math.max(0, Math.min(1, (now - t0) / dur));
      node.textContent = fmtNum(to * ease(u), dec);
      if (u < 1) requestAnimationFrame(tick);
    })(performance.now());
  }
  function resetNum(node) { node.__tok = (node.__tok || 0) + 1; node.textContent = fmtNum(0, +(node.dataset.dec || 0)); }
  /* nhảy tức thì (lùi qua cụm, nhảy bằng hash): số hiện ngay giá trị cuối, không đếm lên */
  function finalNum(node) { node.__tok = (node.__tok || 0) + 1; node.textContent = fmtNum(parseFloat(node.dataset.v), +(node.dataset.dec || 0)); }

  /* ---------- cụm ---------- */
  function scene(id, name) {
    const node = document.createElement("section");
    node.className = "scene"; node.dataset.id = id;
    deckEl.appendChild(node);
    const sc = { id, name, node, els: [], steps: [], groups: [], off: [], byId: {}, introSay: null };

    sc.add = (html, o = {}) => {
      const node2 = document.createElement("div");
      node2.className = "el" + (o.cls ? " " + o.cls : "");
      node2.innerHTML = html;
      node2.style.zIndex = o.z ?? 1;
      const e = { node: node2, vis: false,
        o: Object.assign({ x: 0, y: 0, w: null, h: null, s: 1, op: 1, in: 0, out: Infinity, at: {}, enter: { dy: 16 }, dur: .9, delay: 0 }, o) };
      const subNodes = [...node2.querySelectorAll("[data-in],[data-out]")];
      e.subs = subNodes.map(n => ({
        node: n, on: false,
        in: n.dataset.in === undefined ? 0 : +n.dataset.in,
        out: n.dataset.out === undefined ? Infinity : +n.dataset.out,
        nums: n.classList.contains("num") ? [n] : [...n.querySelectorAll(".num")],
      }));
      const inSub = n => subNodes.some(s => s !== n && s.contains(n));
      e.ownNums = [...node2.querySelectorAll(".num")].filter(n => !inSub(n));
      sc.node.appendChild(node2); sc.els.push(e);
      if (o.id) sc.byId[o.id] = node2;
      return node2;
    };
    sc.intro = say => { sc.introSay = say; };
    sc.step = (say, run) => { sc.groups.push({ says: [].concat(say), run }); return sc; };
    sc.q = sel => sc.node.querySelector(sel);
    scenes.push(sc);
    return sc;
  }

  /* Trải các nhóm thành dãy bước phẳng (mỗi ý một bước) và đổi mọi chỉ số "n.b" sang chỉ số phẳng. Gọi một lần khi bắt đầu. */
  function finalize(sc) {
    if (sc.steps.length) return;
    if (sc.introSay !== null) sc.steps.push({ say: sc.introSay, g: -1, b: 0 });
    sc.groups.forEach((g, n) => {
      sc.off[n] = sc.steps.length;
      g.says.forEach((say, b) => sc.steps.push({ say, g: n, b, run: Array.isArray(g.run) ? g.run[b] : g.run }));
    });
    const F = x => {
      x = +x;
      if (!Number.isFinite(x)) return x;
      if (x === -1) return 0;
      const n = Math.floor(x + 1e-6), b = Math.round((x - n) * 10);
      return (n < sc.off.length ? sc.off[n] : sc.steps.length) + b;
    };
    for (const e of sc.els) {
      const o = e.o, at = {};
      o.in = F(o.in); o.out = F(o.out);
      for (const k of Object.keys(o.at)) at[F(+k)] = o.at[k];
      o.at = at;
      for (const s of e.subs) { s.in = F(s.in); s.out = F(s.out); }
    }
  }

  /* ---------- áp trạng thái của bước n lên cả cụm ---------- */
  function stateAt(o, n) {
    const st = { x: o.x, y: o.y, w: o.w, h: o.h, s: o.s, op: o.op };
    for (const k of Object.keys(o.at).map(Number).sort((a, b) => a - b)) if (k <= n) Object.assign(st, o.at[k]);
    return st;
  }
  function applyStep(sc, n, { instant = false, forward = true } = {}) {
    sc.node.classList.toggle("no-tr", instant);
    for (const e of sc.els) {
      const o = e.o, vis = n >= o.in && n < o.out, wasVis = e.vis;
      e.vis = vis;
      const st = stateAt(o, vis ? n : (n < o.in ? o.in : o.out - 1));
      let tx = st.x, ty = st.y, k = st.s;
      if (!vis) { const d = (n < o.in ? o.enter : o.exit) || {}; tx += d.dx || 0; ty += d.dy || 0; k *= d.s || 1; }
      const s = e.node.style;
      s.transitionDuration = (instant ? 0 : o.dur) + "s";
      s.transitionDelay = (instant || !forward ? 0 : o.delay) + "s";
      s.opacity = vis ? st.op : 0;
      s.transform = "translate(" + tx + "px," + ty + "px) scale(" + k + ")";
      if (st.w != null) s.width = st.w + "px";
      if (st.h != null) s.height = st.h + "px";
      e.node.classList.toggle("on", vis);
      if (vis && !wasVis) e.ownNums.forEach(m => instant ? finalNum(m) : countUp(m, o.delay * 1000));
      if (!vis && wasVis) e.ownNums.forEach(resetNum);
      for (const sub of e.subs) {
        const on = n >= sub.in && n < sub.out;
        sub.node.classList.toggle("on", on);
        if (on && !sub.on) {
          const d = instant ? 0 : parseFloat(getComputedStyle(sub.node).getPropertyValue("--d")) || 0;
          sub.nums.forEach(m => instant ? finalNum(m) : countUp(m, d * 1000 + (vis && wasVis ? 0 : o.delay * 1000)));
        }
        if (!on && sub.on) sub.nums.forEach(resetNum);
        sub.on = on;
      }
    }
    if (instant) { void sc.node.offsetWidth; sc.node.classList.remove("no-tr"); }
  }

  /* ---------- chạy hoạt cảnh JS của bước, tự huỷ khi đổi bước ---------- */
  function raf(dur, fn, delay = 0) {
    const my = token, t0 = performance.now() + delay;
    (function tick(now) {
      if (my !== token) return;
      if (now >= t0) { const u = Math.max(0, Math.min(1, (now - t0) / dur)); fn(u, ease(u)); if (u >= 1) return; }
      requestAnimationFrame(tick);
    })(performance.now());
  }

  /* ---------- điều hướng ---------- */
  function go(s, n, forward = true, instant = false) {
    s = Math.max(0, Math.min(scenes.length - 1, s));
    n = Math.max(0, Math.min(scenes[s].steps.length - 1, n));
    if (s === cur.s && n === cur.n) return;
    token++;
    if (s !== cur.s) {
      if (cur.s >= 0) scenes[cur.s].node.classList.remove("active");
      const sn = scenes[s];
      sn.node.classList.add("active");
      applyStep(sn, -1, { instant: true });
      void sn.node.offsetWidth;
      cur = { s, n: -1 };
      if (n > 0) instant = true;
    }
    const sc = scenes[s];
    applyStep(sc, n, { instant, forward });
    cur.n = n;
    const st = sc.steps[n];
    if (st.run) st.run({ scene: sc, n, g: st.g, b: st.b, forward, instant, raf, ease, q: sc.q });
    // #cụm.0 mở slide tiêu đề, #cụm.1 vẫn mở ý nội dung đầu tiên.
    try { history.replaceState(null, "", "#" + s + "." + (sc.introSay === null ? n + 1 : n)); } catch (_) { /* file:// */ }
    listeners.forEach(f => f(cur.s, cur.n, scenes));
  }
  const next = () => {
    const sc = scenes[cur.s];
    if (cur.n < sc.steps.length - 1) go(cur.s, cur.n + 1, true);
    else if (cur.s < scenes.length - 1) go(cur.s + 1, 0, true);
  };
  const prev = () => {
    if (cur.n > 0) go(cur.s, cur.n - 1, false);
    else if (cur.s > 0) go(cur.s - 1, scenes[cur.s - 1].steps.length - 1, false);
  };

  function fit() { deckEl.style.setProperty("--fit", Math.min(viewEl.clientWidth / W, viewEl.clientHeight / H)); }

  function readHash() {
    const match = /^#(\d+)\.(\d+)$/.exec(location.hash);
    if (!match) return null;
    const s = +match[1], step = +match[2];
    const sc = scenes[s];
    if (!sc) return null;
    return [s, sc.introSay === null ? step - 1 : step];
  }

  function start() {
    scenes.forEach(finalize);
    fit();
    new ResizeObserver(fit).observe(viewEl);
    window.addEventListener("resize", fit);
    document.addEventListener("keydown", ev => {
      if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
      const k = ev.key;
      if (k === "ArrowRight" || k === "PageDown" || k === " " || k === "Enter") { ev.preventDefault(); next(); }
      else if (k === "ArrowLeft" || k === "PageUp" || k === "Backspace") { ev.preventDefault(); prev(); }
      else if (k === "Home") { ev.preventDefault(); go(0, 0, false); }
      else if (k === "End") { ev.preventDefault(); const l = scenes.length - 1; go(l, scenes[l].steps.length - 1, true); }
      else if (k.toLowerCase() === "f") {
        if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen?.();
      }
    });
    viewEl.addEventListener("click", ev => {
      const r = viewEl.getBoundingClientRect();
      if (ev.clientX - r.left < r.width * .25) prev(); else next();
    });
    window.addEventListener("hashchange", () => {
      const target = readHash();
      if (target) go(...target, true, true);
    });
    const target = readHash();
    if (target) go(...target, true, true); else go(0, 0, true);
  }

  return { W, H, scene, scenes, go, next, prev, start, raf, ease, fmtNum, onChange: f => listeners.push(f), get cur() { return cur; } };
})();
