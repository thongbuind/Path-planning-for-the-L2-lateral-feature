"""Kiểm đầu vào của S44 không cần planner: camera giao lộ chạy dọc quỹ đạo danh định của ego (thẳng giữa làn,
tốc độ hằng, hoặc ACC bám xe trước khi ca có xe dẫn), cùng xe khác theo kịch bản.

Báo cáo: nơi mất và nhận lại vạch (vị trí s, thời điểm), c2 của L1, R1, độ tin cậy, tỷ lệ điểm phát hiện theo nhánh,
khoảng hở và khoảng thời gian tới điểm giao cắt với xe khác. Chỉ dùng LaneModel, phát hiện thô và thời gian cảnh.
Chạy: `python3 -m eval.s44_probe S44 e` hoặc `python3 -m eval.s44_probe S44 --all`.
"""

import argparse
from dataclasses import replace

import numpy as np

from eval import loader, s44
from interfaces import FrameId, Header, MAX_OBJECTS, LineStatus, Object, ObjectList
from interfaces.conventions import BasicHeader
from interfaces.outputs.lateral_limits import LateralLimits
from sim.runtime.seeds import spawn_streams
from sim.sensors.junction_camera import JunctionCamera
from sim.sensors.lane_camera import CameraPose
from sim.sensors.object_sensor import ObjectSensor, UNUSED
from sim.stand_ins.acc import Acc, LeadSelector, LongitudinalActuator
from sim.world.road import Road
from sim.world.traffic import Traffic

DT_S = 0.05
EGO_WHEELBASE_M, EGO_WIDTH_M = 2.9, 1.9
SLOTS = ("L2", "L1", "R1", "R2")


def nominal_ego(sc, road, traffic, t_end):
    """Vị trí trục sau ego theo thời gian: tốc độ hằng, hoặc ACC bám xe (tham số của ACC không đọc LateralLimits)."""
    n = int(round(t_end / DT_S)) + 1
    if sc.acc == "off":
        return sc.start_s + sc.speed_mps * DT_S * np.arange(n), np.full(n, sc.speed_mps), np.zeros(n, int)
    acc = Acc(sc.acc_set_mps or sc.speed_mps, read_limits=False)
    act, sel = LongitudinalActuator(sc.speed_mps), LeadSelector(EGO_WIDTH_M, EGO_WHEELBASE_M)
    s, xs, vs, ids = sc.start_s, [], [], []
    sensor = ObjectSensor(spawn_streams(1)["perception"], sc.perception_noise_scale)
    for k in range(n):
        t = k * DT_S
        msg = sensor.capture(round(t * 1e6), (s, 0.0, 0.0), act.speed, traffic.at(t))
        lead = sel.update(round(t * 1e6), msg, None, None, act.speed)
        for sub in range(2):  # ACC chạy 25 ms, probe lấy mẫu 50 ms.
            now = round((t + 0.025 * sub) * 1e6)
            # Đường thẳng không có giới hạn ngang: LateralLimits hợp lệ, v_max lớn, nên ACC được phép tăng tốc.
            acc.on_lateral_limits(LateralLimits(BasicHeader(now, 0, True), 100.0, 0.0, False), now)
            acc.step(now, act.speed, lead)
            act.command(now, acc.command)
            for q in range(25):
                act.step(now + q * 1000, 1e-3)
                s += act.speed * 1e-3
        xs.append(s)
        vs.append(act.speed)
        ids.append(sel.target_id or 0)
    return np.array(xs), np.array(vs), np.array(ids)


def run(sc, seed=1, level=None):
    cfg = sc.junction_camera if level is None else replace(sc.junction_camera, level=level)
    cam = JunctionCamera(sc.junction, cfg, spawn_streams(seed)["junction_camera"], sc.camera_view_m,
                         view_start_m=sc.camera_view_start_m)
    road = Road(list(sc.segments), sc.lane_width, sc.road_layout)
    traffic = Traffic(road, sc.traffic)
    xs, vs, lead_ids = nominal_ego(sc, road, traffic, sc.duration_s)
    frames = []
    for k, x in enumerate(xs):
        t = k * DT_S
        px, py, ph = road.pose_at(float(x), 0.0)
        msg = cam.capture(round(t * 1e6), CameraPose(px, py, ph, float(x)), None, traffic.at(t))
        frames.append((t, float(x), float(vs[k]), msg, cam.last_frame, int(lead_ids[k])))
    return frames, traffic, road, xs, vs


def _usable(ln, conf=0.5):
    return ln.status == LineStatus.MEASURED and ln.confidence >= conf


def intervals(flags, t):
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        if not f and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(flags) - 1))
    return out


def leg_share(frames, clean_frames):
    count = lambda fr: {leg: sum(len(d.points) for _, _, _, _, raw, _ in fr for d in raw.detections if d.leg == leg)
                        for leg in ("approach", "exit", "left", "right")}
    a, b = count(frames), count(clean_frames)
    return {leg: (a[leg] / b[leg] if b[leg] else float("nan")) for leg in a}


def report(sc, frames, traffic, road, xs, vs, clean=None):
    t = np.array([f[0] for f in frames])
    stop_line = sc.junction.stations["approach_stop_line"]
    box0, box1 = sc.junction.stations["box_start"], sc.junction.stations["box_end"]
    lines = [[m.lines[i] for _, _, _, m, _, _ in frames] for i in range(4)]
    edges = [[m.road_edges[i] for _, _, _, m, _, _ in frames] for i in range(2)]
    print(f"== {sc.name}: v = {sc.speed_mps * 3.6:.0f} km/h, tầm nhìn {sc.camera_view_m:.0f} m, mức camera "
          f"{sc.junction_camera.level}, chạy {sc.duration_s:.1f} s; vạch dừng s = {stop_line:.1f} m, hộp {box0:.1f} đến {box1:.1f} m")
    for name, flags in (
            ("hai vạch L1, R1 đều không MEASURED", [not (l.status == LineStatus.MEASURED) and not (r.status == LineStatus.MEASURED)
                                                    for l, r in zip(lines[1], lines[2])]),
            ("hai vạch L1, R1 đều LOST", [l.status == LineStatus.LOST and r.status == LineStatus.LOST
                                          for l, r in zip(lines[1], lines[2])]),
            ("không biên nào MEASURED (4 vạch, 2 mép)", [all(b[i].status != LineStatus.MEASURED for b in (*lines, *edges))
                                                       for i in range(len(t))]),
            ("không biên nào MEASURED đủ tin (độ tin ≥ 0,5)", [not any(_usable(b[i]) for b in (*lines, *edges))
                                                             for i in range(len(t))]),
            ("không biên nào khác LOST", [all(b[i].status == LineStatus.LOST for b in (*lines, *edges)) for i in range(len(t))])):
        spans = intervals(flags, t)
        txt = "; ".join(f"t {t[a]:.2f}-{t[b]:.2f} s (s {xs[a]:.1f}-{xs[b]:.1f}, {xs[b] - xs[a]:.1f} m, {t[b] - t[a]:.2f} s)"
                        for a, b in spans if b - a >= 1) or "không có"
        print(f"  {name}: {txt}")
    for i, n in ((1, "L1"), (2, "R1")):
        c2 = [l.c2 for l in lines[i] if l.status == LineStatus.MEASURED]
        conf = [l.confidence for l in lines[i] if l.status == LineStatus.MEASURED]
        print(f"  {n}: MEASURED {len(c2)}/{len(t)} khung, độ tin trung bình {np.mean(conf):.2f} (min {np.min(conf):.2f}), "
              f"c2 min {np.min(c2):+.4f} max {np.max(c2):+.4f}" if c2 else f"  {n}: không MEASURED")
    if clean is not None:
        share = leg_share(frames, clean)
        print("  tỷ lệ điểm phát hiện so với camera mức clean: " + ", ".join(f"{k} {v:.2f}" for k, v in share.items()))
    print("  tiến trình (mỗi 1 s): t, s, v, trạng thái L2/L1/R1/R2 (độ tin), mép trái/phải, tầm nhìn L1")
    for k in range(0, len(t), int(1.0 / DT_S)):
        _, x, v, m, raw, lead = frames[k]
        cells = " ".join(f"{b.status.name[0]}{b.confidence:.1f}" for b in (*m.lines,))
        ed = " ".join(f"{b.status.name[0]}{b.confidence:.1f}" for b in m.road_edges)
        l1 = m.lines[1]
        print(f"    {t[k]:5.1f} s {x:6.1f} m {v:5.2f} m/s  {cells} | {ed} | L1 [{l1.view_range_start:.0f},{l1.view_range_end:.0f}]"
              + (f" lead {lead}" if lead else ""))


def actor_report(sc, road, xs):
    ego_pos = lambda tt: float(np.interp(tt, np.arange(len(xs)) * DT_S, xs))
    for sp in sc.traffic:
        r = s44.conflict(road, ego_pos, sp, sc.duration_s)
        print(f"  xe {sp.id}: khoảng hở nhỏ nhất {r['min_gap_m']:.2f} m lúc {r['t_min_gap_s']:.1f} s"
              + (f"; rời hành lang ego lúc {r['t_last_in_corridor_s']:.1f} s, ego tới điểm đó sau {r.get('pet_s', float('nan')):.1f} s"
                 if r["t_last_in_corridor_s"] is not None else "; không cắt hành lang ego"))


def occlusion(sc, seed=1):
    """Tỷ lệ điểm vạch của nhánh đến và nhánh đi bị xe khác che, ở mức camera clean: so lần chạy có và không có xe."""
    if not sc.traffic:
        return None
    with_actors = run(sc, seed, "clean")[0]
    without = run(replace(sc, traffic=()), seed, "clean")[0]
    share = leg_share(with_actors, without)
    return {k: 1.0 - v for k, v in share.items() if k in ("approach", "exit")}


def main():
    parser = argparse.ArgumentParser(description="Planner-free input check of the S44 variants.")
    parser.add_argument("scenario", nargs="?", default="S44")
    parser.add_argument("variants", nargs="*")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    letters = list(s44.variants()) if args.all or not args.variants else args.variants
    for letter in letters:
        sc = loader.load(args.scenario, letter)
        frames, traffic, road, xs, vs = run(sc, args.seed)
        clean_frames = run(sc, args.seed, "clean")[0]
        report(sc, frames, traffic, road, xs, vs, clean_frames)
        actor_report(sc, road, xs)
        occ = occlusion(sc, args.seed)
        if occ is not None:
            print("  điểm vạch bị xe khác che (clean, so với không xe): " + ", ".join(f"{k} {v:.2f}" for k, v in occ.items()))


if __name__ == "__main__":
    main()
