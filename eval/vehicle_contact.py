"""Va chạm từ hình học thân xe và ground truth của simulator."""

from math import cos, hypot, sin
from typing import TYPE_CHECKING

from sim.world.traffic import Traffic

if TYPE_CHECKING:
    from sim.harness import RunLog

BODY_OVERHANG_M = 1.0
VEHICLE_CONTACT_ID = "SIM-VEHICLE-CONTACT"
_GEOMETRY_EPS_M = 1e-9


def first_vehicle_contact(log: "RunLog") -> float | None:
    """Trả thời điểm mẫu ground truth đầu tiên có hai thân xe chạm nhau."""
    if log.scenario.loop != "closed" or not log.scenario.traffic:
        return None
    traffic = Traffic(log.road, log.scenario.traffic)
    half_width = log.vehicle_width / 2
    half_length = log.wheelbase / 2 + BODY_OVERHANG_M
    ego_radius = hypot(half_length, half_width)
    for stamp, (x, y, yaw) in zip(log.t_us, log.rear):
        time_s = stamp / 1_000_000
        c, s = cos(yaw), sin(yaw)
        cx, cy = x + log.wheelbase / 2 * c, y + log.wheelbase / 2 * s
        for obj in traffic.at(time_s):
            dx, dy = obj.x - cx, obj.y - cy
            obj_length, obj_width = obj.length / 2, obj.width / 2
            if hypot(dx, dy) > ego_radius + hypot(obj_length, obj_width) + _GEOMETRY_EPS_M:
                continue
            tc, ts = cos(obj.heading), sin(obj.heading)
            # Nếu không có trục phân cách, hai hình chữ nhật chạm hoặc chồng lên nhau.
            if all(abs(ax * dx + ay * dy) <=
                   half_length * abs(ax * c + ay * s) + half_width * abs(ay * c - ax * s)
                   + obj_length * abs(ax * tc + ay * ts) + obj_width * abs(ay * tc - ax * ts) + _GEOMETRY_EPS_M
                   for ax, ay in ((c, s), (-s, c), (tc, ts), (-ts, tc))):
                return time_s
    return None
