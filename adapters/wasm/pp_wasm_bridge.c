/* Standalone WebAssembly bridge for pp_lcc and pp_lkaelk (interfaces/c/pp_planner.h). */

#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#else
#define EMSCRIPTEN_KEEPALIVE
#define EM_JS(ret, name, params, body) static ret name params
#endif

#include "pp_planner.h"

void *pp_wasm_alloc(size_t size);
void pp_wasm_free(void *ptr);
void pp_wasm_sizes(uint32_t out[7]);
size_t pp_wasm_lcc_state_size(void);
uint8_t pp_wasm_lcc_init(void *state, size_t state_size, const pp_vehicle_config_t *cfg);
void pp_wasm_lcc_step(void *state, const pp_lcc_inputs_t *in, uint32_t ctx, pp_lcc_outputs_t *out);
const char *pp_wasm_lcc_version(void);
size_t pp_wasm_lkaelk_state_size(void);
uint8_t pp_wasm_lkaelk_init(void *state, size_t state_size, const pp_vehicle_config_t *cfg);
void pp_wasm_lkaelk_step(void *state, const pp_lka_elk_inputs_t *in, uint32_t ctx, pp_lka_elk_outputs_t *out);
const char *pp_wasm_lkaelk_version(void);

#ifdef __EMSCRIPTEN__
EM_JS(void, pp_wasm_ego_motion_cb, (uint32_t ctx, const void *req, void *resp), {
    if (typeof Module.onEgoMotion !== "function") {
        throw new Error("Module.onEgoMotion is not set");
    }
    Module.onEgoMotion(ctx, req, resp);
})
#else
static void pp_wasm_ego_motion_cb(uint32_t ctx, const void *req, void *resp) {
    (void)ctx;
    (void)req;
    ((pp_ego_motion_response_t *)resp)->valid = false;
}
#endif

static void ego_motion_trampoline(void *context, const pp_ego_motion_request_t *request,
                                  pp_ego_motion_response_t *response) {
    pp_wasm_ego_motion_cb((uint32_t)(uintptr_t)context, request, response);
}

EMSCRIPTEN_KEEPALIVE
void *pp_wasm_alloc(size_t size) {
    size_t align = PP_STATE_ALIGNMENT;
    size_t padded = size == 0U ? align : ((size + align - 1U) & ~(align - 1U));
    return aligned_alloc(align, padded);
}

EMSCRIPTEN_KEEPALIVE
void pp_wasm_free(void *ptr) {
    free(ptr);
}

EMSCRIPTEN_KEEPALIVE
void pp_wasm_sizes(uint32_t out[7]) {
    out[0] = (uint32_t)sizeof(pp_vehicle_config_t);
    out[1] = (uint32_t)sizeof(pp_lcc_inputs_t);
    out[2] = (uint32_t)sizeof(pp_lcc_outputs_t);
    out[3] = (uint32_t)sizeof(pp_lka_elk_inputs_t);
    out[4] = (uint32_t)sizeof(pp_lka_elk_outputs_t);
    out[5] = (uint32_t)sizeof(pp_ego_motion_request_t);
    out[6] = (uint32_t)sizeof(pp_ego_motion_response_t);
}

EMSCRIPTEN_KEEPALIVE
size_t pp_wasm_lcc_state_size(void) {
    return pp_lcc_state_size();
}

EMSCRIPTEN_KEEPALIVE
uint8_t pp_wasm_lcc_init(void *state, size_t state_size, const pp_vehicle_config_t *cfg) {
    return (uint8_t)pp_lcc_init(state, state_size, cfg);
}

EMSCRIPTEN_KEEPALIVE
void pp_wasm_lcc_step(void *state, const pp_lcc_inputs_t *in, uint32_t ctx, pp_lcc_outputs_t *out) {
    pp_lcc_step(state, in, ego_motion_trampoline, (void *)(uintptr_t)ctx, out);
}

EMSCRIPTEN_KEEPALIVE
const char *pp_wasm_lcc_version(void) {
    return pp_lcc_version();
}

EMSCRIPTEN_KEEPALIVE
size_t pp_wasm_lkaelk_state_size(void) {
    return pp_lkaelk_state_size();
}

EMSCRIPTEN_KEEPALIVE
uint8_t pp_wasm_lkaelk_init(void *state, size_t state_size, const pp_vehicle_config_t *cfg) {
    return (uint8_t)pp_lkaelk_init(state, state_size, cfg);
}

EMSCRIPTEN_KEEPALIVE
void pp_wasm_lkaelk_step(void *state, const pp_lka_elk_inputs_t *in, uint32_t ctx, pp_lka_elk_outputs_t *out) {
    pp_lkaelk_step(state, in, ego_motion_trampoline, (void *)(uintptr_t)ctx, out);
}

EMSCRIPTEN_KEEPALIVE
const char *pp_wasm_lkaelk_version(void) {
    return pp_lkaelk_version();
}
