#include <math.h>
#include <stddef.h>
#include <string.h>

#include "offset.h"

#define PP_BIG_VEHICLE_WIDTH_M (2.3)
#define PP_NO_GAP (1.0e9)

void pp_offset_reset(pp_offset_state_t *st)
{
    if (st != NULL) {
        (void)memset(st, 0, sizeof(*st));
    }
}

static bool counts(const pp_object_t *o, double v, double car_front, double car_rear,
                   const pp_calibration_t *cal)
{
    const double half = 0.5 * (double)o->length;
    const double rear = (double)o->x - half;
    const double front = (double)o->x + half;
    const double closing_ahead = v - (double)o->vx;
    const double closing_behind = (double)o->vx - v;
    bool now = (rear <= car_front) && (front >= car_rear);
    if (!now && (rear > car_front) && (closing_ahead > 0.0)) {
        now = ((rear - car_front) / closing_ahead) <= (double)cal->ttc_offset_start;
    }
    if (!now && (front < car_rear) && (closing_behind > 0.0)) {
        now = ((car_rear - front) / closing_behind) <= (double)cal->ttc_offset_start;
    }
    return now;
}

/* Khi xe lớn hết được tính, giữ khoảng cách cuối trong t_offset_hold để không nhả offset đột ngột. */
static void hold(double *hold_s, double *kept, double *gap, const pp_calibration_t *cal, double dt)
{
    if (*gap < PP_NO_GAP) {
        *hold_s = (double)cal->t_offset_hold;
        *kept = *gap;
    } else if (*hold_s > 0.0) {
        *hold_s -= dt;
        *gap = *kept;
    } else {
    }
}

static bool truck_too_close(double gap, double min_gap)
{
    return gap < PP_NO_GAP && gap < min_gap;
}

/* Dương về trái. Một xe lớn quá gần tạo offset_truck về phía đối diện nếu phía đó không có xe cản
 * (PP-ADR-020). */
static double offset_of(double gap_left, double gap_right, bool other_left, bool other_right,
                        double o_lim, const pp_calibration_t *cal)
{
    const bool big_left = gap_left < PP_NO_GAP;
    const bool big_right = gap_right < PP_NO_GAP;
    const bool close_left = truck_too_close(gap_left, (double)cal->gap_truck_min);
    const bool close_right = truck_too_close(gap_right, (double)cal->gap_truck_min);
    const double fixed = fmin((double)cal->offset_truck, o_lim);
    if (big_left && big_right) {
        const double center = (close_left || close_right) ? 0.5 * (gap_left - gap_right) : 0.0;
        return fmin(o_lim, fmax(-o_lim, center));
    }
    if (close_left) {
        return other_right ? 0.0 : -fixed;
    }
    if (close_right) {
        return other_left ? 0.0 : fixed;
    }
    return 0.0;
}

static bool hold_flag(double *hold_s, bool now, const pp_calibration_t *cal, double dt)
{
    if (now) {
        *hold_s = (double)cal->t_offset_hold;
        return true;
    }
    if (*hold_s > 0.0) {
        *hold_s -= dt;
        return true;
    }
    return false;
}

typedef struct {
    double gap_left;
    double gap_right;
    bool other_left;
    bool other_right;
} pp_adjacent_traffic_t;

static pp_adjacent_traffic_t adjacent_traffic(const pp_object_list_t *objects,
                                              const pp_reference_line_t *ref, double v,
                                              double half_car, double car_front, double car_rear,
                                              const pp_calibration_t *cal)
{
    pp_adjacent_traffic_t traffic = {.gap_left = PP_NO_GAP, .gap_right = PP_NO_GAP};
    const uint8_t n = (objects->num_objects <= PP_MAX_OBJECTS) ? objects->num_objects
                                                               : (uint8_t)PP_MAX_OBJECTS;
    for (uint8_t i = 0U; i < n; i++) {
        const pp_object_t *o = &objects->objects[i];
        if (!counts(o, v, car_front, car_rear, cal)) {
            continue;
        }
        pp_ref_point_t foot;
        double d = 0.0;
        pp_ref_project(ref, (double)o->x, (double)o->y, &foot, &d);
        if (!(fabs(d) > 0.5 * ref->width && fabs(d) < 1.5 * ref->width)) {
            continue;
        }
        const bool left = d > 0.0;
        if ((double)o->width >= PP_BIG_VEHICLE_WIDTH_M) {
            double *gap = left ? &traffic.gap_left : &traffic.gap_right;
            *gap = fmin(*gap, fabs(d) - 0.5 * (double)o->width - half_car);
        } else if (left) {
            traffic.other_left = true;
        } else {
            traffic.other_right = true;
        }
    }
    return traffic;
}

double pp_offset_update(pp_offset_state_t *st, const pp_object_list_t *objects,
                        const pp_reference_line_t *ref, double v, double vehicle_width,
                        double car_front, double car_rear, const pp_calibration_t *cal, double dt)
{
    double target = 0.0;

    if (objects != NULL) {
        pp_adjacent_traffic_t traffic =
            adjacent_traffic(objects, ref, v, 0.5 * vehicle_width, car_front, car_rear, cal);
        hold(&st->hold_left_s, &st->gap_left, &traffic.gap_left, cal, dt);
        hold(&st->hold_right_s, &st->gap_right, &traffic.gap_right, cal, dt);
        traffic.other_left = hold_flag(&st->other_left_s, traffic.other_left, cal, dt);
        traffic.other_right = hold_flag(&st->other_right_s, traffic.other_right, cal, dt);
        const double free_space = 0.5 * (ref->width - vehicle_width);
        const double o_lim = fmax(0.0, fmin((double)cal->offset_max,
                                            free_space - (double)cal->dlc_offset_min));
        target = offset_of(traffic.gap_left, traffic.gap_right, traffic.other_left,
                           traffic.other_right, o_lim, cal);
    } else {
        st->hold_left_s = 0.0;
        st->hold_right_s = 0.0;
        st->other_left_s = 0.0;
        st->other_right_s = 0.0;
    }
    const double step = (double)cal->ref_rate * dt;
    st->offset += fmin(step, fmax(-step, target - st->offset));
    return st->offset;
}
