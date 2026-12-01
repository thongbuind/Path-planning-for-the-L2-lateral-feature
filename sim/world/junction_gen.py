"""Sinh giao lộ OpenDRIVE 1.8.1 xác định từ tham số: bốn nhánh (hoặc ba), hai làn mỗi chiều, vạch qua
đường, vạch dừng, gờ lề kèm gờ cong, dải phân cách có mũi, đường nối cho mọi hướng đi.

Hình học được SUY RA, không chọn riêng: vạch dừng, vạch qua đường và điểm bắt đầu vạch nhánh đi đều
tính từ bề rộng làn, số làn, bán kính gờ cong, bề rộng vạch qua đường và khoảng lùi vạch dừng.

Quy ước hệ tọa độ: tâm giao lộ tại (0, 0). Nhánh S (id 1) đi vào hướng +y (ego), N (id 3) đi ra, W (id 4)
đi vào, E (id 2) đi ra. Mỗi nhánh có hình học giống hệt nhau quay 90 độ (đối xứng bốn nhánh).
"""

from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin
import xml.etree.ElementTree as ET

import numpy as np

LEG_NAMES = ("S", "E", "N", "W")
OUTWARD = {"S": (0.0, -1.0), "E": (1.0, 0.0), "N": (0.0, 1.0), "W": (-1.0, 0.0)}
ROAD_ID = {"S": "1", "E": "2", "N": "3", "W": "4"}
INBOUND_ORIENTED = {"S": True, "W": True, "N": False, "E": False}  # Đường tham chiếu hướng vào giao lộ.


@dataclass(frozen=True)
class JunctionSpec:
    lanes_per_dir: int = 2
    lane_width_m: float = 3.5  # TCVN 13592:2022 mục 9.2.3 (2,75 đến 3,75 m); chọn 3,5 m.
    curb_return_radius_m: float = 12.0  # TCVN 13592:2022 mục 13.7.4 (đường gom 12 m).
    crosswalk_width_m: float = 4.0  # Vienna 1968 Phụ lục 2 đoạn 37 (nhóm tự thống nhất trong dải).
    stop_setback_m: float = 1.2  # MUTCD 11 3B.19 (tối thiểu 4 ft).
    stop_line_width_m: float = 0.3  # MUTCD 11 3B.19 (12 đến 24 in).
    crosswalk_bar_width_m: float = 0.5  # nhóm tự thống nhất, trong 0,30 đến 0,61 m của MUTCD 3C.06.
    crosswalk_pitch_m: float = 1.2  # Vienna 1968 Điều 27: một vạch cộng một khoảng trống 1,0 đến 1,4 m.
    lane_line_width_m: float = 0.15
    edge_inset_m: float = 0.3  # nhóm tự thống nhất: vạch mép lùi vào so với gờ lề.
    leg_length_m: float = 150.0  # Từ tâm tới đầu xa của nhánh.
    extension: str = "none"  # "dotted": vạch nối đứt trong giao lộ (MUTCD 3B.11, 3A.04: 0,6 m cách 1,8 m).
    median_width_m: float = 0.0  # > 0: có vùng giữa (dải phân cách) rộng chừng này trên mọi nhánh.
    median_legs: tuple[str, ...] = ()  # Nhánh có dải phân cách nổi (gờ). Phần còn lại là vùng sơn phẳng.
    median_end_r_m: float | None = None  # Khoảng cách tới tâm nơi dải kết thúc; None là mép ngoài vạch qua đường.
    median_nose_length_m: float = 6.0  # Chiều dài mũi: gờ phía ego cong về trục trên đoạn này.
    missing_leg: str | None = None  # "E" hoặc "W" cho giao lộ ba nhánh.
    ego_lane: str = "right"  # "right" là làn ngoài (sát gờ phải); "left" là làn trong.
    signals: bool = False

    def __post_init__(self) -> None:
        if self.extension not in ("none", "dotted") or self.ego_lane not in ("right", "left"):
            raise ValueError("extension none|dotted, ego_lane right|left")
        if self.missing_leg not in (None, "E", "W"):
            raise ValueError("missing_leg must be E or W")
        if self.lanes_per_dir < 1 or not (self.lane_width_m > 0 and self.curb_return_radius_m > 0
                                          and self.crosswalk_width_m > 0 and self.median_width_m >= 0):
            raise ValueError("invalid junction dimensions")
        if any(leg not in LEG_NAMES for leg in self.median_legs):
            raise ValueError("unknown median leg")


@dataclass(frozen=True)
class Derived:
    half_width_m: float
    interface_r_m: float  # Điểm tiếp xúc gờ cong và cuối đường nhánh (tâm tới đó).
    crosswalk_near_r_m: float
    crosswalk_far_r_m: float
    stop_line_near_r_m: float
    exit_paint_start_r_m: float
    unpainted_gap_m: float  # Từ vạch dừng nhánh đến tới điểm vạch nhánh đi bắt đầu, theo trục ego.
    lane_centre_t_m: tuple[float, ...]  # Tâm các làn tính từ trục đường, từ trong ra ngoài.
    median_end_r_m: float


def derived(spec: JunctionSpec) -> Derived:
    hw = spec.lanes_per_dir * spec.lane_width_m + spec.median_width_m / 2
    interface = hw + spec.curb_return_radius_m
    cw_far = interface + spec.crosswalk_width_m
    stop = cw_far + spec.stop_setback_m
    centres = tuple(spec.median_width_m / 2 + (j + 0.5) * spec.lane_width_m for j in range(spec.lanes_per_dir))
    return Derived(hw, interface, interface, cw_far, stop, cw_far, stop + cw_far, centres,
                   cw_far if spec.median_end_r_m is None else spec.median_end_r_m)


def _base(spec):
    return 2 if spec.median_width_m > 0 else 1


def _lane_id(spec, leg, inbound_traffic: bool, j: int) -> int:
    """Id làn trên đường nhánh cho dòng xe vào (inbound_traffic) hoặc ra giao lộ, làn thứ j từ trong."""
    right = INBOUND_ORIENTED[leg] == inbound_traffic
    return (-1 if right else 1) * (_base(spec) + j)


def ego_route(spec: JunctionSpec) -> tuple[tuple[str, str, str], float, float]:
    """(lộ trình ba đường, s đầu, t đầu) của ego đi thẳng từ S sang N trong làn spec.ego_lane."""
    d = derived(spec)
    j = 0 if spec.ego_lane == "left" else spec.lanes_per_dir - 1
    return ((ROAD_ID["S"], _conn_id("S", j, "straight"), ROAD_ID["N"]), 0.0, -d.lane_centre_t_m[j])


def _conn_id(leg, j, move):
    return f"c{ROAD_ID[leg]}{j}{move[0]}"


def _rot(phi, x, y):
    return x * cos(phi) - y * sin(phi), x * sin(phi) + y * cos(phi)


def _phi(leg):
    ox, oy = OUTWARD[leg]
    return atan2(-oy, -ox) - pi / 2


def _fmt_float(v: float) -> str:
    r = round(float(v), 10)
    return repr(0.0 if r == 0.0 else r)


def _el(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: (_fmt_float(v) if isinstance(v, float) else str(v))
                                       for k, v in attrs.items()})


def _mark(lane, s, kind, width, color="white", line=None, t_offset=0.0):
    rm = _el(lane, "roadMark", sOffset=float(s), type=kind, weight="standard", color=color, width=width)
    if line is not None or t_offset:
        t = _el(rm, "type", name=kind, width=width)
        length, space = line if line else (1.0, 0.0)
        _el(t, "line", length=length, space=space, tOffset=float(t_offset), sOffset=0.0, rule="none")
    return rm


def _present(spec):
    return [leg for leg in LEG_NAMES if leg != spec.missing_leg]


def _nose_edge(spec, d, u_total_len):
    """Độ lệch ngang của gờ phía ego của dải phân cách theo khoảng cách u (0 tại điểm bắt đầu mũi)."""
    h = spec.median_width_m / 2
    L = spec.median_nose_length_m
    radius = (L * L + h * h) / (2 * h)
    return lambda u: h - (radius - np.sqrt(np.maximum(radius * radius - u * u, 0.0)))


def generate(spec: JunctionSpec = JunctionSpec()) -> ET.Element:
    d = derived(spec)
    hw, face, R = d.half_width_m, d.interface_r_m, spec.curb_return_radius_m
    leg_road_len = spec.leg_length_m - face
    legs = _present(spec)
    root = ET.Element("OpenDRIVE")
    _el(root, "header", revMajor=1, revMinor=8, name="junction", version="1.0", date="2026-11-30T00:00:00",
        north=0.0, south=0.0, east=0.0, west=0.0, vendor="Path Planner")
    n_in = spec.lanes_per_dir

    def leg_road(leg):
        road = _el(root, "road", name=f"leg {leg}", length=leg_road_len, id=ROAD_ID[leg], junction="-1", rule="RHT")
        link = _el(road, "link")
        inbound = INBOUND_ORIENTED[leg]
        _el(link, "successor" if inbound else "predecessor", elementType="junction", elementId="100")
        plan = _el(road, "planView")
        ox, oy = OUTWARD[leg]
        if inbound:
            x, y, h = ox * spec.leg_length_m, oy * spec.leg_length_m, atan2(-oy, -ox)
        else:
            x, y, h = ox * face, oy * face, atan2(oy, ox)
        g = _el(plan, "geometry", s=0.0, x=x, y=y, hdg=h, length=leg_road_len)
        _el(g, "line")
        lanes = _el(road, "lanes")
        _el(lanes, "laneOffset", s=0.0, a=0.0, b=0.0, c=0.0, d=0.0)
        sec = _el(lanes, "laneSection", s=0.0)
        side_in = "right" if inbound else "left"
        side_out = "left" if inbound else "right"
        # s lúc vạch kết thúc hoặc bắt đầu: tính theo khoảng cách r tới tâm.
        s_of_r = (lambda r: spec.leg_length_m - r) if inbound else (lambda r: r - face)
        containers = {"left": _el(sec, "left")}
        centre = _el(_el(sec, "center"), "lane", id=0, type="none", level="false")
        containers["right"] = _el(sec, "right")
        cl_end = s_of_r(d.exit_paint_start_r_m)  # Vạch tim đường dừng tại mép ngoài vạch qua đường.
        if spec.median_width_m == 0:
            if inbound:
                _mark(centre, 0.0, "solid solid", spec.lane_line_width_m, "yellow")
                _mark(centre, cl_end, "none", spec.lane_line_width_m)
            else:
                _mark(centre, 0.0, "none", spec.lane_line_width_m)
                _mark(centre, cl_end, "solid solid", spec.lane_line_width_m, "yellow")
        for side, in_traffic in ((side_in, True), (side_out, False)):
            container = containers[side]
            sign = -1 if side == "right" else 1
            ids = []
            for k in range(n_in, 0, -1):
                ids.append(sign * (_base(spec) + k - 1))
            if spec.median_width_m > 0:
                lane = _el(container, "lane", id=sign, type="median", level="false")
                _el(lane, "width", sOffset=0.0, a=spec.median_width_m / 2, b=0.0, c=0.0, d=0.0)
                _el(lane, "roadMark", sOffset=0.0, type="none", weight="standard", color="white", width=0.15)
            for lid in sorted(ids, key=abs):
                lane = _el(container, "lane", id=lid, type="driving", level="false")
                _el(lane, "width", sOffset=0.0, a=spec.lane_width_m, b=0.0, c=0.0, d=0.0)
                outer = abs(lid) == _base(spec) + n_in - 1
                kind = "solid" if outer else "broken"
                inset = -sign * spec.edge_inset_m if outer else 0.0
                line = None if outer else (3.0, 9.0)  # MUTCD 11 3A.04: 3 m cộng 9 m.
                if in_traffic:  # Sơn kết thúc tại vạch dừng (inbound) hoặc bắt đầu sau nó (outbound road).
                    stop_s = s_of_r(d.stop_line_near_r_m)
                    if inbound:
                        _mark(lane, 0.0, kind, spec.lane_line_width_m, "white", line, inset)
                        _mark(lane, stop_s, "none", spec.lane_line_width_m)
                    else:
                        _mark(lane, 0.0, "none", spec.lane_line_width_m)
                        _mark(lane, stop_s, kind, spec.lane_line_width_m, "white", line, inset)
                else:
                    if inbound:
                        _mark(lane, 0.0, kind, spec.lane_line_width_m, "white", line, inset)
                        _mark(lane, s_of_r(d.exit_paint_start_r_m), "none", spec.lane_line_width_m)
                    else:
                        _mark(lane, 0.0, "none", spec.lane_line_width_m)
                        _mark(lane, s_of_r(d.exit_paint_start_r_m), kind, spec.lane_line_width_m, "white", line, inset)
        # Vật thể: gờ lề, gờ cong, vạch qua đường, vạch dừng, dải phân cách.
        objs = _el(road, "objects")
        oid = [0]

        def obj(kind, name, s, t, outline, markings=None, hdg=0.0):
            oid[0] += 1
            o = _el(objs, "object", id=f"{ROAD_ID[leg]}_{oid[0]}", name=name, type=kind, s=float(s), t=float(t),
                    zOffset=0.0, hdg=float(hdg), orientation="none", dynamic="no", length=1.0, width=1.0, height=0.15)
            ol = _el(o, "outline", id=0, closed="false")
            for i, (kind_c, p, q) in enumerate(outline):
                if kind_c == "road":
                    _el(ol, "cornerRoad", id=i, s=float(p), t=float(q), dz=0.0, height=0.15)
                else:
                    _el(ol, "cornerLocal", id=i, u=float(p), v=float(q), z=0.0, height=0.15)
            if markings == "polyline":
                # Một marking đi qua mọi góc của outline theo thứ tự (đường gấp khúc).
                ms = _el(o, "markings")
                m = _el(ms, "marking", color="white", width=spec.lane_line_width_m, lineLength=1000.0,
                        spaceLength=0.0, startOffset=0.0, stopOffset=0.0)
                for i in range(len(outline)):
                    _el(m, "cornerReference", id=i)
            elif markings:
                ms = _el(o, "markings")
                for width, a_, b_, length in markings:
                    m = _el(ms, "marking", color="white", width=width, lineLength=float(length),
                            spaceLength=0.0, startOffset=0.0, stopOffset=0.0)
                    _el(m, "cornerReference", id=a_)
                    _el(m, "cornerReference", id=b_)
            return o

        for sgn in (1, -1):
            obj("barrier", "curb", 0.0, 0.0, [("road", 0.0, sgn * hw), ("road", leg_road_len, sgn * hw)])
        # Gờ cong: hai góc kề nhánh này; góc ở phía "trước" của hướng đi vào do nhánh S, W chủ quản.
        # Chủ quản: S giữ hai góc phía S, N giữ hai góc phía N; E, W giữ góc kề còn lại (không có).
        host = {"S": ("SE", "WS"), "N": ("EN", "NW"), "E": (), "W": ()}[leg]
        for corner in host:
            a_leg, b_leg = corner[0], corner[1]
            if spec.missing_leg in (a_leg, b_leg):
                continue
            _corner_object(spec, d, leg, corner, obj, s_of_r, leg_road_len)
        if spec.missing_leg and leg == "S":
            # Phía thiếu nhánh: gờ chạy thẳng qua giao lộ, tính từ cuối nhánh S.
            v = hw if spec.missing_leg == "W" else -hw
            obj("barrier", "curb", leg_road_len, 0.0, [("local", 0.0, v), ("local", 2 * face, v)])
        if leg in spec.median_legs and spec.median_width_m > 0:
            _median_objects(spec, d, leg, obj, s_of_r, leg_road_len)
        # Vạch qua đường.
        n_bars = int((2 * hw) // spec.crosswalk_pitch_m)
        s_c = leg_road_len if inbound else 0.0
        u0, u1 = (-spec.crosswalk_width_m, 0.0) if inbound else (0.0, spec.crosswalk_width_m)
        pts, marks = [], []
        for k in range(n_bars):
            t = -hw + (2 * hw - (n_bars - 1) * spec.crosswalk_pitch_m) / 2 + k * spec.crosswalk_pitch_m
            pts += [("local", u0, t), ("local", u1, t)]
            marks.append((spec.crosswalk_bar_width_m, 2 * k, 2 * k + 1, spec.crosswalk_width_m))
        obj("crosswalk", "crosswalk", s_c, 0.0, pts, marks)
        # Vạch dừng: phủ các làn xe vào, từ mép vùng giữa tới gờ.
        stop_r = d.stop_line_near_r_m + spec.stop_line_width_m / 2
        s_s = s_of_r(stop_r)
        sgn = -1 if inbound else 1
        obj("roadMark", "stopLine", s_s, 0.0,
            [("local", 0.0, sgn * spec.median_width_m / 2), ("local", 0.0, sgn * hw)],
            [(spec.stop_line_width_m, 0, 1, hw - spec.median_width_m / 2)])
        if spec.signals:
            sg = _el(_el(road, "signals"), "signal", id=f"sg{ROAD_ID[leg]}", name="signal", s=float(s_s),
                     t=float(sgn * (hw + 0.5)), zOffset=4.0, dynamic="yes", orientation="+" if inbound else "-",
                     country="OpenDRIVE", type="1000001", subtype="-1", height=0.9, width=0.3)
        return road

    # Thứ tự phần tử trong <road>: link, planView, lanes, objects, signals: do thứ tự tạo ở trên đảm bảo.
    for leg in legs:
        leg_road(leg)
    conns = []
    cid = 0
    for leg in legs:
        phi = _phi(leg)
        for j in range(n_in):
            a = d.lane_centre_t_m[j]
            for move in ("straight", "right", "left"):
                out_leg = _dest(leg, move)
                if out_leg not in legs:
                    continue
                cid += 1
                rid = _conn_id(leg, j, move)
                x0, y0 = _rot(phi, a, -face)
                h0 = pi / 2 + phi
                if move == "straight":
                    length, k = 2 * face, 0.0
                elif move == "right":
                    radius = face - a
                    length, k = pi / 2 * radius, -1.0 / radius
                else:
                    radius = face + a
                    length, k = pi / 2 * radius, 1.0 / radius
                road = _el(root, "road", name=f"{leg} {move} {j}", length=length, id=rid, junction="100", rule="RHT")
                link = _el(road, "link")
                _el(link, "predecessor", elementType="road", elementId=ROAD_ID[leg],
                    contactPoint="end" if INBOUND_ORIENTED[leg] else "start")
                _el(link, "successor", elementType="road", elementId=ROAD_ID[out_leg],
                    contactPoint="end" if INBOUND_ORIENTED[out_leg] else "start")
                plan = _el(road, "planView")
                g = _el(plan, "geometry", s=0.0, x=x0, y=y0, hdg=h0, length=length)
                _el(g, "line") if move == "straight" else _el(g, "arc", curvature=k)
                lanes = _el(road, "lanes")
                _el(lanes, "laneOffset", s=0.0, a=spec.lane_width_m / 2, b=0.0, c=0.0, d=0.0)
                sec = _el(lanes, "laneSection", s=0.0)
                centre_lane = _el(_el(sec, "center"), "lane", id=0, type="none", level="false")
                if spec.extension == "dotted" and move == "straight" and j == 0:
                    # Vạch tim đường nối đứt, màu vàng như vạch tim (MUTCD 11 3B.11: đoạn nối vạch tim phải là vạch đứt).
                    _mark(centre_lane, 0.0, "broken", spec.lane_line_width_m, "yellow", (0.6, 1.8))
                lane = _el(_el(sec, "right"), "lane", id=-1, type="driving", level="false")
                lk = _el(lane, "link")
                _el(lk, "predecessor", id=_lane_id(spec, leg, True, j))
                _el(lk, "successor", id=_lane_id(spec, out_leg, False, j))
                _el(lane, "width", sOffset=0.0, a=spec.lane_width_m, b=0.0, c=0.0, d=0.0)
                if spec.extension == "dotted" and move == "straight" and j < n_in - 1:
                    _mark(lane, 0.0, "broken", spec.lane_line_width_m, "white", (0.6, 1.8))
                else:
                    _mark(lane, 0.0, "none", spec.lane_line_width_m)
                conns.append((cid, leg, rid, _lane_id(spec, leg, True, j)))
    if spec.signals:
        c = _el(root, "controller", id="ctl1", name="junction controller")
        for leg in legs:
            _el(c, "control", signalId=f"sg{ROAD_ID[leg]}", type="0")
    junction = _el(root, "junction", id="100", name="junction", type="default")
    for cid, leg, rid, lane_from in conns:
        con = _el(junction, "connection", id=cid, incomingRoad=ROAD_ID[leg], connectingRoad=rid, contactPoint="start")
        _el(con, "laneLink", **{"from": lane_from, "to": -1})
    return root


def _dest(leg, move):
    """Nhánh đích: right là nhánh ở bên phải hướng đi vào, left bên trái."""
    phi = _phi(leg)
    vec = {"straight": (0.0, 1.0), "right": (1.0, 0.0), "left": (-1.0, 0.0)}[move]
    wx, wy = _rot(phi, *vec)
    for name, (ox, oy) in OUTWARD.items():
        if abs(ox - wx) < 1e-9 and abs(oy - wy) < 1e-9:
            return name
    raise AssertionError("no destination leg")


def _corner_object(spec, d, leg, corner, obj, s_of_r, leg_road_len):
    """Gờ cong bán kính R nối gờ nhánh a_leg với nhánh b_leg; toạ độ cục bộ so với cuối đường `leg`."""
    hw, face, R = d.half_width_m, d.interface_r_m, spec.curb_return_radius_m
    a_leg, b_leg = corner[0], corner[1]
    if leg == b_leg:  # Cung bắt đầu từ điểm tiếp xúc trên nhánh chủ quản.
        a_leg, b_leg = b_leg, a_leg
    # Tính trong hệ thế giới rồi đổi sang toạ độ cục bộ của đường chủ quản tại s_ref.
    cx = (hw + R) * (OUTWARD[a_leg][0] + OUTWARD[b_leg][0])
    cy = (hw + R) * (OUTWARD[a_leg][1] + OUTWARD[b_leg][1])
    # Cung từ điểm tiếp xúc trên a_leg tới điểm tiếp xúc trên b_leg, tâm (cx, cy).
    ta = np.array([cx, cy]) - R * np.array([OUTWARD[b_leg][0], OUTWARD[b_leg][1]])
    tb = np.array([cx, cy]) - R * np.array([OUTWARD[a_leg][0], OUTWARD[a_leg][1]])
    ang_a = atan2(*(ta - (cx, cy))[::-1])
    ang_b = atan2(*(tb - (cx, cy))[::-1])
    delta = (ang_b - ang_a + pi) % (2 * pi) - pi
    n = max(4, int(np.ceil(R * abs(delta) / 0.5)))
    ang = ang_a + delta * np.linspace(0.0, 1.0, n + 1)
    world = np.stack([cx + R * np.cos(ang), cy + R * np.sin(ang)], axis=1)
    ox, oy = OUTWARD[leg]
    inbound = INBOUND_ORIENTED[leg]
    origin = np.array([ox * face, oy * face])
    h_road = atan2(-oy, -ox) if inbound else atan2(oy, ox)
    # Đầu đường (r = face) ứng với s = leg_road_len nếu đi vào, s = 0 nếu đi ra, t = 0.
    local = [(float(np.dot(p - origin, (cos(h_road), sin(h_road)))),
              float(np.dot(p - origin, (-sin(h_road), cos(h_road))))) for p in world]
    obj("barrier", "curbReturn", leg_road_len if inbound else 0.0, 0.0, [("local", u, v) for u, v in local])


def _median_objects(spec, d, leg, obj, s_of_r, leg_road_len):
    h = spec.median_width_m / 2
    r_end, nose = d.median_end_r_m, spec.median_nose_length_m
    edge = _nose_edge(spec, d, nose)
    inbound = INBOUND_ORIENTED[leg]
    r = np.concatenate([np.linspace(spec.leg_length_m, r_end + nose, 3), np.linspace(r_end + nose, r_end, 13)[1:]])
    u = np.maximum(r_end + nose - r, 0.0)
    off = np.where(u > 0, edge(u), h)
    for sgn in (1, -1):
        pts = [("road", float(s_of_r(ri)), float(sgn * oi)) for ri, oi in zip(r, off)]
        pts = sorted(pts, key=lambda p: p[1])
        obj("barrier", "curb", 0.0, 0.0, pts)
        if sgn > 0:
            continue  # Chỉ sơn vạch mép phía làn của ego (bên phải đường tham chiếu, cả nhánh đến lẫn nhánh đi).
        # Vạch mép sơn cạnh dải phân cách: lùi edge_inset_m về phía làn và bám theo mũi, nên vạch thật sự cong.
        line = [("road", float(s_of_r(ri)), float(-(oi + spec.edge_inset_m))) for ri, oi in zip(r, off)]
        line = sorted(line, key=lambda p: p[1])
        obj("roadMark", "edgeLine", 0.0, 0.0, line, "polyline")


def derived_gap_check(spec: JunctionSpec = JunctionSpec()) -> dict:
    d = derived(spec)
    return {"stop_line_r": d.stop_line_near_r_m, "exit_paint_r": d.exit_paint_start_r_m, "gap": d.unpainted_gap_m}
