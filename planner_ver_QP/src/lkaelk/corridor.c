#include "corridor.h"

#include <math.h>
#include <string.h>

void pp_corridor_reset(pp_corridor_t *c)
{
    (void)memset(c, 0, sizeof(*c));
}

static double hazard_edge_y(const pp_reference_line_t *ref, double sign, double x)
{
    return pp_cubic_value(&ref->centre, x)
           + (sign * 0.5 * ref->width * hypot(1.0, pp_cubic_slope(&ref->centre, x)));
}

static void adopt(pp_corridor_t *c, const pp_reference_line_t *live)
{
    c->ref = *live;
    c->valid = live->valid;
    c->toward_s = 0.0;
    c->pending = false;
    c->pending_s = 0.0;
}

/* Sửa corridor đã bù ego-motion từ từ theo corridor_tau để nhiễu một frame không làm xe đánh lái. */
static void correct(pp_corridor_t *c, const pp_reference_line_t *live, double alpha)
{
    pp_reference_line_t blended = *live;
    for (uint32_t k = 0U; k < PP_CUBIC_TERMS; k++) {
        blended.centre.c[k] = c->ref.centre.c[k] + (alpha * (live->centre.c[k] - c->ref.centre.c[k]));
    }
    blended.sampled = false;
    blended.width = c->ref.width + (alpha * (live->width - c->ref.width));
    const double toward_s = c->toward_s;
    adopt(c, &blended);
    c->toward_s = toward_s;
}

static bool move_corridor(pp_corridor_t *c, const pp_motion_t *motion, bool started)
{
    if (!c->valid || started || (motion == NULL)) {
        return false;
    }
    pp_cubic_t centre;
    double lo = 0.0;
    double hi = 0.0;
    if (!pp_cubic_move(&c->ref.centre, c->ref.view_start, c->ref.view_end, motion, &centre, &lo, &hi)) {
        return false;
    }
    c->ref.centre = centre;
    c->ref.sampled = false;
    c->ref.view_start = lo;
    c->ref.view_end = hi;
    return true;
}

static void handle_away_shift(pp_corridor_t *c, const pp_reference_line_t *live, pp_side_t side,
                              double front_x, const pp_calibration_t *cal, double dt)
{
    const double sign = (side == PP_SIDE_LEFT) ? 1.0 : -1.0;
    const double x = pp_clamp(front_x, fmax(c->ref.view_start, live->view_start),
                              fmin(c->ref.view_end, live->view_end));
    const double tol = (double)cal->corridor_tol;
    const double away = sign * (hazard_edge_y(live, sign, x) - hazard_edge_y(&c->ref, sign, x));
    const double opposite = fabs(hazard_edge_y(live, -sign, x) - hazard_edge_y(&c->ref, -sign, x));
    const double alpha = fmin(1.0, dt / fmax(dt, (double)cal->corridor_tau));

    c->toward_s = (away < -tol) ? (c->toward_s + dt) : 0.0;
    if (c->toward_s >= (double)cal->corridor_toward) {
        correct(c, live, fmin(1.0, 4.0 * alpha));
        return;
    }
    if (away <= tol) {
        correct(c, live, alpha);
        return;
    }
    /* Mép nguy hiểm báo xa hơn chỉ được chấp nhận sau T_confirm, kể cả khi vị trí dao động
     * trong thời gian đợi. */
    c->pending_s = c->pending ? (c->pending_s + dt) : 0.0;
    c->pending = true;
    if (c->pending_s < (double)cal->T_confirm) {
        return;
    }
    if (opposite > tol) {
        const double held_s = c->pending_s;
        correct(c, live, alpha);
        c->pending = true;
        c->pending_s = held_s;
    } else {
        const double shift = fmin(away, (double)cal->ref_rate * dt);
        c->ref.centre.c[0] += sign * 0.5 * shift;
        c->ref.width += shift;
        c->ref.sampled = false;
    }
}

const pp_reference_line_t *pp_corridor_update(pp_corridor_t *c, const pp_reference_line_t *live,
                                              const pp_motion_t *motion, bool started,
                                              pp_side_t side, double front_x,
                                              const pp_calibration_t *cal, double dt)
{
    if (!move_corridor(c, motion, started)) {
        adopt(c, live);
        return &c->ref;
    }
    /* Khi không có frame làn mới, dịch corridor bằng ego-motion thay vì lấy lại dữ liệu nhớ T2. */
    c->ref.coasting = !live->valid || live->coasting;
    if (!c->ref.coasting) {
        handle_away_shift(c, live, side, front_x, cal, dt);
    }
    if (!c->ref.sampled) {
        pp_ref_sample_cubic(&c->ref);
    }
    return &c->ref;
}
