#ifndef PP_ROAD_H
#define PP_ROAD_H

#include "association.h"
#include "ref_geometry.h"

#define PP_ROAD_CELL_M (4.0)
#define PP_ROAD_CELLS (34U)
#define PP_ROAD_PAST (21U)
enum { PP_ROAD_E, PP_ROAD_THETA, PP_ROAD_BIAS, PP_ROAD_KAPPA };
#define PP_ROAD_N (PP_ROAD_CELLS + 3U)

typedef struct {
    bool valid;
    double x[PP_ROAD_N];
    double p[PP_ROAD_N][PP_ROAD_N];
    double phase;
    double past[PP_ROAD_PAST];
    double seen_s;
    double width;
    double blind_s;
    double conflict_s;
    double hold_s;
    double parallel_s;
    double nis[2];
    double absent_s[2];
    bool suspect[2];
    bool settled;
    bool flaring[2];
    double flare_sum[2];
    double flare_weight[2];
    double flaring_s[2];
    double measurement_dt;
    double nis_mean;
    bool frame_seen;
    bool frame_corrected;
    bool hold_jump;
    bool expired;
    bool inferred;
    uint64_t stamp_us;
} pp_road_t;

typedef struct {
    pp_reference_line_t ref;
    bool initialized;
    bool predicted;
    bool has_associated_lane;
    double blind_s;
    double nis_mean;
    double bias;
    double curvature_variance[PP_REF_NODES];
} pp_road_estimate_t;

void pp_road_step(pp_road_t *road, const pp_input_frame_t *in, const pp_association_t *association,
                  const pp_calibration_t *cal, pp_road_estimate_t *out);

#endif
