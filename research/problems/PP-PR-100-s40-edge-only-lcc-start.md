# PP-PR-100 S40a thiếu path và không vào LCC khi khởi động trên đường chỉ có mép

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa, SIL cục bộ đạt, chờ hồi quy chính thức |
| Mở ngày | 2026-11-28 |
| Requirement bị ảnh hưởng | PP-SWR-147, 148; ADAS Function Specification mục 7 |
| Tái hiện cục bộ | Workbench `20261128-142024-959fa4` và `20261128-141953-d399b9`, S40a, VP-0, seed 1, `c7986d4` |

## 1. Hiện tượng

- Frame LaneModel đầu tiên dùng để chấm ở 0,158 s có hai mép đường tại ±1,75 m và không có vạch. Bộ chấm ghi 554 chu kỳ vi phạm PP-SWR-147, ngưỡng 0. Hai lần chạy có cùng behavior checksum.
- `trace.mcap` ghi 560 trạng thái LCC với `path_valid = false` và `lcc_mode = NONE`. Cả 559 message FunctionRequests ghi được đều có LCC ở `STANDBY`. Kịch bản đặt mốc yêu cầu HWA ở 0,5 s. `lcc_requested_cycles = 540` đếm từ mốc này theo cấu hình kịch bản.

## 2. Nguyên nhân

- T2 chỉ khởi tạo `width_valid` từ cặp L1/R1 đủ tin, rồi học khoảng cách từ từng biên khác tới tâm đã đo. Khi khởi động trên đường chỉ có mép, điều kiện `may_infer` thiếu `width_valid` và từng mép cũng thiếu `offset_valid`. T2 thiếu reference line để tạo path hoặc COAST. [Reference line](../../planner/src/reference_line.c#L389)
- Cổng vào HWA của khối Chức năng ADAS chạy thử cần cả L1/R1 để tính DLC, lệch tâm và lệch hướng. Khi thiếu hai vạch, cổng giữ `STANDBY` trong lúc chờ và từ chối sau cửa sổ 0,5 s. Đây là đường xử lý riêng của simulator. [HWA entry gate](../../sim/stand_ins/hwa_entry_gate.py#L38)
- Kiểm tra cô lập với đúng thư viện LCC của run, đối chiếu bằng SHA-256. Với hai mép ±1,75 m và `REQUEST` cấp trực tiếp, planner vẫn trả `false/NONE`. Khi bổ sung L1/R1 cùng hình học, planner trả `true/LANE`. Kiểm tra riêng cổng HWA cho kết quả `STANDBY` rồi từ chối với dữ liệu chỉ có mép, và cho qua `REQUEST` khi có L1/R1.

## 3. Cách sửa

- LCC dựng reference line `INFERRED` từ trung tuyến hai mép đủ tin và nhất quán, khi không có L2/R2 đủ tin và vùng quan sát chung phủ trục trước. Bề rộng theo pháp tuyến phải trong ODD và khớp `LaneModel.lane_width` nguồn MEASURED. Bộ nhớ bề rộng và offset vẫn học từ L1/R1. Suy tâm từ một mép đơn vẫn cần offset đã học.
- Cổng vào HWA chạy thử dùng LaneModel để tính DLC, lệch tâm và lệch hướng trên hành lang hai mép nếu cả L1/R1 đều LOST và cặp mép thoả E1 đến E8 ở ADAS Function Specification mục 7. Cổng áp các ngưỡng kích hoạt hiện hành.
- Ghi chú 2026-11-30: ban đầu cổng lặp gần như nguyên phép kiểm hình học của T2 (cùng điểm lấy mẫu, công thức dung sai và epsilon 1e-6), nên một sai sót có thể nằm ở cả hai phía. Quy tắc nay viết từ hazard và LaneModel ở ADAS Function Specification mục 7 (phiên bản 1.12) và cổng viết lại từ văn bản đó; Software Qualification Test Specification 4.8 trỏ về mục 7, không trỏ về T2.

## 4. Xác nhận

- SIL cục bộ với VP-0, seed 1, ngày 2026-11-28. S40a–d có 0 vi phạm PP-SWR-147, LCC vào `INFERRED` ở 0,533 s và đạt PP-SWR-051, 100 đến 102. S1c và S1a + F21a đạt. Bundle trong `build/pp-pr-100/verified/`, lần lượt `20261128-143227-55063f`, `20261128-143235-0e7f38`, `20261128-143241-0c7d7b`, `20261128-143248-0b68da`, `20261128-143256-d40c33` và `20261128-143347-2633d1`.
- Unit test kiểm trường hợp một mép, bề rộng cặp mép không khớp, vùng quan sát chung không phủ trục trước và bề rộng nhớ. Đạt 19/19 test C và 89/89 test Python trong `tests/planner` và `tests/sim/stand_ins`.
- Các run ID và số test ở trên ứng với cổng cũ. Cổng viết lại ngày 2026-11-30 (test cổng 9 ca, đủ ca ở ADAS Function Specification mục 7) cần hồi quy chính thức trên baseline đã commit.
