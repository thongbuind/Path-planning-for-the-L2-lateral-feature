# PP-PR-070 Thời điểm rời FOLLOW và giữ path cũ

| Mục | Nội dung |
|---|---|
| Trạng thái | Phần F25 đóng (e3158a5). S22b vẫn không được chấm vì chưa quan sát được FOLLOW tới 30 m |
| Mở ngày | 2026-11-18 |
| Yêu cầu | PP-SWR-170, 173 |
| Ca tái hiện | S22b, F25b–e trên S22a, VP-0, seed 1 |

S22b có nhiều phiên FOLLOW ngắn. Phiên dài nhất vẫn dưới 30 m, nên chưa quan sát được phản ứng sau khi đạt giới hạn khoảng cách.

Sau khi frame đổi ID hoặc loại xe tới planner trong F25c và F25e, bộ chấm phát hiện path mất hiệu lực trước hạn `T_coast`. Trong F25b–e, bộ chấm cũng phát hiện một số lần vào lại FOLLOW muộn.

Đối chiếu thời điểm lane model đủ tin trở lại, trạng thái LeadTarget và thời điểm LCC rời FOLLOW trong từng log để xác định nguyên nhân.

2026-11-26: S22b không được chấm vì FOLLOW bị ngắt 25 đến 50 ms nhiều lần trong một lần mất vạch, nên không phiên nào đạt 30 m. Đây không phải lỗi bên chấm theo câu requirement hiện tại. Xem [PP-PR-091](PP-PR-091-follow-distance-limit-restarts.md).

## Xác nhận 20261118-2030-suite-regression-e3158a5

| Run ID | Kết quả |
|---|---|
| 20261118-2030-suite-regression-e3158a5 | PP-SWR-173 từ 7 lần còn 0; 6 lượt S22b không được chấm |
