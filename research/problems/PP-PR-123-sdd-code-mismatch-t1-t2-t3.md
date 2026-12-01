# PP-PR-123 Software Detailed Design và code khác nhau ở T1, T2, T3

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chọn cách sửa sau quyết định PP-TS-036 |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Chưa thấy requirement trượt riêng do các khác biệt này; liên quan PP-SWR-060, 093, 120, 138 |
| Tái hiện | So `planner/` và `planner/calibration/calibration.yaml` với Software Detailed Design 1.39 |

## 1. Hiện tượng

| Khối | Software Detailed Design | Code |
|---|---|---|
| T1 | Lùi stamp IMU đi `imu_filter_delay` (mục 4, 15) | Không có trong code và calibration |
| T2 | Kiểm chậm hai vạch song song bằng `parallel_max` (mục 5, 15) | Không có trong code và calibration |
| T2 | Kiểm chậm bề rộng bằng `width_dev_max` (mục 5, 15) | Không có trong code và calibration |
| T2 | Một biên dịch ra ngoài: giữ tâm theo biên ổn định và `w_mem` (PP-SWR-060) | Lấy trung bình hai vạch, trừ khi bề rộng tại x = 0 ngoài 2,5–5,5 m hoặc có cờ vạch loe |
| T2 | Không mô tả | Có cờ vạch loe và `flare_hold` (PP-PR-122) |
| T3 | Giữ r(s) và giới hạn tốc độ dịch bằng `ref_rate` (mục 6) | Không có; `ref_rate` chỉ dùng ở T8 và hành lang can thiệp của T9 |

## 2. Nguyên nhân

- Chưa xác định khác biệt nào có từ đầu và khác biệt nào phát sinh sau này.
- PP-PR-049 và PP-TS-028 phân tích bộ nhớ r(s) của T3. Bộ nhớ này không có trong code hiện tại, nên phải kiểm lại nguyên nhân trước khi dùng PP-TS-028 để chọn cách sửa.

## 3. Cách sửa

- Không thêm code chỉ để khớp tài liệu. Trước hết xác định khối nào cần giữ.
- PP-TS-036 có thể thay phần hình học của T2, T5. Vì vậy chờ quyết định của study rồi cập nhật T1, T2, T3 trong Software Detailed Design, Software Architectural Design và Software Qualification Test Specification.
- Cần quyết định riêng quy tắc khi một biên dịch ra ngoài. Quy tắc này ảnh hưởng PP-SWR-060, không chỉ là khác biệt về câu chữ.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
