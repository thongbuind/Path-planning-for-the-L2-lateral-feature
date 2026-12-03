# Software Architectural Design

| Mục | Nội dung |
|---|---|
| Mã tài liệu | `PP-SAD` |
| Phiên bản | 1.22 |
| Trạng thái | BL1 |
| Tác giả | thongbui |
| Người review | thongbui |
| Cập nhật | 2026-12-03 |

## 1. Purpose and scope {#design-scope}

- **Mục đích:** Mô tả cách hai path planner (LCC planner, LKA/ELK planner) đáp ứng Software Requirements Specification: kiến trúc, chu kỳ chạy, thiết kế từng phần và danh mục calibration parameter.
- **Phạm vi:** Reference line, intervention selection, path cho LCC kể cả bám xe trước, path can thiệp cho LKA và ELK, điều kiện kết thúc, xử lý lỗi input, interface với khối dọc và arbitrator.
- **Ngoài phạm vi:** Arbitrator chọn path giữa hai planner: của công ty (PP-ASM-022).

## 2. References {#design-references}

| Tài liệu | Dùng cho |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=vi) | Requirement, performance target, giới hạn của calibration parameter |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=vi) | Schema của mọi input, output |
| [Architecture Decision Records](report.html?doc=path-planner-architecture-decision-records&lang=vi) | PP-ADR: phương án đã xét và lý do chọn |
| [Software Detailed Design](report.html?doc=path-planner-software-detailed-design&lang=vi) | Thuật toán chi tiết (T1 … T12) |
| [ADAS Function Specification](report.html?doc=adas-function-specification&lang=vi) | Khi nào LCC, LKA, ELK được yêu cầu |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=vi) | Simulator, khối chạy thử, test case |
| Apollo (Baidu), trajectory stitching; Werling và cộng sự (2010), Frenet | Cách nối path, hệ toạ độ lập path |

## 3. Architecture {#planner-cycle}

### 3.1 Thành phần {#design-components}

Hai planner chạy độc lập mỗi chu kỳ và không chia sẻ trạng thái lúc chạy (PP-ADR-016). Arbitrator của công ty chọn path của một planner (PP-ASM-022).

| Planner | Chức năng | Input riêng | Output |
|---|---|---|---|
| LCC planner | LCC | ObjectList, LeadTarget | Trajectory, LccStatus, LateralLimits |
| LKA/ELK planner | LKA, ELK | — | Trajectory, InterventionStatus |

Cả hai nhận LaneModel, CAN, VehicleStateEstimate, EgoMotionQuery, FunctionRequests, LongitudinalPlan và VehicleConfig.

| Thành phần | Quyết định và trạng thái do thành phần sở hữu | Interface nội bộ |
|---|---|---|
| Input | Tính hợp lệ, message được giữ, counter và thời điểm yêu cầu gần nhất | `pp_input_step` xuất `pp_input_frame_t` tại `t0` |
| Liên kết vạch | Danh tính biên, jump, alias, split, bề rộng quan sát và offset của biên ngoài | `pp_associate` xuất `pp_association_t` |
| Ước lượng đường | Pose tương đối, độ cong theo ô, hiệp phương sai, yaw bias và phạm vi đã quan sát | `pp_road_step` xuất `pp_road_estimate_t` |
| Chọn nguồn LCC | LANE, INFERRED, FOLLOW, COAST, NONE và thời hạn suy giảm. FOLLOW giữ trail và tâm làn gốc | `pp_source_choose` và `pp_source_commit` |
| Mục tiêu ngang LCC | Offset, trạng thái giữ lái, recentering, tốc độ dự trữ và giới hạn vào cua | `pp_lateral_target` |
| Tạo và chấp nhận path LCC | Candidate, path đã phát, cờ giới hạn của bản hiện tại. Bản QP giữ thêm solver state và warm start | `pp_lcc_plan` do từng bản cung cấp |
| LKA/ELK | Request đã chốt, phase, corridor, profile can thiệp và path đã phát của instance | `pp_choose_intervention`, `pp_intervention_begin`, `pp_intervention_sample` |
| Output | Stamp, counter và các trường ABI của từng output | `pp_publish_trajectory` và hàm publish của planner |

`pp_lcc_init` và `pp_lkaelk_init` nhận vùng nhớ do bên gọi cấp theo `*_state_size`. Mỗi instance giữ bản sao VehicleConfig, input state, track, road estimate và bộ đếm riêng. `pp_core_prepared` kiểm tra căn chỉnh và loại state trước khi dùng. Trong mỗi bản, hai planner dùng cùng mã lõi của bản đó và cùng calibration hằng sinh lúc build (PP-ADR-023).

### 3.2 Cycle sequence {#planner-sequence}

Chu kỳ bắt đầu ở tick t0, mỗi 25 ms. t_c là thời gian tính. Hai planner chạy cùng chu kỳ; dòng "Planner" áp cho cả hai.

| # | Lúc | Từ → tới | Nội dung | Requirement |
|---|---|---|---|---|
| 1 | t0 | Bộ lập lịch → Planner | Tick chu kỳ | PP-SWR-010 |
| 2 | t0 | Input check → Planner | Message mới nhất đã kiểm của mọi input (LCC planner thêm ObjectList, LeadTarget); LongitudinalPlan của chu kỳ trước | PP-SWR-126 đến 134 |
| 3 | t0 | Planner → Ego-motion | Truy vấn chuyển động từ stamp lúc chụp của lane model tới t0 | PP-SWR-012, 143 |
| 4 | t0 đến t0 + t_c | Planner | Latency compensation, reference line, path generation (LCC planner: bám tâm làn hoặc bám xe; LKA/ELK planner: intervention selection và path can thiệp), stitching, feasibility | PP-SWR-030, 100 đến 102, 110 đến 117 |
| 5 | t0 + t_c | Planner → Arbitrator | Trajectory (`header.stamp_us = t0`, `planner_id`) và LccStatus hoặc InterventionStatus của mỗi planner | PP-SWR-010, 011, 012, 019 |
| 6 | t0 + t_c | Arbitrator → Lateral Controller | Trajectory của planner được chọn; ngoài phạm vi | PP-ASM-022 |
| 7 | t0 + t_c | Planner → Chức năng ADAS | LccStatus, InterventionStatus | PP-SWR-010 |
| 8 | t0 + t_c | Planner → Khối dọc | LateralLimits của LCC planner | PP-SWR-150 |
| 9 | Sau t0 + t_c | Khối dọc → Planner | LongitudinalPlan, dùng ở chu kỳ sau để không có vòng lặp trong cùng chu kỳ | PP-SWR-153 |

**Ngân sách tích hợp.** Mục tiêu thời gian tính là `t_budget` (PP-SWR-016). Bên tích hợp đo thời gian gọi planner. Stamp của output là `t0`.

### 3.3 Latency chain {#latency-chain}

Mọi con số trễ là giả định (Software Requirements Specification mục 6).

| # | Đoạn | Xấu nhất (ms) | Gây ra | Bù |
|---|---|---|---|---|
| 1 | Camera chụp → Lane Model gửi | 120 (PP-ASM-001) | Camera, Lane Model | Planner, theo stamp lúc chụp |
| 2 | Lane Model gửi → planner đọc | 50 (camera 20 Hz) | Nhịp camera | Planner, theo stamp lúc chụp; giữa hai frame dời bằng ego-motion |
| 3 | Planner tính và gửi | 5 (`t_budget`) | Planner | Lateral Controller, đọc path theo stamp (PP-ADR-010) |
| 4 | Truyền Trajectory | 1 (PP-ASM-007) | Pub/sub | Như dòng 3 |
| 5 | Arbitrator chọn path | ? | Arbitrator (công ty) | Như dòng 3 |
| 6 | Chờ chu kỳ controller | 10 (100 Hz) | Nhịp controller | Như dòng 3 |
| 7 | Controller tính | ? | Lateral Controller | Như dòng 3 |
| 8 | EPS chấp hành | 50 (PP-ASM-014) | EPS | Lateral Controller, chọn điểm path ở thời điểm hiện tại cộng trễ chấp hành |
| 9 | Yaw rate: IMU → planner, song song | 5 + trễ bộ lọc chưa biết (PP-ASM-003, 004) | CAN, bộ lọc | Không bù; planner chịu được tới 50 ms (PP-SWR-138) |
| 10 | FunctionRequests → planner, song song | 45 (PP-ASM-006) | Pub/sub, nhịp planner | Không bù; phản ứng trong một chu kỳ (PP-SWR-038) |

Tổng xấu nhất từ camera tới bánh xe (dòng 1 đến 8, chưa kể dòng 5 và 7): 236 ms. Planner bù 170 ms đầu; 66 ms sau planner do Lateral Controller bù (PP-ASM-017). Trễ của arbitrator chưa biết; Lateral Controller đọc path theo stamp nên vẫn bù được.

### 3.4 Dữ liệu từ chu kỳ trước {#design-prior-cycle}

| Dữ liệu | Bên đọc | Mục đích |
|---|---|---|
| Message hợp lệ gần nhất, thời điểm `t0` trước | Input | Giữ message còn hạn và truy vấn dịch chuyển |
| Yaw bias của bộ ước lượng | Input, chuẩn bị trạng thái ngang | Bù hướng chuyển động và yaw rate |
| Geometry track, width memory, state và hiệp phương sai | Liên kết vạch và ước lượng đường tương ứng | Dự báo, so phép đo và xử lý mất vạch |
| Path đã công bố của chính instance | Chọn nguồn, stitching, corridor | COAST, continuity và xác nhận kết thúc can thiệp |
| Cờ giới hạn của path LCC đã chấp nhận | Mục tiêu ngang | Điều chỉnh phần dự trữ vào cua |
| LongitudinalPlan từ khối dọc | LCC và LKA/ELK, qua ABI | Lấy profile tốc độ. LCC dùng thêm ID xe dẫn để xác nhận FOLLOW |

Mỗi instance tự đưa path của chu kỳ trước về `t0`. Kết quả chấp nhận candidate cập nhật path đã phát của instance. LateralLimits đi qua khối dọc trước khi LongitudinalPlan mới được dùng ở tick kế tiếp.

## 4. Reference line {#reference-line}

| Tình huống | Cách làm | Liên quan |
|---|---|---|
| Hai vạch L1, R1 đủ tin | Tâm làn là trung bình hai đa thức | PP-SWR-050 |
| Mất một vạch | Vạch còn lại dời một nửa bề rộng làn nhớ được | PP-SWR-123 |
| Mất hai vạch làn mình, còn biên khác đủ tin | Suy tâm làn từ vạch L2, R2 và mép đường: mỗi biên cộng khoảng cách nhớ được tới tâm làn, kết hợp theo phương sai. Khoảng cách nhớ được chỉ cập nhật khi hai vạch làn mình đủ tin. Chỉ LCC được lái trên tâm làn suy ra | PP-SWR-047, 147, 148; PP-ADR-011; T2 |
| Thiếu offset đã học, hai mép xác định được hành lang một làn | LCC dựng tâm suy ra từ trung tuyến hai mép đủ tin | PP-SWR-147, 148; PP-PR-100; T2 |
| Mất hai vạch làn mình, không còn biên khác, có xe trước đủ điều kiện (chỉ LCC planner) | Bám xe trước tối đa 30 m, `lcc_mode = FOLLOW` (mục 6.3). `T_coast` chưa tính | PP-SWR-124, 170 đến 177; PP-ADR-018 |
| Không còn biên đủ tin, không bám xe | Bám path cũ, đưa về `base_link` mới, tối đa `T_coast`, rồi `path_valid = false` | PP-SWR-124; PP-ADR-009 |
| Tâm làn gốc | T2 giữ reference line cuối cùng có hai vạch L1, R1 đủ tin, dời theo ego-motion; dùng để đo điều kiện vào và duy trì bám xe | PP-SWR-170 đến 172; T12 |
| Kiểm tính nhất quán của biên | T2 so biên với track đã bù ego-motion. T5 kiểm innovation trên đoạn quan sát chung trước khi cập nhật đường | PP-SWR-060, 121, 122; PP-ADR-006 |
| Tách hoặc nhập nhánh | T2 xác định SPLIT/MERGE từ độ mở của cặp biên. Với SPLIT, đoạn tin cậy kết thúc tại `split_x`. Khi đoạn chung ngắn hơn `ambiguous_view_min`, LCC rút tầm nhìn và chuyển COAST khi trạng thái mơ hồ kéo dài quá `T_amb` | PP-SWR-060, 124 |
| Chỉ còn vạch loe | T5 giữ prior trong đoạn đã quan sát. Khi hết hạn, việc nhận lại reference phải qua kiểm hành lang và prior của T5 | PP-SWR-060, 124 |
| c0 jump | Kiểm jump trong T2 và nối với path cũ trong T4 | PP-SWR-121 |
| c2 sai ở xa | Ước lượng chung đường qua nhiều frame; ego-motion chỉ dùng để dự báo | PP-SWR-125; T5 |
| Lane model đổi làn | Chuyển reference line sang làn mới, nối path | PP-SWR-061 |
| Khoảng trống không đủ | Khoảng trống mỗi bên < `free_space_min` thì `lane_too_narrow = true` | PP-SWR-063 |

### 4.1 Nhiễu còn lại của lane model {#design-noise}

Ba lớp giữ path ổn định khi lane model còn nhiễu (PP-ADR-007).

| Lớp | Cách làm |
|---|---|
| Bắt đầu từ path cũ | Path mới bắt đầu từ trạng thái của path chu kỳ trước, nên nhiễu một frame chỉ đổi phần xa của path |
| Ước lượng đường | T5 tích hợp phép đo qua nhiều frame và giới hạn ảnh hưởng của innovation lớn |
| Phạt jerk | Path được chọn để ít jerk, không theo dao động nhỏ và nhanh |

Đổi lại path phản ứng chậm hơn khi làn đổi thật; Software Qualification Test Specification đo cả độ rung lẫn độ trễ khi vào cua.

### 4.2 Trạng thái đầu của path {#design-initial-state}

- Trajectory stitching (PP-ADR-004): path mới bắt đầu từ điểm tương ứng trên path cũ. Xe càng lệch khỏi path cũ thì điểm đầu càng gần trạng thái đo được: chỉ path cũ dưới `stitch_soft_min`, chỉ trạng thái đo từ `stitch_reset`, chuyển dần ở giữa.
- Lúc LKA hoặc ELK bắt đầu: từ trạng thái đo được, kể cả độ cong của xe (PP-SWR-080, 049); chu kỳ đầu không trộn với path cũ (PP-SWR-031).
- LCC planner: trong khi `driver_override` hoặc LKA hoặc ELK ở REQUEST, và ở chu kỳ đầu sau đó, path bắt đầu từ trạng thái đo, không trộn với path cũ. Arbitrator có thể chọn path LCC bất kỳ lúc nào nên path đó phải sẵn sàng từ vị trí thật của xe (PP-SWR-039, 040).
- Trạng thái ngang đo được (d0, góc lệch, v_lat) do planner tự tính từ input của mình (PP-ADR-014). Khối Chức năng ADAS tự tính theo cùng công thức.

## 5. Intervention selection {#design-arbitration}

Phần này chỉ của LKA/ELK planner. Việc chọn giữa LCC planner và LKA/ELK planner thuộc arbitrator của công ty (PP-ASM-022), không nằm trong planner.

- Mỗi chu kỳ chọn chức năng ưu tiên cao nhất đang ở REQUEST: ELK > LKA. OFF, UNAVAILABLE, FAULT, STANDBY coi như không yêu cầu (PP-SWR-030).
- Planner tự quyết định lúc kết thúc can thiệp, không chờ khối Chức năng ADAS (mục 7.1).
- Giữ pha COMPLETED riêng cho LKA, ELK. Mỗi chức năng nhận lần mới sau khi state đã rời REQUEST rồi quay lại (PP-SWR-034, 041).
- Không có yêu cầu nào: `active_function = NONE`, `Trajectory.header.valid = false` (PP-SWR-180).
- FunctionRequests quá timeout: `active_function = NONE`, `path_valid = false` (PP-SWR-145).
- Khi tài xế ghi đè, khối Chức năng ADAS hủy LKA, ELK và bật `driver_override` trong cùng message. Với vạch liền, LKA được yêu cầu trước ELK, nên hai chức năng có thể cùng ở REQUEST.

### 5.1 Intervention state {#arbitration-states}

Trạng thái là `active_function` của InterventionStatus. Mỗi ô ghi trạng thái kế tiếp và việc planner làm; "—" là không đổi hoặc không xảy ra.

| Sự kiện | Đang ở NONE | Đang ở LKA | Đang ở ELK | Requirement |
|---|---|---|---|---|
| LKA vào REQUEST | → LKA nếu v_y hợp lệ và tâm làn không phải suy ra | — | Ở lại ELK | PP-SWR-030, 031, 047, 080, 144 |
| ELK vào REQUEST | → ELK nếu v_y hợp lệ và có biên làn đủ điều kiện theo PP-SWR-047 | → ELK; path bắt đầu từ trạng thái đo | — | PP-SWR-030, 031, 047, 144 |
| Chức năng đang can thiệp rời REQUEST, kể cả khi tài xế ghi đè | — | Chọn theo 030 từ trạng thái hiện tại. Hết ứng viên thì NONE, `Trajectory.header.valid = false` | Như LKA | PP-SWR-030, 036, 037, 180 |
| Điều kiện kết thúc giữ đủ `T_end_hold` | — | `lka_phase = COMPLETED`. Chọn lại theo 033 | `elk_phase = COMPLETED`. Chọn lại theo 033 | PP-SWR-032, 033, 041 |
| `driver_override` bật | Không có path can thiệp | Yêu cầu bị hủy: như dòng "rời REQUEST" | Như LKA | PP-SWR-036, 037 |
| Tâm làn chỉ suy được từ biên ngoài làn mình | — | → NONE | Như LKA. ELK mép đường được dùng hành lang xác định từ biên trực tiếp đủ điều kiện | PP-SWR-047 |
| VehicleStateEstimate không hợp lệ | Không bắt đầu LKA, ELK | Tiếp tục path can thiệp tới khi kết thúc | Như LKA | PP-SWR-046, 144 |
| FunctionRequests quá timeout | `path_valid = false` | → NONE; `path_valid = false` | Như LKA | PP-SWR-145 |
| Path không hợp lệ: hết `T_coast`; IMU, tốc độ, góc lái hoặc ego-motion lỗi | `path_valid = false` | → NONE; `path_valid = false` | Như LKA | PP-SWR-043, 124, 142, 143 |
| Input hồi phục sau lúc path không hợp lệ | Path hợp lệ lại, từ trạng thái thật của xe; LKA, ELK chỉ khi có REQUEST mới | Không xảy ra | Không xảy ra | PP-SWR-044, 045 |

## 6. LCC path {#design-hwa}

| Việc | Cách làm | Liên quan |
|---|---|---|
| Bám tâm làn | Bám reference line qua ba lớp ở mục 4.1 | PP-SWR-050, 051 |
| Cua gắt hơn aysmax | Path cong ít hơn đường thật, a_y ≥ aysmax − `epsilon_ay`; bật `lateral_limit_reached` theo `delta_ay`, `T_flag`; gửi `v_max` cho khối dọc để giảm tốc trước cua | PP-SWR-005 đến 007, 151; target 008, 064 |
| Đưa xe về giữa khi vừa bật | T3 đặt mục tiêu về tâm, T7 tạo path từ trạng thái xe. Cũng áp dụng sau khi tài xế ghi đè hoặc khi LKA và ELK cùng rời REQUEST | PP-SWR-039, 040, 052; target 002, 053 |
| Mất hai vạch làn mình | Tâm làn suy ra từ biên khác; không còn biên khác thì bám xe trước (mục 6.3) | PP-SWR-147, 148, 170 |
| Dời tâm khi có xe lớn | Gán vật thể vào làn bằng reference line. Bắt đầu khi TTC tới lúc ngang hàng ≤ `ttc_offset_start`; trả về `t_offset_hold` sau khi đuôi xe lớn qua. Chỉ dời về phía làn bên kia khi làn đó không có xe ngang hàng hoặc sắp ngang hàng. Mất ObjectList thì đưa offset về 0 | PP-SWR-055, 056, 058, 065, 140; target 059 |
| Độ lớn offset | Công thức ngay dưới bảng (PP-ADR-008): một xe lớn thì `offset_truck` = 10 cm, hai xe lớn thì cân bằng khoảng hở | PP-SWR-051, 055, 056, 066; target 057 |
| Xe khác cắt vào làn | Không phải ELK. Phần ngang dời tâm theo cùng công thức; khối dọc chọn xe đó làm mục tiêu | PP-SWR-055, 056 |
| Làn hẹp | Cùng công thức; khoảng trống nhỏ thì offset tự về 0; không đủ khoảng trống thì báo `lane_too_narrow` | PP-SWR-063 |

**Offset dời tâm, áp cho mọi bề rộng làn và bề rộng xe.**

- Khoảng trống mỗi bên khi ở tâm: s = (W_làn − W_xe) / 2, với W_xe là `vehicle_width` của VehicleConfig.
- Khoảng hở tới xe lớn mỗi bên g_T, g_P: từ thân xe ở tâm làn tới mép gần nhất của xe lớn phía đó. Bên không có xe lớn thì không có g; biên làn và mép đường không kéo xe về phía đó.
- Phần thiếu: h = max(0, `gap_truck_min` − g). h > 0 nghĩa là xe lớn đang quá gần, nên xét dời.
- Xe ở làn bên kia: vật thể không phải xe lớn, ngang hàng hoặc sắp ngang hàng (Software Requirements Specification mục 4), chặn việc dời. Mentor chỉ cho dời khi làn bên kia không có xe tới.
- Offset, o dương là sang trái:

| Tình huống | o |
|---|---|
| Đúng một xe lớn ở bên phải, h_P > 0, làn bên trái không có xe ngang hàng hoặc sắp ngang hàng | + min(`offset_truck`, o_lim) |
| Đúng một xe lớn ở bên trái, h_T > 0, làn bên phải không có xe ngang hàng hoặc sắp ngang hàng | − min(`offset_truck`, o_lim) |
| Một bên là xe lớn có h > 0, bên kia có xe không phải xe lớn, ngang hàng hoặc sắp ngang hàng | 0 |
| Hai bên đều là xe lớn, có ít nhất một h > 0 | (g_T − g_P) / 2 |
| Không có xe lớn, hoặc mọi h = 0 | 0 |

- Giới hạn offset: o_lim = max(0, min(`offset_max`, s − `dlc_offset_min`)); o cắt trong [−o_lim, o_lim]. Mọi dòng của bảng dời ra xa xe lớn có khoảng hở nhỏ nhất (PP-SWR-056). Dòng hai xe lớn giữ cách cân bằng khoảng hở của thiết kế trước; `offset_max` chỉ còn chặn dòng này.

Khi COAST trùng với giữ lái hoặc vừa nhả giữ lái, T3 đặt `force_start`. T7 dựng candidate từ trạng thái xe, sau đó kiểm điều kiện công bố của phiên bản đang chạy.

### 6.1 Interface với khối dọc {#acc-stub}

Ngang và dọc là hai khối, trao đổi ràng buộc (PP-ADR-001). Schema ở Interface Control Document; khối dọc chạy thử ở [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=vi#sim-acc).

- Planner gửi LateralLimits: `v_max` theo độ cong lớn nhất trong tầm nhìn và khoảng cách tới đó, để khối dọc giảm tốc trước cua.
- Path dùng v(t), a(t) của LongitudinalPlan chu kỳ trước. Mất hoặc quá timeout thì dùng tốc độ hiện tại không đổi, gia tốc 0; path vẫn hợp lệ (PP-SWR-153 đến 155).

### 6.2 Chiến lược tốc độ trong cua {#curve-strategy}

Theo R171 5.3.7.1.1.1 (tốc độ phải chỉnh theo độ cong) và 5.3.7.1.3 (chiến lược chọn tốc độ phải được mô tả). Phần khối dọc là hành vi khối dọc chạy thử (Software Qualification Test Specification 4.7); khối dọc thật phải cho hành vi tương đương.

| Pha | Bắt đầu khi | Tốc độ | Path planner | Khối dọc | Requirement |
|---|---|---|---|---|---|
| Đường thẳng, cua nhẹ | `v_max` ≥ tốc độ hiện tại | Cao | Bám tâm làn; gửi `v_max` và khoảng cách tới chỗ cong nhất mỗi chu kỳ | Theo tốc độ đặt hoặc xe trước | PP-SWR-150 đến 152 |
| Thấy cua | `v_max` < tốc độ hiện tại | Giảm | Như pha trước; path dùng v(t) của LongitudinalPlan | Giảm tốc theo đường bao, tới chỗ cong nhất với tốc độ ≤ v_max·√(1 − 0,3 / aysmax) | PP-SWR-151 đến 153 |
| Trong cua | Xe tới đoạn cong nhất | Thấp | Bám tâm làn, a_y ≤ aysmax + `ay_margin_hwa`, jerk ≤ 5 m/s³ | Giữ tốc độ dưới đường bao | PP-SWR-001, 003 |
| Chạm giới hạn | a_y cần > aysmax: thấy cua muộn hoặc giảm tốc không kịp | Giữ | Path cong ít hơn đường thật, a_y ≥ aysmax − `epsilon_ay`; bật `lateral_limit_reached`, cờ đã bật khi lốp trước đè vạch | Không tăng tốc khi cờ bật | PP-SWR-005 đến 007 |
| Ra cua | a_y cần lớn nhất < aysmax | Tăng | Tắt `lateral_limit_reached` | Tăng tốc về tốc độ đặt | Target PP-SWR-008 |

### 6.3 Bám xe trước {#design-follow}

Khi mất cả hai vạch làn mình, LCC planner thử theo thứ tự: tâm làn suy ra từ biên khác (PP-ADR-011, PP-ASM-027), bám xe trước, bám path cũ tối đa `T_coast`. Điều kiện vào và duy trì ở Software Requirements Specification mục 8.13; message LeadTarget ở Interface Control Document 5.9.

| `lcc_mode` | Khi | Tham chiếu của path |
|---|---|---|
| NONE | LCC không ở REQUEST, hoặc `path_valid = false` | — |
| LANE | Hai vạch L1, R1 đủ tin, hoặc một vạch cộng bề rộng nhớ được | Tâm làn |
| INFERRED | Mất hai vạch, còn biên khác đủ tin | Tâm làn suy ra |
| FOLLOW | Mất hai vạch, không còn biên khác, thoả V1 đến V6 và M1 đến M6 | Vết xe trước |
| COAST | Không còn biên nào và không bám xe | Path cũ, tối đa `T_coast` |

Dựng path khi FOLLOW (Software Detailed Design T12, PP-ADR-018):

| Bước | Việc | Liên quan |
|---|---|---|
| Lưu vết | Mỗi chu kỳ khi LeadTarget hợp lệ và là mục tiêu ACC, ghi tâm xe trước vào bộ đệm vòng cỡ cố định, dời theo ego-motion. Ghi từ lúc còn vạch, để lúc mất vạch đã có sẵn vết | PP-SWR-170 |
| Kiểm điều kiện | V1 đến V6 và M1 đến M6 mỗi chu kỳ. V3, V4 và M1 đo theo tâm làn gốc (PP-ASM-025) | PP-SWR-170 đến 172 |
| Reference line ảo | Đa thức bậc 3 khớp qua vết và vị trí xe trước, nối từ trạng thái xe mình bằng đoạn Hermite; phần sau xe trước ngoại suy theo heading và độ cong cuối của vết | PP-ADR-018 |
| Path | Quintic về d = 0 trên reference line ảo, qua T4, T10 với giới hạn của LCC. `observed_horizon_s` là thời điểm path tới xe trước | PP-SWR-018, 175 |
| Rời mode | Một điều kiện duy trì sai: về LANE nếu hai vạch trở lại, không thì COAST. Path nối qua T4 | PP-SWR-172 đến 174 |

Phép tính sai số của tâm làn gốc sau 30 m ở Appendix A.7.

## 7. LKA và ELK path {#design-intervention}

| Việc | LKA | ELK | Liên quan |
|---|---|---|---|
| Điểm bắt đầu | Trạng thái đo được lúc kích hoạt (mục 4.2) | Như LKA | PP-SWR-031, 049, 080 |
| Dạng path | Xe đang trôi ra: pha chặn đà rồi pha về tâm trong `T_return`. Xe đã tự về: chỉ pha về tâm (PP-ADR-021) | Như LKA; ELK vì xe làn bên về tâm trong `T_return_object` | PP-SWR-085, 094 |
| Thời lượng chặn đà | Khởi đầu `T_lka`, chọn theo TLC và giới hạn a_y | Khởi đầu `T_elk`, chọn theo TLC và giới hạn a_y | Target 081, 082 |
| Đích | Tâm làn (d = 0); kết thúc khi lệch tâm ≤ `d_end` (mentor) | Như LKA | PP-SWR-032, 084, 085 |
| Siết biên | Không | Biên phía nguy hiểm siết lại để bánh xe không qua vạch phía đó | PP-SWR-086 |
| Hành lang can thiệp | Chốt lúc bắt đầu; biên phía nguy hiểm cập nhật bất đối xứng (mục 7.2) | Như LKA | PP-SWR-093, 094 |
| Tài xế chuyển làn có chủ đích, làn bên có xe đang vượt | — | Chỉ khi khối Chức năng ADAS yêu cầu theo quy tắc chặt; path đưa xe về làn cũ. Lốp trước đã qua vạch quá 0,3 m thì không bắt đầu | PP-SWR-089 |
| Kết thúc | COMPLETED, REQUEST rời, tài xế ghi đè hoặc không còn đủ điều kiện; không có mốc cắt thời lượng | Như LKA | PP-SWR-032, 036, 037, 046 |
| Giới hạn | a_y ≤ 3,0; a_y thêm vào ≤ 1,5 m/s²; jerk ≤ 5 m/s³ | a_y ≤ 4,0; a_y thêm vào ≤ 3,0 m/s²; jerk ≤ 10 m/s³ | PP-SWR-110 đến 115 |

LKA và ELK dùng cùng profile quintic ở cả hai phiên bản. Thiết kế generator LCC của từng bản nằm ở Software Detailed Design mục 10.

### 7.1 Kết thúc can thiệp {#design-completion}

- Planner kiểm điều kiện kết thúc mỗi chu kỳ can thiệp theo Software Requirements Specification mục 4: DLC hai phía, lệch tâm ≤ `d_end` = 10 cm, v_lat ≤ `v_lat_end` = 0,15 m/s (mentor), cùng góc lệch và a_y thêm vào. Điều kiện tính theo hành lang can thiệp (mục 7.2). Giữ liên tục `T_end_hold` thì báo COMPLETED cho chức năng đang can thiệp (PP-SWR-032, 090).
- Sau COMPLETED, chọn chức năng kế tiếp theo mục 5 (PP-SWR-033); không còn chức năng nào thì NONE và `Trajectory.header.valid = false`. Arbitrator trả path LCC nếu LCC ở REQUEST (PP-ASM-022); không thì controller và EPS tự giảm mô-men.

### 7.2 Hành lang can thiệp và biên nhảy {#design-corridor}

Hiện tượng mentor nêu ở mép đường: lane model báo biên nhảy ra xa hơn thực tế, path đẩy xe về làn rồi kéo xe ra. Nguyên nhân: path can thiệp lấy mẫu trên reference line của từng chu kỳ, nên biên nhảy thì tâm làn dời theo và path cũng dời.

| Việc | Cách làm |
|---|---|
| Chốt | Lúc LKA hoặc ELK bắt đầu, chốt reference line (tâm, bề rộng, hai biên) làm hành lang can thiệp; mỗi chu kỳ dời hành lang bằng ego-motion |
| Biên phù hợp với hành lang | Hành lang tiến dần về lane model với hằng số thời gian `corridor_tau`, để nhiễu không lái xe |
| Biên phía nguy hiểm dịch vào phía xe | Giữ liên tục `corridor_toward` thì hành lang theo nhanh: an toàn hơn; một frame nhiễu không đủ |
| Biên phía nguy hiểm dịch ra xa | Giữ hành lang cũ tới khi vị trí mới giữ liên tục `T_confirm` và biên đối diện xác nhận bề rộng; sau đó dịch hành lang tới biên mới với tốc độ `ref_rate` |
| Điều kiện kết thúc | Tính theo hành lang. Chu kỳ có biên đang chờ xác nhận không tính vào điều kiện, bộ đếm `T_end_hold` đặt lại |
| Lane model báo đổi làn | Hủy can thiệp theo ADAS Function Specification, edge case 7 |

Đổi lại, khi biên thật sự rộng ra (làn mở rộng), xe vẫn về tâm làn cũ và không ra sát vạch. Liên quan: PP-SWR-093, 094; PP-ADR-019.

## 8. Fault handling {#design-faults}

### 8.1 Lane model {#lane-faults}

| Lỗi | Cách làm | Liên quan |
|---|---|---|
| Nhiễu c0, c1 tới mức ban đêm | Ba lớp ở mục 4.1 | PP-SWR-120 |
| c0 jump 0,3–1 m | Kiểm tính nhất quán; nối path, dời tâm có giới hạn | PP-SWR-121 |
| Nhận nhầm vạch làn bên | Kiểm tính nhất quán; không dùng biên nhầm | PP-SWR-122 |
| Biên phía nguy hiểm nhảy ra xa lúc can thiệp | Hành lang can thiệp, cập nhật bất đối xứng (mục 7.2) | PP-SWR-093, 094 |
| Mất một vạch | Vạch còn lại cộng bề rộng nhớ được | PP-SWR-123 |
| Mất hai vạch làn mình | Còn biên khác đủ tin: suy tâm làn từ đó (LCC). Không còn: LCC planner bám xe trước nếu đủ điều kiện (mục 6.3), không thì bám path cũ tối đa `T_coast` | PP-SWR-124, 147, 148, 170 |
| c2 sai ở xa | Ước lượng chung đường qua nhiều frame | PP-SWR-125 |
| Trễ lane model | Bù theo stamp lúc chụp | PP-SWR-012, 131, 133 |

### 8.2 Input không hợp lệ {#design-invalid-input}

| Input | Cách làm | Liên quan |
|---|---|---|
| LaneModel | Như không còn biên đủ tin | PP-SWR-124 |
| ObjectList | Đưa offset của LCC về 0; ELK vẫn chạy (xét làn bên nằm ở khối Chức năng ADAS) | PP-SWR-140, 141 |
| LeadTarget | Không vào FOLLOW; đang FOLLOW thì rời trong một chu kỳ | PP-SWR-176 |
| IMU, tốc độ, góc lái, ego-motion | Không bù trễ và không nối path được: `path_valid = false` ngay | PP-SWR-142, 143 |
| VehicleStateEstimate | Không bắt đầu LKA, ELK mới; lần đang chạy tiếp tục | PP-SWR-046, 144 |
| FunctionRequests | Coi cả ba chức năng tắt | PP-SWR-145 |
| LongitudinalPlan | Tốc độ hiện tại không đổi, gia tốc 0 | PP-SWR-154, 155 |
| VehicleConfig thiếu lúc khởi động | Không gửi Trajectory | PP-SWR-146 |

### 8.3 Bậc suy giảm {#degradation}

Gom mục 8.1, 8.2 theo mức chức năng còn lại (R79 Annex 6, 3.4.3: (a) chạy với một phần hệ thống, (c) bỏ chức năng cấp cao). Mỗi bậc chỉ xuống khi điều kiện ở cột "Khi" đúng; điều kiện hết thì trở lại bậc trên.

| Bậc | Khi | Hệ thống làm gì | Chức năng còn | Tài xế | Requirement |
|---|---|---|---|---|---|
| 0 | Hai vạch làn mình đủ tin, mọi input bắt buộc hợp lệ | Tâm làn từ hai vạch | LCC, LKA, ELK | — | — |
| 1 | Mất một vạch làn mình | Vạch còn lại cộng bề rộng nhớ được | LCC; LKA, ELK ở phía còn vạch | — | PP-SWR-123 |
| 2 | Mất hai vạch làn mình, còn vạch làn bên hoặc mép đường đủ tin | Suy tâm làn từ biên đó | LCC | — | PP-SWR-147, 148 |
| 3 | Mất hai vạch làn mình, không còn biên khác, đủ điều kiện bám xe | Bám xe trước tối đa 30 m | LCC | Cảnh báo đang bám xe | PP-SWR-170 đến 173 |
| 4 | Không còn biên làn đủ tin, không bám xe | Bám path cũ tối đa `T_coast` | Chức năng đang lái | — | PP-SWR-124 |
| 5 | Hết `T_coast`; hoặc IMU, tốc độ, góc lái, ego-motion không hợp lệ | `path_valid = false`; Lateral Controller và EPS giảm mô-men về 0 theo dốc | Không | Yêu cầu cầm lái | PP-SWR-124, 142, 143 |

## 9. Limits, continuity, feasibility {#design-limits}

| Chức năng | a_y | a_y thêm vào | Jerk | Requirement |
|---|---|---|---|---|
| LCC | ≤ aysmax + `ay_margin_hwa` | ≤ `ay_add_max_hwa` | ≤ 5 m/s³; mục tiêu `jerk_target_hwa` | PP-SWR-001, 003; target 002, 004 |
| LKA | ≤ 3,0 m/s² | ≤ 1,5 m/s² | ≤ 5 m/s³ | PP-SWR-110, 112, 114 |
| ELK | ≤ 4,0 m/s² | ≤ 3,0 m/s² | ≤ 10 m/s³ | PP-SWR-111, 113, 115 |

- **Feasibility.** Kiểm a_y = v²·κ, jerk, `front_wheel_angle` và tốc độ quay vô lăng theo VehicleConfig. Vượt thì cắt về trong giới hạn và bật `lateral_limit_reached` (PP-SWR-005 đến 008, 116, 117).
- **Bám xe.** Giới hạn của LCC áp cả khi `lcc_mode = FOLLOW` (PP-SWR-175).
- **Continuity.** So path mới với path cũ của cùng planner trên đoạn thời gian cả hai cùng mô tả, sau khi đưa path cũ về `base_link` mới bằng ego-motion, cả lúc đổi chức năng (PP-SWR-100 đến 102).
- **Thời gian tính.** Ghi mỗi chu kỳ; simulator coi là `t_budget` (PP-SWR-015; target 016).

### 9.1 Build và bàn giao {#design-delivery}

- Quintic và QP là hai planner tách biệt, nằm ở `planner_ver_Quintic/` và `planner_ver_QP/` (PP-ADR-023). Mỗi bản sở hữu toàn bộ mã nguồn, `calibration.yaml`, unit test và CMake. Không bản nào include, link hay đọc file của bản kia. Hai bản chỉ dùng chung ABI ở `interfaces/c/`.
- Trong mỗi bản: `core/` và `geometry/` dùng cho cả LCC planner và LKA/ELK planner; `lcc/` và `lkaelk/` thuộc từng planner; `generator/` chứa bộ sinh path LCC.
- Chỗ khác nhau giữa hai bản:

| Phần | Quintic | QP |
|---|---|---|
| Bộ sinh path LCC | `generator/quintic_duration.c`: quintic, chọn thời lượng (Software Detailed Design mục 10.1) | `generator/qp.c`, `qp_candidate.c`, `shift.c`, `mlp_features.c`, `mlp_infer.c`: QP theo jerk giải bằng ADMM, MLP warm start (Software Detailed Design mục 10.2) |
| Bước chấp nhận path LCC | `lcc/generate.c`, `lcc/cont_feas.c` | `lcc/plan.c` |
| Calibration riêng | `T_recenter`, `ay_add_max_hwa`, `jerk_target_hwa`, `T_hwa`, `T_max` | Các tham số `qp_*` (Software Detailed Design mục 15.1) |

- Bước chấp nhận QP kiểm giới hạn vật lý, continuity và corridor FOLLOW. Khi candidate FOLLOW bị bác, thử COAST nếu còn khả dụng. Khi thiếu path đạt điều kiện, phát path invalid. Nghiệm warm start chỉ được ghi sau khi chấp nhận path QP.
- Mỗi bản tự build: native build xuất `libpp_lcc` và `libpp_lkaelk`; Emscripten liên kết hai planner của cùng bản vào một module qua bridge WASM.

## 10. Edge cases {#design-edge-cases}

Số thứ tự theo mục trường hợp biên của ADAS Function Specification.

| # | Tình huống | Planner làm gì | Liên quan |
|---|---|---|---|
| 1a | LCC đang chạy, ELK được yêu cầu | LKA/ELK planner dựng path ELK, arbitrator chọn path đó. LCC planner chạy song song, path từ trạng thái xe; ELK xong thì arbitrator trả path LCC | PP-SWR-030, 031, 033, 039, 040 |
| 1b | Xe khác cắt vào làn | Không đổi chức năng; dời tâm; khối dọc giữ khoảng cách | PP-SWR-055, 056 |
| 2 | LCC vào cua gắt hơn aysmax | Cắt path, bật `lateral_limit_reached`, gửi `v_max`; ELK được yêu cầu thì dùng giới hạn ELK | PP-SWR-005 đến 007, 151; target 008, 064 |
| 3 | Tài xế ghi đè LCC | Path bám vị trí xe; lập path mới khi tài xế buông | PP-SWR-039, 040 |
| 4 | ELK khi tài xế chuyển làn có chủ đích | Về làn cũ trong giới hạn ELK, chỉ khi có yêu cầu theo quy tắc chặt | PP-SWR-089, 111 |
| 5 | Yêu cầu bị hủy vì xi-nhan | Dừng path can thiệp, chuyển theo intervention selection (mục 5) | PP-SWR-036, 037 |
| 6 | Trôi qua lại nhiều lần | Mỗi yêu cầu mới là một path can thiệp mới, cùng giới hạn | PP-SWR-034, 035 |
| 7 | Lane model đổi làn | Chuyển reference line, nối path | PP-SWR-061 |
| 8 | c0 jump | Nối path, dời tâm có giới hạn | PP-SWR-121 |
| 11 | Mất hai vạch làn mình giữa lúc can thiệp | Còn biên khác đủ tin: LKA, ELK về NONE; arbitrator chọn path LCC nếu LCC ở REQUEST. Không còn biên: bám path cũ tối đa `T_coast` | PP-SWR-047, 124 |
| 13b | Tắc đường, tốc độ thấp | LCC chạy tiếp; ở 8 m/s path 3 s chỉ phủ 24 m | PP-SWR-054 |
| 14 | FunctionRequests quá timeout | Coi cả ba chức năng tắt | PP-SWR-145 |
| 16 | Tài xế bẻ lái gấp, LKA và ELK bị chặn | LCC coi như tài xế ghi đè | PP-SWR-039 |
| 17 | Mất hai vạch làn mình, không còn biên khác, có xe trước đủ điều kiện | LCC planner chuyển FOLLOW, bám vết xe trước tối đa 30 m | PP-SWR-170, 172 |
| 18 | Biên phía nguy hiểm nhảy ra xa lúc LKA hoặc ELK can thiệp | Giữ hành lang can thiệp; biên mới chỉ nhận sau `T_confirm`; điều kiện kết thúc không tính ở chu kỳ chờ xác nhận | PP-SWR-093, 094 |
| 19 | Xe trước đổi làn hoặc không còn là mục tiêu ACC giữa lúc bám | LCC planner rời FOLLOW trong một chu kỳ; còn mất vạch thì COAST, hết `T_coast` báo `path_valid = false` | PP-SWR-172, 173, 176 |

## 11. Calibration parameters {#design-calibration}

Một bộ calibration cho mọi xe. Giá trị khởi đầu là điểm xuất phát; Software Qualification Test Specification quét trong dải và chọn bộ tốt nhất. Giới hạn lấy từ Software Requirements Specification mục 7 và từ requirement.

| Tham số | Đơn vị | Khởi đầu | Dải quét | Giới hạn | Ảnh hưởng |
|---|---|---|---|---|---|
| `conf_ego` | — | 0,6 | 0,4–0,8 | 0–1 | PP-SWR-123, 124 |
| `conf_edge` | — | 0,7 | 0,5–0,9 | 0–1 | PP-SWR-047 |
| `conf_inferred` | — | 0,8 | 0,7–0,95 | > `conf_ego` | PP-SWR-047, 147, 148 |
| `T_coast` | s | 1,0 | 0,5–1,0 | ≤ 1 s | PP-SWR-124 |
| `free_space_min` | m | 0,1 | 0–0,3 | ≥ 0 | PP-SWR-063 |
| `delta_ay` | m/s² | 0,2 | 0,1–0,4 | ≥ 0 | Target 008, 064 |
| `epsilon_ay` | m/s² | 0,2 | 0–0,5 | 0–2,5 | PP-SWR-006 |
| `ay_margin_hwa` | m/s² | 0,1 | 0–0,2 | 0–0,3 (PP-SWR-001) | Phần a_y path LCC được vượt aysmax để kéo xe về. PP-SWR-051, 136; PP-ASM-029 |
| `T_flag` | s | 0,2 | 0,15–0,5 | > 0 | Target 008, 064 |
| `v_lat_end` | m/s | 0,15 | 0,05–0,15 | ≤ 0,15 (mentor) | PP-SWR-032, 090 |
| `d_end` | m | 0,10 | 0,05–0,10 | ≤ 0,10 (mentor) | PP-SWR-032, 084, 090 |
| `heading_end` | ° | 0,5 | 0,3–1,0 | ≥ 0 | PP-SWR-032, 090 |
| `ay_add_end` | m/s² | 0,2 | 0,1–0,3 | ≥ 0 | PP-SWR-032, 090 |
| `T_end_hold` | s | 0,5 | 0,3–1,0 | ≥ 0 | PP-SWR-032, 090 |
| `T_end_margin` | s | 0,25 | 0–0,3 | 0–0,4 | PP-SWR-032, 090 |
| `T_lka` | s | 1,25 | 1,0–2,5 | > 0 | Pha chặn đà của LKA. PP-SWR-110, 112, 114. Target 081, 087 |
| `T_elk` | s | 0,75 | 0,5–2,0 | > 0 | Pha chặn đà của ELK. PP-SWR-111, 113, 115. Target 082 |
| `T_return` | s | 4,0 | 3,0–5,0 | > 0 | Pha về tâm của LKA, ELK. PP-SWR-085, 094. Target 081, 082 |
| `T_return_object` | s | 1,5 | 1,0–2,5 | > 0 | Đoạn về nhanh của ELK vì xe làn bên. PP-SWR-088 |
| `d_return_object` | m | 0,2 | 0,1–0,3 | 0–0,5 | Điểm chuyển từ đoạn nhanh sang đoạn chậm. PP-SWR-094 |
| `ref_rate` | m/s | 0,1 | 0,05–0,3 | ≥ 0 | Target 050; PP-SWR-093, 120 |
| `stitch_reset` | m | 0,1 | 0,05–0,2 | ≥ 0 | Target 050; PP-SWR-100 |
| `stitch_soft_min` | m | 0,02 | 0–0,05 | ≥ 0 | Target 050; PP-SWR-100 |
| `k_jump` | σ | 3 | 2–5 | ≥ 0 | PP-SWR-121, 122 |
| `T_confirm` | s | 1,0 | 0,5–2,0 | ≥ 0 | PP-SWR-060, 061, 093 |
| `offset_max` | m | 0,3 | 0–0,5 | ≥ 0 | PP-SWR-056; target 057 (chỉ dòng hai xe lớn) |
| `offset_truck` | m | 0,10 | 0,05–0,10 | ≤ 0,10 (mentor) | PP-SWR-055, 066 |
| `gap_truck_min` | m | 1,5 | 1,0–2,0 | > 0 | PP-SWR-055, 056; target 057 |
| `dlc_offset_min` | m | 0,3 | 0–0,5 | ≥ 0 (PP-SWR-051) | Target 057 |
| `ttc_offset_start` | s | 3,0 | 2,0–4,0 | ≥ 0 | PP-SWR-058 |
| `t_offset_hold` | s | 1,0 | 0–2,0 | ≥ 0 | Target 059 |
| `follow_lat_max` | m | 1,0 | 0,6–1,2 | > 0 (mentor, tunable) | PP-SWR-170, 171 |
| `follow_vlat_max` | m/s | 0,6 | 0,3–0,8 | > 0 (mentor, tunable) | PP-SWR-170, 171 |

Calibration parameter cấp thuật toán (bộ nhớ biên, trọng số của kỹ thuật lập path, ước lượng đường) ở Software Detailed Design mục 15.

| Tham số dùng chung | Đơn vị | Khởi đầu | Ảnh hưởng |
|---|---|---|---|
| `split_width_m` | m | 0,5 | Ngưỡng tuyệt đối phát hiện tách/nhập nhánh |
| `split_width_fraction` | — | 0,2 | Ngưỡng theo bề rộng làn |
| `road_gate_sigma` | σ | 3,0 | Cổng NIS trong T5 |
| `T_amb` | s | 0,5 | Thời gian chờ khi reference mơ hồ |
| `ambiguous_view_min` | m | 10 | Tầm nhìn chung tối thiểu khi mơ hồ |

**Calibration Quintic**

| Tham số | Đơn vị | Khởi đầu | Dải quét | Giới hạn | Ảnh hưởng |
|---|---|---|---|---|---|
| `T_recenter` | s | 3,5 | 2,5–5,0 | Giới hạn của PP-SWR-001, 003 | Target 002, 053 |
| `ay_add_max_hwa` | m/s² | 0,5 | 0,3–1,0 | ≤ 2,8 (PP-SWR-001) | Target 002, 053, 059 |
| `jerk_target_hwa` | m/s³ | 2,5 | 1,5–5,0 | ≤ 5 (PP-SWR-003) | Target 004 |

Calibration QP được đặc tả ở Software Detailed Design mục 15.

## Appendix A. Analysis {#design-appendix}

**A.1 Sai số bù trễ, 25 m/s** (PP-ADR-002, PP-SWR-012).

| Nguồn sai | Sai lệch ngang của tham chiếu |
|---|---|
| Không bù, trong cua R = 250 m, trễ 100 ms | 0,25 m ở 25 m, 0,5 m ở 50 m |
| Bù bằng trễ danh định, jitter ±20 ms | 0,05 m ở 25 m |
| Đồng hồ lệch ±10 ms trước lần đồng bộ đầu | 0,025 m ở 25 m |
| Sau đồng bộ gPTP, ±50 µs | Không đáng kể |

**A.2 Tuổi tối đa 250 ms** (PP-ADR-003, PP-SWR-131). Ego-motion lưu 0,5 s, đủ để dời 250 ms. Bias xấu nhất 1 °/s làm sai hướng 0,0044 rad sau 250 ms, tức 0,11 m ở 25 m; bias 0,3 °/s chỉ 0,03 m. Sai vận tốc vật thể 0,3 m/s nhân 250 ms ra 0,075 m.

**A.3 Trễ bộ lọc yaw rate 50 ms** (PP-SWR-138). Sai hướng khi bù trễ camera khoảng 1 cm ở 25 m; sai độ cong khi vào clothoid R = 250 m ở 90 km/h khoảng 0,00007 1/m, dưới ngưỡng 0,0003 1/m của PP-SWR-102 ở đoạn 0–1 s.

**A.4 Dead reckoning khi không có biên** (PP-ADR-009, `T_coast`). 25 m/s, bias yaw rate 0,3 °/s, nhiễu v_y σ = 0,05 m/s:

| Thời gian | Lệch do bias | Lệch do nhiễu v_y |
|---|---|---|
| 0,5 s | 0,02 m | 0,03 m |
| 1 s | 0,06 m | 0,05 m |
| 2 s | 0,25 m | 0,10 m |
| 3 s | 0,56 m | 0,15 m |

Bias 1 °/s (offset cảm biến thô Bosch SMI230): 0,22 m sau 1 s, 0,87 m sau 2 s.

**A.5 Đưa xe về giữa.** Quintic từ lệch d0 về 0: a_y lớn nhất ≈ 5,77·d0/T². Với d0 = 0,5 m và a_y thêm vào 0,5 m/s², T ≥ 2,4 s.

**A.6 Thời lượng LKA**, quintic từ lúc kích hoạt (TLC = 1,0 s) về tâm làn. Ô ghi a_y lớn nhất [m/s²] / jerk lớn nhất / jerk trung bình 0,5 s [m/s³]:

| v_lat lúc kích hoạt | T = 2 s | T = 3 s | T = 4 s |
|---|---|---|---|
| 0,2 m/s | 1,26 / 6,3 / 2,8 | 0,65 / 2,1 / 1,2 | 0,41 / 1,0 / 0,7 |
| 0,4 m/s | 1,36 / 6,6 / 2,8 | 0,78 / 2,5 / 1,5 | 0,54 / 1,3 / 0,9 |
| 0,6 m/s | 1,47 / 6,9 / 2,9 | 0,91 / 2,8 / 1,7 | 0,66 / 1,5 / 1,1 |

T = 2 s vượt jerk 5 m/s³; T = 4 s đưa xe ra gần vạch hơn (còn 0,10–0,16 m so với 0,13–0,28 m khi T = 3 s). Bảng này tính cho một quintic về tâm. Từ PP-TS-026, `T_lka` là thời lượng pha chặn đà.

**A.7 Bám xe trước** (PP-SWR-170 đến 173, PP-ASM-025).

| Mục | Phép tính |
|---|---|
| Sai số tâm làn gốc sau 30 m, bias yaw rate 0,3 °/s (PP-SWR-136) | y = v·b·t²/2 với t = 30 / v: 0,14 m ở 60 km/h (t = 1,8 s); 0,28 m ở 30 km/h (t = 3,6 s) |
| Lệch ngang của xe trước trong `base_link` khi vào cua | y = x² / (2R): 3,0 m ở x = 30 m, R = 150 m. Vì vậy V3, V4 đo theo tâm làn gốc, không theo trục `base_link` |
| Góc vô lăng 20° (M4) | Ví dụ tỉ số lái 15, chiều dài cơ sở 2,7 m: góc bánh 1,33°, κ = tan(1,33°) / 2,7 = 0,0086 1/m, R ≈ 116 m. Cua R = 200 m cần khoảng 11,6° và a_y = 1,1 m/s² ở 54 km/h |

## Revision history {#revision-history}

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 0.5–1.7 | 2026-11-09–2026-11-13 | Baseline BL1; hoàn thiện các thành phần, calibration, reference line, dời tâm, tầm nhìn và can thiệp LKA/ELK (PP-ADR-011, 014; PP-TS-016). |
| 1.8–1.13 | 2026-11-16–2026-11-18 | Điều chỉnh liên tục path và stitching; tách hai planner, bổ sung bám xe, hành lang và can thiệp hai pha theo mentor (PP-TS-021, 026; PP-PR-062, 071, 072). |
| 1.14–1.17 | 2026-11-23–2026-11-26 | Điều chỉnh giới hạn a_y, đường về sau tránh xe và contract generator; quét `T_end_margin` (PP-TS-020, 030, 031). |
| 1.18 | 2026-11-26 | Mục 11: `T_end_margin` 0,25 s, quét lại trên bộ chỉnh có ca ghép (PP-PR-095): không báo sớm như 0,3 s, báo muộn ít hơn |
| 1.19 | 2026-11-28 | Mục 4 bổ sung hành lang LCC từ hai mép đường (PP-PR-100) |
| 1.20 | 2026-12-01 | Chống c2 sai ở xa bằng ước lượng chung đường (PP-ADR-022) |
| 1.21 | 2026-12-03 | Đặc tả quyền sở hữu state, reference line, hai phiên bản build và calibration. |
| 1.22 | 2026-12-03 | Mục 3 và 9.1: Quintic và QP là hai planner tách biệt, không mã dùng chung (PP-ADR-023) |
