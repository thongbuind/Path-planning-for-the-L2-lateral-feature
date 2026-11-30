# PP-PR-084 S12 d: DLC giảm lại sau LKA trong mưa; S7 a VP-0: khoảng cách tới xe ngược chiều 0,287 m

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-23 |
| Requirement bị ảnh hưởng | PP-SWR-094, 088 |
| Tái hiện | [20261123-1435-suite-regression-9f2f367](../runs/20261123-1435-suite-regression-9f2f367/report.md): `S12-d-VP-*` seed 1 (094 = 0,117 đến 0,133 m, sáu profile); `S7-a-VP-0-ea43d4a89263` seed 1 (088 = 0,287 m) |

## 1. Hiện tượng

- S12 d là S4b d dưới mưa: LKA trong cua R = 250 m, chỉ còn 0,5 m/s² trong giới hạn LKA, nhiễu camera ban đêm. Không có xe làn bên, nên không thuộc phần PP-TS-030 sửa.
- S7 a VP-0 (xe ngược chiều): khoảng cách ngang nhỏ nhất 0,287 m, dưới 0,3 m. Bộ chỉnh của PP-TS-030 có S7 a đạt; ca hồi quy có hash khác (seed nhiễu khác).

Full 5e4f572 (S12 d chạy 10 seed):

- PP-SWR-094 trượt 12 lượt: seed 1 ở cả sáu profile (0,117 đến 0,133 m); seed 7 ở VP-0, 2, 3, 4, 5 (0,101 đến 0,104 m); seed 4 ở VP-1 (0,170 m). Các seed khác đạt.
- PP-SWR-088 trượt 3 ca S7 a: `VP-0-2a44e41e22f2` 0,282 m, `VP-0-ea43d4a89263` 0,287 m, `VP-1-61a8dc2dcbb6` 0,265 m.

## 2. Nguyên nhân

Phân tích 2026-11-26 bằng lần chạy nháp.

**S7 a.** Lỗi ở bước chọn path can thiệp của planner.

- Bước chọn chỉ chấm candidate trên 3 s của path. Đoạn về nhanh `T_return_object` = 1,5 s từ đỉnh vượt giới hạn jerk của ELK.
- Mọi candidate để đoạn này lọt vào 3 s đều bị phạt. Candidate đầu tiên không bị phạt có thời lượng hãm 3,0 s, tức đẩy đoạn về ra ngoài tầm.
- Xe đi thêm về phía xe ngược chiều: đỉnh lệch 1,35 m thay vì khoảng 1,15 m.

**S12 d.** Gốc ở định nghĩa Điều kiện kết thúc, xem [PP-PR-093](PP-PR-093-end-condition-heading-in-curves.md).

## 3. Cách sửa

**S7 a.** Đoạn về nhanh được kéo dài theo bước `intervention_T_step` cho tới khi nằm trong giới hạn jerk, không quá `T_return` (`planner/src/intervention.c`). Thêm unit test trong `tests/planner/c/test_intervention.c`, trượt trên code cũ.

Lưu ý khi đọc kết quả: xe rời phía xe ngược chiều sớm hơn nên khối ADAS chạy thử rút yêu cầu ELK trước khi hai xe ngang hàng. Khi đó PP-SWR-088 là không áp dụng. Khoảng hở đo trên cả lần chạy tăng từ 0,27 đến 0,29 m lên hơn 2 m ở hai ca đã đo; một phần do xe còn trôi sau khi bị rút.

**S12 d.** Chưa làm; chờ quyết định ở PP-PR-093.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md) | S12 d trượt PP-SWR-094 12 lượt; S7 a trượt PP-SWR-088 3 lượt |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | S12 d đạt PP-SWR-094 ở 12/12 lượt. S7 a: PP-SWR-088 đạt ở 2 lượt được chấm, khoảng hở nhỏ nhất 0,90 m (trước 0,29 m); 7 lượt còn lại không áp dụng, như trước khi sửa |
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | S12 d: PP-SWR-094 trượt 1 lượt (seed 4, VP-1, 0,170 m, cùng lượt như ở 5e4f572); S12 c: 094 trượt 1 lượt (seed 3, VP-2, 0,135 m). Cả hai là BLOCKER (PP-SWR-094) |
