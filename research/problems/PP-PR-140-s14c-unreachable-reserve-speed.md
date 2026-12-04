# PP-PR-140 S14c tốc độ dự trữ làm LCC không đủ độ cong

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa Quintic và QP. Chờ hồi quy chính thức |
| Mở ngày | 2026-12-04 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | [Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md#trượt-blocker), [QP](../runs/20261204-0029-suite-regression-41ec63f/report.md#trượt-blocker), S14 c, VP-0, VP-1, VP-5, hai chế độ ACC, seed 1 |

## 1. Hiện tượng

Xe đi ra phía ngoài cua trong khi ACC đang giảm tốc theo xe lấn làn và a_y cần ở tốc độ hiện tại còn trong giới hạn. PP-SWR-051 trượt cả sáu lượt trên mỗi planner.

## 2. Nguyên nhân

T10 dùng tốc độ nhớ từ trước khi bám xe để đặt thêm một cận độ cong. Tại tốc độ trong LongitudinalPlan hiện hành, xe còn authority để đi theo cua nhưng cận phụ cắt độ cong dưới mức yêu cầu.

## 3. Cách sửa

T3 bỏ bộ nhớ tốc độ dự trữ. T10 kiểm giới hạn gia tốc ngang, jerk và góc lái theo profile tốc độ hiện hành. Khi nhận LongitudinalPlan mới, planner cập nhật path ở chu kỳ kế tiếp.

## 4. Xác nhận

Chờ lần chạy `--record`. Dùng S14 c ở cả hai chế độ ACC, S14 a/b/d và S35 để kiểm khi xe dẫn biến mất hoặc đổi tốc độ. Test hợp đồng T10 kiểm giữ độ cong khả thi và giới hạn gia tốc ngang khi profile tăng tốc.
