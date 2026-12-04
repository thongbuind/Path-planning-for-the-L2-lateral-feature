#ifndef PP_CORRIDOR_H
#define PP_CORRIDOR_H

#include "association.h"
#include "ref_geometry.h"

/* Corridor được chốt khi bắt đầu can thiệp và cập nhật theo ego-motion cùng biên nguy hiểm
 * (PP-ADR-019). */
typedef struct {
    bool valid;
    pp_reference_line_t ref;
    bool pending;
    double pending_s;
    double toward_s;
} pp_corridor_t;

void pp_corridor_reset(pp_corridor_t *c);
const pp_reference_line_t *pp_corridor_begin(pp_corridor_t *c, const pp_reference_line_t *live);

/* motion là ego-motion từ chu kỳ trước. NULL khi không xác định được. */
const pp_reference_line_t *pp_corridor_update(pp_corridor_t *c, const pp_reference_line_t *live,
                                              const pp_motion_t *motion,
                                              pp_side_t side, double front_x, bool opposite_observed,
                                              const pp_calibration_t *cal, double dt);

#endif
