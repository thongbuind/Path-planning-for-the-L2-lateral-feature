#ifndef PP_INTERVENTION_H
#define PP_INTERVENTION_H

#include "corridor.h"
#include "path_control.h"
#include "road.h"
#include "selection.h"

typedef struct {
    pp_boundary_t edge[PP_ROAD_EDGES];
    double width[PP_ROAD_EDGES];
} pp_edge_memory_t;

typedef struct {
    bool valid;
    uint64_t stamp_us;
    double value;
    double rate;
} pp_lateral_velocity_history_t;

typedef struct {
    pp_selection_memory_t selection;
    pp_edge_memory_t edges;
    pp_lateral_velocity_history_t end_velocity;
    pp_corridor_t corridor;
    double blind_s;
} pp_intervention_state_t;

typedef struct {
    pp_selection_t selection;
    bool path_available;
    const pp_reference_line_t *ref;
    pp_intervention_request_t request;
    double tlc;
} pp_intervention_target_t;

void pp_choose_intervention(pp_intervention_state_t *state, const pp_input_frame_t *in,
                             const pp_association_t *a, const pp_road_estimate_t *road,
                             const pp_old_path_t *old, const pp_vehicle_config_t *vehicle,
                             const pp_calibration_t *cal, pp_intervention_target_t *out);
void pp_intervention_failed(pp_intervention_state_t *state, pp_intervention_target_t *target);

#endif
