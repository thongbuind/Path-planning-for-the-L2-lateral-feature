"""Cửa sổ bản đồ cho khối nhập làn. Định vị SIL lý tưởng, tầm phủ và độ trễ hữu hạn."""

from dataclasses import dataclass

import numpy as np

from sim.world.road import Road, lane_boundaries

MAP_SAMPLE_M = 1.0


@dataclass(frozen=True)
class LaneBounds:
    right: np.ndarray
    left: np.ndarray
    cross_right: np.ndarray
    cross_left: np.ndarray
    forward: np.ndarray

    @property
    def centre(self):
        return (self.right + self.left) / 2


@dataclass(frozen=True)
class LaneTopology:
    stamp_us: int
    stations: np.ndarray
    poses: np.ndarray
    lanes: dict[int, LaneBounds]

    def adjacent(self, lane_id: int):
        right, left = lane_boundaries(lane_id)
        neighbours = []
        for other in self.lanes.keys() - {lane_id}:
            neighbour_right, neighbour_left = lane_boundaries(other)
            if neighbour_left == right:
                neighbours.append((other, -1))
            if neighbour_right == left:
                neighbours.append((other, 1))
        return sorted(neighbours)


class LaneTopologySensor:
    def __init__(self, road: Road, preview_m: float, rear_extent_m: float):
        self.preview_m = preview_m
        self.rear_extent_m = rear_extent_m
        geometry = road.layout.geometry
        if geometry is None:
            raise ValueError("lane topology needs a road with explicit driving lanes")
        self.stations = np.unique(np.r_[np.arange(0, road.length, MAP_SAMPLE_M), road.length,
                                       [section.start_m for section in geometry.sections]])
        self.poses = np.array([road.pose_at(s) for s in self.stations])
        sections = [geometry.section_at(s) for s in self.stations]
        self.lanes = {}
        for lane_id in sorted({lane.id for section in sections for lane in section.lanes if lane.driving}):
            values = []
            for s, section in zip(self.stations, sections, strict=True):
                right, left = section.bounds(lane_id, s)
                lane = next((lane for lane in section.lanes if lane.id == lane_id and lane.driving), None)
                if lane is None:
                    right = left = right if lane_id > 0 else left
                r_id, l_id = lane_boundaries(lane_id)
                r, l = section.paint(r_id), section.paint(l_id)
                values.append((right, left, r is not None and r.crossable_from_left,
                               l is not None and l.crossable_from_right, lane is not None and lane.forward))
            right, left, cross_right, cross_left, forward = np.array(values).T
            self.lanes[lane_id] = LaneBounds(right, left, cross_right.astype(bool), cross_left.astype(bool), forward.astype(bool))

    def capture(self, now_us: int, station: float) -> LaneTopology:
        low = np.searchsorted(self.stations, station - self.rear_extent_m, side="right") - 1
        high = np.searchsorted(self.stations, station + self.preview_m, side="right")
        section = slice(max(0, low), high)
        lanes = {i: LaneBounds(lane.right[section], lane.left[section], lane.cross_right[section],
                               lane.cross_left[section], lane.forward[section]) for i, lane in self.lanes.items()}
        return LaneTopology(now_us, self.stations[section], self.poses[section], lanes)
