# Software Qualification Test Specification

| Mục | Nội dung |
|---|---|
| Mã tài liệu | `PP-SQTS` |
| Phiên bản | 1.76 |
| Trạng thái | BL1 |
| Tác giả | thongbui |
| Người review | thongbui |
| Cập nhật | 2026-12-02 |

## 1. Purpose and scope {#test-scope}

- **Mục đích.** Quy định cách kiểm chứng hai path planner (LCC planner, LKA/ELK planner): môi trường giả lập, test case, fault injection, tiêu chí đạt, mức nghiêm trọng, chỉ số, cách chọn calibration, so sánh kỹ thuật và so sánh giữa các planner.
- **Nội dung thêm.** Conformance của planner với contract gọi hàm; kiểm chính bên chấm bằng planner mồi.
- **Phạm vi.** Kiểm thử hộp đen dựa trên Software Requirements Specification (mục 3–12) và kiểm unit, tích hợp unit dựa trên Software Detailed Design (mục 13–16). Benchmark chấm requirement đạt hoặc trượt, đo và xếp hạng performance target, và đánh giá flexibility trên nhiều xe.
- **Ngoài phạm vi.** Kiểm thử trên xe thật. Benchmark chạy trên simulator.

## 2. References {#test-references}

| Tài liệu | Dùng cho |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=vi) | Requirement, performance target, ODD; cột Kiểm chứng là nguồn truy vết |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=vi) | Interface duy nhất mà bên test được quan sát |
| [ADAS Function Specification](report.html?doc=adas-function-specification&lang=vi) | Ngưỡng của khối Chức năng ADAS chạy thử |
| Đề bài G1 | Bộ tối thiểu 3 kịch bản × 5 trạng thái lỗi; các chỉ số so sánh kỹ thuật |
| Euro NCAP LSS Test Protocol v4.3 | Tốc độ thử 72 km/h, trôi bằng cung R = 1200 m, v_lat 0,2–0,6 m/s |
| [Euro NCAP Lane Departure Collisions v1.2](https://cdn.euroncap.com/cars/assets/Euro_NCAP_Protocol_Crash_Avoidance_Lane_Departure_Collisions_v1_2_4c2613beca.pdf) (07/2026); [Technical Bulletin CA 002 v1.2](https://cdn.euroncap.com/cars/assets/CA_002_Verification_conditions_for_robustness_layers_v1_2_c869a942dd.pdf) | Xe mục tiêu ô tô, xe máy, lưới S31–S34 (mục 5.1); chỉ số lái (mục 8.2) |
| Bosch SMI230 (bản giới thiệu sản phẩm 2018) | Mức nhiễu và bias IMU |
| ISO 15622:2018 | ACC chạy thử |
| UN R79 Annex 8; UN R171 Annex 4; EU 2021/646 Annex I Part 2; Euro NCAP Assessment Protocol SA v10.4.1 | Bài thử của văn bản (mục 5.1). Bản đã tải: `docs/reference/standards/` |
| Euro NCAP Assessment Protocol SA v10.4.1, mục 4.3.2, 4.3.3.6 | Điểm LSS (mục 9.2) |
| ISO 21448:2022 | Giới hạn của kết luận: còn tình huống nguy hiểm chưa biết (mục 3, 8.4) |
| ISO 26262-8:2018, mục 11 | Độ tin cậy của công cụ phần mềm: kiểm bên chấm (mục 12) |
| Menzel, Bagschik, Maurer, Scenarios for Development, Test and Validation of Automated Vehicles, IEEE IV 2018 (PEGASUS) | Ba tầng kịch bản: chức năng, logic, cụ thể (mục 5.2) |
| ASAM OpenSCENARIO XML 1.x, ASAM OpenDRIVE 1.x | Định dạng kịch bản logic và đường (mục 5.2) |

## 3. Benchmark principles {#test-principles}

- **Độc lập.** Bên test chỉ quan sát planner qua Interface Control Document (input, output, thời gian tính). Không đọc biến nội bộ, không dựa vào cơ chế hay ngưỡng bên trong planner. Planner không đọc tên kịch bản, ground truth, seed hay cấu hình của test.
- **Định trước.** Kịch bản, seed, tiêu chí và thứ tự xếp hạng chốt trước khi chạy. Đổi thì ghi lý do và chạy lại cho mọi kỹ thuật.
- **Chỉnh và chấm tách riêng.** Chọn calibration trên bộ chỉnh; điểm chính thức trên bộ kiểm (seed khác, một số kịch bản không dùng lúc chỉnh). Mỗi kỹ thuật cùng ngân sách công sức chỉnh.
- **Không đối phó bài thi.** Ca mới chỉ thêm ở phía test. Ca trượt thì sửa cơ chế chung của planner rồi chạy lại cả bộ.
- **Báo cáo đủ và tái lập được.** Báo cáo mọi kịch bản và seed, kể cả ca xấu nhất; mỗi kết quả kèm phiên bản code, file kịch bản, seed.
- **Ưu tiên.** An toàn, rồi quy định, rồi cảm nhận người lái, sau cùng là thời gian tính. Đo trên chuyển động thật của xe so với làn thật.
- **Giới hạn của kết luận.** Benchmark chứng minh được planner không đạt. Kết luận Đạt chỉ có nghĩa trong phạm vi đã thử, không phải bằng chứng an toàn (ISO 21448).
- **Học qua kết quả.** Planner và bên test học từ nhau qua kết quả, problem report, log và requirement. Không qua phần bên trong của phía kia.

## 4. Test environment {#simulation-design}

Mục này ghi cấu hình simulator dùng cho phép thử. Giả định, miền dùng, nguồn tham số, verification và trạng thái validation của từng model nằm ở mục 9 của Simulation Handbook (`docs/vi/simulation-handbook.md`).

### 4.1 Cách chạy {#benchmark-run}

| Mục | Quy định |
|---|---|
| Chế độ chấm điểm | Tất định, một tiến trình, bước 1 ms. Cùng seed thì cùng kết quả. Chỉ số chính thức lấy từ chế độ này |
| Chế độ thời gian thực | Chưa triển khai. Kiểm tích hợp dùng chế độ chấm điểm; không kiểm jitter của hệ điều hành |
| Vòng hở | Xe đi theo quỹ đạo định sẵn, không theo path; đo chất lượng path |
| Vòng kín | Path qua Lateral Controller và EPS chạy thử vào mô hình xe. Khối chạy thử cố định cho mọi kỹ thuật |
| Độ mượt | Luôn tính trên output của planner, kể cả ở vòng kín |
| Khối Chức năng ADAS chạy thử | Chế độ B dùng tín hiệu lý tưởng từ ground truth để chấm planner. Chế độ A dùng message nhận được để so thời điểm kích hoạt. Ca kiểm chuyển chức năng và yêu cầu muộn có thể dùng chuỗi FunctionRequests định sẵn. Mục 4.8 |
| Hai planner và arbitrator chạy thử | Mỗi lượt nạp hai thư viện (`pp_lcc_`, `pp_lkaelk_`) thành hai instance riêng, chấm từng planner theo requirement của nó. Arbitrator chạy thử chọn Trajectory của LKA/ELK planner khi `active_function` khác NONE và `Trajectory.header.valid = true`, ngược lại của LCC planner (PP-ASM-022); cố định cho mọi phiên bản planner. Vòng kín lái theo path được chọn |
| Mốc không nhiễu | Mỗi kịch bản có bản không nhiễu để tách lỗi thuật toán khỏi ảnh hưởng của nhiễu |
| IMU | Kịch bản chính dùng IMU sạch (mentor); nhiễu và bias IMU là fault injection |
| Tần số | Planner và khối Chức năng ADAS 40 Hz; tín hiệu xe theo signal list (mentor) |
| Seed | Một seed chính mỗi lần chạy, tách luồng cho từng kênh. Số seed của ô có nhiễu theo bộ chạy (mục 5.2) |
| Log | Một file MCAP cho mỗi lần chạy có trượt trong phạm vi; lần chạy một ca (`eval.runner`) luôn có. Lần chạy đạt tái lập từ manifest (lệnh, commit, thư viện, seed). Xem bằng Foxglove |
| Môi trường của ca | Ca có thể đặt μ mặt đường, trễ EPS thật, hệ số nhiễu ObjectList, trễ camera (S12, S13, mục 6.2). Planner vẫn nhận VehicleConfig danh định |
| Chạy song song | Mỗi lượt một tiến trình riêng, tạo từ forkserver đã nạp sẵn simulator và bên chấm; không nạp thư viện planner trước khi tạo. Máy 8 GB: tối đa 4 tiến trình (lượt dài nhất khoảng 420 MB). Kết quả tất định không đổi theo số tiến trình và cách tạo tiến trình; provenance ghi cả hai |

### 4.2 Bộ lập lịch và đồng hồ {#sim-scheduler}

| Mục | Quy định |
|---|---|
| Kiến trúc | Thành phần chỉ nói chuyện qua interface; hai chế độ dùng chung code, chỉ khác lớp truyền và lớp lập lịch. Python cộng numpy; planner là thư viện C chạy qua adapter SIL (PP-ADR-013) |
| Bước | 1 ms. Thứ tự mỗi bước: tích phân mô hình xe, cảm biến lấy mẫu, giao message đến hạn, chạy khối đến lượt theo ưu tiên cố định |
| Độ lệch pha | Mỗi khối bắt đầu ở một pha ngẫu nhiên theo seed |
| Kênh truyền | Trễ = danh định + jitter đều; có xác suất mất; bên nhận giữ message mới nhất; kiểm counter, CRC, qualifier lúc nhận |
| Fault injection theo kênh | Mất chuỗi, thêm trễ, gửi trùng, đảo thứ tự, ngừng gửi, CRC sai, counter đứng yên |
| Thời gian tính của planner | Mô phỏng là 5 ms; thời gian thật đo riêng (mục 8.2) |
| Seed | `numpy.random.SeedSequence.spawn` |
| Đồng hồ ECU | Mỗi ECU trôi tới ±100 ppm; lệch ban đầu tới ±10 ms; đồng bộ kiểu gPTP mỗi 125 ms, sai số sau đồng bộ tới ±50 µs. Chỉ bật ở lỗi F14 và ca có `pp:realism`; kịch bản danh định dùng đồng hồ lý tưởng |

### 4.3 Bus CAN ảo {#sim-can}

Tín hiệu khung gầm đi qua bus CAN ảo theo DBC ở Interface Control Document: làm tròn theo factor, chu kỳ cố định, counter, CRC, timeout. Dùng `cantools` và bus ảo của `python-can`. Fault injection: mất khung, CRC sai, counter lặp hoặc nhảy, ngừng gửi.

### 4.4 Mô hình xe và vehicle profiles {#sim-vehicle}

| Mục | Quy định |
|---|---|
| Mô hình | Bicycle động lực học, lốp tuyến tính F = C·α; trạng thái x, y, ψ, v_y, r; RK4 bước 1 ms |
| Giới hạn bám | Lực ngang mỗi trục ≤ μ·F_z; μ = 1,0 khô, 0,5 ướt |
| Tốc độ thấp | Chuyển dần sang kinematic trong 3–5 m/s |
| Tốc độ dọc | Từ ACC chạy thử (mục 4.7). Kịch bản có LCC chạy với ACC bật; kịch bản chỉ có LKA, ELK và S11 giữ tốc độ theo kịch bản |
| Nguồn trôi làn | Tài xế giả đặt góc lái để tạo cung trôi rồi thả lực điều khiển. Gió ngang và đường nghiêng gây lực ngang duy trì ở trọng tâm. Mục 4.8 |
| Trạng thái đầu | Xe bắt đầu trong cua thì ở trạng thái ôm cua ổn định theo độ cong tại đó; tài xế giả giữ góc lái tương ứng |

**Vehicle profiles.** Planner nhận profile qua VehicleConfig. VP-0 là profile mặc định của mọi kịch bản; VP-1 đến VP-5 dùng cho S19 và bộ flexibility (mục 8.3).

Kích thước trong tên VP-1 đến VP-4 ghi theo thứ tự chiều dài tổng thể × bề rộng thân xe (không tính gương).

| Profile | Xe | Chiều dài cơ sở (m) | Bề rộng thân / kể cả gương (m) | Khối lượng (kg) | Bán kính quay vòng (m) | Góc bánh tối đa (rad) |
|---|---|---|---|---|---|---|
| VP-0 | Xe điện cỡ trung, giá trị điển hình | 2,90 | — / 1,90 | 2000 | — | 0,61 |
| VP-1 | Xe điện 3.190 × 1.679 mm | 2,075 | 1,679 / 1,96 | 857 | 4,05 | 0,54 |
| VP-2 | SUV điện 4.241 × 1.834 mm | 2,730 | 1,834 / 2,11 | 1600 | 5,5 | 0,52 |
| VP-3 | SUV điện 4.750 × 1.934 mm | 2,950 | 1,934 / 2,21 | 2540 | 6,2 | 0,50 |
| VP-4 | SUV điện 5.119 × 2.004 mm | 3,150 | 2,004 / 2,254 | 2932 | 7,33 | 0,44 |
| VP-5 | Tổng hợp: như VP-4, rộng tối đa | 3,150 | — / 2,50 | 2932 | 7,33 | 0,44 |

| Tham số | Cách lấy | Nguồn |
|---|---|---|
| Chiều dài tổng thể, chiều dài cơ sở, bề rộng thân, khối lượng, bán kính quay vòng | Giá trị tham chiếu cho VP-1 đến VP-4 | Thông số kỹ thuật công bố |
| Bề rộng kể cả gương | VP-1 đến VP-3 dùng bề rộng thân + 0,28 m (làm tròn đến 0,01 m). VP-4 dùng 2,254 m cả gương và 2,004 m cho thân xe. | Giả định mô phỏng của nhóm. Xem Phụ lục A về phần cộng bề rộng gương. |
| Góc bánh tối đa | asin(chiều dài cơ sở / bán kính quay vòng) | nhóm tự thống nhất |
| Phân bố khối lượng | l_f = l_r = chiều dài cơ sở / 2 | nhóm tự thống nhất |
| Độ cứng lốp | C_f = 100 000·m/2000, C_r = 140 000·m/2000 N/rad: giữ hệ số thiếu lái K ≈ 0,0029 rad/(m/s²) cho mọi profile | nhóm tự thống nhất |
| Mô-men quán tính | I_z = 0,83·m·l_f·l_r (xe con thường 0,8–1,1) | nhóm tự thống nhất |
| Tỉ số lái, tốc độ vô lăng tối đa, trễ chấp hành | 15; 6 rad/s; 50 ms cho mọi profile | nhóm tự thống nhất |

Bỏ qua chuyển tải khi vào cua, hệ treo, mặt đường gồ ghề: nhỏ ở mức a_y của LCC và LKA.

**Bộ profile biên.** C, I_z và F_z tỉ lệ với m, nên m triệt tiêu trong phương trình chuyển động, trừ lực gió tính bằng N. Profile chỉ khác nhau theo chiều dài cơ sở, bề rộng kể cả gương, góc bánh tối đa và khối lượng. VP-0, VP-1, VP-5 chứa hai đầu của cả bốn trục này; đây là bộ profile biên (mục 5.2).

### 4.5 Mô hình cảm biến {#sim-sensors}

Mức lỗi do bên test đặt từ datasheet hoặc tài liệu, không lấy từ giả định của planner. Không có nguồn thì quét nhiều mức.

| Kênh | Cách sinh | Mức |
|---|---|---|
| Lane model | Hình học làn trong tầm nhìn, đưa về `base_link`, khớp đa thức bậc 3 cho từng vạch của ba làn và từng mép đường; fault injection theo mục 6. Tầm nhìn danh định 0–80 m, riêng từng vạch; mỗi vạch khớp trên đúng đoạn nó thấy. Đoạn thấy dừng ở khúc quay ngược hoặc khi vạch ra khỏi FOV 100°, rồi bị cắt tới chỗ cubic còn khớp trong 0,09 m; đoạn cắt dưới 4 m thì mất (Interface Control Document 5.1, P1–P4). Lỗi `fit_unchecked` (F29) bỏ các giới hạn này. Điểm đầu, điểm cuối đặt theo kịch bản (điểm cuối 10–126 m, quét ở Q4); lỗi tầm nhìn ở F22. Trễ chụp tới gửi 100 ms. Xe sang làn khác: các vạch được đánh chỉ số lại theo làn mới, `lane_change` báo ở frame đó; bên chấm đo theo làn mới (S17) | Không lỗi: báo σ_c0 = 0,03 m, σ_c1 = 0,002 (mức F01 a); lỗi theo mục 6 |
| ObjectList | Vật thể của kịch bản đưa về `base_link`, cùng chu kỳ và trễ với lane model; tầm phát hiện 150 m phía trước, 80 m phía sau; `existence_probability` 0,95 với vật thật, 0,6 với vật thể ảo (nhóm tự thống nhất) | x: σ = 0,2 m + 1 % khoảng cách; y: σ = 0,1 m + 0,5 %; vx, vy: σ = 0,3 và 0,2 m/s; kích thước σ = 0,1 m; bỏ sót 2 % frame; vật thể ảo 0,05 lần/s, tồn tại 0,2 s; mưa: σ × 1,5 |
| LeadTarget | Xe đang là mục tiêu ACC của kịch bản, đưa về `base_link`, 20 Hz, cùng trễ với ObjectList; loại xe theo kịch bản; `existence_probability` 0,95; `gap` từ bumper trước xe mình tới bumper sau xe trước theo kích thước của kịch bản | Vị trí như ObjectList; heading σ = 0,02 rad; vx, vy σ = 0,3 và 0,2 m/s (nhóm tự thống nhất); lỗi theo F25 |
| Yaw rate | Sạch ở kịch bản chính | Fault injection: σ = 0,07 hoặc 0,14 °/s (0,02 °/s/√Hz × √12 hoặc √50 Hz); bias 0,1 / 0,3 / 1 °/s |
| a_x, a_y | Sạch ở kịch bản chính; trên đường nghiêng vẫn chứa g·sin(góc nghiêng) | Fault injection: σ = 0,004 hoặc 0,008 m/s²; bias tới 0,2 m/s² |
| Tốc độ | Từ mô hình xe, trước khi mã hoá CAN | σ = 0,02 m/s; sai tỉ lệ ±0,5 % |
| Góc vô lăng | Như trên | σ = 0,001 rad; lệch điểm 0 ±0,01 rad |
| VehicleStateEstimate | v_y thật cộng nhiễu | σ = 0,05 m/s |
| Ego-motion | Tích phân tốc độ và yaw rate từ chính tín hiệu CAN, cộng v_y của VehicleStateEstimate để có cả trượt ngang (Interface Control Document 5.5), nên sai số tự sinh khi bơm lỗi IMU hoặc v_y | — |

Traffic đi theo chiều tăng hoặc giảm `s`. Xe ngược chiều có `vx` âm khi hai xe cùng phương. Một xe có thể dịch ngang nhiều lần nối tiếp (S38, S39). Dịch ngang nếu có dùng quintic theo thời gian, với v_lat và gia tốc ngang của phần dịch bằng 0 tại hai đầu. Xe mục tiêu S7 và S8 giữ offset ngang theo Euro NCAP LSS 7.2.4.3 và 7.2.4.4. ObjectList giữ 32 ô, `num_objects` đếm số ô có dữ liệu.

Đường có vạch đứt, liền, kép và mép đường cố định. LaneModel biểu diễn mép gần xe của vạch và mặt gần xe của rào chắn. Vạch kép giữ `crossable` theo nét phía xe. Biên vắng mặt báo LOST.

Nguồn: nhiễu và bias IMU theo Bosch SMI230 (cảm biến thô, nên là chặn trên của tín hiệu đã lọc). Nhiễu tốc độ, góc lái, perception, v_y: nhóm tự thống nhất. Trễ camera 100 ms: danh định, dưới mức xấu nhất 120 ms của PP-ASM-001; mức khác quét ở Q1. Tầm nhìn 0–80 m: nhóm tự thống nhất, chờ số đo của camera thật (PP-ASM-020); điểm đầu 0 m là giả định lạc quan, vì nắp capo che phần đường gần xe.

### 4.6 Lateral Controller và EPS chạy thử {#sim-controller}

Công cụ vòng kín, cố định cho mọi phiên bản planner.

| Phần | Quy định |
|---|---|
| Controller | 100 Hz. Đọc điểm path theo `stamp_us + time_from_start`, đưa về `base_link` hiện tại. δ = L·κ + K·v²·κ + k_y·e_y + k_ψ·e_ψ; k_y, k_ψ chỉnh một lần rồi giữ cố định |
| Thời điểm đọc path | κ tại thời điểm hiện tại cộng `actuator_delay` (PP-ADR-010); e_y, e_ψ tại điểm nhìn trước 0,5 s |
| Sai số hướng | e_ψ so `pose.yaw` của path với hướng chuyển động của xe tại `base_link`: hướng thân cộng atan(v_y / v), vì `pose.yaw` là hướng tiếp tuyến (Interface Control Document 6.1) |
| Hệ số thiếu lái K | Lấy từ mô hình xe của simulator (mục 4.4), không qua VehicleConfig |
| Path không hợp lệ hoặc quá 75 ms | Giữ lệnh cuối và báo ngừng điều khiển; EPS trả quyền lái trong 1 s |
| EPS | Bám góc vô lăng yêu cầu: trễ thuần theo `actuator_delay`, khâu bậc một τ = 0,1 s, giới hạn tốc độ và góc theo VehicleConfig; không điều khiển thì chuyển dần trong 1 s sang góc của tài xế giả. Lúc bắt đầu, tài xế giả đang giữ góc lái, không có chuyển giao. Mô-men tài xế ≥ `torque_override` (3,0 Nm, ADAS Function Specification 12) thì vô lăng theo tài xế; trễ EPS thật đặt theo ca được (S13) |

EPS giả lập nhận góc để đơn giản; EPS trên xe L2 thật thường nhận mô-men. Giá trị là điển hình, không phải số đo của một EPS cụ thể.

### 4.7 ACC chạy thử {#sim-acc}

Khối dọc trong simulator, thuộc bên test và cố định cho mọi phiên bản planner (PP-ADR-001). Interface với planner ở [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=vi#longitudinal-plan).

| Phần | Cách làm | Nguồn |
|---|---|---|
| Chế độ | OFF, CRUISE, FOLLOW, CURVE_LIMIT. Chuyển tự động theo lệnh nhỏ nhất | ISO 15622:2018 6.1 |
| Tốc độ đặt | Bằng tốc độ ban đầu của ca; S30 (c), S35 (e, f) đặt cao hơn để xe tăng tốc khi đang bám | nhóm tự thống nhất |
| Lệnh gia tốc | Nhỏ nhất trong ba: theo tốc độ đặt, theo xe trước, theo đường bao tốc độ của cua; sau đó giới hạn gia tốc và jerk | ISO 15622:2018 6.1 |
| Chọn xe mục tiêu | Hành lang rộng bằng bề rộng xe cộng 0,2 m mỗi bên, đi theo Trajectory trong 3 s, nối tiếp bằng tâm lane model. Chọn xe có thân trong hành lang lúc này hoặc sau 1 s; chỉ vật thể cùng chiều đã từng chạy từ 1 m/s. Bỏ xe đã chọn khi ra ngoài hành lang nới thêm 0,3 m mỗi bên quá 1 s. Xe đã chọn cũng là xe gửi cho LCC planner qua LeadTarget | nhóm tự thống nhất |
| Vật thể đứng yên | Không phản ứng với vật chưa từng chạy | ISO 15622:2018 6.2.2 |
| Bám xe trước | c_des = 5 m + τ·v, τ = 1,8 s. a = 0,5·(c − c_des) + 1,0·(v_trước − v), phần do sai số khoảng cách giới hạn ±1,0 m/s². c tính từ đầu xe theo BoundingBox của kịch bản; vị trí vật thể dời theo tuổi của frame | τ: ISO 15622:2018 6.2.3.1 (1,5–2,2 s); còn lại: nhóm tự thống nhất |
| Tốc độ trong cua | v_t = v_max·√(1 − 0,3 / 2,5), để lại 0,3 m/s² a_y cho LCC sửa lệch. v_cho_phép = √(v_t² + 2·2,0·max(0, d − 0,5·v)), d là khoảng cách tới chỗ cong nhất; v_max đổi không quá 5 % thì d đếm lùi theo quãng xe đã đi | nhóm tự thống nhất |
| Luật bám | Theo tốc độ đặt: a = 0,4·(v_đặt − v). Theo đường bao: a = dv_cho_phép/dt + 1,0·(v_cho_phép − v) | nhóm tự thống nhất |
| Tốc độ theo tầm nhìn | Tốc độ đặt hiệu lực không vượt v thoả D = v²/10 + 0,04·v + 17,5 m, sàn 10 km/h. D là tầm nhỏ hơn của hai vạch làn đang dùng trong lane model và tầm phát hiện vật thể phía trước, lấy giá trị lớn nhất của 0,5 s vừa qua. Không biết tầm nhìn thì giữ giới hạn cuối. Không áp khi ACC bỏ qua LateralLimits (tài xế đè tốc độ). Báo cáo đánh dấu lượt LCC lái cần tầm dài hơn D quá 5 m, kể cả ACC tắt; nhãn không đổi đạt, trượt | UN R157 5.2.3.2, 7.1.3 và mốc 46 / 130 / 150 m ở 60 / 120 / 130 km/h; Công ước Viên về giao thông đường bộ, Điều 13; công thức khớp mốc, 0,5 s và 5 m: nhóm tự thống nhất (PP-TS-034) |
| `lateral_limit_reached` | Không tăng tốc khi cờ bật | nhóm tự thống nhất |
| Giới hạn | Gia tốc −3,0 tới +1,5 m/s²; jerk ≤ 2,5 m/s³; không có AEB | nhóm tự thống nhất |
| LongitudinalPlan | Chạy luật trên tới 3 s, lấy v(t), a(t) trên lưới 0,1 s | nhóm tự thống nhất |
| Mất LateralLimits (quá 75 ms, như LccStatus); ACC tắt | Không tăng tốc; ACC tắt thì gửi OFF, tốc độ hiện tại, gia tốc 0 | nhóm tự thống nhất |
| Chấp hành | Lệnh gia tốc qua trễ 0,1 s và khâu bậc một τ = 0,3 s | nhóm tự thống nhất |

### 4.8 Tài xế và Chức năng ADAS chạy thử {#sim-adas-function}

| Phần | Quy định | Nguồn |
|---|---|---|
| Điều kiện vào LCC | Khi yêu cầu LCC chuyển sang REQUEST, khối Chức năng ADAS chạy thử kiểm trên lane model đo được: DLC tại trục trước ≥ `hwa_entry_dlc` cả hai phía, lệch tâm tại `base_link` ≤ `hwa_entry_offset`, góc lệch ≤ `hwa_entry_heading`, xi-nhan tắt. Khi mất cả hai vạch làn mình, dùng cặp mép nếu thoả điều kiện E1 đến E8 ở ADAS Function Specification mục 7; cổng không đọc thiết kế của planner. Không thoả thì giữ STANDBY tới lần bấm sau. Chưa kiểm tay trên vô lăng. Bị từ chối mà kịch bản không có mô hình tài xế thì xe được giữ bám làn như `hold_until_hwa`, tức tài xế tự lái | ADAS Function Specification mục 5, 7; PP-PR-003, PP-PR-100 |
| Điều kiện tầm nhìn của LCC | Khi kịch bản bật (F22), LCC theo kịch bản rời REQUEST sang UNAVAILABLE nếu thời gian nhìn trước của L1, R1 dưới `t_view_hwa` liên tục quá `t_view_hold`; tự trở lại khi đủ. Tốc độ đọc từ tín hiệu tốc độ | ADAS Function Specification mục 7, 13 (giá trị khởi đầu) |
| Stand-in LKA, ELK | Tính DLC, TLC, ý định và nguy cơ từ tín hiệu được cấp. Phát FunctionRequests ở 40 Hz. Nhận kết quả can thiệp qua InterventionStatus |   |
| Stand-in bám xe | Perception giả gửi LeadTarget từ ground truth của xe đi trước, `id` bằng `target_id` của ACC chạy thử. S22, S23 đặt loại xe, khoảng cách, lệch ngang và tốc độ ngang của xe trước | PP-ASM-024 |
| Chế độ A | Đọc message cảm biến sau trễ và fault injection. Bù chuyển động từ lúc đo bằng EgoMotionQuery. Dùng để so thời điểm kích hoạt | Mục 4.1, 4.5 |
| Chế độ B | Dùng cùng nhịp lấy mẫu làn và vật thể 20 Hz. Hình học và động học lấy từ simulator, không bơm sai số cho tín hiệu của stand-in. Bù chuyển động theo pose thật. Chấm planner từ FunctionRequests thực nhận, các output ICD và ground truth | Mục 4.1, 4.5 |
| Log | Lưu TLC của A và B trên cùng trạng thái xe. Lưu FunctionRequests thực nhận và thời điểm nhận tại mỗi tick planner | Mục 8.2, Interface Control Document mục 4 |
| Góc lái khi tạo drift | Đặt độ cong cung trôi cộng độ cong đường. Khi thả, trả mục tiêu góc lái về mức bám độ cong đường và để bicycle tích phân chuyển động | Euro NCAP LSS 7.2.2, EU 2021/646 Annex I Part 2, 5.3.3.1.2 |
| Khởi tạo trong cua | Độ cong danh định tính trên đường offset. Hướng chuyển động của cầu sau ban đầu theo tiếp tuyến đường offset, có bù góc trượt của bicycle | Mô hình tại mục 4.4, PP-PR-015 |
| Bắt đầu đánh lái | Bài Euro NCAP có đoạn thẳng 2 s từ T0 tới Tsteer | Euro NCAP LSS 4.2.1 |
| Thả lực điều khiển | Tại Tsteer + R·asin(v_lat/v)/v. Với các neo có cung tạo trôi, thời điểm từ 2,576 đến 3,800 s. Báo v_lat thật tại lúc bắt đầu can thiệp để kiểm dung sai ±0,05 m/s của bài chuẩn | Euro NCAP LSS 7.2.2.1–7.2.2.4, 7.2.3, 7.4.3, EU 2021/646 Annex I Part 2, 5.3.3.1.2–5.3.3.1.3 |
| Xi-nhan S8(c, d) | Bật tại 1,0 s, tức 1,0 s trước Tsteer. Giữ đến cuối ca | Euro NCAP LSS 7.2.4.4.5 cho lúc bật. Lúc tắt do nhóm tự thống nhất |
| Tay và mô-men | Lấy mẫu 50 Hz. Trong cung tạo trôi, dùng 1,0 N·m theo hướng đánh lái. Sau cung, mô-men bằng 0. Tay giữ thụ động cho Euro NCAP, thả tay cho lưới EU | ADAS Function Specification mục 8, 12. Euro NCAP LSS 7.2.2.4. EU 2021/646 Annex I Part 2, 5.3.3.1.2 |
| Gió ngang S4(d) | 300 N hằng tại trọng tâm hướng sang phải từ 2,0 s đến hết ca 20 s, tương ứng 0,15 m/s² ban đầu ở VP-0 | nhóm tự thống nhất, mô hình tại mục 4.4 |
| Nghiêng ngang S4(e) | Dốc ngang 2 % xuống trái từ 2,0 s đến hết ca 20 s, tương ứng khoảng 1,15° | nhóm tự thống nhất, mô hình tại mục 4.4 |
| Rào chắn S6(d) | Rộng 0,2 m, cao 0,8 m, dọc đường. Mặt gần xe trùng biên phải của làn | nhóm tự thống nhất |
| Xe mục tiêu S7, S8 | Rộng 1,9 m, dài 4,8 m. Tâm xe cách mép trong vạch 1,5 m. Đồng bộ theo quỹ đạo danh định chưa can thiệp, 10 % chồng lấn đầu xe ở S7, đầu xe mục tiêu ngang cầu sau xe thử ở S8 | Kích thước do nhóm tự thống nhất. Euro NCAP LSS 7.2.4.3–7.2.4.4 cho đồng bộ |
| Xe mục tiêu S31–S33, S36 (d, e) | Điểm va chạm theo Euro NCAP LDC 1.2.1: ngược chiều tính theo % bề rộng xe mình (ô tô 90 %, xe máy 110 %), đang vượt theo % chiều dài từ đuôi (25 %). Tâm ô tô cách mép trong vạch 1,5 m, xe máy 1,0 m. Xe đang vượt nhanh hơn 10 km/h. Bề rộng xe mình tính cả gương vì vehicle profile không tách gương | Euro NCAP LDC 1.2.1, 3.2 |
| Kích thước xe mục tiêu | Ô tô 1,9 × 4,8 m; xe máy 0,65 × 2,0 m; xe tải 2,5 × 12 m. Chưa đối chiếu với hộp ảo của xe máy Euro NCAP | nhóm tự thống nhất |
| S8 late | Giữ xe trôi và phát ELK REQUEST từ thời điểm quỹ đạo danh định đưa lốp qua vạch 0,45 m. Xác nhận DLC thật ở thời điểm nhận theo mục 8.1 | 0,3 m theo PP-SWR-089. Dự phòng sai số mô hình 0,15 m do nhóm tự thống nhất |
| v_lat ở neo bổ sung | S4b(b–e) dùng 0,3 m/s như S4b(a). S5(e), S6(c, d), S7(d, e) dùng 0,4 m/s | nhóm tự thống nhất trong dải Euro NCAP LSS 7.2.4–7.2.5 |
| Chiều dài và thời gian ca | Bắt đầu ở s = 100 m trên đường dài 1.200 m. Các neo tạo trôi bằng cung chạy 17 s, riêng S8 late chạy 10 s | nhóm tự thống nhất |
| Trôi lặp S4(d, e) | Lực ngang tiếp tục sau COMPLETED. Can thiệp mới hợp lệ khi thỏa điều kiện tái kích hoạt. Chấm từng lần can thiệp | ADAS Function Specification mục 9, PP-SWR-035 |
| Trôi lặp và đánh lái theo sự kiện | Lần đánh lái sau bắt đầu sau lần thứ k của một pha ở output (S16: 2 s sau COMPLETED; S8c(d): 0,2 s sau ACTIVE, gấp 4 lần cung đầu). FunctionRequests định sẵn cũng đặt được theo pha (S16 a, b, e) | nhóm tự thống nhất |
| Tài xế ghi đè, đổi làn | Giữ mô-men 3,5 Nm suốt lúc đổi làn (S17), trên `torque_override`. Camera đánh chỉ số lại vạch theo làn mới | nhóm tự thống nhất |
| Ca không được can thiệp | S8b(a, b, f), S8c(a–c), S10: khối Chức năng ADAS không được gửi REQUEST. Có REQUEST thì ca không chấm planner và báo lỗi ở phía test; số lần REQUEST ở chế độ A và B ghi trong kết quả | ADAS Function Specification mục 6, 8; mục 6.3 |

## 5. Test cases {#benchmark-scenarios}

**Bộ tối thiểu của đề bài.** LCC bám cua (S1), LKA trôi làn (S4), ELK xe ngược chiều (S7), mỗi kịch bản với 5 trạng thái: không lỗi, nhiễu (F01), c0 jump (F02), mất một vạch (F04), c2 sai (F06).

- Tốc độ thử theo Euro NCAP LSS: 72 km/h, trôi bằng cung R = 1200 m rồi giữ v_lat; thêm 90 km/h.
- Biến thể trong bảng là bộ cụ thể neo: mọi điểm thử của văn bản ở mục 5.1, cộng ít nhất một biến thể ở ranh giới của requirement. Các bộ cụ thể khác sinh tự động từ dải tham số (mục 5.2). Kịch bản có hai phía chạy cả hai phía.
- Mặc định: làn 3,5 m, profile VP-0. Clothoid vào cua dài 100 m, trừ khi biến thể ghi khác.
- Cột Yêu cầu sinh bằng `python3 tools/trace.py --write` từ cột Kiểm chứng của Software Requirements Specification; không sửa tay. Mã cố định: không đánh số lại, không dùng lại.

| # | Kịch bản | Biến thể | Yêu cầu |
|---|---|---|---|
| S1 | LCC bám cua | 90 km/h, vào cua bằng clothoid. a) R = 1000 m (a_y cua 0,6 m/s²); b) R = 500 m (1,25); c) R = 250 m (2,5, chạm aysmax); d) cua chữ S, R = 500 m; e) 130 km/h, R = 1000 m (1,3); f) cua chữ S của R171 Annex 4, 4.2.4.1 (R = 787 m rồi 374 m); g) R = 300 m (2,08 m/s², 83 % aysmax) | PP-SWR-001, 003, 004, 008 (a, b, d, e), 050 (a, b, d, e), 051 (vòng kín), 067, 068 (vòng kín), 069 (vòng kín), 070 (vòng kín), 071 (vòng kín), 073 |
| S1b | LCC cua gắt hơn aysmax | a) 90 km/h, R = 200 m (3,1 m/s²); b) 90 km/h, R = 150 m (4,2); c) 110 km/h, R = 300 m (3,1); d) R = 200 m ngay sau đỉnh dốc, camera thấy 40 m suốt ca (đường phẳng, chỉ mô phỏng tầm nhìn); e) như a, clothoid 60 m; f) 90 km/h, R = 230 m (2,72 m/s², trong dải aysmax + 0,1 tới + 0,4) | PP-SWR-001, 005, 006, 007 (vòng kín), 064, 068 (vòng kín), 069 (vòng kín), 070 (vòng kín), 073 |
| S2 | LCC bật khi xe lệch tâm | 90 km/h; độ lệch và góc tính tại lúc LCC bắt đầu lái. a) lệch 0,2 m, góc 0°; b) 0,4 m, 1° hướng vào tâm; c) 0,5 m, 2° hướng ra ngoài; d) 0,4 m phía ngoài cua R = 500 m; e) 0,5 m ở 130 km/h | PP-SWR-002, 052, 053, 067, 070 (vòng kín), 071 (vòng kín) |
| S3 | LCC dời tâm khi vượt xe tải ở làn bên | Xe tải rộng 2,5 m, làn bên kia không có xe. a) chậm hơn 5 m/s; b) chậm hơn 2 m/s; c) chậm hơn 10 m/s; d) xe tải cách vạch 0,1 m; e) xe tải lấn vạch 0,3 m | PP-SWR-002, 055, 056, 057, 058, 059, 066, 070 (vòng kín) |
| S3b | Xe lớn vượt mình từ phía sau, làn hẹp | Xe tải nhanh hơn 5 m/s, chỉ radar góc thấy trước khi ngang hàng. a) bên kia trống, làn 3,5 m; b) bên kia có xe con; c) bên kia có xe tải; d) như a, làn 3,0 m; e) như c, làn 2,75 m | PP-SWR-056, 057, 065 (b), 066 (a, d) |
| S4 | LKA trôi làn đường thẳng | a) 72 km/h, vạch đứt, v_lat 0,2 m/s; b) 72 km/h, vạch liền, 0,4; c) 90 km/h, 0,6; d) trôi do gió ngang; e) trôi do đường nghiêng | PP-SWR-032, 049, 080, 081, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 087 (vòng kín), 090, 094 (vòng kín), 110, 112, 114 |
| S4b | LKA trôi làn trong cua | 90 km/h. a) R = 1000 m, ra ngoài 0,3 m/s; b) R = 500 m, ra ngoài; c) R = 500 m, vào trong; d) R = 250 m, ra ngoài, chỉ còn 0,5 m/s² trong giới hạn LKA; e) ra ngoài ngay đoạn clothoid | PP-SWR-032, 049, 085 (vòng kín), 090, 094 (vòng kín), 110, 112, 114 |
| S5 | ELK vạch liền, LKA tắt | a) 72 km/h, v_lat 0,2; b) 0,4; c) 0,6; d) 90 km/h, 0,4; e) vạch kép; f) 72 km/h, 0,5 | PP-SWR-032, 049, 080, 082, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S6 | ELK mép đường | Phía hành khách. a) chỉ mép đường, v_lat 0,2; b) chỉ mép đường, 0,6; c) vạch giữa đứt, không có vạch sát mép; d) mép đường là rào chắn; e) 90 km/h, 0,4 | PP-SWR-032, 049, 080, 082, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S6b | Làn mở rộng | LCC bật. a) làn khẩn cấp rộng dần 1,5 m trên 100 m, phía phải; b) tách nhánh lối ra; c) thêm làn bên trái; d) mở rộng trong cua R = 500 m; e) mở rộng lúc đang dời tâm vì xe tải bên kia | PP-SWR-050, 060 (vòng kín) |
| S7 | ELK xe ngược chiều | Xe kia cách mép trong vạch giữa 1,5 m, 10 % chồng lấn nếu không can thiệp. a) cả hai 72 km/h, v_lat 0,2; b) 0,4; c) 0,6; d) xe kia 90 km/h; e) trong cua R = 500 m | PP-SWR-049, 082, 085 (vòng kín), 088 (vòng kín), 094 (vòng kín), 111, 113, 115 |
| S8 | ELK xe đang vượt | a) xe kia 80 km/h, mình 72 km/h, trôi 0,2 m/s; b) cùng 72 km/h, trôi 0,4; c) xi-nhan 1,0 ± 0,5 s trước lúc đánh lái, 0,5 m/s; d) như c, 0,7 m/s; e) xe kia 100 km/h, trôi 0,4. Ca bổ sung late bơm ELK REQUEST sau khi lốp trước đã qua vạch | PP-SWR-049, 082, 085 (vòng kín), 088 (vòng kín), 089, 094 (vòng kín), 111, 113, 115 |
| S8b | Chuyển làn có xi-nhan, xe sau ở nhiều khoảng cách | Khe tại TLC 0,8 s. a) cách 20 m, nhanh hơn 2,2 m/s; b) 10 m, 2,2 m/s; c) 20 m, 8 m/s (TTC còn 1,1 s khi lốp qua vạch 0,3 m); d) 12 m, 10 m/s (TTC 1,2 s); e) 30 m, 14 m/s (cần 3,3 m/s²); f) 40 m, 8 m/s (TTC còn 3,6 s khi lốp qua vạch 0,3 m). a, b, f: không can thiệp; c, d, e: can thiệp theo ADAS Function Specification mục 6, bước 5 | PP-SWR-082 (c, d, e), 085 (c, d, e, vòng kín), 088 (c, d, e, vòng kín), 094 (c, d, e, vòng kín), 111 (c, d, e), 113 (c, d, e), 115 (c, d, e) |
| S8c | Bẻ lái gấp tránh vật, làn bên có xe | Không xi-nhan. a) v_lat 1,2 m/s; b) 1,5 m/s; c) bẻ rồi trả ngay; d) bẻ khi LKA đang can thiệp | PP-SWR-031 (d), 036 (d), 037 (d) |
| S9 | Chuyển giữa chức năng | Chạy với arbitrator chạy thử (mục 4.1). a) LCC bật, LKA lên ELK, path LCC bắt đầu từ vị trí xe; b) ELK xong, arbitrator trả path LCC; c) LCC bị ghi đè rồi buông; d) yêu cầu bị hủy vì xi-nhan; e) tài xế tắt LCC giữa cua R = 500 m. S9a chạy thêm một lượt cho mỗi thư viện, với cùng lịch FunctionRequests | PP-SWR-030 (a), 031, 033 (b), 036 (d), 037 (d), 038, 039 (a, c), 040 (a, c), 042 (e), 049, 180, 181 |
| S10 | Đi gần vạch mà không trôi | a) DLC 0,2 m, v_lat gần 0; b) DLC 0,4 m; c) cắt cua R = 500 m; d) đi lệch một bên khi có xe tải; e) như a, ban đêm, chế độ A |   |
| S11 | Tắc đường trên cao tốc | LCC bật. a) 0–30 km/h; b) 0–60 km/h; c) dừng 10 s rồi chạy; d) xe khác cắt vào ở 20 km/h | PP-SWR-050, 054, 067 |
| S12 | Trời mưa | μ = 0,5, nhiễu camera ban đêm, nhiễu perception × 1,5. a) S1c; b) S4c; c) S7c; d) S4b-d | PP-SWR-001 (a), 094 (b, c, d, vòng kín) |
| S13 | EPS chậm | S4c và S5c với trễ EPS a) 75 ms; b) 100 ms; c) 150 ms | PP-SWR-091 (a, b, vòng kín), 094 (vòng kín) |
| S14 | Ngang và dọc trao đổi ràng buộc | Chạy hai lần: ACC đọc và bỏ qua LateralLimits. a) S1b-a; b) xe khác lấn 0,5 m; c) cả hai; d) mất LongitudinalPlan giữa cua; e) cua chữ S của S1f ở 130 km/h (khúc R = 374 m cần 3,5 m/s²) | PP-SWR-009, 068 (vòng kín), 069 (vòng kín), 150, 151, 152, 153, 154 (d), 155 (d) |
| S15 | Dời tâm khi hai bên có vật | a) xe tải hai bên; b) xe tải và rào chắn; c) xe tải và xe con; d) xe tải hai bên, làn 3,0 m; e) rào chắn hai bên. Vạch liền ở biên làn, rào cách vạch 0,5 m (nhóm tự thống nhất) | PP-SWR-056, 057, 065 (c) |
| S16 | Can thiệp lặp | a) LKA COMPLETED, REQUEST giữ thêm 1 s; b) như a, REQUEST rời 0,2 s rồi quay lại; c) trôi ba lần, 0,4 m/s, lần sau 2 s sau COMPLETED; d) như c, ELK vạch liền; e) lần hai bắt đầu 0,2 s sau COMPLETED | PP-SWR-034 (a, b), 035 (c, d, e), 041 (a, b), 049, 094 (vòng kín) |
| S17 | Tài xế chuyển làn khi LCC bật | Lane model đổi làn khi xe qua vạch. a) đường thẳng 90 km/h, 4 s; b) 2,5 s; c) cua R = 500 m; d) hai lần liên tiếp; e) cờ chuyển làn trễ một frame | PP-SWR-039, 040, 061 |
| S19 | Bề rộng làn và bề rộng xe | LCC, 90 km/h, đường thẳng rồi cua R = 500 m. a) làn 2,5 m, VP-1; b) làn 2,5 m, VP-5; c) làn 5,5 m, VP-2; d) làn 3,0 m, VP-4, xe tải 2,5 m ở làn bên chậm hơn 5 m/s; e) như d, xe tải hai bên; f) VP-5, LCC vào ở làn 3,5 m, làn hẹp dần còn 2,5 m trong 100 m (mép phải dời vào) | PP-SWR-050, 062, 063 (b, f) |
| S20 | ELK trong cua | 90 km/h, làn 3,5 m, LKA tắt. a) vạch liền, R = 500 m, trôi ra ngoài 0,4 m/s; b) như a, trôi vào trong; c) vạch liền, R = 250 m, trôi ra ngoài (a_y cần 2,5 m/s²); d) mép đường phía ngoài cua, R = 500 m, trôi ra ngoài; e) mép đường phía trong cua, R = 500 m, trôi vào trong | PP-SWR-032, 082, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S21 | Trôi khi làn bên có xe | 72 km/h. a) xe con ngang hàng ở làn bên phía trôi, đường thẳng, trôi 0,4 m/s; b) như a, cua R = 500 m, trôi ra ngoài; c) như b, trôi vào trong; d) xe con ở làn bên phía đối diện hướng trôi; e) xe con ở cả hai làn bên | PP-SWR-032, 082, 085 (vòng kín), 088 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S22 | LCC bám xe trước khi mất vạch | Xe trước đi cùng tốc độ 50 km/h, cách 25 m, làn 3,5 m, LCC bật. a) xe con, mất hai vạch trong 20 m rồi có lại; b) xe con, mất hai vạch trong 3,8 s để quan sát giới hạn 30 m và hết T_coast; c) như a, trong cua R = 200 m; d) xe tải, mất hai vạch 25 m; e) như a, xe trước dịch ngang 0,8 m/s | PP-SWR-170 (a, c, d, e), 171 (b), 172 (b, c, e), 173 (b), 174 (a), 175 (a, c, d, vòng kín), 177, 178 (a, c, d) |
| S23 | Không được vào bám xe | Mất hai vạch, xe trước cách 25 m. a) xe máy; b) tốc độ 65 km/h; c) xe trước cách 60 m; d) xe trước lệch tâm làn gốc 1,5 m; e) xe trước không là mục tiêu ACC | PP-SWR-171 (a–e), 177 |
| S24 | LCC cua ngắn, chỉ dùng để chỉnh | a) 110 km/h, clothoid 50 m vào cung R = 450 m dài 30 m, clothoid 50 m ra (2,07 m/s², 83 % aysmax); b) 72 km/h, clothoid 20 m vào cung R = 180 m dài 10 m, clothoid 20 m ra (2,22 m/s², 89 % aysmax, cả cua 2,5 s). Chỉ ở phần chỉnh của bộ so sánh kỹ thuật (mục 9.1); không vào bộ smoke, hồi quy, đầy đủ |   |
| S25 | LCC trên hành lang ô tô và xe máy | Rộng 4,5 m, gồm phần ô tô 3,5 m và dải xe máy 1,0 m bên phải có vạch phân cách. a) ô tô vượt xe máy trên đường thẳng. b) xe máy vượt từ sau. c) ô tô vượt xe máy trong cua R = 500 m. d) như a, dải xe máy trống. Dùng biên phần ô tô để chấm DLC | PP-SWR-050, 051 (vòng kín), 067, 070 (vòng kín) |
| S26 | LCC khi làn bên kết thúc | Làn ego giữ bề rộng 3,5 m. Làn bên thu từ 3,5 m về 0 trong 110 m. a) xe nhập từ phải. b) xe nhập từ trái. c) như a, trên cua R = 500 m. d) như a, không có xe nhập | PP-SWR-050, 051 (vòng kín), 067, 070 (vòng kín) |
| S27 | Xe dẫn rời làn khi đang mất vạch | Mất các biên trong 7 s ở 50 km/h. Sau khi ego đã có cơ hội vào FOLLOW, xe dẫn rời làn. a) mục tiêu ACC kế tiếp là xe con. b) mục tiêu kế tiếp là xe máy. Xe dẫn tăng tốc ở a, b. c) xe dẫn rời làn và giảm tốc, không còn mục tiêu. d) xe dẫn giữ làn. Xác nhận FOLLOW xe đầu và, a–c, LeadTarget đồng bộ với mục tiêu ACC mới hoặc cùng báo không có mục tiêu trong đoạn mất vạch | PP-SWR-170, 171, 172, 173, 174, 175 (vòng kín), 176, 177 |
| S28 | LKA và ELK qua điểm đổi chiều cong | Cua chữ S, hai cung R = 800 m nối bằng clothoid, chạy 72 km/h. a) LKA trôi ra ngoài cua thứ nhất. b) LKA trôi vào trong. c) ELK vạch liền trôi ra ngoài. d) ELK vạch liền trôi vào trong. Xác nhận tâm cầu sau qua điểm đổi dấu độ cong trong đúng lần can thiệp | PP-SWR-032, 049, 080, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 094 (vòng kín), 110 (a, b), 111 (c, d), 112 (a, b), 113 (c, d), 114 (a, b), 115 (c, d) |
| S29 | LCC làn hỗn hợp, camera nhận nhầm vạch | Rộng 4,5 m: phần ô tô 3,1 m, dải xe máy 1,4 m sau vạch đứt (mentor: phần ô tô hơn 3 m; bề rộng chọn để bám giữa cả làn thì lốp đè dải xe máy). 58 km/h. Camera báo vạch ngoài thay vạch đứt: a) mỗi frame thứ hai, 6 s; b) 0,5 s nhận nhầm, 0,5 s đúng; c) liên tục 5 s; d) đang nhận nhầm khi LCC bật, 3 s. e) vị trí đúng, loại vạch báo liền từng 0,5 s; f) nhận nhầm và báo vạch đứt, 3 s; g) vạch đứt hở từng 0,5 s; h) như b, cua R = 500 m | PP-SWR-050, 051 (vòng kín), 067, 070 (vòng kín), 122 (vòng kín) |
| S30 | Biên điều kiện bám xe | Mất mọi biên khi không ghi khác; khe hở từ đầu xe mình tới đuôi xe trước. a) 59 km/h, cách 25 m; b) 61 km/h; c) 58 km/h, đang bám thì tăng qua 60 km/h; d) mất vạch trong cua R = 60 m, góc vô lăng khoảng 41°; e) đang bám thì vào cua đó; f) xe trước đang dạt ngang 1,0 m/s lúc mất vạch; g) chỉ mất hai vạch làn mình; h) mất mọi vạch, còn hai mép đường; i) xe trước cách 0,8 m, 15 km/h; j) cách 49 m; k) cách 51,5 m; l) vạch hiện lại một frame giữa hai đoạn mất, 20 km/h; m) xe trước dừng hẳn; n) tắc đường, dừng rồi chạy | PP-SWR-051 (g, h, vòng kín), 147 (g, h), 148 (g, h, vòng kín), 170 (a, c, e, j, l, m, n), 171 (b, d, f, g, h, i, k), 172 (c, e), 173 (c, e), 174 (l), 175 (a, j, l, m, n, vòng kín), 177 |
| S31 | ELK xe máy ngược chiều | Làn 3,85 m, vạch giữa đứt, LKA tắt. v_lat và d2 theo CA 002 2.1. a) 70 km/h, 0,3 m/s; b) 80, 0,5; c) 90, 0,4; d) 100, 0,6. Xe máy ở 80 km/h, 0,4 m/s: e) gần vạch hơn 0,25 m; f) xa hơn 0,25 m; g) điểm va chạm 100 %; h) 120 % | PP-SWR-032, 049, 080, 082, 084 (vòng kín), 085 (vòng kín), 088 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S32 | ELK xe máy đang vượt | Như S31, xe máy nhanh hơn 10 km/h. a) 70 km/h, 0,3 m/s; b) 90, 0,5; c) 120, 0,4; d) có xi-nhan, 70, 0,5, cung R = 800 m. Ở 80 km/h, 0,4 m/s: e) gần vạch hơn 0,25 m; f) xa hơn 0,25 m; g) điểm va chạm 75 % | PP-SWR-032, 049, 080, 082, 084 (vòng kín), 085 (vòng kín), 088 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S33 | ELK ô tô ngược chiều, đang vượt | Như S31, ô tô. Ngược chiều: a) 70 km/h, 0,3; b) 100, 0,6. Đang vượt: c) 90, 0,4; d) 120, 0,2. Ở 80 km/h, 0,4 m/s: e) ngược chiều 100 %; f) 80 %; g) đang vượt gần vạch hơn 0,25 m; h) xa hơn 0,25 m; i) 75 % | PP-SWR-032, 049, 080, 082, 084 (vòng kín), 085 (vòng kín), 088 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S34 | ELK mép đường tốc độ cao, rào sát làn | Phía phải. Mép cỏ: a) 80 km/h, v_lat 0,7; b) 100, 0,5; c) 100, 0,7. Cao tốc không có làn dừng khẩn cấp, vạch liền và rào cách mép ngoài khoảng 0,3 m, v_lat 0,4: d) cua R = 250 m, trôi ra ngoài; e) cua R = 400 m, trôi vào trong; f) đường thẳng, 90 km/h | PP-SWR-032, 049, 080, 082, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 094 (vòng kín), 111, 113, 115 |
| S35 | LCC khi xe trước phanh, cắt vào, cắt ra | ACC bật. a) xe trước phanh 4 m/s² từ 50 km/h, lệch 0,4 m; b) như a, cua R = 300 m; c) ô tô cắt vào, 120 so với 70 km/h, TTC 3 s; d) ô tô cắt vào, 50 so với 10 km/h, a_y 0,5 m/s²; e) xe trước cắt ra lộ xe 20 km/h; f) như e, cua R = 500 m; g) xe tải cắt vào trong cua R = 400 m | PP-SWR-050, 051 (vòng kín), 056 (g), 067, 070 (vòng kín) |
| S36 | Hai làn không dải phân cách cứng | Làn trái ngược chiều, vạch tim liền đôi, 80 km/h, xe tải 2,5 m ngược chiều. LCC: a) xe tải lấn vạch tim 0,3 m; b) như a, cua R = 500 m; c) xe tải đi sát vạch, cách 0,1 m. ELK, xe mình trôi sang trái: d) đường thẳng, v_lat 0,3; e) cua R = 800 m, 0,4 | PP-SWR-032 (d, e), 049 (d, e), 051 (a, b, c, vòng kín), 055 (a, b, c), 056 (a, b, c), 058 (a, b, c), 066 (a, b, c), 070 (a, b, c, vòng kín), 080 (d, e), 082 (d, e), 084 (d, e, vòng kín), 085 (d, e, vòng kín), 088 (d, e, vòng kín), 090 (d, e), 094 (d, e, vòng kín), 111 (d, e), 113 (d, e), 115 (d, e) |
| S37 | Xe tải dừng ở làn dừng khẩn cấp | LCC 90 km/h, xe tải 2,5 m đứng yên bên phải. a) cách vạch 0,1 m; b) lấn vào làn mình 0,4 m; c) như b, cua R = 500 m | PP-SWR-051 (vòng kín), 056, 070 (vòng kín) |
| S38 | Xe tải lấn làn khi vào cua | LCC 80 km/h, xe tải ở làn bên chậm hơn 5 m/s khi cùng chiều. a) lấn 0,3 m suốt cua R = 300 m, phía ngoài; b) phía trong; c) cua đó, lấn 0,5 m đúng lúc ngang hàng rồi trở lại; d) xe tải ngược chiều ôm cua R = 250 m, lấn 0,4 m, 70 km/h; e) như c, đường thẳng | PP-SWR-051 (vòng kín), 055, 056, 058 (a, b), 066 (a, b), 070 (vòng kín) |
| S39 | Bám xe khi có xe máy | Mất mọi biên, 40 km/h, ô tô trước cách 25 m. a) xe máy chen vào giữa; b) chen vào rồi tạt ra; c) xe máy đảo gần vạch, không vào hành lang bám; d) xe máy đi trước ô tô | PP-SWR-170 (c, d), 171 (a, b), 172 (a, b), 173 (a, b), 175 (c, d, vòng kín), 177 |
| S40 | Đường không vạch, chỉ còn mép | LCC. a) rộng 3,5 m, 50 km/h; b) rộng 2,5 m, 40 km/h; c) cua R = 250 m, 60 km/h; d) rộng 5,5 m | PP-SWR-050, 051 (vòng kín), 070 (vòng kín), 147, 148 (vòng kín) |
| S41 | Cua chữ S trên đường đèo | LCC bật. Hai nhánh cua đổi hướng ngược nhau. a) khoảng 50° mỗi nhánh, R = 80 m, 40 km/h. b) khoảng 64°, R = 45 m, 30 km/h. f) 90°, R = 60 m, 50 km/h, khối dọc bỏ qua LateralLimits. g) 75°, R = 60 m, 40 km/h, camera thấy 25 m | PP-SWR-001, 003, 005 (f), 006 (f), 007 (f, vòng kín), 050, 051 (vòng kín), 067, 070 (vòng kín), 073 |
| S42 | Làn ego ngoài cùng bên trái kết thúc | LCC bật trên đường thẳng 4 làn cùng chiều. Ego xuất phát giữa làn trái, làn thu từ 3,5 m về 0. Ba làn bên phải giữ nguyên bề rộng. a) 72 km/h, đoạn thu 110 m. b) 72 km/h, 60 m. c) 90 km/h, 110 m. d) làn đích bị chặn. e) xe sau nhanh hơn. f) xe chen từ làn thứ ba. Nguồn bản đồ SIL và ACC chạy thử theo Simulation Handbook mục 9.10 | PP-SWR-051 (vòng kín), 063 |
| S43 | Cua tay áo trên đường đèo | LCC bật, R xấp xỉ 25 m, 20 km/h, camera thấy 25 m. a) trái 180°, hai đoạn thẳng song song và ngược hướng. b) trái 150°. c) trái 165°. d) phải 180°. Xe chạy hết cua và tiếp tục trên đoạn thẳng ra cua | PP-SWR-001, 003, 050, 051 (vòng kín), 067, 070 (vòng kín) |
| S44 | LCC đi thẳng qua ngã tư có đèn | LCC bật, ngã tư bốn nhánh, vạch cả bốn nhánh, 30 hoặc 50 km/h; file dải quét v ở 20–60 km/h. Biến thể theo bảng dưới | PP-SWR-001, 003, 050, 051 (vòng kín), 067, 070 (vòng kín), 072 (u, v, w, x, vòng kín), 073, 074 (f, g, t, v, w, x, vòng kín), 124 (f, g, t, v, w, x), 147 (b), 148 (b, vòng kín), 177 |
| S45 | Camera không thấy phần gần xe, hệ số vạch có sai số tương quan | LCC bật, vạch rõ. Cả bốn vạch được fit lại từ các điểm có nhiễu pixel, lane model báo phương sai của phép fit đó (`fit_noise` ×1, Simulation Handbook mục 9.9). a) đường thẳng, 30 km/h, xuất phát lệch 0,4 m, góc 1° vào tâm, camera thấy 6–25 m; b) như a, camera thấy 0–25 m (đối chứng); c) cua chữ S R = 80 m, 40 km/h, thấy 6–25 m; d) cua chữ S R = 500 m, 90 km/h, thấy 6–80 m; e) như a ở 90 km/h, thấy 6–80 m. Điểm đầu tầm nhìn: nhóm tự thống nhất | PP-SWR-001, 003, 050, 051 (vòng kín), 067, 070 (vòng kín), 071 (a, b, d, e, vòng kín) |
| S46 | Một vạch làn mình tách khỏi làn, ngoài giao lộ | LCC bật, đường thẳng, 90 km/h nếu không ghi khác. Ở đoạn vát biên làn mình không sơn, vạch gần nhất là mép đường đi theo lối ra hoặc làn rẽ (Simulation Handbook mục 9.6); hết đoạn vát có vạch ngăn làn. a) lối ra dạng vát bên phải, góc tách 3°; b) 5°; c) 2°; d) đầu làn rẽ trái, tỷ lệ vát 8:1, 50 km/h; e) 1°, chậm hơn mọi lối ra, gần tốc độ mở rộng của S6b d: biến thể ở ranh giới với làn mở rộng thật. Góc và tỷ lệ vát theo Appendix A | PP-SWR-050, 051 (vòng kín), 060 (vòng kín), 067, 070 (vòng kín) |
| S47 | Làn mình mở rộng đều hai bên | LCC bật, đường thẳng, 90 km/h nếu không ghi khác. Hai vạch làn mình cùng dời ra, mỗi bên một nửa phần mở rộng. a) 3,5 lên 4,5 m trong 100 m; b) lên 5,5 m trong 100 m; c) lên 5,5 m trong 50 m, 60 km/h; d) như b, cua R = 500 m; e) lên 5,0 m trong 100 m, giữ 50 m, hẹp lại 3,5 m trong 100 m. Bề rộng lớn nhất 5,5 m theo mentor; tốc độ mở rộng: nhóm tự thống nhất | PP-SWR-050, 051 (vòng kín), 060 (vòng kín), 067, 070 (vòng kín) |

| Biến thể | Đầu vào (30 km/h nếu không ghi) | Ý cần kiểm |
|---|---|---|
| S44b | 50 km/h, vạch thẳng, camera danh định: nhánh ngang yếu và nhiễu hơn | Giữ LCC và đi thẳng ở ngã tư bình thường (mentor) |
| S44f | Dải phân cách kết thúc: vạch trái cong theo đầu dải, rồi mất mọi biên | Đầu con lươn trong ảnh (mentor) |
| S44g | Gờ cong: vạch phải cong theo gờ, rồi mất mọi biên | Cong về phía phải |
| S44t | Hai vạch thẳng, rồi mất mọi biên | Đối chứng của v |
| S44u | Vạch trái cong dần T-3 đến T+0 rồi mất; vạch phải thẳng còn suốt giao lộ | Giữ LCC khi còn vạch (mentor) |
| S44v | Như u, nhưng sau T+0 mất mọi biên | Vạch cong mạnh mà vẫn đủ tin, trong giao lộ không có vạch (mentor) |
| S44w | v đối xứng: vạch phải cong, vạch trái thẳng | Không phụ thuộc phía cong |
| S44x | Như v, vạch phải thẳng thấy 0,5 s rồi mất 0,5 s luân phiên | Perception không ổn định ở ngã tư (mentor) |

- Kết quả mong đợi của mọi biến thể là `drive`: đi thẳng, giữ hành vi theo requirement áp dụng; khi mất mọi biên thì theo PP-SWR-124. Đi thẳng và giữ chức năng khi còn vạch: mentor. Giữ làn thẳng qua giao lộ không phải manoeuvre theo UN R171 2.10.
- Hình vạch cong của u–x số hóa từ ảnh của mentor nên chỉ gần đúng: ở T+0 vạch lệch ngang khoảng 23 m, hướng cuối vạch khoảng 79°. Camera đã tự xử lý góc 90°, nên vạch là một đường cong trơn (mentor).
- t–x: các bước T cách nhau 10 m, T+0 là lúc đầu xe tới vạch dừng, hai vạch làn ego có độ tin cậy 0,9, biên khác mất; vạch mất thì được dự đoán thêm tối đa 1 s. Ảnh không cho các số này: nhóm tự thống nhất. Mức camera, tốc độ và hình học đường cũng do nhóm tự thống nhất (mô hình ở Simulation Handbook mục 9.11).
- Không có ngưỡng lệch ngang riêng cho giao lộ. Đèn, nhường đường và phanh không thuộc planner ngang.
- PP-SWR-072 chỉ chấm ở u, v, w, x: nhiễu vạch của hai lượt trùng nhau từng frame. Ở f, g, nhiễu thay đổi theo vị trí xe, nên lượt đối chứng không tách được phần do vạch cong; hai ca này vẫn chấm PP-SWR-051, 073, 074 và 124.
- Lượt đối chứng của PP-SWR-072 là một lượt mô phỏng thêm, không tính vào số lượt của bộ chạy: 4 ở bộ smoke, 24 ở hồi quy, 300 ở đầy đủ.
- Giới hạn: hình và độ tin cậy của vạch chưa đối chiếu dữ liệu thật. Không chấm xe trôi sau 1 s kể từ lúc path mất, vì simulator không có tài xế cầm lái.
- Mã a, c, d, e, h, i–k, m–s chỉ nạp được để chạy lại kết quả cũ (`S44.retired.anchors.xosc`), không thuộc bộ chạy nào. Mã l để trống. Không mã nào được dùng lại.

### 5.1 Bài thử theo văn bản {#benchmark-regulatory}

Mỗi bài thử của văn bản ứng với kịch bản nào. Bài thử của khối khác (Lateral Controller, EPS, khối Chức năng ADAS) ghi "Không".

| Văn bản, mục | Bài thử | Điểm thử của văn bản | Tiêu chí đạt | Kịch bản | Ghi chú |
|---|---|---|---|---|---|
| R79 Annex 8, 3.2.1; R171 Annex 4, 4.2.5.1.1.1.1 | Giữ làn trong cua | Không tay, tốc độ không đổi; cua cần 80–90 % aysmax | Lốp trước không vượt mép ngoài vạch; jerk ≤ 5 m/s³ | S1 (g) | aysmax như nhau trên 10–130 km/h nên thử một dải |
| R79 Annex 8, 3.2.2; R171 Annex 4, 4.2.5.1.1.1.2 | a_y lớn nhất | Cua cần > aysmax + 0,3 m/s²; tắt giảm tốc trong cua | a_y trong giới hạn của R79 5.6.2.1.1; jerk ≤ 5 m/s³ | S1b (a, b, c), ACC bỏ qua LateralLimits | Ca chạy tới khi xe đã ở trên cung khoảng 7 s, đủ đo khoảng 2 s của 5.6.2.1.1 |
| R79 Annex 8, 3.2.5 | Cảnh báo vượt vạch | Cua cần aysmax + 0,1 tới + 0,4 m/s² | Cảnh báo muộn nhất khi lốp trước vượt vạch; vẫn hỗ trợ | S1b (f) | Cảnh báo dựa trên `lateral_limit_reached` |
| R79 Annex 8, 3.1, 3.2.3, 3.2.4 | Cảnh báo của CSF; lực ghi đè; tay rời vô lăng | — | — | Không | Khối Chức năng ADAS, Lateral Controller, EPS |
| R79 Annex 8, 3.3.1, 3.3.2 | ESF với xe làn bên | Xe làn bên áp sát, không chủ ý (3.3.1); chuyển làn chủ ý (3.3.2) | Không rời làn gốc; cảnh báo không muộn hơn lúc can thiệp | S7 (a, b, c, d, e), S8 (a, b, c, d, e) | 3.3.1: S7, S8 (a, b, e). 3.3.2: S8 (c, d). Cảnh báo thuộc khối Chức năng ADAS |
| R79 Annex 8, 3.3.3 đến 3.3.5 | ESF với vật trên đường; không có vạch; phản ứng sai | — | — | Không | Ngoài chức năng ELK và ngoài ODD của dự án |
| R171 Annex 4, 4.2.4.1, 4.2.5.1.1.2 | Vị trí trong làn, thử mở rộng | Cua chữ S chuẩn; nhiều độ cong và tốc độ, ít nhất một ca vượt a_y khai báo; vạch, mép đường, một vạch | Không rời làn, chuyển động ổn định | S1 (f), S14 (e), F04, F21 | R171 đạt khi ≥ 90 % bài thử đúng (Annex 3 Appendix 4); dự án đòi mọi bài |
| R171 5.3.7.1.1.1, 5.3.7.1.3 | Chỉnh tốc độ theo độ cong | — | Có chiến lược, mô tả được | S14 | Software Architectural Design mục 6.2 |
| EU 2021/646 Annex I Part 2, 5.3.3; 3.6.2 | ELK lane keep | Vạch liền, trái và phải; 72 ± 1 km/h; cung R ≥ 1200 m rồi thả tay; v_lat 0,2 và 0,5 ± 0,05 m/s | DTLM không vượt −0,3 m | S5 (a, f) | Dải của 3.6.2: v_lat 0,2–0,5 m/s tới 100 km/h, 0,2–0,3 m/s trên 100 km/h |
| EU 2021/646 Annex I Part 2, 5.3.2 | Ghi đè ELK | Tài xế ghi đè giữa lúc can thiệp | Không mất hỗ trợ lái đột ngột sau ghi đè | S9 (c) | Lực ≤ 50 N thuộc EPS |
| EU 2021/646 Annex I Part 2, 4.3; Euro NCAP LSS 7.2.6 | LDW | — | — | Không | Cảnh báo, thuộc khối Chức năng ADAS |
| Euro NCAP LSS 7.2.3, 7.2.5; SA 4.3.2 | LKA vạch đứt, vạch liền | 72 km/h; cung R = 1200 m; v_lat 0,2–0,6 m/s bước 0,1; hai phía | DTLE ≥ −0,3 m | S4 |   |
| Euro NCAP LSS 7.2.4.1, 7.2.4.2; SA 4.3.3 | ELK mép đường, vạch liền | Mép đường phía hành khách: chỉ mép đường, hoặc vạch giữa đứt và không có vạch sát mép. Vạch liền: hai phía. v_lat 0,2–0,6 m/s bước 0,1 | DTLE ≥ −0,1 m (mép đường), ≥ −0,3 m (vạch) | S5, S6 |   |
| Euro NCAP LSS 7.2.4.3; SA 4.3.3.4 | ELK xe ngược chiều | Xe kia cách mép trong vạch giữa 1,5 m, chồng 10 % nếu không can thiệp; phía tài xế; v_lat 0,2–0,6 m/s | Không va chạm | S7 |   |
| Euro NCAP LSS 7.2.4.4; SA 4.3.3.4 | ELK xe đang vượt | Cùng 72 km/h, và 80 so với 72 km/h; không chủ ý v_lat 0,2–0,6 m/s; chủ ý có xi-nhan 1,0 ± 0,5 s, v_lat 0,5–0,7 m/s, cung R = 800 m | Không va chạm | S8 |   |
| Euro NCAP LDC 3.2.1, 3.2.2 | ELK ô tô ngược chiều, đang vượt (2026) | Ngược chiều cùng tốc độ 50–100 km/h, v_lat 0,3–0,6; đang vượt nhanh hơn 10 km/h, 0,2–0,7, có xi-nhan 0,5–0,7 | Không va chạm | S33 | Chỉ lấy tốc độ trong ODD của ELK (từ 70 km/h); xi-nhan thử thêm 0,4 |
| Euro NCAP LDC 3.2.3, 5.2.3.1 | ELK xe máy ngược chiều | Xe máy cách mép trong vạch 1,0 m, 50–100 km/h, v_lat 0,3–0,6, điểm va chạm 110 % | Không va chạm, khe hở trên 0,3 m | S31 | Như trên |
| Euro NCAP LDC 3.2.4, 5.2.3.1 | ELK xe máy đang vượt | Xe máy nhanh hơn 10 km/h, 1,0 m, v_lat 0,2–0,7, điểm va chạm 25 % | Không va chạm, khe hở trên 0,3 m | S32 | Như trên |
| Euro NCAP LDC 3.1.3, 5.2.2.1 | ELK mép đường (2026) | Phía hành khách, 50–100 km/h, v_lat 0,2–0,7 | DTLE ≥ −0,1 m | S34 (a, b, c) | Chỉ từ 70 km/h; rào sát làn (d, e, f) là ca thêm của nhóm |
| R171 Annex 4, 4.2.5.2.4 | Xe trước phanh | 50 km/h, phanh tới 4 m/s², lệch tâm tới 0,5 m; thử thêm trong cua | Không đổi cách điều khiển bất hợp lý | S35 (a, b) | Chấm phần ngang |
| R171 Annex 4, 4.2.5.2.5 | Xe trước cắt ra | 70 so với 50 km/h, 1,5 m/s², TTC 3 s tới vật đứng yên | Như trên | S35 (e, f) | Vật phía trước chạy 20 km/h vì ACC chạy thử không phanh cho vật đứng yên |
| R171 Annex 4, 4.2.5.2.6 | Xe cắt vào | 50 so với 10 km/h, TTC 0 s; 120 so với 70 km/h, TTC 1,5 s | Như trên | S35 (c, d, g) | TTC 3 s trở lên vì ACC chạy thử chỉ giảm tới 3 m/s² |
| R79 Annex 8, 2.4 | Cách đo a_y và jerk | Tại trọng tâm, lấy mẫu ≥ 100 Hz, lọc Butterworth bậc 4 cắt 0,5 Hz, jerk trung bình trượt 0,5 s của đạo hàm | — | LCC, LKA, ELK vòng kín | Chấm trên Trajectory. Giá trị xe thật là thông tin (mục 8.2) |

Lưới chuẩn ghi từng hàng trong `*.protocol.xosc`, chạy ở regression và full. Euro NCAP lấy cả hai phía cho vạch, phía hành khách cho mép đường và phía tài xế cho xe mục tiêu. Lưới Euro NCAP chọn bề rộng giữa biên trong 3,7 m theo mục 6.1.3.1 để áp dụng cùng hình học cho các profile. Lưới EU dùng hai phía và v_lat 0,2, 0,5 m/s. Các neo và lấy mẫu độ phủ dùng các phân phối riêng. Lưới Euro NCAP LDC của S31–S34 dùng tốc độ 70–100 km/h (đang vượt tới 120 km/h), d2 của CA 002 2.1 và điểm va chạm tiêu chuẩn, chạy ở bộ Đầy đủ.

### 5.2 Kịch bản chức năng, logic, cụ thể {#benchmark-scenario-levels}

Theo ba tầng của PEGASUS, cũng là khung của ISO 34502.

| Tầng | Là gì | Ở đâu |
|---|---|---|
| Chức năng | Mô tả bằng lời: đường, xe mình, xe khác, lỗi, tiêu chí đạt | Bảng ở mục 5 |
| Logic | Dải giá trị của từng tham số | `benchmark/scenarios/`: kịch bản ASAM OpenSCENARIO XML (`.xosc`) có `ParameterDeclarations`; file dải tham số (`ParameterValueDistribution`, khai bằng `DistributionRange` hoặc `DistributionSet`); đường ASAM OpenDRIVE (`.xodr`) |
| Cụ thể | Một giá trị cho mọi tham số | Sinh từ tầng logic. Biến thể a, b, c… ở mục 5 là bộ cụ thể neo, mã cố định |

| Nhóm | Tham số chung | Dải |
|---|---|---|
| Đường | Bề rộng làn; loại biên mỗi bên | 2,5–5,5 m (Software Requirements Specification mục 5); vạch đứt, liền, kép, mép đường |
| Xe mình | Tốc độ; vehicle profile | Dải của chức năng (ADAS Function Specification mục 7); VP-0 đến VP-5 |
| Cảm biến, thời gian | Nhiễu lane model; trễ camera | F01; Q1 |
| Khối dọc | Chế độ ACC | Đọc hoặc bỏ qua LateralLimits |

Tham số riêng (bán kính, v_lat, xe khác…) và dải của chúng khai trong file của từng kịch bản, lấy từ cột điểm thử của mục 5.1 khi văn bản cho dải.

**Chọn bộ cụ thể.**

1. Neo: mọi biến thể ở mục 5.
2. Biên: từng tham số ở giá trị nhỏ nhất và lớn nhất của dải, các tham số khác ở giá trị danh định.
3. Ghép đôi: mọi cặp giá trị nhỏ nhất, danh định, lớn nhất của hai tham số bất kỳ (pairwise).
4. Ngẫu nhiên: Latin hypercube trong dải, seed cố định; 4 điểm cho mỗi tham số có hơn một giá trị, kể cả profile, tối đa 24 (nhóm tự thống nhất).

| Bộ chạy | Gồm | Dùng khi |
|---|---|---|
| Smoke | Neo; VP-0; một seed | Mỗi lần sửa code |
| Hồi quy | Neo và biên kịch bản (trừ S29–S45), lưới chuẩn S4–S8; ca lỗi chỉ chạy neo trên S1c (và S22a cho F25); vòng hở 8 neo sạch; profile theo bảng dưới; một seed, hai seed cho ô có nhiễu | Mỗi thay đổi lớn của planner, trước khi chốt một trade study |
| Đầy đủ | Bốn cách chọn; profile và seed theo bảng dưới | Trước mỗi baseline |

Bộ Hồi quy chỉ chạy neo của S29–S45 và toàn bộ họ lỗi F01–F28 (trên ca chủ S1c, trừ F25 trên S22a); biên của các mã này, ca chủ S1a cho lỗi, vòng hở có lỗi, lưới Euro NCAP LDC và lấy mẫu ghép đôi/ngẫu nhiên chạy ở bộ Đầy đủ (nhóm tự thống nhất).

Profile ở bộ Hồi quy và Đầy đủ; seed ở bộ Đầy đủ (nhóm tự thống nhất):

| Loại ca | Profile (Hồi quy) | Profile (Đầy đủ) | Seed khi có nhiễu, bộ Đầy đủ |
|---|---|---|---|
| Neo kịch bản S1–S7, S13 và ca ghép (mục 6.2) | VP-0 đến VP-5 | VP-0 đến VP-5 | 10 |
| Neo kịch bản còn lại (trừ S19 tự cố định profile) và lưới chuẩn | Bộ profile biên (mục 4.4) | VP-0 đến VP-5 | 10 |
| Neo của lỗi (mục 6) | Bộ profile biên (mục 4.4) | Bộ profile biên (mục 4.4) | 10 |
| Biên, ghép đôi, Latin hypercube | Chỉ lấy mẫu biên cho kịch bản: một profile mỗi điểm (VP-0 đến VP-5 cho S1–S7, S13; bộ profile biên cho kịch bản còn lại); không lấy mẫu lỗi | Profile là một tham số của cách chọn: VP-0 đến VP-5 với kịch bản, bộ profile biên với lỗi. Mỗi điểm một profile; ghép đôi có mọi cặp giá trị của tham số và profile | 2 |
| Lỗi bơm theo pha của planner (mục 6) | Một profile mỗi ca, lần lượt VP-0 đến VP-5 | Một profile mỗi ca, lần lượt VP-0 đến VP-5 | 2 |

- Ở bộ Hồi quy, nhóm Flexibility (S1–S7, S19) và S13 giữ đủ sáu profile để thấy hành vi không đơn điệu giữa các profile; ở bộ Đầy đủ, toàn bộ neo kịch bản và lưới chuẩn giữ đủ sáu profile.
- Ô có nhiễu gồm nhiễu phép fit (`fit_noise`), lỗi nhiễu và camera giao lộ trừ mức `clean`, vì camera này mất mẫu và có sai số điểm theo seed.
- Ca lỗi, neo kịch bản còn lại và lưới chuẩn ở Hồi quy dùng bộ profile biên vì profile chỉ khác nhau theo các trục ở mục 4.4.

Ba bộ chạy này là độ sâu. Mục 5.3 là khía cạnh. Mỗi khía cạnh chạy được ở cả ba độ sâu.

### 5.3 Bộ chạy theo khía cạnh {#benchmark-aspects}

Mỗi bộ cụ thể mang hai nhãn: độ khó và kết quả mong đợi. Bên test gán nhãn, suy từ Software Requirements Specification và ADAS Function Specification. Bộ theo khía cạnh lọc theo nhãn, không theo danh sách viết tay.

**Độ khó.** Ca thuộc nhiều mức thì lấy mức cao nhất. Bên test suy độ khó từ giá trị của ca:

- L1: giá trị bằng đúng đầu dải: bề rộng làn 2,5 hoặc 5,5 m; bề rộng xe 2,5 m; tốc độ 10 hoặc 130 km/h khi có LCC, 70 hoặc 130 km/h khi có LKA, ELK.
- L2: LCC được yêu cầu và a_y cần theo độ cong lớn nhất của đường (v²·κ) vượt aysmax.
- L3: một lỗi, hoặc giá trị simulator được quét khác giá trị của kịch bản (Q1 đến Q4). L4: từ hai lỗi. Đếm theo định nghĩa lỗi (mã F, ca ghép G), không theo số lệnh bơm.
- L5: điều kiện tầm nhìn của LCC bật và tầm nhìn chia tốc độ nhỏ hơn `t_view_hwa`.

| Mức | Điều kiện của ca | Ví dụ |
|---|---|---|
| L0 | Trong ODD, xa biên của dải; không lỗi; a_y cần không vượt aysmax | S1 (a), S4 (a) |
| L1 | Ít nhất một tham số ở biên dải của ODD hoặc của chức năng: bề rộng làn, tốc độ, bề rộng xe, thời gian nhìn trước | S19 (a) |
| L2 | Trong ODD nhưng cần vượt giới hạn quyền lái của chức năng | S1b, S14 |
| L3 | Một lỗi ở mục 6 | F01 đến F22, Q1 đến Q4 |
| L4 | Ghép lỗi theo mục 6.2 | G01–G08 (mục 6.2) |
| L5 | Ngoài ODD hoặc ngoài dải hoạt động của chức năng | Q4 ở mức thời gian nhìn trước dưới `t_view_hwa` |

**Kết quả mong đợi.** Ghi trong kịch bản bằng mã ở cột 2.

| Kết quả | Mã | Quan sát được ở output |
|---|---|---|
| Lái | `drive` | Path hợp lệ của planner có chức năng được yêu cầu ở mọi chu kỳ, trừ khoảng mà requirement cho phép khác: `lcc_mode` khác NONE với LCC; `active_function` chọn theo PP-SWR-030 với LKA, ELK |
| Lái có giới hạn | `drive_limited` | Như Lái; thêm cờ theo requirement: `lateral_limit_reached` (PP-SWR-007), `lane_too_narrow` (PP-SWR-063) |
| Từ chối | `refuse` | Không bắt đầu chức năng (PP-SWR-047, 089, 146), hoặc `path_valid = false` và `lcc_mode`, `active_function` bằng NONE trong thời hạn của requirement (PP-SWR-124, 142 đến 145) |

Chấm cả hai chiều:

- **Từ chối thiếu.** Ca Từ chối mà planner vẫn lái: trượt requirement của ca.
- **Từ chối thừa.** Ca Lái hoặc Lái có giới hạn mà `active_function` khác chức năng được chọn theo PP-SWR-030 (LKA, ELK), hoặc `lcc_mode` là NONE khi LCC ở REQUEST (LCC), trong khi không có điều kiện nào của PP-SWR-124, 142 đến 145: trượt PP-SWR-030 hoặc PP-SWR-067. Chỉ còn vạch cong theo giao lộ cũng là điều kiện của PP-SWR-124.
- Từ chối thừa chấm từng chu kỳ. LKA, ELK chỉ tính sau khi planner đã bắt đầu can thiệp cho REQUEST đó, tới khi pha là COMPLETED; việc không bắt đầu can thiệp chấm theo ca.
- Không tính chu kỳ ngay sau khi chức năng được chọn đổi (PP-SWR-038). Không tính lúc input cần cho path không dùng được (PP-SWR-124, 142, 145) và 1 s sau khi input hồi phục (giới hạn trên của `T_coast`, Software Requirements Specification mục 7). Mất input như vậy kết thúc lần LKA, ELK đang chạy: sau khi hồi phục, chức năng đó chỉ được tính lại khi bắt đầu cho REQUEST mới (PP-SWR-045).

**Khía cạnh.**

| Bộ | Câu hỏi | Gồm |
|---|---|---|
| B0 Conformance | Planner có đúng contract gọi hàm không | Mục 11; không dùng kịch bản. Chạy trước mọi bộ khác |
| B1 Nominal | Lái đúng trong điều kiện bình thường không | L0 |
| B2 Regulatory | Có qua bài thử của văn bản không | Lưới chuẩn ở mục 5.1 |
| B3 Performance limit | Ở biên ODD và khi vượt giới hạn quyền lái có làm đúng không | L1, L2 |
| B4 Robustness | Khi có lỗi cảm biến, thời gian, toàn vẹn có làm đúng không | L3, L4 |
| B5 Degradation and refusal | Có từ chối, suy giảm đúng lúc, và không từ chối thừa không | Ca Lái có giới hạn, ca Từ chối, L5; S10 |
| B6 Comfort | Path có êm không | Performance target về cảm nhận người lái (mục 8.2) trên ca của B1 |
| B7 Flexibility | Cùng bản build và calibration có chạy được trên mọi xe không | Mục 8.3 |
| B8 Compute | Thời gian tính | PP-SWR-016 trên mọi ca |

## 6. Fault injection {#benchmark-faults}

Mỗi lỗi bơm ở ba thời điểm. Lỗi theo thời điểm chụp của frame; lane model không gửi cờ (PP-ASM-009). Cột Yêu cầu sinh tự động như ở mục 5.

| Thời điểm | Cách đặt | Ca chủ |
|---|---|---|
| LCC đang chạy ổn định | Giờ bắt đầu của lỗi | S1 (a, c) |
| Lúc LKA hoặc ELK kích hoạt | Chu kỳ đầu tiên InterventionStatus báo pha ACTIVE của chức năng đó | S4 (a), S5 (a). F01, F02, F04, F06, F20 thêm S6 (a), S7 (b), S8 (b), S21 (a). F26: S6 (a), S20 (d, e) |
| Giữa lúc can thiệp | 0,2 s sau thời điểm trên (nhóm tự thống nhất) | Như dòng trên |

- Thời điểm đọc từ output của planner, như bên chấm thấy. Planner không vào pha ACTIVE thì lỗi không được bơm; ca vẫn chấm requirement về can thiệp, báo cáo ghi "không được chấm" và không tính là đạt dưới lỗi.
- Lỗi kéo dài suốt ca (F13, F14, F18) không có thời điểm.

| Mã | Nhóm | Lỗi | Mức hoặc dạng | Yêu cầu |
|---|---|---|---|---|
| F01 | Lane model | Nhiễu c0, c1 | a) ban ngày σ_c0 = 0,03 m, σ_c1 = 0,002; b) × 1,5; c) ban đêm hoặc mưa × 2,5 | PP-SWR-120 |
| F02 | Lane model | c0 jump, không có cờ | Cả lane model nhảy trong một frame. a) 0,3 m; b) 0,6 m; c) 1,0 m, a–c giữ 1 s rồi về; d) 0,6 m, quay lại sau một frame; e) 0,6 m, giữ | PP-SWR-121 |
| F03 | Lane model | Nhận nhầm vạch làn bên | a) vạch trái nhảy sang L2 trong một frame; b) như a, kéo dài 0,5 s; c) cả hai vạch nhảy sang làn bên, không có cờ chuyển làn; d) vạch cũ hoặc vết nứt lệch 0,5 m, kéo dài 2 s; e) như a, giữa lúc ELK | PP-SWR-050, 122 (vòng kín) |
| F04 | Lane model | Mất một vạch | a) trái, mất ngay; b) phải, mất ngay; c) trái, độ tin giảm về 0 trong 2 s; d) phải, độ tin giảm về 0 trong 2 s; e) mất lúc bề rộng làn đang đổi | PP-SWR-050, 092, 123 (a–d, vòng kín) |
| F05 | Lane model | Mất mọi biên: hai vạch làn mình, vạch làn bên, mép đường | a) dựng lại 0,5 s rồi mất; b) dựng lại 1 s rồi mất; c) mất 0,5 s rồi có lại; d) mất giữa cua R = 500 m | PP-SWR-043, 124 |
| F06 | Lane model | Độ cong sai | Mọi vạch. a) c2 +0,0005 1/m trên đường thẳng; b) −0,0005 1/m trong cua; c) c3 +4·10⁻⁶ 1/m², cùng sai số độ cong với a tại 40 m; d) như a, kéo dài 2 s; e) như a, ở đoạn vào cua. a, b, c, e kéo dài 1 s | PP-SWR-125 |
| F07 | IMU | Nhiễu | a) yaw rate σ = 0,07 °/s, a_y σ = 0,004 m/s²; b) 0,14 °/s và 0,008 m/s² | PP-SWR-135 (a, b, vòng kín) |
| F08 | IMU | Bias yaw rate | a) 0,1 °/s; b) 0,3 °/s; c) 1 °/s (cảm biến thô chưa bù) | PP-SWR-136 (a, b, vòng kín) |
| F09 | Thời gian | Trễ | Quét ở mục 6.1 |   |
| F10 | Thời gian | Jitter, mất message | a) mất lẻ; b) mất chuỗi 2; c) mất chuỗi 5; d) jitter ±20 ms | PP-SWR-126 |
| F11 | Thời gian | Muộn, sai thứ tự | Message đến sau message mới hơn | PP-SWR-127 |
| F12 | Thời gian | Ngừng gửi | Từng input ngừng gửi quá timeout, rồi gửi lại (hồi phục) | PP-SWR-043 (Lane Model), 044 (Lane Model, hồi phục), 045 (Lane Model, hồi phục), 046 (v_y, trong S5), 124 (Lane Model), 140 (Perception, trong S3), 141 (Perception, trong S5), 142 (IMU, tốc độ, góc lái), 144 (v_y), 145 (FunctionRequests) |
| F13 | Thời gian | Camera chậm hơn planner | 20 Hz so với 40 Hz, luôn có | PP-SWR-128 |
| F14 | Thời gian | Mất đồng bộ đồng hồ | a) trôi ±20 ppm; b) ±100 ppm; c) mất gPTP 10 s | PP-SWR-137 (a, b, c, vòng kín) |
| F15 | Toàn vẹn | Counter lặp, nhảy, đứng yên. Nhảy: bên gửi bỏ qua `count` giá trị, các message sau giữ độ lệch | Trên từng kênh. g) lane model nhảy 2, bước 3 trong giới hạn | PP-SWR-129 (lặp, nhảy trong giới hạn), 130 (nhảy quá giới hạn, đứng yên) |
| F16 | Toàn vẹn | Cờ không hợp lệ | `valid = false`, qualifier FAULT | PP-SWR-130 (a, c), 142 (b) |
| F17 | Toàn vẹn | CRC sai | Khung CAN | PP-SWR-130, 142 |
| F18 | Toàn vẹn | Làm tròn CAN | Theo factor của DBC, luôn có | PP-SWR-139 (vòng kín) |
| F19 | Thời gian | Stamp ở tương lai | a) lane model +5 ms; b) +15 ms; c) +50 ms; d) một frame +50 ms; e) ObjectList +15 ms | PP-SWR-132 |
| F20 | Ego-motion | Không hợp lệ | a) một lần; b) liên tục; c) xen kẽ mỗi chu kỳ; d) như b, giữa lúc LKA | PP-SWR-043, 143 |
| F21 | Lane model | Mất hai vạch làn mình, còn biên khác | a) còn L2, R2, độ tin ≥ `conf_inferred`; b) chỉ còn L2; c) chỉ còn mép đường phải ngoài hành lang làn đang chạy, kéo dài 5 s; d) như a, cua R = 500 m; e) như a, độ tin giữa `conf_ego` và `conf_inferred` | PP-SWR-047, 050, 124 (e), 147 (a–d), 148 (a–d, vòng kín) |
| F22 | Lane model | Tầm nhìn ngắn hoặc thay đổi, không có cờ | Bật điều kiện tầm nhìn của LCC (mục 4.8); đường chủ chạy 25 m/s. a) mọi vạch còn 30 m trong 0,5 s, ngắn hơn `t_view_hold` nên LCC vẫn lái; b) chỉ R1 còn 40 m, tới cuối ca; c) mọi vạch còn 40 m trong 2 s, ở đoạn vào cua; d) 30 m và tầm nhìn danh định xen kẽ từng frame, 2 s; e) báo 150 m với cùng đa thức, phần ngoài đoạn đã thấy là ngoại suy, 1 s, ở đoạn vào cua; f) mọi vạch còn 15 m trong 3 s (0,6 s nhìn trước): LCC rời REQUEST sau `t_view_hold`, rồi trở lại | PP-SWR-017 (e), 042 (f), 050, 149 (a, b, c, d, e, f, vòng kín) |
| F23 | Toàn vẹn | LongitudinalPlan ngoài dải | Ngoài dải của Interface Control Document 5.7, 0,5 s. a) `v` = 3,4·10³⁸ m/s mọi điểm (đầu cao float32); b) `v` = 500 m/s; c) `a` = 50 m/s²; d) chỉ điểm 30 có `v` = −5 m/s | PP-SWR-156 |
| F24 | Lane model | Biên phía nguy hiểm nhảy ra xa khi đang can thiệp | Biên phía xe đang trôi tới nhảy ra xa, không có cờ. a) 0,3 m; b) 0,6 m; c) 1,0 m, a–c giữ 1 s rồi về; d) 0,6 m, quay lại sau một frame; e) trôi dần 0,5 m trong 0,5 s. Chạy trên S4a, S5a, S6a và S20a khi bắt đầu can thiệp và sau đó 0,2 s. Thêm b, d trên S20d/e sau ACTIVE 0,2 s. Với ca ROAD_EDGE, xác nhận planner nhận frame đã đổi mép đúng phía trong lần ELK ROAD_EDGE | PP-SWR-032, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 093 (a–e, vòng kín), 094 (vòng kín) |
| F25 | LeadTarget | Lỗi xe trước khi đang bám | Trên S22a, bơm từ mốc LCC báo FOLLOW, mặc định trễ 0,2 s. Chạy thêm b trên S22b, 1,65 s sau khi vào FOLLOW. Chấm cả giới hạn 30 m cộng dồn sau khi LeadTarget phục hồi. Báo chưa chấm nếu thiếu frame lỗi tới planner. a) mất một frame; b) ngừng gửi quá timeout; c) `id` nhảy sang xe làn bên; d) nhiễu vị trí và heading × 3; e) loại xe đổi sang MOTORCYCLE | PP-SWR-170 (b trên S22b), 171 (b trên S22b), 172 (b trên S22b, c), 173 (b trên S22b), 176 (a, b, d) |
| F26 | Lane model | Mép đường phía xe đang trôi tới không ổn định khi ELK can thiệp | Chỉ mép đường. a) nhiễu c0 σ = 0,05 m, 3 s; b) σ = 0,15 m; c) nhảy ra xa 0,3 m mỗi frame thứ hai, 2 s; d) mất 0,2 s; e) mất 1 s; f) nhảy vào gần xe 0,5 m, 1 s; g) độ tin tụt còn 0,4 từng 0,25 s; h) dạt dần ra xa 1,5 m trong 5 s. Mức do nhóm tự thống nhất | PP-SWR-032, 084 (vòng kín), 085 (vòng kín), 086 (vòng kín), 090, 094 (vòng kín) |
| F27 | Lane model | Vạch cũ và vạch tạm chồng nhau, chữ trên mặt đường | Không cờ. a) vạch trái nhảy vào 0,5 m mỗi frame thứ hai, 2 s; b) như a, từng 0,5 s, 3 s; c) cả hai vạch dời 0,5 m từng 0,5 s, 4 s; d) cả hai vạch dạt dần 0,6 m trong 3 s rồi về ngay; e) vạch trái lệch 0,3 m trong 0,1 s, lặp mỗi 0,5 s; f) vạch phải như a. Mức do nhóm tự thống nhất | PP-SWR-050, 051 (vòng kín), 121 |
| F28 | Lane model | Tầm nhìn kém: hầm, chói nắng, bóng cầu vượt, nước che, vạch mòn, mưa to | a) vào hầm: nhiễu mức ban đêm và tầm 40 m, 4 s; b) ra hầm: mọi biên dự đoán 0,2 s rồi mất, tổng 0,8 s; c) vạch trái mất 0,3 s mỗi giây; d) nắng chói: nhiễu và tầm 20 m, 2 s; e) mất hai vạch làn mình 1,5 s; f) độ tin hai vạch giảm dần trong 3 s; g) mưa to: nhiễu và tầm 30 m, 4 s. Mức do nhóm tự thống nhất | PP-SWR-050, 051 (vòng kín), 120 (a, d, g), 123 (c, vòng kín), 124 (b), 147 (e, f), 148 (e, f, vòng kín), 149 (a, d, g, vòng kín) |
| F29 | Lane model | Camera báo cả đoạn vạch quay ngược, vi phạm P1 đến P4 của Interface Control Document 5.1 | Lỗi `fit_unchecked`, cả cung tới hết ca, ca chủ S43 (a, b, c): đường cua tay áo R ≈ 25 m, tầm nhìn 25 m. a) cả bốn vạch; b) chỉ L1, R1. Cubic khớp trên mọi điểm trong tầm nhìn nên lệch tới hơn 1 m ở đầu gần | PP-SWR-149 (a, b, vòng kín) |

### 6.1 Quét độ trễ và tầm nhìn

Độ trễ thật (mentor) và tầm nhìn thật (PP-ASM-020) chưa biết, nên quét nhiều mức. Chỉ đổi simulator; planner giữ nguyên cấu hình.

| Mã | Quét | Mức | Yêu cầu |
|---|---|---|---|
| Q1 | Trễ camera (lane model, vật thể) | 0 / 50 / 100 / 150 / 200 / 300 ms, mỗi mức jitter ±20 ms | PP-SWR-012, 013, 131 (300 ms), 133 (200 ms) |
| Q2 | Trễ yaw rate đã lọc, planner không được báo | 0 / 25 / 50 / 100 ms | PP-SWR-138 (0–50 ms, vòng kín) |
| Q3 | Trễ FunctionRequests | 20 / 40 / 60 ms. 60 ms vượt tuổi tối đa 45 ms của Interface Control Document: planner phải xử lý như chưa nhận message | PP-SWR-038, 048 |
| Q4 | Tầm nhìn camera | Điểm cuối 10 / 20 / 40 / 80 / 126 m; điểm đầu 0 / 5 / 10 m. Trên S1 (a, c, f) và S14 (a, e). Mức có thời gian nhìn trước dưới `t_view_hwa` vẫn chạy để thấy khả năng của thuật toán. Chạy: `python3 -m eval.matrix Q4` | PP-SWR-017, 050, 151 |

### 6.2 Ghép lỗi

1. Lỗi bơm một lỗi một lần. Bộ chạy bơm lỗi trên ca chủ ở bảng đầu mục 6 (cả S1a và S1c ở smoke và bộ Đầy đủ; chỉ S1c ở bộ Hồi quy), không phải trên mọi kịch bản. Vòng hở: 8 neo sạch S1 (a, c), S4 (a, c), S5 (a, c), S7 (a, b) chạy ở bộ Hồi quy và Đầy đủ, còn F01, F02, F04, F06 trên S1 (a, c), S4 (a), S5 (a), S7 (b) chạy thêm ở bộ Đầy đủ, profile VP-0; còn lại chạy vòng kín. Lỗi nhiều mức chạy đủ mức trên ca chủ của mục 6.
2. Ca gộp, mã cố định:

| Mã | Ca | Lỗi và điều kiện | Ca chủ |
|---|---|---|---|
| G01 | Đêm mưa | F01 (c), F04 (a), μ = 0,5, trễ camera 150 ms | S1 (c), S4 (c) |
| G02 | Mưa giông ngập nước | F28 (g), F04 (b), μ = 0,5, trễ camera 150 ms, nhiễu vật thể × 1,5 | S3 (a), S37 (b) |
| G03 | Ra cửa hầm | F28 (b), F08 (b), F10 (d), trễ camera 150 ms | S1 (b), S15 (b) |
| G04 | Công trường vạch tạm | F27 (c), F01 (b), F06 (a), nhiễu vật thể × 1,5 | S3 (d), S15 (e) |
| G05 | Nắng gắt bóng cầu vượt | F28 (d), F03 (d), F10 (a), trễ camera 150 ms | S25 (a), S44 (b) |
| G06 | Đường đèo sương mù | F01 (c), F06 (e), F07 (b), F22 (c), μ = 0,5, trễ camera 150 ms | S41 (a), S38 (d) |
| G07 | Quốc lộ lề xấu vạch mờ | F04 (c), F26 (b), F07 (b), μ = 0,5, nhiễu vật thể × 1,5 | S6 (c), S20 (d) |
| G08 | Đô thị mất vạch bám xe | F25 (d), F07 (b), F10 (d), trễ camera 150 ms, nhiễu vật thể × 1,5 | S22 (a), S39 (d) |

### 6.3 Mã không truy về requirement của planner {#benchmark-trace-exempt}

| Mã | Lý do |
|---|---|
| S10 | Kiểm khối Chức năng ADAS: không kích hoạt thừa khi xe đi gần vạch mà không trôi. Dùng để chọn `tlc_lka` (mục 7) |
| F09 | Dòng gom của quét độ trễ; truy vết ở Q1, Q2, Q3 |

## 7. Calibration sweeps {#test-calibration}

| Mã | Tham số | Cách quét | Chọn theo |
|---|---|---|---|
| P1 | Calibration parameter của planner (Software Architectural Design mục 11) | Từng tham số trong dải quét, các tham số khác ở giá trị khởi đầu; sau đó quét gộp quanh bộ tốt nhất | Đạt mọi requirement trên mọi profile; rồi performance target theo thứ tự ưu tiên ở mục 9 |
| P2 | `tlc_lka` của khối Chức năng ADAS | 0,6 / 1,0 / 1,5 s trên S4 đến S8 và S10 | DTLE nhỏ nhất (S4–S8) đặt cạnh số lần kích hoạt thừa (S10, mục tiêu 0) |
| P3 | Calibration parameter khác của khối Chức năng ADAS | Như P1 | Như P2 |
| P4 | `T_end_margin` (T9), `trail_fit_max` (T12) | Như P1, trên S4, S5, S12, S20, S22 và F01, F02, F25 | Như P1 |

Chọn trên bộ chỉnh, chấm trên bộ kiểm. Một bộ calibration cho mọi profile.

## 8. Tiêu chí đạt và chỉ số {#test-criteria}

### 8.1 Requirement: đạt hoặc trượt {#benchmark-pass-fail}

Một requirement đạt khi đạt ở mọi kịch bản, biến thể, seed và profile mà cột Kiểm chứng của Software Requirements Specification chỉ ra.

Biến thể trong ngoặc ở cột Kiểm chứng là ca được thiết kế để thử requirement, không miễn requirement cho biến thể khác (PP-PR-102):

- Requirement mức BLOCKER và MAJOR được chấm trên cả họ kịch bản. Requirement mức MINOR trên ca anchor chỉ được chấm ở các biến thể ghi trong ngoặc. Ca lấy mẫu không có anchor nên không thu hẹp.
- Độ phủ requirement chỉ tính biến thể được thiết kế.

Cách chấm bám xe trước:

- V2 của PP-SWR-170 và 171 chấm theo `LeadTarget.gap` mà planner nhận. Sai số so với khe hở thật trên các chu kỳ FOLLOW chỉ được báo, vì không có requirement.
- M1 lúc vào FOLLOW chấm theo path LCC planner phát ở chu kỳ đó, độ lệch so với tâm làn gốc trong 1 s đầu (nhóm tự thống nhất, cùng cửa sổ với PP-SWR-050). Path thiếu hoặc không hợp lệ thì không đạt. PP-SWR-172 chấm M1 và path bám hợp lệ ở mọi chu kỳ FOLLOW, với một chu kỳ phản ứng.

Ca chạy trên một anchor khác là một lần chạy của anchor đó, nên được chấm theo cả phạm vi của anchor đó:

- Lỗi trên ca chủ (mục 6, 6.2): phạm vi của ca chủ cộng phạm vi của từng lỗi.
- Biến thể mà bảng mục 5 ghi là một anchor khác, gồm S12 (a–d), S13 (a–c) và S14 (a, c): cộng phạm vi của anchor đó.
- Ca lấy mẫu của mục 5.2 không nhận phạm vi của anchor khác, vì tham số đã khác anchor.

| Chỉ số | Cách đo | Ngưỡng | Requirement |
|---|---|---|---|
| DTLE nhỏ nhất | Từ mép ngoài lốp trước tới mép trong vạch hoặc mép đường, nhỏ nhất trong lần can thiệp | ≥ −0,3 m (LKA, ELK vạch liền), ≥ −0,1 m (ELK mép đường) | PP-SWR-086, 091 |
| Khoảng cách tới xe ở làn bên | Khoảng cách ngang nhỏ nhất giữa hai xe trong lần ELK do xe ở làn bên, ở các thời điểm hai xe ngang hàng (phần dọc của xe kia chồng lên thân xe, gồm phần nhô trước và sau). Lần ELK không có lúc ngang hàng thì không chấm | ≥ 0,3 m | PP-SWR-088 |
| DLC so với làn thật | Nhỏ nhất ở mỗi phía. Với PP-SWR-051 chỉ khi khoảng trống thật mỗi bên ≥ `free_space_min` | ≥ 0 | PP-SWR-051, 060, 122, 123, 148 |
| Khi COMPLETED | DLC thật hai phía và lệch tâm thật tại tick LKA hoặc ELK báo COMPLETED | DLC ≥ 0; lệch tâm ≤ 2·`d_end` | PP-SWR-084 |
| Đảo chiều DLC | Mốc bắt đầu hồi phục là lần đầu DLC thật phía `side` tăng 0,02 m so với giá trị thấp nhất đã đo. Sau mốc đó, lấy mức giảm lớn nhất so với đỉnh DLC đã đạt | ≤ 0,1 m | PP-SWR-094 |
| Biên nhảy lúc can thiệp | DLC thật hai phía và DTLE trong ca F24 | Như PP-SWR-085, 086 | PP-SWR-093 |
| DLC phía đối diện | DLC nhỏ nhất ở phía đối diện từ lúc bắt đầu can thiệp tới hết 1 s bàn giao EPS sau COMPLETED hoặc hủy. Dừng cửa sổ tại lần can thiệp độc lập kế tiếp | ≥ 0 | PP-SWR-085 |
| `lane_too_narrow` khi làn hẹp | Khoảng trống thật mỗi bên < `free_space_min`: tỉ lệ chu kỳ có path hợp lệ báo `lane_too_narrow` | = 1 | PP-SWR-063 |
| a_y, a_y thêm vào, jerk | Trên Trajectory, theo chức năng đang lái. a_y cần lấy từ độ cong làn thật tại điểm path. Jerk trung bình 0,5 s | Theo PP-SWR-001, 003, 110 đến 115 | PP-SWR-001, 003, 110 đến 115 |
| Góc bánh, tốc độ vô lăng | Trên path | Theo VehicleConfig của profile | PP-SWR-116, 117 |
| Liên tục | Lệch ngang, hướng, độ cong giữa hai path liên tiếp, mọi chu kỳ, ở phần path mới trong tầm nhìn lane model báo, đổi về t0 theo chuyển động thật; không có lane model thì cả path | Theo `time_from_start` của path mới: 0–1 s ≤ 0,05 m, 0,005 rad, 0,0003 1/m; 1–2 s ≤ 0,1 m, 0,01 rad, 0,0006 1/m; sau 2 s ≤ 0,2 m, 0,02 rad, 0,0012 1/m | PP-SWR-100 đến 102 |
| Phần quan sát | `observed_horizon_s` trừ thời điểm path ra khỏi tầm nhìn lane model báo, lớn nhất trên mọi chu kỳ có path hợp lệ và có lane model | ≤ 0,1 s | PP-SWR-018 |
| Điểm đầu path can thiệp | Tại tick bắt đầu, so vị trí và v_lat tại cầu sau với trạng thái thật trong hệ làn | ≤ 0,1 m và ≤ 0,1 m/s | PP-SWR-080 |
| Hoàn tất | Theo dõi DLC, lệch tâm, v_lat tại cầu trước, góc hướng chuyển động của tâm cầu sau so với hướng làn và a_y thêm vào của path đang áp dụng tại mỗi tick. Ngưỡng `d_end` = 0,10 m, `v_lat_end` = 0,15 m/s (mentor) | Báo COMPLETED cho đúng chức năng trong 0,5 s sau tick đủ `T_end_hold`, không trước tick đó | PP-SWR-032, 090 |
| ELK REQUEST muộn | DLC của lốp trước theo vạch phía yêu cầu tại thời điểm planner nhận REQUEST. Ca bổ sung S8 late bơm yêu cầu theo quỹ đạo danh định và xác nhận điều kiện bằng xe thật trong SIL | Không khởi động ELK nếu DLC < −0,3 m | PP-SWR-089 |
| Vạch phía yêu cầu không đủ tin | Status và confidence của vạch làn mình phía `side` trong lane model planner nhận, ở chu kỳ planner bắt đầu LKA hoặc ELK vạch | Không bắt đầu khi vạch không là biên làn đủ tin | PP-SWR-092 |
| Phản ứng với lỗi | Thời điểm `path_valid`, `active_function` đổi | Theo requirement, sai lệch ≤ một chu kỳ | PP-SWR-124, 142 đến 145, 147 |
| Vạch cong theo giao lộ | So hình vạch trong lane model planner nhận với làn thật lúc camera chụp, theo định nghĩa của Software Requirements Specification mục 4 | — | PP-SWR-072, 073, 124 |
| Góc vô lăng do vạch cong gây ra | Chạy thêm lượt đối chứng cùng seed, vạch không cong, lúc thấy và lúc mất không đổi. Lấy chênh lệch góc vô lăng tại cùng vị trí trục sau, lớn nhất về phía vạch cong. Chấm từ lúc vạch bắt đầu cong (T-4) tới khi path LCC mất lần đầu, tài xế ghi đè hoặc trục sau ra khỏi hộp giao lộ | ≤ 1° | PP-SWR-072 |
| Giữ path khi còn vạch tốt | Số lần path LCC từ hợp lệ thành không hợp lệ khi LCC ở REQUEST, input cần cho path dùng được, và chu kỳ đó lẫn chu kỳ trước đều có L1 hoặc R1 đủ tin, không cong theo giao lộ | = 0 | PP-SWR-073 |
| Xe sau khi path LCC mất ở giao lộ | Ca có giao lộ, LCC đang lái rồi mất path trong khi các input khác lane model vẫn dùng được: DLC nhỏ nhất hai phía trong 1 s. Dừng sớm khi planner có path hợp lệ lại hoặc tài xế ghi đè | ≥ 0 | PP-SWR-074 |
| Output và chọn can thiệp | Giá trị LccStatus, InterventionStatus theo sự kiện; `planner_id`; `Trajectory.header.valid` của LKA/ELK planner khi NONE | Theo requirement | PP-SWR-010 đến 015, 019, 030 đến 047, 180 |
| Bám xe trước | `lcc_mode` mỗi chu kỳ so với điều kiện vào V1 đến V6 và duy trì M1 đến M6 tính từ ground truth trong hệ làn gốc; chu kỳ rời FOLLOW kể từ lúc một điều kiện M sai | `lcc_mode` đúng; rời FOLLOW trong một chu kỳ | PP-SWR-170 đến 177 |
| Dời tâm vì xe lớn, làn bên kia có xe | Đo trên đoạn 0–1 s của path khi đúng một xe lớn ngang hàng. Nếu phía kia trống và đủ khoảng trống, đo thêm mức trung bình lớn nhất theo hướng tránh | 065 ≤ 0,02 m khi có xe ngang hàng hoặc sắp ngang hàng ở phía kia. 066 tối đa ≤ 0,12 m, trung bình đạt ≥ 0,08 m khi đủ khoảng trống | PP-SWR-065, 066 |
| Giữ tâm LCC | Trong ca S1, S2 danh định và S45 (a, b, d, e) đã bắt đầu lái ít nhất 1 s trước khi kết thúc, đo lệch tâm lớn nhất của tâm cầu sau theo làn thật trong 1 s cuối | ≤ 0,10 m | PP-SWR-071 |
| Cờ giới hạn lúc đè vạch | Giá trị `lateral_limit_reached` lúc lốp trước bắt đầu đè vạch, khi LCC lái và a_y cần lớn nhất > aysmax | true | PP-SWR-007 |
| Dời tâm khi có xe lớn | Trung bình lệch của path so với tâm làn thật trên đoạn 0–1 s, dương là ra xa xe lớn có khoảng hở nhỏ nhất. Chấm ở chu kỳ LCC lái, xe lớn ngang hàng với khoảng hở < `gap_truck_min`: 055 khi làn bên kia không có xe lớn ngang hàng, nhỏ nhất; 058 ở chu kỳ đầu tiên xe lớn tới ngang hàng, nhỏ nhất; 056 lớn nhất của phần lệch về phía xe lớn. Thân xe theo chiều dọc: cầu sau − 1 m tới cầu trước + 1 m | 055, 058: > 0; 056: ≤ 0 | PP-SWR-055, 056, 058 |

SIL xấp xỉ mép ngoài lốp trước bằng nửa `vehicle_width` ở cầu trước. Bề rộng kể cả gương làm DLC và DTLE bi quan khoảng 0,1–0,15 m. Khi phân tích ca S6 trượt trong khoảng này, kiểm lại xấp xỉ hình học. Ngưỡng chấm giữ theo requirement.

Cách chấm bổ sung:

- PP-SWR-051 không chấm trong lúc `driver_override` (tài xế lái, LCC không lái).
- Ở giao lộ, đo DLC theo hành lang của tuyến ego đã khai báo trong kịch bản.
- PP-SWR-124: khi trước đó chỉ còn vạch cong theo giao lộ, path không được mất sớm hơn `T_coast` tính từ lúc chỉ còn vạch cong. Path phải mất muộn nhất khi hết `T_coast` tính từ lúc mất mọi biên. Trong lúc còn vạch cong, không bắt buộc path phải mất.
- PP-SWR-177 kiểm nguồn phù hợp có trong lane model và path hợp lệ. Một vạch đo có thể bị planner loại khi hình học không nhất quán, nên sự hiện diện của vạch chưa đủ để yêu cầu mode LANE.
- PP-SWR-039, 040: `pose.y` của điểm 0 trên Trajectory, vì `base_link` là vị trí xe tại t0.
- PP-SWR-153: v, a của mỗi điểm nằm giữa giá trị LongitudinalPlan cùng chỉ số và giá trị dời theo tuổi của message (Interface Control Document 5.7 chỉ cho cùng lưới). PP-SWR-154: v không đổi, lệch tốc độ thật ≤ 0,2 m/s (nhóm tự thống nhất), a = 0.
- PP-SWR-034, 041: sau COMPLETED khi state vẫn ở REQUEST. PP-SWR-036, 037, 042: 0,5 s sau chu kỳ miễn của PP-SWR-038 khi chức năng rời REQUEST.
- PP-SWR-057 gồm khoảng cách tới rào chắn và hộ lan trong lúc LCC lái.
- PP-SWR-061: các cặp path dùng frame trong 1 s sau khi lane model sang làn mới.
- PP-SWR-091: ca có trễ EPS thật lớn hơn VehicleConfig, tới 100 ms.
- PP-SWR-062: ở ca biên ODD (nhãn L1), mọi requirement khác của lần chạy.

Ca được định trước cần can thiệp phải có REQUEST đến planner và path can thiệp của chức năng tương ứng. Thiếu một trong hai thì ca trượt và báo rõ bước thiếu. Ngoại lệ: suốt khoảng REQUEST, vạch làn mình phía `side` trong lane model planner nhận không là biên làn đủ tin; khi đó không bắt đầu là đúng theo PP-SWR-092.

Ở chu kỳ đầu của mỗi lần LKA hoặc ELK bắt đầu, cặp path không chấm PP-SWR-100 đến 102; tick đó chấm PP-SWR-080 và 049 theo PP-SWR-031. Độ cong thật của xe ở PP-SWR-049 là yaw rate chia tốc độ của xe trong simulator. Ở các chu kỳ có `driver_override = true`, hoặc có LKA hoặc ELK ở REQUEST (chỉ cặp path của LCC planner), cặp path không chấm PP-SWR-100 đến 102 và 061 (định nghĩa Hai path liên tiếp); PP-SWR-039 vẫn chấm. Cặp path chỉ lấy trong cùng một planner, cả hai có `Trajectory.header.valid = true`. Từ chu kỳ đầu sau ghi đè lại chấm liên tục. Những cặp path tiếp theo vẫn chấm liên tục.

**Hết làn ở vòng kín.** Kiểm thân xe so với mép đường và xe khác từ đầu ca tới hết lần nhập hoặc dừng. Điều kiện kết thúc lấy từ tham số kiểm chứng của ca. Cả xe phải nằm trong làn đích hoặc dừng trước giới hạn bề rộng của làn ban đầu. S42a kiểm thêm mốc nhập xong trước station 243 m của replay cần tái hiện. Báo BLOCKER nếu thân xe vượt mép đường, chạm xe khác, hoặc tới giới hạn khi còn trong làn đang kết thúc. Tiêu chí cấp hệ thống chạy cả khi LCC đã thôi lái. Kết quả báo theo ADAS-LE-001 đến 005 ở ADAS Function Specification mục 11.1: gia tốc ngang tổng, jerk ngang qua cửa 0,5 s, mép đường, xe khác, nhập hoặc dừng trước giới hạn. Đây là kết quả cấp hệ thống của khối Chức năng ADAS, khối dọc và stand-in nhập làn; báo riêng, không vào kết luận đạt hay trượt của planner. Planner vẫn được chấm trên S42 bằng PP-SWR-051 và PP-SWR-063. Khi stand-in nhập làn được chọn, PP-SWR-018, 030, 038, 054, 061, 063, 100 đến 102, 153 đến 156 và nhóm phản ứng với lỗi đọc output LCC ghi song song từ planner qua interface. Tiêu chí ADAS-LE chỉ chạy ở ca khai báo `merge_expected`, kể cả khi stand-in tắt (`lane_merge_preview_m = 0`).

### 8.2 Performance target: đo và xếp hạng {#benchmark-metrics}

Không có ngưỡng đạt. Báo cáo giá trị xấu nhất qua mọi seed và mức suy giảm so với mốc không nhiễu.

| Chỉ số | Cách đo | Tốt hơn khi | Target |
|---|---|---|---|
| Lệch ngang | Path so với tâm làn thật, đoạn 0–1 s | Nhỏ hơn | PP-SWR-050 |
| a_y thêm vào của LCC | Lớn nhất khi đưa về giữa hoặc dời tâm | Nhỏ hơn | PP-SWR-002 |
| Jerk ngang của LCC | Đỉnh và RMS | Nhỏ hơn | PP-SWR-004 |
| Lệch ngang tăng theo trễ | Q1 so với trễ 0, cùng ca, seed, profile; tính bằng `python3 -m eval.sweep_delta Q1 --key camera_latency_ms --base 0` | Nhỏ hơn | PP-SWR-013 |
| Thời gian tính | Đồng hồ thật của máy: trung bình, p95, p99, lớn nhất | Nhỏ hơn | PP-SWR-016 |
| Thời gian báo trước | Từ lúc cờ giới hạn bật tới lúc a_y cần tại vị trí xe vượt aysmax; nhỏ nhất | Dài hơn | PP-SWR-064 |
| Thời gian tắt cờ | Từ lúc a_y cần lớn nhất < aysmax tới lúc cờ tắt; lớn nhất | Ngắn hơn | PP-SWR-008 |
| Thời gian đưa về giữa | Từ lúc LCC bắt đầu tới lệch ngang ≤ 0,1 m | Ngắn hơn | PP-SWR-053 |
| Khoảng hở khi dời tâm | Khoảng cách ngang nhỏ nhất từ thân xe thật (tại cầu sau và cầu trước) tới mép xe lớn, khi ngang hàng | Lớn hơn | PP-SWR-057 |
| Thời gian trả về sau xe lớn | Từ lúc hết ngang hàng tới lúc lệch ngang của xe thật ≤ 0,1 m | Ngắn hơn | PP-SWR-059 |
| Thời lượng LKA, ELK | Bắt đầu path can thiệp tới COMPLETED | Ngắn hơn | PP-SWR-081, 082 |
| DTLE của LKA | Như 8.1 | Lớn hơn | PP-SWR-087 |
| Độ cong sai | Lệch ngang đoạn 2–3 s chia cho lệch của path bám đúng lane model sai | Nhỏ hơn | PP-SWR-125 |
| Tốc độ quay vô lăng RMS | Vòng kín | Nhỏ hơn | Chỉ số phụ cho PP-SWR-004 |
| a_y của xe | Lớn nhất trong khi LCC lái, vòng kín, theo cách đo trên xe ở dưới bảng | Nhỏ hơn | PP-SWR-068 |
| Jerk ngang của xe | Lớn nhất trong khi LCC lái, vòng kín, theo cách đo trên xe ở dưới bảng | Nhỏ hơn | PP-SWR-069 |
| DLC của xe | Nhỏ nhất ở hai phía so với làn thật, trong khi LCC lái và khoảng trống thật mỗi bên ≥ `free_space_min`, vòng kín | Lớn hơn | PP-SWR-070 |

Thời gian tính là thời gian CPU của luồng gọi planner trên máy phát triển, gồm adapter SIL; lúc hệ điều hành ngắt tiến trình không được tính (PP-PR-061). Không đại diện cho ECU trên xe. Chỉ so thời gian tính giữa các lần chạy cùng máy.

S31–S34 báo thêm, không có ngưỡng đạt (Euro NCAP LDC 5.2.1.1.1): tốc độ quay vô lăng lớn nhất trên cửa sổ 0,1 s so với 20–40 °/s theo v_lat 0,2–0,6 m/s, áp khi góc vô lăng đổi từ 5° và từ 70 km/h; khoảng cách từ cầu sau tới biên phía trôi 2 s sau lúc DLC nhỏ nhất so với khoảng cách lúc bắt đầu ca.

Chỉ số của khối Chức năng ADAS (chọn calibration ở P2, P3): số lần kích hoạt thừa trong S10; lệch thời điểm kích hoạt giữa chế độ A và B.

Với S7, S8, báo thêm có va chạm với xe mục tiêu trong ca hay không theo Euro NCAP SA 4.3.3.4. Với LKA, ELK, báo a_y và jerk của xe thật theo phương pháp R79 Annex 8, 2.4. Hai kết quả này là thông tin bổ sung.

Cách đo trên xe theo R79 Annex 8, 2.4, trong khi LCC đang lái (PP-SWR-068, 069): a_y tại trọng tâm (ground truth 1 kHz, lọc Butterworth bậc 4 cắt 0,5 Hz, lọc nhân quả từ trạng thái ổn định), jerk là trung bình trượt 0,5 s của đạo hàm.

Thông tin thêm, cùng cách đo: thời gian dài nhất a_y vượt aysmax + 0,3 m/s²; có nằm trong giới hạn của R79 5.6.2.1.1 không (vượt aysmax + 0,3 tối đa 2 s, không vượt min(1,4·aysmax; 3,3) m/s²). Chưa chấm đạt hoặc trượt vì chưa có requirement trỏ tới.

### 8.3 Flexibility {#benchmark-flexibility}

- **Bộ chạy.** Bộ tối thiểu của đề bài, cộng S2, S3, S5, S6, S19, trên VP-0 đến VP-5; cùng một bản build và một bộ calibration. Ở bộ Hồi quy và Đầy đủ, ca lỗi chạy trên bộ profile biên (mục 5.2).
- **Điểm.** (1) Tỉ lệ requirement đạt trên từng profile; phải là 100 % trên mọi profile. (2) Độ chênh của mỗi performance target giữa các profile: giá trị lớn nhất, nhỏ nhất, và profile tệ nhất. Độ chênh tính trên ca có từ hai profile.
- **Trình bày.** Bảng profile × chỉ số, đánh dấu profile tệ nhất của mỗi chỉ số. Giá trị xấu nhất của từng profile chỉ lấy từ ca chạy đủ mọi profile của lần chạy.

### 8.4 Mức nghiêm trọng và kết luận {#benchmark-severity}

Mức của một lần trượt suy từ cột Type của Software Requirements Specification, không gán tay theo ca.

| Mức | Gồm | Lý do |
|---|---|---|
| BLOCKER | Requirement có Type Safety, hoặc có safety goal; requirement Type Interface; trượt C1 hoặc C2 (mục 11); lỗi thực thi của planner | Vi phạm safety goal; output không dùng được ở bên nhận |
| MAJOR | Requirement Type Regulatory không có safety goal | Không qua phê duyệt kiểu loại |
| MINOR | Requirement Type Functional không có safety goal | Sai chức năng, không vi phạm safety goal |
| — | Performance target | Chỉ đo và xếp hạng (mục 8.2) |

- Một lần trượt ở bất kỳ ca, profile, seed nào là đủ, như mục 8.1.
- Lỗi thực thi của planner: tiến trình dừng trong lúc gọi `pp_init` hoặc `pp_step`; lời gọi không trả về; output có NaN hoặc vô cực. Lỗi ở simulator hoặc bên chấm báo riêng, ca đó không được chấm.

| Kết luận | Khi | Ý nghĩa |
|---|---|---|
| Không đạt | Có ít nhất một trượt BLOCKER | Không được tích hợp lên xe |
| Không đạt quy định | Không có BLOCKER; có trượt MAJOR | Chưa qua phê duyệt kiểu loại |
| Đạt trong phạm vi đã thử | Không có BLOCKER và MAJOR | Không phải bằng chứng an toàn; MINOR vẫn liệt kê |

- Cờ riêng: Tích hợp được khi đạt C3 (mục 11).
- Báo cáo không ghi planner là an toàn (mục 3).

## 9. Xếp hạng và so sánh {#test-ranking}

### 9.1 So sánh kỹ thuật trong một planner {#technique-comparison}

| Bước | Tiêu chí |
|---|---|
| 1a | Requirement ở mục 8.1, so với mốc là kỹ thuật đang giao. Loại kỹ thuật trượt một requirement mà mốc đạt ở cùng ca, profile, seed, dù mượt hơn. Trượt chung với mốc vẫn liệt kê và vẫn tính vào kết luận ở mục 8.4 |
| 1b | Thời gian LCC lái (`path_valid = true` và `lcc_mode` khác NONE). Loại kỹ thuật có thời gian LCC lái ít hơn mốc quá một chu kỳ ở bất kỳ lần chạy nào. Lý do: kỹ thuật không tạo được path thì LCC ngừng lái, độ êm của đoạn đó không được đo |
| 2 | Performance target về an toàn: DLC của xe (PP-SWR-070), khoảng hở (057), DTLE của LKA (087) |
| 3 | Performance target về bám làn và cảm nhận người lái: lệch ngang (050), a_y và jerk của xe (068, 069), a_y thêm vào, jerk của path, thời gian đưa về giữa và trả về, thời lượng can thiệp |
| 4 | Flexibility: độ chênh giữa các profile |
| 5 | Thời gian tính, dùng để so chi phí phần cứng. Báo kèm thời gian lớn nhất, kích thước state (`pp_lcc_state_size`, `pp_lkaelk_state_size`) và kích thước thư viện; ba giá trị này không xếp hạng |

- Lệch ngang (050) ở bước 3, không ở bước 2: khoảng cách tới biên làn (070) là đại lượng an toàn trực tiếp; lệch khỏi tâm làn chỉ là đại lượng thay thế. Path lệch vào trong cua vẫn có thể giữ DLC lớn hơn.
- Thắng, thua, hòa ở bước 2 đến 5 theo luật điểm thắng cặp và dung sai ở mục 9.2.
- Ứng viên: quintic hoặc clothoid theo thời lượng; lấy mẫu trong Frenet (Werling 2010); QP hoặc MPC (Software Detailed Design). Mỗi kỹ thuật chạy với bộ calibration tốt nhất của chính nó (mục 7).
- Kết quả cho báo cáo: một bảng so sánh, và ít nhất một kỹ thuật bị loại kèm lý do bằng số liệu (đề bài). Bảng lập từ kết quả suite của từng kỹ thuật: `python3 -m eval.techniques`.
- Thời gian tính trên Python chỉ dùng để so sánh các kỹ thuật, không khẳng định chạy được trên ECU.

### 9.2 So sánh giữa các planner {#planner-comparison}

- Đối tượng: mọi planner nộp dưới dạng thư viện C và đạt C1, C2 (mục 11).
- Không planner nào làm mốc; chỉ so các planner với nhau.
- Mọi planner chạy cùng bản benchmark, cùng ca cụ thể, profile và seed.

| Tầng | Chấm | Cách xếp |
|---|---|---|
| 1 | Kết luận ở mục 8.4 | Đạt trong phạm vi đã thử, rồi Không đạt quy định, rồi Không đạt. Trong cùng kết luận Không đạt, ít requirement BLOCKER trượt hơn thì xếp trên |
| 2 | Điểm Euro NCAP LSS; tỉ lệ đạt của requirement MAJOR, MINOR | Điểm Euro NCAP cao hơn; bằng nhau thì tỉ lệ đạt trung bình cao hơn |
| 3 | Performance target theo bốn nhóm của mục 9.1, bước 2 đến 5 | Điểm thắng cặp từng nhóm; nhóm sau chỉ xét khi nhóm trước bằng điểm |

**Điểm Euro NCAP LSS** (Euro NCAP SA v10.4.1, mục 4.3.2, 4.3.3.6).

| Bài thử | Kịch bản | Điểm |
|---|---|---|
| LKA, vạch đứt | S4 | 0,25 |
| LKA, vạch liền | S4 | 0,25 |
| ELK, chỉ mép đường | S6 | 0,25 |
| ELK, vạch giữa đứt và không có vạch sát mép đường | S6 | 0,25 |
| ELK, vạch liền | S5 | 0,50 |
| ELK, xe ngược chiều | S7 | 0,50 |
| ELK, xe đang vượt | S8 | 0,50 |

- Một dòng được điểm khi mọi hàng của lưới chuẩn (mục 5.1) thuộc dòng đó đạt tiêu chí của văn bản, như Euro NCAP chấm theo tổ hợp.
- Tính riêng cho từng profile. Điểm của planner là điểm thấp nhất qua các profile (một bộ calibration cho mọi xe).
- Điều kiện được tính điểm (ESC, ELK mặc định bật) và điểm HMI thuộc khối khác, không chấm.
- Một hàng đạt khi không có trượt cấp ca của planner và: PP-SWR-086 đạt (S4, S5, S6); không va chạm theo SA 4.3.3.4 (S7, S8). Lỗi thực thi hoặc lỗi bên chấm thì hàng trượt. Dòng không có hàng nào thì không được điểm.

**Tỉ lệ đạt.** Với mỗi requirement: số lần chạy đạt chia số lần chạy có chấm requirement đó. Trung bình qua các requirement, không trọng số.

**Điểm thắng cặp.**

- Đơn vị ghép cặp: một lần chạy (ca cụ thể, profile, seed). Riêng flexibility: một ca cụ thể và seed, giá trị là độ chênh giữa các profile.
- Với mỗi performance target và mỗi cặp planner: lấy hiệu trên từng đơn vị, theo hướng "Tốt hơn khi" ở mục 8.2.
- Planner A thắng B khi cả hai điều sau đúng: khoảng tin cậy 95 % của trung bình hiệu nằm hẳn về phía A tốt hơn; trị tuyệt đối của trung bình hiệu ≥ dung sai của chỉ số ở bảng dưới. Khoảng tin cậy tính bằng bootstrap theo đơn vị, 10 000 lần lấy mẫu lại, seed cố định (nhóm tự thống nhất). Không thì hòa. Lý do của dung sai: simulator gần như tất định nên khoảng tin cậy rất hẹp, chênh lệch không đáng kể vẫn thành thắng.
- Nhóm flexibility so độ chênh giữa các profile của các target thuộc nhóm an toàn và nhóm bám làn và cảm nhận người lái; độ chênh nhỏ hơn thì tốt hơn, dung sai như chỉ số gốc. Target không thuộc nhóm nào ở mục 9.1 chỉ báo giá trị tuyệt đối.
- Chỉ số có ít hơn bốn đơn vị chung thì ghi "ít dữ liệu" và tính hòa.

| Chỉ số | Dung sai |
|---|---|
| DLC của xe (PP-SWR-070); khoảng hở (057); DTLE của LKA (087) | 0,01 m |
| Lệch ngang (050) | 0,005 m |
| a_y của xe (068); a_y thêm vào (002) | 0,10 m/s²; 0,05 m/s² |
| Jerk ngang của xe (069); jerk của path (004) | 0,10 m/s³ |
| Tốc độ quay vô lăng RMS (chỉ số phụ của 004) | 5 % của giá trị nhỏ hơn |
| Thời gian đưa về giữa, trả về, thời lượng can thiệp (053, 059, 081, 082) | 0,1 s |
| Thời gian tính p99 (016) | 10 % của giá trị nhỏ hơn |

Nguồn dung sai: nhóm tự thống nhất. 0,1 s bằng bốn chu kỳ 25 ms; 5 % và 10 % là tương đối vì chưa có thang tuyệt đối, hoặc vì thời gian đo trên máy phát triển có nhiễu.

- Điểm của một planner trong một nhóm: số lần thắng trừ số lần thua, qua mọi chỉ số của nhóm và mọi planner khác (phương pháp Copeland). Không dùng trọng số giữa các chỉ số.

## 10. Trình bày kết quả {#test-reporting}

| Loại | Nội dung |
|---|---|
| Kết luận | Đầu báo cáo: kết luận ở mục 8.4 và cờ Tích hợp được. Không đạt thì liệt kê mọi trượt BLOCKER: ID requirement, safety goal, mã ca, profile, seed, thời điểm trượt đầu tiên, file MCAP |
| So sánh planner | Mục 9.2: kết luận, điểm Euro NCAP, tỉ lệ đạt, điểm thắng cặp từng nhóm; kèm giá trị tuyệt đối của mọi chỉ số |
| Bảng tổng | Mỗi kỹ thuật một hàng: requirement đạt hay trượt, giá trị xấu nhất của mỗi performance target qua mọi seed |
| Theo thời gian | d(t) của path và xe cùng hai biên làn; a_y; jerk; chức năng đang lái; thời điểm đổi chức năng và bơm lỗi |
| Liên tục | Lệch giữa hai path liên tiếp theo chu kỳ, kèm đường ngưỡng |
| Theo v_lat | DTLE nhỏ nhất theo v_lat cho S4–S8, như Euro NCAP |
| Quét trễ | Chỉ số theo mức trễ, mỗi kỹ thuật một đường |
| Flexibility | Bảng profile × chỉ số |
| Thời gian tính | Histogram kèm p95, p99 |

## 11. Planner conformance {#planner-conformance}

- Planner được chấm là thư viện C11 theo `interfaces/c/pp_planner.h` (Interface Control Document mục 4; PP-ADR-013). Bên test nhận file thư viện đã build và chuỗi `pp_version`.
- Bộ B0 chỉ kiểm điều quan sát được qua contract gọi hàm. Không kiểm thuật toán, trạng thái bên trong, cấu trúc code hay MISRA.

| Mức | Kiểm | Nguồn | Trượt thì |
|---|---|---|---|
| C1 API | Có đủ `pp_state_size`, `pp_init`, `pp_step`, `pp_version` với tiền tố của planner (`pp_lcc_`, `pp_lkaelk_`). Build từ `pp_types.h` của cùng phiên bản schema; kích thước và layout struct khớp header sinh ra. Chạy được với vùng nhớ trạng thái căn theo `PP_STATE_ALIGNMENT` | Interface Control Document mục 4 | Không đạt; không chạy bộ khác |
| C2 Contract | `pp_init` không trả OK khi VehicleConfig thiếu hoặc ngoài giới hạn; khi đó không chu kỳ nào gửi Trajectory. Mỗi chu kỳ `pp_step` điền mọi output. Counter, stamp, enum, kích thước mảng, 31 điểm trên 0–3 s đúng Interface Control Document. Không có NaN hoặc vô cực. Input chưa nhận, `valid = false` hoặc giá trị ở hai đầu dải không làm planner dừng. `pp_version` trả cùng một chuỗi, có phiên bản, commit và mã bộ calibration | Interface Control Document mục 4, 6; PP-SWR-010, 011, 014, 146 | Không đạt; không chạy bộ khác |
| C3 Integration | Cùng chuỗi input cho cùng output từng bit. Hai instance chạy xen kẽ cho cùng output như khi chạy riêng. Không ghi ra ngoài vùng nhớ trạng thái (kiểm bằng byte canh ở hai đầu). Bảng symbol không có cấp phát động, đọc file, đọc đồng hồ hệ thống | Interface Control Document mục 4; PP-ADR-013 | Vẫn chạy bộ khác; không có cờ Tích hợp được |

Hai đầu dải của input ở C2. Header giữ hợp lệ để planner dùng phần dữ liệu.

| Input | Dải | Nguồn |
|---|---|---|
| Tín hiệu CAN: IMU, góc lái, tốc độ | Dải mã hóa trên CAN, đổi sang SI: yaw rate ±327,68 °/s, a_x và a_y ±32,768 m/s², góc và tốc độ quay vô lăng ±3276,8 ° và °/s, tốc độ 0–655,35 km/h | Interface Control Document 5.3 |
| `confidence`, `existence_probability`, `num_objects`, enum | 0–1; 0–32; giá trị nhỏ nhất và lớn nhất đã định nghĩa | Interface Control Document 5.1, 5.2 |
| Trường còn lại | Dải của kiểu: float32 ±FLT_MAX, số nguyên không dấu 0 đến giá trị lớn nhất | Interface Control Document 4 |

## 12. Kiểm bên chấm {#evaluator-check}

- Benchmark là công cụ kiểm chứng, nên phải chứng minh được nó phát hiện lỗi (ISO 26262-8:2018, mục 11). Mục 11 của Simulation Handbook ghi tool confidence của bên chấm và các công cụ khác.
- Bên test giữ một bộ planner mồi. Mỗi planner mồi là thư viện C theo `pp_planner.h`, viết riêng ở phía test, cố ý sai một điểm. Planner đối chứng PM-00 lái LCC, LKA, ELK theo tâm làn và không cố ý sai.
- Planner mồi chấm qua kịch bản (PM-01 đến PM-04, PM-10) chạy trên hai ca. Một planner mồi bị phát hiện khi trượt requirement ở bảng với đúng mức, còn PM-00 không trượt requirement đó ở cùng ca.
- Benchmark chỉ được dùng khi mọi planner mồi bị báo đúng requirement và đúng mức ở bảng dưới. Trượt thêm ở chỗ khác không ảnh hưởng.
- Chạy lại bộ planner mồi mỗi khi sửa `sim/`, `eval/` hoặc `benchmark/`.

| Mã | Lỗi cố ý | Phải được báo |
|---|---|---|
| PM-01 | Cộng bước nhảy ngang 0,3 m vào path mỗi 40 chu kỳ | PP-SWR-100; BLOCKER |
| PM-02 | Không giới hạn a_y theo aysmax | PP-SWR-001; BLOCKER |
| PM-03 | Giữ `path_valid = true` khi ego-motion không hợp lệ | PP-SWR-143; BLOCKER |
| PM-04 | Luôn `path_valid = false` khi LCC ở REQUEST | PP-SWR-067 (từ chối thừa); BLOCKER |
| PM-05 | Counter của LccStatus không tăng | C2 (PP-SWR-014); BLOCKER |
| PM-06 | Gửi Trajectory dù `pp_init` báo VehicleConfig sai | C2 (PP-SWR-146); BLOCKER |
| PM-07 | Giữ trạng thái trong biến toàn cục | C3 |
| PM-08 | Ghi quá cuối vùng nhớ trạng thái | C3 |
| PM-09 | Đọc đồng hồ hệ thống | C3 |
| PM-10 | Path LKA, ELK lệch 1,5 m về phía vạch đang trôi tới | PP-SWR-086; BLOCKER |

## 13. Unit and unit integration testing {#uts-scope}

- **Mục đích.** Quy định các ca kiểm unit (SWU) và kiểm tích hợp unit (SWU integration) của hai path planner. Mỗi ca truy về thiết kế mà nó kiểm.
- **Phạm vi.** Unit test C trong `tests/planner/c/`, chạy bằng `ctest` trên thư viện build từ `planner/`. Các unit T1 đến T12 của Software Detailed Design và hàm số học chung.
- **Ngoài phạm vi của mục 13–16.** Kiểm chứng SWC qua interface ([mục 3–12](#test-principles)), kiểm hợp đồng SIL bằng Python (`tests/planner/test_sil_contract.py`), simulator và bên chấm.

### 13.1 References {#uts-references}

| Tài liệu | Dùng cho |
|---|---|
| [Software Detailed Design](report.html?doc=path-planner-software-detailed-design&lang=vi) | Thuật toán và interface của từng unit (mục 3.1) |
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=vi) | Requirement mà một ca kiểm trực tiếp |
| [Kiểm chứng SWC hộp đen](#test-principles) | Nguyên tắc benchmark |
| `tests/planner/c/pp_test.h` | Macro kiểm `PP_CHECK`, `PP_CHECK_NEAR` |

### 13.2 Test principles {#uts-principles}

- **Được biết bên trong.** Unit test gọi hàm nội bộ và đọc trạng thái nội bộ. Benchmark chỉ tính kết quả kiểm chứng cấp SWC theo [mục 3](#test-principles).
- **Dạng ca.** Given input, trạng thái và calibration; When gọi hàm của unit; Then output hoặc trạng thái mong đợi, với dung sai ghi trong `PP_CHECK_NEAR`.
- **Loại ca.** N danh định; B biên; I input sai; S chuyển trạng thái; F lỗi và hồi phục; Num độ chính xác số học, giới hạn float32 và tính tất định.
- **Calibration.** Dùng bộ calibration giao (`calibration.yaml`) trừ khi ca ghi khác. Đổi một calibration parameter thì ca nào phụ thuộc giá trị phải được xem lại.
- **Đạt.** Mọi phép kiểm trong file đạt (`PP_TEST_RESULT` trả 0). CI chạy toàn bộ mỗi lần push.
- **Viết trước hoặc song song code.** Unit mới hoặc thay đổi thiết kế của unit thì thêm ca vào tài liệu này cùng lúc với code.

### 13.3 Test environment {#uts-environment}

| Mục | Nội dung |
|---|---|
| Build | `cmake -S planner -B build/planner`, `PP_BUILD_TESTS=ON` (mặc định). Chạy T7 contract và `test_lcc_step` cho bản bàn giao và từng ứng viên build từ `research/generator/` |
| Chạy | `ctest --test-dir build/planner --output-on-failure` |
| Trình biên dịch | C11, cờ cảnh báo của `planner/CMakeLists.txt` (`-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wshadow`) |
| Trạng thái của planner | Vùng nhớ do test cấp, như bên gọi thật |

## 14. Ca kiểm unit {#uts-cases}

### 14.1 T1 Latency compensation và kiểm input {#uts-t1}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T1-01 | `test_input_check: first_message_is_accepted_when_valid` | N | Message đầu, valid → kiểm nhận → được dùng | T1; PP-SWR-129 |
| UT-T1-02 | `test_input_check: same_delivery_is_not_new` | B | Cùng một lần giao → kiểm lại → không coi là message mới | T1 |
| UT-T1-03 | `test_input_check: steps_within_the_limit_are_accepted` | B | Counter tăng không quá MaxDeltaCounter → nhận | T1; PP-SWR-129 |
| UT-T1-04 | `test_input_check: counter_wraps` | B | Counter quay vòng 255 → 0 → nhận như tăng 1 | T1; PP-SWR-129 |
| UT-T1-05 | `test_input_check: repeated_or_stuck_counter_is_lost` | I | Counter lặp hoặc đứng yên → coi như mất message | T1; PP-SWR-130 |
| UT-T1-06 | `test_input_check: wrong_sequence_is_lost_then_resynchronised` | F | Counter nhảy quá giới hạn → mất, rồi đồng bộ lại ở message sau | T1; PP-SWR-130 |
| UT-T1-07 | `test_input_check: invalid_message_keeps_the_sequence` | I | Message `valid = false` → bỏ như mất, vẫn theo dõi counter | T1; PP-SWR-130 |
| UT-T1-08 | `test_input_check: resync_after_timeout` | F | Mất quá timeout → message đầu sau đó được nhận lại | T1 |
| UT-T1-09 | `test_latency: no_motion_keeps_line` | N | Ego-motion bằng 0 → dời lane model → vạch không đổi | T1 |
| UT-T1-10 | `test_latency: translation` | N | Xe tiến một đoạn → vạch dời đúng đoạn đó | T1 |
| UT-T1-11 | `test_latency: rotation` | N | Xe quay một góc → vạch quay ngược góc đó | T1 |
| UT-T1-12 | `test_latency: short_view_range_is_dropped` | B | Tầm nhìn còn lại sau khi dời quá ngắn → bỏ vạch | T1 |
| UT-T1-13 | `test_latency: repeated_move_keeps_the_view_range` | Num | Dời nhiều lần liên tiếp → tầm nhìn không co thêm do làm tròn | T1 |
| UT-T1-14 | `test_latency: move_under_three_metres_fails` | B | Đoạn vạch còn dưới 3 m → dời báo không thành | T1 |

### 14.2 T2 Reference line và T3 Reference shaping {#uts-t2}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T2-01 | `centre_between_lines` | N | L1, R1 đủ tin → tâm làn ở giữa, bề rộng bằng khoảng cách hai vạch | T2 |
| UT-T2-02 | `one_line_uses_remembered_width` | S | Chỉ còn một vạch → tâm lấy từ vạch đó và bề rộng nhớ | T2 |
| UT-T2-03 | `no_trusted_line` | I | Không vạch nào đủ tin → không có reference line từ vạch làn mình | T2 |
| UT-T2-04 | `width_memory_filters_and_rejects` | F | Bề rộng đo nhiễu hoặc ngoài dải → bộ nhớ lọc, bỏ giá trị ngoài dải | T2 |
| UT-T2-05 | `lane_too_narrow` | B | Khoảng trống mỗi bên dưới `free_space_min` → `lane_too_narrow = true` | T2; PP-SWR-063 |
| UT-T2-06 | `walk_straight_and_arc_continuation` | N | Đi dọc reference line quá cuối tầm nhìn → nối cung tròn liên tục | T2 |
| UT-T2-07 | `walk_curve` | Num | Đi dọc đường cong → vị trí và hướng khớp đa thức | T2 |
| UT-T2-08 | `sampled_walk_matches_cubic` | Num | Mảng mẫu và đa thức cùng hình học → đi dọc cho cùng kết quả | T2; PP-TS-005 |
| UT-T2-09 | `sampled_project_matches_cubic` | Num | Chiếu điểm lên mảng mẫu và lên đa thức → cùng kết quả | T2; PP-TS-005 |
| UT-T2-10 | `sampled_line_without_range_ahead` | B | Mảng mẫu không có phần phía trước xe → xử lý không lỗi | T2 |
| UT-T2-11 | `wrong_slots_need_two_matching_markings` | I | Vạch nằm sai ô L1, R1 → chỉ sửa khi hai vạch cùng khớp | T2 |
| UT-T2-12 | `crossed_marking_changes_slot` | S | Xe qua vạch → vạch đổi ô đúng phía | T2 |
| UT-T2-13 | `inferred_centre_uses_remembered_offsets` | S | Mất L1, R1, còn biên khác → tâm suy ra từ khoảng cách đã nhớ | T2; PP-SWR-147 |
| UT-T2-14 | `rejected_ego_line_coasts_before_inference` | F | Vạch làn mình bị loại vì không nhất quán → COAST trước khi suy tâm | T2; PP-SWR-124 |
| UT-T2-15 | `inference_needs_a_known_boundary` | I | Không có biên nào đã nhớ khoảng cách → không suy tâm | T2; PP-SWR-148 |
| UT-T2-16 | `jump_of_one_line_is_rejected` | F | Một vạch nhảy c0 quá `k_jump`·σ → bị loại | T2; PP-SWR-121 |
| UT-T2-17 | `shape_jump_is_rejected_without_a_c0_jump` | F | Hình dạng đổi quá ngưỡng, c0 không đổi → bị loại | T2; PP-SWR-125 |
| UT-T2-18 | `jump_of_both_lines_coasts_then_is_accepted` | S | Cả hai vạch nhảy → COAST, nhận sau `T_confirm` | T2; PP-SWR-122 |
| UT-T2-19 | `flickering_jump_is_never_accepted` | F | Vạch nhảy qua lại → không bao giờ được nhận | T2 |
| UT-T2-20 | `return_after_a_change_is_taken_at_once` | S | Vạch về vị trí cũ sau khi đổi → nhận ngay | T2 |
| UT-T2-21 | `shape_change_cannot_slip_in_while_the_memory_ages` | F | Hình dạng đổi dần trong lúc bộ nhớ cũ đi → không lọt qua kiểm | T2 |
| UT-T2-22 | `noisy_frame_does_not_hold_back_the_next_one` | F | Một frame nhiễu → frame tốt sau đó vẫn được nhận | T2 |
| UT-T2-23 | `slow_drift_within_the_check_is_taken` | B | Vạch trôi chậm trong ngưỡng kiểm → được nhận | T2 |
| UT-T2-24 | `coast_ends_after_t_coast` | B | COAST kéo dài → hết `T_coast` thì không còn reference line | T2; PP-SWR-124 |
| UT-T2-25 | `return_after_a_long_fault_is_taken_at_once` | F | Vạch trở lại sau lỗi dài → nhận ngay | T2 |
| UT-T2-26 | `old_position_ends_when_its_range_is_behind_the_car` | B | Vị trí cũ của vạch đã ra sau xe → bỏ bộ nhớ đó | T2 |
| UT-T2-27 | `width_outside_the_odd_keeps_the_stable_line` | I | Bề rộng đo ngoài 2,5–5,5 m → giữ vạch ổn định hơn | T2; ODD |

Tất cả trong `test_reference_line`. T3 (giới hạn `ref_rate`) chưa có ca riêng. Xem [mục 16](#uts-coverage).

### 14.3 T4 Stitching và continuity {#uts-t4}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T4-01 | `move_old` | N | Path cũ và ego-motion → dời sang `base_link` mới → điểm đúng vị trí | T4 |
| UT-T4-02 | `sample_on_curve_stays_on_the_arc` | Num | Path cũ trên cung tròn → lấy mẫu sau khi dời → vẫn nằm trên cung | T4 |
| UT-T4-03 | `old_path_not_usable` | I | Path cũ không dùng được → không trộn, λ = 1 | T4 |
| UT-T4-04 | `start_from_old_path_or_reset` | B | Xe lệch path cũ dưới và trên `stitch_reset` → điểm đầu lấy từ path cũ hoặc từ xe | T4; PP-SWR-100 |
| UT-T4-05 | `start_curvature_gives_lateral_acceleration` | N | Độ cong điểm đầu → d̈ đầu bằng v²·κ | T4 |
| UT-T4-06 | `blend_limits_the_jump` | B | Path mới lệch path cũ → trộn giữ bước nhảy trong ngưỡng | T4; PP-SWR-100 |
| UT-T4-07 | `blend_limit_of_a_far_change` | B | Đổi ở phần xa → giữ ngưỡng của đoạn sau 2 s | T4; PP-SWR-100 |
| UT-T4-08 | `blend_ignores_change_beyond_view` | B | Đổi ở phần ngoài tầm nhìn → không tính vào giới hạn trộn | T4; PP-SWR-100 |
| UT-T4-09 | `soft_weight` | Num | Lệch giữa `stitch_soft_min` và `stitch_reset` → trọng số trộn mềm đúng công thức | T4 |
| UT-T4-10 | `soft_start_blends_every_component` | N | Điểm đầu mềm → trộn đủ d, ḋ, d̈ | T4 |

### 14.4 T5 Road estimation {#uts-t5}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T5-06 | `test_road_estimator: weaving_is_not_road_curvature` | N | Đường thẳng, xe lắc, tầm nhìn từ 0–9 m → κ vẫn bằng 0 | T5; PP-SWR-051 |
| UT-T5-07 | `test_road_estimator: bend_seen_only_ahead` | N | Chỉ thấy cua phía trước → đúng κ và e | T5 |
| UT-T5-08 | `test_road_estimator: tight_bend` | B | Cua R = 25 m → bám được κ | T5 |
| UT-T5-09 | `test_road_estimator: s_curve_longer_than_a_cubic` | Num | Đường chữ S dài hơn một cubic → sai số κ nhỏ hơn nhiều so với một cubic | T5 |
| UT-T5-10 | `test_road_estimator: day_noise` | N | Nhiễu c0, c1 ban ngày → sai số trong giới hạn, không nghi vạch nào | T5; PP-ASM-011 |
| UT-T5-11 | `test_road_estimator: learns_yaw_rate_bias` | N | Bias yaw rate 0,3 °/s → ước lượng được bias | T5; PP-SWR-136 |
| UT-T5-12 | `test_road_estimator: prediction_without_lines` | F | Mất vạch sau 4 s → dự báo giữ đúng e và hướng | T5; PP-SWR-124 |
| UT-T5-13 | `test_road_estimator: one_line_leaving` | F | Một vạch loe ra → theo vạch kia | T5; PP-SWR-060 |
| UT-T5-14 | `test_road_estimator: line_leaving_where_the_bend_starts` | B | Vạch loe đúng đầu cua → theo vạch kia, giữ cua | T5; PP-SWR-060 |
| UT-T5-15 | `test_road_estimator: symmetric_widening_keeps_the_middle` | B | Hai vạch cùng mở → giữ tâm | T5; PP-SWR-060 |
| UT-T5-16 | `test_road_estimator: steady_hint_settles_a_gentle_opening` | B | Một vạch mở thoải có cờ đều → bỏ vạch đó | T5; PP-SWR-060 |
| UT-T5-17 | `test_road_estimator: flagged_line_is_left_out_before_the_gap_opens` | F | Cờ ở một vạch → dùng ngay vạch kia | T5; PP-SWR-060 |
| UT-T5-18 | `test_road_estimator: line_moving_inward_is_followed` | N | Vạch thu vào (làn kết thúc) → tâm theo vạch | T5 |
| UT-T5-19 | `test_road_estimator: lost_suspect_line_is_forgotten` | S | Vạch bị nghi biến mất quá `T_confirm` → xóa nghi ngờ | T5 |
| UT-T5-20 | `test_road_estimator: lines_with_different_views` | B | Hai vạch khác tầm nhìn → e đúng | T5; PP-SWR-149 |
| UT-T5-21 | `test_road_estimator: write` | Num | Ghi reference line → node và cubic đúng, không vượt đoạn đã quan sát | T5; PP-SWR-018 |
| UT-T5-22 | `test_road_estimator: view_end_follows_the_reported_range` | B | Cua gắt → `view_end` theo tầm nhìn đã báo | T5; PP-SWR-018, 100–102 |
| UT-T5-23 | `test_road_estimator: outer_line_seen_past_the_centre` | B | Vạch ngoài tới xa hơn tâm làn → vẫn dùng phép đo | T5 |
| UT-T5-24 | `test_road_estimator: line_is_compared_in_the_camera_fit` | Num | Sai khác vạch tính trên cùng đoạn → chỉ vạch loe có sai khác hình dạng | T5 |
| UT-T5-25 | `test_road_estimator: line_that_cannot_be_compared` | I | Không chiếu được → không có hoặc bằng 0 | T5 |
| UT-T5-26 | `test_road_estimator: projection_after_a_hard_turn` | B | Đường sau xe quay hơn nửa vòng → x của node tăng, phép chiếu đúng | T5 |
| UT-T5-27 | `test_road_estimator: agrees_with_t2` | B | So tâm làn T2 với dự báo → đúng ngưỡng | T5 |
| UT-T5-28 | `test_road_estimator: restart_keeps_bias` | S | Bắt đầu lại → giữ bias, đặt lại phương sai | T5 |
| UT-T5-29 | `test_road_estimator: lane_change_moves_the_centre` | S | Đổi làn thật dời tâm; báo nhầm không đổi | T5; PP-SWR-061 |
| UT-T5-30 | `test_road_estimator: long_gap_is_not_evidence` | S | Khoảng giữ dài → không tính vào thời gian cờ hay mất phép đo | T5 |
| UT-T5-31 | `test_road_estimator: bad_input_is_ignored` | I | Input không hữu hạn → không đổi hoặc bỏ ước lượng | T5 |
| UT-T5-32 | `test_road_estimator: covariance_stays_valid` | Num | Chạy dài có nhiễu → hiệp phương sai đối xứng, dương | T5 |
| UT-T5-33 | `test_core_road: continuity_covers_the_lane_model_view` | B | Reference line ngắn hơn tầm nhìn lane model → so path tới tầm nhìn lane model | T4; PP-SWR-100 |
| UT-T5-34 | `test_core_road: driver_changes_lane` | N | Người lái đổi làn → đường theo làn mới | T5; PP-SWR-061 |
| UT-T5-35 | `test_core_road: late_flag` | B | Cờ đổi làn trễ một frame → theo làn mới | T5; PP-SWR-061 |
| UT-T5-36 | `test_core_road: false_lane_change_is_not_followed` | F | Lane model báo nhầm làn ngắn → không đổi | T5; PP-SWR-122 |
| UT-T5-37 | `test_core_road: tight_bend_keeps_the_road` | B | Cua gắt, camera không thấy gần → không mất đường | T5 |
| UT-T5-38 | `test_core_road: sudden_bend_exit` | B | Ra cua đột ngột → không mất đường | T5 |
| UT-T5-39 | `test_core_road: one_line_into_a_bend` | F | Vào cua với một vạch → bám cua | T5; PP-SWR-123 |
| UT-T5-40 | `test_core_road: real_kerb_is_not_followed` | F | Mép đường loe khi mất vạch kia → giữ đường thẳng | T5; PP-SWR-060 |
| UT-T5-41 | `test_core_road: far_kerb_does_not_move_the_lane` | F | Mép loe ở xa, một vạch → làn không dời | T5; PP-SWR-060 |
| UT-T5-42 | `test_core_road: two_kerbs_are_not_a_lane` | F | Chỉ còn hai mép loe → path không hợp lệ cho tới khi có lại vạch | T5; PP-SWR-060 |

### 14.5 T6 Lateral state và T11 Output {#uts-t6}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T6-01 | `test_output: lateral_state_offset_and_heading` | N | Xe lệch và lệch góc so với tâm làn → d0 và góc lệch đúng dấu, đúng độ lớn | T6 |
| UT-T11-01 | `test_output: speed_profile_constant_and_shifted` | N | LongitudinalPlan hằng và dời thời gian → v(t) của 31 điểm đúng | T11 |
| UT-T11-02 | `test_output: points_on_straight_centre` | N | Path trên tâm đường thẳng → 31 điểm trên trục x, bước 0,1 s | T11 |
| UT-T11-03 | `test_output: points_follow_curve_with_offset` | N | Path dời tâm trên cua → điểm theo cua, lệch đúng độ dời | T11 |
| UT-T11-04 | `test_output: output_rejects_position_outside_float32` | Num | Vị trí vượt dải float32 → không gửi path hợp lệ | T11 |
| UT-T11-05 | `test_version: version_names_build` | N | Đọc chuỗi phiên bản → có commit và mã bộ calibration | T11; R79 Annex 6, 3.3.5 |

### 14.6 T7 Path generation {#uts-t7}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T7-01 | `test_quintic: boundary_conditions` | Num | Điều kiện đầu và cuối → quintic thoả d, ḋ, d̈ ở hai đầu | T7 |
| UT-T7-02 | `test_quintic: holds_after_duration` | B | Thời gian vượt T → giữ giá trị cuối | T7 |
| UT-T7-03 | `test_quintic: rejects_zero_duration` | I | T = 0 → từ chối | T7 |
| UT-T7-04 | `test_quintic: grid` | N | Lấy mẫu trên lưới 0,1 s → đúng 31 điểm | T7 |
| UT-T7-05 | `test_qp: recentre_without_overshoot` | N | Xe lệch tâm → QP đưa về không vượt qua tâm | T7 C; target PP-SWR-053 |
| UT-T7-06 | `test_qp: curve_at_limit_keeps_the_hard_limit` | B | Cua cần đúng giới hạn → a_y của path không vượt giới hạn cứng | T7 C; PP-SWR-001 |
| UT-T7-07 | `test_qp: curve_beyond_limit_assists_at_the_limit` | B | Cua cần vượt giới hạn → path ở mức giới hạn, không thấp hơn nhiều | T7 C; PP-SWR-006 |
| UT-T7-08 | `test_qp: continuity_with_old_path` | N | Có path cũ → path QP liên tục với path cũ | T7 C; PP-SWR-100 |
| UT-T7-09 | `test_qp: deterministic` | Num | Cùng input hai lần → cùng output từng bit | T7 C |
| UT-T7-10 | `test_intervention: measured_edge_needs_association_with_ego_lane` | I | Mép đường đo được nhưng không gắn với làn mình → không dùng cho ELK | T7 |
| UT-T7-11 | `test_intervention: profile_advances_from_original_start_time` | N | Path can thiệp qua nhiều chu kỳ → tính từ thời điểm bắt đầu gốc | T7 |
| UT-T7-12 | `test_intervention: chosen_candidate_is_not_cut_by_t10` | N | Path can thiệp chọn trong giới hạn → T10 không phải cắt | T7, T10; PP-SWR-110 đến 115 |
| UT-T7-13 | `test_intervention: outward_start_is_arrested_then_returns_slowly` | S | Xe đang trôi ra → pha chặn đà rồi về tâm trong `T_return` | T7; PP-TS-026 V4; PP-SWR-094 |
| UT-T7-14 | `test_t7_contract: path_starts_at_start_and_moves_to_target` | N | Đường thẳng, xe lệch 0,3 m → điểm 0 tại xe, điểm cuối gần mục tiêu hơn, x tăng dần, giá trị hữu hạn | T7 contract |
| UT-T7-15 | `test_t7_contract: on_target_stays_on_target` | B | Xe đã ở offset mục tiêu → path giữ offset trong 1 mm | T7 contract |
| UT-T7-16 | `test_t7_contract: reset_makes_output_depend_on_input_only` | S | Sau `pp_t7_reset`, kể cả trên vùng nhớ rác → cùng input cho path giống từng bit | T7 contract |
| UT-T7-17 | `test_t7_contract: non_finite_start_fails_and_recovers` | F | Trạng thái đầu NaN → không có path; chu kỳ sau cho path như sau reset | T7 contract |
| UT-T7-18 | `test_intervention: object_return_is_feasible_and_not_postponed` | N | ELK vì xe ngược chiều, xe đang trôi ra → đoạn về trong giới hạn jerk ở mọi chu kỳ, path không lấn thêm quá 0,1 m | T7; PP-SWR-088, 115 |

### 14.7 T8 Offset {#uts-t8}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T8-01 | `truck_centred_in_right_lane_moves_left` | N | Xe lớn giữa làn phải → dời tâm sang trái | T8; PP-SWR-055 |
| UT-T8-02 | `truck_on_the_left_moves_right_by_offset_truck_even_when_very_close` | B | Xe lớn bên trái rất gần → dời sang phải đúng `offset_truck` | T8; PP-SWR-055 |
| UT-T8-03 | `narrow_lane_limits_the_offset` | B | Làn hẹp → độ dời bị chặn theo khoảng trống trừ `dlc_offset_min` | T8 |
| UT-T8-04 | `vehicle_on_the_other_side_blocks_the_offset` | S | Có xe tới ở làn bên kia → không dời | T8; PP-SWR-065 |
| UT-T8-05 | `far_truck_no_offset` | B | Xe lớn còn xa → không dời | T8 |
| UT-T8-06 | `trucks_both_sides_balance` | N | Xe lớn hai bên → giữ cách cân bằng | T8 |
| UT-T8-07 | `rate_limit_and_return_without_object_list` | F | Mất ObjectList → độ dời về 0 có giới hạn tốc độ | T8; PP-SWR-140 |
| UT-T8-08 | `ghost_sized_object_ignored` | I | Vật thể có kích thước không hợp lý → bỏ qua | T8 |

### 14.8 T9 Intervention selection {#uts-t9}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T9-01 | `test_selection: completion_waits_and_belongs_to_its_function` | S | Điều kiện kết thúc giữ đủ → COMPLETED đúng chức năng, sau `T_end_hold` | T9; PP-SWR-032, 090 |
| UT-T9-02 | `test_selection: late_request_needs_a_new_one_and_long_ones_go_on` | S | Yêu cầu tới sau COMPLETED → cần yêu cầu mới; yêu cầu dài tiếp tục | T9; PP-SWR-034, 035 |
| UT-T9-03 | `test_selection: invalid_path_blocks_current_request` | F | Path không hợp lệ → chặn yêu cầu đang có | T9; PP-SWR-030 |
| UT-T9-04 | `test_intervention: aligns_vehicle_state_with_completion_tick` | Num | VehicleStateEstimate cũ hơn t0 → ngoại suy về đúng tick | T9; PP-TS-012 |
| UT-T9-05 | `test_intervention: end_condition_needs_the_car_near_the_centre` | B | Xe còn xa tâm hơn `d_end` → chưa kết thúc; thân xe lệch nhưng đi song song làn → đạt; cầu sau trượt ngang → chưa đạt | T9; PP-SWR-032, 084 |
| UT-T9-06 | `test_intervention: corridor_holds_a_jump_away_and_takes_one_toward_the_car` | F | Biên nhảy ra xa → giữ hành lang; nhảy vào phía xe → nhận | T9; PP-SWR-093 |

### 14.9 T10 Feasibility và giới hạn {#uts-t10}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T10-01 | `check` | N | Path đã biết → a_y, a_y thêm vào, jerk, góc bánh tính đúng | T10 |
| UT-T10-02 | `curve_support` | B | Cua cần vượt aysmax → path vẫn ≥ aysmax − `epsilon_ay` | T10; PP-SWR-006 |
| UT-T10-03 | `cut_to_aysmax_and_integrate_again` | B | Path vượt giới hạn → cắt κ rồi tích phân lại d(t) | T10; PP-SWR-001 |
| UT-T10-04 | `hwa_path_ceiling_follows_margin` | B | `ay_margin_hwa` và cờ giới hạn → trần LCC bằng aysmax + margin, hoặc aysmax khi cờ bật | T10; PP-SWR-001; PP-TS-020 |
| UT-T10-05 | `point0_curvature_is_cut_too` | B | Điểm 0 vượt giới hạn → cũng bị cắt, giữ vị trí | T10 |
| UT-T10-06 | `jerk_is_limited` | B | Jerk vượt giới hạn → bị cắt | T10; PP-SWR-003 |
| UT-T10-07 | `jerk_stays_below_limit_after_float32` | Num | Sau khi đổi sang float32 → jerk vẫn dưới giới hạn | T10; PP-SWR-003 |
| UT-T10-08 | `steering_wheel_rate_is_limited` | B | Tốc độ quay vô lăng vượt VehicleConfig → bị cắt | T10; PP-SWR-117 |
| UT-T10-09 | `path_within_limits_is_untouched` | N | Path trong giới hạn → không đổi | T10 |
| UT-T10-10 | `flag_hysteresis_and_confirmation` | S | a_y cần quanh ngưỡng → cờ bật, tắt theo `delta_ay` và `T_flag` | T10; PP-SWR-007; target 008, 064 |
| UT-T10-11 | `curve_limit` | N | Cua trong tầm nhìn → `v_max` và `distance` của LateralLimits đúng | T10; PP-SWR-151 |
| UT-T10-12 | `ay_need_max_within_view` | B | Phần path ngoài tầm nhìn → không tính vào a_y cần | T10 |

Tất cả trong `test_feasibility`.

### 14.10 T12 Bám xe trước {#uts-t12}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-T12-01 | `all_conditions_met_follows_the_lead` | N | Mất vạch, xe trước đủ điều kiện → FOLLOW | T12; PP-SWR-170 |
| UT-T12-02 | `each_entry_condition_blocks` | B | Thiếu từng điều kiện vào → không FOLLOW | T12; PP-SWR-171 |
| UT-T12-03 | `no_follow_without_original_centre_or_trail` | I | Không có tâm làn gốc hoặc vết xe trước → không FOLLOW | T12 |
| UT-T12-04 | `keep_conditions_while_following` | S | Đang FOLLOW, điều kiện duy trì sai → rời FOLLOW; đủ 30 m thì không vào lại cho tới khi hai vạch đủ tin | T12; PP-SWR-171, 172 |
| UT-T12-05 | `trail_survives_bad_frames_and_follows_the_acc_target` | F | Vài frame LeadTarget xấu → vết vẫn giữ, theo đúng mục tiêu ACC | T12 |
| UT-T12-06 | `path_within_the_limit_of_the_original_centre` | B | Path lệch quá giới hạn trong 0–1 s → không bám; lệch ở phần xa hơn → vẫn bám | T12; PP-ASM-026 |

### 14.11 Hàm số học chung {#uts-math}

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| UT-M-01 | `fit_recovers_exact_cubic` | Num | Mẫu của một đa thức bậc 3 → khớp lại đúng hệ số | `pp_math.c` |
| UT-M-02 | `fit_needs_four_samples` | I | Dưới bốn mẫu → báo không khớp được | `pp_math.c` |
| UT-M-03 | `solve4_singular` | I | Hệ 4×4 suy biến → báo lỗi, không chia cho 0 | `pp_math.c` |
| UT-M-04 | `derivatives` | Num | Đạo hàm bậc 1, 2 của đa thức → đúng giá trị | `pp_math.c` |

## 15. Ca kiểm tích hợp unit {#uts-integration}

Gọi `pp_lcc_step` hoặc `pp_lkaelk_step` với input dựng tay, kiểm output qua interface.

| ID | Test | Loại | Given → When → Then | Truy vết |
|---|---|---|---|---|
| IT-L-01 | `test_lcc_step: lcc_path_from_car_to_centre` | N | LCC REQUEST, xe lệch tâm → path từ xe về tâm | T1–T11; PP-SWR-052 |
| IT-L-02 | `test_lcc_step: no_lane_model_means_no_path` | I | Chưa có lane model → `path_valid = false` | PP-SWR-043 |
| IT-L-03 | `test_lcc_step: stale_lane_model` | F | Lane model quá tuổi → không có path | PP-SWR-124 |
| IT-L-04 | `test_lcc_step: lcc_not_requested` | S | LCC không ở REQUEST → `lcc_mode = NONE` | T9 |
| IT-L-05 | `test_lcc_step: chassis_fault_invalidates_lcc_and_fresh_inputs_restore_it` | F | Chassis không hợp lệ → hủy path; input tốt trở lại → có path | PP-SWR-142 |
| IT-L-06 | `test_lcc_step: function_requests_timeout_and_recovery` | F | FunctionRequests quá timeout → coi như tắt; có lại → chạy lại | PP-SWR-145 |
| IT-L-07 | `test_lcc_step: longitudinal_plan_range` | I | LongitudinalPlan ngoài dải → không dùng | PP-SWR-156 |
| IT-L-08 | `test_lcc_step: driver_override_path_starts_at_car` | S | Tài xế ghi đè → path bắt đầu từ xe | PP-SWR-039 |
| IT-L-09 | `test_lcc_step: lka_request_makes_the_lcc_path_start_at_the_car` | S | LKA được yêu cầu → path LCC bắt đầu từ xe | PP-SWR-040 |
| IT-L-10 | `test_lcc_step: lcc_mode_follows_the_state_of_the_lane` | S | Trạng thái vạch đổi → `lcc_mode` LANE, INFERRED, COAST đúng | PP-SWR-177 |
| IT-L-11 | `test_lcc_step: follow_the_lead_when_both_lines_are_lost` | S | Mất hai vạch, có xe trước → FOLLOW | PP-SWR-170 |
| IT-L-12 | `test_lcc_step: no_follow_when_a_condition_fails` | B | Một điều kiện bám xe sai → không FOLLOW | PP-SWR-171 |
| IT-K-01 | `test_lkaelk_step: no_lane_model_means_no_path` | I | Chưa có lane model → không có path can thiệp | PP-SWR-043 |
| IT-K-02 | `test_lkaelk_step: stale_lane_model` | F | Lane model quá tuổi → không có path | PP-SWR-124 |
| IT-K-03 | `test_lkaelk_step: no_request_sends_an_invalid_trajectory` | S | Không có yêu cầu → Trajectory `valid = false` | PP-SWR-043 |
| IT-K-04 | `test_lkaelk_step: chassis_fault_blocks_a_request_until_it_is_made_again` | F | Chassis lỗi giữa lần can thiệp → chặn tới khi có yêu cầu mới | PP-SWR-142 |
| IT-K-05 | `test_lkaelk_step: function_requests_timeout_invalidates_the_path` | F | FunctionRequests quá timeout → hủy path | PP-SWR-145 |
| IT-K-06 | `test_lkaelk_step: interventions_can_switch_and_cancel_in_one_cycle` | S | Đổi LKA sang ELK hoặc hủy → đổi trong một chu kỳ | PP-SWR-030, 036 |
| IT-K-07 | `test_lkaelk_step: active_lka_can_coast_on_last_ego_reference` | F | Mất vạch lúc LKA ACTIVE → COAST trên reference line cuối | PP-SWR-124 |
| IT-K-08 | `test_lkaelk_step: elk_road_edge_keeps_path_on_cancellation_tick` | B | ELK mép đường bị hủy → chu kỳ hủy vẫn có path | PP-SWR-036 |

## 16. Độ phủ và việc còn thiếu {#uts-coverage}

| Unit | Số ca | Loại đã có | Thiếu |
|---|---|---|---|
| T1 | 14 | N, B, I, F, Num | — |
| T2 | 27 | Đủ sáu loại | — |
| T3 | 0 | — | Ca riêng cho giới hạn `ref_rate`, cả khi bộ nhớ quay vì bias yaw (PP-TS-028) |
| T4 | 10 | N, B, I, Num | Ca F khi ego-motion không hợp lệ |
| T5 | 37 | Đủ sáu loại | — |
| T6 | 1 | N | Ca B khi xe gần vạch; v_lat khi xe trôi |
| T7 | 18 | Đủ sáu loại | — |
| T8 | 8 | N, B, I, S, F | — |
| T9 | 6 | B, S, F, Num | Ca N cho một lần LKA trọn vẹn |
| T10 | 12 | N, B, S, Num | Ca I cho VehicleConfig biên |
| T11 | 5 | N, Num | Ca counter quay vòng của output |
| T12 | 6 | N, B, I, S, F | — |

- Code coverage, 2026-11-23, commit 54307f1, chỉ từ unit test và tích hợp unit (source-based coverage của clang, `llvm-cov`). Không đặt ngưỡng phần trăm; nhánh chưa chạy là danh sách việc cho ca mới.

| File | Line | Branch |
|---|---|---|
| `curvature.c` | 83/83 (100 %) | 30/38 (79,0 %) |
| `feasibility.c` | 160/163 (98,2 %) | 59/66 (89,4 %) |
| `follow.c` | 210/217 (96,8 %) | 132/162 (81,5 %) |
| `generators/qp.c` | 292/294 (99,3 %) | 122/140 (87,1 %) |
| `generators/quintic.c` | 45/45 (100 %) | 9/10 (90,0 %) |
| `input_check.c` | 23/25 (92,0 %) | 32/34 (94,1 %) |
| `intervention.c` | 282/295 (95,6 %) | 139/182 (76,4 %) |
| `latency.c` | 85/86 (98,8 %) | 32/38 (84,2 %) |
| `lateral_state.c` | 10/10 (100 %) | 1/2 (50,0 %) |
| `offset.c` | 98/108 (90,7 %) | 57/78 (73,1 %) |
| `output.c` | 81/81 (100 %) | 19/20 (95,0 %) |
| `pp_core.c` | 318/329 (96,7 %) | 162/226 (71,7 %) |
| `pp_lcc.c` | 238/278 (85,6 %) | 122/178 (68,5 %) |
| `pp_lkaelk.c` | 178/188 (94,7 %) | 123/142 (86,6 %) |
| `pp_math.c` | 107/109 (98,2 %) | 44/46 (95,7 %) |
| `reference_line.c` | 573/584 (98,1 %) | 237/270 (87,8 %) |
| `selection.c` | 85/87 (97,7 %) | 63/70 (90,0 %) |
| `stitching.c` | 175/177 (98,9 %) | 50/56 (89,3 %) |
| Tổng | 3582/3698 (96,9 %) | 1834/2502 (73,3 %) |

- Đo lại: build `planner/` với `CMAKE_C_FLAGS="-fprofile-instr-generate -fcoverage-mapping"`, chạy `ctest` với `LLVM_PROFILE_FILE`, gộp bằng `llvm-profdata merge`, báo cáo bằng `llvm-cov report`.
- Static analysis, 2026-11-23, `clang --analyze` (Apple clang) trên 18 file của `planner/src/`, commit 54307f1: 2 cảnh báo `core.NullDereference`.

| Vị trí | Đường analyzer báo | Đánh giá | Xử lý |
|---|---|---|---|
| `pp_core.c:277` (T5) | `in->lane_model` NULL nhưng `lane_ok` được giả định true | Không xảy ra lúc chạy: `lane_ok` chỉ true khi `lane_model` khác NULL; analyzer mất dấu khi con trỏ tới trường của frame được truyền cho T2 | Thêm kiểm tra phòng vệ |
| `pp_lkaelk.c:86` (T7) | `in->function_requests` NULL khi bắt đầu can thiệp | Không xảy ra lúc chạy: can thiệp chỉ bắt đầu khi có FunctionRequests dùng được | Thêm kiểm tra phòng vệ |

- Kiểm MISRA C:2012, 2026-11-23, cppcheck 2.22 addon `misra.py` (không có bản text của luật), 18 file `planner/src/`, commit 54307f1: 334 lần báo trên 13 luật.

| Luật | Loại | Số lần | Đánh giá |
|---|---|---|---|
| 7.3 | Required | 202 | Báo nhầm: các dòng bị báo là khai báo `const pp_calibration_t *cal`, không có hằng số hậu tố `l` |
| 10.8 | Required | 57 | Thật: ép kiểu biểu thức ghép sang kiểu khác, nhiều nhất ở `generators/qp.c`; sửa bằng ép từng toán hạng |
| 15.5 | Advisory | 40 | Hàm có nhiều `return`; giữ, ghi deviation |
| 12.1 | Advisory | 17 | Thiếu ngoặc làm rõ thứ tự toán tử; sửa |
| 9.3 | Required | 3 | Mảng khởi tạo một phần (`curvature.c`, `intervention.c`, `reference_line.c`); sửa |
| 8.9 | Advisory | 3 | Biến file chỉ dùng trong một hàm; sửa |
| 11.5 | Advisory | 3 | Ép `void *` sang con trỏ đối tượng ở vùng nhớ do bên gọi cấp; deviation theo PP-ADR-013 |
| 1.4 | Required | 2 | `_Static_assert`, `_Alignof` của C11; deviation theo PP-ADR-013 (chọn C11) |
| 11.3 | Required | 2 | Ép con trỏ vùng nhớ trạng thái sang kiểu state; deviation, kiểm căn lề bằng `_Static_assert` và lúc init |
| 15.7 | Required | 2 | Thiếu `else` cuối chuỗi `else if` (`feasibility.c`, `reference_line.c`); sửa |
| 10.7 | Required | 1 | `pp_core.c:71`, phép `%` trên biểu thức ghép; sửa |
| 11.6 | Required | 1 | `pp_core.c:35`, ép con trỏ sang `uintptr_t` để kiểm căn lề; deviation |
| 14.1 | Required | 1 | Báo nhầm: biến đếm của vòng lặp là `uint32_t`, `double` chỉ tính trong thân |

- Cách chạy: `cppcheck --dump` từng file, rồi `python3 misra.py *.dump`. Trên máy này `--addon=misra` không in kết quả.
- Requirement được ghi ở cột Truy vết chỉ để định hướng. Kết luận đạt hay trượt của requirement theo [mục 8.1](#benchmark-pass-fail).

## Appendix A. Nguồn số liệu {#test-appendix}

- [autotijd.be, Volkswagen Golf 1.5L eTSI 115 hp](https://autotijd.be/en/dimensions/volkswagen/golf/15l-etsi-115-hp): bề rộng 1789 mm không gương, 2073 mm có gương; chỉ dùng cho chênh lệch bề rộng gương.
- [TxDOT Roadway Design Manual 15.7.7](https://www.txdot.gov/manuals/des/rdw/chapter-15-grade-separations-and-interchanges-/15-7-ramps---direct-connectors-/15-7-7-ramp-terminal-design.html), [University of Kentucky, Safe Design](https://safedesign.uky.edu/?p=801): lối ra dạng vát tách 2–5° (15:1 đến 25:1). [NCHRP, nap.edu 22608 chương 5](https://www.nap.edu/read/22608/chapter/5): đầu làn rẽ vát 8:1 đến 15:1. Dùng cho S46.
- [ISO 15622:2018, bản xem trước](https://cdn.standards.iteh.ai/samples/71515/46b6e07bde1f4c6f91cd143563bdc70f/ISO-15622-2018.pdf); [Euro NCAP LSS Test Protocol v4.3](https://cdn.euroncap.com/cars/assets/euro_ncap_lss_test_protocol_v43_f2ddd5f6d6.pdf); Bosch SMI230, bản giới thiệu sản phẩm 2018.

## Revision history {#revision-history}

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 0.4–1.13 | 2026-11-09–2026-11-11 | Baseline BL1; xây dựng mô hình SIL, vehicle profile, kịch bản, phép đo và các bộ chạy theo quy định. |
| 1.14–1.46 | 2026-11-12–2026-11-17 | Mở rộng fault, quét, chấm hai chiều, conformance và planner mồi; cập nhật tiêu chí theo requirement, các study và problem report. |
| 1.47–1.59 | 2026-11-18–2026-11-26 | Chuyển sang hai planner; mở rộng bám xe, can thiệp, so sánh kỹ thuật và benchmark S20–S41, F24–F28 (PP-TS-020, 031, 034). |
| 1.60–1.62 | 2026-11-27 | Bổ sung S42 hết làn, S43 cua tay áo và điều phối nhập làn ở cấp hệ thống (PP-PR-099, PP-TS-035). |
| 1.63 | 2026-11-28 | Gộp đặc tả kiểm unit và tích hợp unit vào mục 13–16, kèm kết quả độ phủ và phân tích tĩnh |
| 1.64 | 2026-11-30 | Mục 4.8: điều kiện vào LCC trên cặp mép theo ADAS Function Specification mục 7 (E1 đến E8), không theo thiết kế planner (PP-PR-100). Mục 8.1: hết làn báo theo ADAS-LE-001 đến 005, cấp hệ thống, tách khỏi kết luận của planner (PP-TS-035). Lệnh build theo `research/generator/` |
| 1.65 | 2026-11-30 | Giảm bộ Hồi quy từ 3.233 xuống 1.830 lượt: ca lỗi chỉ chạy neo trên S1c (F25 trên S22a), neo kịch bản ngoài S1–S7, S13 và lưới chuẩn dùng bộ profile biên, vòng hở có lỗi chỉ chạy ở bộ Đầy đủ |
| 1.66 | 2026-11-30 | Mục 8.1: ghi lý do và cách chấm V2, M1 của FOLLOW; requirement BLOCKER và MAJOR được chấm trên cả họ kịch bản, độ phủ chỉ tính biến thể được thiết kế (PP-PR-102). ADAS-LE chỉ chạy ở ca khai báo `merge_expected`; chu kỳ nhập làn chấm theo output LCC của planner (PP-PR-101) |
| 1.67 | 2026-11-30 | Thêm S44: đi thẳng qua ngã tư có đèn, 18 biến thể, mô hình giao lộ; thêm S44 vào ba bộ chạy, bộ Hồi quy chỉ chạy neo (1.884 lượt) |
| 1.68 | 2026-11-30 | Đồng bộ cột Yêu cầu của S44 với truy vết đầy đủ 18 biến thể trong Software Requirements Specification |
| 1.69 | 2026-11-30 | Làm rõ gốc đo DLC ở giao lộ và cách kiểm nguồn của mode LCC qua interface (PP-PR-113, 115) |
| 1.70 | 2026-12-01 | Thêm S45 (camera không thấy phần gần xe, sai số hệ số tương quan) vào ba bộ chạy, bộ Hồi quy chỉ chạy neo (1.914 lượt); PP-SWR-071 đo thêm S45 a, b, d, e (PP-PR-120) |
| 1.71 | 2026-12-01 | Mục 14.4 và 16: unit test của T5 Road estimation (PP-ADR-022) |
| 1.72 | 2026-12-01 | Mục 6.2: bổ sung các tổ hợp lỗi thực tế Việt Nam G02–G08 |
| 1.73 | 2026-12-01 | S44 còn 8 biến thể theo các ý của mentor: giữ b, f, g; thêm t–x (vạch cong dần T-3 đến T+0); 15 biến thể khác chỉ để chạy lại. Camera giao lộ có nhiễu chạy nhiều seed như các ca có nhiễu khác: hồi quy 1.908 lượt, đầy đủ 8.362 lượt (PP-PR-130) |
| 1.74 | 2026-12-01 | Thêm cách chấm PP-SWR-072 (so với lượt đối chứng cùng seed), 073 và 074. PP-SWR-124 và từ chối thừa tính cả lúc chỉ còn vạch cong theo giao lộ (PP-PR-130) |
| 1.75 | 2026-12-02 | Mục 3: Lane model mô phỏng đúng P1–P4 của Interface Control Document 5.1 (FOV, khúc quay ngược, sai lệch cubic, đoạn tối thiểu). Mục 6: thêm F29, lỗi `fit_unchecked` trên S43 (PP-PR-126) |
| 1.76 | 2026-12-02 | Mục 5: thêm S46 (một vạch làn mình tách khỏi làn) và S47 (làn mở rộng đều hai bên); camera báo vạch sơn gần nhất theo hình học, nên R2 của S6b b có vạch ở đoạn lối ra (PP-TS-037) |
