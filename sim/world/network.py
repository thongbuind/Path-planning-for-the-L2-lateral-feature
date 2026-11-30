"""Đọc mạng đường OpenDRIVE 1.8 có `<junction>`: bốn nhánh, đường nối, vạch sơn, vật thể (vạch qua
đường, vạch dừng, gờ lề). Lộ trình ego (nhánh đến, đường nối thẳng, nhánh đi) thành chuỗi Road
hiện có; phần còn lại thành `Junction` bất biến. Sim không import eval nên hàm XML nằm ở đây.
"""

from dataclasses import dataclass
from math import atan2, cos, hypot, pi, remainder, sin
import xml.etree.ElementTree as ET

import numpy as np

from interfaces import LineType, RoadEdgeType
from sim.world.junction import POINT_STEP_M, Junction, MarkPrimitive, SignalHead
from sim.world.road import (
    Lane, LaneGeometry, LanePaint, LaneSection, Marking, Road, RoadEdgeSpec, RoadLayout, Segment,
    WidthPolynomial,
)

POSE_TOL_M = 0.05  # nhóm tự thống nhất: sai lệch vị trí cho phép giữa hai đầu đường nối.
HEADING_TOL_RAD = 0.02
DEFAULT_DASH = (3.0, 9.0)  # MUTCD 11 3A.04: đoạn 3 m, khoảng trống 9 m.
_DOUBLE = {"solid solid", "broken solid", "solid broken", "broken broken"}


class NetworkError(ValueError):
    """Mạng đường không hợp lệ hoặc ngoài phần được hỗ trợ."""


def _f(el, name, default=None):
    value = el.get(name)
    if value is None:
        if default is None:
            raise NetworkError(f"<{el.tag}> thiếu thuộc tính {name}")
        return default
    v = float(value)
    if not np.isfinite(v):
        raise NetworkError(f"<{el.tag}> {name} không hữu hạn")
    return v


def _poly(el, local=0.0):
    return (_f(el, "a"), _f(el, "b"), _f(el, "c"), _f(el, "d"))


def _eval(poly, ds):
    a, b, c, d = poly
    return ((d * ds + c) * ds + b) * ds + a


@dataclass(frozen=True)
class Geom:
    s: float
    x: float
    y: float
    h: float
    length: float
    kind: str
    k0: float
    k1: float


def _geoms(road):
    out = []
    for g in road.findall("./planView/geometry"):
        shape = g[0] if len(g) == 1 else None
        if shape is None or shape.tag not in ("line", "arc", "spiral"):
            raise NetworkError(f"đường {road.get('id')}: chỉ hỗ trợ line, arc, spiral")
        k0 = k1 = 0.0
        if shape.tag == "arc":
            k0 = k1 = _f(shape, "curvature")
        elif shape.tag == "spiral":
            k0, k1 = _f(shape, "curvStart"), _f(shape, "curvEnd")
        out.append(Geom(_f(g, "s"), _f(g, "x"), _f(g, "y"), _f(g, "hdg"), _f(g, "length"), shape.tag, k0, k1))
    return out


def _geom_pose(g: Geom, u):
    u = np.asarray(u, dtype=float)
    if g.kind == "line" or (g.kind == "arc" and abs(g.k0) < 1e-12):
        return g.x + u * cos(g.h), g.y + u * sin(g.h), np.full_like(u, g.h)
    if g.kind == "arc":
        h = g.h + g.k0 * u
        return g.x + (np.sin(h) - sin(g.h)) / g.k0, g.y - (np.cos(h) - cos(g.h)) / g.k0, h
    n = max(200, int(np.ceil(g.length / 0.02)))
    v = np.linspace(0.0, g.length, n + 1)
    hv = g.h + g.k0 * v + (g.k1 - g.k0) * v * v / (2 * g.length)
    cx = np.concatenate([[0.0], np.cumsum(0.5 * (np.cos(hv[1:]) + np.cos(hv[:-1])) * np.diff(v))])
    cy = np.concatenate([[0.0], np.cumsum(0.5 * (np.sin(hv[1:]) + np.sin(hv[:-1])) * np.diff(v))])
    return g.x + np.interp(u, v, cx), g.y + np.interp(u, v, cy), g.h + g.k0 * u + (g.k1 - g.k0) * u * u / (2 * g.length)


def _resample(pts, step=POINT_STEP_M):
    """Chia đường gấp khúc thành các điểm cách nhau tối đa `step`."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(np.ceil(hypot(*(b - a)) / step)))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


class Network:
    def __init__(self, root: ET.Element) -> None:
        if root.tag != "OpenDRIVE":
            raise NetworkError("không phải file OpenDRIVE")
        self.roads = {r.get("id"): r for r in root.findall("road")}
        self.junctions = {j.get("id"): j for j in root.findall("junction")}
        self.controllers = {c.get("id"): c for c in root.findall("controller")}
        self._geom = {rid: _geoms(r) for rid, r in self.roads.items()}
        if len(self.roads) != len(root.findall("road")):
            raise NetworkError("id đường bị trùng")

    @classmethod
    def has_junction(cls, root) -> bool:
        return root.tag == "OpenDRIVE" and root.find("junction") is not None

    # ---------- hình học ----------
    def length(self, rid) -> float:
        return _f(self.roads[rid], "length")

    def pose(self, rid, s):
        """Tọa độ và hướng của đường tham chiếu tại station s (mảng hoặc số)."""
        s = np.atleast_1d(np.asarray(s, dtype=float))
        geoms = self._geom[rid]
        starts = np.array([g.s for g in geoms])
        idx = np.clip(np.searchsorted(starts, s, side="right") - 1, 0, len(geoms) - 1)
        x, y, h = np.empty_like(s), np.empty_like(s), np.empty_like(s)
        for i, g in enumerate(geoms):
            use = idx == i
            if use.any():
                x[use], y[use], h[use] = _geom_pose(g, np.clip(s[use] - g.s, 0.0, g.length))
        return x, y, h

    def end_pose(self, rid, end: str):
        s = 0.0 if end == "start" else self.length(rid)
        x, y, h = self.pose(rid, s)
        return float(x[0]), float(y[0]), float(h[0])

    def _offset(self, rid, s):
        recs = sorted(self.roads[rid].findall("./lanes/laneOffset"), key=lambda e: _f(e, "s"))
        s = np.atleast_1d(np.asarray(s, dtype=float))
        out = np.zeros_like(s)
        for e in recs:
            use = s >= _f(e, "s")
            out[use] = _eval(_poly(e), s[use] - _f(e, "s"))
        return out

    def sections(self, rid):
        road = self.roads[rid]
        length = self.length(rid)
        secs = sorted(road.findall("./lanes/laneSection"), key=lambda e: _f(e, "s"))
        if not secs:
            raise NetworkError(f"đường {rid} không có laneSection")
        ends = [_f(e, "s") for e in secs[1:]] + [length]
        out = []
        for sec, end in zip(secs, ends):
            left = sorted(sec.findall("./left/lane"), key=lambda e: int(e.get("id")))
            right = sorted(sec.findall("./right/lane"), key=lambda e: -int(e.get("id")))
            centre = sec.find("./center/lane")
            out.append((_f(sec, "s"), end, left, right, centre))
        return out

    @staticmethod
    def _width(lane, ds):
        recs = sorted(lane.findall("width"), key=lambda e: _f(e, "sOffset"))
        if not recs:
            return np.zeros_like(ds)
        out = np.zeros_like(ds)
        for e in recs:
            use = ds >= _f(e, "sOffset")
            out[use] = _eval(_poly(e), ds[use] - _f(e, "sOffset"))
        return out

    def boundary_t(self, rid, section, lane_id, s):
        """Offset ngang của biên ngoài của làn lane_id (0 là đường tâm) tại các station s."""
        s0, _, left, right, _ = section
        s = np.atleast_1d(np.asarray(s, dtype=float))
        t = self._offset(rid, s)
        if lane_id == 0:
            return t
        side, lanes = (1, left) if lane_id > 0 else (-1, right)
        for lane in lanes:
            if abs(int(lane.get("id"))) <= abs(lane_id):
                t = t + side * self._width(lane, s - s0)
        return t

    def lane_centre_t(self, rid, section, lane_id, s):
        inner = lane_id - (1 if lane_id > 0 else -1)
        return 0.5 * (self.boundary_t(rid, section, lane_id, s) + self.boundary_t(rid, section, inner, s))

    def lane_at(self, rid, s, t):
        for sec in self.sections(rid):
            if sec[0] - 1e-9 <= s <= sec[1] + 1e-9:
                for lane in (*sec[2], *sec[3]):
                    lid = int(lane.get("id"))
                    inner = lid - (1 if lid > 0 else -1)
                    lo, hi = sorted((float(self.boundary_t(rid, sec, lid, s)[0]),
                                     float(self.boundary_t(rid, sec, inner, s)[0])))
                    if lo <= t <= hi:
                        return lid, sec
        raise NetworkError(f"vị trí (s={s}, t={t}) không nằm trong làn nào của đường {rid}")

    def world(self, rid, s, t):
        x, y, h = self.pose(rid, s)
        t = np.broadcast_to(np.asarray(t, dtype=float), x.shape)
        return np.stack([x - t * np.sin(h), y + t * np.cos(h)], axis=1), h

    # ---------- liên kết ----------
    def link(self, rid, end):
        el = self.roads[rid].find(f"./link/{end}")
        if el is None:
            return None
        return el.get("elementType"), el.get("elementId"), el.get("contactPoint")

    def is_connecting(self, rid) -> bool:
        return self.roads[rid].get("junction", "-1") != "-1"

    def junction_end(self, rid):
        """('end' | 'start', junction id) nếu nhánh rid gắn vào giao lộ."""
        for end, name in (("end", "successor"), ("start", "predecessor")):
            link = self.link(rid, name)
            if link and link[0] == "junction":
                return end, link[1]
        return None

    def connections(self, jid):
        out = []
        for c in self.junctions[jid].findall("connection"):
            links = {(int(l.get("from")), int(l.get("to"))) for l in c.findall("laneLink")}
            out.append((c.get("incomingRoad"), c.get("connectingRoad"), c.get("contactPoint"), links))
        return out

    def validate(self) -> None:
        if not self.junctions:
            raise NetworkError("mạng không có junction")
        for rid, road in self.roads.items():
            geoms = self._geom[rid]
            if not geoms or abs(sum(g.length for g in geoms) - self.length(rid)) > 1e-6:
                raise NetworkError(f"đường {rid}: tổng planView không bằng length")
            for a, b in zip(geoms, geoms[1:]):
                x, y, h = _geom_pose(a, a.length)
                if (hypot(float(x) - b.x, float(y) - b.y) > 1e-3 or abs(remainder(float(h) - b.h, 2 * pi)) > 1e-3
                        or abs(a.s + a.length - b.s) > 1e-6):
                    raise NetworkError(f"đường {rid}: planView không liên tục tại s={b.s}")
        for jid in self.junctions:
            incoming = set()
            for inc, con, contact, links in self.connections(jid):
                if inc not in self.roads or con not in self.roads:
                    raise NetworkError(f"junction {jid}: connection tham chiếu đường không có")
                if self.roads[con].get("junction") != jid:
                    raise NetworkError(f"đường nối {con} không có junction={jid}")
                if self.junction_end(inc) is None or self.junction_end(inc)[1] != jid:
                    raise NetworkError(f"nhánh {inc} không liên kết với junction {jid}")
                if contact not in ("start", "end") or not links:
                    raise NetworkError(f"connection {inc}->{con} thiếu contactPoint hoặc laneLink")
                incoming.add(inc)
                end_inc = self.junction_end(inc)[0]
                for lf, lt in links:
                    a = self.lane_end_pose(inc, lf, end_inc)
                    b = self.lane_end_pose(con, lt, contact)
                    gap = hypot(a[0] - b[0], a[1] - b[1])
                    if gap > POSE_TOL_M:
                        raise NetworkError(f"đường nối {con} không chạm làn {lf} của nhánh {inc}: lệch {gap:.3f} m")
                    dh = abs(remainder(a[2] - b[2], pi))
                    if dh > HEADING_TOL_RAD and abs(dh - pi) > HEADING_TOL_RAD:
                        raise NetworkError(f"đường nối {con} lệch hướng với nhánh {inc}")
                    for lane_id, rid in ((lf, inc), (lt, con)):
                        if self._lane(rid, lane_id) is None:
                            raise NetworkError(f"laneLink {lf}->{lt} của {inc}->{con} trỏ tới làn không có")
            if len(incoming) < 3:
                raise NetworkError(f"junction {jid} cần ít nhất ba nhánh vào")

    def lane_end_pose(self, rid, lane_id, end):
        """Vị trí và hướng của tâm làn tại đầu 'start' hoặc 'end' của đường."""
        secs = self.sections(rid)
        sec = secs[0] if end == "start" else secs[-1]
        s = 0.0 if end == "start" else self.length(rid)
        p, h = self.world(rid, s, self.lane_centre_t(rid, sec, lane_id, s))
        return float(p[0, 0]), float(p[0, 1]), float(h[0])

    def _lane(self, rid, lane_id):
        for sec in self.sections(rid):
            for lane in (*sec[2], *sec[3]):
                if int(lane.get("id")) == lane_id:
                    return lane
        return None

    # ---------- nguyên thủy sơn ----------
    def _mark_records(self, lane, s0, s1):
        recs = sorted(lane.findall("roadMark"), key=lambda e: _f(e, "sOffset"))
        out = []
        for i, r in enumerate(recs):
            a = s0 + _f(r, "sOffset")
            b = s0 + _f(recs[i + 1], "sOffset") if i + 1 < len(recs) else s1
            if b > a + 1e-9:
                out.append((a, min(b, s1), r))
        return out

    @staticmethod
    def _paint(rec):
        kind = rec.get("type", "none")
        if kind == "none":
            return None
        width = _f(rec, "width", 0.15)
        if kind in _DOUBLE:
            lt = LineType.DOUBLE
        elif kind == "broken":
            lt = LineType.DASHED
        elif kind == "solid":
            lt = LineType.SOLID
        else:
            return None  # curb, grass...: không phải sơn.
        tokens = kind.split()
        pattern = None
        lines = rec.findall("./type/line")
        if "broken" in tokens:
            pattern = (_f(lines[0], "length"), _f(lines[0], "space")) if lines else DEFAULT_DASH
        shift = float(np.mean([_f(l, "tOffset", 0.0) for l in lines])) if lines else 0.0
        return lt, width, tokens[-1] == "broken", tokens[0] == "broken", pattern, shift

    def road_primitives(self, rid, to_sim, leg):
        """Vạch sơn của các làn trên đường rid, tọa độ qua to_sim."""
        out = []
        connecting = self.is_connecting(rid)
        for si, sec in enumerate(self.sections(rid)):
            s0, s1, left, right, centre = sec
            lanes = [(0, centre)] if centre is not None else []
            lanes += [(int(l.get("id")), l) for l in (*left, *right)]
            outer = {1: max((int(l.get("id")) for l in left), default=None),
                     -1: min((int(l.get("id")) for l in right), default=None)}
            for lid, lane in lanes:
                for ri, (a, b, rec) in enumerate(self._mark_records(lane, s0, s1)):
                    paint = self._paint(rec)
                    if paint is None:
                        continue
                    lt, width, cl, cr, pattern, shift = paint
                    s = np.unique(np.r_[np.arange(a, b, POINT_STEP_M), b])
                    pts, _ = self.world(rid, s, self.boundary_t(rid, sec, lid, s) + shift)
                    mask = np.ones(len(s), bool) if pattern is None else (
                        np.mod(s - a, pattern[0] + pattern[1]) < pattern[0])
                    if connecting:
                        klass = "dotted_extension"
                    elif lid == 0:
                        klass = "centre_line"
                    elif lid == outer[1 if lid > 0 else -1]:
                        klass = "edge_line"
                    else:
                        klass = "lane_line"
                    out.append(MarkPrimitive(f"{rid}/{lid}/{si}.{ri}", leg, klass, f"{rid}/{lid}/{si}.{ri}",
                                             to_sim(pts), mask, width, lt, cl, cr))
        return out

    def object_primitives(self, rid, to_sim, leg):
        out = []
        road = self.roads[rid]
        for obj in road.findall("./objects/object"):
            name = obj.get("name", "")
            s, t, hdg = _f(obj, "s"), _f(obj, "t"), _f(obj, "hdg", 0.0)
            x, y, h = self.pose(rid, s)
            ox, oy = float(x[0]) - t * sin(h[0]), float(y[0]) + t * cos(h[0])
            oh = float(h[0]) + hdg
            corners = {}
            ol = obj.find("outline") if obj.find("outline") is not None else obj.find("./outlines/outline")
            if ol is None:
                raise NetworkError(f"vật thể {obj.get('id')} thiếu outline")
            for i, c in enumerate(ol):
                cid = c.get("id", str(i))
                if c.tag == "cornerLocal":
                    u, v = _f(c, "u"), _f(c, "v")
                    corners[cid] = (ox + u * cos(oh) - v * sin(oh), oy + u * sin(oh) + v * cos(oh))
                elif c.tag == "cornerRoad":
                    p, _ = self.world(rid, _f(c, "s"), _f(c, "t"))
                    corners[cid] = (float(p[0, 0]), float(p[0, 1]))
            kind = obj.get("type")
            if kind == "barrier" and name.startswith("curb"):
                pts = _resample(np.array(list(corners.values())))
                klass = "curb_return" if name.startswith("curbReturn") else "curb"
                out.append(MarkPrimitive(f"{rid}/{obj.get('id')}", leg, klass, f"{rid}/{obj.get('id')}", to_sim(pts), np.ones(len(pts), bool),
                                         0.15, LineType.UNKNOWN, False, False))
                continue
            if kind not in ("crosswalk", "roadMark"):
                continue
            if kind == "roadMark" and name.startswith("edgeLine"):
                # Vạch mép bám dải phân cách: một đường gấp khúc qua mọi cornerReference.
                m = obj.find("./markings/marking")
                pts = _resample(np.array([corners[c.get("id")] for c in m.findall("cornerReference")]))
                out.append(MarkPrimitive(f"{rid}/{obj.get('id')}", leg, "edge_line", f"{rid}/{obj.get('id')}",
                                         to_sim(pts), np.ones(len(pts), bool), _f(m, "width", 0.15),
                                         LineType.SOLID, False, False))
                continue
            klass = "crosswalk_bar" if kind == "crosswalk" else "stop_line"
            for k, m in enumerate(obj.findall("./markings/marking")):
                refs = [corners[c.get("id")] for c in m.findall("cornerReference")]
                if len(refs) < 2:
                    raise NetworkError(f"marking của {obj.get('id')} cần ít nhất hai cornerReference")
                a, b = np.array(refs[0]), np.array(refs[-1])
                n = max(2, int(np.ceil(hypot(*(b - a)) / POINT_STEP_M)) + 1)
                pts = a + (b - a) * np.linspace(0.0, 1.0, n)[:, None]
                line, space = _f(m, "lineLength"), _f(m, "spaceLength", 0.0)
                pos = np.linspace(0.0, hypot(*(b - a)), n)
                mask = np.ones(n, bool) if space <= 0 else np.mod(pos, line + space) < line
                out.append(MarkPrimitive(f"{rid}/{obj.get('id')}/{k}", leg, klass,
                                         f"{rid}/{obj.get('id')}" if klass == "crosswalk_bar" else
                                         f"{rid}/{obj.get('id')}/{k}",
                                         to_sim(pts), mask, _f(m, "width", 0.3), LineType.SOLID, False, False))
        return out

    # ---------- lộ trình ----------
    def resolve_route(self, route):
        """Chèn đường nối nếu lộ trình chỉ nêu hai nhánh liên tiếp."""
        route = list(route)
        out = [route[0]]
        for nxt in route[1:]:
            prev = out[-1]
            if prev not in self.roads or nxt not in self.roads:
                raise NetworkError(f"lộ trình nêu đường không có: {prev}, {nxt}")
            if not self.is_connecting(prev) and not self.is_connecting(nxt):
                found = []
                for jid in self.junctions:
                    for inc, con, contact, _ in self.connections(jid):
                        if inc != prev:
                            continue
                        other = "successor" if contact == "start" else "predecessor"
                        link = self.link(con, other)
                        if link and link[0] == "road" and link[1] == nxt:
                            found.append(con)
                if len(found) != 1:
                    raise NetworkError(f"không tìm được đúng một đường nối {prev}->{nxt} ({len(found)})")
                out.append(found[0])
            out.append(nxt)
        return out


@dataclass(frozen=True)
class RouteBuild:
    segments: tuple[Segment, ...]
    lane_width: float
    layout: RoadLayout
    junction: Junction
    start_s: float
    frame: tuple[float, float, float]
    network: Network
    route: tuple[str, ...]
    ego_lane: int
    curvature_jumps: tuple[float, ...]
    centres: tuple[float, ...] = ()  # t của tâm làn ego trên từng đường của lộ trình.
    stations: tuple[float, ...] = ()  # Station chuỗi tại đầu mỗi đường của lộ trình.

    def to_sim(self, pts):
        x0, y0, h0 = self.frame
        d = np.asarray(pts, dtype=float) - (x0, y0)
        c, s = cos(h0), sin(h0)
        return np.stack([c * d[..., 0] + s * d[..., 1], -s * d[..., 0] + c * d[..., 1]], axis=-1)

    def heading_to_sim(self, h):
        return h - self.frame[2]

    def lane_path(self, roads, s0: float, t0: float):
        """Đường tâm làn (N, 2) trong hệ sim, từ (s0, t0) của đường đầu qua các đường tiếp theo."""
        net = self.network
        roads = net.resolve_route(roads)
        first = roads[0]
        lane, _ = net.lane_at(first, s0, t0)
        pieces = []
        for k, rid in enumerate(roads):
            fwd = _direction(net, roads, k)
            if (lane < 0) != fwd:
                raise NetworkError(f"làn {lane} của đường {rid} ngược chiều đi")
            L = net.length(rid)
            a, b = (s0 if k == 0 else 0.0), L
            if not fwd:
                a, b = (0.0, s0 if k == 0 else L)
            s = np.unique(np.r_[np.arange(a, b, POINT_STEP_M), b])
            if not fwd:
                s = s[::-1]
            pts = []
            for si in s:
                sec = next(x for x in net.sections(rid) if x[0] - 1e-9 <= si <= x[1] + 1e-9)
                pts.append(net.world(rid, si, net.lane_centre_t(rid, sec, lane, si))[0][0])
            pieces.append(np.array(pts))
            if k + 1 < len(roads):
                lane = _next_lane(net, roads, k, lane)
        path = pieces[0]
        for p in pieces[1:]:
            path = np.vstack([path, p[1:] if hypot(*(p[0] - path[-1])) < 0.2 else p])
        return self.to_sim(path)


def _direction(net: Network, roads, k) -> bool:
    """True nếu đường thứ k của lộ trình được đi theo chiều tăng s."""
    rid = roads[k]
    if k == 0:
        end = net.junction_end(rid)
        return end is not None and end[0] == "end"
    if k == len(roads) - 1 and not net.is_connecting(rid):
        end = net.junction_end(rid)
        return end is not None and end[0] == "start"
    prev = roads[k - 1]
    pred = net.link(rid, "predecessor")
    return bool(pred and pred[0] == "road" and pred[1] == prev)


def _next_lane(net: Network, roads, k, lane):
    rid, nxt = roads[k], roads[k + 1]
    if net.is_connecting(nxt):
        for inc, con, _, links in (c for j in net.junctions for c in net.connections(j)):
            if inc == rid and con == nxt:
                to = [t for f, t in links if f == lane]
                if len(to) == 1:
                    return to[0]
        raise NetworkError(f"không có laneLink từ làn {lane} của {rid} sang {nxt}")
    lane_el = net._lane(rid, lane)
    for name in ("successor", "predecessor"):
        link = net.link(rid, name)
        if link and link[0] == "road" and link[1] == nxt:
            l = lane_el.find(f"./link/{name}")
            if l is not None:
                return int(l.get("id"))
    raise NetworkError(f"làn {lane} của đường nối {rid} không có link sang {nxt}")


def build_route(net: Network, route, s0: float, t0: float) -> RouteBuild:
    """Dựng chuỗi Road, layout và Junction cho lộ trình ego (nhánh đến, đường nối, nhánh đi)."""
    net.validate()
    roads = net.resolve_route(route)
    if len(roads) != 3 or net.is_connecting(roads[0]) or not net.is_connecting(roads[1]) \
            or net.is_connecting(roads[2]):
        raise NetworkError("lộ trình ego cần đúng ba đường: nhánh đến, đường nối, nhánh đi")
    for k in range(3):
        if not _direction(net, roads, k):
            raise NetworkError(f"đường {roads[k]} phải được đi theo chiều tăng s (làn id âm)")
    lane0, _ = net.lane_at(roads[0], s0, t0)
    if lane0 >= 0:
        raise NetworkError("làn ego phải có id âm (đi theo chiều tăng s)")
    lanes = [lane0, _next_lane(net, roads, 0, lane0)]
    lanes.append(_next_lane(net, roads, 1, lanes[1]))
    if lanes[0] != lanes[2]:
        raise NetworkError(f"id làn ego không giữ nguyên giữa nhánh đến ({lanes[0]}) và nhánh đi ({lanes[2]})")
    segments, widths, centres, offsets = [], [], [], []
    for rid, lane in zip(roads, lanes):
        centre = None
        secs = net.sections(rid)
        for sec in secs:
            s = np.linspace(sec[0], sec[1], 5)
            tc = net.lane_centre_t(rid, sec, lane, s)
            w = np.abs(net.boundary_t(rid, sec, lane, s) - net.boundary_t(rid, sec, lane - (1 if lane > 0 else -1), s))
            if np.ptp(tc) > 1e-6 or np.ptp(w) > 1e-6:
                raise NetworkError(f"làn ego của đường {rid} có offset hoặc bề rộng đổi dọc đường")
            if centre is not None and abs(centre - tc[0]) > 1e-6:
                raise NetworkError(f"làn ego của đường {rid} đổi offset giữa các section")
            centre = float(tc[0])
            widths.append(float(w[0]))
        centres.append(centre)
    if max(widths) - min(widths) > 1e-6:
        raise NetworkError("bề rộng làn ego đổi dọc lộ trình; Road chỉ có một lane_width")
    width = widths[0]
    jumps, prev_k = [], 0.0
    for rid, tc in zip(roads, centres):
        for g in net._geom[rid]:
            if g.kind == "line":
                kind, L, k1, k0 = "straight", g.length, 0.0, 0.0
            elif g.kind == "arc":
                f = 1.0 - g.k0 * tc
                if f <= 0:
                    raise NetworkError("offset làn lớn hơn bán kính cung")
                kind, L, k1 = "arc", g.length * f, g.k0 / f
                k0 = k1
            else:
                if abs(tc) > 1e-9:
                    raise NetworkError("clothoid kèm offset làn chưa được hỗ trợ trong lộ trình ego")
                kind, L, k1, k0 = "clothoid", g.length, g.k1, g.k0
            if abs(k0 - prev_k) > 1e-9:
                jumps.append(abs(k0 - prev_k))
                if kind == "clothoid":
                    raise NetworkError("clothoid bắt đầu với độ cong khác đoạn trước")
            segments.append(Segment(kind, L, k1))
            prev_k = k1
    # Khung sim: tâm làn ego tại đầu nhánh đến, hướng +x.
    sec0 = net.sections(roads[0])[0]
    p0, h0 = net.world(roads[0], 0.0, net.lane_centre_t(roads[0], sec0, lane0, 0.0))
    frame = (float(p0[0, 0]), float(p0[0, 1]), float(h0[0]))
    road = Road(list(segments), width)
    # Kiểm cuối chuỗi đúng vị trí đầu nhánh đi.
    last = roads[2]
    sec_l = net.sections(last)[-1]
    pe, he = net.world(last, net.length(last), net.lane_centre_t(last, sec_l, lanes[2], net.length(last)))
    starts = (0.0, net.length(roads[0]), net.length(roads[0]) + net.length(roads[1]))
    rb = RouteBuild(tuple(segments), width, None, None, s0, frame, net, tuple(roads), lane0, tuple(jumps),
                    tuple(centres), starts)
    ex, ey = rb.to_sim(pe[0])
    xe, ye, he_sim = road.pose_at(road.length)
    if hypot(ex - xe, ey - ye) > 0.15 or abs(remainder(float(he[0]) - frame[2] - he_sim, 2 * pi)) > 0.01:
        raise NetworkError(f"chuỗi ego không liên tục: lệch {hypot(ex - xe, ey - ye):.3f} m")
    layout = _layout(net, roads, lanes, centres, width)
    junction = _junction(net, rb, road)
    return RouteBuild(tuple(segments), width, layout, junction, s0, frame, net, tuple(roads), lane0, tuple(jumps),
                      tuple(centres), starts)


def _layout(net: Network, roads, lanes, centres, width) -> RoadLayout:
    ego = lanes[0]
    sections, cursor = [], 0.0
    for k, (rid, tc) in enumerate(zip(roads, centres)):
        L = net.length(rid)
        if k == 1:
            sections.append(LaneSection(cursor, width / 2, (Lane(ego, (WidthPolynomial(0.0, width, 0, 0, 0),),
                                                                  None, True, True),), None))
            cursor += L
            continue
        for sec in net.sections(rid):
            s0, s1, left, right, centre = sec
            cuts = {s0, s1}
            for lane in (*left, *right, *([centre] if centre is not None else [])):
                for a, b, _ in net._mark_records(lane, s0, s1):
                    cuts.update((a, b))
            cuts = sorted(cuts)
            for a, b in zip(cuts, cuts[1:]):
                if b - a < 1e-6:
                    continue
                lane_defs = []
                for lane in (*left, *right):
                    lid = int(lane.get("id"))
                    recs = [x for x in net._mark_records(lane, s0, s1) if x[0] <= a + 1e-9 < x[1] + 1e-9]
                    paint = None
                    if recs:
                        p = net._paint(recs[0][2])
                        if p:
                            paint = LanePaint(p[1], p[0], p[2], p[3])
                    w = net._width(lane, np.array([0.0, 0.5 * (b - a), b - a]) + (a - s0))
                    if np.ptp(w) > 1e-6 or len(lane.findall("width")) != 1 or any(
                            abs(_f(e, x)) > 1e-12 for e in lane.findall("width") for x in ("b", "c", "d")):
                        raise NetworkError("bề rộng làn trong nhánh phải là hằng số")
                    lane_defs.append(Lane(lid, (WidthPolynomial(0.0, float(w[0]), 0, 0, 0),), paint,
                                          lane.get("type") in ("driving", "entry", "exit"), lid < 0))
                cp = None
                if centre is not None:
                    recs = [x for x in net._mark_records(centre, s0, s1) if x[0] <= a + 1e-9 < x[1] + 1e-9]
                    if recs and (p := net._paint(recs[0][2])):
                        cp = LanePaint(p[1], p[0], p[2], p[3])
                off = float(net._offset(rid, a)[0]) - tc
                sections.append(LaneSection(cursor + a, off, tuple(lane_defs), cp))
        cursor += L
    geometry = LaneGeometry(tuple(sections), ego)
    first = sections[0]
    from sim.world.road import lane_boundaries
    right, left = lane_boundaries(ego)
    markings = tuple(p.marking(first.boundary_at(b, 0.0), side) if (p := first.paint(b)) else None
                     for b, side in ((left + 1, 1), (left, 1), (right, -1), (right - 1, -1)))
    lo, hi = first.extent(0.0)
    edges = (RoadEdgeSpec(hi, RoadEdgeType.CURB) if hi > 0 else None,
             RoadEdgeSpec(lo, RoadEdgeType.CURB) if lo < 0 else None)
    return RoadLayout(markings, edges, geometry)


def _junction(net: Network, rb: RouteBuild, road: Road) -> Junction:
    roads = rb.route
    approach, exit_ = roads[0], roads[2]
    jid = net.junction_end(approach)[1]
    de = net.pose(approach, net.length(approach))[2][0]  # hướng ego tại giao lộ (hệ xodr).
    legs = {"approach": approach, "exit": exit_}
    for inc in {c[0] for c in net.connections(jid)} - {approach, exit_}:
        end = net.junction_end(inc)[0]
        h = net.pose(inc, net.length(inc) if end == "end" else 0.0)[2][0]
        out = h + pi if end == "end" else h  # hướng rời giao lộ dọc nhánh.
        legs["left" if sin(out - de) >= 0 else "right"] = inc
    label = {rid: leg for leg, rid in legs.items()}
    prims = []
    for rid in net.roads:
        leg = "box" if net.is_connecting(rid) else label.get(rid)
        if leg is None:
            continue
        prims += net.road_primitives(rid, rb.to_sim, leg)
        prims += net.object_primitives(rid, rb.to_sim, leg)
    L0, L1 = net.length(approach), net.length(roads[1])
    stations = {"box_start": L0, "box_end": L0 + L1}
    stop = [p for p in prims if p.leg == "approach" and p.klass == "stop_line"]
    if stop:
        pts = np.vstack([p.points for p in stop])
        stations["approach_stop_line"] = float(np.mean([road.project(x, y).s for x, y in pts]))
    cw = [p for p in prims if p.leg == "exit" and p.klass == "crosswalk_bar"]
    if cw:
        ss = [road.project(x, y).s for p in cw for x, y in p.points]
        stations["exit_crosswalk_near"], stations["exit_crosswalk_far"] = float(min(ss)), float(max(ss))
    ex = [p for p in prims if p.leg == "exit" and p.klass in ("lane_line", "edge_line", "centre_line")]
    if ex:
        stations["exit_paint_start"] = float(min(road.project(x, y).s for p in ex
                                                 for (x, y), on in zip(p.points, p.paint_on) if on))
    heads = []
    for rid, el in net.roads.items():
        leg = "box" if net.is_connecting(rid) else label.get(rid)
        for sg in el.findall("./signals/signal"):
            pts, _ = net.world(rid, _f(sg, "s"), _f(sg, "t"))
            x, y = rb.to_sim(pts[0])
            ctrl = next((c.get("id") for c in net.controllers.values()
                         if any(ct.get("signalId") == sg.get("id") for ct in c.findall("control"))), "")
            heads.append(SignalHead(sg.get("id"), leg or "box", float(x), float(y), ctrl))
    return Junction(tuple(prims), stations, tuple(heads), legs)
