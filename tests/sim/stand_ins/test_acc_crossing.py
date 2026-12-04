"""LeadSelector: xe cắt ngang (giao lộ) không thành mục tiêu mới; mục tiêu cũ giữ luật giữ và bỏ cũ."""

from interfaces import MAX_OBJECTS, FrameId, Header, Object, ObjectList
from sim.sensors.object_sensor import UNUSED
from sim.stand_ins.acc import KEEP_S, LeadSelector

WIDTH, WHEELBASE = 1.9, 2.9
V_EGO = 10.0
PERIOD = 50_000


def frame(t_us, *objs):
    return ObjectList(Header(t_us, 0, True, FrameId.BASE_LINK), len(objs),
                      tuple(objs + (UNUSED,) * (MAX_OBJECTS - len(objs))))


def obj(i, x, y, vx, vy):
    return Object(i, x, y, vx, vy, 0.0, 4.8, 1.9, 1.0)


def test_crossing_car_is_never_selected_even_if_it_stops():
    sel = LeadSelector(WIDTH, WHEELBASE)
    # Nhiễu cho vx dương nhỏ khi xe cắt ngang, sau đó xe dừng giữa giao lộ.
    t = 0
    for vx in (0.6, 0.3, -0.2, 0.4, 0.1, 0.5):
        assert sel.update(t, frame(t, obj(7, 30.0, 0.1, vx, 9.0)), None, None, V_EGO) is None
        t += PERIOD
    assert sel.target_id is None
    # Xe cắt ngang từ phía kia, vx nhiễu dương lớn nhất trong dải nhiễu (0,9) vẫn nhỏ hơn |vy|.
    assert sel.update(t, frame(t, obj(8, 25.0, 0.0, 0.9, -8.0)), None, None, V_EGO) is None
    t += PERIOD
    assert sel.update(t, frame(t, obj(7, 30.0, 0.1, 0.0, 0.0), obj(8, 25.0, 0.0, 0.3, 0.0)),
                      None, None, V_EGO) is None


def test_nearly_stopped_lead_with_lateral_noise_stays_selected():
    sel = LeadSelector(WIDTH, WHEELBASE)
    # Xe dẫn chạy 5 m/s rồi gần dừng (0,6 m/s); vy nhiễu 0,3 m/s, dưới MOVING_MPS nên không phải cắt ngang.
    t = 0
    assert sel.update(t, frame(t, obj(1, 30.0, 0.0, 5.0, 0.0)), None, None, V_EGO) is not None
    for vx, vy in ((1.5, 0.3), (0.8, -0.3), (0.6, 0.3), (0.5, -0.2)):
        t += PERIOD
        lead = sel.update(t, frame(t, obj(1, 30.0, 0.0, vx, vy)), None, None, V_EGO)
        assert lead is not None and lead.speed == vx and sel.target_id == 1


def test_turning_lead_is_kept_until_it_leaves_the_corridor_under_existing_rules():
    sel = LeadSelector(WIDTH, WHEELBASE)
    t = 0
    assert sel.update(t, frame(t, obj(1, 30.0, 0.0, 8.0, 0.0)), None, None, V_EGO).speed == 8.0
    # Xe dẫn rẽ trái: vx giảm, vy tăng tới lớn hơn vx. Vẫn là mục tiêu vì đã được chọn trước.
    for k, (vx, vy, y) in enumerate(((7.0, 2.0, 0.1), (5.0, 5.0, 0.4), (3.0, 7.0, 0.8))):
        t += PERIOD
        lead = sel.update(t, frame(t, obj(1, 30.0, y, vx, vy)), None, None, V_EGO)
        assert lead is not None and sel.target_id == 1, k
    # Ra hẳn khỏi hành lang: bị bỏ sau KEEP_S (luật cũ), không bị bỏ ngay.
    t += PERIOD
    assert sel.update(t, frame(t, obj(1, 30.0, 4.0, 2.0, 7.0)), None, None, V_EGO) is not None
    t += int(KEEP_S * 1e6) + PERIOD
    assert sel.update(t, frame(t, obj(1, 30.0, 6.0, 1.5, 7.0)), None, None, V_EGO) is None
    assert sel.target_id is None


def test_normal_cut_in_is_still_selected():
    sel = LeadSelector(WIDTH, WHEELBASE)
    t = 0
    far = obj(1, 60.0, 0.2, 20.0, 0.0)
    cut = obj(3, 30.0, 2.0, 22.0, -1.2)  # vy 1,2 m/s nhưng vx lớn hơn: không phải cắt ngang.
    sel.update(t, frame(t, far, cut), None, None, 25.0)
    t += 25_000
    assert sel.update(t, frame(t, far, cut), None, None, 25.0).speed == 22.0


def test_right_turner_merging_ahead_becomes_a_target_once_it_points_forward():
    sel = LeadSelector(WIDTH, WHEELBASE)
    t = 0
    # Xe rẽ phải từ đường nhánh: đầu tiên cắt ngang (vy lớn), rồi hướng về phía trước.
    for vx, vy in ((0.5, 6.0), (2.0, 5.0), (3.5, 4.0)):
        assert sel.update(t, frame(t, obj(5, 28.0, 0.0, vx, vy)), None, None, V_EGO) is None
        t += PERIOD
    lead = sel.update(t, frame(t, obj(5, 28.0, 0.0, 6.0, 3.0)), None, None, V_EGO)
    assert lead is not None and lead.speed == 6.0 and sel.target_id == 5
