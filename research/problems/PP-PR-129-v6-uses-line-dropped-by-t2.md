# PP-PR-129 V6 dùng vạch loe mà T2 đã bỏ

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa sửa |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Chưa kết luận; liên quan PP-SWR-051 |
| Tái hiện | S44f seed 3, VP-0, V6, khoảng 5,73 s. Chưa có run ID chính thức |

## 1. Hiện tượng

Chỉ còn một vạch làn mình và vạch này có cờ loe. T2 bỏ vạch và suy tâm từ biên ngoài (`inferred = true`), nhưng V6 vẫn cập nhật theo vạch đó.

## 2. Nguyên nhân

- Trong ca này `line_ok` của T2 vẫn bật. `estimate_road` trong `planner/src/pp_core.c` chọn vạch theo `line_ok`, không xét `inferred`.
- V6 chỉ dùng tâm suy ra khi không có vạch làn mình nào.

## 3. Cách sửa

Đề xuất: khi `inferred = true`, chỉ đưa tâm của T2 vào V6. Cần thêm unit test ở tầng `pp_core` trước khi sửa.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
