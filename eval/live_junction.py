"""Phần giao lộ của luồng NDJSON Workbench. Chỉ chạy khi ca có giao lộ; ca khác không đi qua đây
nên thông điệp của chúng giữ nguyên.

Mọi thứ ở đây chỉ để hiển thị. Nhãn thật (nhánh, lớp, nhận nhầm, cong) lấy từ log của simulator và
không bao giờ quay lại planner: worker chỉ đọc RawFrame sau khi camera đã chụp xong.

init.jn:  hình học giao lộ, gửi một lần, tọa độ thế giới (m, 2 chữ số).
    legs, cls, lt   bảng tên (nhánh, lớp nguyên thủy, kiểu vạch); các số bên dưới là chỉ số vào bảng
    p     [[leg, cls, lt, bề rộng m, [run, ...]], ...]; run là [x, y, x, y, ...] liền nét (vạch đứt
          đã tách thành nhiều run)
    surf  vòng ngoài của mặt đường lái được (gờ và gờ cong nối đầu cuối), phẳng [x, y, ...] hoặc null
    isl   các đảo giữa (dải phân cách nổi) là lỗ của surf
    heads [[id, leg, x, y, controller], ...]
    st    các mốc trên chuỗi ego (m)
f.raw:    phát hiện thô, chỉ có ở khung đầu tiên sau mỗi RAW_EVERY lần chụp; điểm làm tròn 0,1 m, tối đa
    RAW_MAX_POINTS điểm mỗi phát hiện.
    [stamp_us, [det, ...]] với det = [leg, cls, guess, flags, slot, used, [x, y, ...], reason]
    flags: 1 nhận nhầm, 2 cong. slot: chỉ số trong SLOTS hoặc -1. used: bit i bằng 1 nếu điểm i vào
    phép fit của slot. guess: chỉ số trong GUESSES. reason chỉ có khi slot = -1.
f.sg:     trạng thái đèn khi đổi pha (và ở khung đầu): [[controller, pha, [[id, trạng thái], ...]], ...]
"""

import bisect
import math

import numpy as np

from interfaces import LineType
from sim.sensors.junction_camera import SLOTS
from sim.world.junction import CLASSES, LEGS

GUESSES = ("long", "curb", "crosswalk", "stop", "curb_return")
RAW_MAX_POINTS = 6  # Thưa để luồng nhẹ; used là mặt nạ bit.
RAW_EVERY = 2  # Gửi một trong mỗi RAW_EVERY lần chụp (camera 20 Hz nên còn 10 Hz).
SIMPLIFY_M = 0.03
LINE_TYPES = tuple(t.name for t in LineType)


def _r(a, nd=2):
    return [round(float(v), nd) for v in np.asarray(a).ravel()]


def simplify(points, tol=SIMPLIFY_M):
    """Douglas–Peucker; trả chỉ số điểm giữ lại."""
    n = len(points)
    keep = np.zeros(n, bool)
    keep[[0, n - 1]] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        seg = points[b] - points[a]
        norm = float(np.hypot(*seg))
        rel = points[a + 1:b] - points[a]
        dist = np.hypot(*rel.T) if norm < 1e-9 else np.abs(seg[0] * rel[:, 1] - seg[1] * rel[:, 0]) / norm
        i = int(np.argmax(dist))
        if dist[i] > tol:
            keep[a + 1 + i] = True
            stack += [(a, a + 1 + i), (a + 1 + i, b)]
    return np.flatnonzero(keep)


def runs(prim):
    """Các đoạn có sơn của một nguyên thủy, đã gọn lại."""
    on = prim.paint_on
    out, start = [], None
    for i in range(len(on) + 1):
        hit = i < len(on) and bool(on[i])
        if hit and start is None:
            start = i
        elif not hit and start is not None:
            pts = prim.points[start:i]
            if len(pts) >= 2:
                out.append(_r(pts[simplify(pts)]))
            start = None
    return out


def _lateral(prim):
    d = prim.points[-1] - prim.points[0]
    norm = float(np.hypot(*d)) or 1.0
    return float(np.mean(prim.points @ np.array([-d[1], d[0]]) / norm))


def surface(junction):
    """(vòng ngoài, các đảo). Vòng ngoài nối các gờ ngoài cùng của mỗi nhánh với gờ cong, đầu cuối
    gần nhất nối nhau; chỗ hở ở đầu xa của nhánh được khép bằng đoạn thẳng. Gờ nằm giữa hai gờ ngoài
    của một nhánh là dải phân cách nổi, thành một đảo."""
    outer, islands = [], []
    for leg in sorted({p.leg for p in junction.primitives if p.klass == "curb"}):
        curbs = sorted((p for p in junction.of(leg, "curb")), key=_lateral)
        if len(curbs) >= 2:
            outer += [curbs[0], curbs[-1]]
            inner = curbs[1:-1]
            if len(inner) >= 2:
                a, b = inner[0].points, inner[-1].points
                islands.append(np.vstack([a, b[::-1]]))
    segments = [p.points for p in outer] + [p.points for p in junction.of(None, "curb_return")]
    if not segments:
        return None, []
    left = list(range(1, len(segments)))
    ring = [segments[0]]
    while left:
        end = ring[-1][-1]
        best = None
        for i in left:
            for flip in (False, True):
                p = segments[i][::-1] if flip else segments[i]
                dist = float(np.hypot(*(p[0] - end)))
                if best is None or dist < best[0]:
                    best = (dist, i, p)
        left.remove(best[1])
        ring.append(best[2])
    pts = np.vstack(ring)
    return _r(pts[simplify(pts)]), [_r(i[simplify(i)]) for i in islands]


def init_part(junction):
    surf, islands = surface(junction)
    return dict(
        legs=list(LEGS), cls=list(CLASSES), lt=list(LINE_TYPES),
        p=[[LEGS.index(p.leg), CLASSES.index(p.klass), LINE_TYPES.index(p.line_type.name), round(p.width_m, 2), runs(p)]
           for p in junction.primitives if runs(p)],
        surf=surf, isl=islands,
        heads=[[h.id, LEGS.index(h.leg), round(h.x, 2), round(h.y, 2), h.controller] for h in junction.signal_heads],
        st={k: round(float(v), 2) for k, v in junction.stations.items()},
        slots=list(SLOTS), guesses=list(GUESSES))


def raw_part(frame, rear_pose):
    """RawFrame thành JSON gọn, tọa độ thế giới. rear_pose là (x, y, yaw) của trục sau lúc chụp."""
    rx, ry, yaw = rear_pose
    c, s = math.cos(yaw), math.sin(yaw)
    dets = []
    for d in frame.detections:
        n = len(d.points)
        step = max(1, math.ceil(n / RAW_MAX_POINTS))
        pts = d.points[::step].astype(float)
        used = 0
        for j, flag in enumerate(d.used[::step]):
            used |= int(bool(flag)) << j
        world = np.stack([rx + pts[:, 0] * c - pts[:, 1] * s, ry + pts[:, 0] * s + pts[:, 1] * c], axis=1)
        row = [LEGS.index(d.leg), CLASSES.index(d.klass), GUESSES.index(d.guess), int(d.confused) | 2 * int(d.bend),
               d.slot, used, _r(world, 1)]
        if d.slot < 0:
            row.append(d.reason or "no_slot")
        dets.append(row)
    return [frame.stamp_us, dets]


def pose_at(log, stamp_us):
    """Tư thế trục sau gần nhất với thời điểm chụp."""
    i = min(max(bisect.bisect_left(log.t_us, stamp_us), 0), len(log.t_us) - 1)
    return log.rear[i]


def signal_part(programs, t_s, previous):
    """Trạng thái đèn theo thời gian. Trả (danh sách mới hoặc None nếu pha không đổi, khóa pha)."""
    phases = tuple(p.phase_at(t_s) for p in programs)
    key = tuple(ph.name for ph in phases)
    if key == previous:
        return None, previous
    return [[p.name, ph.name, [list(s) for s in ph.states]] for p, ph in zip(programs, phases)], key
