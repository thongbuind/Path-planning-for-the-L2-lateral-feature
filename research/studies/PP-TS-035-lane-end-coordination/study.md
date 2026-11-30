# PP-TS-035 Phối hợp dọc và ngang khi làn kết thúc

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-27 |
| Khóa ngày | — |
| Quyết định ngày | — |
| Liên quan | ADAS-LE-001 đến 005 (ADAS Function Specification 11.1); PP-SWR-051, 063; PP-PR-099; Simulation Handbook 9.10; Software Qualification Test Specification 5.2 (S42), 8.1 |

## 1. Câu hỏi

- Quyết định cần đưa ra: stand-in nhập làn (`sim/stand_ins/lane_merge.py`) có đạt ADAS-LE-001 đến 005 trên S42 a đến f hay không, so với khi không có stand-in.
- Phạm vi: cấp hệ thống (khối Chức năng ADAS, khối dọc, stand-in). Không phải requirement của planner. Hai planner vẫn chấm trên S42 bằng PP-SWR-051 và PP-SWR-063, kết luận đạt hay trượt của planner không đổi theo study này.
- Vì sao cần: PP-PR-099. Ở S42a (72 km/h), LCC dẫn xe theo làn đang thu hẹp, và nhả LCC không làm xe giảm tốc.

## 2. Phương án

| ID | Phương án | Cách cài | Ghi chú |
|---|---|---|---|
| V0 | Bản trước PP-PR-099: LCC giữ làn và báo `lane_too_narrow`; khối dọc chỉ giới hạn theo độ cong | Tắt stand-in: `lane_merge_preview_m = 0` | Mốc so sánh |
| V1 | Stand-in nhập làn: chọn đường đi và tốc độ theo một kế hoạch, dự trữ quãng dừng khi chờ khoảng trống | Bản trong `sim/stand_ins/lane_merge.py`, bật bằng `lane_merge_preview_m > 0` của kịch bản | Cài trước khi khóa kế hoạch |
| V2 | Chỉ dừng, không đổi làn | Chưa cài | Phương án thật nhưng không chạy: thêm khi người duyệt yêu cầu |

## 3. Cách đánh giá (khóa trong plan.yaml)

| Mục | Nội dung |
|---|---|
| Tiêu chí loại | ADAS-LE-001 đến 005 trên mọi lần chạy của bộ kiểm; mỗi lần chạy đạt hoặc trượt từng ID |
| Điều kiện kèm | Kết luận của planner (PP-SWR-051, 063, 038, 100 đến 102, đọc từ output planner qua interface) không xấu đi so với V0, báo riêng |
| Xếp hạng | Software Qualification Test Specification mục 9; chỉ xét phương án không bị loại. Không có phương án thứ hai thì không xếp hạng |
| Bộ chỉnh | Không có. Stand-in không có tham số chọn bằng study này |
| Bộ kiểm | S42 a đến f, VP-0, seed 1, 2, 3. Thêm a, b, d trên VP-2 và VP-5, seed 1, 2, 3 |
| Ngân sách chỉnh | Không áp dụng |
| Coi như ngang nhau khi | Số lần trượt mỗi ID bằng nhau; a_y và jerk tối đa chênh dưới 0,1 m/s² và 0,5 m/s³ (nhóm tự thống nhất) |

- Ca d (làn đích bị chặn): đạt khi dừng trước giới hạn. Ca e, f: nhập hoặc dừng đều đạt (`merge_expected`). S42a còn mốc nhập xong trước station 243 m của replay cần tái hiện.
- Nhóm sensing loss (mất vạch, mất bản đồ làn) chưa có biến thể S42; không đưa vào kế hoạch này.

## 4. Quy trình ghi nhận

- V1 được cài, và các lần chạy nháp S42 đã được xem, trước khi kế hoạch này được viết. Giá trị `MergeCalibration` (ví dụ 1,5 m/s², 2,5 m/s³, dự phòng 1 m) đặt trong lúc cài, sau khi thấy bản nháp.
- Vì vậy bản nháp không là bằng chứng và không được trích. Bộ kiểm trên không độc lập hoàn toàn với bản nháp (cùng kịch bản S42 a đến f); độc lập ở seed và profile bổ sung.
- Chỉ lần chạy chính thức sau khi khóa (`--record`, cây làm việc sạch) được trích trong tài liệu.
- Ngưỡng ADAS-LE không đổi sau khi xem kết quả. Trượt thì sửa cơ chế chung của stand-in, rồi chạy lại cả bộ.

## 5. Việc cần xong trước khi khóa

- Bộ chạy đã cài: `benchmark/suites/PP-TS-035.yaml` (S42 a đến f trên VP-0; a, b, d trên VP-2 và VP-5; seed 1, 2, 3; chỉ bộ kiểm).
- Cách đặt V0: mục `scenario:` của biến thể trong `plan.yaml`, chỉ nhận khóa `lane_merge_preview_m` (`eval/sweep.py: SCENARIO_KEYS`); khóa khác bị từ chối. V0 đặt `lane_merge_preview_m = 0`, V1 giữ giá trị của kịch bản (180 m). Tên lượt của V0 có hậu tố `{lane_merge_preview_m=0}` nên kết quả hai biến thể không lẫn; manifest ghi `scenario_overrides`, kết quả ghi `scenario` cho từng lượt. Plan có `scenario:` nên hash của `plan.yaml` trong manifest bao gồm nó.
- Evaluator phải chấm ADAS-LE-001 đến 005 trên S42 theo đường và log của lần chạy, kể cả khi stand-in tắt (V0). Việc này do `eval/lane_merge.py` và `eval/metrics.py` đảm nhận, chưa xác nhận xong trong study này; lần chạy chính thức cần xác nhận trước khi khóa. Evaluator báo ADAS-LE theo ID, không dùng `?`.
- Người duyệt đặt `locked` trong `plan.yaml`.

## 6. Lần chạy

| Run ID | Phương án | Ghi chú |
|---|---|---|

## 7. Kết quả

## 8. Đề xuất

## 9. Quyết định

- Người quyết, ngày:
- Chọn:
- Lý do:
- Đưa vào:
- Hồi quy: run ID
