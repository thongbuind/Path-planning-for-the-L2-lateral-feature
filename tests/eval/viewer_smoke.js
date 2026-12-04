// Dựng d từ luồng NDJSON như ui.js (newData, pushFrame) rồi gọi scene.render với canvas giả.
// Chỉ kiểm không có ngoại lệ và đếm lệnh vẽ; không kiểm hình ảnh.
const fs = require('fs'), vm = require('vm'), path = require('path');
const js = path.join(__dirname, '..', '..', 'web', 'simulation', 'js');
const calls = {};
const ctx = new Proxy({}, { get: (t, k) => (k in t ? t[k] : (...a) => { calls[k] = (calls[k] || 0) + 1; }), set: (t, k, v) => { t[k] = v; return true; } });
const canvas = () => ({ getContext: () => ctx, width: 0, height: 0, parentElement: { getBoundingClientRect: () => ({ width: 1100, height: 520 }) }, addEventListener() {}, setPointerCapture() {}, getBoundingClientRect: () => ({ left: 0, top: 0 }) });
const els = { scene: canvas(), minimap: canvas() };
const win = { devicePixelRatio: 1, matchMedia: () => ({ matches: false }), addEventListener() {} };
const sb = { window: win, document: { getElementById: (i) => els[i], documentElement: { lang: 'vi' } }, getComputedStyle: () => ({ getPropertyValue: () => '' }), performance: { now: () => 0 }, Math };
win.window = win;
vm.createContext(sb);
for (const f of ['core.js', 'scene.js']) vm.runInContext(fs.readFileSync(path.join(js, f), 'utf8'), sb);
const PP = win.PP;
const msgs = fs.readFileSync(process.argv[2], 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
const m0 = msgs.find((m) => m.type === 'init');
const d = { road: m0.road, jn: m0.jn || null, tr: { dims: m0.tr.dims, kinds: m0.tr.kinds, pos: [] }, veh: m0.veh,
  faults: m0.faults.map((f) => Object.assign({}, f)), fa: [], view: [], ego: { x: [], y: [], yaw: [] }, whl: [], tv: [], traj: [], fn: [],
  merge: [], alt: [], lm: [], lmk: [], raw: [], rawk: [], sg: [], sgk: [], env: m0.env, n: 0, qp: null };
for (const m of msgs.filter((x) => x.type === 'f')) {
  d.ego.x.push(m.x); d.ego.y.push(m.y); d.ego.yaw.push(m.yaw); d.whl.push(m.whl); d.tv.push(m.tv); d.fn.push(0); d.view.push(m.view);
  for (const v of m.traj) d.traj.push(v);
  for (const v of m.tr) d.tr.pos.push(v);
  for (const v of m.fa) d.fa.push(v);
  if (m.lm) d.lm.push(m.lm);
  d.lmk.push(d.lm.length - 1);
  if (m.raw) d.raw.push(m.raw);
  d.rawk.push(d.raw.length - 1);
  if (m.sg) d.sg.push(m.sg);
  d.sgk.push(d.sg.length - 1);
  d.merge.push(null); d.alt.push(null);
  if (m.qp) {
    if (!d.qp) d.qp = { ego: { x: [], y: [], yaw: [] }, whl: [], tv: [], traj: [], fn: [], merge: [], alt: [] };
    d.qp.ego.x.push(m.qp.x); d.qp.ego.y.push(m.qp.y); d.qp.ego.yaw.push(m.qp.yaw);
    d.qp.whl.push(m.qp.whl); d.qp.tv.push(m.qp.tv); d.qp.fn.push(0);
    for (const v of m.qp.traj) d.qp.traj.push(v);
    d.qp.merge.push(null); d.qp.alt.push(null);
  }
  d.n++;
}
PP.scene.resize();
PP.scene.setCase(d);
for (const raw of [true, false]) {
  PP.layers.raw = raw;
  for (const k of [0, Math.floor(d.n / 2), d.n - 1]) PP.scene.render(d, k);
}
console.log(JSON.stringify({ frames: d.n, junction: !!d.jn, raw: d.raw.length, sg: d.sg.length, calls }));
