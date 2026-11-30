# PP-PR-073 COMPLETED lệch thời điểm khi lane model nhiễu

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-18 |
| Requirement bị ảnh hưởng | PP-SWR-032, 090 |
| Tái hiện | [20261118-1546-suite-regression-edb02b8](../runs/20261118-1546-suite-regression-edb02b8/report.md) |

## 1. Hiện tượng

S12, F01, G01: PP-SWR-032 trượt 20 lần, PP-SWR-090 trượt 9 lần (có F02 e).

## 2. Nguyên nhân

Giả thuyết, chưa xác nhận bằng trace: điều kiện kết thúc tính trên ước lượng nhiễu nên đứt quãng hoặc đạt sớm hơn trạng thái thật. `T_end_margin` 0,1 s giảm báo sớm nhưng không xử lý được nhiễu.

So với baseline 20261118-1546-suite-regression-edb02b8: PP-SWR-032 từ 18 lên 20 lần, riêng G01 từ 1 lên 6; PP-SWR-090 từ 15 xuống 9. Phần tăng xuất hiện sau khi sửa path và hành lang.

## 3. Cách sửa

Chưa làm. Hướng xem: dung sai có trễ cho điều kiện kết thúc; cần đo lại PP-SWR-032 và 090 cùng lúc.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| 20261118-2030-suite-regression-e3158a5 | Còn trượt, mức MINOR |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | Trong phạm vi: PP-SWR-032 trượt 22 lượt (F01 c 8, G01 6, S12 b 7, S4 d 1), PP-SWR-090 trượt 7 lượt |
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | Trong phạm vi: PP-SWR-032 trượt 176 lượt, PP-SWR-090 trượt 87 lượt (MINOR). Phần thuộc báo cáo khác: S31 đến S33 [PP-PR-107](PP-PR-107-ldc-elk-long-intervention-reversal.md) (032: 85); S28 [PP-PR-098](PP-PR-098-s28-completed-after-curvature-reversal.md) (090: 51); F26 [PP-PR-108](PP-PR-108-f26-unstable-road-edge-elk.md) (032: 9, 090: 2). Còn lại ở báo cáo này: 032 gồm G01 S4c 28, S12 b 21, S12 d 15, F01 và F10 11, S4b a 4, S21 a 2, S34 e 1; 090 gồm S12 d 13, G01 S4c 4, S4b 4, F01, F02, F03 vài lượt, S12 b 2, S20 c 2, S34 d 2, S6 c 1. Chưa tách theo nguyên nhân |

## Quét P4 2026-11-26

Lần quét nháp, seed 11 và 12. `T_end_margin` từ 0,1 lên 0,3 s: trên bộ chỉnh số lượt trượt giảm từ 8 xuống 7, báo sớm (PP-SWR-090) giảm từ 4 xuống 2, báo muộn (PP-SWR-032) tăng từ 2 lên 3. Trên bộ kiểm hai giá trị ngang nhau. Chọn 0,3 s vì ưu tiên an toàn.

2026-11-26: quét lại có ca ghép, đổi sang 0,25 s. Số liệu ở [PP-PR-095](PP-PR-095-g01-s4c-reversal-after-end-margin.md).
