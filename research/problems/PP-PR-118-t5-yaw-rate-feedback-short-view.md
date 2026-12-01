# PP-PR-118 Xe lắc quanh tâm làn khi camera không thấy gần xe và c3 có phương sai lớn

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chờ xác nhận chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-051. Case có thể đạt vì kết thúc trước khi biên độ lắc tăng. |
| Tái hiện | S44h, VP-0, seed 1: xuất phát ở s = 385 m trên nhánh đi, lệch trái 0,3 m, 16 s. Đối chứng: S2b ở 30 km/h, camera thấy 6–25 m, độ lệch chuẩn của c3 ít nhất 5e-5 1/m². Chưa có run ID chính thức. |

## 1. Hiện tượng

- Xe lắc quanh tâm làn trên đường thẳng, LCC luôn ở LANE. Biên độ không tắt.
- Cần đủ hai điều kiện: đoạn nhìn thấy bắt đầu cách xe và phương sai c3 của lane model lớn. Trên S2b, chỉ có một trong hai điều kiện thì không thấy lắc kéo dài.
- Với S44h xuất phát trên nhánh đi, xe hết lắc kéo dài khi giảm phương sai c3 hoặc tăng tầm nhìn lên 80 m.

## 2. Nguyên nhân

Phân tích theo code và thử đổi đầu vào. Các phương án bỏ hoặc giảm yaw rate trong PP-TS-036 được dùng để tách nguyên nhân. Chưa có kết luận chính thức.

- T5 chỉ cập nhật điểm s = 0 từ camera khi đoạn nhìn thấy bao gồm x = 0. Ngoài đoạn đó, điểm này chỉ nhận κ = r / v, là độ cong chuyển động của xe, không phải của làn.
- Trọng số fit là nghịch đảo phương sai. Khi phương sai c3 lớn, điểm s = 0 có trọng số cao hơn nhiều so với các điểm từ camera. Đường tham chiếu bị kéo theo chuyển động của xe và tạo thành vòng phản hồi.
- Camera giao lộ dùng phương sai c3 mặc định khi đoạn fit ngắn hơn 40 m.

## 3. Cách sửa

- Đã chọn V6 (PP-ADR-022) trước khi có lần chạy chính thức. V6 đã vào repo, bật mặc định, chưa commit. [PP-TS-036](../studies/PP-TS-036-t5-yaw-rate-curvature/study.md) so sánh các phương án. Không giảm phương sai của camera để planner đạt.
- Chỉ bỏ yaw rate thì chưa đủ. T5 chỉ thay c2, c3. Với phần đường không thấy gần xe, reference line vẫn lấy c0, c1 ngoại suy từ một frame.
- V6 ước lượng chung lệch ngang, hướng, độ cong và bias yaw rate. Ego-motion chỉ dùng để dự báo, không phải phép đo độ cong của đường.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
