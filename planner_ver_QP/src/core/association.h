#ifndef PP_ASSOCIATION_H
#define PP_ASSOCIATION_H

#include "input.h"
#include "pp_calibration.h"

typedef enum {
    PP_ROLE_REJECTED, PP_ROLE_EGO_LEFT, PP_ROLE_EGO_RIGHT, PP_ROLE_OUTER, PP_ROLE_EDGE
} pp_boundary_role_t;

typedef enum {
    PP_ASSOC_ACCEPTED, PP_ASSOC_ABSENT, PP_ASSOC_CONFIDENCE, PP_ASSOC_JUMP,
    PP_ASSOC_ALIAS, PP_ASSOC_SPLIT
} pp_association_reason_t;

typedef enum { PP_LANE_EVENT_NONE, PP_LANE_EVENT_SPLIT, PP_LANE_EVENT_MERGE } pp_lane_event_t;

typedef struct {
    pp_boundary_t geometry;
    pp_boundary_role_t role;
    pp_association_reason_t reason;
    /* Độ dời pháp tuyến của biên so với tâm làn, dương về trái. */
    bool offset_known;
    double offset;
    double offset_variance;
} pp_associated_line_t;

typedef struct {
    pp_associated_line_t line[PP_BOUNDARIES];
    bool new_frame;
    bool line_changed;
    bool measured_boundary;
    uint64_t stamp_us;
    pp_side_t lane_change;
    double width;
    double near_width;
    double far_width;
    bool width_observed;
    pp_lane_event_t event;
    pp_side_t event_side;
    bool ambiguous;
    double split_x;
    pp_cubic_t common_error;
} pp_association_t;

typedef struct {
    pp_boundary_t accepted;
    pp_boundary_t candidate;
    pp_boundary_t previous;
    double candidate_s;
    double absent_s;
    double offset_age_s;
    bool offset_known;
    double offset;
} pp_association_track_t;

typedef struct {
    pp_association_track_t track[PP_BOUNDARIES];
    pp_cubic_t common_error;
    pp_boundary_t split_anchor[2];
    pp_side_t split_side;
    double width;
    bool seen;
    uint64_t stamp_us;
    bool alias[2];
    pp_association_reason_t reasons[PP_BOUNDARIES];
} pp_association_state_t;

void pp_associate(pp_association_state_t *state, const pp_input_frame_t *in,
                  const pp_calibration_t *cal, double vehicle_width, pp_association_t *out);
bool pp_associated_at(const pp_associated_line_t *line, double x);
double pp_boundary_gap(const pp_boundary_t *left, const pp_boundary_t *right, double x);

#endif
