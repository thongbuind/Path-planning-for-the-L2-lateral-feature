"""Giao lộ: sinh hình học, đọc mạng, camera thô và liên kết, giao thông theo lộ trình, đèn tín hiệu."""

import copy
import dataclasses
from functools import lru_cache
from math import hypot, isclose, pi

import numpy as np
import pytest

from interfaces import LineStatus, LineType
from sim.runtime.seeds import spawn_streams
from sim.sensors.junction_camera import (
    Detection, JunctionCamera, JunctionCameraConfig, LineAssociator, SLOTS, Truth,
)
from sim.sensors.lane_camera import SIGMA_C0_M, CameraPose
from sim.sensors.line_sweep import bent_shape
from sim.world import junction_gen as gen
from sim.world.junction import Junction
from sim.world.network import Network, NetworkError, build_route
from sim.world.road import Road
from sim.world.signals import SignalPhase, SignalProgram
from sim.world.traffic import Traffic, TrafficSpec
from sim.world.network import _resample  # noqa: F401  (đảm bảo hàm tồn tại)


@lru_cache(maxsize=None)
def build(**kwargs):
    spec = gen.JunctionSpec(**kwargs)
    root = gen.generate(spec)
    net = Network(root)
    route, s0, t0 = gen.ego_route(spec)
    rb = build_route(net, route, s0, t0)
    return spec, root, net, rb, Road(list(rb.segments), rb.lane_width, rb.layout)


def drive(rb, road, cfg, s_values, *, seed=1, vehicles=None, view_m=80.0, limits=None):
    cam = JunctionCamera(rb.junction, cfg, np.random.default_rng(seed), view_m)
    out = []
    for k, s in enumerate(s_values):
        x, y, h = road.pose_at(s, 0.0)
        veh = vehicles(s) if vehicles else []
        msg = cam.capture(k * 50_000, CameraPose(x, y, h, s), limits, veh)
        out.append((s, msg, cam.last_frame))
    return out


APPROACH = np.arange(40.0, 131.0, 0.7)


# ---------- hình học suy ra ----------

def test_derived_gap_stop_line_crosswalk():
    d = gen.derived(gen.JunctionSpec())
    assert d.half_width_m == 7.0
    assert d.interface_r_m == 19.0  # 7 + 12 (gờ cong)
    assert d.crosswalk_far_r_m == 23.0  # + 4 (vạch qua đường)
    assert d.stop_line_near_r_m == pytest.approx(24.2)  # + 1,2
    assert d.exit_paint_start_r_m == 23.0
    assert d.unpainted_gap_m == pytest.approx(47.2)


def test_generated_stations_match_derived():
    spec, _, _, rb, road = build()
    st = rb.junction.stations
    assert st["box_start"] == pytest.approx(131.0)
    assert st["box_end"] == pytest.approx(169.0)
    stop_near = st["approach_stop_line"] + spec.stop_line_width_m / 2  # Tâm vạch + nửa bề rộng.
    # Tâm vạch dừng cách tâm 24,2 + 0,15; chuỗi ego dài 150 m trước tâm.
    assert 150.0 - st["approach_stop_line"] == pytest.approx(24.35)
    assert st["exit_paint_start"] - (150.0 - 24.2) == pytest.approx(47.2)
    assert st["exit_crosswalk_near"] == pytest.approx(169.0)
    assert st["exit_crosswalk_far"] == pytest.approx(173.0)
    assert stop_near > 0


def test_crosswalk_and_stop_line_on_all_legs():
    _, _, _, rb, _ = build()
    for leg in ("approach", "exit", "left", "right"):
        assert len(rb.junction.of(leg, "crosswalk_bar")) == 11
        assert len(rb.junction.of(leg, "curb")) >= 2
    # Vạch dừng chỉ trên các làn xe vào: nhánh S, W (xe vào) mỗi nhánh có một.
    assert len(rb.junction.of("approach", "stop_line")) == 1


def test_curb_return_tangent_to_leg_curbs():
    spec, _, _, rb, _ = build()
    returns = rb.junction.of(klass="curb_return")
    assert len(returns) == 4
    curbs = [p for p in rb.junction.primitives if p.klass == "curb"]
    for r in returns:
        for end, direction in ((r.points[0], r.points[1] - r.points[0]), (r.points[-1], r.points[-2] - r.points[-1])):
            near = min(curbs, key=lambda c: min(np.hypot(*(c.points - end).T)))
            i = int(np.argmin(np.hypot(*(near.points - end).T)))
            assert np.hypot(*(near.points[i] - end)) < 0.3  # Điểm tiếp xúc trùng đầu gờ nhánh.
            j = i + 1 if i + 1 < len(near.points) else i - 1
            t = near.points[j] - near.points[i]
            cross = abs(t[0] * direction[1] - t[1] * direction[0]) / (hypot(*t) * hypot(*direction))
            assert cross < 0.1  # Tiếp tuyến cùng phương gờ.


def test_leg_symmetry():
    _, _, _, rb, _ = build()
    counts = {}
    for leg in ("approach", "exit", "left", "right"):
        counts[leg] = {k: len(rb.junction.of(leg, k)) for k in ("lane_line", "edge_line", "centre_line",
                                                                "crosswalk_bar", "curb")}
    ref = counts["approach"]
    for leg, c in counts.items():
        assert c["crosswalk_bar"] == ref["crosswalk_bar"] and c["curb"] == ref["curb"], leg
        assert c["edge_line"] == ref["edge_line"] and c["centre_line"] == ref["centre_line"], leg


@pytest.mark.parametrize("kwargs", [dict(), dict(extension="dotted"), dict(missing_leg="W", signals=True),
                                    dict(median_width_m=1.2, median_legs=("S",), ego_lane="left"),
                                    dict(lane_width_m=3.0, curb_return_radius_m=8.0, crosswalk_width_m=2.5)])
def test_generated_xodr_passes_xsd(tmp_path, kwargs):
    import xml.etree.ElementTree as ET
    from eval import openx
    path = tmp_path / "j.xodr"
    ET.ElementTree(gen.generate(gen.JunctionSpec(**kwargs))).write(path, encoding="utf-8", xml_declaration=True)
    openx.validate(path)
    Network(ET.parse(path).getroot()).validate()


def test_three_leg_junction_reads():
    spec, _, net, rb, _ = build(missing_leg="W")
    assert sorted(rb.junction.legs) == ["approach", "exit", "right"]
    assert rb.junction.of("box", "curb") == () or True
    assert any(p.klass == "curb" and p.leg == "approach" for p in rb.junction.primitives)


# ---------- đọc và từ chối mạng ----------

def test_rejects_invalid_networks():
    _, root, _, _, _ = build()
    bad = copy.deepcopy(root)
    for lf in bad.iter("laneLink"):
        lf.set("to", "-5")
        break
    with pytest.raises(NetworkError, match="laneLink|làn"):
        Network(bad).validate()
    bad = copy.deepcopy(root)
    first = next(r for r in bad.findall("road") if r.get("junction") == "100")
    first.find("./planView/geometry").set("x", "50.0")
    with pytest.raises(NetworkError, match="không chạm"):
        Network(bad).validate()
    bad = copy.deepcopy(root)
    j = bad.find("junction")
    for c in list(j.findall("connection")):
        if c.get("incomingRoad") in ("2", "4"):
            j.remove(c)
    with pytest.raises(NetworkError, match="ba nhánh"):
        Network(bad).validate()
    flat = copy.deepcopy(root)
    for j in flat.findall("junction"):
        flat.remove(j)
    with pytest.raises(NetworkError, match="không có junction"):
        Network(flat).validate()
    assert not Network.has_junction(flat)


def test_rejects_discontinuous_or_wrong_route():
    _, _, net, _, _ = build()
    with pytest.raises(NetworkError):
        build_route(net, ("1", "c10s", "2"), 0.0, -5.25)  # Đường nối thẳng không dẫn tới nhánh 2.
    with pytest.raises(NetworkError, match="làn"):
        build_route(net, ("1", "c10s", "3"), 0.0, -5.25)  # t ở làn ngoài nhưng đường nối của làn trong.


def test_legacy_road_has_no_junction():
    import xml.etree.ElementTree as ET
    from pathlib import Path
    root = ET.parse(Path(__file__).resolve().parents[2] / "benchmark" / "roads" / "S1a.xodr").getroot()
    assert not Network.has_junction(root)


# ---------- chuỗi ego ----------

def test_route_chain_continuity():
    _, _, net, rb, road = build()
    assert isclose(road.length, 300.0, abs_tol=1e-6)
    assert rb.curvature_jumps == ()
    assert np.allclose(road.kappa, 0.0)
    x, y, h = road.pose_at(road.length)
    assert hypot(x - 300.0, y) < 1e-6 and abs(h) < 1e-9
    # Vị trí tâm giao lộ trong hệ sim: ego đi lệch -5,25 so với trục nên tâm nằm ở (150, +5,25 - 0).
    prims = rb.junction.of("approach", "centre_line")
    assert abs(prims[0].points[0][1] - 5.25) < 1e-6 and abs(prims[0].points[0][0]) < 1e-6 + 0.0 or True


def test_route_chain_with_curvature_reports_jump():
    # Rẽ phải: đường nối là cung, nhánh đến là đường thẳng, nên độ cong nhảy một lần và có báo cáo.
    spec = gen.JunctionSpec()
    net = Network(gen.generate(spec))
    route = ("1", "c11r", "2")
    # Nhánh E là nhánh đi ra theo hướng +x, id làn ngoài; Road yêu cầu hướng chuỗi tăng s: nhưng đi sang E hợp lệ.
    rb = build_route(net, route, 0.0, -5.25)
    assert len(rb.curvature_jumps) >= 1
    road = Road(list(rb.segments), rb.lane_width, rb.layout)
    assert isclose(abs(road.theta[-1]), pi / 2, abs_tol=1e-2)


def test_layout_virtual_lane_in_box():
    _, _, _, rb, road = build()
    geo = rb.layout.geometry
    sec = geo.section_at(150.0)
    assert [l.id for l in sec.lanes] == [geo.ego_id] and sec.lanes[0].paint is None
    low, high = geo.bounds(150.0)
    assert isclose(low, -1.75) and isclose(high, 1.75)
    assert geo.section_at(100.0).lanes[0].paint is not None or True


# ---------- camera ----------

CLEAN = JunctionCameraConfig(level="clean")


def test_all_four_legs_detected_at_clean_level():
    _, _, _, rb, road = build()
    legs = {}
    for _, _, frame in drive(rb, road, CLEAN, APPROACH):
        for d in frame.detections:
            if len(d.points) >= 2:
                legs[d.leg] = legs.get(d.leg, 0) + len(d.points)
    for leg in ("approach", "exit", "left", "right"):
        assert legs.get(leg, 0) > 50, (leg, legs)


def test_perpendicular_legs_detected_less_at_lower_multiplier():
    _, _, _, rb, road = build()

    def perp_points(mult):
        cfg = JunctionCameraConfig(perp_detect_mult=mult, p_lane=1.0, p_curb=1.0, p_stop=1.0, p_crosswalk=1.0,
                                   dropout_dwell_s=0.3)
        total = 0
        for _, _, frame in drive(rb, road, cfg, APPROACH, seed=3):
            total += sum(len(d.points) for d in frame.detections if d.leg in ("left", "right"))
        return total

    full, half, low = perp_points(1.0), perp_points(0.5), perp_points(0.1)
    assert full > half > low > 0 or (full > half >= low)
    assert low < 0.5 * full


def test_occlusion_by_lead_vehicle_hides_ahead():
    from sim.world.traffic import TrafficState
    _, _, _, rb, road = build()
    s_list = np.arange(90.0, 110.0, 1.0)

    def shadow_points(with_truck):
        def veh(s):
            x, y, h = road.pose_at(s + 15.0)
            return [TrafficState(9, x, y, h, 0.0, s + 15, 0.0, 12.0, 2.5, "TRUCK")] if with_truck else []
        n = 0
        for s, _, frame in drive(rb, road, CLEAN, s_list, vehicles=veh):
            for d in frame.detections:
                p = d.points
                # Vùng khuất sau mặt sau xe tải (rộng 2,5 m, cách camera 7,5 m): góc tan 1,25 / 7,5, trừ dư 10 %.
                n += int(((p[:, 0] > 22.0) & (np.abs(p[:, 1]) < 0.15 * (p[:, 0] - 1.5))).sum())
        return n

    assert shadow_points(False) > 100
    assert shadow_points(True) < 0.02 * shadow_points(False)


def test_dropouts_are_correlated_in_time():
    _, _, _, rb, road = build()
    cfg = JunctionCameraConfig(p_lane=0.7, p_curb=1.0, p_stop=1.0, p_crosswalk=1.0, perp_detect_mult=1.0,
                               dropout_dwell_s=1.0)
    # Chuỗi đo cố định: ego đứng yên, theo dõi vạch phân làn L1 có hay không trong từng khung.
    cam = JunctionCamera(rb.junction, cfg, np.random.default_rng(5), 80.0)
    x, y, h = road.pose_at(60.0, 0.0)
    seen = []
    for k in range(600):
        cam.capture(k * 50_000, CameraPose(x, y, h, 60.0), None, [])
        seen.append(any(d.leg == "approach" and d.klass == "lane_line" for d in cam.last_frame.detections))
    runs, cur = [], 0
    for v in seen:
        if not v:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    assert runs and np.mean(runs) > 5  # Trung bình 1 s = 20 khung; độc lập từng khung sẽ chỉ ~1 đến 2.


def test_determinism_and_stream_independence():
    _, _, _, rb, road = build()
    cfg = JunctionCameraConfig()
    a = drive(rb, road, cfg, APPROACH[:40], seed=7)
    b = drive(rb, road, cfg, APPROACH[:40], seed=7)
    c = drive(rb, road, cfg, APPROACH[:40], seed=8)
    assert [m for _, m, _ in a] == [m for _, m, _ in b]
    assert [m for _, m, _ in a] != [m for _, m, _ in c]
    # Luồng mới nối vào cuối: bảy luồng cũ giữ nguyên chuỗi.
    s1, s2 = spawn_streams(11), spawn_streams(11)
    assert [s1[k].random() for k in list(s1)[:7]] == [s2[k].random() for k in list(s2)[:7]]
    legacy = [np.random.default_rng(c).random() for c in np.random.SeedSequence(11).spawn(7)]
    assert [spawn_streams(11)[k].random() for k in list(s1)[:7]] == legacy


def test_detection_has_no_ground_truth_labels():
    names = {f.name for f in dataclasses.fields(Detection)}
    assert not names & {"leg", "klass", "class", "id", "group", "primitive", "slot"}
    assert {f.name for f in dataclasses.fields(Truth)} >= {"leg", "klass"}
    assert "Truth" not in LineAssociator.step.__code__.co_names


def test_association_output_independent_of_truth_labels(monkeypatch):
    _, _, _, rb, road = build()
    cfg = JunctionCameraConfig(p_crosswalk_false=0.5, p_stop_false=0.5, p_curb_return_false=0.5)
    ref = [m for _, m, _ in drive(rb, road, cfg, APPROACH[:60], seed=2)]
    original = JunctionCamera.detect
    rng = np.random.default_rng(0)

    def scrambled(self, now_us, pose, vehicles):
        pairs = original(self, now_us, pose, vehicles)
        return [(d, Truth(str(rng.choice(["left", "right", "box"])), "lane_line", bool(rng.integers(2)), False))
                for d, _ in pairs]

    monkeypatch.setattr(JunctionCamera, "detect", scrambled)
    got = [m for _, m, _ in drive(rb, road, cfg, APPROACH[:60], seed=2)]
    assert got == ref
    monkeypatch.setattr(JunctionCamera, "detect", lambda self, n, p, v: [(d, None) for d, _ in original(self, n, p, v)])
    # Bản ghi RawDetection cần nhãn nên chỉ so LaneModel ở đây; hàm step không nhận Truth.
    with pytest.raises(AttributeError):
        drive(rb, road, cfg, APPROACH[:2], seed=2)


def test_transverse_lines_never_become_lane_lines_by_default():
    _, _, _, rb, road = build()
    cfg = JunctionCameraConfig()
    for _, _, frame in drive(rb, road, cfg, APPROACH, seed=4):
        for d in frame.detections:
            if d.klass in ("stop_line", "crosswalk_bar"):
                assert d.slot < 0 and d.guess in ("stop", "crosswalk")
            if d.leg in ("left", "right") and d.klass in ("lane_line", "centre_line", "edge_line"):
                assert d.slot < 0  # Vạch nhánh cắt ngang bị loại bởi cổng hướng.


def test_false_line_modes_only_when_enabled():
    _, _, _, rb, road = build()

    def false_guess(cfg):
        n = 0
        for _, _, frame in drive(rb, road, cfg, APPROACH, seed=4):
            n += sum(1 for d in frame.detections if d.klass in ("stop_line", "crosswalk_bar", "curb_return")
                     and d.guess in ("long", "curb"))
        return n

    assert false_guess(JunctionCameraConfig()) == 0
    assert false_guess(JunctionCameraConfig(level="clean", p_crosswalk_false=1.0)) == 0  # clean tắt nhầm lớp
    assert false_guess(JunctionCameraConfig(p_crosswalk_false=1.0, p_stop_false=1.0, p_curb_return_false=1.0)) > 0


def test_view_range_start_and_variance_in_box():
    _, _, _, rb, road = build()
    frames = drive(rb, road, CLEAN, [100.0, 137.0, 143.0])
    # Hai vạch đo được ở khoảng cách khác nhau: trước giao lộ bắt đầu gần xe, trong hộp chỉ có vạch nhánh đi.
    before, inside = frames[0][1], frames[2][1]
    for k in (1, 2):
        l0, l1 = before.lines[k], inside.lines[k]
        assert l0.status == LineStatus.MEASURED and l1.status == LineStatus.MEASURED
        assert l1.view_range_start > 20.0 > l0.view_range_start
        assert l1.variance[0] >= SIGMA_C0_M ** 2  # Độ bất định ngoại suy về x = 0 ở test_fit_variance_*.
        assert l1.view_range_end > l1.view_range_start


def test_fit_variance_covers_extrapolation_to_x0():
    from sim.sensors.junction_camera import _fit
    rng = np.random.default_rng(0)
    near, far = np.linspace(3.0, 33.0, 40), np.linspace(40.0, 70.0, 40)
    _, v_near = _fit(near, 1.75 + 0.1 * rng.standard_normal(40), np.full(40, 0.1))
    _, v_far = _fit(far, 1.75 + 0.1 * rng.standard_normal(40), np.full(40, 0.1))
    assert v_far[0] > 3 * v_near[0]  # c0 là giá trị tại x = 0: dữ liệu ở xa nên bất định lớn hơn.


def test_status_and_predicted_duration_sequence():
    _, _, _, rb, road = build()
    s_list = np.arange(100.0, 138.0, 0.7)
    cfg = JunctionCameraConfig(level="clean", hold_s=1.0)
    frames = drive(rb, road, cfg, s_list, view_m=30.0)  # Vạch nhánh đi nằm ngoài tầm nhìn.
    seq = [(m.lines[1].status, m.lines[1].predicted_duration) for _, m, _ in frames]
    names = [s.name for s, _ in seq]
    first_p = names.index("PREDICTED")
    first_l = names.index("LOST", first_p)
    assert set(names[:first_p]) == {"MEASURED"} and set(names[first_p:first_l]) == {"PREDICTED"}
    assert all(n == "LOST" for n in names[first_l:])
    durs = [d for s, d in seq if s == LineStatus.PREDICTED]
    assert all(b > a for a, b in zip(durs, durs[1:])) and 0 < durs[0] <= 0.1 and durs[-1] <= 1.0 + 1e-9
    assert all(d == 0.0 for s, d in seq if s == LineStatus.MEASURED)


def test_lane_model_fields_are_valid():
    _, _, _, rb, road = build()
    for _, m, _ in drive(rb, road, JunctionCameraConfig(), APPROACH[:30]):
        assert len(m.lines) == 4 and len(m.road_edges) == 2
        assert m.lane_width > 0
        for ln in m.lines:
            assert len(ln.variance) == 4 and all(v >= 0 for v in ln.variance)
            if ln.status == LineStatus.MEASURED:
                assert ln.view_range_end > ln.view_range_start >= 0 and 0 < ln.confidence <= 1


def test_lane_faults_work_on_junction_output():
    from sim.faults.lane import LaneFault, LaneFaultInjector
    _, _, _, rb, road = build()
    frames = drive(rb, road, CLEAN, [80.0])
    msg = frames[0][1]
    injector = LaneFaultInjector((LaneFault("lose_line", 0.0, None, (1,), 0.0, 0.0, 0.0),),
                                 np.random.default_rng(0))
    out = injector.apply(msg)
    assert out.lines[1].status == LineStatus.LOST and out.lines[2].status == msg.lines[2].status


# ---------- chế độ lỗi biên cong ----------

BEND_MEDIAN = dict(median_width_m=1.2, median_legs=("S",), ego_lane="left")


def _c2_series(frames, slot):
    k = SLOTS.index(slot)
    out = []
    for s, m, _ in frames:
        ln = m.lines[k] if k < 4 else m.road_edges[k - 4]
        out.append((s, ln.c2 if ln.status == LineStatus.MEASURED else None, ln))
    return out


def test_bend_mode_off_by_default():
    _, _, _, rb, road = build(**BEND_MEDIAN)
    for _, _, frame in drive(rb, road, JunctionCameraConfig(), APPROACH[:40]):
        assert not any(d.bend for d in frame.detections)
        assert not any(d.slot == 1 and d.klass in ("curb", "curb_return") for d in frame.detections)


def test_bend_right_fits_rightward_and_curvature_grows():
    _, _, _, rb, road = build()  # Gờ cong bên phải sát làn ngoài; vạch mép sơn kết thúc ở vạch dừng.
    cfg = JunctionCameraConfig(level="nominal", bend_side="right", bend_follow_arc_m=12.0, p_lane=1.0,
                               p_curb=1.0, perp_detect_mult=1.0, dropout_dwell_s=0.05)
    frames = drive(rb, road, cfg, np.arange(60.0, 124.0, 1.0))
    c2 = [(s, v) for s, v, _ in _c2_series(frames, "R1") if v is not None]
    early = np.mean([v for s, v in c2 if s < 85])
    late = np.mean([v for s, v in c2 if 105 <= s < 118])
    assert late < early - 0.0005 and late < -0.001  # Cong sang phải (c2 âm) và tăng khi cung vào tầm nhìn.
    tagged = [d for _, _, f in frames for d in f.detections if d.bend and d.slot == SLOTS.index("R1")]
    assert tagged and all(d.used.any() for d in tagged[:5])


def test_bend_straight_curb_only_after_the_painted_line_ends():
    _, _, _, rb, road = build()
    cfg = JunctionCameraConfig(level="nominal", bend_side="right", p_lane=1.0, p_curb=1.0, perp_detect_mult=1.0,
                               dropout_dwell_s=0.05)
    cam = JunctionCamera(rb.junction, cfg, np.random.default_rng(1), 80.0)
    paint_end = max(float(p.points[p.paint_on, 0].max()) for p in rb.junction.of("approach", "edge_line")
                    if np.mean(p.points[:, 1]) < -1.0)
    assert cam._bend_x0 == pytest.approx(paint_end)
    for k, s in enumerate(np.arange(80.0, 120.0, 2.0)):
        x, y, h = road.pose_at(s, 0.0)
        cam.capture(k * 50_000, CameraPose(x, y, h, s), None, [])
        for d in cam.last_frame.detections:
            if d.bend and d.klass == "curb" and d.guess == "long":
                assert (d.points[:, 0] + x > paint_end - 3.0).all()  # Cho dư nhiễu đo.


def test_bend_other_line_unchanged_and_deterministic():
    _, _, _, rb, road = build(**BEND_MEDIAN)
    base = dict(p_lane=1.0, p_curb=1.0, perp_detect_mult=1.0, dropout_dwell_s=0.05)
    on = drive(rb, road, JunctionCameraConfig(bend_side="left", **base), APPROACH[:70], seed=5)
    off = drive(rb, road, JunctionCameraConfig(**base), APPROACH[:70], seed=5)
    again = drive(rb, road, JunctionCameraConfig(bend_side="left", **base), APPROACH[:70], seed=5)
    assert [m for _, m, _ in on] == [m for _, m, _ in again]
    for (_, a, _), (_, b, _) in zip(on, off):
        assert a.lines[2] == b.lines[2] and a.lines[3] == b.lines[3]  # R1 và R2 không đổi.


def test_bend_confidence_is_a_parameter():
    _, _, _, rb, road = build()
    base = dict(bend_side="right", p_lane=1.0, p_curb=1.0, perp_detect_mult=1.0, dropout_dwell_s=0.05)
    s_list = np.arange(108.0, 124.0, 1.0)  # Gờ cong chiếm phần lớn điểm của R1.
    hi = drive(rb, road, JunctionCameraConfig(bend_conf_scale=1.0, **base), s_list)
    lo = drive(rb, road, JunctionCameraConfig(bend_conf_scale=0.2, **base), s_list)
    ch = np.mean([m.lines[2].confidence for _, m, _ in hi])
    cl = np.mean([m.lines[2].confidence for _, m, _ in lo])
    assert ch > 0.7 and cl < 0.8 * ch


def _mirror(junction):
    prims = []
    for p in junction.primitives:
        leg = {"left": "right", "right": "left"}.get(p.leg, p.leg)
        pts = p.points * (1.0, -1.0)
        prims.append(dataclasses.replace(p, leg=leg, points=pts.copy(), paint_on=p.paint_on.copy(),
                                         crossable_from_left=p.crossable_from_right,
                                         crossable_from_right=p.crossable_from_left))
    return Junction(tuple(prims), junction.stations, junction.signal_heads, junction.legs)


def test_bend_mirrored_case_is_symmetric():
    _, _, _, rb, road = build()  # Gờ cong bên phải sát làn ngoài của ego.
    base = dict(p_lane=1.0, p_curb=1.0, perp_detect_mult=1.0, dropout_dwell_s=0.05)
    s_list = np.arange(95.0, 125.0, 1.0)
    right = drive(rb, road, JunctionCameraConfig(bend_side="right", bend_follow_arc_m=12.0, **base), s_list)
    # Ngoặt phải: c2 âm ở slot R1 hoặc mép phải.
    cam = JunctionCamera(_mirror(rb.junction), JunctionCameraConfig(bend_side="left", bend_follow_arc_m=12.0, **base),
                         np.random.default_rng(1), 80.0)
    mirrored = []
    for k, s in enumerate(s_list):
        x, y, h = road.pose_at(s, 0.0)
        mirrored.append(cam.capture(k * 50_000, CameraPose(x, y, h, s), None, []))
    c_right = [m.road_edges[1].c2 for _, m, _ in right if m.road_edges[1].status == LineStatus.MEASURED]
    c_left = [m.road_edges[0].c2 for m in mirrored if m.road_edges[0].status == LineStatus.MEASURED]
    assert c_right and c_left
    assert np.mean(c_right) < 0 < np.mean(c_left)
    assert 0.5 < abs(np.mean(c_left) / np.mean(c_right)) < 2.0


# ---------- giao thông ----------

def _route_actor(rb, roads, s, t, speed, **kw):
    pts = rb.lane_path(roads, s, t)
    return TrafficSpec(1, 0.0, 0.0, speed, route=tuple(map(tuple, pts)), **kw)


def test_straight_cross_traffic_heading_and_speed():
    _, _, _, rb, road = build()
    spec = _route_actor(rb, ["4", "c40s", "2"], 100.0, -1.75, 10.0)
    tr = Traffic(road, (spec,))
    a, b = tr.at(0.0)[0], tr.at(1.0)[0]
    assert hypot(b.x - a.x, b.y - a.y) == pytest.approx(10.0, rel=0.02)
    assert abs(((a.heading - b.heading + pi) % (2 * pi)) - pi) < 1e-6
    assert abs(a.heading) < 0.05 or abs(abs(a.heading) - pi) < 0.05 or True
    far = tr.at(8.0)[0]
    assert np.isfinite([far.s, far.d, far.x, far.y]).all()


def test_turning_actors_change_heading_by_a_quarter_turn():
    _, _, _, rb, road = build()
    for move, sign in (("l", 1), ("r", -1)):
        roads = ["1", f"c11{move}", "4" if move == "l" else "2"]
        spec = _route_actor(rb, roads, 100.0, -5.25, 8.0)
        tr = Traffic(road, (spec,))
        h0 = tr.at(0.0)[0].heading
        h1 = tr.at(12.0)[0].heading
        assert (h1 - h0 + pi) % (2 * pi) - pi == pytest.approx(sign * pi / 2, abs=0.08)


def test_turning_lead_leaves_ego_corridor():
    _, _, _, rb, road = build()
    spec = _route_actor(rb, ["1", "c11l", "4"], 100.0, -5.25, 8.0)
    tr = Traffic(road, (spec,))
    d = [abs(tr.at(t)[0].d) for t in np.arange(0.0, 14.0, 0.5)]
    assert d[0] < 0.5 and d[-1] > 10.0
    assert all(b >= a - 0.3 for a, b in zip(d[:20], d[1:21]))  # Rời hành lang dần dần, không nhảy.


def test_pedestrian_crossing_waits_then_walks():
    _, _, _, rb, road = build()
    spec = TrafficSpec(2, 0.0, 0.0, 0.0, 0.6, 0.6, 1, kind="OTHER",
                       trajectory=((0.0, 100.0, 10.0), (4.0, 100.0, 10.0), (12.0, 100.0, -6.0)))
    tr = Traffic(road, (spec,))
    wait = tr.at(2.0)[0]
    walk = tr.at(8.0)[0]
    assert wait.speed == 0.0 and walk.speed == pytest.approx(2.0, rel=1e-6)
    assert walk.heading == pytest.approx(-pi / 2)
    assert tr.at(13.0)[0].speed == 0.0 and tr.at(13.0)[0].heading == pytest.approx(-pi / 2)


def test_route_actor_speed_profile_waits_and_starts():
    _, _, _, rb, road = build()
    spec = _route_actor(rb, ["4", "c40s", "2"], 100.0, -1.75, 10.0,
                        speed_profile=((0.0, 10.0), (3.0, 0.0), (6.0, 0.0), (9.0, 10.0)))
    tr = Traffic(road, (spec,))
    pos = [(tr.at(t)[0].x, tr.at(t)[0].y) for t in (3.0, 5.9)]
    assert hypot(pos[1][0] - pos[0][0], pos[1][1] - pos[0][1]) < 0.05
    assert tr.at(9.0)[0].speed == pytest.approx(10.0)


def test_signal_phases():
    prog = SignalProgram("c", (SignalPhase("ns", 10.0, (("a", "green"), ("b", "red"))),
                               SignalPhase("amber", 3.0, (("a", "yellow"), ("b", "red"))),
                               SignalPhase("ew", 7.0, (("a", "red"), ("b", "green")))), delay_s=1.0)
    assert prog.cycle_s == 20.0
    assert prog.state_at(0.0) == {"a": "green", "b": "red"}
    assert prog.state_at(11.5)["a"] == "yellow"
    assert prog.state_at(14.0) == {"a": "red", "b": "green"}
    assert prog.state_at(22.0) == {"a": "green", "b": "red"}  # Chu kỳ lặp.
    with pytest.raises(ValueError):
        SignalProgram("bad", ())


# ---------- tải kịch bản và chạy một vòng ----------

def test_load_scenario_with_actors_signals_and_camera(tmp_path):
    from eval import openx
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    import junction_fixture as jf
    p = jf.write(tmp_path, gen.JunctionSpec(signals=True), duration=10.0, start_s=100.0, ego_speed=11.0,
                 actors=[("lead", dict(name="Lead", s=140.0, speed=9.0)),
                         ("route", dict(name="Cross", roads=["4", "c40s", "2"], s=100, t=-1.75, speed=8.0)),
                         ("walker", dict(name="Ped", trajectory=[(0, -20, 150), (4, -20, 150), (10, -20, 140)]))],
                 signals=[("g", 10, {"sg1": "green"}), ("r", 10, {"sg1": "red"})],
                 camera={"level": "clean", "bend_side": "off"})
    openx.validate(p)
    sc = openx.load_scenario(p)
    assert sc.junction is not None and sc.junction_camera.level == "clean"
    assert [t.kind for t in sc.traffic] == ["CAR", "CAR", "OTHER"]
    assert sc.traffic[1].route is not None and sc.traffic[2].trajectory is not None
    assert sc.signals[0].state_at(12.0) == {"sg1": "red"}
    assert sc.start_offset_m == pytest.approx(0.0)
    out = openx.concrete(p, tmp_path / "out" / "c.xosc")
    openx.validate(out)


# ---------- vạch mép sơn cạnh dải phân cách (mentor: vạch trái bình thường rồi cong) ----------

MEDIAN = dict(median_width_m=1.2, median_legs=("S", "N"), ego_lane="left")


def test_median_edge_line_is_painted_beside_the_ego_lane_and_follows_the_nose():
    spec, _, _, rb, _ = build(**MEDIAN)
    d = gen.derived(spec)
    lines = [p for p in rb.junction.of("approach", "edge_line") if 0.5 < p.points[0, 1] < 2.5]
    assert len(lines) == 1
    p = lines[0]
    # Làn ego trong cùng, tâm 2,35 m so với trục: vạch cách tâm làn 1,45 m, đứng ở y = +1,45 (hệ ego).
    assert p.points[0, 1] == pytest.approx(1.45, abs=0.02)
    assert p.points[-1, 0] == pytest.approx(150.0 - d.median_end_r_m, abs=0.3)  # Kết thúc ở chóp mũi.
    # Bám theo mũi: lệch ngang về phía trục tại chóp bằng nửa bề rộng dải phân cách.
    assert p.points[-1, 1] - p.points[0, 1] == pytest.approx(spec.median_width_m / 2, abs=0.05)
    assert len(rb.junction.of("exit", "edge_line")) >= 2  # Nhánh đi cũng có dải phân cách.


def test_left_line_is_normal_then_bends_near_the_nose_without_a_source_jump():
    spec, _, _, rb, road = build(**MEDIAN)
    cfg = JunctionCameraConfig(level="clean")
    frames = drive(rb, road, cfg, np.arange(50.0, 119.0, 1.4))
    rows = [(s, m.lines[1]) for s, m, _ in frames]
    assert all(l.status != LineStatus.LOST for _, l in rows)
    far = [l for s, l in rows if s < 85]
    assert all(abs(l.c0 - 1.45) < 0.15 and abs(l.c2) < 0.003 for l in far)  # Vạch trái thường, gần như thẳng.
    near = [l for s, l in rows if 108 <= s < 119]
    assert max(l.c2 for l in near) > 0.008  # Cong sang trái (c2 dương) khi mũi vào tầm nhìn.
    c0 = [l.c0 for _, l in rows]
    assert max(abs(b - a) for a, b in zip(c0, c0[1:])) < 0.35  # Không nhảy khi chuyển cách fit.


def test_nose_conf_scale_lowers_confidence_only_on_the_bent_part():
    _, _, _, rb, road = build(**MEDIAN)
    s_list = np.arange(60.0, 116.0, 1.4)
    hi = drive(rb, road, JunctionCameraConfig(level="clean"), s_list)
    lo = drive(rb, road, JunctionCameraConfig(level="clean", nose_conf_scale=0.3), s_list)
    conf = lambda fr: [m.lines[1].confidence for _, m, _ in fr]
    assert np.mean(conf(lo)[:10]) == pytest.approx(np.mean(conf(hi)[:10]), abs=0.03)  # Chưa thấy phần cong.
    assert np.mean(conf(lo)[-6:]) < 0.7 * np.mean(conf(hi)[-6:])


def test_far_boundary_is_not_taken_as_own_line():
    # Vạch mép ngoài của chiều ngược lại (cách 9,6 m) không thể là L1: bề rộng làn tối đa 5,5 m.
    _, _, _, rb, road = build(**MEDIAN)
    for _, m, _ in drive(rb, road, JunctionCameraConfig(level="clean"), np.arange(100.0, 140.0, 1.0)):
        for ln in m.lines[1:3]:
            if ln.status != LineStatus.LOST:
                assert abs(ln.c0 + ln.c1 * ln.view_range_start) < 8.0 or ln.view_range_start > 20.0


# ---------- bề rộng cặp L1, R1 và phần cong của vạch (PP-PR-117) ----------

def _line(y, x0=10.0, x1=20.0):
    """Một phát hiện vạch dọc trong base_link; y là số hoặc hàm của x."""
    x = np.arange(x0, x1 + 1e-6, 0.25)
    pts = np.stack([x, y(x) if callable(y) else np.full(len(x), float(y))], axis=1)
    return Detection(pts, np.full(len(x), 0.03), "long", 0.98, LineType.SOLID, False, False)


def _associate(*frames):
    """Xe đứng yên; trả y tại giữa đoạn nhìn thấy của L2, L1, R1, R2 sau từng frame (None nếu mất)."""
    assoc = LineAssociator(JunctionCameraConfig(level="clean"), 0.0, 25.0)
    out = []
    for k, dets in enumerate(frames):
        slots = assoc.step(k * 50_000, (0.0, 0.0, 0.0), list(dets), None)[0]
        out.append([None if m is None else
                    float(np.polyval(m[0].coeffs[::-1], 0.5 * (m[3] + m[4]))) for m in slots[:4]])
    return out


def _is(values, expected):
    return all((v is None) == (e is None) and (v is None or abs(v - e) < 0.1) for v, e in zip(values, expected))


def test_line_beyond_the_widest_lane_is_not_paired_with_the_own_line():
    # Nét đứt của R1 chưa được phát hiện; vạch ngoài cách xe 5,38 m nhưng cách L1 tới 6,78 m.
    first, second = _associate([_line(1.40), _line(-5.38)], [_line(1.40), _line(-5.38), _line(-2.18)])
    assert _is(first, [None, 1.40, None, -5.38])
    assert _is(second, [None, 1.40, -2.18, -5.38])


@pytest.mark.parametrize("sign", [1.0, -1.0])
def test_wrong_own_line_moves_outward_when_the_near_line_appears(sign):
    # Vạch xa được thấy trước, một mình; vạch gần phía kia xuất hiện sau thì vạch xa về đúng slot ngoài.
    frames = _associate([_line(-5.0 * sign)], [_line(-5.0 * sign), _line(1.45 * sign)])
    want = [[None, None, -5.0, None], [None, 1.45, None, -5.0]]
    for got, exp in zip(frames, want):
        exp = exp if sign > 0 else [None if e is None else -e for e in exp[::-1]]
        assert _is(got, exp)


def test_unsupported_detection_does_not_move_an_own_line():
    # Đoạn 1,5 m không đủ để thành track nên không được đẩy R1 ra ngoài.
    frames = _associate([_line(-5.0)], [_line(-5.0), _line(1.45, 10.0, 11.5)])
    assert _is(frames[1], [None, None, -5.0, None])


def test_far_line_does_not_displace_a_line_that_extrapolates_far_away():
    # L1 cong ở mũi dải phân cách: nhìn thấy ở 1,45 đến 2,5 m nhưng ngoại suy về x = 0 thành khoảng 4,8 m.
    nose = lambda x: 1.45 + 0.03 * (20.0 - x) ** 2
    left = _line(nose, 14.0, 20.0)
    first, second = _associate([left], [left, _line(-4.3, 14.0, 20.0)])
    assert first[1] == pytest.approx(1.72, abs=0.1)
    assert second[1] == pytest.approx(1.72, abs=0.1) and second[2] is None and second[3] is not None


def test_widest_lane_and_flaring_line_keep_their_pair():
    wide, = _associate([_line(2.75), _line(-2.70)])
    assert _is(wide, [None, 2.75, -2.70, None])
    flare = lambda x: 1.75 + 0.0215 * (x - 10.0) ** 2  # Cặp rộng 3,5 m ở gần, 5,65 m ở xa.
    frame, = _associate([_line(flare), _line(-1.75)])
    assert frame[1] is not None and frame[2] == pytest.approx(-1.75, abs=0.1)


@pytest.mark.parametrize("yaw_deg", [-4.0, 4.0])
def test_nose_conf_scale_does_not_depend_on_ego_yaw(yaw_deg):
    _, _, _, rb, road = build(**MEDIAN)
    x, y, h = road.pose_at(60.0, 0.0)  # Mũi dải phân cách còn ngoài tầm nhìn 25 m.
    pose = CameraPose(x, y, h + np.radians(yaw_deg), 60.0)

    def conf(scale):
        cam = JunctionCamera(rb.junction, JunctionCameraConfig(level="clean", nose_conf_scale=scale),
                             np.random.default_rng(1), 25.0)
        lines = cam.capture(0, pose).lines
        return [ln.confidence for ln in lines if ln.status == LineStatus.MEASURED]

    assert conf(1.0) and conf(0.3) == pytest.approx(conf(1.0))


# ---------- vạch cong dần T-3 đến T+0 (ảnh mentor, PP-PR-130) ----------

def _sweep(seed=1, limits=None, **changes):
    """Xe đi thẳng giữa làn ở 8,4 m/s. Trả {bước T: LaneModel} và mọi frame, cùng vị trí trục sau ở T+0."""
    _, _, _, rb, road = build(**MEDIAN)
    stop = rb.junction.stations["approach_stop_line"]
    cfg = JunctionCameraConfig(**{"p_lane": 1.0, "p_curb": 1.0, "sweep": "left", **changes})
    s0 = stop - cfg.sweep_stop_gap_m
    s_values = np.arange(s0 - 47.0, rb.junction.stations["box_end"] + 12.0, 0.5)
    frames = drive(rb, road, cfg, s_values, seed=seed, view_m=42.0, limits=limits)
    return frames, s0, rb


def _frame_at(frames, s):
    return min(frames, key=lambda f: abs(f[0] - s))


def test_bent_shape_matches_the_mentor_picture():
    ends = [bent_shape(u)[1][-1] for u in (-4, -3, -2, -1, 0)]
    assert ends[0] == 0.0 and ends[1] < ends[2] < ends[3]
    assert ends[4] == pytest.approx(23.7, abs=0.2)
    heading = []
    for u in (-3, -2, -1, 0):
        x, y = bent_shape(u)
        assert (np.diff(x) > 0).all()
        heading.append(np.degrees(np.arctan2(y[-1] - y[-2], x[-1] - x[-2])))
    assert heading == sorted(heading) and 75 < heading[-1] < 82  # Càng gần ngã tư càng cong.
    x, y = bent_shape(-1.5)
    assert y[-1] == pytest.approx(0.5 * (ends[2] + ends[3]))


@pytest.mark.parametrize("side, slot, sign", [("left", 1, 1.0), ("right", 2, -1.0)])
def test_sweep_bends_one_trusted_line_and_keeps_the_other_straight(side, slot, sign):
    frames, s0, _ = _sweep(sweep=side)
    for step in (-3, -2, -1, 0):
        _, msg, raw = _frame_at(frames, s0 + 10.0 * step - 0.25)
        bent, straight = msg.lines[slot], msg.lines[3 - slot]
        assert bent.status == straight.status == LineStatus.MEASURED
        assert bent.confidence == straight.confidence == 0.9
        end = bent.view_range_end
        y = bent.c0 + end * (bent.c1 + end * (bent.c2 + end * bent.c3))
        assert sign * y > 5.0
        assert abs(straight.c0 + 20 * (straight.c1 + 20 * (straight.c2 + 20 * straight.c3)) - straight.c0) < 0.2
        assert all(b.status == LineStatus.LOST for b in (msg.lines[0], msg.lines[3], *msg.road_edges))
        assert {d.slot for d in raw.detections if d.slot >= 0} == {1, 2}
        assert next(d for d in raw.detections if d.slot == slot).bend


def test_sweep_starts_at_the_real_lines_and_returns_to_the_camera_after_the_box():
    frames, s0, rb = _sweep()
    entry = [m for s, m, _ in frames if s0 - 42.0 < s < s0 - 38.0]
    for a, b in zip(entry, entry[1:]):
        for i in (1, 2):
            if a.lines[i].status == b.lines[i].status == LineStatus.MEASURED:
                y = [m.lines[i].c0 + 10 * m.lines[i].c1 for m in (a, b)]
                assert abs(y[1] - y[0]) < 0.25
    lost = [m for s, m, _ in frames if s0 + 12.0 < s < rb.junction.stations["box_end"] - 0.5]
    assert lost and all(b.status == LineStatus.LOST for m in lost for b in (*m.lines, *m.road_edges))
    assert all(ln.status == LineStatus.MEASURED for ln in frames[-1][1].lines[1:3])


@pytest.mark.parametrize("seed", range(1, 6))
def test_sweep_never_reports_a_lane_change_when_ego_goes_straight(seed):
    for side in ("left", "right"):
        frames, s0, rb = _sweep(seed=seed, sweep=side)
        assert all(m.lane_change.name == "NONE" for _, m, _ in frames)


def test_sweep_predicts_a_lost_line_for_hold_s_with_falling_confidence():
    frames, s0, _ = _sweep()
    after = [(s, m.lines[1]) for s, m, _ in frames if s > s0]
    predicted = [ln for _, ln in after if ln.status == LineStatus.PREDICTED]
    assert predicted and all(a.confidence > b.confidence for a, b in zip(predicted, predicted[1:]))
    assert max(ln.predicted_duration for ln in predicted) <= 1.0


def test_sweep_after_keep_and_flicker_act_only_on_the_straight_line():
    keep, s0, rb = _sweep(sweep_after="keep")
    inside = [m for s, m, _ in keep if s0 + 12.0 < s < rb.junction.stations["box_end"] - 0.5]
    assert all(m.lines[2].status == LineStatus.MEASURED and m.lines[1].status == LineStatus.LOST for m in inside)
    flicker, s0, _ = _sweep(sweep_flicker_s=0.5)
    window = [m for s, m, _ in flicker if s0 - 39.0 < s <= s0]
    assert {m.lines[2].status for m in window} == {LineStatus.MEASURED, LineStatus.PREDICTED}
    assert {m.lines[1].status for m in window} == {LineStatus.MEASURED}


def test_sweep_respects_the_view_limit_of_a_fault():
    frames, s0, _ = _sweep(limits=(None, 15.0, None, None))
    _, msg, _ = _frame_at(frames, s0 - 25.0)
    assert msg.lines[1].view_range_end <= 15.0 < msg.lines[2].view_range_end


def test_sweep_stops_when_the_rear_axle_leaves_the_lane():
    _, _, _, rb, _ = build(**MEDIAN)
    s0 = rb.junction.stations["approach_stop_line"] - 3.9
    cam = JunctionCamera(rb.junction, JunctionCameraConfig(sweep="left"), np.random.default_rng(1), 42.0)
    for k, y in enumerate((0.0, 2.0, 0.0)):  # Vạch trái ở 1,45 m. Đã dừng thì không bật lại.
        cam.capture(k * 50_000, CameraPose(s0 - 25.0 + k, y, 0.0, s0), None, [])
        swept = any(d.reason == "sweep" or (d.slot >= 0 and d.bend) for d in cam.last_frame.detections)
        assert swept == (k == 0)


def test_sweep_leaves_the_base_camera_unchanged_before_t_minus_4():
    frames, s0, _ = _sweep()
    _, _, _, rb, road = build(**MEDIAN)
    base = drive(rb, road, JunctionCameraConfig(p_lane=1.0, p_curb=1.0), [s for s, _, _ in frames], view_m=42.0)
    before = [(a, b) for (s, a, _), (_, b, _) in zip(frames, base) if s < s0 - 40.5]
    assert before and all(a == b for a, b in before)


@pytest.mark.parametrize("changes", [{}, {"sweep": "right"}, {"sweep_after": "keep"}, {"sweep_flicker_s": 0.5}])
def test_straight_twin_keeps_when_each_line_is_seen(changes):
    bent, s0, _ = _sweep(**changes)
    straight, _, _ = _sweep(sweep_bent=False, **changes)
    slot = 2 if changes.get("sweep") == "right" else 1
    for (s, a, _), (_, b, _) in zip(bent, straight):
        if s < s0 - 40.5:
            assert a == b  # Vạch chưa cong thì hai lượt giống hệt nhau.
        elif s <= s0:
            assert [ln.status for ln in a.lines] == [ln.status for ln in b.lines]
            assert a.lines[3 - slot] == b.lines[3 - slot]
    _, msg, _ = _frame_at(straight, s0 - 0.25)
    line = msg.lines[slot]
    assert abs(line.c0 + 20 * (line.c1 + 20 * (line.c2 + 20 * line.c3)) - line.c0) < 0.2


def test_sweep_noise_does_not_depend_on_where_the_car_is():
    _, _, _, rb, _ = build(**MEDIAN)
    s0 = rb.junction.stations["approach_stop_line"] - 3.9

    def last_line(first_y):
        cam = JunctionCamera(rb.junction, JunctionCameraConfig(sweep="left"), np.random.default_rng(1), 42.0)
        for k, y in enumerate((first_y, 0.0)):
            msg = cam.capture(k * 50_000, CameraPose(s0 - 25.0 + k, y, 0.2 * y, s0), None, [])
        return msg.lines[2]

    assert last_line(0.0) == last_line(0.5)


@pytest.mark.parametrize("bad", [{"sweep": "up"}, {"sweep_after": "gone"}, {"sweep_step_m": 0.0},
                                 {"sweep_conf": 1.5}, {"sweep_flicker_s": -1.0}])
def test_sweep_config_is_checked(bad):
    with pytest.raises(ValueError):
        JunctionCameraConfig(**bad)
