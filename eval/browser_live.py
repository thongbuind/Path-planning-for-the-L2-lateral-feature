"""Worker chạy SIL từng chu kỳ 25 ms trong trình duyệt (Pyodide + WASM), tái sử dụng sim và eval."""

from __future__ import annotations

import math
import sys
import time
import types
from typing import Any

import numpy as np


def butter_lowpass_sos(order: int, cutoff_hz: float, *, btype: str = "low", fs: float = 2.0, output: str = "sos") -> np.ndarray:
    """Bộ lọc lowpass Butterworth thuần NumPy, tương đương scipy.signal.butter(..., output='sos')."""
    if btype != "low" or output != "sos":
        raise ValueError("Chỉ hỗ trợ lowpass với output='sos'")
    if order <= 0:
        raise ValueError("Bậc bộ lọc phải dương")
    wn = float(cutoff_hz) / (0.5 * float(fs))
    if not (0.0 < wn < 1.0):
        raise ValueError(f"Tần số cắt chuẩn hóa ngoài (0, 1): {wn}")

    # Cực nguyên mẫu Butterworth analog (scipy.signal.buttap).
    m = np.arange(-order + 1, order, 2, dtype=float)
    poles_a = -np.exp(1j * np.pi * m / (2.0 * order))

    # Biến đổi song tuyến (fs_proto = 2.0 -> 2 * fs_proto = 4.0).
    fs_proto = 2.0
    warped = 2.0 * fs_proto * math.tan(math.pi * wn / 2.0)
    poles_scaled = poles_a * warped
    gain_scaled = warped ** order

    c = 2.0 * fs_proto
    poles_d = (c + poles_scaled) / (c - poles_scaled)
    gain_d = float(np.real(gain_scaled / np.prod(c - poles_scaled)))

    # Ghép các cặp cực liên hợp (hoặc cực thực lẻ) thành các tầng bậc 2 (zpk2sos).
    used = np.zeros(len(poles_d), dtype=bool)
    pairs: list[list[complex]] = []
    for i in range(len(poles_d)):
        if used[i]:
            continue
        p = poles_d[i]
        used[i] = True
        if abs(p.imag) < 1e-12:
            partner = None
            for j in range(i + 1, len(poles_d)):
                if not used[j] and abs(poles_d[j].imag) < 1e-12:
                    partner = poles_d[j]
                    used[j] = True
                    break
            pairs.append([p] if partner is None else [p, partner])
        else:
            j = int(np.argmin(np.where(used, np.inf, np.abs(poles_d - np.conj(p)))))
            used[j] = True
            pairs.append([p, poles_d[j]])

    # Sắp xếp từ cực xa vòng đơn vị tới gần vòng đơn vị nhất (ổn định số học).
    pairs.sort(key=lambda grp: min(abs(1.0 - abs(z)) for z in grp), reverse=True)

    sos = np.zeros((len(pairs), 6), dtype=float)
    for idx, grp in enumerate(pairs):
        if len(grp) == 2:
            b = np.array([1.0, 2.0, 1.0], dtype=float)
            a = np.real(np.poly(grp))
        else:
            b = np.array([1.0, 1.0, 0.0], dtype=float)
            a = np.array([1.0, -float(np.real(grp[0])), 0.0], dtype=float)
        sos[idx, :3] = b
        sos[idx, 3:] = a
    sos[0, :3] *= gain_d
    return sos


def sosfilt_zi_np(sos: np.ndarray) -> np.ndarray:
    """Trạng thái khởi tạo đáp ứng bước đơn vị cho sosfilt (Direct Form II Transposed)."""
    sos = np.asarray(sos, dtype=float)
    n_sections = sos.shape[0]
    zi = np.zeros((n_sections, 2), dtype=float)
    scale = 1.0
    for s in range(n_sections):
        b0, b1, b2, a0, a1, a2 = sos[s]
        b0, b1, b2 = b0 / a0, b1 / a0, b2 / a0
        a1, a2 = a1 / a0, a2 / a0
        dc_gain = (b0 + b1 + b2) / (1.0 + a1 + a2)
        zi[s, 0] = (dc_gain - b0) * scale
        zi[s, 1] = (b2 - a2 * dc_gain) * scale
        scale *= dc_gain
    return zi


def sosfilt_np(sos: np.ndarray, x: Any, zi: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray] | np.ndarray:
    """Lọc tín hiệu 1D qua các tầng SOS theo cấu trúc Direct Form II Transposed."""
    sos = np.asarray(sos, dtype=float)
    arr = np.asarray(x, dtype=float)
    n_sections = sos.shape[0]
    state = np.zeros((n_sections, 2), dtype=float) if zi is None else np.array(zi, dtype=float, copy=True)

    y = arr.copy()
    for s in range(n_sections):
        b0, b1, b2, a0, a1, a2 = sos[s]
        b0, b1, b2 = b0 / a0, b1 / a0, b2 / a0
        a1, a2 = a1 / a0, a2 / a0
        z0 = float(state[s, 0])
        z1 = float(state[s, 1])
        out = np.empty_like(y)
        for i in range(len(y)):
            xi = float(y[i])
            yi = b0 * xi + z0
            z0 = b1 * xi - a1 * yi + z1
            z1 = b2 * xi - a2 * yi
            out[i] = yi
        state[s, 0] = z0
        state[s, 1] = z1
        y = out

    return (y, state) if zi is not None else y


def install_multiprocessing_shim() -> bool:
    """Cài stub cho ProcessPoolExecutor/multiprocessing khi chạy trong Pyodide (thiếu _multiprocessing)."""
    try:
        import _multiprocessing  # noqa: F401
        return False
    except ImportError:
        pass

    import concurrent.futures

    class _BrowserProcessPoolExecutor:
        def __init__(self, *args, **kwargs):
            raise NotImplementedError("ProcessPoolExecutor không khả dụng trong trình duyệt")

    proc_mod = types.ModuleType("concurrent.futures.process")
    proc_mod.ProcessPoolExecutor = _BrowserProcessPoolExecutor
    sys.modules["concurrent.futures.process"] = proc_mod
    concurrent.futures.process = proc_mod

    if sys.modules.get("multiprocessing") is None:
        mp_mod = types.ModuleType("multiprocessing")
        mp_queues = types.ModuleType("multiprocessing.queues")
        mp_queues.Queue = object
        mp_mod.queues = mp_queues
        sys.modules["multiprocessing"] = mp_mod
        sys.modules["multiprocessing.queues"] = mp_queues
    return True


def install_time_shim() -> bool:
    """Bổ sung time.thread_time_ns/thread_time khi chạy trong Pyodide (không có thread clock)."""
    changed = False
    if not hasattr(time, "thread_time_ns"):
        time.thread_time_ns = time.perf_counter_ns
        changed = True
    if not hasattr(time, "thread_time"):
        time.thread_time = time.perf_counter
        changed = True
    return changed


def install_scipy_shim() -> bool:
    """Cài các shim cho môi trường Pyodide: time, multiprocessing và scipy.signal thuần NumPy."""
    install_time_shim()
    install_multiprocessing_shim()
    try:
        import scipy.signal  # noqa: F401
        return False
    except ImportError:
        pass

    scipy_mod = types.ModuleType("scipy")
    signal_mod = types.ModuleType("scipy.signal")
    signal_mod.butter = butter_lowpass_sos
    signal_mod.sosfilt = sosfilt_np
    signal_mod.sosfilt_zi = sosfilt_zi_np
    scipy_mod.signal = signal_mod
    sys.modules["scipy"] = scipy_mod
    sys.modules["scipy.signal"] = signal_mod
    return True


def install_browser_shims() -> None:
    install_time_shim()
    install_multiprocessing_shim()
    install_scipy_shim()


def catalog(planner: Any) -> dict[str, Any]:
    """Lấy danh mục kịch bản, lỗi tiêm và xe, gắn phiên bản planner WASM."""
    from eval import live

    cat = live.catalog()
    cat["pp"] = planner.version()
    return live.sanitize(cat)


class BrowserRunSession:
    """Phiên chạy SIL tăng dần từng chu kỳ 25 ms để UI trình duyệt không bị treo."""

    def __init__(self, cfg: dict[str, Any], planner: Any, run_id: str) -> None:
        from interfaces import PLANNER_PERIOD_US
        from eval import case, live

        self.run_id = run_id
        self.planner = planner
        self.cfg = cfg
        self.seed = int(cfg.get("seed", 1))
        self.recipe = live.recipe_from_config(cfg)
        self.scenario = case.resolve(self.recipe)
        self.doc = case.document(self.recipe, self.scenario)
        self._period_us = PLANNER_PERIOD_US
        self._pending: list[dict[str, Any]] = []
        self._manual_view: list[float | None] = [None]

        self.harness = live.make_harness(self.scenario, planner, self.seed, emit=self._pending.append, pace=None)
        original_limits = self.harness.lane_faults.view_limits

        def web_view_limits(stamp_us: int):
            limits = original_limits(stamp_us)
            value = self._manual_view[0]
            return limits if value is None else tuple(value if x is None else min(x, value) for x in limits)

        self.harness.lane_faults.view_limits = web_view_limits
        self.end_us = round(self.scenario.duration_s * 1e6)
        self.init_msg = live.sanitize(live.init_message(self.harness, self.recipe, planner, self.seed))

    def set_lane_view(self, value: float) -> dict[str, Any] | None:
        val = float(value)
        if not (5.0 <= val <= 120.0):
            return None
        self._manual_view[0] = val
        return {"type": "manual_lane_view", "time_s": self.harness.scheduler.now_us * 1e-6, "value": val}

    def step_cycle(self) -> tuple[list[dict[str, Any]], bool]:
        from eval import live

        self._pending.clear()
        target = min(self.end_us, self.harness.scheduler.now_us + self._period_us)
        self.harness.scheduler.run_until(target)
        frames = [live.sanitize(item) for item in self._pending]
        self._pending.clear()
        return frames, self.harness.scheduler.now_us >= self.end_us

    def finish(self) -> dict[str, Any]:
        from eval import checksum, differential, live, metrics

        log = self.harness.run()
        result = metrics.evaluate(log)
        result.criteria.extend(differential.criteria(self.harness.scenario, log, self.planner, self.seed))
        done = live.sanitize(live.done_message(result))
        evaluation = live.sanitize(result.to_dict())
        return {
            "done": done,
            "evaluation": evaluation,
            "case_hash": self.doc["case_hash"],
            "behavior_checksum": checksum.behavior_checksum(log),
            "recipe": live.sanitize(self.recipe),
            "pp_version": self.planner.version(),
        }
