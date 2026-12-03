# Ghi chú Present: `planner_new/version_QP` vs `research/generator/qp`

Tài liệu tóm tắt các điểm nổi bật về kỹ thuật, hiệu năng, các lỗi đã khắc phục khi đưa QP từ lab (`research/generator/qp/`) sang bản tích hợp (`planner_new/version_QP/`), cùng các điểm tồn đọng cần lưu ý.

---

## 1. Tối ưu hóa lõi Solver: Từ công thức tường minh sang cấu trúc nhúng

Bên `research` (`research/generator/qp/solver/src/generators/qp.c`) ưu tiên viết tường minh để dễ đối chiếu công thức toán học và thử nghiệm. Khi chuyển sang `planner_new/version_QP/src/generator/qp.c`, thuật toán được tái cấu trúc cho mục tiêu thời gian thực và bộ nhớ nhỏ gọn nhưng **giữ nguyên bài toán tối ưu**:

| Khía cạnh | `research` | `planner_new/version_QP` | Lợi ích thực tế |
|---|---|---|---|
| **Biểu diễn toán tử tích phân** | Lưu đầy đủ 3 ma trận $30 \times 30$ (`ma`, `mv`, `md`) | Tận dụng tính bất biến theo độ trễ (`lag`), chỉ lưu 2 vector 1D `position[30]` và `velocity[30]` | Giảm bộ nhớ và truy cập cache |
| **Lập ma trận Gram `AᵀRA`** | Vòng lặp lồng $O(N^3)$ trên `ma`, `md` | Truy hồi đường chéo từ cuối về đầu, lưu tam giác dưới `gram[N(N+1)/2]` | Giảm một bậc phức tạp tính toán |
| **Phép nhân `A·x` và `Aᵀ·y`** | Nhân ma trận dày $O(N^2)$ (`mul_a`, `mul_at`) | Tích phân tiến $O(N)$ (`mul_a`) và adjoint lùi $O(N)$ (`mul_at`) | Giảm số phép tính mỗi vòng ADMM |
| **Kích thước scratch** | `41,520` bytes | `24,120` bytes | **Giảm ~42% RAM scratch** |
| **State LCC (`pp_lcc_state_t`)** | `72,832` bytes (matched-core) | `55,464` bytes | **Giảm ~24% state size** |
| **Thời gian giải (`solver-timing.txt`, n=1500)** | `p50 = 488–504 µs`, `p99 = 677–741 µs` | `p50 = 265–286 µs`, `p99 = 383–431 µs` | **Nhanh hơn ~1.8×–1.9×** |
| **Độ chính xác hội tụ (`d_final`)** | `0.015277134182` | `0.015269990373` | Tương đương về số học |

> Nguồn số liệu: `build/qp-review/verification/solver-timing.txt`, `build/qp-review/verification/paired-matched-core.jsonl`.

---

## 2. Các lỗi & lỗ hổng của bản `research` đã được vá trong `version_QP`

1. **Đồng bộ `d_target_shift` giữa QP và đặc trưng MLP (`pp_qp_continuity_target`)**:
   - *Ở `research`*: `bounds()` trong `qp.c` cộng độ dời mục tiêu `shift` vào `d_old`, nhưng `mlp_features.c` lại đọc `pb->d_old[k]` thô -> đặc trưng đầu vào MLP bị lệch pha với hàm mục tiêu mỗi khi đổi offset mục tiêu.
   - *Ở `planner_new/version_QP`*: Cả `linear_cost()` (`qp.c`) và `mlp_features()` (`mlp_features.c`) dùng chung `pp_qp_continuity_target(pb, k) = pb->d_old[k] + pb->d_target_shift`.

2. **Tách bạch `accepted` vs `trial` cho warm-start (`qp_candidate.c`)**:
   - *Ở `research`*: `d_target_shift` và warm-start bám theo biến nội bộ `ws->d_target` của lần giải trước.
   - *Ở `planner_new/version_QP`*: Tách `state->accepted` và `state->trial`. Chỉ cập nhật `accepted` khi path được tầng chấp nhận thông qua (`pp_qp_finish`), đồng thời kiểm tra chặt điều kiện nối tiếp (`mode`, `lead_id`, `lane_change == PP_SIDE_NONE`, `!ambiguous`, `stamp_us`).

3. **Tuyến tính hóa cold-start an toàn hơn (`linearize` trong `qp.c`)**:
   - Khi chưa có `old_path`, `d_free` có thể văng xa nếu `d_ddot` đầu lớn, làm sai lệch điểm tuyến tính hóa Frenet. `version_QP` kẹp điểm tuyến tính hóa vào `[min(d_min, start.d), max(d_max, start.d)]` trong khi vẫn giữ `d_free` thực cho hàm mục tiêu.

4. **Kiểm tra đặc trưng hằng & giới hạn góc bánh**:
   - `mlp_infer.c` bổ sung `MLP_FIXED_FEATURE_MISMATCH` cho các đặc trưng có `inv_std == 0` (độc lập với `qp_ood_sigma`).
   - `qp_candidate.c` đưa `wheel_curvature_max` từ `VehicleConfig` vào giới hạn gia tốc ngang `cap` trong `qp.c`.
   - `qp.c` trả rõ 3 trạng thái (`PP_QP_CONSTRAINTS_MET`, `PP_QP_APPROXIMATE`, `PP_QP_NUMERIC_FAILURE`) thay vì chỉ `bool`.

---

## 3. Kiểm chứng đối chiếu & Conformance

- **Unit test (`ctest` trên `build/planner_qp_release`)**: 4/4 suite pass (`lcc_step_contract`, `shared_core_contract`, `intervention_contract`, `qp_candidate_contract`). Riêng `test_qp_contract.c` mở rộng lên 586 dòng (so với 178 + 148 dòng ở `research`).
- **Conformance (`C1/C2/C3`)**: Đạt toàn bộ (`integrable: true`, deterministic bit-exact khi xen kẽ 2 instance, không cấp phát động, không ghi tràn vùng nhớ trạng thái).
- **Matched-core (`paired-matched-core.jsonl`)**: Trên cùng `shared_core`, các ca đối chiếu (`S1b`, `S6b-d`, `S9`, `S22-a`, `S43-a`, `S14-e`) giữ nguyên kết quả pass/fail; sai lệch vòng hở ở `S14-e` chỉ `mean ~0.0012 m`, `max ~0.035 m`, trong khi `p99_ms` giảm rõ rệt.

---

## 4. Điểm cần trung thực nêu rõ nếu được hỏi (chưa đạt để release)

Dù lõi `src/generator/` vượt trội so với `research`, bản `version_QP` hiện tại **chưa đạt các cổng release** do các điểm sau:

1. **Tầng chấp nhận `accept_path()` ở `version_QP/src/lcc/plan.c` quá chặt**:
   - Reject toàn bộ path (`path->valid = false`) nếu `physical_limits()` (so sánh `>` không có dung sai làm tròn `float32`) hoặc `pp_stitch_within()` trả `false`, và dùng `source->ref` (tức `virtual_ref`) thay vì `camera_ref` để tính `x_limit` khi `FOLLOW`.
   - Trong `research` (`pp_lcc_qp.c`) và `version_Quintic` (`cont_feas.c`), `pp_constrain_path()` đã ép khả thi + blend continuity, không reject làm mất path.
2. **Kết quả regression ngày 2026-12-03 (`build/qp-regression-20261203-144506`)**:
   - Tổng 1908 runs: **77 failed** (41 BLOCKER, 46 MINOR), verdict `Không đạt` (một phần lớn từ `shared_core` LKA/ELK & `road.c` đang sửa song song; phần LCC/QP gồm `PP-SWR-051`, `PP-SWR-074`, `PP-SWR-147`, `PP-SWR-065`).
3. **Coverage & Complexity (Gate 1 & Gate 2)**:
   - Coverage tổng đạt **85.49% line / 71.56% branch** (chưa đạt ngưỡng 90% / 80%), chủ yếu kéo xuống bởi `plan.c` (76.34% / 77.78%) và phần `shared_core/lkaelk`.
   - `check_complexity.py` báo `34/331` hàm vượt CCN 10 hoặc nesting 4 (trong `version_QP` có `finite_point` CCN 27, `sws_shift_hold` CCN 18, `finite_iterates` CCN 14, `factor` CCN 12, `integrate_path` CCN 11, `mlp_features` CCN 11).

---

## 5. Thông điệp chốt cho slide

- **Lõi QP trong `planner_new` không chỉ là bản chép lại từ `research`**: đã tái cấu trúc toán tử tích phân và ma trận Gram về $O(N)$, giảm ~42% scratch RAM và tăng tốc solver ~1.8×–1.9× mà vẫn giữ nguyên độ chính xác hội tụ.
- **Độ tin cậy thuật toán cao hơn bản lab**: sửa lỗi lệch `d_target_shift` trong MLP features, tách state `accepted/trial`, và bổ sung rào chắn cold-start / đặc trưng hằng / góc bánh.
- **Bước tiếp theo để đạt chuẩn bàn giao**: nới `accept_path()` trong `plan.c` cho nhất quán với `research`/`Quintic`, đồng bộ bản sửa `shared_core`, tách nhỏ các hàm vượt CCN 10 và bổ sung unit test cho `plan.c`.
