#include "qp_candidate.h"

#include <math.h>

#include "mlp_features.h"
#include "mlp_infer.h"
#include "output.h"
#include "shift.h"
#include "weights.h"

static void sample_reference(pp_qp_problem_t *pb, const pp_reference_line_t *ref,
                             const pp_old_path_t *old, const pp_speed_profile_t *speed)
{
    pp_ref_walker_t walker;
    pp_ref_point_t point;
    pp_ref_walk_begin(&walker, ref, &point);
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        const size_t i = k + 1U;
        pp_ref_walk_to(&walker, speed->s[i], &point);
        pb->v[k] = speed->v[i];
        pb->ax[k] = speed->a[i];
        pb->kappa[k] = point.kappa;
        pb->dkappa[k] = point.dkappa;
        pp_path_sample_t sample;
        if (pb->from_old && pp_stitch_sample_old(old, (double)i * PP_GRID_STEP_S, &sample)
            && sample.x <= ref->view_end) {
            pp_ref_point_t foot;
            double d;
            pp_ref_project(ref, sample.x, sample.y, &foot, &d);
            if (isfinite(d)) {
                pb->d_old[k] = d;
                pb->has_old[k] = true;
            }
        }
    }
}

static void build_problem(const pp_lcc_cycle_t *cycle, const pp_source_t *source,
                          const pp_lateral_target_t *target, const pp_function_limits_t *limits,
                          pp_qp_problem_t *pb)
{
    const pp_calibration_t *cal = cycle->config->cal;
    const pp_vehicle_config_t *vehicle = &cycle->config->vehicle;
    pp_path_start_t start;
    const bool usable_old = cycle->old->valid && isfinite(cycle->old->shift_s) && cycle->old->shift_s > 0.0;
    pp_start_path(&source->ref, cycle->in, cycle->old, cycle->bias,
                  target->force_start || !usable_old, cal, &start);
    *pb = (pp_qp_problem_t){
        .start = start.initial, .d_target = target->d_target,
        .ay_limit = limits->ay_max * (double)cal->qp_ay_margin,
        .jerk_limit = limits->jerk_max * (double)cal->qp_jerk_share,
        .wheel_curvature_max = tan(fmin((double)vehicle->max_wheel_angle, atan2(1.0, 0.0)))
                               / (double)vehicle->wheelbase,
        .recentering = target->recentering, .follow = source->mode == PP_LCC_MODE_FOLLOW,
        .from_old = !start.from_vehicle
    };

    const double half_space = 0.5 * (source->ref.width - (double)vehicle->vehicle_width);
    const double comfort = fmax(0.0, half_space - (double)cal->qp_corridor_margin);
    const double clearance = fmax(0.0, half_space - (double)cal->free_space_min);
    const double room = (double)cal->qp_target_room;
    const double lo = fmax(-clearance, fmin(-comfort, pb->d_target - room));
    const double hi = fmin(clearance, fmax(comfort, pb->d_target + room));
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        pb->d_min[k] = fmin(lo, hi);
        pb->d_max[k] = fmax(lo, hi);
    }
    sample_reference(pb, &source->ref, cycle->old, &target->speed);
}

static bool same_reference(const pp_qp_history_t *prev, const pp_qp_history_t *next,
                            const pp_association_t *association)
{
    return prev->mode == next->mode && prev->lead_id == next->lead_id
           && association->lane_change == PP_SIDE_NONE;
}

static bool previous_cycle(const pp_qp_history_t *prev, const pp_lcc_cycle_t *cycle,
                           const pp_qp_problem_t *pb)
{
    return prev->valid && pb->from_old && prev->stamp_us == cycle->previous_stamp_us;
}

static bool load_and_shift(pp_qp_history_t *trial, const pp_qp_history_t *accepted, double elapsed)
{
    trial->solution = accepted->solution;
    for (size_t b = 0U; b < PP_QP_BLOCKS; ++b) {
        double *values = &trial->solution.x[b * PP_QP_N];
        if (!sws_shift_hold(values, values, PP_QP_N, PP_GRID_STEP_S, elapsed)) {
            return false;
        }
    }
    return true;
}

static bool finite_seed(const double seed[PP_QP_N])
{
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        if (!isfinite(seed[k])) {
            return false;
        }
    }
    return true;
}

static bool predict_seed(const pp_qp_problem_t *pb, double ood_sigma, double seed[PP_QP_N])
{
    double features[MLP_FEATURES];
    mlp_features(pb, features);
    if (mlp_jerk(&MLP_MODEL, features, seed, ood_sigma) != MLP_OK || !finite_seed(seed)) {
        return false;
    }
    pp_qp_clamp_seed(pb, seed);
    return true;
}

static void prepare_trial(pp_qp_generator_t *state, const pp_lcc_cycle_t *cycle,
                          pp_lcc_mode_t mode, pp_qp_problem_t *pb)
{
    const pp_lead_target_t *lead = cycle->in->usable.lead_target;
    pp_qp_history_t *trial = &state->trial;
    trial->stamp_us = cycle->in->t0_us;
    trial->mode = mode;
    trial->lead_id = pb->follow && lead != NULL ? lead->id : 0U;
    trial->d_target = pb->d_target;
    trial->valid = false;
    const bool continuous = previous_cycle(&state->accepted, cycle, pb)
                            && same_reference(&state->accepted, trial, cycle->association);
    if (continuous) {
        pb->d_target_shift = pb->d_target - state->accepted.d_target;
    }
    if (!continuous || cycle->association->ambiguous || !state->accepted.solution.warm
        || !load_and_shift(trial, &state->accepted, cycle->old->shift_s)) {
        pp_qp_reset(&trial->solution);
    }
}

pp_qp_status_t pp_qp_candidate(pp_qp_generator_t *state, const pp_lcc_cycle_t *cycle,
                                 const pp_source_t *source, const pp_lateral_target_t *target,
                                 const pp_function_limits_t *limits, pp_lcc_path_t *path)
{
    pp_qp_problem_t pb;
    pp_lateral_path_t lateral;
    double seed[PP_QP_N];
    build_problem(cycle, source, target, limits, &pb);
    prepare_trial(state, cycle, source->mode, &pb);
    pp_qp_history_t *trial = &state->trial;
    const pp_calibration_t *cal = cycle->config->cal;
    const bool have_seed = predict_seed(&pb, (double)cal->qp_ood_sigma, seed);
    const pp_qp_request_t request = {
        .problem = &pb, .cal = cal, .seed = have_seed ? seed : NULL
    };
    const pp_qp_status_t status = pp_qp_solve(&trial->solution, &state->scratch, &request, &lateral);
    if (status == PP_QP_NUMERIC_FAILURE || !pp_output_points(&source->ref, &lateral, &target->speed,
            (double)cycle->config->vehicle.wheelbase, path->points, &path->samples)) {
        pp_qp_reset(&trial->solution);
        return PP_QP_NUMERIC_FAILURE;
    }
    trial->valid = true;
    return status;
}

void pp_qp_finish(pp_qp_generator_t *state, bool accept_trial)
{
    if (accept_trial) {
        state->accepted = state->trial;
    } else {
        state->accepted.valid = false;
        pp_qp_reset(&state->accepted.solution);
    }
    state->trial.valid = false;
    pp_qp_reset(&state->trial.solution);
}
