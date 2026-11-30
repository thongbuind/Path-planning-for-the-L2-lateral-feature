# PP-PR-109 PP-SWR-066: độ dời tránh xe lớn thấp hơn 0,08 m ở S36 a, b, c và cao hơn 0,12 m ở S38 d

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (planner, với S38 d có thể là phạm vi chấm) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-066 (MINOR) 12 lượt; liên quan [PP-SWR-065](PP-PR-096-s3bb-opposite-car-offset-peak.md) |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `S36-b-VP-1-338d92e23079` (0,0647 m), `S36-a-VP-1-06c49cd7bc52` (0,0798 m), `S38-d-VP-4-32d55e43d9f8` (0,1389 m), seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

PP-SWR-066 có hai vế: độ dời lớn nhất 0–1 s ≤ 0,12 m, và độ lệch trung bình 0–1 s về phía xa xe lớn ≥ 0,08 m khi đủ khoảng trống. 0,10 m là số mentor, dung sai 0,02 m do nhóm tự thống nhất.

| Ca | Lượt trượt | Vế trượt | Giá trị [m] |
|---|---|---|---|
| S36 a | 1 (VP-1) | ≥ 0,08 | 0,0798 |
| S36 b | 5 (VP-0 đến VP-4) | ≥ 0,08 | 0,0647 đến 0,0778 |
| S36 c | 1 (VP-1) | ≥ 0,08 | 0,0798 |
| S38 d | 5 (VP-0, 2, 3, 4, 5) | ≤ 0,12 | 0,1213 đến 0,1389 |

Lưu ý phạm vi: Software Requirements Specification ghi 066 kiểm bằng S36 (a, b, c) và S38 (a, b). S38 d không có trong danh sách đó nhưng ở 8151e17 vẫn nằm trong phạm vi chấm.

## 2. Nguyên nhân

Chưa phân tích.

- S36 a, c ở VP-1 thấp hơn ngưỡng 0,0002 m. Giá trị hiển thị làm tròn thành 0,080.
- S36 b (cua R = 500 m) thấp hơn nhiều hơn ở VP-1 (0,0647).
- S38 d: xe tải ngược chiều ôm cua R = 250 m, lấn 0,4 m. Chưa có giả thuyết về nguyên nhân dời vượt 0,12 m.
- Giả thuyết cho phạm vi S38 d: commit c7986d4 đổi cách tính phạm vi theo danh sách anchor trong SRS (`tests/eval/test_scope.py`), có thể loại 066 khỏi S38 d. Chưa chạy lại: chờ lần chạy chính thức.

## 3. Cách sửa

Chưa làm. Dung sai 0,02 m là số do nhóm thống nhất, không đổi sau khi thấy kết quả. Bước kiểm: MCAP của `S36-b-VP-1` đọc độ dời path theo từng chu kỳ trong đoạn 0–1 s của pha ngang hàng.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | 066: 12 lượt (S36 7, S38 d 5) |
