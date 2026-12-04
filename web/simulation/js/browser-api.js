/* Lớp giả lập API Workbench trong trình duyệt khi xuất bản tĩnh (GitHub Pages). */
(() => {
  'use strict';

  const IS_STATIC = document.documentElement.hasAttribute('data-static');
  if (!IS_STATIC) {
    window.PP_FETCH_API = (path, opts) => fetch('api/' + path, opts);
    return;
  }

  const BUILD_TAG = document.documentElement.getAttribute('data-build') || '';
  const withTag = (u) => (BUILD_TAG ? u + '?v=' + encodeURIComponent(BUILD_TAG) : u);
  const MAX_RUNS = 12;
  const runs = new Map();
  const runOrder = [];
  let worker = null;
  let workerState = { phase: 'idle', text: 'Đang chuẩn bị WASM runtime…', ready: false, error: null };
  let workerCatalog = null;
  let catalogWaiters = [];
  let readyResolve = null;
  let readyReject = null;
  const readyPromise = new Promise((res, rej) => {
    readyResolve = res;
    readyReject = rej;
  });

  function notifyStatus(phase, text) {
    workerState = { ...workerState, phase, text };
    window.dispatchEvent(new CustomEvent('pp-wasm-status', { detail: { ...workerState } }));
  }

  function ensureWorker() {
    if (worker) return worker;
    worker = new Worker(withTag('js/wasm-worker.js'));
    worker.onmessage = (ev) => {
      const msg = ev.data || {};
      if (msg.kind === 'status') {
        notifyStatus(msg.phase, msg.text);
      } else if (msg.kind === 'ready') {
        if (msg.catalog) workerCatalog = msg.catalog;
        workerState.ready = true;
        workerState.ppVersion = msg.ppVersion || null;
        notifyStatus('ready', 'WASM planner sẵn sàng');
        readyResolve(msg);
      } else if (msg.kind === 'catalog_result') {
        workerCatalog = msg.catalog;
        const waiters = catalogWaiters.splice(0);
        waiters.forEach((w) => w.resolve(msg.catalog));
      } else if (msg.kind === 'catalog_error') {
        const waiters = catalogWaiters.splice(0);
        waiters.forEach((w) => w.reject(new Error(msg.message)));
      } else if (msg.kind === 'init_error') {
        workerState.error = msg.message;
        notifyStatus('error', 'Lỗi nạp WASM: ' + msg.message);
        readyReject(new Error(msg.message));
      } else if (msg.kind === 'event') {
        const rec = runs.get(msg.runId);
        if (rec) pushEvent(rec, msg.event);
      } else if (msg.kind === 'state') {
        const rec = runs.get(msg.runId);
        if (rec) {
          rec.state = msg.state;
          pushEvent(rec, { type: 'state', state: msg.state });
        }
      } else if (msg.kind === 'finished') {
        const rec = runs.get(msg.runId);
        if (rec) finalizeRun(rec, 'COMPLETED', msg.summary);
      } else if (msg.kind === 'failed') {
        const rec = runs.get(msg.runId);
        if (rec) failRunRecord(rec, msg.failure, msg.message);
      } else if (msg.kind === 'cancelled') {
        const rec = runs.get(msg.runId);
        if (rec) cancelRunRecord(rec);
      }
    };
    worker.onerror = (err) => {
      const text = err && err.message ? err.message : 'Lỗi Web Worker';
      workerState.error = text;
      notifyStatus('error', text);
      readyReject(new Error(text));
    };
    worker.postMessage({ cmd: 'warmup' });
    return worker;
  }

  function pushEvent(rec, eventObj) {
    const seq = ++rec.seq;
    const payload = { ...eventObj, seq };
    if (eventObj.type === 'phase') rec.phase = eventObj.phase;
    if (eventObj.type === 'init') {
      rec.initMsg = eventObj;
      rec.resolvedFaults = eventObj.faults || [];
    }
    rec.events.push(payload);
    const line = JSON.stringify(payload) + '\n';
    for (const sub of rec.subscribers) sub.push(line);
  }

  function closeSubscribers(rec) {
    for (const sub of rec.subscribers) sub.close();
    rec.subscribers.clear();
  }

  function summarizeEvaluation(ev, qp) {
    if (!ev) return { verdict: null, passed: 0, applicable: 0, first_fail: null };
    const app = (ev.criteria || []).filter((c) => c.applicable);
    const fail = app.filter((c) => !c.passed);
    let verdict = 'not_judged';
    const system = [...(ev.system || []), ...(qp?.system || [])].sort((a, b) =>
      (a.first_fail_s ?? Infinity) - (b.first_fail_s ?? Infinity));
    if (system.length) verdict = 'fail';
    else if (ev.passed === true) verdict = 'pass';
    else if (ev.passed === false) verdict = 'fail';
    return {
      verdict,
      passed: app.length - fail.length,
      applicable: app.length,
      first_fail: fail[0] ? fail[0].id : null,
      system_fail: system[0]?.requirement ?? null,
    };
  }

  function finalizeRun(rec, state, summary) {
    rec.state = state;
    rec.ended = Date.now() / 1000;
    rec.evaluation = summary.evaluation;
    rec.evaluation_qp = summary.evaluation_qp;
    rec.case_hash = summary.case_hash;
    rec.behavior_checksum = summary.behavior_checksum;
    rec.recipe = summary.recipe;
    rec.pp_version = summary.pp_version;
    const sum = summarizeEvaluation(rec.evaluation, rec.evaluation_qp);
    rec.verdict = sum.verdict;
    rec.passed = sum.passed;
    rec.applicable = sum.applicable;
    rec.first_fail = sum.first_fail;
    rec.system_fail = sum.system_fail;
    pushEvent(rec, { type: 'state', state: 'COMPLETED' });
    closeSubscribers(rec);
  }

  function failRunRecord(rec, failure, message) {
    rec.state = 'FAILED';
    rec.ended = Date.now() / 1000;
    rec.failure = failure;
    rec.message = message;
    pushEvent(rec, { type: 'state', state: 'FAILED', failure, message });
    closeSubscribers(rec);
  }

  function cancelRunRecord(rec) {
    if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(rec.state)) return;
    rec.state = 'CANCELLED';
    rec.ended = Date.now() / 1000;
    pushEvent(rec, { type: 'state', state: 'CANCELLED' });
    closeSubscribers(rec);
  }

  function makeRunId() {
    const d = new Date();
    const p = (n) => String(n).padStart(2, '0');
    const stamp =
      d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '-' +
      p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
    const hex = Math.floor(Math.random() * 0xffffff).toString(16).padStart(6, '0');
    return stamp + '-' + hex;
  }

  function makeLabel(config) {
    const sc = (config && config.scenario) || {};
    const faults = (config && config.faults ? config.faults : []).map((f) => f.join('')).join(' ');
    return [sc.sid && sc.v ? sc.sid + ' ' + sc.v : '', faults, config && config.vehicle, config && config.seed ? 'seed ' + config.seed : '']
      .filter(Boolean)
      .join(' ');
  }

  function pruneOldRuns() {
    while (runOrder.length > MAX_RUNS) {
      const idx = runOrder.findIndex((id) => {
        const r = runs.get(id);
        return r && !r.pinned && ['COMPLETED', 'FAILED', 'CANCELLED'].includes(r.state);
      });
      if (idx < 0) break;
      const [oldId] = runOrder.splice(idx, 1);
      runs.delete(oldId);
    }
  }

  function createRunRecord(config, parentRunId, labelOverride) {
    const id = makeRunId();
    const rec = {
      run_id: id,
      parent_run_id: parentRunId || null,
      state: 'RUNNING',
      phase: 'resolve',
      created: Date.now() / 1000,
      ended: null,
      label: labelOverride || makeLabel(config),
      source: 'Trình duyệt (WASM)',
      pinned: false,
      config,
      seq: 0,
      events: [],
      subscribers: new Set(),
      evaluation: null,
      case_hash: null,
      behavior_checksum: null,
      recipe: null,
      pp_version: null,
      verdict: null,
      passed: 0,
      applicable: 0,
      first_fail: null,
      failure: null,
      message: null,
      initMsg: null,
    };
    runs.set(id, rec);
    runOrder.unshift(id);
    pruneOldRuns();
    return rec;
  }

  function runSummaryRow(r) {
    return {
      run_id: r.run_id,
      parent_run_id: r.parent_run_id,
      state: r.state,
      phase: r.phase,
      created: r.created,
      ended: r.ended,
      label: r.label,
      source: r.source,
      pinned: r.pinned,
      verdict: r.verdict,
      passed: r.passed,
      applicable: r.applicable,
      first_fail: r.first_fail,
      system_fail: r.system_fail ?? null,
      failure: r.failure,
      message: r.message,
    };
  }

  function runDetailPayload(r) {
    return {
      ...runSummaryRow(r),
      rerun: null,
      request: { run_id: r.run_id, config: r.config },
      execution: {
        state: r.state,
        phase: r.phase,
        created: r.created,
        ended: r.ended,
        timeout_s: null,
        paused_s: 0,
        returncode: r.state === 'COMPLETED' ? 0 : null,
        failure: r.failure,
        message: r.message,
        label: r.label,
      },
      evaluation: r.evaluation,
      evaluation_qp: r.evaluation_qp,
      manifest: {
        bundle: {
          case_hash: r.case_hash,
          behavior_checksum: r.behavior_checksum,
          recipe: r.recipe,
          schema: 'browser/1',
        },
        libraries: r.pp_version ? [{ pp_version: r.pp_version, build: {} }] : [],
        git: {},
      },
    };
  }

  function jsonResponse(status, obj) {
    return new Response(JSON.stringify(obj), {
      status,
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
    });
  }

  function parseJsonBody(opts) {
    if (!opts || !opts.body) return {};
    try { return JSON.parse(opts.body); } catch (_e) { return {}; }
  }

  async function getCatalog() {
    ensureWorker();
    if (workerCatalog) return jsonResponse(200, workerCatalog);
    try {
      const resp = await fetch(withTag('wasm/catalog.json'));
      if (resp.ok) {
        const cat = await resp.json();
        workerCatalog = cat;
        return jsonResponse(200, cat);
      }
    } catch (_e) { /* fallback to worker */ }
    await readyPromise;
    if (workerCatalog) return jsonResponse(200, workerCatalog);
    const cat = await new Promise((resolve, reject) => {
      catalogWaiters.push({ resolve, reject });
      ensureWorker().postMessage({ cmd: 'catalog' });
    });
    return jsonResponse(200, cat);
  }

  function streamEvents(rec, afterSeq, signal) {
    const enc = new TextEncoder();
    let sub = null;
    const stream = new ReadableStream({
      start(controller) {
        let closed = false;
        const safeEnqueue = (line) => {
          if (closed) return;
          try { controller.enqueue(enc.encode(line)); } catch (_e) { closed = true; }
        };
        const safeClose = () => {
          if (closed) return;
          closed = true;
          if (sub) rec.subscribers.delete(sub);
          try { controller.close(); } catch (_e) {}
        };

        for (const ev of rec.events) {
          if (ev.seq > afterSeq) safeEnqueue(JSON.stringify(ev) + '\n');
        }
        if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(rec.state)) {
          safeClose();
          return;
        }
        sub = { push: safeEnqueue, close: safeClose };
        rec.subscribers.add(sub);
        if (signal) {
          if (signal.aborted) safeClose();
          else signal.addEventListener('abort', safeClose, { once: true });
        }
      },
      cancel() {
        if (sub) rec.subscribers.delete(sub);
      },
    });
    return new Response(stream, {
      status: 200,
      headers: { 'Content-Type': 'application/x-ndjson; charset=utf-8' },
    });
  }

  window.PP_STATIC_STATUS = () => ({ ...workerState });

  window.PP_FETCH_API = async (rawPath, opts = {}) => {
    const method = (opts.method || 'GET').toUpperCase();
    const [path, query = ''] = String(rawPath).split('?');

    if (path === 'catalog' && method === 'GET') {
      return getCatalog();
    }
    if (path === 'runs' && method === 'GET') {
      return jsonResponse(200, {
        runs: runOrder.map((id) => runSummaryRow(runs.get(id))),
        limits: { max_running: 1, keep: MAX_RUNS, max_bytes: null },
      });
    }
    if (path === 'runs' && method === 'POST') {
      const body = parseJsonBody(opts);
      const config = body.config || body;
      const w = ensureWorker();
      await readyPromise;
      for (const id of runOrder) {
        const existing = runs.get(id);
        if (existing && ['QUEUED', 'RUNNING', 'PAUSED'].includes(existing.state)) {
          cancelRunRecord(existing);
        }
      }
      const rec = createRunRecord(config, body.parent_run_id);
      w.postMessage({ cmd: 'start', runId: rec.run_id, config });
      return jsonResponse(201, { run_id: rec.run_id });
    }

    const mRun = path.match(/^runs\/([^/]+)(\/events|\/control|\/cancel|\/bundle|\/pin|\/rerun)?$/);
    if (mRun) {
      const [, runId, tail = ''] = mRun;
      const rec = runs.get(runId);
      if (!rec) return jsonResponse(404, { error: 'Không tìm thấy run ' + runId + ' trong phiên trình duyệt này.' });

      if (!tail && method === 'GET') return jsonResponse(200, runDetailPayload(rec));
      if (tail === '/events' && method === 'GET') {
        const after = Number(new URLSearchParams(query).get('from') || '0');
        return streamEvents(rec, after, opts.signal);
      }
      if (tail === '/control' && method === 'POST') {
        const body = parseJsonBody(opts);
        ensureWorker().postMessage({ ...body, runId });
        return jsonResponse(200, { ok: true, state: rec.state });
      }
      if (tail === '/cancel' && method === 'POST') {
        ensureWorker().postMessage({ cmd: 'cancel', runId });
        cancelRunRecord(rec);
        return jsonResponse(200, { state: 'CANCELLED' });
      }
      if (tail === '/pin' && method === 'POST') {
        const body = parseJsonBody(opts);
        rec.pinned = body.on !== undefined ? !!body.on : !rec.pinned;
        return jsonResponse(200, { pinned: rec.pinned });
      }
      if (tail === '/rerun' && method === 'POST') {
        await readyPromise;
        const nextRec = createRunRecord(rec.config, runId, 'Mở lại ' + rec.label);
        ensureWorker().postMessage({ cmd: 'start', runId: nextRec.run_id, config: rec.config });
        return jsonResponse(201, { run_id: nextRec.run_id });
      }
      if (tail === '/bundle' && method === 'GET') {
        return jsonResponse(200, { files: [], problems: [] });
      }
    }

    if (path === 'suites' && method === 'GET') return jsonResponse(200, { suites: [] });
    if (path === 'golden' && method === 'GET') return jsonResponse(200, { recorded: false });
    if (path === 'campaigns' && method === 'GET') return jsonResponse(200, { campaigns: [], max_runs: 0 });
    return jsonResponse(501, { error: 'Tính năng này cần Workbench cục bộ (python3 -m workbench.server).' });
  };

  // Bắt đầu nạp Pyodide + WASM ngay khi mở trang, trước cả khi người dùng chọn kịch bản.
  ensureWorker();
})();
