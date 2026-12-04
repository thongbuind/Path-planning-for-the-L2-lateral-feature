#ifndef PP_REF_GEOMETRY_H
#define PP_REF_GEOMETRY_H

#include <stdbool.h>
#include <stdint.h>

#include "pp_math.h"

#define PP_LANE_WIDTH_MIN_M (2.5)
#define PP_LANE_WIDTH_MAX_M (5.5)

/* Node origin ở chân đường vuông góc từ base_link, ứng với s = 0. x phải tăng theo s. */
#define PP_REF_STEP_M (2.0)
#define PP_REF_BACK_M (80.0)
#define PP_REF_NODES (120U)

typedef struct {
    uint32_t n;
    uint32_t origin;
    double s[PP_REF_NODES];
    double x[PP_REF_NODES];
    double y[PP_REF_NODES];
    double theta[PP_REF_NODES];
    double kappa[PP_REF_NODES];
    double dkappa[PP_REF_NODES];
} pp_ref_nodes_t;

typedef struct {
    bool valid;
    /* centre là hình học khi sampled=false; khi sampled=true chỉ là nguồn sinh node. Đọc bằng
     * pp_ref_walk_* hoặc pp_ref_project. */
    pp_cubic_t centre;
    bool sampled;
    pp_ref_nodes_t nodes;
    double width;
    double view_start;
    double view_end;
    bool inferred;
    bool coasting;
} pp_reference_line_t;

/* Sinh node từ centre và phạm vi quan sát. Khi centre đổi, cần sinh lại để node khớp cubic. */
void pp_ref_sample_cubic(pp_reference_line_t *ref);

typedef struct {
    double x;
    double y;
    double theta;
    double kappa;
    double dkappa;
} pp_ref_point_t;

/* s = 0 tại hình chiếu gốc base_link. Sau tầm nhìn, nối cung theo hướng và độ cong cuối. */
typedef struct {
    const pp_reference_line_t *ref;
    double s;
    double x;
    double x_end;
    bool on_arc;
    pp_ref_point_t arc_start;
    double s_arc_start;
} pp_ref_walker_t;

void pp_ref_walk_begin(pp_ref_walker_t *walker, const pp_reference_line_t *ref,
                       pp_ref_point_t *start);
/* Walker giữ trạng thái theo s, nên các lần gọi phải đi theo thứ tự s không giảm. */
void pp_ref_walk_to(pp_ref_walker_t *walker, double s, pp_ref_point_t *point);

/* Chiếu điểm base_link và trả lệch ngang d, dương về trái. Bản sampled chiếu lên cung nối sau node
 * cuối. */
void pp_ref_project(const pp_reference_line_t *ref, double px, double py,
                    pp_ref_point_t *foot, double *d);

#endif
