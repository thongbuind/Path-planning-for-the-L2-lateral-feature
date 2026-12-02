/* Bộ ước lượng đường (PP-TS-036 V6, theo PP-TS-005 V3 và PP-TS-028 V3). Lệch ngang, hướng, bias yaw
 * rate và độ cong theo s nằm trong một trạng thái với hiệp phương sai chung. Ego-motion chỉ dùng để
 * dự báo, không phải phép đo độ cong của đường. */
#ifndef PP_ROAD_ESTIMATOR_H
#define PP_ROAD_ESTIMATOR_H

#include <stdbool.h>
#include <stdint.h>

#include "latency.h"
#include "pp_calibration.h"
#include "reference_line.h"

#define PP_ROAD_CELL_M (4.0)
#define PP_ROAD_CELLS (34U)  /* Phủ tầm nhìn 126 m (PP-SWR-017) với mọi pha của lưới. */
#define PP_ROAD_PAST (21U)   /* Độ cong đã đi qua, phủ PP_REF_BACK_M. */

/* PP-TS-037: cách chọn vạch, bỏ khi study được quyết định. */
#define PP_ROAD_SELECT_CURRENT (0)
#define PP_ROAD_SELECT_HYPOTHESIS (1)  /* V1: ba giả thuyết, chọn theo độ hợp lý cộng dồn. */
#define PP_ROAD_SELECT_FLAG (2)        /* V2: chỉ theo line_ok và cờ loe của T2. */
#ifndef PP_ROAD_SELECT_MODE
#define PP_ROAD_SELECT_MODE PP_ROAD_SELECT_CURRENT
#endif

enum { PP_ROAD_E = 0, PP_ROAD_THETA = 1, PP_ROAD_BIAS = 2, PP_ROAD_KAPPA = 3 };
#define PP_ROAD_N (PP_ROAD_CELLS + 3U)

typedef struct {
    bool valid;
    double x[PP_ROAD_N];             /* e [m], hướng [rad], bias [rad/s], độ cong từng ô [1/m]. */
    double p[PP_ROAD_N][PP_ROAD_N];
    double phase;                    /* Ô 0 nằm ở s = -phase. */
    double past[PP_ROAD_PAST];       /* past[0] là ô liền sau ô 0. */
    double seen_s;                   /* Đoạn đường xa nhất đã có phép đo. */
    double width;
    double frame_s;                  /* Thời gian từ lần cập nhật trước. */
    double blind_s;                  /* Thời gian có frame mà không phép đo nào được nhận. */
    double conflict_s;               /* Thời gian phép đo được chọn liên tục vượt ngưỡng. */
    /* Chọn vạch khi khe giữa hai vạch mở ra. */
    bool suspect[2];
    bool settled;
    double hold_s;
    double nis[2];
    double parallel_s;
    double flaring_s[2];
    double absent_s[2];
} pp_road_t;

typedef struct {
    const pp_boundary_t *side[2];  /* Vạch trái, phải đã qua kiểm tra của T2; NULL khi không dùng. */
    bool flaring[2];               /* Cờ loe của T2: bỏ vạch này khi còn vạch kia. */
    const pp_boundary_t *centre;   /* Tâm suy từ biên ngoài; NULL khi có vạch làn mình. */
    double width;                  /* Bề rộng làn trong bộ nhớ của T2. */
} pp_road_frame_t;

/* Xóa hết, kể cả bias. */
void pp_road_reset(pp_road_t *road);

/* Bắt đầu quanh tâm làn của T2, giữ bias đã học. Frame đó vẫn phải qua pp_road_update mới là phép đo. */
void pp_road_start(pp_road_t *road, const pp_reference_line_t *ref);

/* T2 và đường dự báo có đồng ý về vị trí tâm làn tại xe không. */
bool pp_road_agrees(const pp_road_t *road, const pp_reference_line_t *ref, const pp_calibration_t *cal);

/* Xe sang làn bên: dời tâm làn một bề rộng và giữ hình dạng đường. Trả false và không đổi gì khi vị
 * trí dự báo cho thấy xe chưa ở làn đó, ví dụ lane model gán nhầm tên vạch. */
bool pp_road_change_lane(pp_road_t *road, bool leftward, const pp_calibration_t *cal);

/* motion là ego-motion của dt giây vừa qua, trong base_link cũ. */
void pp_road_predict(pp_road_t *road, const pp_motion_t *motion, double dt,
                     const pp_calibration_t *cal);

/* Ghi road_diff cho vạch b. Hai cubic khớp trên hai đoạn khác nhau vẫn khác nhau khi đường không phải
 * cubic, nên chỉ so được sau khi chiếu. Không chiếu được thì coi như không lệch. */
void pp_road_compare(const pp_road_t *road, pp_boundary_t *b);

/* Gọi một lần cho mỗi frame camera. */
void pp_road_update(pp_road_t *road, const pp_road_frame_t *frame, const pp_calibration_t *cal);

/* Ghi node và cubic khớp node vào ref, không vượt đoạn đã quan sát. Cờ và bề rộng giữ nguyên. */
void pp_road_write(const pp_road_t *road, pp_reference_line_t *ref);

/* PP-TS-037 V2: như pp_road_update nhưng không tự chọn vạch. Khi thấy cả hai vạch và T2 gắn cờ loe
 * đúng một vạch thì bỏ vạch đó; còn lại dùng mọi vạch được đưa vào. */
void pp_road_update_flag(pp_road_t *road, const pp_road_frame_t *frame, const pp_calibration_t *cal);

/* PP-TS-037 V1: ba giả thuyết về vạch nào thuộc làn, mỗi giả thuyết là một trạng thái đầy đủ. Đường
 * đưa ra (out) luôn là bản chép của giả thuyết thắng. */
#define PP_ROAD_HYPS (3U)
enum { PP_ROAD_H2 = 0, PP_ROAD_HL = 1, PP_ROAD_HR = 2 };

typedef struct {
    pp_road_t hyp[PP_ROAD_HYPS];   /* Cả hai vạch, chỉ vạch trái, chỉ vạch phải. */
    double score[PP_ROAD_HYPS];    /* Log độ hợp lý cộng dồn có quên, trừ đi của giả thuyết thắng. */
    uint32_t best;
    double speed;                  /* [m/s] Từ ego-motion của lần dự báo gần nhất. */
} pp_road_hyps_t;

void pp_road_hyps_reset(pp_road_hyps_t *hyps);

/* Mọi giả thuyết lấy trạng thái của road; cả hai vạch là giả thuyết thắng. Gọi sau pp_road_start và sau
 * khi pp_road_change_lane đổi làn. */
void pp_road_hyps_seed(pp_road_hyps_t *hyps, const pp_road_t *road, const pp_calibration_t *cal);

/* Như pp_road_predict cho cả ba. out không hợp lệ thì cả ba không hợp lệ. */
void pp_road_hyps_predict(pp_road_hyps_t *hyps, pp_road_t *out, const pp_motion_t *motion, double dt,
                          const pp_calibration_t *cal);

/* Như pp_road_update: so độ hợp lý khi thấy cả hai vạch, cập nhật mỗi giả thuyết bằng vạch nó tin, rồi
 * chọn giả thuyết thắng. */
void pp_road_hyps_update(pp_road_hyps_t *hyps, pp_road_t *out, const pp_road_frame_t *frame,
                         const pp_calibration_t *cal);

#endif
