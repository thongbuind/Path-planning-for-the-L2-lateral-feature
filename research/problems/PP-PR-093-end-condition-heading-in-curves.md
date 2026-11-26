# PP-PR-093 Điều kiện kết thúc không thể thoả ở cua gắt vì đo góc thân xe

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa theo PP-TS-032; còn PP-SWR-090 ở S12 d |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | Định nghĩa Điều kiện kết thúc (Software Requirements Specification mục 4); PP-SWR-032, 090, 094 |
| Tái hiện | `S12-d-VP-0-aa6a4007e24f` seed 1, bộ sinh ca full của [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md). Số liệu dưới đây là lần chạy nháp, cây làm việc chưa commit |

## 1. Hiện tượng

- LKA ở cua R = 250 m, 25 m/s, dưới mưa. Xe về gần tâm từ khoảng 9 s nhưng LKA còn ACTIVE tới khi bị rút ở 17 s.
- Ở các chu kỳ xe cách tâm không quá 2·`d_end`, đo trên trạng thái thật:

| Điều kiện | Số chu kỳ không thoả trên 346 |
|---|---|
| DLC ≥ 0 | 0 |
| Lệch tâm ≤ `d_end` | 22 |
| v_lat ≤ `v_lat_end` | 17 |
| Góc thân xe so với làn ≤ `heading_end` (0,5°) | 346 |
| a_y thêm vào ≤ `ay_add_end` | 31 |

- Trung vị trị tuyệt đối của góc thân xe: 1,08°. Của hướng chuyển động cầu sau: 0,12°.
- Cua rộng hơn (S4b a, R = 750 đến 1000 m): góc thân xe trung vị khoảng 0,38°, dưới ngưỡng nhưng vẫn có chu kỳ trượt.

## 2. Nguyên nhân

Trong cua ổn định, thân xe lệch hướng làn một góc bằng góc trượt cầu sau, kể cả khi xe bám đúng làn. Góc này tăng theo a_y. Điều kiện kết thúc đo góc thân xe, nên ở cua gắt không bao giờ thoả.

Hệ quả:

- Không planner nào báo `COMPLETED` hợp lệ ở cua đủ gắt.
- Lần can thiệp kéo dài. Nhiễu camera ban đêm làm xe dao động khoảng ±0,07 m quanh tâm, DLC giảm quá 0,1 m so với đỉnh: PP-SWR-094 trượt ở S12 d (12 lượt trong full 5e4f572).
- Có thể là một phần của [PP-PR-020](PP-PR-020-completion-mismatch-on-curves-and-edges.md). Chưa kiểm.

## 3. Cách sửa

Quyết định A ở [PP-TS-032](../studies/PP-TS-032-end-condition-heading/study.md).

| ID | Phương án | Ghi chú |
|---|---|---|
| A | Định nghĩa Điều kiện kết thúc dùng hướng chuyển động (hướng vận tốc cầu sau) thay cho góc thân xe | Đúng mục đích "xe đi song song làn". Planner và bên chấm đổi theo |
| B | Nới `heading_end` | Phụ thuộc vehicle profile và a_y. Nới đủ cho cua gắt thì quá lỏng trên đường thẳng |

Đề xuất A.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Lần chạy nháp 2026-11-26, cây làm việc chưa commit | S12 d: PP-SWR-094 đạt. Khi can thiệp kết thúc được thì lộ PP-SWR-090: planner báo COMPLETED trước khi trạng thái thật thoả, do sai số ước lượng dưới mưa ([PP-PR-020](PP-PR-020-completion-mismatch-on-curves-and-edges.md), [PP-PR-073](PP-PR-073-completed-under-noise.md)) |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | S12 d đạt PP-SWR-094 12/12. PP-SWR-090 còn báo sớm ở 5/12 lượt S12 d, ngoài phạm vi chấm của ca |
