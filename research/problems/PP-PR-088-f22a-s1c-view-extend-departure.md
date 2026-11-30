# PP-PR-088 F22 a trên S1c: xe ra khỏi làn khi tầm nhìn lane model tăng tạm thời

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md): `F22-a-S1c-VP-1-10f2fd4069a6` seed 1 (điểm lấy mẫu, chỉ có trong full) |

## 1. Hiện tượng

- Lỗi: `view_extend` 126 m trên cả bốn vạch, từ 4,0 s, kéo dài 2,0 s. 25 m/s, cua chạm aysmax.
- DLC nhỏ nhất −1,07 m. Độ lệch ngang lớn nhất của xe 1,82 m.
- a_y cần 2,5 m/s², 6 % path sát giới hạn. PP-SWR-100, 101, 102 đạt.

## 2. Nguyên nhân

Chưa phân tích.

Giả thuyết: curve preview (commit `05102d4`) vẫn giữ trạng thái khi chiều dài tầm nhìn đổi đột ngột, nên dùng độ cong tích lũy không còn đúng.

## 3. Cách sửa

Chưa làm. Bước đầu: so với thư viện `9f2f367` trên cùng ca.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | F22 a trên S1c còn trượt PP-SWR-051 (BLOCKER): VP-0 −0,981 m, VP-1 −1,001 m, seed 1; hai lượt F22 a trên S1c khác không trượt. Chưa phân tích nguyên nhân |
