# PP-PR-103 S29 c, f: camera nhận nhầm vạch ngoài, xe đè dải xe máy

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (planner hay quyết định thiết kế làn hỗn hợp) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-051 (BLOCKER, SG-01). Ca còn thuộc phạm vi 050, 067, 070, 122, không thấy trượt |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `S29-c-VP-0-8a519653b6e7` đến `S29-c-VP-5-4d6e1747649b`, `S29-f-VP-0-11c699e63f57` đến `S29-f-VP-5-2d2a7bc7624e`, seed 1. Lệnh: `python3 -m eval.runner build/benchmark/20261126-1611-full-8151e17/concrete/cases/<ca>.xosc --seed 1 --planner <thư viện build từ 8151e17>` |

## 1. Hiện tượng

- S29: làn hỗn hợp 4,5 m, phần ô tô 3,1 m, dải xe máy 1,4 m sau vạch đứt; 58 km/h; LCC lái từ 0,53 s. Camera báo vạch ngoài thay vạch đứt (c: liên tục 5 s; f: nhận nhầm và báo là vạch đứt, 3 s).
- 12 lượt trượt PP-SWR-051, mọi profile, seed 1. DLC nhỏ nhất lớn dần theo profile:

| Ca | VP-0 | VP-1 | VP-2 | VP-3 | VP-4 | VP-5 |
|---|---|---|---|---|---|---|
| c | −0,198 | −0,215 | −0,300 | −0,353 | −0,379 | −0,502 |
| f | −0,097 | −0,105 | −0,198 | −0,254 | −0,280 | −0,403 |

- S29 c VP-0: lệch ngang lớn nhất của xe 0,723 m, khoảng trống thật mỗi bên 0,6 m. S29 f VP-0: 0,625 m.
- Các biến thể a, b, d, e, g, h không trượt requirement nào. Chỉ c và f có lỗi kéo dài từ 3 s.

## 2. Nguyên nhân

Giả thuyết (chưa đọc MCAP):

- Khi camera báo vạch ngoài, lane model vẫn hợp lệ với bề rộng 4,5 m, trong dải 2,5–5,5 m của ODD. Tâm làn suy ra dời khoảng (4,5 − 3,1)/2 = 0,70 m, khớp với độ lệch đo được 0,72 m.
- Lỗi ngắn (a, b) bị lọc, lỗi kéo dài 3–5 s được nhận như thay đổi thật. Cùng cơ chế với [PP-PR-044](PP-PR-044-lka-continues-on-jumped-lane.md) (c0 giữ lâu hơn `T_confirm`).

Câu hỏi thiết kế, chưa trả lời: chấm DLC theo phần ô tô 3,1 m (như bên chấm đang làm), hay theo cả làn 4,5 m. SQTS mục S29 ghi sẵn rằng bám giữa cả làn thì lốp đè dải xe máy. Làn hỗn hợp còn nằm trong việc chưa chốt của dự án.

## 3. Cách sửa

Chưa làm. Không chỉnh ca sau khi đã thấy kết quả. Thứ tự: (1) lead chốt DLC của làn hỗn hợp tính theo phần nào; (2) nếu theo 3,1 m, đọc MCAP xem T2 có nhận bước nhảy bề rộng 1,4 m không và lane model báo bề rộng bao nhiêu.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | S29 c, f trượt 051 ở 12/12 lượt |
