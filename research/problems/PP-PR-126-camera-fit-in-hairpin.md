# PP-PR-126 Camera mô phỏng khớp cubic y(x) cho vạch quay ngược trong cua tay áo

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa sửa simulator, chờ quyết định |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Chưa kết luận requirement trượt; liên quan các ca S43 (PP-SWR-001, 003, 050, 051, 067, 070) |
| Tái hiện | `LaneCamera._fit_points` trong `sim/sensors/lane_camera.py`: khớp cung tròn R = 23,25 m, tầm nhìn x từ 0 hoặc 6 m tới 25 m. Phép tính hình học, chưa có run ID chính thức |

## 1. Hiện tượng

- S43 có R xấp xỉ 25 m và tầm nhìn 25 m. Vạch phía trong có R xấp xỉ 23,25 m, nhỏ hơn tầm nhìn, nên một phần vạch quay ngược lại trong vùng nhìn.
- Trong phần này, một giá trị x ứng với hai điểm trên vạch. Phép khớp vẫn dùng cả hai.
- Đa thức thu được lệch hơn 1 m so với vạch ở đầu gần. Camera vẫn báo phương sai của camera thường: σ(c0) = 0,03 m, σ(c1) = 0,002, phương sai c2, c3 bằng 0.

## 2. Nguyên nhân

- `_fit_points` chỉ lọc điểm theo x trong `base_link`, không dừng ở điểm vạch bắt đầu quay ngược.
- Chỉ dừng ở 90° chưa đủ. Cubic y(x) vẫn không khớp tốt đoạn cung gần 90°, nên sai số đầu gần vẫn khoảng 1 m.
- Phương sai là hằng số, không phụ thuộc sai số của phép khớp.
- Interface Control Document mục 5.1 quy định cubic y(x) trong đoạn tầm nhìn đã quan sát. Tài liệu chưa nói cách chọn đoạn khi vạch quay ngược hoặc khi đa thức không khớp được.

## 3. Cách sửa

Chưa sửa. Các phương án cần so sánh:

| Phương án | Nội dung |
|---|---|
| A | Rút ngắn tầm nhìn tới điểm mà sai số khớp còn trong mức camera báo |
| B | Giữ tầm nhìn nhưng báo phương sai theo sai số của phép khớp |
| C | Giữ nguyên và ghi giới hạn của S43 |

- A hoặc B có thể làm đổi kết quả mọi ca cua gấp, không chỉ S43. Vì vậy phải chạy lại mọi phương án của PP-TS-036 trên cùng bộ ca.
- Không chọn phương án theo kết quả của planner. Nếu chọn A, cách đặt mức sai số cho phép cần nguồn hoặc ghi là nhóm tự thống nhất.
- Phạm vi khớp sai ở các cua nhẹ hơn chưa được khảo sát.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
