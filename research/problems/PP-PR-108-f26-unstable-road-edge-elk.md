# PP-PR-108 F26 e, f, h: mép đường không ổn định lúc ELK, DLC giảm lại

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (giả thuyết: planner, ELK theo mép đường) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-094 (BLOCKER, SG-01) 12 lượt; PP-SWR-032 (MINOR) 9; PP-SWR-090 (MINOR) 2 |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `F26-f-S20e_at_elk_activep0-VP-1-9795817b2d7a` (094 = 0,380 m, ELK 10,6 s), seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

F26 chỉ chạy trên ELK mép đường, ca chủ S6 a, S20 d, S20 e, offset 0 hoặc 0,2 s, 2 hoặc 4 lượt mỗi ô.

| Biến thể | Lỗi | 094 trượt | Ghi chú |
|---|---|---|---|
| e | mất mép 1 s | 2/6 (0,169; 0,188) | thời lượng ELK 6,6 và 7,9 s, 3 lần ELK |
| f | mép nhảy vào gần xe 0,5 m, 1 s | 6/6 (0,222 đến 0,399) | ELK 6,0 đến 10,9 s |
| h | mép dạt ra xa 1,5 m trong 5 s | 4/6 (0,112 đến 0,173) | ELK 9,0 đến 10,3 s |
| a, c, g | nhiễu, nhảy ra xa, độ tin tụt | 0 | g: 5 đến 6 lần ELK mỗi lượt, không trượt |
| b, d | nhiễu mạnh, mất 0,2 s | 0 | b: 032 ×2, 090 ×2; d: 032 ×1 |

PP-SWR-032 trượt thêm ở f (5 lượt) và h (1).

## 2. Nguyên nhân

Giả thuyết, chưa đọc MCAP:

- Hành lang can thiệp đi theo mép sai ([PP-PR-072](PP-PR-072-corridor-noise.md)), kéo xe về rồi đẩy ra.
- Ở f và h ELK kéo dài 6 đến 10,9 s, nên có thêm dao động như [PP-PR-095](PP-PR-095-g01-s4c-reversal-after-end-margin.md).

Câu hỏi riêng: hai lượt F26 f/h có ELK đơn lẻ trên 10 s (10,6, 10,9 s). PP-SWR-083 và [PP-TS-016](../studies/PP-TS-016-function-after-intervention-limit/study.md) nói về mốc 10 s; chưa kiểm bên chấm có áp dụng cho các lượt này không.

## 3. Cách sửa

Chưa làm. Bước kiểm: MCAP của `F26-f-S20e` VP-1: mép LaneModel, mép planner dùng, d(t) của path ELK.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | 094: 12 lượt; 032: 9; 090: 2 |

## Cập nhật 2026-12-04

[Hồi quy Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md) và [hồi quy QP](../runs/20261204-0029-suite-regression-41ec63f/report.md) có F26 b và h trượt 094. T9 nay giữ bề rộng từ hành lang đã bù ego-motion khi biên đối diện đo được và còn khớp. Dịch mép vào chỉ làm hẹp hành lang sau khi xác nhận theo `corridor_toward`. Test hợp đồng kiểm mép dạt ra trong khi biên đối diện ổn định. Kiểm lại 032, 085, 086, 090 và 094 trên F26. Chờ hồi quy chính thức.
