#ifndef PP_INSTANCE_H
#define PP_INSTANCE_H

#include "pp_calibration.h"
#include "pp_planner.h"

typedef struct {
    uint32_t magic;
    bool initialized;
    pp_vehicle_config_t vehicle;
    const pp_calibration_t *cal;
} pp_core_state_t;

bool pp_core_vehicle_config_valid(const pp_vehicle_config_t *cfg);
pp_init_result_t pp_core_init(void *state, size_t state_size, size_t needed, uint32_t magic,
                             const pp_vehicle_config_t *vehicle);
pp_core_state_t *pp_core_prepared(void *state, uint32_t magic);
uint8_t pp_core_next_counter(uint8_t *counter);

#endif
