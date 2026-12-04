# PP-PR-137 Kết luận suite báo đạt khi mọi lượt chạy lỗi

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa, chờ xác nhận chính thức |
| Mở ngày | 2026-12-04 |
| Phạm vi | Kết luận suite, báo cáo, so sánh và tra calibration bên chấm |
| Tái hiện | Regression, planner cũ build từ `e8867b3` (`planner/` đã bỏ ở `403c9c3`), không đặt `PP_CALIBRATION` |

## 1. Hiện tượng

Cả 1.908 lượt lỗi `UnknownCalibration`: không tệp calibration nào trong repo có mã `8f2aa8b2cc99`. Tóm tắt ghi `errors: 1908`, `failed: 0` và kết luận "Đạt trong phạm vi đã thử".

## 2. Nguyên nhân

- `conclude()` xét vi phạm requirement và kết quả B0. Lỗi bên chấm được ghi ở mục ca không được chấm nên có thể đi kèm kết luận đạt.
- Bên chấm tìm calibration theo mã trong các tệp của repo. Planner build từ commit có `planner/` không còn tệp tương ứng sau khi tách hai bản.

## 3. Cách sửa

- Suite có lỗi bên chấm hoặc thiếu lượt chạy nhận kết luận "Không kết luận được" nếu chưa có vi phạm BLOCKER hoặc MAJOR. Báo cáo ghi số lượt lỗi và số lượt chưa chạy. Công cụ so sánh kiểm số lượt dự kiến và từ chối suite chạy thiếu hoặc có lỗi bên chấm.
- Khi tệp hiện tại không khớp mã calibration, bên chấm tra tệp ở commit khai trong `pp_version()` và xác minh mã SHA-256. Tiến trình điều phối dùng cache theo commit và mã calibration rồi truyền tham số chấm sang các worker cô lập. `PP_CALIBRATION` vẫn được ưu tiên khi được đặt.
- Workbench nhận cờ đạt từ kết luận của suite để hiển thị trạng thái.

## 4. Xác nhận

- Kiểm thử hồi quy bao phủ suite lỗi toàn bộ, suite lỗi một phần, suite chạy thiếu, kết luận HTML và xác minh mã calibration từ Git.
- Chờ chạy hồi quy SIL chính thức trên baseline có bản sửa.
