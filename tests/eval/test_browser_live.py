import ctypes
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from scipy import signal

from adapters.sil import pp_ctypes
from adapters.sil.sil_planner import IncompatibleLibrary, PlannerLibraries
from adapters.sil.wasm_planner import WasmPlannerLibraries
from eval import browser_live, case, checksum, live, metrics


def test_numpy_butter_shim_matches_scipy():
    rng = np.random.default_rng(42)
    x = np.sin(np.linspace(0.0, 12.0, 600)) + 0.15 * rng.normal(size=600) + 1.8

    for fs in (1000.0, 40.0):
        sos_ref = signal.butter(metrics.R79_FILTER_ORDER, metrics.R79_FILTER_HZ, btype="low", fs=fs, output="sos")
        sos_np = browser_live.butter_lowpass_sos(metrics.R79_FILTER_ORDER, metrics.R79_FILTER_HZ, btype="low", fs=fs, output="sos")
        assert np.allclose(sos_np, sos_ref, atol=1e-12, rtol=1e-12)

        zi_ref = signal.sosfilt_zi(sos_ref)
        zi_np = browser_live.sosfilt_zi_np(sos_np)
        assert np.allclose(zi_np, zi_ref, atol=1e-10, rtol=1e-10)

        y_ref, zf_ref = signal.sosfilt(sos_ref, x, zi=zi_ref * x[0])
        y_np, zf_np = browser_live.sosfilt_np(sos_np, x, zi=zi_np * x[0])
        assert np.allclose(y_np, y_ref, atol=1e-10, rtol=1e-10)
        assert np.allclose(zf_np, zf_ref, atol=1e-10, rtol=1e-10)

        # Kiểm tra lọc cuốn theo từng đoạn 25 mẫu như eval.live.LiveView.frame.
        zi_s_ref = zi_ref * x[0]
        zi_s_np = zi_np * x[0]
        chunks_ref, chunks_np = [], []
        for k in range(0, len(x), 25):
            yr, zi_s_ref = signal.sosfilt(sos_ref, x[k:k + 25], zi=zi_s_ref)
            yn, zi_s_np = browser_live.sosfilt_np(sos_np, x[k:k + 25], zi=zi_s_np)
            chunks_ref.append(yr)
            chunks_np.append(yn)
        assert np.allclose(np.concatenate(chunks_np), np.concatenate(chunks_ref), atol=1e-10, rtol=1e-10)


def test_install_time_shim_provides_thread_time_ns(monkeypatch):
    import time

    monkeypatch.delattr(time, "thread_time_ns", raising=False)
    monkeypatch.delattr(time, "thread_time", raising=False)
    assert browser_live.install_time_shim() is True
    assert time.thread_time_ns is time.perf_counter_ns
    assert time.thread_time is time.perf_counter
    assert isinstance(time.thread_time_ns(), int)


def test_install_multiprocessing_shim_allows_sweep_import(monkeypatch):
    monkeypatch.setitem(sys.modules, "_multiprocessing", None)
    monkeypatch.setitem(sys.modules, "multiprocessing", None)
    monkeypatch.setitem(sys.modules, "multiprocessing.queues", None)
    monkeypatch.setitem(sys.modules, "concurrent.futures.process", None)
    assert browser_live.install_multiprocessing_shim() is True
    from concurrent.futures import ProcessPoolExecutor

    with pytest.raises(NotImplementedError):
        ProcessPoolExecutor()


def test_install_scipy_shim_uses_numpy_when_scipy_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "scipy", None)
    monkeypatch.setitem(sys.modules, "scipy.signal", None)
    assert browser_live.install_scipy_shim() is True
    import scipy.signal as shimmed

    sos = shimmed.butter(4, 0.5, btype="low", fs=1000.0, output="sos")
    zi = shimmed.sosfilt_zi(sos) * 0.5
    y, _ = shimmed.sosfilt(sos, np.ones(50) * 0.5, zi=zi)
    assert np.allclose(y, 0.5, atol=1e-10)


class _NativeWasmMockBackend:
    """Giả lập bridge WASM dựa trên thư viện native để kiểm tra marshaling và ABI."""

    def __init__(self, libs: PlannerLibraries) -> None:
        self._libs = dict(zip(("lcc", "lkaelk"), libs.load()))
        self._allocs: dict[int, ctypes.Array] = {}
        self._next_ptr = 1

    def sizes(self) -> list[int]:
        return [
            ctypes.sizeof(pp_ctypes.VehicleConfigC),
            ctypes.sizeof(pp_ctypes.LccInputsC),
            ctypes.sizeof(pp_ctypes.LccOutputsC),
            ctypes.sizeof(pp_ctypes.LkaElkInputsC),
            ctypes.sizeof(pp_ctypes.LkaElkOutputsC),
            ctypes.sizeof(pp_ctypes.EgoMotionRequestC),
            ctypes.sizeof(pp_ctypes.EgoMotionResponseC),
        ]

    def version(self, family: str) -> str:
        prefix = "pp_lcc" if family == "lcc" else "pp_lkaelk"
        return getattr(self._libs[family], f"{prefix}_version")().decode("ascii")

    def state_size(self, family: str) -> int:
        prefix = "pp_lcc" if family == "lcc" else "pp_lkaelk"
        return int(getattr(self._libs[family], f"{prefix}_state_size")())

    def alloc(self, size: int) -> int:
        ptr = self._next_ptr
        self._next_ptr += 1
        words = (size + 7) // 8
        self._allocs[ptr] = (ctypes.c_uint64 * words)()
        return ptr

    def free(self, ptr: int) -> None:
        self._allocs.pop(ptr, None)

    def init(self, family: str, state_ptr: int, state_size: int, cfg_bytes: bytes | None) -> int:
        prefix = "pp_lcc" if family == "lcc" else "pp_lkaelk"
        state = self._allocs[state_ptr]
        if cfg_bytes is None:
            return int(getattr(self._libs[family], f"{prefix}_init")(state, state_size, None))
        cfg = pp_ctypes.VehicleConfigC.from_buffer_copy(cfg_bytes)
        return int(getattr(self._libs[family], f"{prefix}_init")(state, state_size, ctypes.byref(cfg)))

    def step(self, family: str, state_ptr: int, in_bytes: bytes, ego_cb) -> bytes:
        prefix = "pp_lcc" if family == "lcc" else "pp_lkaelk"
        in_cls = pp_ctypes.LccInputsC if family == "lcc" else pp_ctypes.LkaElkInputsC
        out_cls = pp_ctypes.LccOutputsC if family == "lcc" else pp_ctypes.LkaElkOutputsC
        in_c = in_cls.from_buffer_copy(in_bytes)
        out_c = out_cls()

        cb_type = ctypes.CFUNCTYPE(
            None,
            ctypes.c_void_p,
            ctypes.POINTER(pp_ctypes.EgoMotionRequestC),
            ctypes.POINTER(pp_ctypes.EgoMotionResponseC),
        )

        def trampoline(_ctx, req_ptr, resp_ptr):
            req_bytes = bytes(ctypes.string_at(req_ptr, ctypes.sizeof(pp_ctypes.EgoMotionRequestC)))
            resp_bytes = ego_cb(req_bytes)
            ctypes.memmove(resp_ptr, resp_bytes, ctypes.sizeof(pp_ctypes.EgoMotionResponseC))

        cb = cb_type(trampoline)
        getattr(self._libs[family], f"{prefix}_step")(
            self._allocs[state_ptr], ctypes.byref(in_c), cb, None, ctypes.byref(out_c)
        )
        return bytes(out_c)


def _has_native_planner() -> bool:
    libs = PlannerLibraries.default()
    return libs.lcc.is_file() and libs.lka_elk.is_file()


@pytest.mark.skipif(not _has_native_planner(), reason="Chưa build thư viện planner native trong build/planner")
def test_wasm_abi_mismatch_raises():
    backend = _NativeWasmMockBackend(PlannerLibraries.default())
    bad_sizes = backend.sizes()
    bad_sizes[1] += 4
    backend.sizes = lambda: bad_sizes  # type: ignore[method-assign]
    with pytest.raises(IncompatibleLibrary):
        WasmPlannerLibraries(backend)


@pytest.mark.skipif(not _has_native_planner(), reason="Chưa build thư viện planner native trong build/planner")
def test_browser_run_session_matches_live_determinism():
    native_libs = PlannerLibraries.default()
    wasm_libs = WasmPlannerLibraries(_NativeWasmMockBackend(native_libs))
    cfg = {"scenario": {"sid": "S1", "v": "a"}, "faults": [], "vehicle": "VP-0", "seed": 1}

    recipe = live.recipe_from_config(cfg)
    sc = case.resolve(recipe)
    ref_log = live.simulate(sc, native_libs, 1)
    ref_sum = checksum.behavior_checksum(ref_log)
    ref_eval = metrics.evaluate(ref_log).to_dict()

    session = browser_live.BrowserRunSession(cfg, wasm_libs, "test-run")
    assert session.init_msg["type"] == "init"
    frames = []
    done = False
    while not done:
        step_frames, done = session.step_cycle()
        frames.extend(step_frames)
    fin = session.finish()

    assert len(frames) == len(ref_log.cycles)
    assert fin["behavior_checksum"] == ref_sum
    assert fin["evaluation"]["passed"] == ref_eval["passed"]
    assert session.set_lane_view(25.0)["value"] == 25.0
    assert session.set_lane_view(2.0) is None


@pytest.mark.skipif(
    not (PlannerLibraries.quintic().is_built() and PlannerLibraries.qp().is_built()),
    reason="Chưa build đủ Quintic và QP trong build/planner_ver_{Quintic,QP}",
)
def test_browser_run_session_dual_quintic_and_qp():
    q_libs = WasmPlannerLibraries(_NativeWasmMockBackend(PlannerLibraries.quintic()))
    qp_libs = WasmPlannerLibraries(_NativeWasmMockBackend(PlannerLibraries.qp()))
    cat = browser_live.catalog(q_libs, qp_libs)
    assert [p["id"] for p in cat["planners"]] == ["quintic", "qp"]

    cfg = {"scenario": {"sid": "S1", "v": "a"}, "faults": [], "vehicle": "VP-0", "seed": 1}
    session = browser_live.BrowserRunSession(cfg, q_libs, "test-dual", planner_qp=qp_libs)
    assert [p["id"] for p in session.init_msg["planners"]] == ["quintic", "qp"]
    frames = []
    done = False
    while not done:
        step_frames, done = session.step_cycle()
        frames.extend(step_frames)
    fin = session.finish()
    assert frames and all("qp" in f and "traj" in f["qp"] for f in frames)
    assert "res_qp" in fin["done"]
    assert fin["behavior_checksum_qp"]
    assert fin["evaluation_qp"]["criteria"]


@pytest.mark.skipif(
    not (PlannerLibraries.quintic().is_built() and PlannerLibraries.qp().is_built()),
    reason="Chưa build đủ thư viện Quintic và QP",
)
def test_browser_run_session_pure_lka_runs_single_quintic():
    q_libs = WasmPlannerLibraries(_NativeWasmMockBackend(PlannerLibraries.quintic()))
    qp_libs = WasmPlannerLibraries(_NativeWasmMockBackend(PlannerLibraries.qp()))
    cfg = {"scenario": {"sid": "S4", "v": "a"}, "faults": [], "vehicle": "VP-0", "seed": 1}
    session = browser_live.BrowserRunSession(cfg, q_libs, "test-lka-single", planner_qp=qp_libs)
    assert [p["id"] for p in session.init_msg["planners"]] == ["quintic"]
    frames = []
    done = False
    while not done:
        step_frames, done = session.step_cycle()
        frames.extend(step_frames)
    fin = session.finish()
    assert frames and all("qp" not in f for f in frames)
    assert "res_qp" not in fin["done"]
    assert "behavior_checksum_qp" not in fin
    assert "evaluation_qp" not in fin


@pytest.mark.skipif(not _has_native_planner(), reason="Chưa build thư viện planner native trong build/planner")
def test_isolated_browser_bundle_runs_full_session(tmp_path):
    """Giải nén py-bundle.zip vào thư mục tách biệt ngoài repo và chạy trọn catalog + S1/c + S44/b."""
    from tools.pack_browser_bundle import pack_bundle

    zip_path = tmp_path / "py-bundle.zip"
    pack_bundle(zip_path)
    app_dir = tmp_path / "app"
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(app_dir)

    script = """
import os, sys, time
for attr in ("thread_time_ns", "thread_time"):
    if hasattr(time, attr):
        delattr(time, attr)
for mod in (
    "scipy", "scipy.signal",
    "_multiprocessing", "multiprocessing", "multiprocessing.queues", "concurrent.futures.process",
    "fcntl", "resource", "termios", "curses", "pwd", "grp", "syslog", "sqlite3", "ssl", "tkinter",
):
    sys.modules[mod] = None
app = os.getcwd()
sys.path[:] = [app] + [p for p in sys.path if "g1-path-planning" not in p]

from eval.browser_live import install_scipy_shim, catalog, BrowserRunSession
from adapters.sil.sil_planner import PlannerLibraries

assert install_scipy_shim() is True
planner = PlannerLibraries.default()
cat = catalog(planner)
assert len(cat["scenarios"]) > 0

for cfg in (
    {"scenario": {"sid": "S1", "v": "c"}, "faults": [["F01", "c"], ["F04", "a"]], "vehicle": "VP-0", "seed": 1},
    {"scenario": {"sid": "S44", "v": "b"}, "faults": [], "vehicle": "VP-0", "seed": 1},
):
    s = BrowserRunSession(cfg, planner, "iso")
    done = False
    frames = 0
    while not done:
        f, done = s.step_cycle()
        frames += len(f)
    fin = s.finish()
    assert frames > 0
    assert fin["behavior_checksum"]
    assert fin["done"]["res"]["criteria"]
print("ISOLATED_BUNDLE_OK")
"""
    env = dict(os.environ)
    env["PP_PLANNER_LIB"] = str(PlannerLibraries.default().location)
    env.pop("PYTHONPATH", None)
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=app_dir,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "ISOLATED_BUNDLE_OK" in proc.stdout
