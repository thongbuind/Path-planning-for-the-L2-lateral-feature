/* Web Worker chạy Pyodide + C Planner WASM từng chu kỳ 25 ms trên trình duyệt. */
'use strict';

const PYODIDE_BASE = 'https://cdn.jsdelivr.net/pyodide/v0.27.5/full/';
const BUILD_TAG = new URL(self.location.href).searchParams.get('v') || '';
const withTag = (url) => (BUILD_TAG ? url + '?v=' + encodeURIComponent(BUILD_TAG) : url);

let pyodide = null;
let ppModQ = null;
let ppModQp = null;
let pyFns = null;
let readyPromise = null;

let activeRun = null;
let tickTimer = null;

function postStatus(phase, text) {
  self.postMessage({ kind: 'status', phase, text });
}

function copyToHeap(mod, src, dstPtr, len) {
  if (src instanceof Uint8Array) {
    mod.HEAPU8.set(src.subarray(0, len), dstPtr);
    return;
  }
  const buf = src.getBuffer('u8');
  try {
    mod.HEAPU8.set(buf.data.subarray(0, len), dstPtr);
  } finally {
    buf.release();
  }
}

function createWasmBackend(mod) {
  const ptrSize = mod._pp_wasm_alloc(7 * 4);
  mod._pp_wasm_sizes(ptrSize);
  const sizeView = new Uint32Array(mod.HEAPU8.buffer, ptrSize, 7);
  const sizes = Array.from(sizeView);
  mod._pp_wasm_free(ptrSize);

  const [szCfg, szLccIn, szLccOut, szKaIn, szKaOut, szEgoReq, szEgoResp] = sizes;
  const maxIn = Math.max(szLccIn, szKaIn);
  const maxOut = Math.max(szLccOut, szKaOut);
  const scratchCfg = mod._pp_wasm_alloc(szCfg);
  const scratchIn = mod._pp_wasm_alloc(maxIn);
  const scratchOut = mod._pp_wasm_alloc(maxOut);

  return {
    sizes() {
      return sizes;
    },
    version(family) {
      const ptr = family === 'lcc' ? mod._pp_wasm_lcc_version() : mod._pp_wasm_lkaelk_version();
      return mod.UTF8ToString(ptr);
    },
    state_size(family) {
      return family === 'lcc' ? mod._pp_wasm_lcc_state_size() : mod._pp_wasm_lkaelk_state_size();
    },
    alloc(size) {
      return mod._pp_wasm_alloc(size);
    },
    free(ptr) {
      mod._pp_wasm_free(ptr);
    },
    init(family, statePtr, stateSize, cfgBytes) {
      let cfgPtr = 0;
      if (cfgBytes != null) {
        copyToHeap(mod, cfgBytes, scratchCfg, szCfg);
        cfgPtr = scratchCfg;
      }
      return family === 'lcc'
        ? mod._pp_wasm_lcc_init(statePtr, stateSize, cfgPtr)
        : mod._pp_wasm_lkaelk_init(statePtr, stateSize, cfgPtr);
    },
    step(family, statePtr, inBytes, egoCb) {
      const inLen = family === 'lcc' ? szLccIn : szKaIn;
      const outLen = family === 'lcc' ? szLccOut : szKaOut;
      copyToHeap(mod, inBytes, scratchIn, inLen);
      mod.onEgoMotion = (_ctx, reqPtr, respPtr) => {
        const reqCopy = mod.HEAPU8.slice(reqPtr, reqPtr + szEgoReq);
        const pyResp = egoCb(reqCopy);
        try {
          copyToHeap(mod, pyResp, respPtr, szEgoResp);
        } finally {
          if (pyResp && typeof pyResp.destroy === 'function') pyResp.destroy();
        }
      };
      try {
        if (family === 'lcc') {
          mod._pp_wasm_lcc_step(statePtr, scratchIn, 0, scratchOut);
        } else {
          mod._pp_wasm_lkaelk_step(statePtr, scratchIn, 0, scratchOut);
        }
      } finally {
        mod.onEgoMotion = null;
      }
      return mod.HEAPU8.slice(scratchOut, scratchOut + outLen);
    },
  };
}

async function initRuntime() {
  if (readyPromise) return readyPromise;
  readyPromise = (async () => {
    const wasmDir = new URL('../wasm/', self.location.href);
    postStatus('loading', 'Đang tải Python runtime (Pyodide) và 2 planner WASM (Quintic & QP)…');

    importScripts(
      PYODIDE_BASE + 'pyodide.js',
      withTag(new URL('pp_planner_quintic.js', wasmDir).href),
      withTag(new URL('pp_planner_qp.js', wasmDir).href),
    );

    const [py, modQ, modQp, bundleBuf] = await Promise.all([
      loadPyodide({ indexURL: PYODIDE_BASE, packages: ['numpy', 'pyyaml'] }),
      createPpPlannerQuintic({ locateFile: (f) => withTag(new URL(f, wasmDir).href) }),
      createPpPlannerQp({ locateFile: (f) => withTag(new URL(f, wasmDir).href) }),
      fetch(withTag(new URL('py-bundle.zip', wasmDir).href)).then((r) => {
        if (!r.ok) throw new Error('Không tải được py-bundle.zip (HTTP ' + r.status + ')');
        return r.arrayBuffer();
      }),
    ]);

    pyodide = py;
    ppModQ = modQ;
    ppModQp = modQp;

    postStatus('loading', 'Đang khởi tạo simulator và 2 planner WASM…');
    pyodide.unpackArchive(bundleBuf, 'zip', { extractDir: '/app' });
    pyodide.registerJsModule('pp_wasm_quintic_js', createWasmBackend(ppModQ));
    pyodide.registerJsModule('pp_wasm_qp_js', createWasmBackend(ppModQp));

    const ppVersion = pyodide.runPython(`
import json, sys
if '/app' not in sys.path:
    sys.path.insert(0, '/app')
from eval.browser_live import install_scipy_shim, catalog as build_catalog, BrowserRunSession
install_scipy_shim()
import pp_wasm_quintic_js, pp_wasm_qp_js
from adapters.sil.wasm_planner import WasmPlannerLibraries
_WASM_PLANNER_QUINTIC = WasmPlannerLibraries(pp_wasm_quintic_js)
_WASM_PLANNER_QP = WasmPlannerLibraries(pp_wasm_qp_js)
_SESSIONS = {}

# Nạp sẵn các module mô phỏng và đánh giá ngay khi khởi động ngầm để bấm Chạy là chạy ngay.
from eval import case as _pre_case, differential as _pre_diff, live as _pre_live, metrics as _pre_metrics  # noqa: F401
from sim import harness as _pre_harness  # noqa: F401

def _build_catalog():
    return json.dumps(build_catalog(_WASM_PLANNER_QUINTIC, _WASM_PLANNER_QP), ensure_ascii=False, separators=(",", ":"), allow_nan=False)

def _start_session(run_id, cfg_json):
    cfg = json.loads(cfg_json)
    s = BrowserRunSession(cfg, _WASM_PLANNER_QUINTIC, run_id, planner_qp=_WASM_PLANNER_QP)
    _SESSIONS[run_id] = s
    return json.dumps(s.init_msg, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

def _step_session(run_id):
    s = _SESSIONS[run_id]
    frames, done = s.step_cycle()
    return json.dumps({"frames": frames, "done": done}, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

def _set_lane_view(run_id, value):
    s = _SESSIONS.get(run_id)
    if s is None:
        return ""
    msg = s.set_lane_view(value)
    return "" if msg is None else json.dumps(msg, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

def _finish_session(run_id):
    s = _SESSIONS.pop(run_id)
    res = s.finish()
    return json.dumps(res, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

def _drop_session(run_id):
    _SESSIONS.pop(run_id, None)

f"Quintic: {_WASM_PLANNER_QUINTIC.version()} || QP (MLP): {_WASM_PLANNER_QP.version()}"
`);
    pyFns = {
      catalog: pyodide.globals.get('_build_catalog'),
      start: pyodide.globals.get('_start_session'),
      step: pyodide.globals.get('_step_session'),
      laneView: pyodide.globals.get('_set_lane_view'),
      finish: pyodide.globals.get('_finish_session'),
      drop: pyodide.globals.get('_drop_session'),
    };
    postStatus('ready', 'WASM planner sẵn sàng');
    self.postMessage({ kind: 'ready', ppVersion });
    return { ppVersion };
  })();
  return readyPromise;
}

function clearTick() {
  if (tickTimer !== null) {
    clearTimeout(tickTimer);
    tickTimer = null;
  }
}

function emitEvent(runId, obj) {
  self.postMessage({ kind: 'event', runId, event: obj });
}

function scheduleNextTick() {
  clearTick();
  if (!activeRun || activeRun.paused || activeRun.cancelled) return;
  let delayMs = 0;
  if (activeRun.rate > 0) {
    const simElapsedMs = activeRun.cycles * 25.0;
    const targetWallMs = activeRun.anchorWallMs + simElapsedMs / activeRun.rate;
    delayMs = Math.max(0, Math.round(targetWallMs - performance.now()));
  }
  tickTimer = setTimeout(runTick, delayMs);
}

function runTick() {
  tickTimer = null;
  if (!activeRun || activeRun.paused || activeRun.cancelled) return;
  const run = activeRun;
  const maxSteps = run.rate === 0 ? 4 : 1;
  try {
    for (let k = 0; k < maxSteps; k++) {
      if (run.cancelled || run.paused) return;
      const raw = pyFns.step(run.runId);
      const step = JSON.parse(raw);
      for (const f of step.frames) {
        emitEvent(run.runId, f);
      }
      run.cycles += 1;
      if (step.done) {
        finishRun(run);
        return;
      }
      if (run.rate > 0) {
        const simElapsedMs = run.cycles * 25.0;
        if (performance.now() - run.anchorWallMs < simElapsedMs / run.rate) break;
      }
    }
    scheduleNextTick();
  } catch (err) {
    failRun(run, 'SIM_ERROR', err);
  }
}

function finishRun(run) {
  clearTick();
  try {
    emitEvent(run.runId, { type: 'phase', phase: 'evaluate' });
    const raw = pyFns.finish(run.runId);
    const fin = JSON.parse(raw);
    emitEvent(run.runId, fin.done);
    self.postMessage({ kind: 'finished', runId: run.runId, summary: fin });
  } catch (err) {
    failRun(run, 'EVAL_ERROR', err);
  } finally {
    if (activeRun === run) activeRun = null;
  }
}

function failRun(run, cls, err) {
  clearTick();
  try {
    pyFns.drop(run.runId);
  } catch (_e) { /* ignore */ }
  const message = err && err.message ? String(err.message) : String(err);
  emitEvent(run.runId, { type: 'error', class: cls, message });
  self.postMessage({ kind: 'failed', runId: run.runId, failure: cls, message });
  if (activeRun === run) activeRun = null;
}

async function startRun(runId, config) {
  await initRuntime();
  if (activeRun) {
    activeRun.cancelled = true;
    clearTick();
    try { pyFns.drop(activeRun.runId); } catch (_e) {}
    activeRun = null;
  }
  const run = {
    runId,
    rate: Number(config.rate ?? 1),
    paused: false,
    cancelled: false,
    cycles: 0,
    anchorWallMs: performance.now(),
    pauseStartedMs: null,
    pausedMs: 0,
  };
  activeRun = run;
  try {
    emitEvent(runId, { type: 'phase', phase: 'resolve' });
    const initRaw = pyFns.start(runId, JSON.stringify(config));
    const initMsg = JSON.parse(initRaw);
    emitEvent(runId, initMsg);
    emitEvent(runId, { type: 'phase', phase: 'simulate' });
    run.anchorWallMs = performance.now();
    scheduleNextTick();
  } catch (err) {
    failRun(run, 'INFRA', err);
  }
}

self.onmessage = async (ev) => {
  const msg = ev.data || {};
  if (msg.cmd === 'warmup') {
    initRuntime().catch((err) => {
      postStatus('error', 'Lỗi nạp WASM runtime: ' + (err.message || err));
      self.postMessage({ kind: 'init_error', message: err.message || String(err) });
    });
    return;
  }
  if (msg.cmd === 'catalog') {
    initRuntime()
      .then(() => {
        self.postMessage({ kind: 'catalog_result', catalog: JSON.parse(pyFns.catalog()) });
      })
      .catch((err) => {
        self.postMessage({ kind: 'catalog_error', message: err.message || String(err) });
      });
    return;
  }
  if (msg.cmd === 'start') {
    startRun(msg.runId, msg.config).catch((err) => {
      emitEvent(msg.runId, { type: 'error', class: 'INFRA', message: err.message || String(err) });
      self.postMessage({ kind: 'failed', runId: msg.runId, failure: 'INFRA', message: err.message || String(err) });
    });
    return;
  }
  if (!activeRun || (msg.runId && msg.runId !== activeRun.runId)) return;
  if (msg.cmd === 'pause') {
    if (!activeRun.paused) {
      activeRun.paused = true;
      activeRun.pauseStartedMs = performance.now();
      clearTick();
      self.postMessage({ kind: 'state', runId: activeRun.runId, state: 'PAUSED' });
    }
  } else if (msg.cmd === 'resume') {
    if (activeRun.paused) {
      activeRun.paused = false;
      if (activeRun.pauseStartedMs != null) {
        activeRun.pausedMs += performance.now() - activeRun.pauseStartedMs;
        activeRun.pauseStartedMs = null;
      }
      if (activeRun.rate > 0) {
        activeRun.anchorWallMs = performance.now() - (activeRun.cycles * 25.0) / activeRun.rate;
      }
      self.postMessage({ kind: 'state', runId: activeRun.runId, state: 'RUNNING' });
      scheduleNextTick();
    }
  } else if (msg.cmd === 'rate') {
    activeRun.rate = Math.max(0, Number(msg.value ?? 1));
    if (activeRun.rate > 0) {
      activeRun.anchorWallMs = performance.now() - (activeRun.cycles * 25.0) / activeRun.rate;
    }
    scheduleNextTick();
  } else if (msg.cmd === 'lane_view') {
    try {
      const raw = pyFns.laneView(activeRun.runId, Number(msg.value));
      if (raw) emitEvent(activeRun.runId, JSON.parse(raw));
    } catch (_e) { /* ignore */ }
  } else if (msg.cmd === 'cancel') {
    const run = activeRun;
    run.cancelled = true;
    clearTick();
    try { pyFns.drop(run.runId); } catch (_e) {}
    activeRun = null;
    self.postMessage({ kind: 'cancelled', runId: run.runId });
  }
};
