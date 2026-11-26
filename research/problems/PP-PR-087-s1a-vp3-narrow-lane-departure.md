# PP-PR-087 S1 a lấy mẫu (VP-3, làn 3,06 m, cua R = 273 m): xe ra khỏi làn

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md): `S1-a-VP-3-3794440fa360` seed 1 (điểm Latin hypercube, chỉ có trong full) |

## 1. Hiện tượng

- DLC nhỏ nhất −1,15 m. Độ lệch ngang lớn nhất của xe 1,54 m.
- Điểm lấy mẫu: 25,19 m/s, làn 3,06 m, `curvature_scale` 3,67 (R = 273 m, a_y cần 2,33 m/s²). Mô tả trong file ca vẫn ghi R = 1000 m của neo.
- Khoảng trống mỗi bên 0,43 m. HWA lái suốt sau yêu cầu.
- PP-SWR-100, 101, 102 đạt.
- Các ca S1 a khác đều đạt PP-SWR-051; ca thấp kế tiếp có DLC +0,003 m.

## 2. Nguyên nhân

Chưa phân tích.

Giả thuyết: cùng nhóm giảm DLC khi a_y gần aysmax sau commit `05102d4` (curve preview, cruise speed ở T10). Ở các ca có cùng `case_hash` với [9f2f367](../runs/20261123-1435-suite-regression-9f2f367/report.md), DLC trên đường chủ S1c giảm trung bình 0,15 m, S1 c danh định giảm 0,24 m. Ca này không có trong 9f2f367 nên chưa so trực tiếp được.

## 3. Cách sửa

Chưa làm. Bước đầu: chạy lại ca này với thư viện `9f2f367` để tách hồi quy khỏi lỗi có sẵn.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
