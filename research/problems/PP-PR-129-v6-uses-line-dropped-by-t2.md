# PP-PR-129 V6 dùng vạch loe mà T2 đã bỏ

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; bản sửa đã vào repo và đạt unit test C, chưa commit, chờ regression và lần chạy chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Chưa kết luận; liên quan PP-SWR-051 |
| Tái hiện | S44f seed 3, VP-0, V6, khoảng 5,73 s. Chưa có run ID chính thức |

## 1. Hiện tượng

Chỉ còn một vạch làn mình và vạch này có cờ loe. T2 bỏ vạch và suy tâm từ biên ngoài (`inferred = true`), nhưng V6 vẫn cập nhật theo vạch đó.

## 2. Nguyên nhân

- Trong ca này `line_ok` của T2 vẫn bật. `estimate_road` trong `planner/src/pp_core.c` chọn vạch theo `line_ok`, không xét `inferred`.
- V6 chỉ dùng tâm suy ra khi không có vạch làn mình nào.

## 3. Cách sửa

Đã sửa trong repo, chưa commit: `estimate_road` không đưa vạch làn mình nào vào bộ ước lượng khi T2 đang suy tâm (`inferred = true`); bộ ước lượng chỉ nhận tâm suy ra.

Unit test `test_inferred_centre_replaces_flaring_line` (hai phía) trong `tests/planner/c/test_core_road.c`: vạch làn mình phía trái (hoặc phải) loe ra liên tục từ s = 60 m, vạch kia mất từ 45 m, hai vạch làn bên thấy suốt. T2 giữ đường cũ rồi suy tâm từ vạch làn bên phía không loe. Trước sửa, đường planner dùng lệch tới 14,6 m; sau sửa 0,021 m. Cả 20 test C đạt.

Quan sát phụ khi dựng test, chưa xử lý: nếu chạy tiếp tới lúc vạch loe đã lệch hơn 20 m, cờ loe của T2 tắt và T2 nhận lại vạch đó làm vạch làn mình.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
