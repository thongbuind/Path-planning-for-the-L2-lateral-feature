# PP-PR-136 Phân loại cảnh báo MISRA của Quintic và QP

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở. Đã chạy công cụ cho cả hai bản, chờ phân loại và duyệt sai lệch |
| Mở ngày | 2026-12-03 |
| Tiêu chí | Cổng mã planner và PP-ADR-013 |
| Công cụ | Cppcheck 2.22.0, tùy chọn `--dump`, add-on `misra.py`, chỉ quét `src/` |

| Planner | Mã nguồn | Calibration | Cảnh báo thô | Số rule được báo | Rule 10.8 |
|---|---|---|---:|---:|---:|
| Quintic | `c01baaceef34` | `a8b5ecf12d3c` | 843 | 18 | 38 |
| QP | `02d722d402a0` | `e2b34cfd0710` | 1.038 | 19 | 96 |

Cppcheck thường quy đạt trên cả hai bản. Add-on MISRA báo 385 vị trí rule 7.3 ở Quintic và 451 ở QP. Kiểm tra mẫu tại `normalized_error` cho thấy báo nhầm tên tham số `cal` thành hậu tố literal. Các vị trí còn lại cần đối chiếu theo rule và mã sản phẩm. Kiểm trước các phép chuyển kiểu của QP và các phép chuyển từ số thực sang ABI chung. Ghi lý do cho các sai lệch được chấp nhận theo PP-ADR-013.
