#include "instance.h"

#include <math.h>
#include <string.h>

static bool positive_finite(float value)
{
    return isfinite(value) && (value > 0.0F);
}

static bool valid_vehicle_geometry(const pp_vehicle_config_t *cfg)
{
    return positive_finite(cfg->wheelbase)
        && positive_finite(cfg->vehicle_width)
        && (cfg->vehicle_width <= PP_MAX_VEHICLE_WIDTH_M)
        && isfinite(cfg->rear_axle_to_cg)
        && (cfg->rear_axle_to_cg >= 0.0F)
        && (cfg->rear_axle_to_cg <= cfg->wheelbase);
}

bool pp_core_vehicle_config_valid(const pp_vehicle_config_t *cfg)
{
    return valid_vehicle_geometry(cfg)
        && positive_finite(cfg->steering_ratio)
        && positive_finite(cfg->max_wheel_angle)
        && positive_finite(cfg->max_steering_wheel_rate)
        && isfinite(cfg->actuator_delay)
        && (cfg->actuator_delay >= 0.0F);
}

pp_init_result_t pp_core_init(void *state, size_t state_size, size_t needed, uint32_t magic,
                              const pp_vehicle_config_t *vehicle_config)
{
    pp_init_result_t result = PP_INIT_RESULT_OK;
    if ((state == NULL) || (state_size < needed)
        || (((uintptr_t)state % PP_STATE_ALIGNMENT) != 0U)) {
        result = PP_INIT_RESULT_BAD_ARGUMENT;
    } else {
        (void)memset(state, 0, needed);
        pp_core_state_t *core = (pp_core_state_t *)state;
        core->magic = magic;
        core->cal = &pp_calibration;

        if ((vehicle_config == NULL) || !pp_core_vehicle_config_valid(vehicle_config)) {
            result = PP_INIT_RESULT_BAD_VEHICLE_CONFIG;
        } else if (!pp_calibration_check(core->cal)) {
            result = PP_INIT_RESULT_BAD_CALIBRATION;
        } else {
            core->vehicle = *vehicle_config;
            core->initialized = true;
        }
    }
    return result;
}

pp_core_state_t *pp_core_prepared(void *state, uint32_t magic)
{
    pp_core_state_t *result = NULL;
    if ((state != NULL) && (((uintptr_t)state % PP_STATE_ALIGNMENT) == 0U)) {
        pp_core_state_t *core = (pp_core_state_t *)state;
        if (core->magic == magic) {
            result = core;
        }
    }
    return result;
}

uint8_t pp_core_next_counter(uint8_t *counter)
{
    const uint8_t value = *counter;
    *counter = (uint8_t)((value + 1U) % PP_COUNTER_MODULO);
    return value;
}

