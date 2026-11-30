"""Adapter SIL chạy planner biên dịch WebAssembly (adapters/wasm/pp_wasm_bridge.c)."""

from __future__ import annotations

import ctypes
from typing import Any, Callable

from adapters.sil import pp_ctypes
from adapters.sil.convert import from_c, to_c
from adapters.sil.sil_planner import (
    FAMILIES,
    LCC,
    LKAELK,
    STATE_ALIGNMENT,
    Family,
    IncompatibleLibrary,
)
from interfaces import (
    EgoMotionQuery,
    InitResult,
    LccInputs,
    LccOutputs,
    LkaElkInputs,
    LkaElkOutputs,
    PlannerSet,
    VehicleConfig,
)

_EXPECTED_SIZES = (
    ("pp_vehicle_config_t", ctypes.sizeof(pp_ctypes.VehicleConfigC)),
    ("pp_lcc_inputs_t", ctypes.sizeof(pp_ctypes.LccInputsC)),
    ("pp_lcc_outputs_t", ctypes.sizeof(pp_ctypes.LccOutputsC)),
    ("pp_lka_elk_inputs_t", ctypes.sizeof(pp_ctypes.LkaElkInputsC)),
    ("pp_lka_elk_outputs_t", ctypes.sizeof(pp_ctypes.LkaElkOutputsC)),
    ("pp_ego_motion_request_t", ctypes.sizeof(pp_ctypes.EgoMotionRequestC)),
    ("pp_ego_motion_response_t", ctypes.sizeof(pp_ctypes.EgoMotionResponseC)),
)


def _as_bytes(raw: Any) -> bytes:
    if isinstance(raw, (bytes, bytearray, memoryview)):
        return bytes(raw)
    if hasattr(raw, "to_py"):
        return bytes(raw.to_py())
    return bytes(raw)


def verify_abi_sizes(backend: Any) -> None:
    """Kiểm tra kích thước struct C trong WASM khớp với ctypes trên wasm32."""
    actual = [int(x) for x in backend.sizes()]
    if len(actual) != len(_EXPECTED_SIZES):
        raise IncompatibleLibrary(f"pp_wasm_sizes() trả về {len(actual)} phần tử, cần {len(_EXPECTED_SIZES)}")
    mismatches = [
        f"{name}: wasm={got} != ctypes={expected}"
        for (name, expected), got in zip(_EXPECTED_SIZES, actual)
        if got != expected
    ]
    if mismatches:
        raise IncompatibleLibrary("Lệch bố cục ABI WASM: " + "; ".join(mismatches))


class WasmPlannerLibraries:
    """Nạp các họ planner từ mô-đun WASM dùng chung giao diện với PlannerLibraries."""

    def __init__(self, backend: Any, only: str | None = None) -> None:
        if only is not None and only not in ("lcc", "lkaelk"):
            raise ValueError(f"unknown planner family {only!r}")
        verify_abi_sizes(backend)
        self._backend = backend
        self.only = only

    def families(self) -> tuple[Family, ...]:
        return tuple(f for f in FAMILIES if self.only is None or self.only == f.name)

    def version(self) -> str:
        return " | ".join(str(self._backend.version(f.name)) for f in self.families())

    def __call__(self, vehicle_config: VehicleConfig | None) -> PlannerSet:
        instances = {
            f.name: WasmSilPlanner(vehicle_config, self._backend, f)
            for f in self.families()
        }
        return PlannerSet(instances.get(LCC.name), instances.get(LKAELK.name))


class WasmSilPlanner:
    """Một thực thể planner chạy trong bộ nhớ tuyến tính của WebAssembly."""

    def __init__(self, vehicle_config: VehicleConfig | None, backend: Any, family: Family) -> None:
        self._backend = backend
        self._family = family
        raw_size = int(backend.state_size(family.name))
        aligned_size = max(STATE_ALIGNMENT, ((raw_size + STATE_ALIGNMENT - 1) // STATE_ALIGNMENT) * STATE_ALIGNMENT)
        self._state_ptr = int(backend.alloc(aligned_size))
        if not self._state_ptr:
            raise MemoryError(f"Không cấp phát được {aligned_size} byte cho state {family.name}")
        cfg_bytes = bytes(to_c(vehicle_config, "VehicleConfig")) if vehicle_config is not None else None
        self._init_result = InitResult(int(backend.init(family.name, self._state_ptr, aligned_size, cfg_bytes)))
        self._inputs = getattr(pp_ctypes, f"{family.inputs}C")()
        self._out_cls = getattr(pp_ctypes, f"{family.outputs}C")
        self._ego_resp = pp_ctypes.EgoMotionResponseC()

    def close(self) -> None:
        ptr = getattr(self, "_state_ptr", 0)
        if ptr:
            self._state_ptr = 0
            try:
                self._backend.free(ptr)
            except Exception:
                pass

    def __del__(self) -> None:
        self.close()

    @property
    def init_result(self) -> InitResult:
        return self._init_result

    def step(self, inputs: LccInputs | LkaElkInputs, ego_motion: EgoMotionQuery) -> LccOutputs | LkaElkOutputs:
        errors: list[BaseException] = []

        def on_ego_motion(req_raw: Any) -> bytes:
            try:
                req_c = pp_ctypes.EgoMotionRequestC.from_buffer_copy(_as_bytes(req_raw))
                request = from_c(req_c, "EgoMotionRequest")
                to_c(ego_motion(request), "EgoMotionResponse", self._ego_resp)
            except BaseException as error:  # noqa: BLE001
                errors.append(error)
                self._ego_resp.valid = False
            return bytes(self._ego_resp)

        to_c(inputs, self._family.inputs, self._inputs)
        out_raw = self._backend.step(self._family.name, self._state_ptr, bytes(self._inputs), on_ego_motion)
        if errors:
            raise errors[0]
        out_c = self._out_cls.from_buffer_copy(_as_bytes(out_raw))
        return from_c(out_c, self._family.outputs)
