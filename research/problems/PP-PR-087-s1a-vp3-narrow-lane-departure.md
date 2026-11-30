# PP-PR-087 S1 a lấy mẫu (VP-3, làn 3,06 m, cua R = 273 m): xe ra khỏi làn

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa; xác nhận ở 8151e17 cho PP-SWR-051 (PP-SWR-071 còn 0,151 m, xem [PP-PR-110](PP-PR-110-s1a-sampled-curve-071-last-second.md)) |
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

Lần chạy nháp 2026-11-26, build planner ở commit `9c5890b` (trước), `05102d4`, và bản tắt từng cơ chế.

| Bản | DLC nhỏ nhất [m] |
|---|---|
| `9c5890b` | +0,38 |
| `05102d4` | −1,15 |
| Bản dở, tắt curve preview support | +0,38 |

Curve preview support ép path giữ độ cong tối thiểu theo cua xem trước, kể cả khi xe đang lệch vào trong cua và cua còn trong giới hạn. Path không quay về tâm được. Cùng cơ chế làm S14 e trượt ([PP-PR-004](PP-PR-004-s14-s-bend.md)).

## 3. Cách sửa

Không ép thêm độ cong khi xe lệch vào trong cua quá `recenter_done` và a_y cần tại xe không vượt aysmax (`pp_curve_preview_may_support`). Thêm unit test trong `tests/planner/c/test_quintic_preview.c`.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Lần chạy nháp 2026-11-26, cây làm việc chưa commit | DLC +0,15 m |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | Ca lấy mẫu này chỉ có trong full, chưa xác nhận |
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | `S1-a-VP-3-3794440fa360` (seed 1): PP-SWR-051 đạt, DLC nhỏ nhất +0,1475 m (trước −1,15 m); PP-SWR-071 = 0,151 m (> 0,10 m) |
