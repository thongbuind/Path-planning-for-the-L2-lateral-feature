# PP-PR-127 T4 chỉ giữ liên tục path tới tầm nhìn của reference line

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; bản sửa đã vào repo và đạt unit test C, chưa commit, chờ lần chạy chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-102; cùng cách tính với PP-SWR-100, 101 |
| Tái hiện | S44c, VP-0, seed 1 với bản thử V6 của PP-TS-036. Chưa có run ID chính thức. Unit test `test_continuity_covers_the_lane_model_view` |

## 1. Hiện tượng

- Độ cong của hai path liên tiếp lệch quá ngưỡng ở cuối path. Điểm lệch nằm ngoài `view_end` của reference line nhưng còn trong tầm nhìn lane model báo.
- Xảy ra ở mode INFERRED: tâm làn suy từ biên ngoài có tầm nhìn ngắn, trong khi lane model vẫn báo vạch làn mình xa hơn.

## 2. Nguyên nhân

- Software Requirements Specification mục 4 so hai path trong tầm nhìn lane model báo. T4 chỉ xét tới `view_end` của reference line.
- Software Detailed Design mục 7 bước 4 cũng ghi `view_end` của reference line, khác với Software Requirements Specification.
- Khi reference line dùng các vạch làn mình mà lane model báo, hai tầm nhìn thường bằng nhau nên lỗi không lộ ra.

- Chưa xác nhận vì sao tầm nhìn của reference line ngắn hơn: có thể do T2 dùng biên ngoài, hoặc do V6 rút ngắn khi ghi kết quả.

## 3. Cách sửa

- T4 dùng giá trị lớn hơn giữa `view_end` của reference line và tầm nhìn lane model báo (`lane_view_end`). LCC và LKA/ELK planner dùng chung cách tính.
- Trong COAST hoặc khi không có lane model, T4 vẫn xét cả path.
- Áp dụng cho mọi phương án của PP-TS-036, không thêm parameter.
- Khi đưa bản sửa vào repo, sửa Software Detailed Design mục 7 bước 4.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
