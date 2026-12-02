"""Camera làn cho đường có giao lộ: lớp phát hiện thô (mẫu sơn của cả bốn nhánh và gờ lề) rồi lớp
liên kết (association) ra đúng LaneModel của ICD 5.1. Mô hình hóa theo Simulation Handbook (mục camera giao lộ); mọi mức
nhiễu, mất mẫu, nhầm lớp là tham số của kịch bản (nhóm tự thống nhất, không có nguồn đo thật).

Lớp liên kết CHỈ thấy `Detection` (điểm, nhãn đoán của bộ phát hiện, độ tin cậy), đầu ra trước đó của
chính nó và chuyển động ego. Nhãn thật (nhánh, lớp, id nguyên thủy) nằm trong `Truth`, chỉ để log.
"""

from dataclasses import dataclass, field, replace
from math import atan2, cos, exp, pi, radians, sin, tan

import numpy as np

from interfaces import (
    FrameId,
    Header,
    LaneLine,
    LaneModel,
    LaneWidthSource,
    LineStatus,
    LineType,
    RoadEdge,
    RoadEdgeType,
    Side,
)
from sim.sensors.lane_camera import SIGMA_C0_M, CameraPose
from sim.sensors.line_fit import (
    FOV_DEG,
    IMAGE_WIDTH_PX,
    MOUNT_X_M,
    QUAD_SPAN_M,
    SIGMA_U_PX,
    fit_line as _fit,
    lateral_sigma,
)
from sim.sensors.line_sweep import LineSweep
from sim.world.junction import PERPENDICULAR_LEGS, Junction
from sim.world.traffic import TrafficState

SLOTS = ("L2", "L1", "R1", "R2", "EL", "ER")
_ZERO = (0.0,) * 4
_LOST_LINE = LaneLine(0.0, 0.0, 0.0, 0.0, _ZERO, 0.0, 0.0, 0.0, LineType.UNKNOWN, False, LineStatus.LOST, 0.0)
_LOST_EDGE = RoadEdge(0.0, 0.0, 0.0, 0.0, _ZERO, 0.0, 0.0, 0.0, RoadEdgeType.UNKNOWN, LineStatus.LOST, 0.0)
CHUNK_M = 4.0  # nhóm tự thống nhất: độ dài tối đa của một đoạn phát hiện.
MAX_OWN_LINE_M = 5.5  # mentor: bề rộng làn tối đa 5,5 m. L1, R1 không xa xe hơn và không cách nhau hơn mức này.
DASH_MIN_LEN_M = 0.4  # nhóm tự thống nhất: độ dài tối thiểu của một nét đứt được phát hiện.
BENT_DEG = 1.0  # nhóm tự thống nhất: hướng vạch lệch quá mức này so với hướng của thân vạch thì tính là phần cong.
_LONG_CLASSES = ("lane_line", "edge_line", "centre_line", "dotted_extension")


@dataclass(frozen=True, slots=True)
class JunctionCameraConfig:
    """Mọi tham số camera giao lộ. Đơn vị và dải ở docstring từng nhóm; mặc định là nhóm tự thống nhất."""

    level: str = "nominal"  # "clean": mọi xác suất 1, không nhầm lớp, không mất mẫu (vẫn có nhiễu sàn).
    # Hình học camera.
    fov_deg: float = FOV_DEG  # [20, 170] góc nhìn ngang.
    mount_x_m: float = MOUNT_X_M  # [0, 3] camera nằm trước trục sau.
    mount_height_m: float = 1.3  # [0.5, 2.5]
    image_width_px: float = IMAGE_WIDTH_PX
    sigma_u_px: float = SIGMA_U_PX  # [0, 5] nhiễu ngang trong ảnh.
    sigma_v_px: float = 0.5  # [0, 5] nhiễu dọc trong ảnh.
    grazing_ref_deg: float = 1.0  # [0.1, 10] góc giữa vạch và tia nhìn dưới mức này thì xác suất giảm.
    # Xác suất phát hiện cơ bản theo lớp, và hệ số cho nhánh vuông góc (left, right).
    p_lane: float = 0.99
    p_stop: float = 0.9
    p_crosswalk: float = 0.9
    p_curb: float = 0.95
    perp_detect_mult: float = 0.7  # [0, 1] gợi ý quét 1,0 / 0,7 / 0,5 / 0,3.
    perp_noise_mult: float = 2.0  # [1, 10] nhân nhiễu điểm của nhánh vuông góc.
    dropout_dwell_s: float = 0.5  # [0,05, 5] thời gian mất mẫu trung bình mỗi lần (Markov).
    # Nhầm lớp: xác suất ở trạng thái nhầm tại mỗi thời điểm (0 là tắt).
    p_crosswalk_false: float = 0.0  # vạch qua đường (thanh dọc) thành vạch dọc ngắn.
    p_stop_false: float = 0.0  # vạch dừng thành đoạn dọc ngắn.
    p_curb_return_false: float = 0.0  # gờ cong thành mép đường.
    confusion_dwell_s: float = 1.0
    false_line_len_m: float = 3.0
    # Chế độ lỗi "biên cong": gờ hoặc gờ cong sát làn ego được đưa vào L1/R1 (và mép đường).
    bend_side: str = "off"  # "off", "left", "right".
    bend_follow_arc_m: float = 10.0  # [0, 60] chiều dài cung gờ cong còn bị theo (tính từ điểm tiếp xúc).
    bend_conf_scale: float = 1.0  # [0, 1] 1 là tin cậy đầy đủ cho vạch sai; nhỏ hơn là bộ phát hiện nghi ngờ.
    bend_p: float = 1.0  # [0, 1] xác suất ở trạng thái lỗi.
    # Vạch sơn cong thật (mũi dải phân cách): nhân độ tin cậy của phần vạch có hướng lệch quá BENT_DEG.
    nose_conf_scale: float = 1.0  # [0, 1] 1 là bộ phát hiện tin vạch cong như vạch thẳng.
    # Vạch cong dần T-3 đến T+0 theo ảnh mentor (line_sweep). Thay L1, R1 từ T-4 tới hết hộp giao lộ; L2, R2 và hai mép LOST.
    sweep: str = "off"  # "off", "straight" (đối chứng: hai vạch thẳng), "left", "right" (phía có vạch cong).
    sweep_step_m: float = 10.0  # [2, 20] quãng đường giữa hai bước T.
    sweep_stop_gap_m: float = 3.9  # [0, 30] trục sau cách vạch dừng ở T+0; 3,9 là đầu xe tới vạch dừng.
    sweep_conf: float = 0.9  # [0, 1] độ tin cậy của cả hai vạch khi MEASURED.
    sweep_after: str = "lost"  # Sau T+0, vạch thẳng: "keep" còn tới hết hộp, "lost" mất. Vạch cong luôn mất.
    sweep_flicker_s: float = 0.0  # [0, 5] vạch thẳng thấy rồi mất luân phiên, mỗi nửa chu kỳ dài chừng này. 0 là tắt.
    sweep_bent: bool = True  # False: lượt đối chứng của PP-SWR-072. Vạch ở phía sweep giữ thẳng, lúc thấy và lúc mất không đổi.
    # Liên kết.
    heading_gate_deg: float = 15.0
    lateral_gate_m: float = 0.8
    extrap_gate_per_m: float = 0.03
    min_points: int = 4
    min_span_m: float = 3.0
    hold_s: float = 1.0  # [0,5, 2] thời gian giữ PREDICTED sau lần MEASURED cuối.
    prior_lane_width_m: float = 3.5

    def __post_init__(self) -> None:
        if self.level not in ("nominal", "clean") or self.bend_side not in ("off", "left", "right"):
            raise ValueError("level nominal|clean, bend_side off|left|right")
        if self.sweep not in ("off", "straight", "left", "right") or self.sweep_after not in ("keep", "lost"):
            raise ValueError("sweep off|straight|left|right, sweep_after keep|lost")
        checks = {"fov_deg": (20, 170), "mount_x_m": (0, 3), "mount_height_m": (0.5, 2.5),
                  "sigma_u_px": (0, 5), "sigma_v_px": (0, 5), "grazing_ref_deg": (0.1, 10),
                  "perp_detect_mult": (0, 1), "perp_noise_mult": (1, 10), "dropout_dwell_s": (0.05, 5),
                  "confusion_dwell_s": (0.05, 10), "bend_follow_arc_m": (0, 60), "bend_conf_scale": (0, 1),
                  "bend_p": (0, 1), "nose_conf_scale": (0, 1), "hold_s": (0.1, 5), "p_lane": (0, 1), "p_stop": (0, 1),
                  "p_crosswalk": (0, 1), "p_curb": (0, 1), "p_crosswalk_false": (0, 1), "p_stop_false": (0, 1),
                  "p_curb_return_false": (0, 1), "false_line_len_m": (0.5, 20), "lateral_gate_m": (0.1, 3),
                  "sweep_step_m": (2, 20), "sweep_stop_gap_m": (0, 30), "sweep_conf": (0, 1),
                  "sweep_flicker_s": (0, 5)}
        for name, (lo, hi) in checks.items():
            v = getattr(self, name)
            if not lo <= v <= hi:
                raise ValueError(f"{name}={v} ngoài [{lo}, {hi}]")

    def effective(self) -> "JunctionCameraConfig":
        if self.level != "clean":
            return self
        return replace(self, p_lane=1.0, p_stop=1.0, p_crosswalk=1.0, p_curb=1.0, perp_detect_mult=1.0,
                       perp_noise_mult=1.0, p_crosswalk_false=0.0, p_stop_false=0.0, p_curb_return_false=0.0,
                       bend_side="off", sweep="off", dropout_dwell_s=0.05)


@dataclass(frozen=True, slots=True)
class Detection:
    """Đầu ra của bộ phát hiện, trong base_link. KHÔNG có nhánh, lớp thật hay id."""

    points: np.ndarray  # (n, 2) [m]
    sigma_y: np.ndarray  # (n,) [m] độ lệch chuẩn ngang mà bộ phát hiện tự báo.
    guess: str  # "long" (vạch dọc), "curb", "crosswalk", "stop", "curb_return".
    conf: float
    line_type: LineType
    cross_from_left: bool
    cross_from_right: bool


@dataclass(frozen=True, slots=True)
class Truth:
    """Nhãn thật của một Detection, chỉ để log và kiểm tra."""

    leg: str
    klass: str
    confused: bool = False
    bend: bool = False


@dataclass(frozen=True, slots=True)
class RawDetection:
    """Bản ghi log một phát hiện: nhãn thật, nhãn đoán, điểm (base_link), slot đã nhận và lý do bị loại."""

    leg: str
    klass: str
    guess: str
    confused: bool
    bend: bool
    points: np.ndarray
    slot: int  # Chỉ số trong SLOTS, -1 nếu không dùng.
    reason: str  # "" nếu có slot; "guess:<x>", "heading", "lateral", "support", "view_limit", "lane_width", "sweep" (line_sweep thay), "no_slot".
    used: np.ndarray  # (n,) bool: điểm nào thực sự vào phép fit của slot.


@dataclass(frozen=True, slots=True)
class SlotReport:
    slot: str
    status: str
    n_points: int
    view_start: float
    view_end: float


@dataclass(frozen=True, slots=True)
class RawFrame:
    stamp_us: int
    detections: tuple[RawDetection, ...]
    slots: tuple[SlotReport, ...]


@dataclass(slots=True)
class _Track:
    coeffs: np.ndarray
    x0: float
    x1: float
    var: np.ndarray
    conf: float
    last_us: int
    line_type: LineType
    cross_l: bool
    cross_r: bool


def _poly(c, x):
    return c[0] + x * (c[1] + x * (c[2] + x * c[3]))


def _main_heading(a):
    """Hướng của thân vạch: trung vị hướng các đoạn (mọi đoạn dài bằng nhau), đúng cả ở gần ±pi."""
    ref = atan2(float(np.sin(a).sum()), float(np.cos(a).sum()))
    return ref + float(np.median((a - ref + pi) % (2 * pi) - pi))


class LineAssociator:
    """Gom Detection thành 4 vạch và 2 mép; giữ track của chính nó, dùng chuyển động ego."""

    def __init__(self, cfg: JunctionCameraConfig, view_start_m: float, view_end_m: float) -> None:
        self.cfg = cfg
        self.view_start, self.view_end = view_start_m, view_end_m
        self.tracks: list[_Track | None] = [None] * 6
        self.prev_pose: tuple[float, float, float] | None = None
        self.width = cfg.prior_lane_width_m
        self.width_measured = False

    # ---------- dự đoán theo chuyển động ego ----------
    def _to_current(self, track: _Track, pose):
        px, py, pyaw = self.prev_pose
        x, y, yaw = pose
        xs = np.linspace(track.x0, track.x1, 20)
        ys = _poly(track.coeffs, xs)
        c0, s0 = cos(pyaw), sin(pyaw)
        wx, wy = px + c0 * xs - s0 * ys, py + s0 * xs + c0 * ys
        c1, s1 = cos(yaw), sin(yaw)
        cx = c1 * (wx - x) + s1 * (wy - y)
        cy = -s1 * (wx - x) + c1 * (wy - y)
        span = float(cx.max() - cx.min())
        deg = 1 if span < QUAD_SPAN_M or float(cx.min()) > 2.0 * span else 2 if span < 40.0 else 3
        coeffs = np.zeros(4)
        fit = np.polyfit(cx, cy, deg)[::-1]
        coeffs[:deg + 1] = fit
        return coeffs, float(cx.min()), float(cx.max())

    def _predict(self, pose):
        if self.prev_pose is None:
            return
        for i, tr in enumerate(self.tracks):
            if tr is None:
                continue
            tr.coeffs, tr.x0, tr.x1 = self._to_current(tr, pose)

    def _y_pred(self, tr: _Track, x):
        xc = np.clip(x, tr.x0, tr.x1)
        y = _poly(tr.coeffs, xc)
        slope = tr.coeffs[1] + xc * (2 * tr.coeffs[2] + 3 * tr.coeffs[3] * xc)
        return y + slope * (x - xc), slope, np.abs(x - xc)

    # ---------- đặc trưng của detection ----------
    @staticmethod
    def _features(det: Detection):
        p = det.points
        c = p.mean(axis=0)
        if len(p) >= 2:
            _, _, vt = np.linalg.svd(p - c, full_matrices=False)
            d = vt[0]
            h = atan2(d[1], d[0])
            h = (h + pi / 2) % pi - pi / 2
        else:
            h = 0.0
        x_span = float(p[:, 0].max() - p[:, 0].min())
        # Vị trí ngang trung bình: đoạn ngắn ở xa có hướng nhiễu, nên không ngoại suy về x = 0.
        a = float(c[1]) if abs(h) < radians(80) else float("nan")
        return h, a, x_span

    # ---------- bước chính ----------
    def step(self, now_us, pose, dets: list[Detection], view_limits):
        cfg = self.cfg
        gate_h = radians(cfg.heading_gate_deg)
        self._predict(pose)
        notes = [("", -1) for _ in dets]  # (lý do, slot)
        feats = [self._features(d) for d in dets]
        change = Side.NONE
        # Đổi làn: vạch L1 (R1) dự đoán đi qua trục sau.
        l1, r1 = self.tracks[1], self.tracks[2]
        if l1 is not None and _poly(l1.coeffs, 0.0) < 0.0:
            self.tracks[:4] = [None, self.tracks[0], l1, r1]
            change = Side.LEFT
        elif r1 is not None and _poly(r1.coeffs, 0.0) > 0.0:
            self.tracks[:4] = [l1, r1, self.tracks[3], None]
            change = Side.RIGHT
        assigned: list[list[int]] = [[] for _ in SLOTS]
        reasons = ["" for _ in dets]
        # Gán theo track hiện có.
        for i, det in enumerate(dets):
            if det.guess not in ("long", "curb"):
                reasons[i] = f"guess:{det.guess}"
                continue
            h, a, _ = feats[i]
            slots = range(4) if det.guess == "long" else range(4, 6)
            best, why = None, "no_slot"
            for s in slots:
                tr = self.tracks[s]
                if tr is None:
                    continue
                if s < 4 and np.isfinite(a) and abs(a) > MAX_OWN_LINE_M * (1 if s in (1, 2) else 2):
                    continue  # Cùng giới hạn như lúc nhận mới: vạch ở xa không thể là vạch của làn mình.
                yp, slope, outside = self._y_pred(tr, det.points[:, 0])
                gate = cfg.lateral_gate_m + cfg.extrap_gate_per_m * outside
                resid = np.abs(det.points[:, 1] - yp)
                if abs(h - atan(float(np.mean(slope)))) > gate_h:
                    why = "heading"
                    continue
                if float(np.mean(resid <= gate)) < 0.6:
                    why = "lateral" if why == "no_slot" else why
                    continue
                score = float(np.median(resid))
                if best is None or score < best[0]:
                    best = (score, s)
            if best is not None:
                assigned[best[1]].append(i)
            else:
                reasons[i] = why
        # Khởi tạo hoặc nhận lại slot trống từ các detection chưa gán.
        free = [i for i, d in enumerate(dets) if d.guess in ("long", "curb") and not any(i in a for a in assigned)]
        self._acquire(dets, feats, free, assigned, reasons, gate_h)
        return self._finish(now_us, pose, dets, assigned, reasons, view_limits, change)

    def _acquire(self, dets, feats, free, assigned, reasons, gate_h):
        cfg = self.cfg
        for kind, slots in (("long", (1, 2, 0, 3)), ("curb", (4, 5))):
            cand = [i for i in free if dets[i].guess == kind and abs(feats[i][0]) <= gate_h
                    and np.isfinite(feats[i][1]) and not any(i in a for a in assigned)]
            # Gom theo cắt trục y của đường thẳng đi qua điểm.
            cand.sort(key=lambda i: feats[i][1])
            clusters = []
            for i in cand:
                if clusters and abs(feats[i][1] - clusters[-1][-1][1]) < 0.6:
                    clusters[-1].append((i, feats[i][1]))
                else:
                    clusters.append([(i, feats[i][1])])
            ys = [float(np.mean([a for _, a in c])) for c in clusters]
            lateral = {s: (None if self.tracks[s] is None else float(_poly(self.tracks[s].coeffs, 0.0)))
                       for s in range(4)}
            for s in slots:
                if self.tracks[s] is not None or any(assigned[s]):
                    continue
                pick, replace_other = None, False
                for k, (c, y) in enumerate(zip(clusters, ys)):
                    if not self._order_ok(s, y, lateral):
                        continue
                    pair = "ok"
                    if s in (1, 2):
                        pair = self._pair_check(s, np.vstack([dets[i].points for i, _ in c]), dets, assigned)
                        if pair == "reject":
                            continue
                    if pick is None or self._nearer(s, y, ys[pick]):
                        pick, replace_other = k, pair == "replace"
                if pick is None:
                    continue
                if replace_other:
                    self._move_outward(3 - s, assigned, lateral, reasons)
                assigned[s] = [i for i, _ in clusters.pop(pick)]
                y_pick = ys.pop(pick)
                if s < 4:
                    lateral[s] = y_pick
                for i in assigned[s]:
                    reasons[i] = ""

    def _supported(self, pts):
        return len(pts) >= self.cfg.min_points and float(np.ptp(pts[:, 0])) >= self.cfg.min_span_m

    def _pair_check(self, s, pts, dets, assigned):
        """Vạch mới `pts` ghép với vạch kia của làn mình: "ok", "reject" (bỏ vạch mới) hoặc "replace".

        Bề rộng cặp là khoảng cách ngang nhỏ nhất, nên cặp chỉ loe ở xa không bị coi là quá rộng. Chỉ
        dùng đoạn nhìn thấy, vì vạch cong ngoại suy về x = 0 có thể lệch nhiều mét. Cặp quá rộng thì vạch
        xa xe hơn không thuộc làn mình; đoạn chưa đủ để thành track không được thay vạch đang có."""
        other = 3 - s
        tr = self.tracks[other]
        if tr is not None:
            x = np.linspace(tr.x0, tr.x1, 20)
            y = _poly(tr.coeffs, x)
        elif assigned[other]:
            ref = np.vstack([dets[i].points for i in assigned[other]])
            if not self._supported(ref):
                return "ok"
            x, y = ref[np.argsort(ref[:, 0])].T
        else:
            return "ok"
        if float(np.min(np.abs(pts[:, 1] - np.interp(pts[:, 0], x, y)))) <= MAX_OWN_LINE_M:
            return "ok"
        nearer = float(np.mean(np.abs(pts[:, 1]))) < float(np.mean(np.abs(y)))
        return "replace" if nearer and self._supported(pts) else "reject"

    def _move_outward(self, s, assigned, lateral, reasons):
        """Vạch đang ở L1 (R1) không thuộc làn mình: chuyển ra L2 (R2) nếu còn trống, không thì bỏ."""
        outer = {1: 0, 2: 3}[s]
        if self.tracks[outer] is None and not assigned[outer]:
            self.tracks[outer], assigned[outer] = self.tracks[s], assigned[s]
            lateral[outer] = lateral[s]
        else:
            for i in assigned[s]:
                reasons[i] = "lane_width"
        self.tracks[s], assigned[s], lateral[s] = None, [], None

    @staticmethod
    def _order_ok(s, y, lateral):
        margin = 0.5
        order = [0, 1, 2, 3]  # L2, L1, R1, R2 từ trái sang phải.
        if s == 4:
            others = [lateral[k] for k in (0, 1) if lateral[k] is not None]
            return y > (max(others) + 0.2 if others else 0.0)
        if s == 5:
            others = [lateral[k] for k in (2, 3) if lateral[k] is not None]
            return y < (min(others) - 0.2 if others else 0.0)
        left = s in (0, 1)
        if (y > 0) != left:
            return False
        if abs(y) > MAX_OWN_LINE_M * (1 if s in (1, 2) else 2):
            return False  # Vạch ngoài mọi bề rộng làn có thể: không nhận làm vạch của làn mình.
        for k in order:
            v = lateral[k]
            if v is None or k == s:
                continue
            outer_of_s = (k < s) if left else (k > s)
            if outer_of_s and not (abs(y) < abs(v) - margin):
                return False
            if not outer_of_s and left == (k in (0, 1)) and not (abs(y) > abs(v) + margin):
                return False
        return True

    @staticmethod
    def _nearer(s, y, other):
        return abs(y) < abs(other)  # Gần nhất trong số các ứng viên thỏa thứ tự.

    def _finish(self, now_us, pose, dets, assigned, reasons, view_limits, change):
        cfg = self.cfg
        measured = [False] * 6
        used = [np.zeros(len(d.points), bool) for d in dets]
        slots_out, reports = [], []
        for s in range(6):
            idx = assigned[s]
            tr = self.tracks[s]
            if idx:
                pts = np.vstack([dets[i].points for i in idx])
                sig = np.concatenate([dets[i].sigma_y for i in idx])
                owner = np.concatenate([np.full(len(dets[i].points), i) for i in idx])
                own_pos = np.concatenate([np.arange(len(dets[i].points)) for i in idx])
                keep = np.ones(len(pts), bool)
                if s < 4 and view_limits is not None and view_limits[s] is not None:
                    keep = pts[:, 0] <= view_limits[s]
                lo_ok = pts[:, 0] >= self.view_start
                keep &= lo_ok & (pts[:, 0] <= self.view_end)
                p, sg, ow, po = pts[keep], sig[keep], owner[keep], own_pos[keep]
                span = float(p[:, 0].max() - p[:, 0].min()) if len(p) else 0.0
                if len(p) >= cfg.min_points and span >= cfg.min_span_m:
                    coeffs, var = _fit(p[:, 0], p[:, 1], sg)
                    x0, x1 = float(p[:, 0].min()), float(p[:, 0].max())
                    conf = float(np.average([dets[i].conf for i in idx],
                                            weights=[len(dets[i].points) for i in idx]))
                    conf *= min(1.0, len(p) / 15.0) * min(1.0, span / 15.0)
                    ref = dets[max(idx, key=lambda i: len(dets[i].points))]
                    self.tracks[s] = _Track(coeffs, x0, x1, var, min(1.0, conf), now_us, ref.line_type,
                                            ref.cross_from_left, ref.cross_from_right)
                    measured[s] = True
                    for i, k in zip(ow, po):
                        used[i][k] = True
                    for i in idx:
                        reasons[i] = ""
                    for i in set(idx) - set(ow.tolist()):
                        reasons[i] = "view_limit"
                else:
                    for i in idx:
                        reasons[i] = "support"
                    assigned[s] = []
        for s in range(6):
            tr = self.tracks[s]
            if tr is None:
                slots_out.append(None)
                reports.append(SlotReport(SLOTS[s], "LOST", 0, 0.0, 0.0))
                continue
            if measured[s]:
                msg = (tr, LineStatus.MEASURED, 0.0, tr.x0, tr.x1, tr.var, tr.conf)
            else:
                t = (now_us - tr.last_us) * 1e-6
                lo = max(tr.x0, self.view_start)
                if t > cfg.hold_s or tr.x1 - lo <= 0.5:
                    self.tracks[s] = None
                    slots_out.append(None)
                    reports.append(SlotReport(SLOTS[s], "LOST", 0, 0.0, 0.0))
                    continue
                var = tr.var + np.array([(0.1 * t) ** 2, (0.01 * t) ** 2, 0.0, 0.0])
                msg = (tr, LineStatus.PREDICTED, t, lo, min(tr.x1, self.view_end), var,
                       tr.conf * max(0.0, 1.0 - t / cfg.hold_s))
            slots_out.append(msg)
            n_used = sum(int(used[i].sum()) for i in assigned[s]) if measured[s] else 0
            reports.append(SlotReport(SLOTS[s], msg[1].name, n_used, msg[3], msg[4]))
        # Bề rộng làn.
        left, right = slots_out[1], slots_out[2]
        if left and right and left[1] == LineStatus.MEASURED and right[1] == LineStatus.MEASURED:
            lo, hi = max(left[3], right[3]), min(left[4], right[4])
            x = 0.5 * (lo + hi) if hi > lo else max(0.0, 0.5 * (left[3] + right[3]))
            w = float(_poly(left[0].coeffs, x) - _poly(right[0].coeffs, x))
            if w > 0.5:
                self.width, self.width_measured = w, True
        source = LaneWidthSource.MEASURED if (left and right and left[1] == right[1] == LineStatus.MEASURED) \
            else LaneWidthSource.REMEMBERED
        self.prev_pose = pose
        return slots_out, reports, self.width, source, change, reasons, used, assigned


def atan(v: float) -> float:
    return atan2(v, 1.0)


class JunctionCamera:
    """Phát hiện thô và liên kết cho đường có giao lộ. Giao diện giống LaneCamera."""

    def __init__(self, junction: Junction, config: JunctionCameraConfig, rng: np.random.Generator,
                 view_end_m: float = 80.0, *, view_start_m: float = 0.0) -> None:
        self.cfg = config.effective()
        self.requested = config
        self.rng = rng
        self.view_start_m, self.view_end_m = view_start_m, view_end_m
        self.junction = junction
        self.lane_index = 0
        self._counter = 0
        self.assoc = LineAssociator(self.cfg, view_start_m, view_end_m)
        self.last_frame: RawFrame | None = None
        prims = junction.primitives
        self._prims = prims
        self._pts = np.vstack([p.points for p in prims])
        self._on = np.concatenate([p.paint_on for p in prims])
        self._pid = np.concatenate([np.full(len(p.points), i) for i, p in enumerate(prims)])
        tang = []
        for p in prims:
            d = np.diff(p.points, axis=0)
            a = np.arctan2(d[:, 1], d[:, 0])
            tang.append(np.r_[a, a[-1]])
        self._tang = np.concatenate(tang)
        # Góc so với thân vạch của chính nó, không theo hướng xe (PP-PR-117).
        self._bent_angle = np.concatenate([(a - _main_heading(a) + pi) % (2 * pi) - pi for a in tang])
        groups = {}
        for p in prims:
            groups.setdefault(p.group, len(groups))
        self._gid = np.array([groups[p.group] for p in prims])
        ng = len(groups)
        self._pt_gid = self._gid[self._pid]
        c = self.cfg
        perp = np.array([p.leg in PERPENDICULAR_LEGS for p in prims])
        self._perp = perp
        base = {"lane_line": c.p_lane, "edge_line": c.p_lane, "centre_line": c.p_lane,
                "dotted_extension": c.p_lane, "stop_line": c.p_stop, "crosswalk_bar": c.p_crosswalk,
                "curb": c.p_curb, "curb_return": c.p_curb}
        p_det = np.array([base[p.klass] * (c.perp_detect_mult if p.leg in PERPENDICULAR_LEGS else 1.0)
                          for p in prims])
        self._p_group = np.zeros(ng)
        self._conf_p = np.zeros(ng)
        for i, p in enumerate(prims):
            self._p_group[self._gid[i]] = p_det[i]
            self._conf_p[self._gid[i]] = {"crosswalk_bar": c.p_crosswalk_false, "stop_line": c.p_stop_false,
                                          "curb_return": c.p_curb_return_false}.get(p.klass, 0.0)
        # Tập nguyên thủy bị chế độ biên cong chi phối (gờ và gờ cong của nhánh đến, theo phía).
        self._bend = np.zeros(len(prims), bool)
        if c.bend_side != "off":
            for i, p in enumerate(prims):
                if p.leg == "approach" and p.klass in ("curb", "curb_return"):
                    y = float(np.mean(p.points[:, 1]))
                    self._bend[i] = (y > 0) == (c.bend_side == "left")
        # Gờ thẳng chỉ bị nhận làm vạch từ chỗ vạch sơn cùng phía kết thúc (vạch dừng); trước đó vạch sơn
        # thật chiếm vị trí này và hai nguồn không tranh nhau trong phép fit.
        paint_x = [float(p.points[p.paint_on, 0].max()) for p in prims
                   if c.bend_side != "off" and p.leg == "approach" and p.klass in ("edge_line", "lane_line")
                   and p.paint_on.any() and (float(np.mean(p.points[:, 1])) > 0) == (c.bend_side == "left")
                   and abs(float(np.mean(p.points[:, 1]))) > 1.0]
        self._bend_x0 = max(paint_x, default=-np.inf)
        self._bend_arc = np.zeros(len(prims))  # Độ dài cung từ điểm đầu mỗi nguyên thủy.
        self._stub_u = rng.random(ng)
        self._tracked = rng.random(ng) < self._p_group  # Trạng thái đầu theo phân bố dừng.
        self._confused = rng.random(ng) < self._conf_p
        self._bend_on = bool(rng.random() < c.bend_p)
        self._last_us: int | None = None
        self._sweep = None if c.sweep == "off" else LineSweep(c, junction, rng, view_start_m, view_end_m)

    # ---------- chuỗi Markov hai trạng thái ----------
    @staticmethod
    def _markov(state, p, dwell_s, dt_s, u):
        """state: True là tốt. p: xác suất dừng của trạng thái tốt. Mất mẫu kéo dài trung bình dwell_s."""
        up = np.where(state, 0.0, np.minimum(1.0, dt_s / dwell_s))
        p_safe = np.clip(p, 1e-9, 1.0)
        down = np.where(state, np.minimum(1.0, (dt_s / dwell_s) * (1.0 - p_safe) / p_safe), 0.0)
        down = np.where(p >= 1.0, 0.0, down)
        new = np.where(state, u >= down, u < up)
        return np.where(p <= 0.0, False, new)

    def _occluded(self, pts, cam, vehicles):
        hidden = np.zeros(len(pts), bool)
        for v in vehicles:
            c, s = cos(v.heading), sin(v.heading)
            def loc(q):
                d = q - (v.x, v.y)
                return np.stack([c * d[..., 0] + s * d[..., 1], -s * d[..., 0] + c * d[..., 1]], axis=-1)
            a = loc(np.asarray(cam))
            b = loc(pts)
            d = b - a
            hl, hw = v.length / 2, v.width / 2
            t0 = np.zeros(len(pts))
            t1 = np.ones(len(pts))
            ok = np.ones(len(pts), bool)
            for k, h in ((0, hl), (1, hw)):
                dk = d[:, k]
                with np.errstate(divide="ignore", invalid="ignore"):
                    ta, tb = (-h - a[k]) / dk, (h - a[k]) / dk
                lo, hi = np.minimum(ta, tb), np.maximum(ta, tb)
                par = np.abs(dk) < 1e-12
                inside = np.abs(a[k]) <= h
                lo = np.where(par, np.where(inside, -np.inf, np.inf), lo)
                hi = np.where(par, np.where(inside, np.inf, -np.inf), hi)
                t0, t1 = np.maximum(t0, lo), np.minimum(t1, hi)
            hit = (t0 < t1) & (t0 > 1e-6) & (t0 < 1.0)
            hidden |= hit
        return hidden

    # ---------- phát hiện thô ----------
    def detect(self, now_us, pose: CameraPose, vehicles):
        cfg = self.cfg
        dt = 0.05 if self._last_us is None else max(1e-3, (now_us - self._last_us) * 1e-6)
        self._last_us = now_us
        n_groups = len(self._p_group)
        u = self.rng.random((4, n_groups))
        c, s = cos(pose.yaw), sin(pose.yaw)
        dx, dy = self._pts[:, 0] - pose.x, self._pts[:, 1] - pose.y
        bx, by = c * dx + s * dy, -s * dx + c * dy
        cx = bx - cfg.mount_x_m
        near = (bx >= self.view_start_m) & (bx <= self.view_end_m) & (cx > 0.5) & self._on
        vis = np.flatnonzero(near)
        ang = np.abs(np.arctan2(by[vis], cx[vis]))
        vis = vis[ang <= radians(cfg.fov_deg) / 2]
        # Che khuất bởi xe thật (cả xe dẫn đầu).
        cam = (pose.x + cfg.mount_x_m * c, pose.y + cfg.mount_x_m * s)
        if vehicles and len(vis):
            hidden = self._occluded(self._pts[vis], cam, vehicles)
            vis = vis[~hidden]
        # Hệ số góc nhìn theo nhóm.
        ray = np.arctan2(by[vis], cx[vis])
        g = np.minimum(1.0, np.abs(np.sin(self._tang[vis] - pose.yaw - ray)) / sin(radians(cfg.grazing_ref_deg)))
        gid = self._pt_gid[vis]
        cnt = np.bincount(gid, minlength=n_groups)
        f_view = np.where(cnt > 0, np.bincount(gid, weights=g, minlength=n_groups) / np.maximum(cnt, 1), 1.0)
        p_eff = self._p_group * f_view
        self._tracked = self._markov(self._tracked, p_eff, cfg.dropout_dwell_s, dt, u[0])
        self._confused = self._markov(~self._confused, 1.0 - self._conf_p, cfg.confusion_dwell_s, dt, u[1])
        self._confused = ~self._confused
        self._bend_on = bool(self._markov(np.array([self._bend_on]), np.array([cfg.bend_p]),
                                          cfg.confusion_dwell_s, dt, u[2][:1])[0])
        fade = np.clip((self.view_end_m - bx[vis]) / (0.25 * self.view_end_m), 0.0, 1.0)
        thin = self.rng.random(len(vis)) < fade
        kept = vis[self._tracked[gid] & thin]
        f = (cfg.image_width_px / 2) / tan(radians(cfg.fov_deg) / 2)
        cxk = bx[kept] - cfg.mount_x_m
        mult = np.where(self._perp[self._pid[kept]], cfg.perp_noise_mult, 1.0)
        sig_y = lateral_sigma(bx[kept], cfg.mount_x_m, cfg.sigma_u_px, cfg.image_width_px, cfg.fov_deg) * mult
        sig_x = np.maximum(0.05, cxk ** 2 * cfg.sigma_v_px / (f * cfg.mount_height_m)) * mult
        draws = self.rng.standard_normal((len(kept), 2))
        nx, ny = bx[kept] + sig_x * draws[:, 0], by[kept] + sig_y * draws[:, 1]
        pid = self._pid[kept]
        out: list[tuple[Detection, Truth]] = []
        order = np.argsort(pid, kind="stable")
        pid, nx, ny, sig_y = pid[order], nx[order], ny[order], sig_y[order]
        kept_o = kept[order]
        bounds = np.flatnonzero(np.r_[True, np.diff(pid) != 0, True]) if len(pid) else np.array([0])
        for a, b in zip(bounds[:-1], bounds[1:]):
            i = int(pid[a])
            prim = self._prims[i]
            pts = np.stack([nx[a:b], ny[a:b]], axis=1)
            sg = sig_y[a:b]
            if len(pts) < 2:
                continue
            gi = self._gid[i]
            conf = max(0.0, min(1.0, 0.98 * float(f_view[gi])))
            confused = bool(self._confused[gi])
            lt, cl, cr = prim.line_type, prim.crossable_from_left, prim.crossable_from_right
            k = prim.klass
            if k in _LONG_CLASSES:
                guess = "long"
            elif k == "crosswalk_bar":
                guess = "long" if confused else "crosswalk"
            elif k == "stop_line":
                guess = "stop"
                if confused:
                    out.append(self._stub(prim, gi, pose, c, s, lt, conf))
            elif k == "curb_return":
                guess = "curb" if confused else "curb_return"
            else:
                guess = "curb"
            bend = False
            if self._bend[i] and self._bend_on:
                pos = np.cumsum(np.r_[0.0, np.hypot(*np.diff(prim.points, axis=0).T)])
                # Điểm bị theo: toàn bộ gờ thẳng, hoặc phần cung tới bend_follow_arc_m kể từ điểm tiếp xúc.
                keep_arc = np.ones(len(pts), bool)
                if k == "curb_return":
                    keep_arc = self._arc_of(kept_o[a:b], i, pos) <= cfg.bend_follow_arc_m
                else:
                    keep_arc = self._pts[kept_o[a:b], 0] > self._bend_x0
                conf_b = conf * cfg.bend_conf_scale
                self._emit(out, pts[keep_arc], sg[keep_arc], "long", conf_b, LineType.SOLID, False, False,
                           Truth(prim.leg, k, True, True))
                if k == "curb_return":
                    self._emit(out, pts[keep_arc], sg[keep_arc], "curb", conf_b, LineType.UNKNOWN, False, False,
                               Truth(prim.leg, k, True, True))
                bend = True
            truth = Truth(prim.leg, k, confused and k != "curb", bend)
            if k in _LONG_CLASSES and cfg.nose_conf_scale < 1.0:
                bent = np.abs(self._bent_angle[kept_o[a:b]]) > radians(BENT_DEG)
                self._emit(out, pts[~bent], sg[~bent], guess, conf, lt, cl, cr, truth)
                self._emit(out, pts[bent], sg[bent], guess, conf * cfg.nose_conf_scale, lt, cl, cr, truth)
                continue
            # Đoạn nối đứt (MUTCD 3A.04: nét 0,6 m) ngắn hơn 1 m nhưng vẫn là một phát hiện.
            self._emit(out, pts, sg, guess, conf, lt, cl, cr, truth,
                       DASH_MIN_LEN_M if k == "dotted_extension" else 1.0)
        return out

    @staticmethod
    def _emit(out, pts, sg, guess, conf, lt, cl, cr, truth, min_len=1.0):
        """Chia điểm thành đoạn ngắn (khoảng trống trên 1 m hoặc dài quá CHUNK_M), mỗi đoạn là một Detection,
        như bộ phát hiện xuất polyline từng đoạn; cổng hướng của liên kết áp dụng cho từng đoạn."""
        if len(pts) < 2:
            return
        step = np.hypot(*np.diff(pts, axis=0).T)
        start, run = 0, 0.0
        for j in range(1, len(pts) + 1):
            if j == len(pts) or step[j - 1] > 1.0 or run + step[j - 1] > CHUNK_M:
                if j - start >= 3 and float(np.hypot(*(pts[j - 1] - pts[start]))) >= min_len:
                    out.append((Detection(pts[start:j], sg[start:j], guess, conf, lt, cl, cr), truth))
                start, run = j, 0.0
            else:
                run += step[j - 1]

    def _arc_of(self, point_idx, prim_index, pos):
        start = int(np.searchsorted(self._pid, prim_index))
        return pos[point_idx - start]

    def _stub(self, prim, gi, pose, c, s, lt, conf):
        cfg = self.cfg
        p = prim.points[int(self._stub_u[gi] * (len(prim.points) - 1))]
        d = p - (pose.x, pose.y)
        bx, by = c * d[0] + s * d[1], -s * d[0] + c * d[1]
        xs = bx + np.linspace(-cfg.false_line_len_m / 2, cfg.false_line_len_m / 2, 8)
        pts = np.stack([xs, np.full(8, by)], axis=1)
        ok = (xs >= self.view_start_m) & (xs <= self.view_end_m) & (xs - cfg.mount_x_m > 0.5)
        pts = pts[ok]
        if len(pts) < 2:
            pts = np.stack([np.array([bx, bx + 0.5]), np.array([by, by])], axis=1)
        return (Detection(pts, np.full(len(pts), SIGMA_C0_M), "long", conf, LineType.SOLID, False, False),
                Truth(prim.leg, prim.klass, True, False))

    # ---------- chụp ----------
    def capture(self, now_us: int, pose: CameraPose, view_limits=None, vehicles: list[TrafficState] | None = None):
        pairs = self.detect(now_us, pose, vehicles or [])
        dets = [d for d, _ in pairs]
        slots, reports, width, source, change, reasons, used, assigned = self.assoc.step(
            now_us, (pose.x, pose.y, pose.yaw), dets, view_limits)
        slot_of = {}
        for s, idxs in enumerate(assigned):
            for i in idxs:
                slot_of[i] = s
        raw = []
        for i, (d, t) in enumerate(pairs):
            sl = slot_of.get(i, -1)
            raw.append(RawDetection(t.leg, t.klass, d.guess, t.confused, t.bend, d.points.astype(np.float32),
                                    sl, "" if sl >= 0 else (reasons[i] or "no_slot"), used[i]))
        self.last_frame = RawFrame(now_us, tuple(raw), tuple(reports))
        lines = []
        for s in range(4):
            m = slots[s]
            if m is None:
                lines.append(_LOST_LINE)
                continue
            tr, status, dur, x0, x1, var, conf = m
            c = tr.coeffs
            crossable = tr.cross_r if s < 2 else tr.cross_l
            lines.append(LaneLine(float(c[0]), float(c[1]), float(c[2]), float(c[3]),
                                  tuple(float(v) for v in var), float(x0), float(x1), float(conf), tr.line_type,
                                  bool(crossable), status, float(dur)))
        edges = []
        for s in (4, 5):
            m = slots[s]
            if m is None:
                edges.append(_LOST_EDGE)
                continue
            tr, status, dur, x0, x1, var, conf = m
            c = tr.coeffs
            edges.append(RoadEdge(float(c[0]), float(c[1]), float(c[2]), float(c[3]),
                                  tuple(float(v) for v in var), float(x0), float(x1), float(conf),
                                  RoadEdgeType.CURB, status, float(dur)))
        if change != Side.NONE:
            self.lane_index += 1 if change == Side.LEFT else -1
        msg = LaneModel(Header(now_us, self._counter, True, FrameId.BASE_LINK), tuple(lines), tuple(edges),
                        float(width), source, change)
        self._counter = (self._counter + 1) % 256
        swept = self._sweep and self._sweep.apply(now_us, pose, msg, view_limits, _LOST_LINE, _LOST_EDGE)
        if swept:
            msg, points = swept
            self._log_sweep(msg, points)
            # Track ngầm không được gửi đi: xóa để nó không tự báo đổi làn, hết hộp thì nhận lại vạch thật từ đầu.
            self.assoc.tracks = [None] * len(SLOTS)
        return msg

    def _log_sweep(self, msg, points):
        """Log khớp bản tin đã thay: điểm của vạch thay vào slot của nó, phát hiện thật không còn slot."""
        raw = [replace(d, slot=-1, reason="sweep", used=np.zeros(len(d.points), bool)) if d.slot >= 0 else d
               for d in self.last_frame.detections]
        reports = []
        for s, b in enumerate((*msg.lines, *msg.road_edges)):
            measured = b.status == LineStatus.MEASURED
            if measured:
                raw.append(RawDetection("approach", self._sweep.marks[s].klass, "long", False, s == self._sweep.bent,
                                        points[s].astype(np.float32), s, "", np.ones(len(points[s]), bool)))
            reports.append(SlotReport(SLOTS[s], b.status.name, len(points[s]) if measured else 0,
                                      b.view_range_start, b.view_range_end))
        self.last_frame = RawFrame(self.last_frame.stamp_us, tuple(raw), tuple(reports))
