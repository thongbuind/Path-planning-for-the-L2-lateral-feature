# PP-PR-099 Xe lao vào đoạn hết làn trong S42

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-27 |
| Requirement bị ảnh hưởng | PP-SWR-051, 063; ADAS-LE-001 đến 005 (ADAS Function Specification 11.1, cấp hệ thống) |
| Tái hiện | Replay S42a ở 72 km/h, cụm frame trong ảnh review. Chưa ghi run ID chính thức |

## 1. Hiện tượng

- Ở cụm frame trong ảnh review, LCC còn dẫn xe theo làn đang thu hẹp. Tín hiệu đổi làn chỉ xuất hiện sau khi xe dịch ngang.
- Nhả LCC không thay đổi tốc độ trong ca `acc=off`. Chỉ số PP-SWR-051 kết thúc khi LCC thôi lái và không quan sát được diễn tiến sau đó.

## 2. Nguyên nhân

- Chưa có kết luận cuối. Chỉ số của planner dừng khi LCC thôi lái, và khối dọc chạy thử chỉ hãm theo độ cong, không theo hành lang còn lại.
- Bằng chứng cần thu: vùng thân xe, mốc hết khoảng dừng, lệnh phanh đã thực thi. Xem PP-TS-035.
- Trước đó bên chấm đọc nhầm path được chọn của stand-in như output planner C.

## 3. Cách sửa

- Đánh giá xe hết làn ở cấp hệ thống theo ADAS-LE-001 đến 005, so sánh ở PP-TS-035. Phép đo giữ nguyên trên đường thật, không trên ước lượng của planner.
- Khi thêm stand-in nhập làn, giữ việc chấm PP-SWR-038 và PP-SWR-100 đến 102 trên output của planner C.
- Không sửa planner trong báo cáo này.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Chưa có | Chờ lần chạy chính thức của PP-TS-035 |
