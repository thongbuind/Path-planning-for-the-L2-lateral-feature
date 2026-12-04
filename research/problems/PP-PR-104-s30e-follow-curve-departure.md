# PP-PR-104 S30 e: xe ra khỏi làn khi đang bám xe thì vào cua mất vạch

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (giả thuyết: planner, FOLLOW; kèm câu hỏi phạm vi chấm) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-051 (BLOCKER, SG-01) ở VP-3, 4, 5; PP-SWR-172 (BLOCKER, SG-01) ở VP-1 |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `S30-e-VP-3-e070e2b8362e`, `S30-e-VP-4-c7e0a13cbf71`, `S30-e-VP-5-5fd29fc34ea9` (051); `S30-e-VP-1-65a47205fc20` (172); seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

- S30 e: mất mọi biên, đang bám xe trước thì vào cua R = 60 m (góc vô lăng khoảng 41°). Tốc độ thấp nhất 6,3 đến 6,8 m/s.

| Profile | DLC nhỏ nhất [m] (051) | Lệch ngang lớn nhất [m] | Chu kỳ LCC lái / yêu cầu |
|---|---|---|---|
| VP-0 | không trượt | 0,704 | 468 / 500 |
| VP-1 | không trượt | 0,409 | 481 / 500 |
| VP-2 | không trượt | 0,579 | 472 / 500 |
| VP-3 | −0,170 | 0,722 | 467 / 500 |
| VP-4 | −0,953 | 1,458 | 429 / 500 |
| VP-5 | −1,359 | 1,752 | 380 / 500 |

- VP-1: PP-SWR-172 trượt 3 chu kỳ (còn FOLLOW khi một điều kiện duy trì M1 đến M6 không thoả); PP-SWR-176 cũng trượt 3 chu kỳ nhưng ngoài phạm vi chấm của ca.
- S30 d (mất vạch trong cua, không bám xe) không trượt requirement nào ở 8151e17.

## 2. Nguyên nhân

Giả thuyết, chưa đọc MCAP:

- Path FOLLOW dựng từ vết xe trước; trong cua R = 60 m, độ lệch giữa vết và làn tăng theo profile (VP-4, 5 lệch nhiều nhất). Chưa kiểm khoảng cách trục, bề rộng xe của hai profile này.
- Điều kiện M2 (`trail_fit_max` 0,4 m, [PP-PR-074](PP-PR-074-follow-reentry-after-fault.md)) có cho xe tiếp tục FOLLOW khi vết lệch nhiều không: chưa biết.

Câu hỏi phạm vi: Software Requirements Specification và Software Qualification Test Specification chỉ ghi PP-SWR-051 cho S30 (g, h), không có S30 (e). Ở 8151e17 ca e vẫn được chấm 051. Commit c7986d4 đổi cách tính phạm vi theo danh sách anchor trong SRS (`tests/eval/test_scope.py`), nên lần chạy sau có thể không chấm 051 ở S30 e. Chưa kiểm bằng lần chạy. Xe ra khỏi làn 1,36 m vẫn là hiện tượng thật. Đề xuất cho lead: thêm S30 (e) vào cột Kiểm chứng của PP-SWR-051, hoặc ghi rõ vì sao không.

## 3. Cách sửa

Chưa làm. Cần đọc MCAP của VP-5: `lcc_mode`, sai số khớp vết, path FOLLOW so với tâm làn thật.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | S30 e: 051 trượt 3/6 lượt; 172 trượt 1/6 lượt |

## Cập nhật 2026-12-04

Hồi quy [Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md) và [QP](../runs/20261204-0029-suite-regression-41ec63f/report.md) vẫn ghi 172 ở VP-1 cạnh 176. T1 giữ frame hợp lệ cũ khi Perception gửi LeadTarget không hợp lệ để báo mất mục tiêu. Đã sửa ở cả hai bản: frame LeadTarget đúng thứ tự thu hồi mục tiêu đang giữ. Test hợp đồng: rời FOLLOW sang COAST trong tick nhận frame invalid. Chờ hồi quy chính thức.

PP-SWR-051 ở VP-5 theo dõi riêng. Xe trôi trong đoạn sau khi hết thời gian COAST và chưa có vạch. Khi LCC có lại path, xe đã có vận tốc ngang hướng ra biên. Kiểm giai đoạn phục hồi đường khi có vạch và giả định phản ứng tài xế trong khoảng mất path.
