# PP-PR-111 F20 a lúc ELK: ELK bị ngắt và không tiếp tục, va chạm và lệch sang phía đối diện không có tiêu chí

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (khoảng trống đánh giá, kèm giả thuyết planner) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-085 (BLOCKER, SG-01) 1 lượt. Va chạm ở S8b, S21 a: không requirement nào chấm. Liên quan PP-SWR-143, 088 |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `F20-a-S8b_at_elk_activep0-VP-1-9cf24b2cdd1c`, `F20-a-S8b_at_elk_activep0.2-VP-2-03de2d5951b4`, `F20-a-S21a_at_elk_activep0-VP-3-3f760b5683e9`, `F20-a-S21a_at_elk_activep0.2-VP-4-530cdc46abb6` (va chạm); `F20-a-S6a_at_elk_activep0-VP-3-3e3164786ba0` (085); seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

F20 a: ego-motion không hợp lệ một lần, bơm lúc ELK bắt đầu (offset 0 hoặc 0,2 s). Chạy trên S5 a, S6 a, S7 b, S8 b, S21 a, mỗi ca chủ 2 lượt.

- Mọi lượt: ELK bị ngắt sau 0,04 s (offset 0) hoặc 0,22 s (offset 0,2), `completed = false`.
- S8 b và S21 a (4/4 lượt): trường `no_impact = false` trong `info` của kết quả chính thức, tức xe mình va chạm với xe mục tiêu. Không requirement nào trượt (`failed` rỗng). PP-SWR-088 vẫn ghi 0,76 đến 0,83 m, đạt.
- Ở S7 b, S8 b, S21 a với offset 0,2 s, ELK thứ hai xuất hiện ở phía đối diện lúc 15,6 đến 16,4 s (SOLID_LINE, 0,64 đến 1,42 s), nghĩa là xe đã đi sang phía kia.
- S7 b (xe ngược chiều): `no_impact = true` ở 2/2 lượt. S5 a: không có trường `no_impact`.
- S6 a VP-3, offset 0: ELK thứ hai lúc 16,08 s kéo dài 0,94 s tới hết ca; PP-SWR-085 = −0,9988 m (DLC phía đối diện, ngưỡng ≥ 0). PP-SWR-147 trượt 1 chu kỳ ngoài phạm vi chấm, lúc 15,08 s. Lượt offset 0,2 s (VP-4) đạt.
- Bên chấm chỉ dùng `no_impact` để xếp hàng đạt, trượt cho họ S7 và S8 của Euro NCAP (`eval/compare.py`), và SQTS ghi đây là thông tin bổ sung. Ca ghép F20 trên S8 b, S21 a không có hàng nào dùng chỉ số này.

## 2. Nguyên nhân

Chưa đọc MCAP. Giả thuyết:

- PP-SWR-143 yêu cầu không còn path hợp lệ khi ego-motion không hợp lệ. Sau chu kỳ đó planner không tiếp tục ELK, trong khi xe vẫn trôi.
- Requirement không nói planner phải làm gì sau khi ego-motion hợp lệ lại, và va chạm không phải requirement của ca ghép. Hai chỗ trống này thuộc bên đặc tả và bên chấm, không chắc là lỗi planner.

## 3. Cách sửa

Chưa làm. Đề xuất cho lead: (1) quyết định có cần requirement hoặc tiêu chí về va chạm và về việc tiếp tục can thiệp sau lỗi ngắn của ego-motion; (2) nếu có, bên chấm đọc `no_impact` cho ca ghép; (3) đọc MCAP của `F20-a-S8b_at_elk_activep0-VP-1` xem yêu cầu ELK còn được gửi sau chu kỳ lỗi không.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | 4 va chạm không có tiêu chí; 085 trượt 1 lượt |

## Cập nhật 2026-12-04

[Hồi quy Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md) và [hồi quy QP](../runs/20261204-0029-suite-regression-41ec63f/report.md) ghi hai lượt F20a va chạm qua SIM-VEHICLE-CONTACT. Cả hai mất đúng một chu kỳ path, rồi ELK vẫn bị khóa do REQUEST cũ còn giữ. Stand-in ADAS nay rút yêu cầu khi InterventionStatus báo path invalid. Lúc path hồi phục, các điều kiện kích hoạt được xét lại trước khi phát yêu cầu mới. Planner vẫn áp PP-SWR-043, 045 và 143. Chờ hồi quy chính thức trên các ca F20 ghép.
