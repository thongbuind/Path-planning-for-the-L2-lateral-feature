"""Worker SIL của Workbench trao đổi NDJSON với supervisor. Canh nhịp chỉ ảnh hưởng lúc phát frame,
không đổi thời gian mô phỏng.
"""

import bisect
import faulthandler
import json
import math
import os
import re
import sys
import threading
import time
import traceback
from itertools import groupby
from pathlib import Path

USAGE = """Live worker of the workbench: the delivered planner in the SIL, cycle by cycle, paced to the
wall clock, streamed as NDJSON. Replaces web/simulation/tools/rt_run.py (PP-PR-064).

    python3 -m eval.live catalog          scenarios, faults and levels, combinations, vehicles
    python3 -m eval.live run <folder>     the run of <folder>/request.json; control lines on stdin:
                                          {"cmd":"pause"} {"cmd":"resume"} {"cmd":"rate","value":2}

`run` is started by execution.supervisor (workbench/server.py), which owns <folder>: it numbers
the lines, keeps them as frames.ndjson.gz and finalizes the bundle. This worker writes
resolved-case.json, evaluation.json, trace.mcap and manifest.json there (eval.run_bundle).

The case is built by eval.case from the web configuration, as eval.runner builds it, and the
run is the same Harness with an observer: after each planner cycle (25 ms) the observer builds
the frame of that cycle, waits for the wall clock, then sends it. Both planners are stepped in
real time; nothing is computed ahead. Pacing does not change the simulation (golden set, live
path). A rerun has "recipe", "seed", "rate" and "expect" in request.json instead of "config" alone.

Lines on stdout, field "type":
    phase  resolve | simulate | evaluate | write
    init   static information of the run: road, vehicle, faults, duration
    f      one planner cycle: planner output and simulator ground truth
    done   evaluator conclusion (criteria, targets)
    error  {"class": SUT_EXECUTION | SIM_ERROR | EVAL_ERROR | INFRA, "message": ...}
"""

ROOT = Path(__file__).resolve().parents[1]
OUT = sys.stdout


def sanitize(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: sanitize(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [sanitize(v) for v in o]
    return o


def send(obj):
    OUT.write(json.dumps(sanitize(obj), ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
    OUT.flush()


def vn(x, nd=1):
    return f"{x:.{nd}f}".replace(".", ",")


# Biến thể cuối của mỗi kịch bản có hơn 10 biến thể trong danh mục; mặc định là j.
LAST_VARIANT = {"S44": "x"}

FAULT_GROUP = {
    "F01": "Perception", "F02": "Perception", "F03": "Perception", "F04": "Perception", "F05": "Perception",
    "F06": "Perception", "F07": "Perception", "F08": "Perception", "F21": "Perception", "F22": "Perception",
    "F10": "Timing", "F11": "Timing", "F12": "Timing", "F13": "Timing", "F14": "Timing", "F19": "Timing",
    "F15": "Integrity", "F16": "Integrity", "F17": "Integrity", "F18": "Integrity", "F20": "Integrity",
    "F23": "Integrity",
}


def scenario_uses_lcc(sc) -> bool:
    """Chỉ kịch bản có yêu cầu LCC/HWA mới chạy song song Quintic và QP; LKA/ELK thuần chỉ chạy Quintic."""
    if sc.hwa_request_s is not None:
        return True
    from interfaces import RequestState

    return any(
        len(ev.requests) > 0 and ev.requests[0].state == RequestState.REQUEST
        for ev in getattr(sc, "request_events", ()) or ()
    )


def function_of(sc):
    lka, elk = sc.lka_enabled, sc.elk_enabled
    if lka and elk:
        return "LKA+ELK"
    if lka:
        return "LKA"
    if elk:
        return "ELK"
    if sc.hwa_request_s is not None:
        return "LCC"
    return "Khác"


def catalog():
    import glob
    import yaml
    from eval import loader, openx
    from sim.vehicle.profiles import PROFILES

    sids = sorted({os.path.basename(p).split(".")[0] for p in glob.glob(str(ROOT / "benchmark/scenarios/S*.xosc"))},
                  key=lambda s: (int(re.match(r"S(\d+)", s).group(1)), s))
    scenarios = []
    for sid in sids:
        path = loader.SCENARIO_DIR / f"{sid}.xosc"
        try:
            variants = openx.anchors(path)
        except (OSError, ValueError):
            continue
        for v, overrides in sorted(variants.items()):
            if len(v) != 1 or not "a" <= v <= LAST_VARIANT.get(sid, "j"):
                continue
            try:
                sc = openx.load_scenario(path, overrides)
            except Exception:
                continue
            n = sc.notes or {}
            scenarios.append(dict(
                id=f"{sid}/{v}", sid=sid, v=v, code=f"{sid} {v}", fn=function_of(sc), desc=n.get("description", ""),
                expected=n.get("expected_outcome"), speed=round(sc.speed_mps * 3.6), dur=sc.duration_s,
                w=sc.lane_width, traffic=len(sc.traffic), profile=sc.profile))

    faults = []
    for path in sorted((ROOT / "benchmark/faults").glob("F*.xosc")):
        if ".anchors" in path.name or ".ranges" in path.name:
            continue
        fid = path.stem
        levels = openx.anchors(path)
        header = re.search(r'FileHeader[^>]*description="([^"]*)"', path.read_text(encoding="utf-8"))
        title = header.group(1) if header else fid
        first = next(iter(levels.values()))
        if title == fid:
            title = first.get("description", fid)
        lv = []
        for k, p in sorted(levels.items()):
            extra = {kk[6:]: vv for kk, vv in p.items() if kk.startswith("fault_") and kk not in
                     ("fault_kind", "fault_start_s", "fault_duration_s", "fault_lines", "fault_value")}
            desc = p.get("description", "")
            if extra:
                desc += " (" + ", ".join(f"{a} {b}" for a, b in extra.items()) + ")"
            lv.append(dict(id=k, desc=desc))
        faults.append(dict(id=fid, title=title, group=FAULT_GROUP.get(fid, "Khác"), levels=lv))

    combos = []
    for path in sorted((ROOT / "benchmark/combinations").glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        combos.append(dict(id=data["id"], title=data["title"], faults=[list(f) for f in data["faults"]],
                           sim=data.get("sim", {}), hosts=[list(h) for h in data["hosts"]]))

    vehicles = [dict(id=p.name, wb=p.wheelbase, w=p.width_with_mirrors, mass=p.mass) for p in PROFILES.values()]
    from adapters.sil.sil_planner import PlannerLibraries
    planners = []
    if os.environ.get("PP_PLANNER_LIB"):
        try:
            pp = PlannerLibraries.default().version()
        except Exception as e:  # noqa: BLE001
            pp = f"không đọc được: {e}"
        planners.append(dict(id="quintic", label="Quintic", version=pp))
    else:
        parts = []
        for pid, label, libs in (
            ("quintic", "Quintic", PlannerLibraries.quintic()),
            ("qp", "QP (MLP)", PlannerLibraries.qp()),
        ):
            try:
                ver = libs.version() if libs.is_built() else "chưa build"
            except Exception as e:  # noqa: BLE001
                ver = f"không đọc được: {e}"
            planners.append(dict(id=pid, label=label, version=ver))
            parts.append(f"{label}: {ver}")
        pp = " || ".join(parts)
    return dict(scenarios=scenarios, faults=faults, combos=combos, vehicles=vehicles,
                triggers=["lka_active", "elk_active", "intervention_active", "lcc_follow"],
                acc=["off", "on", "ignore_limits"], pp=pp, planners=planners)


LINE_VI = {0: "trái ngoài (L2)", 1: "trái làn mình (L1)", 2: "phải làn mình (R1)", 3: "phải ngoài (R2)"}
CH_VI = {"lane_model": "lane model", "object_list": "object list", "imu": "IMU", "steering": "góc lái",
         "speed": "tốc độ", "vehicle_state": "vehicle state", "function_requests": "FunctionRequests",
         "longitudinal_plan": "LongitudinalPlan", "lead_target": "LeadTarget"}


def recipe_from_config(cfg: dict) -> dict:
    scenario = cfg.get("scenario") or {}
    recipe = {"kind": "catalog", "sid": scenario.get("sid"), "v": scenario.get("v")}
    if cfg.get("faults"):
        recipe["faults"] = [list(f) for f in cfg["faults"]]
    if cfg.get("trigger"):
        recipe["trigger"] = cfg["trigger"]
        recipe["offset_s"] = 0.0
    if cfg.get("vehicle"):
        recipe["vehicle"] = cfg["vehicle"]
    sim = {k: v for k, v in (cfg.get("sim") or {}).items() if v is not None}
    if sim:
        recipe["sim"] = sim
    if cfg.get("acc"):
        recipe["acc"] = cfg["acc"]
    return recipe


def fault_items(sc):
    """Khung f mang các cờ tiêm lỗi theo cùng thứ tự như danh sách này."""
    items = []
    for f in sc.lane_faults:
        it = dict(kind="lane", plan=None if f.trigger else [f.start_s, f.start_s + f.duration_s if f.duration_s else None],
                  trigger=f.trigger)
        if f.kind == "noise":
            it.update(short="Nhiễu vạch", label=f"Nhiễu vạch: σ c0 = {vn(f.sigma_c0 * 100)} cm, σ c1 = {vn(f.sigma_c1, 3)}")
        elif f.kind == "fit_noise":
            it.update(short="Nhiễu fit", label=f"Nhiễu điểm vạch × {vn(f.value, 1)}, phương sai theo phép fit")
        elif f.kind == "lose_line":
            it.update(short="Mất vạch", lost=list(f.lines), label="Mất vạch " + ", ".join(LINE_VI[i] for i in f.lines))
        elif f.kind == "c0_jump":
            it.update(short="c0 nhảy", label=f"c0 nhảy {vn(f.value, 2)} m, không có cờ")
        elif f.kind == "lose_all":
            it.update(short="Mất mọi biên", label="Mất mọi vạch và biên đường")
        elif f.kind in ("view_short", "view_flicker", "view_extend"):
            it.update(short="Tầm nhìn", label=f"Tầm nhìn lane model: {f.kind} {f.value:g} m")
        else:
            it.update(short=f.kind, label=f"Lỗi lane model: {f.kind}")
        items.append(it)
    for f in sc.channel_faults:
        ch = CH_VI.get(f.channel, f.channel)
        short, label = {
            "burst": ("Mất chuỗi gói", f"Mất {f.count} gói {ch} liên tiếp, cứ {f.every} gói một lần"),
            "drop": ("Mất gói", f"Mất 1 trong {f.every} gói {ch}"),
            "counter_stuck": ("Counter đứng yên", f"Counter {ch} đứng yên"),
            "counter_jump": ("Counter nhảy", f"Counter {ch} nhảy {f.count}"),
            "counter_repeat": ("Counter lặp", f"Counter {ch} lặp"),
            "future_stamp": ("Stamp sớm", f"Stamp {ch} sớm +{f.value:g} ms so với thời điểm nhận"),
            "crc": ("CRC sai", f"CRC sai trên khung {ch}"),
            "invalid": ("valid = false", f"valid = false trên {ch}"),
            "jitter": ("Jitter", f"Jitter ±{f.value:g} ms trên {ch}"),
            "late": ("Gói đến muộn", f"Gói {ch} đến muộn sau gói mới hơn"),
            "stop": ("Ngừng gửi", f"Ngừng gửi {ch}"),
            "out_of_range": ("Ngoài dải", f"{ch} ngoài dải: {f.field} = {f.value:g}"),
        }.get(f.kind, (f.kind, f"{f.kind} trên {ch}"))
        items.append(dict(kind="channel", short=short, label=label, trigger=f.trigger,
                          plan=None if f.trigger else [f.start_s, f.start_s + f.duration_s if f.duration_s else None]))
    for f in sc.sensor_faults:
        items.append(dict(kind="sensor", short=f"{f.signal} {f.kind}", label=f"Lỗi cảm biến {f.signal}: {f.kind} {f.value:g}",
                          trigger=f.trigger, plan=None if f.trigger else [f.start_s, None]))
    for f in sc.ego_motion_faults:
        items.append(dict(kind="ego", short="Ego-motion lỗi", label="Ego-motion không hợp lệ", trigger=None, plan=None))
    return items


def road_lines(road):
    """Với mặt đường thay đổi theo đoạn, gửi vạch theo tọa độ thế giới thay vì chỉ gửi độ lệch."""
    lay = road.layout
    geo = lay.geometry
    if geo is None:
        return [None if m is None else dict(o=round(m.offset_m, 3), t=m.type.name) for m in lay.markings]
    import numpy as np
    from sim.world.road import lane_boundaries
    right, left = lane_boundaries(geo.id_at_index(0))
    camera_slots = {left + 1: 0, left: 1, right: 2, right - 1: 3}
    boundaries = {0, *(lane.id for section in geo.sections for lane in section.lanes)}
    out = []
    for boundary in (*camera_slots, *sorted(boundaries - camera_slots.keys(), reverse=True)):
        offset = geo.section_at(0.0).boundary_at(boundary, 0.0)
        samples = road.marking_samples(boundary, 0, 0.0, road.length)
        for kind, group in groupby(samples, key=lambda sample: sample[0].type):
            _, x, y = zip(*group)
            xs, ys = np.concatenate(x), np.concatenate(y)
            segs, cur = [], []
            for px, py in zip(xs[::10], ys[::10], strict=True):
                if cur and math.hypot(px - cur[-2], py - cur[-1]) > 1.6:
                    segs.append(cur)
                    cur = []
                cur += [round(float(px), 2), round(float(py), 2)]
            if cur:
                segs.append(cur)
            out.append(dict(o=round(float(offset), 3), t=kind.name, segs=segs, i=camera_slots.get(boundary, -1)))
    return out


def road_extent(road):
    geo = road.layout.geometry
    if geo is None:
        return None
    lo, hi = [], []
    for k in range(int(road.length) + 1):
        a, b = geo.section_at(float(k)).extent(float(k))
        lo.append(round(float(a), 2))
        hi.append(round(float(b), 2))
    return dict(lo=lo, hi=hi)


def sim_conditions(sc):
    out = []
    if sc.camera_latency_ms != 100.0:
        out.append(f"Camera trễ {sc.camera_latency_ms:g} ms (mặc định 100 ms)")
    if sc.camera_jitter_ms:
        out.append(f"Camera jitter ±{sc.camera_jitter_ms:g} ms")
    if sc.road_mu != 1.0:
        out.append(f"Mặt đường ướt, μ = {vn(sc.road_mu)}")
    if sc.perception_noise_scale != 1.0:
        out.append(f"Nhiễu cảm biến vật thể ×{vn(sc.perception_noise_scale)}")
    if sc.eps_delay_s:
        out.append(f"Trễ EPS thật {sc.eps_delay_s * 1000:g} ms")
    return out


class Pace:
    """Chờ tới mốc thời gian thật tương ứng với thời gian mô phỏng và tốc độ phát."""

    def __init__(self, rate):
        self.rate = rate
        self.paused = False
        self.cv = threading.Condition()
        self.anchor = None
        self.pending_view = None

    def command(self, msg):
        with self.cv:
            c = msg.get("cmd")
            if c == "pause":
                self.paused = True
            elif c == "resume":
                self.paused = False
            elif c == "lane_view":
                try:
                    value = float(msg["value"])
                    if 5 <= value <= 120:
                        self.pending_view = value
                except (KeyError, TypeError, ValueError):
                    pass
                return
            elif c == "rate":
                self.rate = max(0.0, float(msg.get("value", 1)))
            self.anchor = None
            self.cv.notify_all()

    def wait(self, t_sim):
        with self.cv:
            while True:
                if self.paused:
                    self.cv.wait()
                    continue
                if self.rate <= 0:
                    return
                now = time.monotonic()
                if self.anchor is None:
                    self.anchor = (now, t_sim)
                wall0, sim0 = self.anchor
                left = wall0 + (t_sim - sim0) / self.rate - now
                if left <= 0:
                    return
                self.cv.wait(timeout=left)


def path_points(trajectory):
    """Trả x, y của 31 điểm theo cm. Thiếu Trajectory đầy đủ thì trả None."""
    if trajectory is None or len(trajectory.points) != 31:
        return None
    out = []
    for p in trajectory.points:
        out += [round(p.pose.x * 100), round(p.pose.y * 100)]
    return out


def system_share(eps, steering_angle):
    """Khi tài xế có torque, model EPS không có torque động cơ để suy ra tỷ lệ lái của hệ thống."""
    share = eps.system_steering_share
    if share == 1 and eps.controlling and eps.driver_torque:
        return None
    if not (share or eps.driver_torque or steering_angle or round(eps.driver_angle, 5)):
        return None
    return share


class LiveView:
    def prepare(self, h):
        self.items = fault_items(h.scenario)
        self.s_rear = self.s_front = None
        self.lm_stamp = None
        self.ay_n = 0
        self.zi = self.sos = None
        self.road_view, self.road_changes = None, 0
        # Ca có giao lộ: gửi thêm phát hiện thô và trạng thái đèn (eval.live_junction).
        self.junction = h.scenario.junction is not None
        self.raw_stamp = self.raw_sent = None
        self.raw_n = 0
        self.signal_key = None
        self.half_car = 0.5 * h.profile.width_with_mirrors
        pos = {}
        self.channel_view = []
        for f in h.scenario.channel_faults:
            i = pos.get(f.channel, 0)
            pos[f.channel] = i + 1
            self.channel_view.append((f.channel, i))

    def active_flags(self, h, now_us):
        t = now_us * 1e-6
        flags = [int(f.active(t)) for f in h.lane_faults.faults]
        flags += [int(h._injectors[ch].faults[i].active(now_us)) for ch, i in self.channel_view]
        flags += [int(f.active(now_us)) for f in h.sensor_errors.faults[:len(h.scenario.sensor_faults)]]
        flags += [int(h.ego_faults.invalid(now_us))] * len(h.scenario.ego_motion_faults)
        return flags

    def lane_road(self, h):
        from eval import metrics
        changes = len(getattr(h.log, "lane_index_changes", None) or ())
        if self.road_view is None or changes != self.road_changes:
            self.road_view, self.road_changes = metrics.lane_relative(h.log).road, changes
        return self.road_view

    def clearance(self, road, x, y, s_hint):
        from eval import metrics
        from interfaces import Side
        front = road.project(x, y, s_hint)
        left = metrics._boundary_offset(road, Side.LEFT, front.s)
        right = metrics._boundary_offset(road, Side.RIGHT, front.s)
        return left - front.d - self.half_car, front.d - right - self.half_car

    def lane_model_points(self, h, msg):
        """Lane model dùng base_link tại lúc chụp. Đổi stamp từ đồng hồ camera sang thời gian toàn
        cục trước khi tra pose.
        """
        log = h.log
        capture_us = h.clocks["camera"].to_global(msg.header.stamp_us)
        i = min(max(bisect.bisect_left(log.t_us, capture_us), 0), len(log.t_us) - 1)
        rx, ry, yaw = log.rear[i]
        c, s = math.cos(yaw), math.sin(yaw)
        out = []
        for idx, ln in enumerate((*msg.lines, *msg.road_edges)):
            if int(ln.status) == 2:
                continue
            a, b = max(0.0, ln.view_range_start), min(ln.view_range_end, 126.0)
            if not b > a:
                continue
            n = max(2, int((b - a) / 4.0) + 1)
            pts = []
            for j in range(n):
                x = a + (b - a) * j / (n - 1)
                y = ln.c0 + x * (ln.c1 + x * (ln.c2 + x * ln.c3))
                pts += [round(rx + x * c - y * s, 2), round(ry + x * s + y * c, 2)]
            # D là đứt, S là liền, B là kép, U là chưa rõ. Với mép đường, E là gờ cứng và G là mép
            # mềm hoặc chưa rõ.
            kind = ("G" if int(ln.type) in (1, 5) else "E") if idx >= 4 else "DSBU"[int(ln.type)]
            out.append(dict(i=idx, p=int(int(ln.status) == 1), t=kind, pts=pts))
        return dict(ls=out)

    def frame(self, h, cyc, now_us):
        import numpy as np
        from scipy.signal import butter, sosfilt, sosfilt_zi
        from eval import metrics
        from sim.logging import run_log as RL
        log = h.log
        i = len(log.t_us) - 1
        rear, front = log.rear[i], log.front[i]
        pr = h.road.project(rear[0], rear[1], self.s_rear)
        pf = h.road.project(front[0], front[1], self.s_front)
        self.s_rear, self.s_front = pr.s, pf.s
        chunk = np.asarray(log.a_y[self.ay_n:i + 1], dtype=float)
        if self.sos is None:
            fs = 1e6 / max(1, (log.t_us[1] - log.t_us[0]) if len(log.t_us) > 1 else 1000)
            self.sos = butter(metrics.R79_FILTER_ORDER, metrics.R79_FILTER_HZ, btype="low", fs=fs, output="sos")
            self.zi = sosfilt_zi(self.sos) * chunk[0]
        filtered, self.zi = sosfilt(self.sos, chunk, zi=self.zi)
        self.ay_n = i + 1

        ps = RL._plain(cyc.path_status) if cyc.path_status is not None else {}
        tr = cyc.trajectory
        lm = cyc.lateral_limits
        fr = RL._plain(cyc.function_requests.message) if cyc.function_requests is not None else None
        lv = cyc.lane_view
        traj = path_points(tr) or [0] * 62
        chosen = ps.get("chosen", "LCC")
        other = cyc.ka_trajectory if chosen == "LCC" else cyc.lcc_trajectory
        lcc = RL._plain(cyc.lcc_status) if cyc.lcc_status is not None else None
        ka = RL._plain(cyc.intervention_status) if cyc.intervention_status is not None else None
        lead = cyc.lead_target.message if cyc.lead_target is not None else None
        lmodel = None
        rx = h._planner_view("lane_model", h.ch["lane_model"].latest)
        if rx is not None and rx.message.header.stamp_us != self.lm_stamp:
            self.lm_stamp = rx.message.header.stamp_us
            lmodel = self.lane_model_points(h, rx.message)
        merge = cyc.merge_plan
        merge_status = None if merge is None else dict(
            plan_us=merge.trajectory.header.stamp_us, phase=merge.phase, target=merge.target_lane,
            stop=merge.stop_xy, safe=merge.verified, signal=merge.signal,
            command=round(merge.command, 2), accel=round(log.a_x[i], 2),
            yaw=[round(p.pose.yaw, 4) for p in merge.trajectory.points])
        objs = []
        for st in h.traffic.at(now_us * 1e-6):
            objs += [round(st.x, 2), round(st.y, 2), round(st.heading, 4)]
        steering_angle = round(h.eps.angle, 5)
        share = system_share(h.eps, steering_angle)
        road = self.lane_road(h)
        left, right = self.clearance(road, front[0], front[1], pf.s)
        capture_us = h.clocks["camera"].to_global(lv[0]) if lv else None
        out = dict(
            type="f", t=round(now_us * 1e-6, 3),
            x=round(rear[0], 2), y=round(rear[1], 2), yaw=round(rear[2], 4),
            v=round(log.speed[i], 2), ay=round(log.a_y[i], 3), ayf=round(float(filtered[-1]), 3),
            whl=round(log.wheel_angle[i], 5), off=round(road.project(rear[0], rear[1], pr.s).d, 3),
            steering_angle=steering_angle, steering_system_share=share,
            dl=round(left, 3), dr=round(right, 3),
            fn=ps.get("active_function", "NONE"), lk=ps.get("lka_phase", "NONE"), el=ps.get("elk_phase", "NONE"),
            pv=int(bool(ps.get("path_valid"))), tv=int(bool(tr is not None and tr.header.valid)),
            lim=int(bool(ps.get("lateral_limit_reached"))), nar=int(bool(ps.get("lane_too_narrow"))),
            vmax=round(lm.v_max, 2) if lm is not None else None,
            dist=round(lm.distance, 1) if lm is not None else None,
            hor=round(tr.observed_horizon_s, 2) if tr is not None else None,
            cms=round(cyc.compute_ns * 1e-6, 3),
            view=round(lv[1], 1) if lv else None,
            age=round((now_us - capture_us) / 1e3, 1) if lv else None,
            rq=[r["state"] for r in fr["requests"]] if fr else ["—", "—", "—"],
            tlc=[r["tlc"] for r in fr["requests"][1:]] if fr else [None, None],
            ovr=int(bool(fr and fr.get("driver_override"))),
            traj=traj, tr=objs, fa=self.active_flags(h, now_us), lm=lmodel, merge=merge_status,
            ch=chosen, alt=path_points(other) if other is not None and other.header.valid else None,
            lcc=None if lcc is None else dict(v=int(bool(lcc["path_valid"])), m=lcc["lcc_mode"],
                                              d=round(lcc["follow_distance"], 1),
                                              lim=int(bool(lcc["lateral_limit_reached"])),
                                              nar=int(bool(lcc["lane_too_narrow"]))),
            ka=None if ka is None else dict(v=int(bool(ka["path_valid"])), f=ka["active_function"],
                                            lk=ka["lka_phase"], el=ka["elk_phase"],
                                            lim=int(bool(ka["lateral_limit_reached"]))),
            lead=None if lead is None else dict(id=lead.id, c=lead.classification.name, gap=round(lead.gap, 1),
                                                y=round(lead.y, 2), v=int(bool(lead.header.valid))),
            cl=round(cyc.compute_lcc_ns * 1e-6, 3), ck=round(cyc.compute_ka_ns * 1e-6, 3))
        if self.junction:
            self.junction_extras(h, now_us, out)
        return out

    def junction_extras(self, h, now_us, out):
        """Chỉ để hiển thị: nhãn thật của phát hiện thô không quay lại planner."""
        from eval import live_junction as LJ
        raw = h.camera.last_frame
        if raw is not None and raw.stamp_us != self.raw_stamp:
            self.raw_stamp = raw.stamp_us
            self.raw_n += 1
        if raw is not None and self.raw_n % LJ.RAW_EVERY == 1 and raw.stamp_us != self.raw_sent:
            self.raw_sent = raw.stamp_us
            out["raw"] = LJ.raw_part(raw, LJ.pose_at(h.log, raw.stamp_us))
        sg, self.signal_key = LJ.signal_part(h.scenario.signals, now_us * 1e-6, self.signal_key)
        if sg is not None:
            out["sg"] = sg


_QP_FRAME_KEYS = (
    "x", "y", "yaw", "v", "ay", "ayf", "whl", "off",
    "steering_angle", "steering_system_share", "dl", "dr",
    "fn", "lk", "el", "pv", "tv", "lim", "nar", "vmax", "dist", "hor", "cms",
    "traj", "ch", "alt", "merge", "lcc", "ka", "cl", "ck",
)


def qp_frame_slice(frame: dict) -> dict:
    """Trích các trường thay đổi theo xe/thuật toán của bản QP để ghép vào frame dùng chung."""
    return {k: frame[k] for k in _QP_FRAME_KEYS if k in frame}


def init_message(h, recipe, planner, seed, *, planner_qp=None):
    import numpy as np
    from sim.vehicle.profiles import STEERING_RATIO
    sc = h.scenario
    road = h.road
    lay = road.layout
    step = 10
    prof = h.profile
    planners = [dict(id="quintic", label="Quintic", pp=planner.version())]
    if planner_qp is not None:
        planners.append(dict(id="qp", label="QP (MLP)", pp=planner_qp.version()))
    msg = dict(
        type="init", name=sc.name, desc=(sc.notes or {}).get("description", ""), dur=sc.duration_s, dt=0.025, seed=seed,
        pp=planner.version(), planners=planners,
        veh=dict(name=prof.name, wb=prof.wheelbase, w=prof.width_with_mirrors, lr=prof.lr, mass=prof.mass, sr=STEERING_RATIO),
        road=dict(len=round(road.length, 1), w=sc.lane_width,
                  x=np.round(road.x[::step], 2).tolist(), y=np.round(road.y[::step], 2).tolist(),
                  th=np.round(road.theta[::step], 4).tolist(),
                  lines=road_lines(road), ext=road_extent(road),
                  edges=[None if e is None else dict(o=round(e.offset_m, 3), t=e.type.name) for e in lay.edges]),
        tr=dict(dims=[[sp.length, sp.width] for sp in sc.traffic]),
        faults=fault_items(sc), conds=sim_conditions(sc),
        env=dict(rain=bool(sc.road_mu < 1.0 or sc.perception_noise_scale > 1.0)),
        acc=sc.acc, trigger=recipe.get("trigger") or None)
    if sc.junction is not None:
        from eval import live_junction as LJ
        msg["jn"] = LJ.init_part(sc.junction)
        msg["tr"]["kinds"] = [sp.kind for sp in sc.traffic]
    return msg


def done_message(result, *, result_qp=None):
    r = result.to_dict()
    info = r["info"]
    keep = ("first_hwa_s", "hwa_share_after_request", "vehicle_offset_max_m", "free_space_each_side_m", "speed_min_mps",
            "decel_max_mps2", "ay_vehicle_r79_max", "jerk_vehicle_r79_max", "ay_vehicle_r79_over_sustained_s",
            "ay_vehicle_r79_limits", "fault_events_s", "faults_not_injected", "no_impact")
    out = dict(type="done", res=dict(
        passed=r["passed"] is True, judged=r["passed"] is not None,
        criteria=[dict(id=c["id"], metric=c["metric"], value=c["value"], limit=c["limit"], passed=bool(c["passed"]),
                       first_fail_s=c.get("first_fail_s"))
                  for c in r["criteria"] if c["applicable"]],
        targets=[dict(id=c["id"], metric=c["metric"], value=c["value"], unit=c["unit"]) for c in r["targets"]],
        info={k: info.get(k) for k in keep}, failures=list(r.get("case_failures", [])), system=r["system"],
        not_judged=[i["text"] for i in r["issues"] if i["kind"] == "not_judged"]),
        lim_ay=info.get("ay_vehicle_r79_limits") if info.get("ay_vehicle_r79_max") is not None else None)
    if result_qp is not None:
        qp_done = done_message(result_qp)
        out["res_qp"] = qp_done["res"]
        out["lim_ay_qp"] = qp_done["lim_ay"]
    return out


def make_harness(scenario, planner, seed, emit=None, pace=None):
    """Sau mỗi chu kỳ, dựng frame rồi canh nhịp trước khi phát. Chạy golden có thể bỏ frame và chạy
    nhanh nhất.
    """
    from sim.harness import Harness
    view = LiveView()
    manual_view = [None]

    def observer(h, now_us):
        frame = view.frame(h, h.log.cycles[-1], now_us)
        if pace is not None:
            pace.wait(now_us * 1e-6)
        if emit is not None:
            emit(frame)
        if pace is not None:
            with pace.cv:
                pending, pace.pending_view = pace.pending_view, None
            if pending is not None:
                manual_view[0] = pending
                if emit is not None:
                    emit(dict(type="manual_lane_view", time_s=now_us * 1e-6, value=pending))

    h = Harness(scenario, planner, seed, observer=observer)
    view.prepare(h)
    if pace is not None:
        original_limits = h.lane_faults.view_limits
        def web_view_limits(stamp_us):
            limits = original_limits(stamp_us)
            value = manual_view[0]
            return limits if value is None else tuple(value if x is None else min(x, value) for x in limits)
        h.lane_faults.view_limits = web_view_limits
    return h


def make_dual_harnesses(scenario, planner_q, planner_qp, seed, pace=None):
    """Dựng hai Harness chạy song song (Quintic và QP) trên cùng kịch bản và seed."""
    from sim.harness import Harness
    view_q, view_qp = LiveView(), LiveView()
    pending_q, pending_qp = [], []
    manual_view = [None]

    h_q = Harness(scenario, planner_q, seed, observer=lambda h, now_us: pending_q.append(view_q.frame(h, h.log.cycles[-1], now_us)))
    h_qp = Harness(scenario, planner_qp, seed, observer=lambda h, now_us: pending_qp.append(view_qp.frame(h, h.log.cycles[-1], now_us)))
    view_q.prepare(h_q)
    view_qp.prepare(h_qp)
    if pace is not None:
        for h in (h_q, h_qp):
            original_limits = h.lane_faults.view_limits

            def web_view_limits(stamp_us, _orig=original_limits):
                limits = _orig(stamp_us)
                value = manual_view[0]
                return limits if value is None else tuple(value if x is None else min(x, value) for x in limits)

            h.lane_faults.view_limits = web_view_limits
    return h_q, h_qp, pending_q, pending_qp, manual_view


def run_dual_harnesses(h_q, h_qp, pending_q, pending_qp, manual_view, scenario, emit=None, pace=None):
    from interfaces import PLANNER_PERIOD_US

    end_us = round(scenario.duration_s * 1e6)
    while h_q.scheduler.now_us < end_us:
        target = min(end_us, h_q.scheduler.now_us + PLANNER_PERIOD_US)
        h_q.scheduler.run_until(target)
        h_qp.scheduler.run_until(target)
        for fq, fqp in zip(pending_q, pending_qp):
            merged = {**fq, "qp": qp_frame_slice(fqp)}
            if pace is not None:
                pace.wait(merged["t"])
            if emit is not None:
                emit(merged)
        pending_q.clear()
        pending_qp.clear()
        if pace is not None:
            with pace.cv:
                pending, pace.pending_view = pace.pending_view, None
            if pending is not None:
                manual_view[0] = pending
                if emit is not None:
                    emit(dict(type="manual_lane_view", time_s=h_q.scheduler.now_us * 1e-6, value=pending))
    return h_q.run(), h_qp.run()


def simulate(scenario, planner, seed):
    return make_harness(scenario, planner, seed).run()


class Failure(Exception):
    def __init__(self, cls, message):
        super().__init__(message)
        self.cls = cls


def _blames_sut(error: BaseException) -> bool:
    return any("adapters" in f.filename and "sil" in f.filename for f in traceback.extract_tb(error.__traceback__))


def run(folder: Path) -> None:
    from eval import case, checksum, differential, metrics, planner_choice, provenance, run_bundle
    request = json.loads((folder / "request.json").read_text(encoding="utf-8"))
    cfg = request.get("config") or {}
    seed = int(request.get("seed", cfg.get("seed", 1)))
    expected_case = (request.get("expect") or {}).get("case_hash")

    send(dict(type="phase", phase="resolve"))
    try:
        recipe = request.get("recipe") or recipe_from_config(cfg)
        scenario = case.resolve(recipe)
        doc = case.document(recipe, scenario)
        from execution import bundle
        bundle.write_json(folder / "resolved-case.json", doc)
        planner, planner_qp = planner_choice.resolve_dual(request.get("planner_only"))
        if not scenario_uses_lcc(scenario):
            planner_qp = None
    except SystemExit as error:
        raise Failure("INFRA", str(error)) from error
    except Exception as error:  # noqa: BLE001
        raise Failure("INFRA", f"{type(error).__name__}: {error}") from error
    if expected_case and doc["case_hash"] != expected_case:
        raise Failure("INFRA", f"Ca đã đổi: case_hash {doc['case_hash'][:12]} khác bản gốc {expected_case[:12]}")

    # Timeout theo đồng hồ thật, trừ thời gian pause. Dư đủ cho tốc độ tối thiểu 0,5x (và 2 planner song song).
    budget_mult = 8 if planner_qp is not None else 6
    send(dict(type="budget", timeout_s=budget_mult * scenario.duration_s + 45))
    pace = Pace(float(request.get("rate", cfg.get("rate", 1))))
    threading.Thread(target=lambda: [pace.command(json.loads(line)) for line in sys.stdin if line.strip()],
                     daemon=True).start()
    try:
        if planner_qp is None:
            h = make_harness(scenario, planner, seed, emit=send, pace=pace)
            send(init_message(h, recipe, planner, seed))
            send(dict(type="phase", phase="simulate"))
            log = h.run()
            log_qp = None
        else:
            h, h_qp, pending_q, pending_qp, manual_view = make_dual_harnesses(scenario, planner, planner_qp, seed, pace=pace)
            send(init_message(h, recipe, planner, seed, planner_qp=planner_qp))
            send(dict(type="phase", phase="simulate"))
            log, log_qp = run_dual_harnesses(h, h_qp, pending_q, pending_qp, manual_view, scenario, emit=send, pace=pace)
    except Exception as error:  # noqa: BLE001
        raise Failure("SUT_EXECUTION" if _blames_sut(error) else "SIM_ERROR",
                      f"{type(error).__name__}: {error}") from error

    send(dict(type="phase", phase="evaluate"))
    try:
        result = metrics.evaluate(log)
        result.criteria.extend(differential.criteria(h.scenario, log, planner, seed))
        result_qp = None
        if log_qp is not None and planner_qp is not None:
            result_qp = metrics.evaluate(log_qp)
            result_qp.criteria.extend(differential.criteria(h_qp.scenario, log_qp, planner_qp, seed))
    except Exception as error:  # noqa: BLE001
        raise Failure("EVAL_ERROR", f"{type(error).__name__}: {error}") from error

    send(dict(type="phase", phase="write"))
    try:
        manifest = run_bundle.write(folder, run_id=request["run_id"], parent=request.get("parent_run_id"), kind="live",
                                    doc=doc, planner=planner, seed=seed, log=log, result=result)
        if result_qp is not None and log_qp is not None and planner_qp is not None:
            bundle.write_json(folder / "evaluation_qp.json", {"schema": run_bundle.EVALUATION_SCHEMA,
                                                              "evaluator_commit": manifest["git"]["commit"],
                                                              **result_qp.to_dict()})
            manifest["qp_libraries"] = provenance.library_infos(planner_qp, external=True)
            manifest["bundle"]["behavior_checksum_qp"] = checksum.behavior_checksum(log_qp)
            provenance.write(manifest, folder)
    except Exception as error:  # noqa: BLE001
        raise Failure("INFRA", f"{type(error).__name__}: {error}") from error
    send(done_message(result, result_qp=result_qp))


def main():
    global OUT
    OUT = sys.stdout
    sys.stdout = sys.stderr  # Giữ stdout dành cho NDJSON; đầu ra ngoài giao thức của thư viện đi sang stderr.
    if len(sys.argv) >= 2 and sys.argv[1] == "catalog":
        try:
            send(catalog())
        except Exception as e:  # noqa: BLE001
            send(dict(type="error", message=f"{type(e).__name__}: {e}"))
        return
    if len(sys.argv) == 3 and sys.argv[1] == "run":
        faulthandler.enable(sys.stderr)  # Khi thư viện native crash, Python stack được ghi vào worker.log.
        try:
            run(Path(sys.argv[2]))
        except BrokenPipeError:
            pass
        except Failure as error:
            traceback.print_exc()
            send(dict(type="error", **{"class": error.cls}, message=str(error)))
            raise SystemExit(3)
        return
    raise SystemExit(USAGE)


if __name__ == "__main__":
    main()
