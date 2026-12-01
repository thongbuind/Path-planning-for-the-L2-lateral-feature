# PP-PR-120 Benchmark không có ca camera không thấy phần gần xe với sai số hệ số đúng theo phép fit

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa benchmark, chờ xác nhận chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Không có requirement sai. Ca kiểm PP-SWR-051 và PP-SWR-071 thiếu điều kiện của PP-PR-118. |
| Tái hiện | Đọc `sim/sensors/lane_camera.py` và `sim/faults/lane.py`: ngoài camera giao lộ, phương sai c2 và c3 bằng 0, lỗi `noise` chỉ thêm sai số độc lập vào c0 và c1. |

## 1. Hiện tượng

- Lỗi ở PP-PR-118 chỉ lộ ra khi đoạn nhìn thấy bắt đầu cách xe và lane model báo phương sai c3 khác 0. Trong suite, chỉ camera giao lộ (S44) báo phương sai c2 và c3.
- S44h kết thúc trước khi biên độ lắc đủ lớn để trượt PP-SWR-051.
- Đặt tay phương sai c3 mà không thêm sai số tương ứng thì không hợp lệ. Thêm sai số c0 đến c3 độc lập cũng không hợp lệ, vì sai số của một phép fit tương quan với nhau.

## 2. Nguyên nhân

Lane model mặc định lấy hệ số từ đường thật và không mô phỏng phép fit. Fault injector không có cơ chế sinh sai số và phương sai từ cùng một phép fit.

## 3. Cách sửa

- Đưa phép fit và mô hình nhiễu pixel của camera giao lộ ra `sim/sensors/line_fit.py`, giữ nguyên phép tính.
- Thêm lỗi `fit_noise` trong `sim/faults/lane.py`. Lỗi lấy điểm trong tầm nhìn, cộng nhiễu pixel, fit lại, rồi báo hệ số và phương sai của phép fit đó. Kịch bản không có `fit_noise` không lấy thêm số ngẫu nhiên.
- Thêm S45 (a–e) vào ba bộ chạy; S45b là đối chứng của S45a. Điều kiện được chọn trước khi chạy planner trên S45.
- PP-SWR-071 được đo thêm ở S45 a, b, d và e, với ngưỡng cũ.

Giới hạn: điểm đầu tầm nhìn 6 m, nhiễu pixel và phương sai c3 khi đoạn fit ngắn là giá trị nhóm tự thống nhất, không phải số đo camera. Điểm đầu 6 m lấy từ chẩn đoán PP-PR-118 nên S45 không phải tập kiểm độc lập cho cách sửa T5.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
