"""Công cụ tùy chọn: so output LCC của hai thư viện đã build trên input tổng hợp, từng bit.

Dùng để xem bản Quintic của lab (research/generator/quintic_duration/) còn hành xử như Quintic của planner/
hay không. Chỉ báo cáo, không phải cổng chặn: build của planner không gọi tới file này, và không có test mặc
định nào chạy nó. Hai bản mã vẫn không nối với nhau.

    python3 research/generator/bench/parity.py build/planner build/lab/quintic [--cycles-scale 1.0] [--json out.json]

Mỗi đường dẫn là thư mục chứa libpp_lcc hoặc chính tệp thư viện. Không chạy simulator: input do hàm trong file
này sinh ra (thẳng, cua hai phía, lệch và hướng, recenter, nhiễu lane model, nhiều tốc độ, một chuỗi dài giữ
state qua nhiều chu kỳ) và dựa trên eval/contract_io.py. Mã thoát luôn là 0 khi chạy xong, kể cả khi có lệch.
"""

import argparse
import ctypes
import json
import math
import sys
from dataclasses import dataclass
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import interfaces as I  # noqa: E402
from adapters.sil.sil_planner import PlannerLibraries  # noqa: E402
from eval import contract_io as io  # noqa: E402

VP0 = I.VehicleConfig(2.9, 1.45, 1.9, 15.0, 0.61, 6.0, 0.05)
LINES = (5.25, 1.75, -1.75, -5.25)
EDGES = (7.0, -7.0)


@dataclass
class Case:
    name: str
    speed: float  # [m/s]
    cycles: int
    offset: object = 0.0  # Lệch khỏi tâm làn [m]: số hoặc hàm của k.
    heading: object = 0.0  # [rad]
    curvature: object = 0.0  # [1/m]
    noise: tuple = (0.0, 0.0)  # sigma của c0 và c1 của từng vạch.
    width: object = 3.5
    seed: int = 1
    dropout: tuple = ()  # Chu kỳ lane model valid = false.
    hwa_off: tuple = ()  # Khoảng chu kỳ [a, b) không có yêu cầu HWA.


def value(item, k: int) -> float:
    return float(item(k)) if callable(item) else float(item)


def cases(scale: float) -> list[Case]:
    n = lambda c: max(50, int(c * scale))  # noqa: E731
    out = []
    for v in (15.0, 25.0, 33.0):
        out.append(Case(f"thẳng v={v:g}", v, n(300)))
    out += [Case("thẳng lệch +0,5 m", 25.0, n(300), offset=0.5),
            Case("thẳng lệch -0,6 m, hướng 0,02 rad", 22.0, n(300), offset=-0.6, heading=0.02),
            Case("recenter: lệch 1,4 m", 20.0, n(400), offset=1.4, heading=-0.03),
            Case("recenter: lệch -1,1 m, giảm dần", 28.0, n(400), offset=lambda k: -1.1 * math.exp(-k / 90.0))]
    for radius in (150.0, 300.0, 800.0):
        for sign, side in ((1.0, "trái"), (-1.0, "phải")):
            for v in (18.0, 30.0):
                out.append(Case(f"cua {side} R={radius:g} v={v:g}", v, n(300), curvature=sign / radius,
                                offset=0.2 * sign))
    out += [Case("chữ S", 24.0, n(500), curvature=lambda k: 1 / 250 * math.sin(k / 55.0)),
            Case("chuỗi độ cong", 27.0, n(500), curvature=lambda k: 1 / 400 * math.sin(k / 31.0) + 1 / 900 * math.cos(k / 17.0)),
            Case("vào cua, lệch ngoài", 26.0, n(400), curvature=lambda k: min(1 / 200, k * 4e-5),
                 offset=lambda k: 0.7 * math.cos(k / 40.0)),
            Case("làn rộng dần", 22.0, n(400), width=lambda k: 2.7 + min(2.6, k * 0.01))]
    for sigma in ((0.03, 0.002), (0.075, 0.004)):
        out.append(Case(f"nhiễu lane model {sigma[0]}/{sigma[1]}", 24.0, n(400), noise=sigma, seed=7,
                        curvature=lambda k: 1 / 500 * math.sin(k / 70.0)))
    out += [Case("lane model mất vài chu kỳ", 25.0, n(400), dropout=tuple(range(120, 135)) + (200, 201, 202),
                 curvature=1 / 600.0),
            Case("yêu cầu HWA tắt rồi bật", 22.0, n(500), hwa_off=((150, 230),), offset=0.4),
            Case("chuỗi dài giữ state", 26.0, n(3000), seed=11, noise=(0.04, 0.003), dropout=(900, 901, 1700),
                 hwa_off=((1200, 1260),),
                 offset=lambda k: 0.8 * math.sin(k / 97.0) + 0.5 * math.sin(k / 31.0),
                 heading=lambda k: 0.02 * math.sin(k / 53.0),
                 curvature=lambda k: 1 / 350 * math.sin(k / 211.0) + 1 / 1200 * math.sin(k / 43.0))]
    return out


class Drive(io.Motion):
    pass


def frame(case: Case, k: int):
    """Khung input của chu kỳ k: dùng io.build_inputs rồi ghi đè đa thức vạch, tốc độ và yêu cầu."""
    offset, heading, curvature = (value(case.offset, k), value(case.heading, k), value(case.curvature, k))
    width = value(case.width, k)
    sequence = io.Sequence(case.name, case.cycles, motion=io.Motion(speed_mps=case.speed),
                           invalid=frozenset({"lane_model"}) if k in case.dropout else frozenset())
    x = sequence.frame(k)
    rng = np.random.default_rng([case.seed, k])
    lm = x.lane_model.message
    for i, c0 in enumerate((1.5 * width, 0.5 * width, -0.5 * width, -1.5 * width)):
        line = lm.lines[i]
        line.c0 = c0 - offset + float(rng.normal(0.0, case.noise[0]))
        line.c1 = -heading + float(rng.normal(0.0, case.noise[1]))
        line.c2 = curvature / 2.0
        line.c3 = 0.0
    for i, c0 in enumerate((0.5 * width + 1.75, -0.5 * width - 1.75)):
        edge = lm.road_edges[i]
        edge.c0, edge.c1, edge.c2 = c0 - offset, -heading, curvature / 2.0
    lm.lane_width = width
    v = case.speed
    x.imu.message.yaw_rate_rps = v * curvature
    x.imu.message.accel_y_mps2 = v * v * curvature
    if any(a <= k < b for a, b in case.hwa_off):
        x.function_requests.message.requests[0].state = int(I.RequestState.STANDBY)
    return x


def leaves_of(lib_family_outputs):
    return io.leaves(lib_family_outputs)


class Telemetry(ctypes.Structure):
    _fields_ = [("work", ctypes.c_uint32), ("fallback", ctypes.c_uint32), ("infer_ops", ctypes.c_uint32),
                ("residual", ctypes.c_double), ("slack", ctypes.c_double), ("t10_change_m", ctypes.c_double)]


def path_of(lib, instance):
    """Đường mà generator MLP đi ở chu kỳ vừa chạy, chỉ khi thư viện build với PP_T7_TELEMETRY và có workspace:
    "mlp" (fallback 0), "shift" (ngoài miền, dịch warm start cũ) hoặc "plain" (ngoài miền, không dịch được:
    khởi động lạnh hoặc sau override). Đọc `fallback`, `infer_ops`, `shifted` ở đuôi pp_t7_ws_t của MLP
    (bool, u32, u32, bool: 16 byte cuối) và đối chiếu với telemetry chính thức; lệch bố cục thì trả "layout?"."""
    ws = getattr(lib, "pp_lcc_t7_workspace", None)
    tm = getattr(lib, "pp_lcc_t7_telemetry", None)
    if ws is None or tm is None:
        return None
    ws.restype, ws.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t)]
    tm.restype, tm.argtypes = ctypes.c_bool, [ctypes.c_void_p, ctypes.POINTER(Telemetry)]
    size = ctypes.c_size_t(0)
    address = ws(instance.state, ctypes.byref(size))
    record = Telemetry()
    if not address or size.value < 16 or not tm(instance.state, ctypes.byref(record)):
        return None
    raw, n = ctypes.string_at(address, size.value), size.value
    fallback, ops, shifted = (int.from_bytes(raw[n - 12:n - 8], "little"), int.from_bytes(raw[n - 8:n - 4], "little"),
                              raw[n - 4])
    if (fallback, ops) != (record.fallback, record.infer_ops) or shifted > 1:
        return "layout?"
    return "mlp" if fallback == 0 else ("shift" if shifted else "plain")


def run_case(lib, case: Case, outputs_cls) -> tuple[list, io.Instance, list]:
    io.use_family("lcc")
    instance = io.Instance(lib, VP0)
    if instance.init_result != int(I.InitResult.OK):
        raise RuntimeError(f"init không trả OK: {instance.init_result}")
    results, paths = [], []
    motion = io.Motion(speed_mps=case.speed)
    for k in range(case.cycles):
        results.append(instance.step(frame(case, k), motion, io.SENTINELS[k % 2]))
        paths.append(path_of(lib, instance))
    return results, instance, paths


def compare(left, right, leaves) -> tuple[int, int, float, str | None]:
    """Số chu kỳ lệch, số chu kỳ so sánh, lệch lớn nhất của trường số thực, mô tả chỗ lệch đầu tiên."""
    different, largest, first = 0, 0.0, None
    for k, (a, b) in enumerate(zip(left, right)):
        bad = a.requests != b.requests
        where = "EgoMotionQuery" if bad else None
        for leaf in leaves:
            xa = a.raw[leaf.offset:leaf.offset + leaf.size]
            xb = b.raw[leaf.offset:leaf.offset + leaf.size]
            if xa != xb:
                bad = True
                where = where or leaf.path
                if leaf.is_float:
                    va, vb = leaf.read(a.raw), leaf.read(b.raw)
                    if math.isfinite(va) and math.isfinite(vb):
                        largest = max(largest, abs(va - vb))
        if bad:
            different += 1
            first = first or f"chu kỳ {k}: {where}"
    return different, len(left), largest, first


def library_path(arg: str) -> Path:
    return PlannerLibraries.at(Path(arg)).lcc


def main() -> int:
    parser = argparse.ArgumentParser(description="So output LCC của hai thư viện trên input tổng hợp (chỉ báo cáo)")
    parser.add_argument("library_a", help="Thư mục chứa libpp_lcc hoặc chính tệp thư viện")
    parser.add_argument("library_b")
    parser.add_argument("--cycles-scale", type=float, default=1.0, help="Nhân số chu kỳ của mỗi ca")
    parser.add_argument("--json", type=Path, help="Ghi kết quả ra tệp JSON")
    args = parser.parse_args()
    paths = [library_path(args.library_a), library_path(args.library_b)]
    for path in paths:
        if not path.is_file():
            parser.error(f"không thấy thư viện: {path}")
    io.use_family("lcc")
    libs = [io.open_library(path) for path in paths]
    versions = [lib.pp_lcc_version().decode("ascii", "replace") for lib in libs]
    outputs_cls = getattr(__import__("adapters.sil", fromlist=["pp_ctypes"]).pp_ctypes, f"{io.FAMILY.outputs}C")
    leaves = io.leaves(outputs_cls)
    print(f"A {paths[0]}\n  {versions[0]}\nB {paths[1]}\n  {versions[1]}\n")
    rows, total, bad_total = [], 0, 0
    reached = [Counter(), Counter()]
    for case in cases(args.cycles_scale):
        left, _, paths_a = run_case(libs[0], case, outputs_cls)
        right, _, paths_b = run_case(libs[1], case, outputs_cls)
        different, count, largest, first = compare(left, right, leaves)
        for counter, paths in zip(reached, (paths_a, paths_b)):
            counter.update(p for p in paths if p)
        path_diff = sum(1 for a, b in zip(paths_a, paths_b) if a != b)
        if path_diff:
            different, first = max(different, path_diff), first or "đường generator khác nhau"
        rows.append({"case": case.name, "cycles": count, "different_cycles": different,
                     "max_abs_float_difference": largest, "first": first})
        total += count
        bad_total += different
        status = "giống từng bit" if not different else f"LỆCH {different} chu kỳ ({first}, max {largest:.3g})"
        print(f"{case.name:46s} {count:5d} chu kỳ  {status}")
    print(f"\nTổng: {len(rows)} ca, {total} chu kỳ, {bad_total} chu kỳ lệch. "
          + ("Hai bản trùng từng bit trên input này." if not bad_total else "Hai bản KHÔNG còn trùng."))
    if any(reached):
        print("Đường generator đã đi qua (cần thư viện build với PP_T7_TELEMETRY): "
              + "; ".join(f"{label} {dict(c) or 'không đọc được'}" for label, c in zip("AB", reached)))
    if args.json:
        args.json.write_text(json.dumps({"a": str(paths[0]), "b": str(paths[1]), "versions": versions,
                                         "paths_reached": [dict(c) for c in reached], "cases": rows, "cycles": total, "different_cycles": bad_total},
                                        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
