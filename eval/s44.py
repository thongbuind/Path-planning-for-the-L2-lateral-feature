"""Sinh ca S44 (ego đi thẳng qua ngã tư có đèn): đường, kịch bản mẫu, bộ anchor và bộ dải.

Chạy `python3 -m eval.s44` để ghi lại `benchmark/roads/S44*.xodr` và `benchmark/scenarios/S44*.xosc`;
biến thể trong ACTIVE vào `S44.anchors.xosc`, các biến thể còn lại vào `S44.retired.anchors.xosc` (chỉ để chạy lại);
`python3 -m eval.s44 --check` chỉ so với file đang có. Mọi con số của cảnh (tốc độ, vị trí xe khác, thời điểm)
nằm ở bảng VARIANTS và các hàm `_place_*` bên dưới. Mốc thời gian suy từ hình học và tốc độ ego danh định,
không suy từ output của planner. Nguồn từng yếu tố: Software Qualification Test Specification mục 5 (S44).
"""

import argparse
import functools
import json
from dataclasses import dataclass, field
from math import cos, hypot, sin
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from sim.world import junction_gen as gen
from sim.world.network import Network, build_route
from sim.world.road import Road
from sim.world.traffic import Traffic, TrafficSpec

ROOT = Path(__file__).resolve().parents[1]
ROADS = ROOT / "benchmark" / "roads"
SCENARIOS = ROOT / "benchmark" / "scenarios"
DATE = "2026-11-30T00:00:00Z"
KMH = 1 / 3.6
EGO_FRONT_M, EGO_HALF_M = 3.9, 0.95  # Hộp ego: tâm cách trục sau 1,45 m, dài 4,9 m, rộng 1,9 m.
LEG_M = 350.0  # Nhánh dài 350 m để một bộ (xuất phát, thời gian) chạy được cả dải 20 đến 60 km/h của file dải.
CENTRE_M = LEG_M  # Tâm giao lộ trên chuỗi ego.
STOP_LINE_M = CENTRE_M - 24.35  # Vạch dừng nhánh đến (hình học suy ra của junction_gen).
# Trục sau của ego lúc xuất phát: 8,4 s (30 km/h) hoặc 6,9 s (50 km/h) trước vạch dừng.
EGO_START_M = {30: CENTRE_M - 95.0, 50: CENTRE_M - 120.0}
RUN_END_M = CENTRE_M + 50.0  # Ego chạy tới đây, qua vạch đi bộ của nhánh đi (23 m sau tâm) khoảng 27 m.
PET_TARGET_S = 2.5  # Khoảng cách thời gian ego tới điểm giao cắt sau khi xe khác rời hành lang. Nhóm tự thống nhất.

CAMERA_CLEAN = {"level": "clean"}
# Camera không mất mẫu và không nhầm lớp, chỉ còn nhiễu sàn: để đầu vào của ca mentor (f, g, h) chỉ khác nhau ở hình học.
CAMERA_FULL = {"level": "nominal", "p_lane": 1.0, "p_stop": 1.0, "p_crosswalk": 1.0, "p_curb": 1.0,
               "perp_detect_mult": 1.0, "perp_noise_mult": 1.0, "dropout_dwell_s": 0.05}
CAMERA_NOMINAL = {"level": "nominal"}
CAMERA_DEGRADED = {"level": "nominal", "perp_detect_mult": 0.3, "perp_noise_mult": 4.0, "sigma_u_px": 1.0,
                   "sigma_v_px": 1.0, "p_crosswalk_false": 0.2, "p_stop_false": 0.2, "p_curb_return_false": 0.3}
# Tầm nhìn bằng tầm nhìn cần cho 30 km/h theo sight_distance của ACC (PP-TS-034): 8,33 m/s cho 24,7 m.
SHORT_VIEW_M = 25.0
# Vạch cong dần theo ảnh mentor (sim/sensors/line_sweep.py). Tầm nhìn bằng đoạn vạch phải thấy trong ảnh (tới khoảng 42 m).
CAMERA_SWEEP = {**CAMERA_FULL, "sweep": "left"}
SWEEP_VIEW_M = 42.0

# Biến thể đang chạy: chỉ các ý mentor nêu. Biến thể khác chỉ nạp được để chạy lại báo cáo cũ; mã không dùng lại.
ACTIVE = ("b", "f", "g", "t", "u", "v", "w", "x")
DEFAULT_VARIANT = "v"  # Giá trị mặc định của kịch bản mẫu, nên cũng là ca của dải tốc độ.

MEDIAN = dict(median_width_m=1.2, median_legs=("S", "N"))  # Dải phân cách nổi trên nhánh đến và nhánh đi; chủ yếu để làm ca mentor.
BASE_ROAD = dict(signals=True, leg_length_m=LEG_M)


@dataclass
class Variant:
    description: str
    speed_kmh: int
    road: dict = field(default_factory=lambda: dict(BASE_ROAD))
    lane: int = 1  # Chỉ số làn của ego, 0 là làn trong cùng; ego đi làn ngoài cùng nếu để mặc định (hai làn mỗi chiều).
    camera: dict = field(default_factory=lambda: dict(CAMERA_NOMINAL))
    view_m: float = 80.0
    acc: str = "off"
    extra: dict = field(default_factory=dict)  # Tham số kịch bản thêm (xe khác, đèn, yêu cầu của tài xế).
    road_from: str = ""  # Dùng chung file đường của biến thể này. Rỗng là file riêng.


def _profile(points):
    return json.dumps([[round(float(t), 3), round(float(v), 4)] for t, v in points], separators=(",", ":"))


# ---------------------------------------------------------------------------------------------------------
# Hình học
# ---------------------------------------------------------------------------------------------------------

def spec_of(v: Variant) -> gen.JunctionSpec:
    return gen.JunctionSpec(**v.road)


def lane_t(spec: gen.JunctionSpec, j: int) -> float:
    return -gen.derived(spec).lane_centre_t_m[j]


def build(spec: gen.JunctionSpec, lane: int):
    net = Network(gen.generate(spec))
    t0 = lane_t(spec, lane)
    route = ("1", f"c1{lane}s", "3")
    rb = build_route(net, route, 0.0, t0)
    return net, rb, Road(list(rb.segments), rb.lane_width, rb.layout)


def ego_x(speed_mps: float, start_m: float):
    return lambda t: start_m + speed_mps * t


def _rect(x, y, heading, length, width):
    c, s = cos(heading), sin(heading)
    corners = np.array([[length / 2, width / 2], [length / 2, -width / 2], [-length / 2, -width / 2],
                        [-length / 2, width / 2]])
    return np.stack([x + c * corners[:, 0] - s * corners[:, 1], y + s * corners[:, 0] + c * corners[:, 1]], axis=1)


def _outline(poly, step=0.3):
    pts = []
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        n = max(1, int(np.ceil(hypot(*(b - a)) / step)))
        pts.append(a + (b - a) * (np.arange(n)[:, None] / n))
    return np.vstack(pts)


def conflict(road: Road, ego_pos, actor: TrafficSpec, t_end: float, dt: float = 0.1):
    """Khoảng hở nhỏ nhất giữa hộp ego (đi thẳng trên tâm làn) và hộp xe khác; với xe cắt hành lang của ego,
    thêm: thời điểm xe khác rời hành lang lần cuối và khoảng thời gian ego tới điểm cuối cùng nó chiếm."""
    traffic = Traffic(road, (actor,))
    best, t_best = np.inf, 0.0
    last_in, x_last = None, None
    for t in np.arange(0.0, t_end, dt):
        s = ego_pos(t)
        ego = _outline(_rect(s + 1.45, 0.0, 0.0, 4.9, 1.9))
        st = traffic.at(t)[0]
        poly = _rect(st.x, st.y, st.heading, st.length, st.width)
        d = float(np.min(np.hypot(*(ego[:, None, :] - _outline(poly)[None, :, :]).transpose(2, 0, 1))))
        if d < best:
            best, t_best = d, float(t)
        inside = (np.abs(poly[:, 1]) <= EGO_HALF_M).any() or (poly[:, 1].min() < 0 < poly[:, 1].max())
        if inside:
            last_in, x_last = float(t), float(poly[:, 0].max())
    out = {"min_gap_m": best, "t_min_gap_s": t_best, "t_last_in_corridor_s": last_in}
    if last_in is not None:
        for t in np.arange(0.0, t_end, dt):
            if ego_pos(t) + EGO_FRONT_M >= x_last:
                out["pet_s"] = float(t) - last_in
                break
    return out


def _solve_start(road, ego_pos, make, lo, hi, target, t_end, key="pet_s", tol=0.25, measure=None):
    """Vị trí xuất phát lớn nhất trong [lo, hi] mà `key` của conflict() còn đạt target (xuất phát càng xa, xe tới càng
    muộn nên `key` giảm đơn điệu). Chia đôi."""
    measure = measure or (lambda spec: conflict(road, ego_pos, spec, t_end))
    ok = measure(make(lo))
    if ok.get(key, -1e9) < target:
        raise ValueError("không đặt được xe khác với khoảng cách thời gian yêu cầu")
    best = (lo, ok)
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        r = measure(make(mid))
        if r.get(key, -1e9) >= target:
            lo, best = mid, (mid, r)
        else:
            hi = mid
    return best


def _route_spec(rb, roads, s, t, speed, profile, name, ident=1):
    kind, width, length = DIMS[name]
    pts = rb.lane_path(roads, s, t)
    return TrafficSpec(ident, 0.0, 0.0, speed, length, width, 1,
                       kind={"car": "CAR", "truck": "TRUCK", "motorbike": "MOTORCYCLE"}[kind],
                       route=tuple((float(x), float(y)) for x, y in pts),
                       speed_profile=tuple((float(a), float(b)) for a, b in profile) if profile else ())


def _actor(name, road, s, t, speed, conn, exit_, profile=None) -> dict[str, str]:
    n = name.lower()
    out = {f"{n}_present": "true", f"{n}_road": road, f"{n}_s": repr(round(float(s), 2)), f"{n}_t": repr(float(t)),
           f"{n}_speed": repr(round(float(speed), 4)), f"{n}_conn": conn, f"{n}_exit": exit_}
    out[f"{n}_profile"] = _profile(profile or [(0.0, speed)])  # Cùng tốc độ ban đầu, nên là tốc độ hằng.
    return out


def _walker(name, t0, p0, t1, p1) -> dict[str, str]:
    n = name.lower()
    return {f"{n}_present": "true", f"{n}_t0": repr(float(t0)), f"{n}_t1": repr(round(float(t1), 3)),
            f"{n}_x0": repr(float(p0[0])), f"{n}_y0": repr(float(p0[1])),
            f"{n}_x1": repr(float(p1[0])), f"{n}_y1": repr(float(p1[1]))}


def _signal(*phases) -> dict[str, str]:
    """phases: (thời lượng, trạng thái đèn nhánh ego, trạng thái đèn nhánh ngang), tối đa bốn pha."""
    out = {}
    for k, (d, ns, ew) in enumerate(phases, 1):
        out.update({f"sig_d{k}": repr(float(d)), f"sig_ns{k}": ns, f"sig_ew{k}": ew})
    return out


EGO_GAP_M = 5.0 + 1.8 * (30 * KMH)  # Khoảng ACC giữ ở 30 km/h: 5 m cộng 1,8 s (ISO 15622 6.2.3.1).
EGO_TO_LEAD_CENTRE_M = EGO_GAP_M + 4.8 / 2 + 2.9 / 2 + 4.9 / 2  # Từ trục sau ego tới tâm xe trước theo khoảng hở của ACC.


def _requests(*events) -> str:
    return json.dumps({"events": [{"at_s": a, "requests": [["REQUEST", "NONE", "NONE"], ["OFF", "NONE", "NONE"],
                                                         ["OFF", "NONE", "NONE"]], "driver_override": o}
                                  for a, o in events]})


# ---------------------------------------------------------------------------------------------------------
# Bảng biến thể
# ---------------------------------------------------------------------------------------------------------

LANE_T = {  # Tâm làn (t của đường tham chiếu), hai làn mỗi chiều, không dải phân cách.
    0: -1.75, 1: -5.25,
}


@functools.cache
def variants() -> dict[str, Variant]:
    v: dict[str, Variant] = {}
    v["a"] = Variant("Ngã tư trống, vạch cả bốn nhánh được phát hiện đầy đủ, 50 km/h", 50, camera=dict(CAMERA_CLEAN))
    v["b"] = Variant("Ngã tư trống, camera danh định: nhánh ngang yếu và nhiễu hơn, 50 km/h", 50)
    v["c"] = Variant("Ngã tư trống, camera suy giảm: nhánh ngang 0,3, nhiễu hơn, vạch dừng, vạch qua đường và gờ cong bị nhầm, 30 km/h",
                     30, camera=dict(CAMERA_DEGRADED))
    v["d"] = Variant("Ngã tư trống, vạch làn nối đứt xuyên qua giao lộ, 50 km/h", 50,
                     road=dict(BASE_ROAD, extension="dotted"), lane=0)
    v["e"] = Variant("Ngã tư trống, camera thấy 25 m nên mất mọi biên trong giao lộ, 30 km/h", 30, view_m=SHORT_VIEW_M)
    v["f"] = Variant("Ca mentor, trái: dải phân cách nổi kết thúc, vạch trái cong sang trái đủ tin, vạch phải thẳng, rồi mất mọi biên trong giao lộ, 30 km/h", 30,
                     road=dict(BASE_ROAD, **MEDIAN), lane=0, camera=dict(CAMERA_FULL), view_m=SHORT_VIEW_M)
    v["g"] = Variant("Ca mentor, phải: gờ cong, vạch phải cong sang phải đủ tin, vạch trái thẳng, rồi mất mọi biên trong giao lộ, 30 km/h", 30,
                     camera=dict(CAMERA_FULL, bend_side="right", bend_follow_arc_m=12.0, bend_conf_scale=1.0),
                     view_m=SHORT_VIEW_M)
    v["h"] = Variant("Như f nhưng độ tin cậy của phần vạch cong giảm, 30 km/h", 30,
                     road=dict(BASE_ROAD, **MEDIAN), lane=0, camera=dict(CAMERA_FULL, nose_conf_scale=0.3),
                     view_m=SHORT_VIEW_M)
    _actor_variants(v)
    _sweep_variants(v)
    return v


def _sweep_variants(v: dict[str, Variant]) -> None:
    """t đến x: hình vạch T-3 đến T+0 trong ảnh mentor, cùng thời điểm và cùng nhiễu nên chỉ khác ở một yếu tố."""
    inner = dict(road=dict(BASE_ROAD, **MEDIAN), lane=0, view_m=SWEEP_VIEW_M, road_from="f")
    v["t"] = Variant("Đối chứng của v: hai vạch thẳng tới ngã tư rồi mất mọi biên, 30 km/h", 30,
                     camera=dict(CAMERA_SWEEP, sweep="straight"), **inner)
    v["u"] = Variant("Vạch trái cong dần T-3 đến T+0 rồi mất, vạch phải thẳng còn suốt giao lộ, 30 km/h", 30,
                     camera=dict(CAMERA_SWEEP, sweep_after="keep"), **inner)
    v["v"] = Variant("Vạch trái cong dần T-3 đến T+0, vạch phải thẳng, rồi mất mọi biên trong giao lộ, 30 km/h", 30,
                     camera=dict(CAMERA_SWEEP), **inner)
    v["w"] = Variant("Như v nhưng đối xứng: vạch phải cong, vạch trái thẳng, 30 km/h", 30,
                     camera=dict(CAMERA_SWEEP, sweep="right"), view_m=SWEEP_VIEW_M, road_from="b")
    v["x"] = Variant("Như v nhưng vạch phải thẳng chập chờn, 30 km/h", 30,
                     camera=dict(CAMERA_SWEEP, sweep_flicker_s=0.5), **inner)


# ---------------------------------------------------------------------------------------------------------
# Tham số kịch bản
# ---------------------------------------------------------------------------------------------------------

ACTORS = ("Lead", "Cross1", "Cross2", "Oncoming", "Turner", "Truck", "Moto")
WALKERS = ("Ped", "Cyc")
DEFAULT_ACTOR = {"present": "false", "road": "1", "s": "0.0", "t": "-5.25", "speed": "0.0", "conn": "c11s",
                 "exit": "3", "profile": "[[0,0.0]]"}
DIMS = {"Lead": ("car", 1.9, 4.8), "Cross1": ("car", 1.9, 4.8), "Cross2": ("car", 1.9, 4.8),
        "Oncoming": ("car", 1.9, 4.8), "Turner": ("car", 1.9, 4.5), "Truck": ("truck", 2.5, 12.0),
        "Moto": ("motorbike", 0.8, 2.0), "Cyc": ("bicycle", 0.6, 1.8), "Ped": ("pedestrian", 0.6, 0.6)}


@functools.cache
def defaults() -> dict[str, str]:
    """Giá trị mặc định của kịch bản mẫu: ca DEFAULT_VARIANT. Vị trí xuất phát và thời gian chạy đủ cho cả dải 20 đến
    60 km/h, nên biến thể neo ghi đè hai giá trị này."""
    d = variants()[DEFAULT_VARIANT]
    p = {"scenario_id": "S44", "variant": DEFAULT_VARIANT, "description": "",
         "road_file": road_file(DEFAULT_VARIANT),
         "expected_outcome": "drive", "profile": "VP-0", "speed_mps": repr(d.speed_kmh * KMH), "hwa_request_s": "0.5",
         "hold_until_hwa": "false", "start_s_m": repr(EGO_START_M[50]), "ego_t": repr(lane_t(spec_of(d), d.lane)),
         "ego_conn": f"c1{d.lane}s", "duration_s": "31.1", "acc": "off", "camera_view_m": repr(d.view_m),
         "camera_json": json.dumps(d.camera),
         "request_events": json.dumps({"events": []}),
         "sig_d1": "120.0", "sig_d2": "3.0", "sig_d3": "120.0", "sig_d4": "1.0",
         "sig_ns1": "green", "sig_ns2": "yellow", "sig_ns3": "red", "sig_ns4": "red",
         "sig_ew1": "red", "sig_ew2": "red", "sig_ew3": "green", "sig_ew4": "green"}
    for a in ACTORS:
        for k, d in DEFAULT_ACTOR.items():
            p[f"{a.lower()}_{k}"] = d
    for w in WALKERS:
        p.update({f"{w.lower()}_present": "false", f"{w.lower()}_t0": "0.0", f"{w.lower()}_t1": "1.0",
                  f"{w.lower()}_x0": "0.0", f"{w.lower()}_y0": "0.0", f"{w.lower()}_x1": "1.0",
                  f"{w.lower()}_y1": "0.0"})
    return p


def _vehicle_xml(name):
    cat, width, length = DIMS[name]
    n = name.lower()
    return f'''    <ScenarioObject name="{name}">
      <Vehicle name="{name}" vehicleCategory="{cat}">
        <BoundingBox>
          <Center x="0" y="0" z="0.75" />
          <Dimensions width="{width}" length="{length}" height="1.5" />
        </BoundingBox>
        <Performance maxSpeed="60" maxAcceleration="10" maxDeceleration="10" />
        <Axles>
          <FrontAxle maxSteering="0.61" wheelDiameter="0.65" trackWidth="1.6" positionX="1.45" positionZ="0.325" />
          <RearAxle maxSteering="0" wheelDiameter="0.65" trackWidth="1.6" positionX="-1.45" positionZ="0.325" />
        </Axles>
        <Properties>
          <Property name="pp:present" value="${n}_present" />
        </Properties>
      </Vehicle>
    </ScenarioObject>'''


def _walker_entity(name):
    n = name.lower()
    if name == "Ped":
        return f'''    <ScenarioObject name="Ped">
      <Pedestrian name="Ped" model="adult" mass="75" pedestrianCategory="pedestrian">
        <BoundingBox>
          <Center x="0" y="0" z="0.9" />
          <Dimensions width="0.6" length="0.6" height="1.8" />
        </BoundingBox>
        <Properties>
          <Property name="pp:present" value="$ped_present" />
        </Properties>
      </Pedestrian>
    </ScenarioObject>'''
    return _vehicle_xml("Cyc")


def _private_route(name):
    n = name.lower()
    return f'''        <Private entityRef="{name}">
          <PrivateAction>
            <TeleportAction>
              <Position>
                <RoadPosition roadId="${n}_road" s="${n}_s" t="${n}_t">
                  <Orientation type="relative" h="0" />
                </RoadPosition>
              </Position>
            </TeleportAction>
          </PrivateAction>
          <PrivateAction>
            <LongitudinalAction>
              <SpeedAction>
                <SpeedActionDynamics dynamicsShape="step" dynamicsDimension="time" value="0" />
                <SpeedActionTarget>
                  <AbsoluteTargetSpeed value="${n}_speed" />
                </SpeedActionTarget>
              </SpeedAction>
            </LongitudinalAction>
          </PrivateAction>
          <PrivateAction>
            <RoutingAction>
              <AssignRouteAction>
                <Route name="{n}_route" closed="false">
                  <Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="${n}_road" s="0" t="0" /></Position></Waypoint>
                  <Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="${n}_conn" s="0" t="0" /></Position></Waypoint>
                  <Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="${n}_exit" s="0" t="0" /></Position></Waypoint>
                </Route>
              </AssignRouteAction>
            </RoutingAction>
          </PrivateAction>
        </Private>'''


def _private_walker(name):
    n = name.lower()
    return f'''        <Private entityRef="{name}">
          <PrivateAction>
            <TeleportAction>
              <Position>
                <WorldPosition x="${n}_x0" y="${n}_y0" h="0" />
              </Position>
            </TeleportAction>
          </PrivateAction>
          <PrivateAction>
            <RoutingAction>
              <FollowTrajectoryAction>
                <Trajectory name="{n}_path" closed="false">
                  <Shape>
                    <Polyline>
                      <Vertex time="${n}_t0"><Position><WorldPosition x="${n}_x0" y="${n}_y0" h="0" /></Position></Vertex>
                      <Vertex time="${n}_t1"><Position><WorldPosition x="${n}_x1" y="${n}_y1" h="0" /></Position></Vertex>
                    </Polyline>
                  </Shape>
                </Trajectory>
                <TimeReference><None /></TimeReference>
                <TrajectoryFollowingMode followingMode="position" />
              </FollowTrajectoryAction>
            </RoutingAction>
          </PrivateAction>
        </Private>'''


def template_xml(p: dict[str, str]) -> str:
    decl = []
    for k, val in p.items():
        kind = "string"
        if k.endswith(("_s", "_t", "_speed", "_t0", "_t1", "_x0", "_x1", "_y0", "_y1")) or k in (
                "speed_mps", "start_s_m", "ego_t", "duration_s", "camera_view_m", "hwa_request_s") or k.startswith("sig_d"):
            kind = "double"
        if k.endswith("_present") or k == "hold_until_hwa":
            kind = "boolean"
        decl.append(f'    <ParameterDeclaration name="{k}" parameterType="{kind}" value="{_esc(val)}" />')
    entities = [f'''    <ScenarioObject name="Ego">
      <Vehicle name="Ego" vehicleCategory="car">
        <BoundingBox>
          <Center x="1.45" y="0" z="0.75" />
          <Dimensions width="1.9" length="4.9" height="1.5" />
        </BoundingBox>
        <Performance maxSpeed="60" maxAcceleration="10" maxDeceleration="10" />
        <Axles>
          <FrontAxle maxSteering="0.61" wheelDiameter="0.65" trackWidth="1.6" positionX="2.9" positionZ="0.325" />
          <RearAxle maxSteering="0" wheelDiameter="0.65" trackWidth="1.6" positionX="0" positionZ="0.325" />
        </Axles>
        <Properties>
          <Property name="pp:adapter" value="single-ego-v1" />
          <Property name="pp:profile" value="$profile" />
          <Property name="pp:acc" value="$acc" />
          <Property name="pp:hwa_request_s" value="$hwa_request_s" />
          <Property name="pp:hold_until_hwa" value="$hold_until_hwa" />
          <Property name="pp:expected_outcome" value="$expected_outcome" />
          <Property name="pp:camera_view_m" value="$camera_view_m" />
        </Properties>
      </Vehicle>
    </ScenarioObject>''']
    entities += [_vehicle_xml(a) for a in ACTORS] + [_walker_entity(w) for w in WALKERS]
    privates = ['''        <Private entityRef="Ego">
          <PrivateAction>
            <TeleportAction>
              <Position>
                <RoadPosition roadId="1" s="$start_s_m" t="$ego_t">
                  <Orientation type="relative" h="0" />
                </RoadPosition>
              </Position>
            </TeleportAction>
          </PrivateAction>
          <PrivateAction>
            <LongitudinalAction>
              <SpeedAction>
                <SpeedActionDynamics dynamicsShape="step" dynamicsDimension="time" value="0" />
                <SpeedActionTarget>
                  <AbsoluteTargetSpeed value="$speed_mps" />
                </SpeedActionTarget>
              </SpeedAction>
            </LongitudinalAction>
          </PrivateAction>
          <PrivateAction>
            <RoutingAction>
              <AssignRouteAction>
                <Route name="ego_route" closed="false">
                  <Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="1" s="0" t="0" /></Position></Waypoint>
                  <Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="$ego_conn" s="0" t="0" /></Position></Waypoint>
                  <Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="3" s="0" t="0" /></Position></Waypoint>
                </Route>
              </AssignRouteAction>
            </RoutingAction>
          </PrivateAction>
        </Private>''']
    privates += [_private_route(a) for a in ACTORS] + [_private_walker(w) for w in WALKERS]
    commands = ['''        <UserDefinedAction>
          <CustomCommandAction type="pp:junction_camera:v1">$camera_json</CustomCommandAction>
        </UserDefinedAction>''',
                '''        <UserDefinedAction>
          <CustomCommandAction type="pp:requests:v1">$request_events</CustomCommandAction>
        </UserDefinedAction>''']
    commands += [f'''        <UserDefinedAction>
          <CustomCommandAction type="pp:traffic_speed:v1">{{"entity":"{a}","profile":${a.lower()}_profile}}</CustomCommandAction>
        </UserDefinedAction>''' for a in ACTORS]
    phases = "\n".join(
        f'''        <Phase name="p{k}" duration="$sig_d{k}">
          <TrafficSignalState trafficSignalId="sg1" state="$sig_ns{k}" />
          <TrafficSignalState trafficSignalId="sg3" state="$sig_ns{k}" />
          <TrafficSignalState trafficSignalId="sg2" state="$sig_ew{k}" />
          <TrafficSignalState trafficSignalId="sg4" state="$sig_ew{k}" />
        </Phase>''' for k in (1, 2, 3, 4))
    return f'''<?xml version='1.0' encoding='utf-8'?>
<OpenSCENARIO>
  <FileHeader author="Path Planner" date="{DATE}" description="Ego đi thẳng qua ngã tư có đèn tín hiệu" revMajor="1" revMinor="3" />
  <ParameterDeclarations>
{chr(10).join(decl)}
  </ParameterDeclarations>
  <CatalogLocations />
  <RoadNetwork>
    <LogicFile filepath="$road_file" />
    <TrafficSignals>
      <TrafficSignalController name="ctl1" delay="0">
{phases}
      </TrafficSignalController>
    </TrafficSignals>
  </RoadNetwork>
  <Entities>
{chr(10).join(entities)}
  </Entities>
  <Storyboard>
    <Init>
      <Actions>
{chr(10).join(commands)}
{chr(10).join(privates)}
      </Actions>
    </Init>
    <StopTrigger>
      <ConditionGroup>
        <Condition name="end" delay="0" conditionEdge="none">
          <ByValueCondition>
            <SimulationTimeCondition value="$duration_s" rule="greaterOrEqual" />
          </ByValueCondition>
        </Condition>
      </ConditionGroup>
    </StopTrigger>
  </Storyboard>
</OpenSCENARIO>
'''


def _esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;"))


# ---------------------------------------------------------------------------------------------------------
# Ghép tham số và ghi file
# ---------------------------------------------------------------------------------------------------------

def road_file(letter: str) -> str:
    return f"../roads/S44{variants()[letter].road_from or letter}.xodr"


def overrides(letter: str, v: Variant | None = None) -> dict[str, str]:
    v = v or variants()[letter]
    spec = spec_of(v)
    speed = v.speed_kmh * KMH
    start = EGO_START_M[v.speed_kmh]
    p = {"variant": letter, "description": v.description, "road_file": road_file(letter),
         "speed_mps": repr(speed), "start_s_m": repr(start), "ego_t": repr(lane_t(spec, v.lane)),
         "ego_conn": f"c1{v.lane}s", "camera_view_m": repr(v.view_m), "camera_json": json.dumps(v.camera),
         "acc": v.acc, "duration_s": repr(round((RUN_END_M - start) / speed + 0.5, 1))}
    p.update({k: str(val) for k, val in v.extra.items()})
    return {k: val for k, val in p.items() if defaults().get(k) != val}


def _distribution(path_name: str, body: str) -> str:
    return f'''<?xml version='1.0' encoding='utf-8'?>
<OpenSCENARIO>
  <FileHeader author="Path Planner" date="{DATE}" description="S44" revMajor="1" revMinor="3" />
  <ParameterValueDistribution>
    <ScenarioFile filepath="{path_name}" />
    <Deterministic>
{body}
    </Deterministic>
  </ParameterValueDistribution>
</OpenSCENARIO>
'''


def anchors_xml(active: bool = True) -> str:
    sets = []
    for letter, v in variants().items():
        if (letter in ACTIVE) != active:
            continue
        assign = "\n".join(f'            <ParameterAssignment parameterRef="{k}" value="{_esc(val)}" />'
                           for k, val in {"variant": letter, **overrides(letter, v)}.items())
        sets.append(f"          <ParameterValueSet>\n{assign}\n          </ParameterValueSet>")
    return _distribution("S44.xosc", '''      <DeterministicMultiParameterDistribution>
        <ValueSetDistribution>
''' + "\n".join(sets) + '''
        </ValueSetDistribution>
      </DeterministicMultiParameterDistribution>''')


RANGE_KMH = (20, 30, 40, 50, 60)


def ranges_xml() -> str:
    elems = "\n".join(f'          <Element value="{repr(k * KMH)}" />' for k in RANGE_KMH)
    return _distribution("S44.xosc", f'''      <DeterministicSingleParameterDistribution parameterName="speed_mps">
        <DistributionSet>
{elems}
        </DistributionSet>
      </DeterministicSingleParameterDistribution>''')


def road_xml(letter: str) -> str:
    root = gen.generate(spec_of(variants()[letter]))
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=False)


def files() -> dict[Path, str]:
    out = {SCENARIOS / "S44.xosc": template_xml(defaults()), SCENARIOS / "S44.anchors.xosc": anchors_xml(),
           SCENARIOS / "S44.retired.anchors.xosc": anchors_xml(active=False),
           SCENARIOS / "S44.ranges.xosc": ranges_xml()}
    for letter, v in variants().items():
        if v.road_from:
            continue
        out[ROADS / f"S44{letter}.xodr"] = "<?xml version='1.0' encoding='utf-8'?>\n" + road_xml(letter) + "\n"
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate or check the S44 roads and scenario files.")
    parser.add_argument("--check", action="store_true", help="Only compare with the files on disk")
    args = parser.parse_args()
    stale = []
    for path, text in files().items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(path.name)
        else:
            path.write_text(text, encoding="utf-8")
    if args.check:
        if stale:
            raise SystemExit("stale: " + ", ".join(stale))
        print("S44 files match the generator")



# ---------------------------------------------------------------------------------------------------------
# Biến thể có xe khác, người đi bộ, đèn tín hiệu hoặc tài xế (i đến s)
# ---------------------------------------------------------------------------------------------------------

TURN_SPEED_MPS = {"l": 5.0, "r": 4.0}  # Rẽ trái bán kính 20,75 m cho a_y 1,2 m/s², rẽ phải bán kính 13,75 m cho 1,2 m/s². Nhóm tự thống nhất.
LEAD_DECEL_MPS2, LEAD_ACCEL_MPS2 = 1.5, 1.5  # Nhóm tự thống nhất (êm cho người ngồi trên xe).


def _free_ego(variant: Variant):
    speed = variant.speed_kmh * KMH
    start = float(variant.extra.get("start_s_m", EGO_START_M[variant.speed_kmh]))
    return ego_x(speed, start)


def _ramp(v0, v1, a):
    return abs(v1 - v0) / a


def _actor_variants(v: dict[str, Variant]) -> None:
    v30 = 30 * KMH
    lead_s = EGO_START_M[30] + EGO_TO_LEAD_CENTRE_M

    # i, j, k, l: xe dẫn, ACC bám xe. Ego không đọc LateralLimits và tầm nhìn (ignore_limits) để thời gian của cảnh
    # không phụ thuộc planner; ca S35 kiểm riêng tốc độ theo tầm nhìn.
    v["i"] = Variant("Mất vạch, xe dẫn đi thẳng, ACC bám xe, 30 km/h", 30, view_m=SHORT_VIEW_M, acc="ignore_limits",
                     extra=_actor("Lead", "1", lead_s, LANE_T[1], v30, "c11s", "3"))
    t_slow = 3.5
    prof_l = [(0.0, v30), (t_slow, v30), (t_slow + _ramp(v30, TURN_SPEED_MPS["l"], LEAD_DECEL_MPS2), TURN_SPEED_MPS["l"])]
    v["j"] = Variant("Mất vạch, xe dẫn rẽ trái từ làn của ego, ACC bám xe, 30 km/h", 30, lane=0, view_m=SHORT_VIEW_M,
                     acc="ignore_limits",
                     extra=_actor("Lead", "1", lead_s, LANE_T[0], v30, "c10l", "4", prof_l))
    prof_r = [(0.0, v30), (t_slow, v30), (t_slow + _ramp(v30, TURN_SPEED_MPS["r"], LEAD_DECEL_MPS2), TURN_SPEED_MPS["r"])]
    v["k"] = Variant("Mất vạch, xe dẫn rẽ phải từ làn của ego, ACC bám xe, 30 km/h", 30, view_m=SHORT_VIEW_M,
                     acc="ignore_limits",
                     extra=_actor("Lead", "1", lead_s, LANE_T[1], v30, "c11r", "2", prof_r))
    # l (xe dẫn chờ đèn đỏ rồi chạy khi đèn xanh) không dựng được: LeadSelector của ACC bỏ xe đứng yên (vx <= 0), nên ego
    # đi xuyên qua xe dẫn (ví dụ S11a cũng vậy). Mã l được giữ, không dùng lại.

    # m, n, o: xe khác cắt hoặc nhập vào hành lang của ego. Vị trí xuất phát tìm theo hình học và tốc độ danh định của ego.
    v["m"] = Variant("Xe ngược chiều rẽ trái qua đường của ego và đã qua trước khi ego tới, 50 km/h", 50)
    v["n"] = Variant("Xe tải và xe con cắt ngang từ hai phía, qua trước khi ego tới, che vạch phía trước, 50 km/h", 50)
    v["o"] = Variant("Xe từ đường ngang rẽ phải vào làn ra của ego, phía trước ego, ACC bám xe, 30 km/h", 30, acc="ignore_limits")
    # p: ba làn mỗi chiều; ego giữa, xe tải bên trái, xe máy bên phải.
    v["p"] = Variant("Xe tải và xe máy chạy song song với ego qua giao lộ, 50 km/h", 50,
                     road=dict(BASE_ROAD, lanes_per_dir=3), lane=1)
    # q: người đi bộ và xe đạp qua vạch đi bộ của nhánh đi.
    v["q"] = Variant("Người đi bộ và xe đạp qua vạch đi bộ nhánh đi xong trước khi ego tới, 30 km/h", 30)
    v["r"] = Variant("Đèn xanh, vàng, đỏ khi ego đã ở trong giao lộ (chỉ là bối cảnh), 50 km/h", 50)
    v["s"] = Variant("Tài xế ghi đè trong giao lộ rồi trả quyền lái, 30 km/h", 30)

    # Ghi tham số cần tính từ hình học: dùng cache để bảng không phải dựng đường nhiều lần.
    for letter, fn in (("m", _place_m), ("n", _place_n), ("o", _place_o), ("p", _place_p), ("q", _place_q),
                       ("r", _place_r), ("s", _place_s)):
        v[letter].extra.update(fn(v[letter]))


def _place_m(var: Variant) -> dict[str, str]:
    spec = spec_of(var)
    _, rb, road = build(spec, var.lane)
    speed, ego = 6.0, _free_ego(var)
    make = lambda s0: _route_spec(rb, ["3", "c30l", "2"], s0, 3.0 * 0 + 1.75, speed, None, "Oncoming")
    s0, r = _solve_start(road, ego, make, 0.5, 120.0, PET_TARGET_S, 14.0)
    return _actor("Oncoming", "3", s0, 1.75, speed, "c30l", "2")


def _place_n(var: Variant) -> dict[str, str]:
    spec = spec_of(var)
    net, rb, road = build(spec, var.lane)
    speed, ego = 11.1, _free_ego(var)
    out = {}
    for name, road_id, t, conn, exit_ in (("Truck", "4", -5.25, "c41s", "2"), ("Cross2", "2", 5.25, "c21s", "4")):
        length = net.length(road_id)
        inbound = net.junction_end(road_id)[0] == "end"  # Nhánh 4 đi vào theo chiều tăng s, nhánh 2 theo chiều giảm s.
        pos = (lambda d, length=length, inbound=inbound: length - d if inbound else d)
        make = lambda d, name=name, road_id=road_id, t=t, conn=conn, exit_=exit_, pos=pos: _route_spec(
            rb, [road_id, conn, exit_], pos(d), t, speed, None, name)
        d0, _ = _solve_start(road, ego, make, 0.5, 120.0, PET_TARGET_S, 14.0)
        out.update(_actor(name, road_id, pos(d0), t, speed, conn, exit_))
    return out


def _place_o(var: Variant) -> dict[str, str]:
    spec = spec_of(var)
    _, rb, road = build(spec, var.lane)
    ego, v_arc, v_out = _free_ego(var), TURN_SPEED_MPS["r"] + 1.0, 30 * KMH
    arc = np.pi / 2 * (gen.derived(spec).interface_r_m - LANE_T[1] * -1)  # Bán kính 19 trừ 5,25.

    def make(s0):
        t_x = (s0 + arc) / v_arc
        prof = [(0.0, v_arc), (t_x, v_arc), (t_x + _ramp(v_arc, v_out, LEAD_ACCEL_MPS2), v_out)]
        return _route_spec(rb, ["2", "c21r", "3"], s0, 5.25, v_arc, prof, "Turner")

    def entry_gap(spec_t):
        """Khoảng cách từ đầu ego tới đuôi xe rẽ lúc xe này vừa vào hành lang của ego."""
        traffic = Traffic(road, (spec_t,))
        for t in np.arange(0.0, 20.0, 0.1):
            st = traffic.at(float(t))[0]
            poly = _rect(st.x, st.y, st.heading, st.length, st.width)
            if (np.abs(poly[:, 1]) <= EGO_HALF_M).any() or (poly[:, 1].min() < 0 < poly[:, 1].max()):
                return {"gap_m": float(poly[:, 0].min() - (ego(float(t)) + EGO_FRONT_M)), "t_s": float(t)}
        return {}

    # Xe rẽ ở khoảng cách 25 m phía trước ego lúc vào làn ra (gần khoảng ACC giữ ở 30 km/h, 20 m).
    s0, r = _solve_start(road, ego, make, 0.5, 200.0, 25.0, 20.0, key="gap_m", tol=0.25, measure=entry_gap)
    return _actor("Turner", "2", s0, 5.25, v_arc, "c21r", "3", make(s0).speed_profile)


def _place_p(var: Variant) -> dict[str, str]:
    speed = var.speed_kmh * KMH
    start = EGO_START_M[var.speed_kmh]
    spec = spec_of(var)
    t_in, t_out = lane_t(spec, 0), lane_t(spec, 2)
    out = _actor("Truck", "1", start + 1.45, t_in, speed, "c10s", "3")  # Tâm xe tải ngang tâm hộp ego.
    moto_speed = speed + 3.0  # Xe máy nhanh hơn 3 m/s, vượt ego quanh vạch dừng. Nhóm tự thống nhất.
    out.update(_actor("Moto", "1", start - 20.0, t_out, moto_speed, "c12s", "3"))
    return out


def _place_q(var: Variant) -> dict[str, str]:
    d = gen.derived(spec_of(var))
    y_ped, y_cyc = d.interface_r_m + 0.25 * 4.0 * 2 * 0.5 + 0.0, d.interface_r_m + 3.0  # Vạch đi bộ rộng 4 m: hai làn đi lệch nhau.
    half = d.half_width_m + 1.0  # Từ lề đường tới lề đối diện cộng 1 m vỉa hè.
    walk, ride = 5 / 3.6, 15 / 3.6  # R171 Annex 4 4.2.5.2.11 (5 km/h) và 4.2.5.2.12 (15 km/h).
    out = _walker("Ped", 0.5, (-half, y_ped), 0.5 + 2 * half / walk, (half, y_ped))
    out.update(_walker("Cyc", 6.0, (half, y_cyc), 6.0 + 2 * half / ride, (-half, y_cyc)))
    out["ped_present"] = out["cyc_present"] = "true"
    # Người đi bộ ra khỏi làn của ego lúc khoảng 10,7 s. Ego xuất phát sớm hơn 20 m để tới vạch đi bộ sau đó ít nhất
    # 4 s (R171 Annex 4 4.2.5.2.11 bắt đầu phần chức năng từ TTC 4 s; dùng làm mức dư, nhóm tự thống nhất).
    out["start_s_m"] = repr(CENTRE_M - 115.0)
    out["duration_s"] = "20.5"
    return out


def _place_r(var: Variant) -> dict[str, str]:
    t_y = 7.8  # Ego ở trục sau s = 338 m, đầu ego đã qua vạch dừng 0,9 s và đang trong giao lộ (331 đến 369 m).
    out = _signal((t_y, "green", "red"), (3.0, "yellow", "red"), (2.0, "red", "red"), (120.0, "red", "green"))
    return out


def _place_s(var: Variant) -> dict[str, str]:
    return {"request_events": _requests((0.5, False), (9.5, True), (11.0, False))}


if __name__ == "__main__":
    main()
