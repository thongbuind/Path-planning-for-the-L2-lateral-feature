from math import sqrt
from random import Random

import pytest

from interfaces import BasicHeader, LateralLimits, LongitudinalMode
from sim.stand_ins.acc import (A_MIN, AY_RESERVE, AYSMAX, JERK_MAX, PERIOD_US, SIGHT_MIN_MPS, Acc,
                               LongitudinalActuator, sight_distance, sight_speed)


def limits(v_max, distance, flag=False, valid=True, t=0):
    return LateralLimits(BasicHeader(t, 0, valid), v_max, distance, flag)


def run(acc, v, cycles, limits_fn=None):
    t = 0
    for _ in range(cycles):
        t += PERIOD_US
        if limits_fn:
            acc.on_lateral_limits(limits_fn(t), t)
        acc.step(t, v)
    return acc


def seeing(acc, v, views):
    t = 0
    for view in views:
        t += PERIOD_US
        acc.on_lateral_limits(limits(500.0, 0.0, t=t), t)
        plan = acc.step(t, v, view_m=view)
    return plan


@pytest.mark.parametrize("kmh, metres", [(60, 46), (120, 130), (130, 150)])
def test_sight_distance_matches_the_r157_points(kmh, metres):
    assert sight_distance(kmh / 3.6) == pytest.approx(metres, abs=1.0)


def test_sight_speed_inverts_distance_and_has_a_floor():
    assert sight_distance(sight_speed(40.0)) == pytest.approx(40.0)
    assert sight_speed(10.0) == SIGHT_MIN_MPS
    assert sight_speed(80.0) * 3.6 == pytest.approx(89.4, abs=0.5)


def test_short_view_slows_the_car_within_comfort_limits():
    acc = Acc(120 / 3.6)
    plan = seeing(acc, 120 / 3.6, [40.0] * 80)
    assert acc.command == pytest.approx(A_MIN) and acc.mode == LongitudinalMode.CRUISE
    assert plan.points[-1].v < 120 / 3.6 - 5.0


def test_a_single_short_frame_does_not_brake():
    acc = Acc(20.0)
    seeing(acc, 20.0, [80.0] * 20 + [20.0] + [80.0] * 5)
    assert acc.command == pytest.approx(0.0, abs=1e-9)


def test_unknown_view_keeps_the_last_limit():
    acc = Acc(30.0)
    seeing(acc, sight_speed(40.0), [40.0] * 40 + [None] * 80)
    assert acc.command == pytest.approx(0.0, abs=1e-9)


def test_driver_override_ignores_the_sight_limit():
    acc = Acc(30.0, read_limits=False)
    seeing(acc, 30.0, [30.0] * 80)
    assert acc.command == pytest.approx(0.0, abs=1e-9)


def test_cruise_towards_set_speed():
    acc = run(Acc(25.0), 20.0, 80, lambda t: limits(500.0, 0.0))
    assert acc.mode == LongitudinalMode.CRUISE and acc.command > 0.0


def test_curve_ahead_brakes_on_the_envelope():
    # Cua cần 20 m/s cách 60 m. Envelope sau dự phòng chỉ cho phép tốc độ dưới 25 m/s.
    acc = run(Acc(25.0), 25.0, 80, lambda t: limits(20.0, 60.0))
    assert acc.mode == LongitudinalMode.CURVE_LIMIT and acc.command < 0.0
    v_t = 20.0 * sqrt(1 - AY_RESERVE / AYSMAX)
    assert v_t < 20.0


def test_flag_and_lost_limits_mean_no_acceleration():
    assert run(Acc(30.0), 20.0, 80, lambda t: limits(500.0, 0.0, flag=True)).command <= 0.0
    assert run(Acc(30.0), 20.0, 80).command <= 0.0


def test_ignoring_limits_keeps_cruise():
    acc = run(Acc(25.0, read_limits=False), 25.0, 80, lambda t: limits(15.0, 30.0, flag=True))
    assert acc.mode == LongitudinalMode.CRUISE and acc.command == pytest.approx(0.0, abs=1e-9)


def test_jerk_and_deceleration_limits():
    acc = Acc(25.0)
    acc.on_lateral_limits(limits(5.0, 0.0), 0)
    acc.step(PERIOD_US, 25.0)
    assert acc.command == pytest.approx(-JERK_MAX * PERIOD_US * 1e-6)
    run(acc, 25.0, 200, lambda t: limits(5.0, 0.0))
    assert acc.command == pytest.approx(A_MIN)


def test_plan_has_31_points_and_slows_down():
    acc = Acc(25.0)
    acc.on_lateral_limits(limits(15.0, 40.0), 0)
    plan = acc.step(PERIOD_US, 25.0)
    assert len(plan.points) == 31
    assert plan.points[-1].v < plan.points[0].v


def test_actuator_delay_and_lag():
    act = LongitudinalActuator(20.0)
    act.command(0, -2.0)
    for t in range(1_000, 100_000, 1_000):
        act.step(t, 1e-3)
    assert act.accel == 0.0
    for t in range(100_000, 2_100_000, 1_000):
        act.step(t, 1e-3)
    assert act.accel == pytest.approx(-2.0, rel=1e-2) and act.speed < 17.0


from interfaces import FrameId, Header, MAX_OBJECTS, Object, ObjectList  # noqa: E402
from sim.sensors.object_sensor import SIGMA_VX, UNUSED  # noqa: E402
from sim.stand_ins.acc import KEEP_S, STANDSTILL_GAP_M, TIME_GAP_S, LeadSelector  # noqa: E402

WIDTH, WHEELBASE = 1.9, 2.9
FRONT = WHEELBASE / 2 + 4.9 / 2


def objects(t_us, *items):
    objs = [Object(i, x, y, vx, 0.0, 0.0, length, 1.9, 1.0) for i, x, y, vx, length in items]
    return ObjectList(Header(t_us, 0, True, FrameId.BASE_LINK), len(objs),
                      tuple(objs + [UNUSED] * (MAX_OBJECTS - len(objs))))


def test_selector_ignores_adjacent_lane_and_never_moving_objects():
    sel = LeadSelector(WIDTH, WHEELBASE)
    lead = sel.update(0, objects(0, (1, 50.0, 3.5, 20.0, 4.8), (2, 30.0, 0.0, 0.0, 4.8)), None, None, 25.0)
    assert lead is None


def test_selector_takes_nearest_in_corridor_and_cut_in_within_one_second():
    sel = LeadSelector(WIDTH, WHEELBASE)
    lead = sel.update(0, objects(0, (1, 60.0, 0.2, 20.0, 4.8)), None, None, 25.0)
    assert lead.gap == pytest.approx(60.0 - 2.4 - FRONT) and lead.speed == 20.0
    # Xe lệch 2,0 m nhưng tiến vào 1,2 m/s sẽ vào corridor sau 1 s và được chọn vì gần hơn.
    cut = Object(3, 30.0, 2.0, 22.0, -1.2, 0.0, 4.8, 1.9, 1.0)
    msg = ObjectList(Header(0, 0, True, FrameId.BASE_LINK), 2,
                     (Object(1, 60.0, 0.2, 20.0, 0.0, 0.0, 4.8, 1.9, 1.0), cut) + (UNUSED,) * (MAX_OBJECTS - 2))
    sel.update(0, msg, None, None, 25.0)
    lead = sel.update(25_000, msg, None, None, 25.0)
    assert lead.speed == 22.0


def test_selector_coasts_through_missing_objects_and_expires():
    sel = LeadSelector(WIDTH, WHEELBASE)
    lead = sel.update(0, objects(0, (1, 30.0, 0.0, 2.0, 4.8)), None, None, 5.0)
    missing_us = 100_000
    predicted = sel.update(missing_us, objects(missing_us), None, None, 5.0)
    assert predicted.id == sel.target_id == lead.id
    assert predicted.gap == pytest.approx(lead.gap - 0.3)
    later = sel.update(200_000, None, None, None, 4.0)
    assert later.gap == pytest.approx(predicted.gap - 0.2)
    deadline_us = missing_us + round(KEEP_S * 1e6)
    assert sel.update(deadline_us, None, None, None, 4.0) is not None
    assert sel.update(deadline_us + 1, None, None, None, 4.0) is None
    assert sel.target_id is None


@pytest.mark.parametrize("observed", [(0.1, -2.0), (-0.1, 0.0), None])
def test_selector_drops_reversing_or_passed_lead(observed):
    sel = LeadSelector(WIDTH, WHEELBASE)
    contact_x = FRONT + 2.4
    assert sel.update(0, objects(0, (1, contact_x + 0.1, 0.0, 2.0, 4.8)), None, None, 6.0).id == 1
    frame = None
    if observed is not None:
        gap, vx = observed
        frame = objects(50_000, (1, contact_x + gap, 0.0, vx, 4.8))
    assert sel.update(50_000, frame, None, None, 6.0) is None
    assert sel.target_id is None


@pytest.mark.parametrize("sigma_vx", [0.0, SIGMA_VX])
def test_follow_stops_and_resumes_with_velocity_noise_and_missed_frames(sigma_vx):
    acc, act = Acc(16.67), LongitudinalActuator(2.37)
    sel = LeadSelector(WIDTH, WHEELBASE)
    rng = Random(1)
    dt = PERIOD_US * 1e-6
    gap = 11.16
    assert sel.update(0, objects(0, (1, gap + FRONT + 2.4, 0.0, 1.0, 4.8)), None, None, act.speed)
    for i in range(1, 481):
        t = i * PERIOD_US
        v_lead = 0.0 if i <= 320 else min(4.0, (i - 320) * dt)
        frame = objects(t, (1, gap + FRONT + 2.4, 0.0, v_lead + rng.gauss(0.0, sigma_vx), 4.8))
        if i % 40 == 10:
            frame = objects(t)
        elif i % 40 == 11:
            frame = None
        lead = sel.update(t, frame, None, None, act.speed)
        acc.on_lateral_limits(limits(500.0, 0.0, t=t), t)
        plan = acc.step(t, act.speed, lead)
        assert plan.mode == LongitudinalMode.FOLLOW and plan.target_id == sel.target_id == 1
        act.command(t, acc.command)
        for k in range(25):
            v = act.step(t + k * 1000, 1e-3)
            gap += (v_lead - v) * 1e-3
        assert gap > 0.0
        if i == 320:
            assert act.speed < 0.2
            assert gap == pytest.approx(STANDSTILL_GAP_M, abs=0.6)
    assert act.speed > 2.0


def test_follow_settles_on_the_time_gap_behind_a_slower_car():
    acc, act, sel = Acc(30.0, read_limits=False), LongitudinalActuator(25.0), LeadSelector(WIDTH, WHEELBASE)
    lead_x, v_lead, t = 70.0, 20.0, 0
    for _ in range(int(80 / (PERIOD_US * 1e-6))):
        t += PERIOD_US
        lead = sel.update(t, objects(t, (1, lead_x, 0.0, v_lead, 4.8)), None, None, act.speed)
        acc.step(t, act.speed, lead)
        act.command(t, acc.command)
        for k in range(25):
            v = act.step(t + k * 1000, 1e-3)
            lead_x += (v_lead - v) * 1e-3
    gap = lead_x - 2.4 - FRONT
    assert acc.mode == LongitudinalMode.FOLLOW
    assert act.speed == pytest.approx(v_lead, abs=0.1)
    assert gap == pytest.approx(STANDSTILL_GAP_M + TIME_GAP_S * v_lead, abs=1.0)
