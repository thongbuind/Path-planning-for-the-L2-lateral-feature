# PP-PR-124 Mức sàn của curve preview bằng aysmax làm xe không về được tâm cua

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; bản sửa đã vào repo và đạt unit test C, chưa commit, chờ lần chạy chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-071; liên quan 006, 051 |
| Tái hiện | S1c, VP-0, seed 1 với bản thử V6 của PP-TS-036. Chưa có run ID chính thức. Unit test `test_support_floor_leaves_room_at_the_limit` |

## 1. Hiện tượng

- Trong cua cần a_y đúng bằng aysmax, xe lệch vào phía trong và không quay về tâm.
- Độ cong path đứng yên ở mức sàn của curve preview, dù reference line đúng.
- V0 cũng lệch vào trong. V0 quay về được khi độ cong ước lượng giảm nhẹ xuống dưới aysmax. Ước lượng càng ổn định thì lỗi càng rõ.

## 2. Nguyên nhân

- Curve preview giữ a_y của path không thấp hơn `clamp(2·a_y cần − aysmax, 0, aysmax)`. Khi a_y cần bằng aysmax, mức sàn cũng bằng aysmax. PP-SWR-001 chặn path ở cùng giá trị, nên path không còn khoảng nào để giảm độ cong.
- `pp_curve_preview_may_support` (PP-PR-087) chỉ bỏ mức sàn khi a_y cần không vượt aysmax. Giả thuyết: ước lượng dao động quanh aysmax làm điều kiện này bật tắt. Chưa có trace xác nhận.

## 3. Cách sửa

- Giới hạn mức sàn ở `aysmax − epsilon_ay / 2`. Nhánh cua đã xác nhận trong `pp_lcc.c` đang dùng giá trị này. PP-SWR-006 yêu cầu ít nhất `aysmax − epsilon_ay`. Không thêm parameter.
- Áp dụng cho mọi phương án của PP-TS-036, không theo kịch bản.
- Cần kiểm: PP-SWR-006 trên S1b, S41f; các ca lấy mẫu của [PP-PR-110](PP-PR-110-s1a-sampled-curve-071-last-second.md).

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
