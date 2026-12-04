(() => {
  'use strict';
  const PP = window.PP;
  const $ = (id) => document.getElementById(id);

  const h = (tag, attrs, ...kids) => {
    const e = document.createElement(tag);
    for (const k in attrs || {}) {
      if (k === 'class') e.className = attrs[k];
      else if (k === 'text') e.textContent = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    kids.flat().forEach((c) => c != null && e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c));
    return e;
  };
  const use = (id, cls) => {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    const u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    u.setAttribute('href', '#' + id);
    s.appendChild(u);
    if (cls) s.setAttribute('class', cls);
    return s;
  };
  const norm = (s) => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd');

  const S = {
    phase: 'idle', cat: null, d: null, rate: 1, review: null, ac: null, runId: 0, lastK: -1, dirty: true, err: '',
    run: null, seq: 0, ended: false,   // Lưu run_id và seq cuối để trình duyệt có thể nối lại stream.
    playback: null, playCfg: false,
    fnFilter: '', q: '',
    sel: { scen: 'S1/c', faults: {}, trigger: '', env: { mu: false, cam: false, noise: false }, veh: 'VP-0', seed: 1, acc: '' },
  };
  const R = {};
  const TRIG = { lka_active: 'LKA can thiệp', elk_active: 'ELK can thiệp', intervention_active: 'LKA hoặc ELK can thiệp', lcc_follow: 'LCC vào FOLLOW' };
  const curScen = () => (S.playback && !S.playCfg ? null : S.cat.scenarios.find((x) => x.id === S.sel.scen));
  const plannerResText = (res) => (res.passed ? 'Đạt' : res.judged === false ? 'Không được chấm' : 'Không đạt');
  const systemFailed = (res) => Boolean(res?.system?.length);
  const resText = (res) => (systemFailed(res) ? 'Hệ thống trượt' : plannerResText(res));
  const dualResText = (d) => {
    if (!d || !d.res) return '—';
    if (!d.res_qp) return resText(d.res);
    return `Q: ${resText(d.res)} | QP: ${resText(d.res_qp)}`;
  };

  const apiFetch = (path, opts) => (window.PP_FETCH_API ? window.PP_FETCH_API(path, opts) : fetch('api/' + path, opts));
  const post = (path, body) => apiFetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) }).catch(() => null);
  const runApi = (tail) => 'runs/' + S.run + tail;
  const control = (body) => (S.run ? post(runApi('/control'), body) : null);
  PP.scene.canAdjustView = () => !S.playback && !!S.run && ['running', 'paused'].includes(S.phase) && S.review == null;
  PP.scene.onAdjustView = async (value) => {
    const response = await control({ cmd: 'lane_view', value });
    if (!response || !response.ok) $('run-state').lastChild.textContent = 'Không thể cập nhật tầm nhìn';
  };
  const ACTIVE = ['QUEUED', 'RUNNING', 'PAUSED'];
  const RUN_KEY = 'pp-sim-run';
  function remember() { try { localStorage.setItem(RUN_KEY, JSON.stringify({ run: S.run, sel: S.sel })); } catch (err) {   } }
  function forget() { try { localStorage.removeItem(RUN_KEY); } catch (err) {   } }
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function config() {
    const sc = S.cat.scenarios.find((x) => x.id === S.sel.scen);
    const sim = {};
    if (S.sel.env.mu) sim.road_mu = 0.5;
    if (S.sel.env.cam) sim.camera_latency_ms = 150;
    if (S.sel.env.noise) sim.perception_noise_scale = 1.5;
    return {
      scenario: { sid: sc.sid, v: sc.v }, faults: Object.entries(S.sel.faults), trigger: S.sel.trigger || null,
      vehicle: S.sel.veh, seed: S.sel.seed, sim, acc: S.sel.acc || null, rate: S.rate,
    };
  }

  const scenarioGroups = new Map();
  let openGroup = null;
  let hoverTimer;

  function closeScenarioOptions(restoreFocus = false) {
    clearTimeout(hoverTimer);
    if (!openGroup) return;
    const { trigger, panel } = openGroup;
    openGroup = null;
    trigger.setAttribute('aria-expanded', 'false');
    panel.hidePopover();
    if (restoreFocus) trigger.focus({ preventScroll: true });
  }

  function positionScenarioOptions() {
    const { trigger, panel } = openGroup;
    const rect = trigger.getBoundingClientRect();
    const listRect = $('m-scen').getBoundingClientRect();
    const menuBottom = trigger.closest('.menu').getBoundingClientRect().bottom;
    const { clientWidth, clientHeight } = document.documentElement;
    const top = Math.max(listRect.top, document.querySelector('.runbox').getBoundingClientRect().bottom, 0);
    const bottom = Math.min(listRect.bottom, menuBottom, clientHeight);
    if (rect.bottom <= top || rect.top >= bottom) {
      closeScenarioOptions();
      return;
    }

    const edge = 8;
    const rightSpace = clientWidth - rect.right - edge;
    const beside = rightSpace >= 264;
    const width = Math.min(336, beside ? rightSpace : clientWidth - 2 * edge);
    const above = Math.max(rect.top, top) - edge;
    const below = clientHeight - Math.min(rect.bottom, bottom) - edge;
    const belowRow = below >= 220 || below >= above;
    const height = beside ? clientHeight - 2 * edge : (belowRow ? below : above);
    panel.style.width = width + 'px';
    panel.style.maxHeight = Math.min(360, height) + 'px';
    panel.style.left = (beside ? rect.right : Math.max(edge, Math.min(rect.left, clientWidth - width - edge))) + 'px';
    const y = beside ? Math.min(Math.max(rect.top, top), clientHeight - panel.offsetHeight - edge) :
      (belowRow ? Math.min(rect.bottom, bottom) : Math.max(rect.top, top) - panel.offsetHeight);
    panel.style.top = Math.max(edge, y) + 'px';
  }

  function openScenarioOptions(group) {
    clearTimeout(hoverTimer);
    if (openGroup === group) return;
    closeScenarioOptions();
    openGroup = group;
    group.trigger.setAttribute('aria-expanded', 'true');
    group.panel.showPopover();
    group.panel.scrollTop = 0;
    positionScenarioOptions();
  }

  // Nhãn chỉ dùng để hiển thị; không thay đổi mã hoặc định nghĩa bài test.
  const scenarioGroupNames = {
    S1:'LCC giữ làn khi đi qua các dạng đường cong', S1b:'LCC giữ làn trên đường cong gắt và gần giới hạn ngang',
    S2:'LCC đưa xe về giữa làn khi bắt đầu ở vị trí hoặc góc lệch', S3:'LCC giữ làn khi đi qua xe tải chạy chậm ở làn phải',
    S3b:'LCC giữ làn khi xe tải vượt bên phải từ phía sau', S4:'LKA can thiệp khi xe trôi về phía vạch làn trên đường thẳng',
    S4b:'LKA can thiệp khi xe trôi về phía vạch làn trong cua', S5:'ELK can thiệp khi xe trôi về phía vạch liền hoặc vạch kép',
    S6:'ELK can thiệp khi xe trôi về phía mép đường hoặc rào chắn', S6b:'LCC xử lý khi làn đường mở rộng, xuất hiện hoặc tách nhánh',
    S7:'ELK can thiệp khi xe trôi về phía làn có xe ngược chiều', S8:'ELK xử lý khi xe trôi về phía làn có xe đang vượt',
    S8b:'LKA và ELK xử lý khi chuyển làn có xi-nhan và xe tiếp cận từ phía sau', S8c:'LKA xử lý khi người lái đánh lái hoặc ghi đè can thiệp',
    S9:'Chuyển trạng thái và bàn giao quyền lái giữa HWA, LKA, ELK và người lái', S10:'Theo dõi can thiệp khi xe đi gần vạch làn nhưng ít chuyển động ngang',
    S11:'LCC bám xe khi xe phía trước tăng tốc, dừng hoặc cắt vào', S12:'LCC, LKA và ELK hoạt động trong điều kiện mưa',
    S13:'LKA can thiệp khi hệ thống lái EPS có độ trễ', S14:'Phối hợp điều khiển ngang và dọc khi gặp cua hoặc giới hạn tốc độ',
    S15:'LCC giữ xe trong hành lang hẹp giữa xe và rào chắn', S16:'LKA và ELK xử lý yêu cầu can thiệp lặp lại',
    S17:'HWA xử lý chuyển làn khi yêu cầu điều khiển vẫn duy trì', S19:'LCC giữ làn với các loại xe và bề rộng làn khác nhau',
    S20:'ELK can thiệp khi xe trôi về vạch liền hoặc mép đường trong cua', S21:'Xử lý khi xe mình trôi và có xe ở một hoặc hai làn bên',
    S22:'LCC chuyển sang bám xe phía trước khi mất vạch làn', S23:'LCC đánh giá xe dẫn có phù hợp để bám khi mất vạch',
    S24:'Đánh giá phản ứng trên cua ngắn để hiệu chỉnh calibration', S25:'LCC xử lý xe máy trong hành lang giao thông hỗn hợp',
    S26:'LCC xử lý xe nhập vào khi làn bên cạnh thu hẹp', S27:'LCC chọn lại xe dẫn khi xe phía trước rời làn trong đoạn mất vạch',
    S28:'LKA và ELK can thiệp khi xe đi qua điểm đổi chiều cong', S29:'LCC xử lý khi camera nhận nhầm, mất hoặc báo sai loại vạch',
    S30:'LCC kiểm tra ngưỡng bắt đầu và kết thúc bám xe khi mất vạch', S31:'ELK can thiệp khi xe trôi về phía xe máy ngược chiều',
    S32:'ELK can thiệp khi xe trôi về phía xe máy đang vượt', S33:'ELK can thiệp khi xe trôi về phía ô tô ngược chiều hoặc đang vượt',
    S34:'ELK can thiệp khi xe trôi về phía mép đường hoặc rào chắn', S35:'Phản ứng khi xe phía trước phanh, cắt vào hoặc rời làn',
    S36:'LCC và ELK xử lý khi gặp xe tải ở làn ngược chiều', S37:'LCC xử lý xe tải dừng sát hoặc lấn vào làn xe mình',
    S38:'LCC xử lý xe tải lấn vào làn xe mình trên đường thẳng và trong cua', S39:'LCC chọn và bám mục tiêu khi xe máy chen vào phía trước',
    S40:'LCC xử lý đường không có vạch làn, chỉ còn mép đường', S41:'LCC và điều khiển dọc xử lý các đoạn cua chữ S gắt',
    S42:'Phối hợp nhập làn và giảm tốc khi làn xe mình kết thúc', S43:'LCC xử lý cua tay áo ở tốc độ thấp',
    S44:'Đi thẳng qua ngã tư'
  };
  const scenarioVariantNames = {
    S3: { a:'Xe tải rộng 2,5 m · chậm hơn 5 m/s', b:'Xe tải chậm hơn 2 m/s', c:'Xe tải chậm hơn 10 m/s', d:'Xe tải chậm hơn 5 m/s · cách vạch 0,1 m', e:'Xe tải chậm hơn 5 m/s · lấn vạch 0,3 m' },
    S44: { b:'Vạch thẳng, nhánh ngang nhiễu hơn', f:'Vạch trái cong ở đầu dải phân cách', g:'Vạch phải cong theo bó vỉa', t:'Đối chứng: vạch thẳng rồi mất hết', u:'Vạch trái cong dần, vạch phải còn suốt ngã tư', v:'Vạch trái cong dần rồi mất hết vạch', w:'Vạch phải cong dần rồi mất hết vạch', x:'Như v, vạch phải chập chờn' },
    S42: { a:'Làn trái kết thúc sau 110 m · 72 km/h', b:'Làn trái kết thúc sau 60 m · 72 km/h', c:'Làn trái kết thúc sau 110 m · 90 km/h', d:'Làn đích bị tắc · giảm tốc và dừng trước đoạn thu hẹp', e:'Có xe chạy nhanh áp sát từ sau trên làn đích', f:'Xe từ làn thứ ba chen vào làn đích khi xe mình chuẩn bị nhập' }
  };
  const scenarioFallback = { S25:'LCC vượt xe máy trên dải bên phải của hành lang hỗn hợp', S26:'Xe con nhập từ phải khi làn bên thu về 0', S27:'Xe dẫn rời làn để lộ xe con trong đoạn mất vạch', S28:'LKA trôi ra ngoài cua thứ nhất qua điểm đổi chiều cong' };
  function displayScenario(s, variants) {
    if (document.documentElement.lang === 'en') return s.desc;
    let desc = scenarioVariantNames[s.sid]?.[s.v] || s.desc || (s.v === 'a' ? scenarioFallback[s.sid] : '') || '';
    const match = /^(?:Như|như) ([a-z])(?:,|\s*\([^)]*\),?)\s*/.exec(desc);
    if (match) {
      const base = variants.find((item) => item.v === match[1]);
      if (base && base !== s && base.desc) desc = base.desc + ' · ' + desc.slice(match[0].length);
    }
    return desc || 'Biến thể ' + s.v.toUpperCase();
  }

  function buildScenarioMenu(scenarios) {
    const fns = ['Tất cả', ...['LCC', 'LKA', 'ELK', 'LKA+ELK', 'Khác'].filter((f) => scenarios.some((s) => s.fn === f))];
    const chips = $('fn-chips');
    fns.forEach((f) => {
      const b = h('button', { type: 'button', role: 'radio', 'aria-checked': String(f === 'Tất cả'), 'data-f': f === 'Tất cả' ? '' : f, text: f });
      b.addEventListener('click', (e) => { S.fnFilter = b.dataset.f; filterScen(); [...chips.children].forEach((c) => c.setAttribute('aria-checked', String(c === b))); if (e.detail) b.blur(); });
      chips.appendChild(b);
    });

    const bySid = new Map();
    scenarios.forEach((s) => {
      if (!bySid.has(s.sid)) bySid.set(s.sid, []);
      bySid.get(s.sid).push(s);
    });
    const list = $('m-scen');
    const fnBadge = { LCC: 'LCC', LKA: 'LKA', ELK: 'ELK', 'LKA+ELK': 'L+E' };
    bySid.forEach((variants, sid) => {
      const base = variants.find((s) => s.v === 'a') || variants[0];
      const id = 'scen-options-' + sid;
      const trigger = h('button', { class: 'srow', type: 'button', 'aria-controls': id, 'aria-expanded': 'false' },
        h('span', { class: 'fn-tag', 'data-fn': base.fn, text: fnBadge[base.fn] || '—', 'aria-hidden': 'true' }),
        h('span', { class: 'code', text: sid }), h('span', { class: 'desc', text: document.documentElement.lang === 'vi' ? (scenarioGroupNames[sid] || PP.vn(base.desc)) : PP.vn(base.desc) }));
      const panel = h('section', { class: 'scen-options', id, popover: 'manual', 'aria-labelledby': id + '-title' },
        h('h3', { id: id + '-title' }, h('b', { text: sid }), h('span', { text: document.documentElement.lang === 'vi' ? (scenarioGroupNames[sid] || 'Biến thể') : 'Variants' })));
      const row = h('div', { class: 'sgroup' }, trigger, panel);
      const options = variants.map((s) => {
        const desc = PP.vn(displayScenario(s, variants));
        const meta = PP.f(s.speed, 0) + ' km/h · ' + PP.f(s.dur, 0) + ' s' + (s.traffic ? ' · ' + s.traffic + ' xe khác' : '');
        const button = h('button', { class: 'soption', type: 'button', 'aria-pressed': 'false' },
          h('span', { class: 'code', text: s.code }),
          h('span', { class: 'desc', text: desc }),
          h('span', { class: 'smeta', text: meta }));
        button.addEventListener('click', () => {
          S.sel.scen = s.id;
          closeScenarioOptions(panel.contains(document.activeElement));
          syncMenu();
        });
        panel.appendChild(button);
        return { scenario: s, button, query: norm([s.code, s.sid + s.v, s.id, scenarioGroupNames[s.sid], desc, s.fn].join(' ')) };
      });
      const group = { row, trigger, panel, options };
      scenarioGroups.set(sid, group);

      const leave = () => {
        if (openGroup !== group) return;
        clearTimeout(hoverTimer);
        hoverTimer = setTimeout(() => {
          if (openGroup === group && !panel.contains(document.activeElement)) closeScenarioOptions();
        }, 180);
      };
      trigger.addEventListener('pointerenter', (e) => {
        if (e.pointerType === 'touch') return;
        clearTimeout(hoverTimer);
        if (!openGroup) openScenarioOptions(group);
        else if (openGroup !== group) {
          hoverTimer = setTimeout(() => {
            if (!openGroup || openGroup.panel.contains(document.activeElement)) return;
            if (trigger.matches(':hover')) openScenarioOptions(group);
            else if (!openGroup.row.matches(':hover')) closeScenarioOptions();
          }, 220);
        }
      });
      trigger.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch') leave(); });
      panel.addEventListener('pointerenter', () => clearTimeout(hoverTimer));
      panel.addEventListener('pointerleave', (e) => { if (e.pointerType !== 'touch') leave(); });
      trigger.addEventListener('click', (e) => {
        openScenarioOptions(group);
        if (!e.detail && openGroup === group) panel.querySelector('.soption:not([hidden])')?.focus();
      });
      row.addEventListener('focusout', (e) => {
        if (openGroup === group && e.relatedTarget && !row.contains(e.relatedTarget)) closeScenarioOptions();
      });
      list.appendChild(row);
    });

    $('q').addEventListener('input', (e) => { S.q = norm(e.target.value.trim()); filterScen(); });
    document.addEventListener('pointerdown', (e) => {
      if (openGroup && !openGroup.row.contains(e.target)) closeScenarioOptions();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape' || !openGroup) return;
      e.preventDefault();
      closeScenarioOptions(openGroup.row.contains(document.activeElement));
    });
    window.addEventListener('resize', () => { if (openGroup) positionScenarioOptions(); });
    window.addEventListener('scroll', (e) => {
      if (openGroup && e.target !== openGroup.panel) positionScenarioOptions();
    }, true);
  }

  function buildMenu(cat) {
    buildScenarioMenu(cat.scenarios);

    const mf = $('m-faults');
    ['Perception', 'Timing', 'Integrity', 'Khác'].forEach((g) => {
      const fl = cat.faults.filter((f) => f.group === g);
      if (!fl.length) return;
      mf.appendChild(h('h3', { text: g }));
      fl.forEach((f) => {
        const head = h('button', { class: 'fhead', type: 'button', 'aria-pressed': 'false', title: f.title },
          h('span', { class: 'fid', text: f.id }), h('span', { class: 'ftitle', text: PP.vn(f.title) }));
        const lv = h('div', { class: 'flev', hidden: '' });
        const row = h('div', { class: 'lvs' });
        const ld = h('p', { class: 'ldesc' });
        f.levels.forEach((l) => {
          const b = h('button', { type: 'button', role: 'radio', 'aria-checked': 'false', 'data-l': l.id, title: PP.vn(l.desc), text: l.id });
          b.addEventListener('click', (e) => { S.sel.faults[f.id] = l.id; syncMenu(); if (e.detail) b.blur(); });
          row.appendChild(b);
        });
        lv.appendChild(row); lv.appendChild(ld);
        head.addEventListener('click', (e) => {
          if (S.sel.faults[f.id]) delete S.sel.faults[f.id]; else S.sel.faults[f.id] = f.levels[0].id;
          syncMenu(); if (e.detail) head.blur();
        });
        mf.appendChild(h('div', { class: 'frow', 'data-id': f.id }, head, lv));
        f.ref = { lv, row, ld, head };
      });
    });
    const mc = $('m-combo');
    cat.combos.forEach((c) => {
      const b = h('button', { type: 'button', class: 'combo', title: 'Đặt lỗi ' + c.faults.map((x) => x.join(' ')).join(' + ') + ' và môi trường của tổ hợp ' + c.id, text: c.title + ' · ' + c.id });
      b.addEventListener('click', (e) => { applyCombo(c); if (e.detail) b.blur(); });
      mc.appendChild(b);
    });
    const clr = h('button', { type: 'button', class: 'combo ghost', text: 'Bỏ hết lỗi' });
    clr.addEventListener('click', (e) => { S.sel.faults = {}; S.sel.env = { mu: false, cam: false, noise: false }; syncMenu(); if (e.detail) clr.blur(); });
    mc.appendChild(clr);
    $('trigger').addEventListener('change', (e) => { S.sel.trigger = e.target.value; syncUrl(); });

    [['mu', 'Mặt đường ướt, μ = 0,5'], ['cam', 'Camera trễ 150 ms (mặc định 100)'], ['noise', 'Nhiễu cảm biến vật thể ×1,5 (mưa)']].forEach(([k, label]) => {
      const b = h('button', { type: 'button', class: 'tog', 'aria-pressed': 'false', 'data-k': k }, h('i', { class: 'sw' }), h('span', { text: label }));
      b.addEventListener('click', (e) => { S.sel.env[k] = !S.sel.env[k]; syncMenu(); if (e.detail) b.blur(); });
      $('m-env').appendChild(b);
    });

    cat.vehicles.forEach((v) => {
      const b = h('button', { type: 'button', role: 'radio', 'aria-checked': 'false', 'data-id': v.id, text: v.id,
        title: `${v.id}: trục cơ sở ${PP.f(v.wb, 2)} m, rộng ${PP.f(v.w, 2)} m, ${PP.f(v.mass, 0)} kg` });
      b.addEventListener('click', (e) => { S.sel.veh = v.id; syncMenu(); if (e.detail) b.blur(); });
      $('m-veh').appendChild(b);
    });
    $('seed').addEventListener('input', (e) => { const n = parseInt(e.target.value, 10); if (n >= 1 && n <= 999) { S.sel.seed = n; syncUrl(); } });
    $('acc').addEventListener('change', (e) => { S.sel.acc = e.target.value; const select = document.querySelector('.acc-control'); if (select && S.d) select.value = S.sel.acc || S.d.acc; syncUrl(); });

    $('foot').textContent = '';
    const verSummary = (cat.planners && cat.planners.length > 1)
      ? cat.planners.map((p) => p.label + ' (' + String(p.version || '').split(' calibration')[0] + ')').join(' · ')
      : String(cat.pp || '').split(' calibration')[0];
    $('foot').appendChild(h('div', { text: 'Hai planner C11 (Quintic & QP MLP warmstart) chạy song song trong simulator SIL mỗi lần bấm Chạy. ' + verSummary + '.' }));
    $('ver').textContent = (cat.planners && cat.planners.length > 1)
      ? cat.planners.map((p) => p.label).join(' + ')
      : String(cat.pp || '').replace(/ calibration.*/, '').replace('commit ', '· ');
  }

  function filterScen() {
    closeScenarioOptions();
    let n = 0;
    scenarioGroups.forEach(({ row, options }) => {
      options.forEach(({ scenario, button, query }) => {
        button.hidden = Boolean((S.fnFilter && scenario.fn !== S.fnFilter) || (S.q && !query.includes(S.q)));
      });
      row.hidden = options.every(({ button }) => button.hidden);
      if (!row.hidden) n++;
    });
    $('n-scen').textContent = n + ' / ' + scenarioGroups.size;
  }

  function comboEnv(c) {
    const sim = c.sim || {};
    return { mu: (sim.road_mu ?? 1) < 1, cam: (sim.camera_latency_ms ?? 100) !== 100, noise: (sim.perception_noise_scale ?? 1) > 1 };
  }

  function applyCombo(c) {
    S.sel.faults = {};
    c.faults.forEach(([id, l]) => { S.sel.faults[id] = l; });
    S.sel.trigger = '';
    S.sel.env = comboEnv(c);
    if (!c.hosts.some(([a, b]) => a + '/' + b === S.sel.scen)) S.sel.scen = c.hosts[0][0] + '/' + c.hosts[0][1];
    syncMenu(true);
  }

  function syncMenu(revealScenario = false) {
    scenarioGroups.forEach(({ row, trigger, options }) => {
      const selected = options.some(({ scenario }) => scenario.id === S.sel.scen);
      trigger.toggleAttribute('data-selected', selected);
      options.forEach(({ scenario, button }) => button.setAttribute('aria-pressed', String(scenario.id === S.sel.scen)));
      if (revealScenario && selected && !row.hidden) row.scrollIntoView({ block: 'nearest' });
    });
    syncScenarioDescription();
    let nf = 0;
    S.cat.faults.forEach((f) => {
      const lvl = S.sel.faults[f.id];
      f.ref.head.setAttribute('aria-pressed', String(!!lvl));
      f.ref.lv.hidden = !lvl;
      if (lvl) {
        nf++;
        [...f.ref.row.children].forEach((b) => b.setAttribute('aria-checked', String(b.dataset.l === lvl)));
        f.ref.ld.textContent = PP.vn((f.levels.find((l) => l.id === lvl) || {}).desc || '');
      }
    });
    $('n-fault').textContent = nf ? nf + ' đã chọn' : '';
    document.querySelectorAll('#m-env .tog').forEach((b) => b.setAttribute('aria-pressed', String(!!S.sel.env[b.dataset.k])));
    [...$('m-veh').children].forEach((b) => b.setAttribute('aria-checked', String(b.dataset.id === S.sel.veh)));
    $('trigger').value = S.sel.trigger;
    $('seed').value = S.sel.seed;
    $('acc').value = S.sel.acc;
    const combo = !S.sel.trigger && S.cat.combos.find((c) => {
      if (c.faults.length !== Object.keys(S.sel.faults).length || !c.faults.every(([a, b]) => S.sel.faults[a] === b)) return false;
      const env = comboEnv(c);
      return env.mu === S.sel.env.mu && env.cam === S.sel.env.cam && env.noise === S.sel.env.noise;
    });
    document.querySelectorAll('#m-combo .combo:not(.ghost)').forEach((b, i) => b.classList.toggle('on', !!combo && S.cat.combos[i] === combo));
    $('trigger').closest('label').hidden = !nf;
    if (!S.playback) syncUrl();
    if (S.phase === 'idle') setRunState();
  }

  function defaultSel() {
    return { scen: 'S1/c', faults: {}, trigger: '', env: { mu: false, cam: false, noise: false }, veh: 'VP-0', seed: 1, acc: '' };
  }

  function parseUrlConfig(cat) {
    const sp = new URLSearchParams(location.search);
    const sel = defaultSel();
    let hasAny = false;

    const rawCase = (sp.get('case') || sp.get('scen') || '').trim();
    if (rawCase) {
      const lower = rawCase.toLowerCase();
      const match = cat.scenarios.find((s) =>
        s.id.toLowerCase() === lower || (s.sid + s.v).toLowerCase() === lower
      );
      if (match) { sel.scen = match.id; hasAny = true; }
    }

    const rawFaults = (sp.get('faults') || '').trim();
    if (rawFaults) {
      for (const tok of rawFaults.split(',').map((x) => x.trim()).filter(Boolean)) {
        const m = tok.match(/^(F\d+)[/_-]?([a-z])$/i);
        if (!m) continue;
        const fid = m[1].toUpperCase(), lvl = m[2].toLowerCase();
        const f = cat.faults.find((x) => x.id === fid);
        if (f && f.levels.some((l) => l.id === lvl)) { sel.faults[fid] = lvl; hasAny = true; }
      }
    }

    const rawTrigger = (sp.get('trigger') || '').trim();
    if (rawTrigger && (cat.triggers || []).includes(rawTrigger)) { sel.trigger = rawTrigger; hasAny = true; }

    const rawEnv = (sp.get('env') || '').trim();
    if (rawEnv) {
      for (const k of rawEnv.split(',').map((x) => x.trim().toLowerCase()).filter(Boolean)) {
        if (k in sel.env) { sel.env[k] = true; hasAny = true; }
      }
    }

    const rawVeh = (sp.get('veh') || '').trim().toUpperCase();
    if (rawVeh && cat.vehicles.some((v) => v.id === rawVeh)) { sel.veh = rawVeh; hasAny = true; }

    const rawSeed = parseInt(sp.get('seed') || '', 10);
    if (rawSeed >= 1 && rawSeed <= 999) { sel.seed = rawSeed; hasAny = true; }

    const rawAcc = (sp.get('acc') || '').trim();
    if (rawAcc && (cat.acc || []).includes(rawAcc)) { sel.acc = rawAcc; hasAny = true; }

    const autoRun = ['1', 'true'].includes((sp.get('run') || '').toLowerCase());
    return { hasAny, sel, autoRun };
  }

  function shareUrl() {
    const cur = new URLSearchParams(location.search);
    const parts = [];
    const lang = cur.get('lang');
    if (lang) parts.push('lang=' + encodeURIComponent(lang));
    parts.push('case=' + encodeURIComponent(S.sel.scen).replace('%2F', '/'));
    const faults = Object.entries(S.sel.faults).map(([k, v]) => k + v);
    if (faults.length) parts.push('faults=' + encodeURIComponent(faults.join(',')));
    if (faults.length && S.sel.trigger) parts.push('trigger=' + encodeURIComponent(S.sel.trigger));
    const env = Object.entries(S.sel.env).filter(([, v]) => v).map(([k]) => k);
    if (env.length) parts.push('env=' + encodeURIComponent(env.join(',')));
    if (S.sel.veh && S.sel.veh !== 'VP-0') parts.push('veh=' + encodeURIComponent(S.sel.veh));
    if (S.sel.seed && Number(S.sel.seed) !== 1) parts.push('seed=' + Number(S.sel.seed));
    if (S.sel.acc) parts.push('acc=' + encodeURIComponent(S.sel.acc));
    return location.origin + location.pathname + '?' + parts.join('&');
  }

  function syncUrl() {
    if (!S.cat || !history.replaceState) return;
    if (location.hash && !['#', '#/chay'].includes(location.hash)) return;
    const next = shareUrl() + (location.hash === '#/chay' ? '#/chay' : '');
    if (next !== location.href) history.replaceState(null, '', next);
  }

  function syncScenarioDescription() {
    const scenario = S.cat.scenarios.find((s) => s.id === S.sel.scen);
    const description = window.PP_SCENARIO_DESCRIPTIONS?.[scenario?.id]?.[document.documentElement.lang];
    $('scenario-description').hidden = !description;
    if (!description) return;
    const code = $('scenario-description-code');
    if (code.textContent === scenario.code) return;
    code.textContent = scenario.code;
    $('scenario-description-text').textContent = description;
  }

  function setPhase(p, err) {
    S.phase = p;
    if (err !== undefined) S.err = err;
    const live = p === 'running' || p === 'paused';
    $('run').textContent = p === 'idle' || p === 'done' || p === 'stopped' || p === 'error' ? 'Chạy planner' : 'Chạy lại';
    $('pause').disabled = !live;
    $('pause-ico').setAttribute('href', p === 'paused' ? '#i-play' : '#i-pause');
    $('stop').disabled = !(live || p === 'connecting' || p === 'finishing');
    $('scrub').disabled = !(p === 'paused' || p === 'done' || p === 'stopped');
    const d = S.d;
    $('screen').classList.toggle('idle', p === 'idle' || p === 'connecting' || p === 'error' || !d || !d.n);
    const staticSt = window.PP_STATIC_STATUS ? window.PP_STATIC_STATUS() : null;
    const waitMsg = staticSt && !staticSt.ready ? staticSt.text : 'Đang khởi động simulator và nạp planner…';
    const idleMsg = !staticSt
      ? 'Chọn tình huống và lỗi ở bên trái, rồi bấm Chạy planner. Planner thật chạy theo thời gian thực trên máy này.'
      : staticSt.error
        ? 'Lỗi nạp WASM: ' + staticSt.error
        : staticSt.ready
          ? 'Planner WASM đã sẵn sàng. Chọn tình huống và lỗi ở bên trái, rồi bấm Chạy planner.'
          : 'Đang nạp sẵn planner WASM ngầm — bạn có thể chọn kịch bản ngay lúc này.';
    $('screen-msg').textContent = p === 'connecting' ? waitMsg : p === 'error' ? S.err : idleMsg;
    setRunState();
    refreshPill();
    S.dirty = true;
  }

  function setRunState() {
    const d = S.d, t = d && d.n ? d.t[d.n - 1] : 0;
    const el = $('run-state');
    el.dataset.s = S.phase;
    const staticSt = window.PP_STATIC_STATUS ? window.PP_STATIC_STATUS() : null;
    const txt = {
      idle: () => {
        const sc = S.cat && S.cat.scenarios.find((x) => x.id === S.sel.scen);
        if (staticSt && !staticSt.ready) {
          return staticSt.error ? ('Lỗi nạp WASM: ' + staticSt.error) : (staticSt.text + (sc ? ' · đã nạp danh mục' : ''));
        }
        const nf = Object.keys(S.sel.faults).length;
        return sc ? `Sẵn sàng: ${sc.code}, ${nf ? nf + ' lỗi' : 'không lỗi'}, ${S.sel.veh}` : 'Đang kết nối server…';
      },
      connecting: () => (staticSt && !staticSt.ready ? staticSt.text : 'Đang khởi động simulator…'),
      running: () => `Đang chạy · ${PP.f(t, 1)} / ${PP.f(d.dur, 0)} s · ${S.rate ? PP.vn(S.rate) + '×' : 'tối đa'}`,
      paused: () => `Tạm dừng ở ${PP.f(S.review != null ? d.t[S.review] : t, 1)} s`,
      finishing: () => 'Đang chấm kết quả…',
      done: () => (S.playback ? 'Phát lại · ' : 'Xong · ') + dualResText(d),
      stopped: () => `Đã dừng ở ${PP.f(t, 1)} s`,
      error: () => S.err,
    }[S.phase]();
    if (el.lastChild.textContent !== txt) el.lastChild.textContent = txt;
  }

  function newStream() {
    return {
      ego: { x: [], y: [], yaw: [] }, v: [], ay: [], ayf: [], whl: [], off: [], dl: [], dr: [],
      steeringAngle: [], steeringSystemShare: [], fn: [], lk: [], el: [],
      pv: [], tv: [], lim: [], nar: [], vmax: [], dist: [], hor: [], cms: [], traj: [],
      ch: [], alt: [], merge: [], lcc: [], ka: [], cl: [], ck: [],
      pre: { off: [], dlc: [], ay: [], cms: [] }, run: { mo: 0, md: Infinity, ma: 0, mc: 0 },
    };
  }

  function newData(m) {
    const dual = Array.isArray(m.planners) && m.planners.length > 1;
    return {
      name: m.name, desc: m.desc, dur: m.dur, dt: m.dt, seed: m.seed, pp: m.pp, planners: m.planners || [],
      veh: m.veh, road: m.road,
      tr: { dims: m.tr.dims, kinds: m.tr.kinds, pos: [] }, jn: m.jn || null, sg: [], sgk: [], raw: [], rawk: [], faults: m.faults.map((f) => Object.assign({}, f, { t0: null, t1: null })),
      conds: m.conds, env: m.env, acc: m.acc, trigger: m.trigger,
      n: 0, t: [], ego: { x: [], y: [], yaw: [] }, v: [], ay: [], ayf: [], whl: [], off: [], dl: [], dr: [], fn: [], lk: [], el: [],
      steeringAngle: [], steeringSystemShare: [],
      pv: [], tv: [], lim: [], nar: [], vmax: [], dist: [], hor: [], cms: [], view: [], age: [], rq: [], tlc: [], ovr: [], traj: [], fa: [], lm: [], lmk: [],
      ch: [], alt: [], merge: [], lcc: [], ka: [], lead: [], cl: [], ck: [],
      enums: { phase: ['NONE'], rq: ['OFF'] }, pre: { off: [], dlc: [], ay: [], cms: [] }, run: { mo: 0, md: Infinity, ma: 0, mc: 0 },
      qp: dual ? newStream() : null,
      res: null, lim_ay: null, res_qp: null, lim_ay_qp: null,
    };
  }
  const idx = (list, v) => { let i = list.indexOf(v); if (i < 0) { list.push(v); i = list.length - 1; } return i; };

  function pushStream(s, src, enums, sr) {
    s.ego.x.push(src.x); s.ego.y.push(src.y); s.ego.yaw.push(src.yaw);
    s.v.push(src.v); s.ay.push(src.ay); s.ayf.push(src.ayf); s.whl.push(src.whl); s.off.push(src.off); s.dl.push(src.dl); s.dr.push(src.dr);
    s.steeringAngle.push(src.steering_angle ?? src.whl * sr);
    s.steeringSystemShare.push(src.steering_system_share);
    s.fn.push(Math.max(0, PP.FN.indexOf(src.fn === 'LANE_MERGE' ? 'LCC' : src.fn)));
    s.lk.push(idx(enums.phase, src.lk)); s.el.push(idx(enums.phase, src.el));
    s.pv.push(src.pv); s.tv.push(src.tv); s.lim.push(src.lim); s.nar.push(src.nar); s.vmax.push(src.vmax); s.dist.push(src.dist);
    s.hor.push(src.hor); s.cms.push(src.cms);
    for (const v of src.traj) s.traj.push(v);
    s.merge.push(src.merge ?? null);
    s.ch.push(src.ch ?? null); s.alt.push(src.alt ?? null); s.lcc.push(src.lcc ?? null); s.ka.push(src.ka ?? null);
    s.cl.push(src.cl ?? null); s.ck.push(src.ck ?? null);
    const r = s.run;
    r.mo = Math.max(r.mo, Math.abs(src.off)); r.md = Math.min(r.md, src.dl, src.dr); r.ma = Math.max(r.ma, Math.abs(src.ayf)); r.mc = Math.max(r.mc, src.cms);
    s.pre.off.push(r.mo * 100); s.pre.dlc.push(r.md * 100); s.pre.ay.push(r.ma); s.pre.cms.push(r.mc);
  }

  function pushFrame(m) {
    const d = S.d;
    const sr = d.veh.sr || 15;
    d.t.push(m.t);
    pushStream(d, m, d.enums, sr);
    d.view.push(m.view); d.age.push(m.age);
    m.rq.forEach((r) => d.rq.push(idx(d.enums.rq, r)));
    d.tlc.push(m.tlc[0], m.tlc[1]); d.ovr.push(m.ovr);
    for (const v of m.tr) d.tr.pos.push(v);
    for (const v of m.fa) d.fa.push(v);
    if (m.lm) d.lm.push(m.lm);          // Dùng lại lane model của frame camera mới nhất khi planner chạy nhanh hơn camera.
    d.lmk.push(d.lm.length - 1);
    if (m.raw) d.raw.push(m.raw);       // Chỉ ca có giao lộ: phát hiện thô và trạng thái đèn, dùng lại tới khung đổi.
    d.rawk.push(d.raw.length - 1);
    if (m.sg) d.sg.push(m.sg);
    d.sgk.push(d.sg.length - 1);
    d.lead.push(m.lead ?? null);
    if (m.qp) {
      if (!d.qp) d.qp = newStream();
      pushStream(d.qp, m.qp, d.enums, sr);
    }
    d.n++;
    if (d.n === 1) $('screen').classList.remove('idle');
    PP.charts.push(d.n - 1);
    if (m.t >= d.dur - 0.03 && S.phase === 'running') setPhase('finishing');
    S.dirty = true;
  }

  // Lớp hiển thị của ca có giao lộ. Chỉ là bộ lọc hiển thị; nhãn thật không đi vào planner.
  const SIGNAL_VI = { red: 'đỏ', yellow: 'vàng', green: 'xanh', off: 'tắt' };
  function buildLayers(d) {
    const box = $('layers');
    box.hidden = !d.jn;
    if (!d.jn) { box.replaceChildren(); return; }
    let saved = false;
    try { saved = localStorage.getItem('pp-layer-raw') === '1'; } catch (err) { }
    PP.layers.raw = saved;
    const legend = h('div', { class: 'layer-legend', id: 'layer-legend' },
      h('div', {}, h('b', { style: 'color:var(--scr-raw-a)', text: '●' }), ' nhánh cùng hướng xe (approach, exit)'),
      h('div', {}, h('b', { style: 'color:var(--scr-raw-p)', text: '●' }), ' nhánh ngang (left, right)'),
      h('div', {}, h('b', { style: 'color:#fff', text: '◯' }), ' điểm vào phép fit L1, R1'),
      h('div', {}, h('b', { style: 'color:var(--scr-text-2)', text: '◯' }), ' điểm vào fit slot khác (L2, R2, biên đường)'),
      h('div', {}, h('b', { style: 'color:var(--scr-raw-bad)', text: '✕' }), ' nhận nhầm (vạch qua đường, vạch dừng thành vạch làn)'),
      h('div', {}, h('b', { style: 'color:var(--scr-raw-bad)', text: '◇' }), ' biên bị bẻ cong theo bó vỉa'),
      h('div', {}, 'Chấm mờ: không vào slot nào. Nhãn nhánh, nhận nhầm, cong lấy từ simulator, chỉ để xem.'));
    legend.hidden = !saved;
    const btn = h('button', { type: 'button', class: 'ltog', id: 'layer-raw', 'aria-pressed': String(saved) }, h('i', { class: 'sw' }), h('span', { text: 'Phát hiện thô của camera' }));
    btn.addEventListener('click', (e) => {
      PP.layers.raw = !PP.layers.raw;
      btn.setAttribute('aria-pressed', String(PP.layers.raw));
      legend.hidden = !PP.layers.raw;
      try { localStorage.setItem('pp-layer-raw', PP.layers.raw ? '1' : '0'); } catch (err) { }
      S.dirty = true;
      if (e.detail) btn.blur();
    });
    box.replaceChildren(btn, legend, h('div', { class: 'layer-signals', id: 'layer-signals' }));
  }
  // Dòng trạng thái đèn theo từng controller và pha ở khung k.
  function signalLines(d, k) {
    const i = d.sgk[k];
    const el = $('layer-signals');
    if (!el) return;
    const text = i < 0 ? '' : d.sg[i].map((c) => 'Đèn ' + c[0] + ' · pha ' + c[1] + ': ' + c[2].map((s) => s[0] + ' ' + (SIGNAL_VI[PP.scene.signalStates(d, k)[s[0]]] || s[1])).join(', ')).join('\n');
    if (el.textContent !== text) el.textContent = text;
  }

  function onMsg(m, id) {
    if (id !== S.runId) return;
    if (m.type === 'init') {
      const d = (S.d = newData(m));
      PP.sceneState.focus = 'quintic';
      PP.scene.setCase(d);
      PP.charts.init(d);
      buildPanel(d);
      buildLayers(d);
      buildResultsShell(d);
      header(d);
      $('scrub').max = String(d.dur);
      $('scrub').value = '0';
      S.lastK = -1;
      setPhase('running');
      if (!S.playback && S.rate !== config().rate) control({ cmd: 'rate', value: S.rate });
    } else if (m.type === 'f') {
      if (S.d) pushFrame(m);
    } else if (m.type === 'done') {
      const d = S.d;
      d.res = m.res; d.lim_ay = m.lim_ay;
      d.res_qp = m.res_qp || null; d.lim_ay_qp = m.lim_ay_qp || null;
      if (document.documentElement.lang === 'en') {
        [...(d.res.criteria || []), ...(d.res.targets || []), ...(d.res_qp?.criteria || []), ...(d.res_qp?.targets || [])]
          .forEach((item) => { item.metric = window.PP_METRICS_EN[item.metric] || item.metric; });
      }
      PP.charts.finish();
      buildResultsFinal(d);
      setPhase('done');
    } else if (m.type === 'error') {
      if (!S.playback) setPhase('error', m.message);
    } else if (m.type === 'state') {
      onState(m);
    }
  }

  // Trạng thái thực thi theo sự kiện của server. Kết luận chấm đến riêng trong done.
  function onState(m) {
    if (S.playback) { if (!ACTIVE.includes(m.state) && m.state !== 'PAUSED') S.ended = true; return; }
    if (m.state === 'PAUSED' && S.phase === 'running') setPhase('paused');
    else if (m.state === 'RUNNING' && S.phase === 'paused') setPhase('running');
    if (ACTIVE.includes(m.state)) return;
    S.ended = true;
    forget();
    if (m.state === 'FAILED') setPhase('error', 'Lượt chạy lỗi (' + m.failure + ')' + (m.message ? ': ' + m.message : ''));
    else if (m.state === 'TIMED_OUT') setPhase('error', 'Lượt chạy quá thời gian cho phép');
    else if (m.state === 'CANCELLED' && !['stopped', 'idle'].includes(S.phase)) setPhase(S.d && S.d.n ? 'stopped' : 'idle');
  }

  async function start() {
    if (!S.cat) return;
    if (S.ac) S.ac.abort();
    const id = ++S.runId;
    S.d = null; S.review = null; S.lastK = -1; S.playback = null;
    PP.charts.reset(); PP.scene.clear(); resetPanels();
    $('crumb').textContent = '';
    setPhase('connecting');
    let res;
    try {
      res = await apiFetch('runs', {
        method: 'POST', body: JSON.stringify({ config: config() }),
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': Date.now() + '-' + Math.random().toString(16).slice(2) },
      });
    } catch (e) {
      if (id === S.runId) setPhase('error', 'Không kết nối được server. Mô phỏng cần máy chủ cục bộ. Chạy: python3 -m workbench.server rồi mở http://127.0.0.1:8793/');
      return;
    }
    if (!res.ok) {
      let detail = '';
      try { detail = (await res.json()).error || ''; } catch (err) {   }
      if (id === S.runId) setPhase('error', detail || 'Server từ chối yêu cầu (' + res.status + ')');
      return;
    }
    S.run = (await res.json()).run_id;
    S.seq = 0; S.ended = false;
    remember();
    follow(id);
  }

  // Nối lại từ seq đã nhận, không khởi tạo run mới.
  async function follow(id) {
    for (let attempt = 0; attempt < 6 && id === S.runId && !S.ended; attempt++) {
      const ac = (S.ac = new AbortController());
      let res;
      try {
        res = await apiFetch(runApi('/events?from=' + S.seq), { signal: ac.signal });
      } catch (e) {
        if (ac.signal.aborted) return;
        await sleep(1000);
        continue;
      }
      if (!res.ok) { if (id === S.runId) setPhase('error', 'Server từ chối yêu cầu (' + res.status + ')'); return; }
      const reader = res.body.getReader(), dec = new TextDecoder();
      let buf = '';
      try {
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          let i;
          while ((i = buf.indexOf('\n')) >= 0) {
            const line = buf.slice(0, i);
            buf = buf.slice(i + 1);
            if (!line) continue;
            const m = JSON.parse(line);
            if (m.seq) S.seq = m.seq;
            onMsg(m, id);
          }
        }
        attempt = -1;
      } catch (e) {
        if (ac.signal.aborted) return;
      }
      if (!S.ended) await sleep(500);
    }
    if (id === S.runId && !S.ended && ['connecting', 'running', 'paused', 'finishing'].includes(S.phase)) {
      setPhase('error', 'Mất kết nối với server giữa chừng');
    }
  }

  function stop() {
    if (!['connecting', 'running', 'paused', 'finishing'].includes(S.phase)) return;
    S.runId++;
    if (S.ac) S.ac.abort();
    if (S.run) post(runApi('/cancel'));
    forget();
    if (S.d && S.d.n) { S.review = null; setPhase('stopped'); } else setPhase('idle');
  }

  function togglePause() {
    if (S.phase === 'running') { control({ cmd: 'pause' }); setPhase('paused'); }
    else if (S.phase === 'paused') { S.review = null; control({ cmd: 'resume' }); setPhase('running'); }
  }

  function seek(k) {
    if (!S.d || !S.d.n || !['paused', 'done', 'stopped'].includes(S.phase)) return;
    S.review = PP.clamp(k, 0, S.d.n - 1);
    S.dirty = true;
  }
  PP.charts.onSeek = seek;
  function seekTime(t) {
    const d = S.d;
    if (t == null || !isFinite(t) || !d || !d.n) return;
    seek(Math.round((t - d.t[0]) / d.dt));
  }

  function applyConfig(cfg) {
    const id = cfg && cfg.scenario ? cfg.scenario.sid + '/' + cfg.scenario.v : null;
    S.playCfg = !!(id && S.cat.scenarios.some((x) => x.id === id));
    if (!S.playCfg) return;
    const sim = cfg.sim || {};
    S.sel = { scen: id, faults: Object.fromEntries(cfg.faults || []), trigger: cfg.trigger || '',
      env: { mu: sim.road_mu === 0.5, cam: sim.camera_latency_ms === 150, noise: sim.perception_noise_scale === 1.5 },
      veh: cfg.vehicle || 'VP-0', seed: cfg.seed || 1, acc: cfg.acc || '' };
    syncMenu(true);
  }

  // Phát lại frame đã lưu trong bundle, không gọi worker hay planner.
  async function play(runId, t) {
    if (S.playback === runId && S.d && S.d.n && S.phase !== 'connecting') { seekTime(t); return; }
    if (S.ac) S.ac.abort();
    const id = ++S.runId;
    S.d = null; S.review = null; S.lastK = -1; S.run = null; S.seq = 0; S.ended = false; S.playback = runId; S.playCfg = false;
    forget();
    PP.charts.reset(); PP.scene.clear(); resetPanels();
    $('crumb').textContent = '';
    setPhase('connecting');
    let info, text;
    try {
      const a = await apiFetch('runs/' + runId);
      if (!a.ok) throw new Error('HTTP ' + a.status);
      info = await a.json();
      const b = await apiFetch('runs/' + runId + '/events?from=0');
      if (!b.ok) throw new Error('HTTP ' + b.status);
      text = await b.text();
    } catch (e) {
      if (id === S.runId) setPhase('error', 'Không đọc được run ' + runId + ': ' + e.message);
      return;
    }
    if (id !== S.runId) return;
    applyConfig(info.request && info.request.config);
    const lines = text.split('\n');
    for (let i = 0; i < lines.length; i++) {
      if (lines[i]) onMsg(JSON.parse(lines[i]), id);
      if (i % 200 === 199) { await sleep(0); if (id !== S.runId) return; }
    }
    if (!S.d || !S.d.n) { setPhase('error', 'Run này không có khung hình để phát lại.'); return; }
    if (S.phase !== 'done') setPhase('stopped');
    seekTime(t);
  }

  function header(d) {
    const sc = curScen();
    const crumb = $('crumb');
    crumb.textContent = '';
    if (S.playback) {
      crumb.appendChild(h('span', { class: 'replay', text: 'Phát lại từ bundle, không chạy planner' }));
      crumb.appendChild(h('i', { text: '/' }));
    }
    crumb.appendChild(h('strong', { text: (sc ? sc.fn + ' · ' + sc.code : d.name) }));
    crumb.appendChild(h('span', { text: sc ? PP.vn(displayScenario(sc, S.cat.scenarios.filter((item) => item.sid === sc.sid))) : PP.vn(d.desc) }));
    const fl = d.faults.map((f) => f.short);
    if (fl.length || d.conds.length) {
      crumb.appendChild(h('i', { text: '/' }));
      crumb.appendChild(h('span', { text: [...fl, ...d.conds.map((c) => c.split(',')[0].split(' (')[0])].join(', ') }));
    }
    crumb.appendChild(h('i', { text: '/' }));
    crumb.appendChild(h('span', { text: d.veh.name + ', seed ' + d.seed }));
    document.title = 'Path Planner SIL · ' + d.name;
  }

  const kv = (rows) => h('dl', { class: 'kv' }, rows.map(([k, label, unit]) => {
    const dd = h('dd', { 'data-k': k }, h('span', { class: 'v' }), unit ? h('small', { text: unit }) : null);
    R[k] = dd.querySelector('.v');
    R[k + '_dd'] = dd;
    return h('div', {}, h('dt', { text: label }), dd);
  }));

  const kvDual = (rows, showCols) => h('dl', { class: 'kv dual' },
    showCols ? h('div', {}, h('span', { class: 'alg-col', text: '' }),
      h('span', { class: 'alg-col quintic' }, h('i', { class: 'dot quintic' }), 'Q'),
      h('span', { class: 'alg-col qp' }, h('i', { class: 'dot qp' }), 'QP')) : null,
    rows.map(([k, label, unit]) => {
      const ddQ = h('dd', { 'data-k': k, class: 'val-q' }, h('span', { class: 'v' }), unit ? h('small', { text: unit }) : null);
      const ddQp = h('dd', { 'data-k': k + '_qp', class: 'val-qp' }, h('span', { class: 'v' }), unit ? h('small', { text: unit }) : null);
      R[k] = ddQ.querySelector('.v');
      R[k + '_dd'] = ddQ;
      R[k + '_qp'] = ddQp.querySelector('.v');
      R[k + '_qp_dd'] = ddQp;
      return h('div', {}, h('dt', { text: label }), ddQ, ddQp);
    }));

  function resetPanels() {
    $('pane-live').replaceChildren(h('p', { class: 'note', text: 'Thông số của planner và của xe sẽ cập nhật theo từng chu kỳ 25 ms khi lượt chạy bắt đầu.' }));
    $('pane-res').replaceChildren(h('p', { class: 'note', text: 'Chưa có lượt chạy.' }));
    R.pill = null; R.sum = null; R.conds = [];
  }

  function buildPanel(d) {
    const root = $('pane-live');
    root.textContent = '';
    const sc = curScen();
    const dual = Boolean(d.qp);
    const kvRows = (rows, showCols) => (dual ? kvDual(rows, showCols) : kv(rows));
    R.pill = h('span', { class: 'pill run' });
    R.pillState = '';
    root.appendChild(h('div', { class: 'case-head' }, h('div', { class: 'case-title', text: sc ? PP.vn(displayScenario(sc, S.cat.scenarios.filter((item) => item.sid === sc.sid))) : d.name }), R.pill));
    root.appendChild(h('div', { class: 'case-sub', text: (sc ? sc.code : d.name) + ' · ' + d.veh.name + ' · seed ' + d.seed + ' · ' + PP.f(d.dur, 0) + ' s' }));
    if (dual) {
      root.appendChild(h('div', { class: 'alg-legend-bar' },
        h('span', { class: 'val-q' }, h('i', { class: 'dot quintic' }), 'Quintic'),
        h('span', { class: 'val-qp' }, h('i', { class: 'dot qp' }), 'QP (MLP)')));
    }

    const accNames = { off: 'Tắt', on: 'Bật · có phối hợp', ignore_limits: 'Bật · bỏ qua giới hạn ngang' };
    const accSelect = h('select', { class: 'acc-control', 'aria-label': 'Chế độ ACC cho lượt chạy tiếp theo' },
      ...Object.entries(accNames).map(([value, label]) => h('option', { value, text: label })));
    accSelect.value = S.sel.acc || d.acc;
    accSelect.disabled = !!S.playback;
    accSelect.addEventListener('change', () => {
      S.sel.acc = accSelect.value;
      $('acc').value = S.sel.acc;
    });
    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'ACC và trục dọc'),
      h('div', { class: 'acc-current' }, 'Lượt hiện tại: ', h('strong', { text: accNames[d.acc] || d.acc || '—' })),
      h('label', { class: 'field' }, 'Chế độ cho lượt chạy tiếp theo', accSelect)));

    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Xe', h('em', { text: 'ground truth' })), kvRows([
      ['v', 'Tốc độ', 'km/h'], ['off', 'Lệch tâm làn, + trái', 'cm'], ['dl', 'DLC trái', 'cm'], ['dr', 'DLC phải', 'cm'],
      ['ay', 'a_y, lọc R79', 'm/s²'], ['st', 'Góc vô lăng', '°']], true)));

    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Vào', h('em', { text: 'planner nhận, mỗi 25 ms' })), kv([
      ['rq', 'Yêu cầu chức năng', ''], ['tlc', 'TLC của LKA, ELK', 's'], ['view', 'Tầm nhìn lane model', 'm'], ['age', 'Tuổi dữ liệu camera', 'ms'], ['lead', 'LeadTarget', '']])));
    const rq = h('span', { class: 'rq' }, ['LCC', 'LKA', 'ELK'].map((f) => h('span', { 'data-f': f, 'data-s': 'OFF', text: f })));
    R.rq_dd.replaceChildren(rq);
    R.rq_chips = [...rq.children];

    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Path được chọn', h('em', { text: 'arbitrator chạy thử' })), kvRows([
      ['ch', 'Planner được chọn', ''], ['fn', 'Chức năng đang lái', ''], ['pv', 'Path hợp lệ', ''], ['lim', 'Giới hạn ngang', ''], ['hor', 'Horizon quan sát', 's']], false)));

    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'LCC planner', h('em', { text: 'output LccStatus' })), kvRows([
      ['lcm', 'Chế độ', ''], ['lcv', 'Path hợp lệ', ''], ['lcd', 'Quãng đã bám xe', 'm'], ['lct', 'Thời gian tính', 'ms']], false)));

    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'LKA/ELK planner', h('em', { text: 'output InterventionStatus' })), kvRows([
      ['kaf', 'Chức năng', ''], ['kap', 'Pha', ''], ['kav', 'Path hợp lệ', ''], ['kat', 'Thời gian tính', 'ms']], false)));

    const cs = h('ul', { class: 'conds' });
    R.conds = [];
    const nf = d.faults.length;
    if (!nf && !d.conds.length) cs.appendChild(h('li', {}, h('span'), h('span', { class: 'conds-empty', text: 'Không có lỗi hay điều kiện xấu: ca chuẩn.' })));
    d.faults.forEach((f, i) => {
      const when = f.trigger ? 'khi ' + (TRIG[f.trigger] || f.trigger) : f.plan ? PP.f(f.plan[0], 1) + ' s → ' + (f.plan[1] == null ? 'hết' : PP.f(f.plan[1], 1) + ' s') : 'suốt lượt chạy';
      const li = h('li', {}, h('i', { class: 'led' }), h('span', {}, f.label, h('span', { class: 'when', text: when })));
      cs.appendChild(li);
      R.conds.push({ li, i });
    });
    d.conds.forEach((c) => {
      const li = h('li', { class: 'on' }, h('i', { class: 'led' }), h('span', {}, c, h('span', { class: 'when', text: 'suốt lượt chạy' })));
      cs.appendChild(li);
    });
    root.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Điều kiện', h('em', { text: 'chấm sáng khi đang tác động' })), cs));
  }

  function buildResultsShell(d) {
    const root = $('pane-res');
    root.textContent = '';
    R.sumT = h('em', { text: '' });
    R.sum = [];
    const dual = Boolean(d.qp);
    const cells = [['cm', 'Lệch tâm lớn nhất'], ['cm', 'DLC nhỏ nhất'], ['m/s²', 'a_y lớn nhất, lọc R79'], ['ms', 'Thời gian tính lớn nhất']]
      .map(([u, l]) => {
        if (!dual) {
          const b = h('b', { text: '—' });
          R.sum.push([b, null, u]);
          return h('div', {}, b, h('span', { text: l }));
        }
        const bq = h('b', { class: 'val-q', text: '—' });
        const bqp = h('b', { class: 'val-qp', text: '—' });
        R.sum.push([bq, bqp, u]);
        return h('div', {}, h('div', { class: 'dual-summary-pair' }, bq, h('span', { class: 'sep', text: '/' }), bqp), h('span', { text: l + ' (' + u + ')' }));
      });
    root.appendChild(h('div', { class: 'sec', style: 'margin-top:0' }, h('h4', {}, 'Số liệu đến giờ', R.sumT), h('div', { class: 'summary' }, cells)));
    R.resBody = h('div', {}, h('p', { class: 'note', text: 'Kết luận của evaluator (tiêu chí, chỉ tiêu hiệu năng) có sau khi lượt chạy kết thúc.' }));
    root.appendChild(R.resBody);
  }

  const sig = (v) => PP.f(v, Math.abs(v) >= 100 ? 0 : Math.abs(v) >= 10 ? 1 : Math.abs(v) >= 1 ? 2 : Math.abs(v) >= 0.1 ? 3 : 4);
  function makeVerdictPill(res, prefix) {
    const unjudged = res.judged === false && !res.criteria.some((c) => !c.passed);
    const cls = res.passed ? 'ok' : unjudged ? 'idle' : 'bad';
    const ico = res.passed ? 'i-check' : unjudged ? 'i-warn' : 'i-x';
    return h('span', { class: 'pill ' + cls }, use(ico), prefix + ': ' + plannerResText(res));
  }
  function buildResultsFinal(d) {
    const crit = d.res.criteria;
    const qpRes = d.res_qp;
    const body = h('div', {});
    const systemResults = qpRes ? [['Quintic', d.res], ['QP', qpRes]] : [['', d.res]];
    const systemItems = systemResults.flatMap(([label, result]) => {
      const prefix = label ? label + ' · ' : '';
      if (systemFailed(result)) {
        return result.system.map((issue) => {
          const detail = h('span', {}, prefix + issue.text, h('span', { class: 'd', text: issue.requirement }));
          if (issue.first_fail_s != null) {
            const jump = h('button', { class: 'jump', type: 'button', text: 't = ' + PP.f(issue.first_fail_s, 3) + ' s' });
            jump.addEventListener('click', () => seekTime(issue.first_fail_s));
            detail.appendChild(jump);
          }
          return h('li', { class: 'bad' }, use('i-x'), detail);
        });
      }
      return result.info?.no_impact === true
        ? [h('li', { class: 'ok' }, use('i-check'), h('span', { text: prefix + 'Không ghi nhận va chạm' }))] : [];
    });
    if (systemItems.length) {
      body.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Cấp hệ thống'), h('ul', { class: 'crit' }, ...systemItems)));
    }
    if (!qpRes) {
      const bad = crit.filter((c) => !c.passed);
      const unjudged = d.res.judged === false && !bad.length;
      body.appendChild(h('div', { class: 'case-head', style: 'margin-top:14px' },
        h('div', { class: 'case-title', text: d.res.passed ? 'Đạt toàn bộ tiêu chí áp dụng' : unjudged ? 'Ca không được chấm' : 'Trượt ' + bad.length + ' tiêu chí' }),
        makeVerdictPill(d.res, 'Planner')));
      body.appendChild(h('div', { class: 'case-sub', text: crit.length + ' tiêu chí áp dụng cho ca này' + (bad.length ? '. Trượt: ' + bad.map((c) => c.id).join(', ') : '') }));
      (d.res.not_judged || []).forEach((t) => body.appendChild(h('p', { class: 'note', text: t })));
      const list = h('ul', { class: 'crit' });
      [...bad, ...crit.filter((c) => c.passed)].forEach((c) => {
        const info = h('span', {}, h('span', { class: 'm', text: c.metric }), h('span', { class: 'd', text: c.id + ' · đo ' + sig(c.value) + ' · giới hạn ' + PP.limit(c.limit) }));
        if (!c.passed && c.first_fail_s != null) {
          const jump = h('button', { class: 'jump', type: 'button', text: 'Tới lần trượt đầu, t = ' + PP.f(c.first_fail_s, 2) + ' s' });
          jump.addEventListener('click', () => seekTime(c.first_fail_s));
          info.appendChild(jump);
        }
        list.appendChild(h('li', { class: c.passed ? 'ok' : 'bad' }, use(c.passed ? 'i-check' : 'i-x'), info));
      });
      body.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Tiêu chí', h('em', { text: 'cả lượt chạy, trượt xếp trước' })), list));
      const tg = h('dl', { class: 'kv' });
      d.res.targets.forEach((t) => tg.appendChild(h('div', {}, h('dt', { text: t.metric }), h('dd', {}, sig(t.value), h('small', { text: t.unit })))));
      body.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Chỉ tiêu hiệu năng', h('em', { text: 'cả lượt chạy' })), tg));
    } else {
      const qpMap = new Map(qpRes.criteria.map((c) => [c.id, c]));
      const qMap = new Map(crit.map((c) => [c.id, c]));
      const allIds = [...new Set([...crit.map((c) => c.id), ...qpRes.criteria.map((c) => c.id)])];
      const merged = allIds.map((id) => ({ id, q: qMap.get(id) || null, qp: qpMap.get(id) || null }));
      const anyFail = (r) => (r.q && !r.q.passed) || (r.qp && !r.qp.passed);
      merged.sort((a, b) => (anyFail(a) ? 0 : 1) - (anyFail(b) ? 0 : 1));
      const badQ = crit.filter((c) => !c.passed).length;
      const badQp = qpRes.criteria.filter((c) => !c.passed).length;
      body.appendChild(h('div', { class: 'sec', style: 'margin-top:12px' },
        h('div', { class: 'case-title', text: `Tiêu chí planner trượt · Q ${badQ} · QP ${badQp}` }),
        h('div', { class: 'dual-pills' }, makeVerdictPill(d.res, 'Quintic'), makeVerdictPill(qpRes, 'QP (MLP)'))));
      body.appendChild(h('div', { class: 'case-sub', text: allIds.length + ' tiêu chí áp dụng cho ca này' }));
      [...(d.res.not_judged || []), ...(qpRes.not_judged || [])].filter((v, i, a) => a.indexOf(v) === i)
        .forEach((t) => body.appendChild(h('p', { class: 'note', text: t })));
      const list = h('ul', { class: 'crit' });
      merged.forEach(({ id, q, qp }) => {
        const ref = q || qp;
        const fail = anyFail({ q, qp });
        const pair = h('span', { class: 'crit-pair' },
          h('span', { class: 'val-q', text: 'Q ' + (q ? sig(q.value) + (q.passed ? ' ✓' : ' ✕') : '—') }),
          h('span', { class: 'val-qp', text: 'QP ' + (qp ? sig(qp.value) + (qp.passed ? ' ✓' : ' ✕') : '—') }));
        const info = h('span', {},
          h('span', { class: 'm', text: ref.metric }),
          h('span', { class: 'd', text: id + ' · giới hạn ' + PP.limit(ref.limit) }),
          pair);
        if (q && !q.passed && q.first_fail_s != null) {
          const jumpQ = h('button', { class: 'jump', type: 'button', text: 'Q trượt lúc t = ' + PP.f(q.first_fail_s, 2) + ' s' });
          jumpQ.addEventListener('click', () => seekTime(q.first_fail_s));
          info.appendChild(jumpQ);
        }
        if (qp && !qp.passed && qp.first_fail_s != null) {
          const jumpQp = h('button', { class: 'jump', type: 'button', text: 'QP trượt lúc t = ' + PP.f(qp.first_fail_s, 2) + ' s' });
          jumpQp.addEventListener('click', () => seekTime(qp.first_fail_s));
          info.appendChild(jumpQp);
        }
        list.appendChild(h('li', { class: fail ? 'bad' : 'ok' }, use(fail ? 'i-x' : 'i-check'), info));
      });
      body.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Tiêu chí', h('em', { text: 'Quintic · QP (MLP)' })), list));
      const tg = h('dl', { class: 'kv dual' });
      const qpTgMap = new Map(qpRes.targets.map((t) => [t.id, t]));
      tg.appendChild(h('div', {}, h('span', { class: 'alg-col', text: '' }),
        h('span', { class: 'alg-col quintic' }, h('i', { class: 'dot quintic' }), 'Q'),
        h('span', { class: 'alg-col qp' }, h('i', { class: 'dot qp' }), 'QP')));
      d.res.targets.forEach((t) => {
        const tqp = qpTgMap.get(t.id);
        tg.appendChild(h('div', {},
          h('dt', { text: t.metric }),
          h('dd', { class: 'val-q' }, sig(t.value), h('small', { text: t.unit })),
          h('dd', { class: 'val-qp' }, tqp ? sig(tqp.value) : '—', h('small', { text: t.unit }))));
      });
      body.appendChild(h('div', { class: 'sec' }, h('h4', {}, 'Chỉ tiêu hiệu năng', h('em', { text: 'cả lượt chạy' })), tg));
    }
    const verTxt = d.planners && d.planners.length > 1
      ? d.planners.map((p) => p.label + ': ' + p.pp).join(' | ')
      : d.pp;
    body.appendChild(h('p', { class: 'note', text: verTxt + '. Thời gian tính là đồng hồ thật của máy, gồm cả adapter SIL (ctypes), đo trong lúc chạy thời gian thực.' }));
    R.resBody.replaceWith(body);
    R.resBody = body;
  }

  const setT = (el, s) => { if (el && el.textContent !== s) el.textContent = s; };
  const flag = (ok, textOk, textNo) => h('span', { class: 'flag ' + (ok ? 'ok' : 'bad') }, use(ok ? 'i-check' : 'i-x'), ok ? textOk : textNo);

  function refreshPill() {
    if (!R.pill) return;
    const d = S.d;
    const dual = Boolean(d && d.res_qp);
    const allPass = d && d.res && d.res.passed && !systemFailed(d.res)
      && (!dual || (d.res_qp.passed && !systemFailed(d.res_qp)));
    const st = S.phase === 'done' ? (allPass ? 'ok' : 'bad') : S.phase === 'stopped' ? 'stop' : S.phase === 'paused' ? 'pause' : S.phase === 'finishing' ? 'run' : 'run';
    const doneTxt = dual
      ? (allPass ? 'Cả hai đạt' : `Q: ${resText(d.res)} · QP: ${resText(d.res_qp)}`)
      : resText(d.res);
    const txt = { ok: dual ? 'Cả hai đạt' : 'Đạt', bad: S.phase === 'done' ? doneTxt : 'Không đạt', stop: 'Đã dừng', pause: 'Tạm dừng', run: S.phase === 'finishing' ? 'Đang chấm' : 'Đang chạy' }[st];
    if (R.pillState === st + txt) return;
    R.pillState = st + txt;
    R.pill.className = 'pill ' + (st === 'pause' || st === 'stop' ? 'idle' : st);
    R.pill.replaceChildren(...(st === 'ok' || st === 'bad' ? [use(st === 'ok' ? 'i-check' : 'i-x'), txt] : st === 'run' ? [h('i', { class: 'live-dot' }), txt] : [txt]));
  }

  function fillStreamReadouts(d, s, k, sr, suffix) {
    const getR = (key) => R[key + suffix];
    const fn = s.fn[k];
    setT(getR('v'), PP.f(s.v[k] * 3.6, 0));
    setT(getR('off'), PP.fs(s.off[k] * 100, 0));
    setT(getR('dl'), PP.f(s.dl[k] * 100, 0));
    setT(getR('dr'), PP.f(s.dr[k] * 100, 0));
    if (getR('dl_dd')) getR('dl_dd').dataset.state = s.dl[k] < 0 ? 'bad' : '';
    if (getR('dr_dd')) getR('dr_dd').dataset.state = s.dr[k] < 0 ? 'bad' : '';
    setT(getR('ay'), PP.f(s.ayf[k], 2));
    setT(getR('st'), PP.fs(s.whl[k] * sr * 180 / Math.PI, 1));

    const phase = fn === 2 ? d.enums.phase[s.lk[k]] : fn === 3 ? d.enums.phase[s.el[k]] : '';
    const fnTxt = PP.FN[fn] + (phase && phase !== 'NONE' ? ' · ' + phase : '');
    const rfn = getR('fn');
    if (rfn && rfn.dataset.v !== fnTxt) {
      rfn.dataset.v = fnTxt;
      rfn.replaceChildren(h('span', { class: 'fn-badge' }, h('i', { class: 'dot ' + PP.FN[fn].toLowerCase() }), fnTxt));
    }
    const pvk = (s.pv[k] ? 1 : 0) + '';
    const rpv = getR('pv');
    if (rpv && rpv.dataset.v !== pvk) {
      rpv.dataset.v = pvk;
      rpv.replaceChildren(flag(!!s.pv[k], 'Có', 'Không'));
    }
    setT(getR('lim'), s.lim[k] ? 'Chạm' + (s.vmax[k] ? ', v_max ' + PP.f(s.vmax[k] * 3.6, 0) + ' km/h' : '') : '—');
    setT(getR('hor'), PP.f(s.hor[k], 2));
    const lc = s.lcc[k], ka = s.ka[k];
    setT(getR('ch'), s.ch[k] == null ? '—' : s.ch[k] === 'LCC' ? 'LCC' : 'LKA/ELK');
    setT(getR('lcm'), lc ? lc.m : '—');
    setT(getR('lcv'), lc ? (lc.v ? 'Có' : 'Không') : '—');
    setT(getR('lcd'), lc ? PP.f(lc.d, 1) : '—');
    setT(getR('lct'), PP.f(s.cl[k], 2));
    setT(getR('kaf'), ka ? ka.f : '—');
    setT(getR('kap'), !ka ? '—' : ka.f === 'ELK' ? ka.el : ka.f === 'LKA' ? ka.lk : 'NONE');
    setT(getR('kav'), ka ? (ka.v ? 'Có' : 'Không') : '—');
    setT(getR('kat'), PP.f(s.ck[k], 2));
  }

  function updateAlgBadge(badgeId, fnId, pvId, d, s, k) {
    const badge = $(badgeId);
    if (!badge) return;
    const fn = s.fn[k];
    const phase = fn === 2 ? d.enums.phase[s.lk[k]] : fn === 3 ? d.enums.phase[s.el[k]] : '';
    const merge = s.merge?.[k];
    const mergeLabel = {PREPARING: 'Chuẩn bị nhập', MERGING: 'Đang nhập làn', BRAKING: 'Đang giảm tốc', STOPPED: 'Đang dừng'};
    const fnEl = $(fnId);
    if (fnEl) {
      fnEl.dataset.fn = PP.FN[fn] || 'NONE';
      setT(fnEl, merge ? mergeLabel[merge.phase] : PP.FN[fn] + (phase && phase !== 'NONE' ? ' · ' + phase : ''));
    }
    setT($(pvId), merge ? (merge.safe ? 'Hành lang đã kiểm' : 'Giảm thiểu rủi ro') : (s.pv[k] ? 'Hợp lệ' : 'Không hợp lệ'));
    badge.classList.toggle('warn', !s.pv[k] || Boolean(merge && !merge.safe));
  }

  function updateSteeringHud(wheelId, rotorId, tagId, tagTextId, d, s, k) {
    const wheel = $(wheelId), rotor = $(rotorId), tag = $(tagId), tagText = $(tagTextId);
    if (!wheel || !rotor || !tag) return;
    const fn = s.fn[k];
    // Ở khung mô phỏng, chiều trái là dương; chiều xoay dương của SVG ngược quy ước đó.
    rotor.setAttribute('transform', `rotate(${-s.steeringAngle[k] * 180 / Math.PI} 24 24)`);
    const systemShare = s.steeringSystemShare[k];
    wheel.style.color = systemShare == null ? '' :
      `color-mix(in srgb, var(--scr-steering-driver), var(--scr-steering-system) ${systemShare * 100}%)`;
    const steeringActive = fn > 0 || Boolean(d.ovr[k]) || systemShare != null || Math.abs(s.steeringAngle[k]) >= 1e-5;
    const steeringSource = !steeringActive ? '' : (fn > 0 && !d.ovr[k] && systemShare !== 0 ? PP.FN[fn] : 'DRIVER');
    tag.hidden = !steeringActive;
    if (steeringActive && tag.dataset.src !== steeringSource) {
      tag.dataset.src = steeringSource;
      setT(tagText, steeringSource === 'DRIVER' ? 'Người lái' : steeringSource);
    }
  }

  function readouts(d, k) {
    const sr = d.veh.sr || 15;
    const t = d.t[k];
    const hasQp = Boolean(d.qp && k < d.qp.off.length);
    fillStreamReadouts(d, d, k, sr, '');
    if (hasQp) fillStreamReadouts(d, d.qp, k, sr, '_qp');

    R.rq_chips.forEach((c, i) => { const st = d.enums.rq[d.rq[k * 3 + i]]; if (c.dataset.s !== st) c.dataset.s = st; });
    const tl = d.tlc[k * 2], te = d.tlc[k * 2 + 1];
    setT(R.tlc, tl != null ? PP.f(tl, 2) + ' (LKA)' : te != null ? PP.f(te, 2) + ' (ELK)' : '—');
    setT(R.view, d.view[k] == null ? '—' : PP.f(d.view[k], 0));
    setT(R.age, d.age[k] == null ? '—' : PP.f(d.age[k], 0));
    const ld = d.lead[k];
    setT(R.lead, !ld ? '—' : ld.c + ' #' + ld.id + ', cách ' + PP.f(ld.gap, 1) + ' m' + (ld.v ? '' : ', không hợp lệ'));

    const nf = d.faults.length;
    R.conds.forEach((c) => c.li.classList.toggle('on', !!d.fa[k * nf + c.i]));

    if (R.sum) {
      if (!hasQp) {
        R.sum[0][0].textContent = PP.f(d.pre.off[k], 0) + ' ' + R.sum[0][2];
        R.sum[1][0].textContent = PP.f(d.pre.dlc[k], 0) + ' ' + R.sum[1][2];
        R.sum[2][0].textContent = PP.f(d.pre.ay[k], 2) + ' ' + R.sum[2][2];
        R.sum[3][0].textContent = PP.f(d.pre.cms[k], 2) + ' ' + R.sum[3][2];
      } else {
        const qp = d.qp;
        R.sum[0][0].textContent = PP.f(d.pre.off[k], 0); R.sum[0][1].textContent = PP.f(qp.pre.off[k], 0);
        R.sum[1][0].textContent = PP.f(d.pre.dlc[k], 0); R.sum[1][1].textContent = PP.f(qp.pre.dlc[k], 0);
        R.sum[2][0].textContent = PP.f(d.pre.ay[k], 2); R.sum[2][1].textContent = PP.f(qp.pre.ay[k], 2);
        R.sum[3][0].textContent = PP.f(d.pre.cms[k], 2); R.sum[3][1].textContent = PP.f(qp.pre.cms[k], 2);
      }
      R.sumT.textContent = 't = ' + PP.f(t, 1) + ' s';
    }

    const chipFn = $('chip-fn'), chipPath = $('chip-path'), hudAlgs = $('hud-algs');
    if (hudAlgs) hudAlgs.hidden = !hasQp;
    if (chipFn) chipFn.hidden = hasQp;
    if (chipPath) chipPath.hidden = hasQp;
    if (hasQp) {
      updateAlgBadge('alg-quintic', 'alg-q-fn', 'alg-q-pv', d, d, k);
      const qpBadge = $('alg-qp');
      if (qpBadge) {
        qpBadge.hidden = false;
        updateAlgBadge('alg-qp', 'alg-qp-fn', 'alg-qp-pv', d, d.qp, k);
      }
    } else if (chipFn && chipPath) {
      const fn = d.fn[k];
      const phase = fn === 2 ? d.enums.phase[d.lk[k]] : fn === 3 ? d.enums.phase[d.el[k]] : '';
      const merge = d.merge?.[k];
      const mergeLabel = {PREPARING: 'Chuẩn bị nhập', MERGING: 'Đang nhập làn', BRAKING: 'Đang giảm tốc', STOPPED: 'Đang dừng'};
      if (chipFn.dataset.fn !== PP.FN[fn]) chipFn.dataset.fn = PP.FN[fn];
      setT($('chip-fn-t'), merge ? mergeLabel[merge.phase] : PP.FN[fn]);
      setT($('chip-fn-s'), merge ? '' : phase && phase !== 'NONE' ? phase : '');
      setT($('chip-path-t'), merge ? (merge.safe ? 'Hành lang đã kiểm' : 'Giảm thiểu rủi ro') : (d.pv[k] ? 'Path hợp lệ' : 'Path không hợp lệ'));
      chipPath.classList.toggle('warn', !d.pv[k] || Boolean(merge && !merge.safe));
    }

    const hudBl = document.querySelector('.hud-bl');
    if (hudBl) hudBl.classList.toggle('dual', hasQp);
    const qCap = $('hud-steering-q-cap');
    if (qCap) qCap.hidden = !hasQp;
    const qpWrap = $('hud-steering-qp-wrap');
    if (qpWrap) qpWrap.hidden = !hasQp;

    updateSteeringHud('hud-steering', 'hud-steering-rotor', 'hud-steering-tag', 'hud-steering-tag-t', d, d, k);
    if (hasQp) updateSteeringHud('hud-steering-qp', 'hud-steering-rotor-qp', 'hud-steering-tag-qp', 'hud-steering-tag-qp-t', d, d.qp, k);

    setT($('hud-v'), PP.f(d.v[k] * 3.6, 0));
    const dualSub = $('hud-dual-sub');
    if (dualSub) {
      dualSub.hidden = !hasQp;
      if (hasQp) {
        const qAng = PP.fs(d.whl[k] * sr * 180 / Math.PI, 1);
        const qpAng = PP.fs(d.qp.whl[k] * sr * 180 / Math.PI, 1);
        const vQ = Math.round(d.v[k] * 3.6), vQp = Math.round(d.qp.v[k] * 3.6);
        dualSub.replaceChildren(...[
          h('span', { text: `Vô lăng Q: ${qAng}° · QP: ${qpAng}°` }),
          Math.abs(vQ - vQp) >= 1 ? h('span', { text: `Tốc độ Q: ${vQ} · QP: ${vQp} km/h` }) : null,
        ].filter(Boolean));
      }
    }
    const act = [];
    for (let i = 0; i < nf; i++) if (d.fa[k * nf + i]) act.push(d.faults[i].short);
    $('fault-flag').classList.toggle('on', act.length > 0);
    setT($('fault-flag-t'), act.join(' · '));
    if (d.jn) signalLines(d, k);
    const br = $('hud-br');
    if (br.dataset.k !== String(k)) {
      const mInfo = d.merge?.[k] || (hasQp && d.qp.merge?.[k]);
      br.replaceChildren(...[
        h('div', { text: 'Tầm nhìn lane model ' + (d.view[k] == null ? '—' : PP.f(d.view[k], 0) + ' m') }),
        h('div', { text: 'Quỹ đạo ' + PP.f(d.hor[k], 1) + ' s, 31 điểm' }),
        mInfo ? h('div', { text: 'Gia tốc dọc ' + PP.f(mInfo.accel, 2) + ' m/s²' }) : null,
        (d.alt[k] || (hasQp && d.qp.alt[k])) ? h('div', { text: hasQp ? 'Nét đứt cùng màu: path chưa được chọn' : 'Nét đứt: path của planner không được chọn' }) : null,
        hasQp ? h('div', { class: 'key' }, 'Quintic', h('i', { class: 'alg-quintic' })) : null,
        hasQp ? h('div', { class: 'key' }, 'QP (MLP)', h('i', { class: 'alg-qp' })) : null,
        h('div', { class: 'key' }, 'vạch thật (truth)', h('i')),
        h('div', { class: 'key' }, 'lane model planner nhận', h('i', { class: 'lm' })),
      ].filter(Boolean));
      br.dataset.k = String(k);
    }
  }

  function frame() {
    const d = S.d;
    if (!d || !d.n) { setRunState(); return; }
    const k = S.review != null ? Math.min(S.review, d.n - 1) : d.n - 1;
    PP.scene.render(d, k);
    PP.charts.setCursor(k);
    if (k !== S.lastK) { readouts(d, k); S.lastK = k; }
    const sc = $('scrub');
    if (sc.disabled || document.activeElement !== sc) sc.value = String(d.t[k]);
    $('clock').replaceChildren(h('b', { text: PP.f(d.t[k], 1) }), ' / ' + PP.f(d.dur, 1) + ' s');
    setRunState();
  }

  // Bộ định giờ dự phòng cập nhật khi tab ẩn làm requestAnimationFrame ngừng chạy.
  let lastRaf = performance.now();
  function loop() {
    lastRaf = performance.now();
    if (S.dirty) { S.dirty = false; frame(); }
    requestAnimationFrame(loop);
  }
  setInterval(() => {
    if (S.dirty && performance.now() - lastRaf > 250) { S.dirty = false; frame(); }
  }, 100);

  $('run').addEventListener('click', (e) => { start(); if (e.detail) e.currentTarget.blur(); });
  $('pause').addEventListener('click', (e) => { togglePause(); if (e.detail) e.currentTarget.blur(); });
  $('stop').addEventListener('click', (e) => { stop(); if (e.detail) e.currentTarget.blur(); });
  $('scrub').addEventListener('input', (e) => {
    const d = S.d;
    if (d) seek(Math.round((parseFloat(e.target.value) - d.t[0]) / d.dt));
  });
  $('rate').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    S.rate = parseFloat(b.dataset.r);
    [...$('rate').children].forEach((x) => x.setAttribute('aria-checked', String(x === b)));
    if (S.phase === 'running' || S.phase === 'paused') control({ cmd: 'rate', value: S.rate });
    setRunState();
    if (e.detail) b.blur();
  });
  $('view').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    [...$('view').children].forEach((x) => x.setAttribute('aria-checked', String(x === b)));
    PP.charts.setMode(b.dataset.v);
    S.dirty = true; S.lastK = -1;
    if (e.detail) b.blur();
  });
  const tabs = { live: [$('tab-live'), $('pane-live')], res: [$('tab-res'), $('pane-res')] };
  Object.entries(tabs).forEach(([name, [btn]]) => btn.addEventListener('click', (e) => {
    Object.entries(tabs).forEach(([n, [b, p]]) => { b.setAttribute('aria-selected', String(n === name)); p.hidden = n !== name; });
    if (e.detail) btn.blur();
  }));

  document.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = e.target.tagName;
    if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
    if (e.key === ' ' && tag === 'BUTTON') return;
    if (e.key === ' ') { e.preventDefault(); togglePause(); }
    else if (e.key === 'ArrowRight' && S.review != null) seek(S.review + (e.shiftKey ? 200 : 20));
    else if (e.key === 'ArrowLeft' && ['paused', 'done', 'stopped'].includes(S.phase) && S.d) seek((S.review != null ? S.review : S.d.n - 1) - (e.shiftKey ? 200 : 20));
  });

  window.addEventListener('pagehide', () => { if (S.ac) S.ac.abort(); });

  function themeIcon() {
    const dark = document.documentElement.dataset.theme === 'dark' ||
      (!document.documentElement.dataset.theme && window.matchMedia('(prefers-color-scheme: dark)').matches);
    document.querySelector('#theme-ico use').setAttribute('href', dark ? '#i-sun' : '#i-moon');
    return dark;
  }
  $('theme').addEventListener('click', (e) => {
    const dark = themeIcon();
    const next = dark ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('pp-theme', next); } catch (err) {   }
    themeIcon();
    PP.scene.readColors();
    PP.charts.resize();
    S.dirty = true;
    if (e.detail) e.currentTarget.blur();
  });
  if (window.matchMedia) window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { themeIcon(); PP.scene.readColors(); S.dirty = true; });

  async function boot() {
    themeIcon();
    resetPanels();
    PP.scene.resize();
    PP.scene.clear();
    requestAnimationFrame(loop);
    if (location.protocol === 'file:') {
      setPhase('error', 'Trang cần server để chạy planner thật. Chạy: python3 -m workbench.server rồi mở http://127.0.0.1:8793/');
      $('run').disabled = true;
      return;
    }
    try {
      const r = await apiFetch('catalog');
      if (!r.ok) {
        let detail = '';
        try { detail = (await r.json()).error || ''; } catch (err) {   }
        throw new Error(detail || 'HTTP ' + r.status);
      }
      S.cat = await r.json();
      if (document.documentElement.lang === 'en') {
        S.cat.faults.forEach((fault) => {
          const entries = window.PP_FAULTS_EN[fault.id];
          if (!entries) return;
          fault.title = entries[0];
          fault.levels.forEach((level) => {
            const index = level.id.charCodeAt(0) - 96;
            const suffix = level.desc.match(/ \([^()]*\)$/);
            if (entries[index]) level.desc = entries[index] + (suffix && /(?:fault_|count|value|lines)/.test(suffix[0]) ? suffix[0] : '');
          });
        });
        S.cat.combos.forEach((combo) => { if (combo.id === 'G01') combo.title = 'Rainy night'; });
        S.cat.scenarios.forEach((sc) => {
          const entries = window.PP_SCENARIOS_EN[sc.sid];
          const index = sc.v.length === 1 ? sc.v.charCodeAt(0) - 97 : -1;
          if (entries && entries[index]) sc.desc = entries[index];
          else if (sc.sid === 'S8' && sc.v === 'late') sc.desc = 'Inject ELK REQUEST after the front tyre has crossed the marking';
          else if (sc.sid === 'S13' && /-elk$/.test(sc.v)) sc.desc = 'S5c, EPS latency ' + ({a:75,b:100,c:150}[sc.v[0]]) + ' ms';
        });
      }
    } catch (e) {
      setPhase('error', 'Không đọc được danh mục từ server (' + e.message + '). Mô phỏng cần máy chủ cục bộ. Chạy: python3 -m workbench.server rồi mở http://127.0.0.1:8793/');
      $('run').disabled = true;
      return;
    }
    buildMenu(S.cat);
    const copyBtn = $('copy-link');
    if (copyBtn) {
      let copyTimer = null;
      copyBtn.addEventListener('click', async () => {
        const url = shareUrl();
        let ok = false;
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(url);
            ok = true;
          }
        } catch (_e) { /* fallback below */ }
        if (!ok) {
          const ta = document.createElement('textarea');
          ta.value = url;
          ta.style.position = 'fixed';
          ta.style.opacity = '0';
          document.body.appendChild(ta);
          ta.select();
          try { ok = document.execCommand('copy'); } catch (_e) { /* ignore */ }
          ta.remove();
        }
        copyBtn.textContent = ok ? 'Đã sao chép link' : url;
        copyBtn.classList.toggle('copied', ok);
        clearTimeout(copyTimer);
        copyTimer = setTimeout(() => {
          copyBtn.textContent = 'Sao chép link';
          copyBtn.classList.remove('copied');
        }, 1600);
      });
    }
    const urlCfg = parseUrlConfig(S.cat);
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(RUN_KEY) || 'null'); } catch (err) {   }
    if (urlCfg.hasAny) {
      S.sel = urlCfg.sel;
    } else if (!document.documentElement.hasAttribute('data-static') && saved && saved.run && saved.sel) {
      S.sel = saved.sel;
    } else {
      S.sel = defaultSel();
    }
    filterScen();
    syncMenu(true);
    setPhase('idle');
    if (urlCfg.autoRun) start();
    else if (saved && saved.run && !document.documentElement.hasAttribute('data-static')) resume(saved.run);
  }

  window.addEventListener('pp-wasm-status', () => {
    if (S.phase === 'idle' || S.phase === 'connecting') {
      const st = window.PP_STATIC_STATUS ? window.PP_STATIC_STATUS() : null;
      if (st) {
        if (S.phase === 'connecting') $('screen-msg').textContent = st.text;
        else if (S.phase === 'idle') {
          $('screen-msg').textContent = st.error
            ? 'Lỗi nạp WASM: ' + st.error
            : st.ready
              ? 'Planner WASM đã sẵn sàng. Chọn tình huống và lỗi ở bên trái, rồi bấm Chạy planner.'
              : 'Đang nạp sẵn planner WASM ngầm — bạn có thể chọn kịch bản ngay lúc này.';
        }
      }
      setRunState();
    }
  });

  async function resume(runId) {
    try {
      const r = await apiFetch('runs/' + runId);
      const st = r.ok ? await r.json() : null;
      if (!st || !ACTIVE.includes(st.state)) { forget(); return; }
    } catch (err) { return; }
    S.run = runId; S.seq = 0; S.ended = false;
    const id = ++S.runId;
    setPhase('connecting');
    follow(id);
  }
  const booted = boot();
  PP.sim = { play: async (runId, t) => { await booted; if (S.cat) await play(runId, t); } };
})();
