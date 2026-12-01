# PP-TS-036 T5 và yaw rate làm phép đo độ cong đường

| Mục | Nội dung |
|---|---|
| Trạng thái | Người phụ trách đã chốt V6 trước khi chạy chính thức; kế hoạch chưa khóa, kết quả chờ xác nhận |
| Mở ngày | 2026-12-01 |
| Khóa ngày | — |
| Quyết định ngày | 2026-12-01 (PP-ADR-022) |
| Liên quan | PP-PR-118; PP-SWR-050, 051, 100 đến 102, 125; Software Detailed Design mục 8 (T5) |

## 1. Câu hỏi

- Quyết định cần đưa ra: T5 có dùng κ = r/v làm phép đo độ cong **của đường** tại s = 0 không, và trong điều kiện nào.
- Vì sao cần: PP-PR-118. Khi camera không thấy gần xe và phương sai c3 lớn, xe lắc quanh tâm làn.
- r/v là độ cong chuyển động của xe. Nó bằng độ cong của đường chỉ khi hướng xe so với làn không đổi. Lúc xe đang lái về tâm làn, sai khác này kéo dài nhiều chu kỳ, nên không phải nhiễu độc lập như bộ lọc giả định.
- Ảnh hưởng: T5 thay c2, c3 của reference line và của bộ nhớ dùng cho COAST và cho chu kỳ sau. Hai planner dùng chung `pp_core`.

### Tham khảo

| Nguồn | Nội dung dùng | Cách dùng trong study |
|---|---|---|
| [Elster và Henrysson, Chalmers, 2026](https://odr.chalmers.se/bitstreams/c6bde380-3042-4d1f-9607-231b8c0d2f19/download), (5.2) đến (5.5) | Tốc độ và yaw rate là đầu vào biết trước. Hướng trừ phần hướng xe đã đổi; độ cong lấy từ đường tại quãng đã đi | Cơ sở của V1 |
| [Hammarstrand và cộng sự, 2016](https://publications.lib.chalmers.se/records/fulltext/232441/local_232441.pdf), mục IV.A, (21) | Cùng cách chia: chuyển động xe là đầu vào, độ cong lấy từ đường | Cơ sở của V1 |
| [openpilot v0.8.13, `lane_planner.py`](https://raw.githubusercontent.com/commaai/openpilot/v0.8.13/selfdrive/controls/lib/lane_planner.py) và [`lateral_planner.py`](https://raw.githubusercontent.com/commaai/openpilot/v0.8.13/selfdrive/controls/lib/lateral_planner.py), MIT | Trộn hai vạch theo xác suất và độ lệch chuẩn; không có yaw rate | Tham khảo, không chép mã |
| [Apollo v5.5.0, `navigation_lane.cc`](https://raw.githubusercontent.com/ApolloAuto/apollo/v5.5.0/modules/map/relative_map/navigation_lane.cc), Apache 2.0 | Trộn c1 đến c3 theo chất lượng vạch; không có yaw rate | Tham khảo, không chép mã |

- Nguồn mở chỉ xét các file trên, ở phiên bản ghi trên, không phải toàn bộ dự án.
- Các nguồn này ủng hộ cách chia vai trò của yaw rate, không chứng minh V1 tốt trên planner này.

## 2. Phương án

| ID | Phương án | Cách cài | Ghi chú |
|---|---|---|---|
| V0 | Bản hiện tại: r/v là phép đo tại s = 0 ở mọi chu kỳ khi v > 5 m/s | — | Mốc so sánh |
| V1 | Không dùng r/v làm phép đo | `PP_T5_YAW=off` | T1 vẫn bù xoay và T5 vẫn dời κ theo quãng đi. Rủi ro: vào cua chậm hơn khi camera kém |
| V2 | Chỉ dùng r/v khi camera cũng đo được s = 0 | `PP_T5_YAW=near_view` | Không thêm ngưỡng. Vẫn còn r/v khi camera thấy gần xe |
| V3 | Giảm trọng số r/v | `sigma_r: 0.005` | Cận trên dải quét ở Software Detailed Design mục 15. Vẫn giả định nhiễu độc lập |
| V4 | Giữ r/v; khi vùng thấy bắt đầu cách xe thì bù c0, c1 để giữ vị trí và hướng tại điểm neo | `PP_T5_ANCHOR=ON` | Ý tưởng có sẵn trong code, đang tắt |
| V5 | V1 và V4 | `PP_T5_YAW=off`, `PP_T5_ANCHOR=ON` | Tách ảnh hưởng của hai thay đổi |

- Mỗi phương án là một bản build. Mặc định của cmake là V0. Bản giao không có nhánh chọn lúc chạy.
- Bước 8 xóa lựa chọn cmake và phần code của phương án bị loại.
- Chưa có phương án: đưa hướng xe vào state của T5 (state chung cho lệch ngang, hướng và độ cong, như hai nguồn đầu). Đây là thay kiến trúc T2 và T5. Chỉ mở thêm khi V1 đến V5 không đạt.

### Bổ sung V6 (2026-12-01)

- V6 (`PP_ROAD_ESTIMATOR=ON`) là bộ ước lượng chung, theo hướng của PP-TS-005 V3 và PP-TS-028 V3. V6 được thêm sau khi đã xem kết quả nháp của V0 đến V5. V6 dùng ô 4 m, khác ô 2 m trong kế hoạch PP-TS-005.
- Mọi phương án dùng chung các sửa đổi T2, T4 và `curve_preview` ở PP-PR-121, 122, 124, 125, 127. Vì vậy phải chạy lại V0 đến V6 trên cùng bộ ca.
- Quy tắc cờ loe được sửa sau khi xem S44f, S44h và S43a với tầm nhìn từ 6 m. Các ca này không phải kiểm chứng độc lập cho quy tắc đó.
- Kết quả S44 thay đổi theo seed. Cần xem lại số seed trước khi khóa kế hoạch. Nếu đổi thì áp cho mọi phương án.
- Giới hạn còn mở: PP-PR-126, 128, 129.

## 3. Cách đánh giá (khóa trong plan.yaml)

| Mục | Nội dung |
|---|---|
| Tiêu chí loại 1 | Có lượt (kịch bản, seed) mà V0 đạt một requirement trong phạm vi suite còn phương án trượt |
| Tiêu chí loại 2 | Ở một trong các ca W1 đến W4, dao động nửa sau lớn hơn V0 |
| Xếp hạng | Số requirement trượt, rồi Software Qualification Test Specification mục 9. Báo cả lượt tốt lên và xấu đi |
| Bộ chỉnh | Không có; không phương án nào được chỉnh tham số theo kết quả |
| Bộ kiểm | `benchmark/suites/PP-TS-036.yaml`, 64 lượt, seed 1 và 2 |
| Ngân sách chỉnh | 0 |
| Coi như ngang nhau khi | Chênh dưới 0,005 m ở PP-SWR-050 và 0,01 m ở PP-SWR-051 (như PP-TS-020) |

### Vì sao chọn các lượt này

| Nhóm | Điều cần phát hiện |
|---|---|
| S44 a đến h; e, f, h trên VP-1, VP-5 | Nơi phát hiện hiện tượng; xe khác nhau có phản hồi khác nhau |
| S1 a, c, d, f, g; d trên VP-1, VP-5 | Bỏ yaw có làm xe theo cua chậm hơn không, kể cả sát aysmax và chữ S |
| S41 a, b, f, g; S43 a, d | Cua gắt, tầm nhìn 25 đến 40 m. S43 chạy 20 km/h, sát ngưỡng 5 m/s của yaw |
| S2 b, S1 d, S41 a, S43 a, S4 c với vùng thấy từ 6 m | Vùng gần bị khuất trên đường thẳng, trong cua và khi LKA can thiệp |
| S1 d với trễ yaw 200 ms, trễ camera 200 ms | Sai thời điểm giữa yaw và camera khi độ cong đổi dấu |
| F01, F03, F04, F06, F10, F21, F22, F28 | Nhiễu, nhầm vạch, độ cong sai, mất vạch, mất chuỗi frame, tầm nhìn giảm. F06 kiểm khả năng dựa vào yaw để chặn độ cong sai (PP-SWR-125) |
| S40, S19, S2, S3, S37, S14 | Chỉ còn mép đường, làn hẹp hoặc hẹp dần, bật lúc lệch tâm, dời tâm vì xe lớn, ràng buộc với khối dọc |
| S4, S5, S20; S22, S44 i | LKA và ELK; FOLLOW. Dùng chung `pp_core` hoặc reference line |

### Ca chẩn đoán dao động

SQTS chưa có ngưỡng dao động, nên phần này chỉ so với V0. Không đặt ngưỡng đạt hay trượt sau khi xem kết quả. Đo trên d của tâm trục sau so với tim đường: biên độ đỉnh–đỉnh ở nửa đầu và nửa sau ca, độ lệch tối đa. W1 đến W4 phải còn LCC ở LANE. VP-0, seed 1.

| ID | Điều kiện |
|---|---|
| W1 | S44h, xuất phát ở s = 385 m, lệch trái thêm 0,3 m, 16 s |
| W2 | S44h, xuất phát ở s = 100 m, lệch trái thêm 0,3 m, 16 s |
| W3 | S2b ở 30 km/h, camera thấy 6–25 m, σ(c3) ít nhất 5e-5 1/m², 30 s |
| W4 | S44h kéo dài tới 32 s |
| W5 | Như W3, camera thấy 0–25 m. Ca đối chứng |
| W6 | S41a, camera thấy 6–25 m, σ(c3) ít nhất 5e-5 1/m². Bỏ yaw dễ bất lợi nhất ở đây |
| W7 | S1d, camera thấy 6–80 m, σ(c3) ít nhất 5e-5 1/m² |

- W1 đến W7 thay đổi đầu vào của kịch bản bằng script nháp, chưa có trong benchmark, nên `eval.study` chưa chạy được. Trước khi khóa cần chọn: thêm điều kiện này vào benchmark, hoặc bỏ tiêu chí loại 2 khỏi kết luận chính thức.
- Giới hạn độc lập: W1 đến W5 lấy từ chẩn đoán PP-PR-118, đã biết kết quả của V0. Đã chạy nháp S44 a đến h với V0 khi sửa PP-PR-117. W6, W7 và các nhóm khác được chọn trước khi chạy phương án nào. Các phương án cố định trước khi chạy, không chỉnh theo ca nào.

## 4. Lần chạy

| Run ID | Phương án | Ghi chú |
|---|---|---|

## 5. Kết quả

## 6. Đề xuất

## 7. Quyết định

- Người quyết, ngày:
- Chọn:
- Lý do:
- Đưa vào: PP-ADR-…, SDD mục 8, calibration, SQTS
- Hồi quy: run ID
