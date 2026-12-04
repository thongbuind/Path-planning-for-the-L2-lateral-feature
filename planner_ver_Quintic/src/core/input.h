#ifndef PP_INPUT_H
#define PP_INPUT_H

#include "input_check.h"
#include "latency.h"
#include "pp_planner.h"

#define PP_US_PER_S (1.0e6)
enum { PP_FUNCTION_LCC, PP_FUNCTION_LKA, PP_FUNCTION_ELK };

typedef struct {
    pp_counter_check_t lane_model_check;
    pp_counter_check_t object_list_check;
    pp_counter_check_t lead_target_check;
    pp_counter_check_t vehicle_state_check;
    pp_counter_check_t function_requests_check;
    pp_counter_check_t longitudinal_plan_check;
    pp_received_lane_model_t lane_model;
    pp_received_object_list_t object_list;
    pp_received_lead_target_t lead_target;
    pp_received_vehicle_state_estimate_t vehicle_state;
    pp_received_function_requests_t function_requests;
    pp_received_longitudinal_plan_t longitudinal_plan;
} pp_held_inputs_t;

typedef struct {
    pp_held_inputs_t held;
    bool requests_clock_set;
    uint64_t last_requests_us;
    bool has_prev_t0;
    uint64_t prev_t0_us;
} pp_input_state_t;

typedef struct {
    uint64_t t0_us;
    const pp_received_lane_model_t *lane_model;
    const pp_received_object_list_t *object_list;
    const pp_received_lead_target_t *lead_target;
    const pp_received_imu_signals_t *imu;
    const pp_received_steering_signals_t *steering;
    const pp_received_speed_signals_t *speed;
    const pp_received_vehicle_state_estimate_t *vehicle_state;
    const pp_received_function_requests_t *function_requests;
    const pp_received_longitudinal_plan_t *longitudinal_plan;
    double yaw_bias;
    bool allow_standstill;
} pp_common_inputs_t;

typedef struct {
    const pp_lane_model_t *lane_model;
    const pp_object_list_t *object_list;
    const pp_lead_target_t *lead_target;
    const pp_speed_signals_t *speed;
    const pp_imu_signals_t *imu;
    const pp_steering_signals_t *steering;
    const pp_vehicle_state_estimate_t *vehicle_state;
    const pp_function_requests_t *function_requests;
    uint64_t requests_rx_us;
    bool requests_timed_out;
    const pp_longitudinal_plan_t *longitudinal_plan;
} pp_usable_inputs_t;

typedef struct {
    uint64_t t0_us;
    pp_usable_inputs_t usable;
    pp_lane_at_t0_t lane;
    bool lane_ok;
    double reported_view_end;
    bool forward;  /* Forward operation, including standstill if enabled. */
    bool standstill;
    bool chassis_valid;
    bool moved;
    pp_motion_t since_last;
    bool lead_moved;
    pp_motion_t lead_motion;
    double dt;
    double v;
    double v_y;
    double yaw_rate;
} pp_input_frame_t;

void pp_input_step(pp_input_state_t *state, const pp_common_inputs_t *common,
                   pp_ego_motion_fn ego_motion, void *context, pp_input_frame_t *out);

#endif
