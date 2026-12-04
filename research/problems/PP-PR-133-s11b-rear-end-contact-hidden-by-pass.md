# PP-PR-133 Workbench báo PASS khi xe đâm vào xe trước trong S11b

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa evaluator và Workbench, chờ xác nhận chính thức |
| Mở ngày | 2026-12-03 |
| Phạm vi | S11 vòng kín với ACC chạy thử, liên quan PP-SWR-153 |
| Tái hiện | Workbench `20261203-222450-4814d5`, S11 biến thể b, VP-0, seed 1, ACC bật |

## 1. Hiện tượng

Xe trước đứng yên từ 16 đến 24 s. Xe thử chạm đuôi xe trước khoảng 23,65 s và tiếp tục chạy xuyên qua trong mô phỏng. Workbench báo PASS cho cả Quintic và QP. Hồ sơ Workbench trên dùng để truy vết hiện tượng, chờ lượt chạy chính thức để xác nhận.

## 2. Nguyên nhân

- `eval/metrics.py` gọi phép kiểm hai thân xe chồng nhau trong `_score_interventions`. S11b không có đợt LKA hoặc ELK nên hàm thoát trước phép kiểm. Ở các ca đi qua phép kiểm này, `no_impact` được ghi vào `info`.
- Phép kiểm va chạm cấp hệ thống hiện có trong `_score_lane_merge` chỉ áp dụng khi có dữ liệu nhập làn. PP-SWR-153 kiểm việc planner lấy vận tốc và gia tốc từ `LongitudinalPlan`. Báo PASS của planner vì vậy vẫn có thể xuất hiện khi xe va chạm trong bài thử ACC.
- Hiện tượng ACC đổi mục tiêu khi xe trước đứng yên được theo dõi ở [PP-PR-134](PP-PR-134-acc-loses-stopped-lead.md).

## 3. Cách sửa

- Evaluator kiểm giao hình thân xe ở từng mẫu ground truth của ca vòng kín được chấm và có xe khác. Nếu va chạm, ghi lỗi `SIM-VEHICLE-CONTACT` với thời điểm mẫu đầu tiên. Ca nhập làn dùng cùng phép kiểm và giữ mã ADAS-LE-004.
- Workbench báo hệ thống trượt khi bất kỳ bản planner nào có lỗi cấp hệ thống. Kết quả từng planner hiển thị cạnh kết quả hệ thống. Vào tab Điều tra để phát lại tại mốc va chạm.

## 4. Xác nhận

Kiểm thử hồi quy gồm va chạm đuôi xe khi không có LKA/ELK, ca có xe trước giữ khoảng cách, vòng hở và bundle có lỗi cấp hệ thống chỉ ở QP. Chờ lượt chạy chính thức cho S11b trên Quintic, QP và ca đối chứng.
