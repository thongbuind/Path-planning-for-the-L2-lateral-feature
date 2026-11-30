"""Mô tả bất biến của giao lộ: nguyên thủy sơn và gờ lề của cả bốn nhánh, trong hệ tọa độ của Road
(chuỗi ego). Planner không nhận cấu trúc này; chỉ camera, occlusion và log dùng.
"""

from dataclasses import dataclass, field

import numpy as np

from interfaces import LineType

# Nhãn nhánh theo hướng đi của ego: approach (đi tới), exit (đi ra), left và right (cắt ngang).
LEGS = ("approach", "exit", "left", "right", "box")
PERPENDICULAR_LEGS = ("left", "right")
# Lớp nguyên thủy. Lớp nào là vạch sơn dọc theo hướng đường thì camera có thể nhận làm vạch làn.
PAINT_CLASSES = ("lane_line", "edge_line", "centre_line", "dotted_extension", "stop_line", "crosswalk_bar")
PHYSICAL_CLASSES = ("curb", "curb_return")
CLASSES = PAINT_CLASSES + PHYSICAL_CLASSES
POINT_STEP_M = 0.25


@dataclass(frozen=True, slots=True, eq=False)
class MarkPrimitive:
    """Một đường sơn hoặc gờ. `points` là đường gấp khúc (N, 2) theo bước POINT_STEP_M; `paint_on`
    cho biết điểm nào có sơn (vạch đứt có đoạn trống)."""

    id: str
    leg: str
    klass: str
    group: str  # Các nguyên thủy cùng group dùng chung trạng thái mất mẫu (một vạch kẻ, một vạch dừng...).
    points: np.ndarray
    paint_on: np.ndarray
    width_m: float
    line_type: LineType
    crossable_from_left: bool
    crossable_from_right: bool

    def __post_init__(self) -> None:
        if self.leg not in LEGS or self.klass not in CLASSES:
            raise ValueError(f"invalid primitive leg/class: {self.leg!r}/{self.klass!r}")
        if self.points.ndim != 2 or self.points.shape[1] != 2 or len(self.points) < 2:
            raise ValueError("a primitive needs at least two (x, y) points")
        if self.paint_on.shape != (len(self.points),):
            raise ValueError("paint_on needs one flag per point")
        self.points.setflags(write=False)
        self.paint_on.setflags(write=False)


@dataclass(frozen=True, slots=True)
class SignalHead:
    id: str
    leg: str
    x: float
    y: float
    controller: str


@dataclass(frozen=True, slots=True)
class Junction:
    """Toàn bộ vạch và gờ của giao lộ, kèm vị trí các mốc trên chuỗi ego (station s của Road)."""

    primitives: tuple[MarkPrimitive, ...]
    stations: dict[str, float] = field(default_factory=dict)
    signal_heads: tuple[SignalHead, ...] = ()
    legs: dict[str, str] = field(default_factory=dict)  # Nhãn nhánh -> id đường OpenDRIVE.

    def __repr__(self) -> str:
        return f"Junction({len(self.primitives)} primitives, stations={self.stations}, legs={self.legs})"

    def __post_init__(self) -> None:
        ids = [p.id for p in self.primitives]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate primitive ids")

    def of(self, leg: str | None = None, klass: str | None = None) -> tuple[MarkPrimitive, ...]:
        return tuple(p for p in self.primitives
                     if (leg is None or p.leg == leg) and (klass is None or p.klass == klass))
