# PP-PR-138 S42d mất path LCC khi xe đứng yên

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa Quintic và QP. Chờ hồi quy chính thức |
| Mở ngày | 2026-12-04 |
| Requirement bị ảnh hưởng | PP-SWR-030, 054, 073 |
| Tái hiện | [Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md#trượt-blocker), [QP](../runs/20261204-0029-suite-regression-41ec63f/report.md#trượt-blocker), S42 d, VP-0, VP-1, VP-5, seed 1 |

## 1. Hiện tượng

Xe dừng trước giới hạn bề rộng của làn ban đầu. Stand-in nhập làn còn path dừng và LCC còn REQUEST. Đầu ra của LCC planner mất hiệu lực trong 333 chu kỳ từ 7,684 s.

## 2. Nguyên nhân

T1 chỉ chấp nhận FORWARD. Cảm biến tốc độ SIL gửi STANDSTILL khi tốc độ bằng 0. Bên chấm đọc đầu ra LCC song song với stand-in nhập làn.

## 3. Cách sửa

T1 quy đổi tốc độ đo về 0 trong LCC khi khung ESC_Speed hợp lệ báo STANDSTILL, theo Interface Control Document mục 5.3. LKA/ELK giữ điều kiện FORWARD. Test hợp đồng kiểm chạy, dừng với số dư lượng tử hóa, khởi hành theo LongitudinalPlan và lùi.

## 4. Xác nhận

Chờ lần chạy `--record`. Kiểm S42 d và ca giữ làn tốc độ thấp có dừng rồi chạy.
