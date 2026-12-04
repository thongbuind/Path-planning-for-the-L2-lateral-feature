# Interface Control Document

| Mục | Nội dung |
|---|---|
| Mã tài liệu | `PP-ICD` |
| Phiên bản | 1.17 |
| Trạng thái | BL1 |
| Tác giả | thongbui |
| Người review | thongbui |
| Cập nhật | 2026-12-04 |

## 1. Purpose and scope {#icd-scope}

- **Mục đích.** Định nghĩa mọi interface của hai path planner (LCC planner và LKA/ELK planner): message, trường, kiểu, đơn vị, hệ toạ độ, tần số, timeout.
- **Phạm vi.** Input và output trực tiếp của hai planner: 9 input, 4 output. Mỗi planner có contract gọi hàm riêng (mục 4).
- **Ngoài phạm vi.** Interface giữa các khối khác (camera với lane model, khối Chức năng ADAS với HMI, arbitrator với Lateral Controller, EPS với Lateral Controller). Cách planner dùng dữ liệu nằm ở tài liệu Software Architectural Design.

## 2. References {#icd-references}

| Tài liệu | Dùng cho |
|---|---|
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=vi) | Requirement về output, timeout, input không hợp lệ |
| [Software Architectural Design](report.html?doc=path-planner-software-architectural-design&lang=vi) | Planner dùng từng input thế nào |
| [ADAS Function Specification](report.html?doc=adas-function-specification&lang=vi) | Ý nghĩa của state, side, tlc trong FunctionRequests |
| Signal list nhóm Motion (`docs/reference/vehicle-signal-list.txt`) | Tín hiệu khung gầm, tần số, đơn vị (mentor) |
| Autoware `autoware_planning_msgs/Trajectory` | Định dạng Trajectory |
| AUTOSAR E2E Profile 1; SAE J1850 | Counter và CRC của khung CAN |
| AUTOSAR E2E Protocol Specification R22-11, mục 6.8 (Profile 5) | Trạng thái kiểm counter của message pub/sub |
| IEEE 802.1AS (gPTP) | Đồng bộ đồng hồ giữa các ECU |

## 3. Interface overview {#icd-overview}

| Message | Từ → tới | Truyền | Tần số | Timeout | Tuổi tối đa | Mục |
|---|---|---|---|---|---|---|
| LaneModel | Lane Model → Planner | Pub/sub | 20 Hz | 150 ms | 250 ms | 5.1 |
| ObjectList | Perception → LCC planner | Pub/sub | 20 Hz | 150 ms | 250 ms | 5.2 |
| LeadTarget | Perception → LCC planner | Pub/sub | 20 Hz | 150 ms | 250 ms | 5.9 |
| `IMU_Data`, `SAS_Steering`, `ESC_Speed` | Xe → Planner | CAN | 100, 100, 50 Hz | 30, 30, 60 ms | — | 5.3 |
| VehicleStateEstimate | State Estimator → Planner | Pub/sub | 50 Hz | 60 ms | 30 ms | 5.4 |
| EgoMotionQuery | Planner ↔ Ego-motion | Gọi hàm | Mỗi chu kỳ | — | — | 5.5 |
| FunctionRequests | Chức năng ADAS → Planner | Pub/sub | 40 Hz | 75 ms | 45 ms | 5.6 |
| LongitudinalPlan | Khối dọc → Planner | Pub/sub | 40 Hz | 75 ms | 45 ms | 5.7 |
| VehicleConfig | Cấu hình xe → Planner | Đọc lúc khởi động | — | — | — | 5.8 |
| Trajectory | Mỗi planner → Arbitrator | Pub/sub | 40 Hz | 75 ms | — | 6.1 |
| LccStatus | LCC planner → Chức năng ADAS, Arbitrator | Pub/sub | 40 Hz | 75 ms | — | 6.2 |
| InterventionStatus | LKA/ELK planner → Chức năng ADAS, Arbitrator | Pub/sub | 40 Hz | 75 ms | — | 6.3 |
| LateralLimits | LCC planner → Khối dọc | Pub/sub | 40 Hz | 75 ms | — | 6.4 |

Arbitrator của hệ thống chọn Trajectory của một planner rồi gửi Lateral Controller; interface đó ngoài phạm vi (PP-ASM-022). Trong simulator có arbitrator chạy thử.

| Quy tắc | Giá trị | Nguồn |
|---|---|---|
| Tần số khung CAN | Theo signal list | mentor |
| Tần số planner và khối Chức năng ADAS | 40 Hz | mentor |
| Timeout nhận | 3 chu kỳ danh định của message, tức cho phép mất 2 message liên tiếp | nhóm tự thống nhất |
| Bước counter lớn nhất được nhận (MaxDeltaCounter) | ⌊(timeout + chu kỳ planner) / chu kỳ message⌋: LaneModel, ObjectList 3; VehicleStateEstimate, FunctionRequests, LongitudinalPlan 4 | Suy từ timeout nhận: không bỏ message mà timeout còn chấp nhận; AUTOSAR PRS E2E R22-11 [PRS_E2E_00654] để giá trị cho hệ thống chọn |
| Tuổi tối đa | Trễ lớn nhất giả định (Software Requirements Specification mục 6) cộng 1 chu kỳ. LaneModel, ObjectList, LeadTarget: 250 ms (PP-SWR-131) | nhóm tự thống nhất |

## 4. Common conventions {#header}

**Header của message nội bộ.** Mọi message pub/sub có header này. LccStatus, InterventionStatus, LateralLimits, FunctionRequests không có `frame_id`.

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `stamp_us` | uint64 [µs] | Thời điểm dữ liệu mô tả, theo đồng hồ của ECU gửi, đã đồng bộ gPTP. Khung CAN: gán lúc nhận, theo đồng hồ ECU nhận |
| `counter` | uint8 | Tăng 1 mỗi lần gửi, quay vòng 0–255 |
| `valid` | bool | Cờ hợp lệ của cả message |
| `frame_id` | uint8 enum | `BASE_LINK`: tâm trục sau, x tiến, y trái, z lên |

**Kiểu dữ liệu.**

| Loại | Quy ước |
|---|---|
| Đại lượng vật lý | float32, đơn vị SI, trừ thời gian |
| Thời gian | uint64, µs |
| Enum | uint8, mỗi giá trị là một số cố định |
| Mảng | Kích thước cố định: `lines[4]`, `road_edges[2]`, `objects[32]`, `points[31]`, `requests[3]`. Mảng không theo thứ tự cố định có trường đếm số phần tử dùng thật |

**Cách truyền.**

| Cách | Dùng cho |
|---|---|
| CAN | Tín hiệu khung gầm, có DBC, counter, CRC |
| Pub/sub trong bộ nhớ | Đường nội bộ ECU ADAS, giống middleware: có trễ, jitter, có thể mất |
| Gọi hàm | Ego-motion: trả kết quả trong cùng chu kỳ |

**Kiểm tra ở bên nhận.**

- Bên nhận ghi `rx_us`: thời điểm middleware giao message, theo đồng hồ của ECU nhận.
- Quá timeout nhận thì message không hợp lệ. Timeout tính từ `rx_us` của message mới nhất.
- Tuổi = thời điểm hiện tại trừ `stamp_us`. Quá tuổi tối đa thì message không hợp lệ.
- Khung CAN gán stamp lúc nhận, nên chỉ kiểm timeout, counter và CRC.
- Counter của message pub/sub, theo trạng thái của AUTOSAR E2E Profile 5 ([PRS_E2E_00591]). Bước = counter mới trừ counter của message nhận trước đó, theo modulo 256. Bên nhận giữ message dùng được gần nhất; timeout và tuổi tính trên message đó.

| Bước | Trạng thái E2E | Xử lý |
|---|---|---|
| 1 | OK | Dùng |
| 2 tới MaxDeltaCounter | OKSOMELOST | Dùng; các message giữa coi như mất |
| 0 (lặp hoặc đứng yên) | REPEATED | Bỏ, như mất message |
| Lớn hơn MaxDeltaCounter | WRONGSEQUENCE | Bỏ, như mất message; message sau có bước 1 thì dùng lại |
| Lớn hơn MaxDeltaCounter, khi message đang giữ đã quá timeout | Đồng bộ lại | Dùng: input đã coi như mất, bỏ thêm chỉ làm chậm hồi phục (như MaxDeltaCounter tăng dần của E2E Profile 1, 2) |

- Message pub/sub có `valid = false` bị bỏ như mất message; counter của nó vẫn được theo dõi. Riêng LeadTarget, frame đúng thứ tự có `valid = false` báo mất mục tiêu và thu hồi target đang giữ ngay khi nhận (mục 5.9, PP-SWR-176).

**Contract gọi hàm của planner.** Mỗi planner là một thư viện C11 (PP-ADR-013, PP-ADR-016). Bên gọi cấp vùng nhớ trạng thái; planner không cấp phát động, không đọc file, không đọc đồng hồ hệ thống. Hai planner có bốn hàm cùng contract, khác tiền tố: `pp_lcc_` cho LCC planner, `pp_lkaelk_` cho LKA/ELK planner. Hai planner không chia sẻ trạng thái lúc chạy.

| Hàm | Khi nào | Vào | Ra |
|---|---|---|---|
| `pp_<planner>_state_size` | Trước khởi tạo | — | Số byte vùng nhớ trạng thái |
| `pp_<planner>_init` | Một lần lúc khởi động | Vùng nhớ trạng thái, VehicleConfig | Kết quả khởi tạo. Sai VehicleConfig hoặc calibration ngoài giới hạn thì planner không gửi Trajectory (PP-SWR-146) |
| `pp_<planner>_step` | Mỗi chu kỳ 25 ms, tại t0 | t0; với mỗi input: message mới nhất và `rx_us`, hoặc chưa nhận; hàm EgoMotionQuery | LCC planner: Trajectory, LccStatus, LateralLimits. LKA/ELK planner: Trajectory, InterventionStatus. Mỗi output kèm cờ có gửi hay không |
| `pp_<planner>_version` | Bất cứ lúc nào | — | Chuỗi định danh bản build: phiên bản, commit mã nguồn, mã bộ calibration (R79 Annex 6 3.3.5) |

Interface được định nghĩa một lần trong `interfaces/schema/` của mã nguồn. Từ đó sinh header C cho planner và kiểu Python cho simulator; cùng định nghĩa dùng được để sinh file `.msg`.

## 5. Input {#icd-input}

### 5.1 LaneModel {#lane-model}

- Vạch của ba làn (làn đang chạy, làn trái, làn phải) và mép đường hai bên, trong `base_link` tại lúc camera chụp.
- `lines[4]` luôn theo thứ tự L2, L1, R1, R2. L1, R1 là hai biên làn đang chạy; L2, R2 là vạch ngoài của làn trái và làn phải. `road_edges[2]` theo thứ tự trái, phải.
- Mỗi vạch và mép đường: y(x) = c0 + c1·x + c2·x² + c3·x³, κ ≈ 2·c2, trong đoạn tầm nhìn đã thật sự quan sát.
- Lane Model báo đúng `status` của từng vạch, không tự dựng vạch làn mình từ vạch làn bên.
- Tầm nhìn báo riêng cho từng vạch và mép đường, đổi theo từng frame. Planner nhận mọi `view_range_end > view_range_start` và dùng tối đa 126 m; phần xa hơn bỏ qua, không làm input không hợp lệ (PP-SWR-017).
- Lane Model đảm bảo bốn điều sau cho từng vạch và mép đường có `status` MEASURED (PP-PR-126):
  - **P1. Chỉ báo phần đã quan sát.** Đầu xa của đoạn báo ra dừng khi vạch ra khỏi FOV hoặc khi vạch quay ngược (x giảm theo chiều dài cung). Không nối thêm đoạn hiện lại phía sau. Đầu gần theo `view_range_start` của camera.
  - **P2. Chỉ báo phần cubic biểu diễn được.** Nếu y(x) không biểu diễn được vạch, Lane Model cắt `view_range_end` tại đoạn dài nhất mà cubic còn khớp theo P3. Không gửi đa thức sai với `status` MEASURED.
  - **P3. Báo đúng sai số.** Trong `[view_range_start, view_range_end]`, đa thức lệch khỏi vạch thật không quá 3·σ_c0.
  - **P4. Không đủ dữ liệu thì báo mất.** Vạch không có phần nào trong FOV, hoặc đoạn còn lại sau khi cắt ngắn hơn độ dài tối thiểu, thì báo `status` LOST, không đoán.

| Giá trị | Mức | Nguồn |
|---|---|---|
| FOV ngang | 100° | nhóm tự thống nhất (như camera giao lộ) |
| σ_c0 | 0,03 m, nên P3 cho phép 0,09 m | nhóm tự thống nhất (mức F01 a) |
| Độ dài tối thiểu của đoạn bị cắt (P4) | 4 m | nhóm tự thống nhất |

- Planner tin các trường `view_range_*`, `variance`, `confidence` theo đúng giá trị nhận được. Planner không tự phát hiện vạch quay ngược.
- Simulator mặc định mô phỏng Lane Model đúng P1–P4. Lane Model vi phạm P1–P4 chỉ dùng trong ca lỗi có chủ đích.

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `lines[4].c0` … `c3` | float32 [m], [-], [1/m], [1/m²] | Hệ số đa thức |
| `lines[4].variance` | float32[4] | Phương sai của c0 … c3 |
| `lines[4].view_range_start`, `view_range_end` | float32 [m] | Đoạn quan sát được, theo x trong `base_link` |
| `lines[4].confidence` | float32 [0..1] | Độ tin cậy |
| `lines[4].type` | uint8 enum { DASHED, SOLID, DOUBLE, UNKNOWN } | Loại vạch sơn |
| `lines[4].crossable` | bool | Được phép vượt, xét theo phía xe đang ở, kể cả vạch kép đứt-liền |
| `lines[4].status` | uint8 enum { MEASURED, PREDICTED, LOST } | Đo, dựng lại, mất |
| `lines[4].predicted_duration` | float32 [s] | Thời gian đã dựng lại |
| `road_edges[2].c0` … `c3`, `variance`, `view_range_start`, `view_range_end`, `confidence`, `status`, `predicted_duration` | Như `lines[4]` | Như `lines[4]` |
| `road_edges[2].type` | uint8 enum { CURB, GRASS_GRAVEL, BARRIER, GUARDRAIL, WALL, UNKNOWN } | Loại mép đường |
| `lane_width` | float32 [m] | Bề rộng làn đang chạy |
| `lane_width_source` | uint8 enum { MEASURED, REMEMBERED } | Bề rộng đo được hay nhớ được |
| `lane_change` | uint8 enum { NONE, LEFT, RIGHT } | Bật sau khi Lane Model đã đánh lại vị trí các vạch theo làn mới |

### 5.2 ObjectList {#perception}

- Chỉ LCC planner dùng (dời tâm, PP-SWR-055). LKA/ELK planner không đọc ObjectList: nguy cơ ở làn bên do khối Chức năng ADAS xét.
- Phủ cả phía sau nhờ radar góc. Vị trí là tâm vật thể, trong `base_link` tại thời điểm đo.
- Vận tốc so với mặt đất, chiếu lên `base_link`. Xe ngược chiều có vx < 0. `heading` là góc của vector vận tốc.
- `id` ổn định qua các frame.

| Trường | Kiểu [đơn vị] |
|---|---|
| `num_objects` | uint8 [0..32] |
| `objects[32].id` | uint32 |
| `objects[32].x`, `y` | float32 [m] |
| `objects[32].vx`, `vy` | float32 [m/s] |
| `objects[32].heading` | float32 [rad] |
| `objects[32].length`, `width` | float32 [m] |
| `objects[32].existence_probability` | float32 [0..1] |

### 5.3 Chassis CAN {#can}

- Planner đọc yaw rate, a_x, a_y (bản đã lọc), góc và tốc độ quay vô lăng, tốc độ xe và chiều chạy. Mô-men tài xế đi tới khối Chức năng ADAS; tốc độ từng bánh, odometer đi tới Ego-motion.
- ID, vị trí byte và hệ số dưới đây là của simulator. Trên xe thật, lớp nhận đọc DBC của xe và đổi sang cùng đơn vị SI; planner không đổi.
- Bus 500 kbit/s, khung 8 byte. Tải khoảng 250 khung/s, khoảng 7 % băng thông.
- Khi `Direction = STANDSTILL` trong khung `ESC_Speed` hợp lệ, tốc độ đo dùng để lập path là 0 m/s, kể cả khi `VehicleSpeed` có số dư lượng tử hóa.

| Khung | Tín hiệu | Chu kỳ |
|---|---|---|
| `IMU_Data 0x1A0` | Byte 0–1 YawRate (đã lọc) int16 × 0,01 °/s; byte 2–3 AccelX, byte 4–5 AccelY (đã lọc) int16 × 0,001 m/s² | 10 ms |
| `SAS_Steering 0x1B0` | Byte 0–1 SteeringWheelAngle int16 × 0,1 °; byte 2–3 SteeringWheelSpeed int16 × 0,1 °/s | 10 ms |
| `ESC_Speed 0x1C0` | Byte 0–1 VehicleSpeed uint16 × 0,01 km/h; byte 2 bit 0–1 Direction { FORWARD, REVERSE, STANDSTILL } | 20 ms |

| Mục | Quy ước |
|---|---|
| Byte 6 | Bit 0–3 Counter (0–15), bit 4–5 Qualifier { VALID, INIT, DEGRADED, FAULT }, bit 6–7 dự phòng |
| Byte 7 | CRC-8 SAE J1850 (đa thức 0x1D) trên byte 0–6 cộng Data ID, theo AUTOSAR E2E Profile 1 |
| Data ID | Không gửi, hai bên biết trước: IMU 0x10, góc lái 0x11, ESC 0x12 |
| Thứ tự byte | Intel (little-endian) |
| Dấu | Theo `base_link`: yaw rate, a_y, góc vô lăng dương khi sang trái |
| Đơn vị | Trên CAN theo đơn vị của xe (°, °/s, km/h); lớp nhận đổi sang SI một lần, sau khi kiểm CRC (mentor) |
| Ưu tiên | Tín hiệu nhanh hơn có ID nhỏ hơn |
| Hợp lệ | `valid` = Qualifier VALID, CRC đúng, counter hợp lệ. CRC sai hoặc counter lặp thì bỏ khung; counter nhảy thì ghi nhận mất khung |

### 5.4 VehicleStateEstimate {#state-estimator}

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `lateral_velocity` | float32 [m/s] | v_y tại tâm trục sau. Nếu ước lượng ở trọng tâm: v_y,sau = v_y,trọng tâm − r·l_r |
| `lateral_velocity_variance` | float32 [m²/s²] | Phương sai của v_y |
| `slip_angle` | float32 [rad] | β ≈ v_y / v |

Stamp là thời điểm ước lượng.

### 5.5 EgoMotionQuery {#ego-motion}

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `request.t1_us`, `request.t2_us` | uint64 [µs] | Hai thời điểm, trong 0,5 s gần nhất |
| `response.valid` | bool | Kết quả dùng được hay không (ví dụ bánh xe trượt) |
| `response.dx`, `dy` | float32 [m] | Chuyển động thật của `base_link` từ t1 tới t2, kể cả trượt ngang, trong `base_link` tại t1 |
| `response.dyaw` | float32 [rad] | Góc quay từ t1 tới t2 |

### 5.6 FunctionRequests {#function-requests}

- `requests[3]` theo thứ tự LCC, LKA, ELK. Stamp là thời điểm gửi yêu cầu.
- Planner xử lý OFF, UNAVAILABLE, FAULT như nhau; log phân biệt được.
- Cả hai planner đọc cùng message. LCC planner đọc state LCC, và đọc state LKA, ELK, `driver_override` để biết khi nào path phải bắt đầu từ vị trí xe (PP-SWR-039, 040). LKA/ELK planner đọc state LKA, ELK và `driver_override`.

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `requests[3].state` | uint8 enum { OFF, UNAVAILABLE, STANDBY, REQUEST, FAULT } | OFF: tài xế tắt. UNAVAILABLE: bật nhưng điều kiện chưa thoả. FAULT: lỗi |
| `requests[3].side` | uint8 enum { NONE, LEFT, RIGHT } | Phía xe đang trôi. LCC dùng NONE |
| `requests[3].tlc` | float32 [s] | TLC do khối Chức năng ADAS tính. LCC bỏ qua |
| `requests[3].elk_reason` | uint8 enum { NONE, SOLID_LINE, ROAD_EDGE, ONCOMING, OVERTAKING } | Với yêu cầu ELK `ROAD_EDGE`, planner chọn `road_edges[]` theo `side` và kiểm PP-SWR-047. Các giá trị còn lại dùng để ghi log |
| `requests[3].cancel_reason` | uint8 enum { NONE, DRIVER_OVERRIDE, INDICATOR, SPEED, LANE_QUALITY, ESC, FAULT } | Chỉ ghi log |
| `driver_override` | bool | Tài xế đang ghi đè, chung cho message |

### 5.7 LongitudinalPlan {#longitudinal-plan}

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `mode` | uint8 enum { OFF, CRUISE, FOLLOW, CURVE_LIMIT } | Chế độ của khối dọc |
| `points[31].v` | float32 [m/s] | Tốc độ dự kiến, bước 0,1 s, cùng lưới với Trajectory. Dải 0–182,04 m/s, bằng dải tốc độ của `ESC_Speed` (mục 5.3) |
| `points[31].a` | float32 [m/s²] | Gia tốc dự kiến. ±32,767 m/s² là dải kiểm tra dữ liệu theo mã hóa AccelX của `IMU_Data` (mục 5.3) |
| `target_id` | uint32 | Vật thể đang bám; 0 nếu không có. LCC planner so với `LeadTarget.id` để biết xe trước có là mục tiêu ACC (PP-SWR-170) |

### 5.8 VehicleConfig {#vehicle-config}

- Đọc một lần lúc khởi động. Thiếu thì planner không gửi Trajectory (PP-SWR-146).
- Đây là nguồn duy nhất cho thông số xe: planner không giả định một xe cụ thể.

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `wheelbase` | float32 [m] | Chiều dài cơ sở |
| `rear_axle_to_cg` | float32 [m] | Tâm trục sau tới trọng tâm |
| `vehicle_width` | float32 [m] | Bề rộng kể cả gương, ≤ 2,5 m (QCVN 09:2015/BGTVT 2.1.1.1 b) |
| `steering_ratio` | float32 [-] | Góc vô lăng chia góc bánh trước |
| `max_wheel_angle` | float32 [rad] | Góc bánh trước tối đa |
| `max_steering_wheel_rate` | float32 [rad/s] | Tốc độ quay vô lăng tối đa |
| `actuator_delay` | float32 [s] | Trễ chấp hành danh định của EPS |

### 5.9 LeadTarget {#lead-target}

- Chỉ LCC planner dùng, để bám xe trước khi mất vạch làn mình (PP-SWR-170 đến 177). Perception gửi xe đang là mục tiêu ACC; không có thì `valid = false`.
- Vị trí là tâm xe trước, trong `base_link` tại thời điểm đo. Vận tốc tương đối là vận tốc xe trước trừ vận tốc xe mình, chiếu lên `base_link`.

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `id` | uint32 | Ổn định qua các frame; so với `LongitudinalPlan.target_id` |
| `classification` | uint8 enum { UNKNOWN, CAR, TRUCK, MOTORCYCLE, OTHER } | Chỉ CAR và TRUCK được bám (điều kiện V1, M6) |
| `x`, `y` | float32 [m] | Tâm xe trước |
| `gap` | float32 [m] | Từ bumper trước xe mình tới bumper sau xe trước (điều kiện V2) |
| `heading` | float32 [rad] | Hướng xe trước so với trục x của `base_link` |
| `vx_rel`, `vy_rel` | float32 [m/s] | Vận tốc tương đối; x dọc, y ngang |
| `existence_probability` | float32 [0..1] | Độ tin cậy; dưới `exist_min` thì coi như không có xe trước |

## 6. Output {#icd-output}

### 6.1 Trajectory {#trajectory}

- Theo Autoware Trajectory, trong `base_link` tại `header.stamp_us`. `stamp_us` là thời điểm path mô tả, đã bù trễ của lane model.
- 31 điểm, bước 0,1 s, phủ 0–3 s. Bên nhận nội suy tuyến tính theo thời gian giữa hai điểm.
- Bài toán phẳng: pose gồm x, y, yaw. Khi chuyển sang Pose 3D, z = 0 và chỉ quay quanh trục z.

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `points[31].time_from_start` | float32 [s] | Tính từ `header.stamp_us` |
| `points[31].pose.x`, `pose.y` | float32 [m] | Vị trí |
| `points[31].pose.yaw` | float32 [rad] | Hướng tiếp tuyến của path: hướng chuyển động của `base_link`, không phải hướng thân xe. Trong cua hai hướng lệch nhau bằng góc trượt tại trục sau |
| `points[31].longitudinal_velocity_mps` | float32 [m/s] | Theo LongitudinalPlan; thiếu thì tốc độ hiện tại (PP-SWR-153, 154) |
| `points[31].lateral_velocity_mps` | float32 [m/s] | ḋ: tốc độ ngang của path so với reference line, không phải v_y theo thân xe |
| `points[31].acceleration_mps2` | float32 [m/s²] | Theo LongitudinalPlan; thiếu thì 0 |
| `points[31].heading_rate_rps` | float32 [rad/s] | v·κ |
| `points[31].curvature` | float32 [1/m] | Độ cong |
| `points[31].front_wheel_angle_rad` | float32 [rad] | Góc bánh trước gợi ý cho feedforward |
| `points[31].rear_wheel_angle_rad` | float32 [rad] | Luôn bằng 0 |
| `observed_horizon_s` | float32 [s] | Thời điểm trên path mà path ra khỏi tầm nhìn lane model báo; phần sau là ngoại suy và không giữ liên tục giữa hai chu kỳ (PP-SWR-018, PP-ASM-021). Khi FOLLOW, lấy mốc đến trước giữa hết tầm nhìn lane model và tới xe trước. Khi lane model không báo tầm nhìn, lấy mốc tới xe trước |
| `planner_id` | uint8 enum { LCC, LKA_ELK } | Planner đã gửi message (PP-SWR-019) |

`header.valid`: LCC planner đặt bằng `path_valid`. LKA/ELK planner đặt true chỉ khi `active_function` khác NONE và path dùng được (PP-SWR-180).

### 6.2 LccStatus {#path-status}

- Bên nhận: khối Chức năng ADAS và arbitrator. Lateral Controller chỉ điều khiển theo path của LCC planner khi arbitrator chọn path đó, `path_valid = true` và `lcc_mode` khác NONE.

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `path_valid` | bool | Path dùng được. False khi hết `T_coast` hoặc input bắt buộc không hợp lệ (PP-SWR-124, 142 đến 145) |
| `lcc_mode` | uint8 enum { NONE, LANE, INFERRED, FOLLOW, COAST } | Chế độ dựng path. NONE khi LCC không ở REQUEST hoặc `path_valid = false`. LANE: tâm làn từ vạch làn mình. INFERRED: tâm làn suy ra từ biên khác. FOLLOW: bám xe trước (PP-SWR-170 đến 177). COAST: bám path cũ, tối đa `T_coast` |
| `follow_distance` | float32 [m] | Quãng đường đã đi từ lúc vào FOLLOW; 0 khi không ở FOLLOW. Chỉ để ghi log và hiển thị |
| `lateral_limit_reached` | bool | Path đang bị giới hạn vì a_y cần vượt giới hạn của LCC (PP-SWR-007, 009; target 008, 064) |
| `lane_too_narrow` | bool | Khoảng trống mỗi bên nhỏ hơn `free_space_min` (PP-SWR-063) |

### 6.3 InterventionStatus {#intervention-status}

- Bên nhận: khối Chức năng ADAS và arbitrator.

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `path_valid` | bool | Input bắt buộc hợp lệ, planner dựng được path khi có yêu cầu. Không có nghĩa là đang can thiệp (PP-SWR-124, 142 đến 145) |
| `active_function` | uint8 enum { NONE, LKA, ELK } | Kết quả intervention selection (PP-SWR-030): chức năng đang lái. NONE khi không có yêu cầu hoặc `path_valid = false` |
| `lka_phase` | uint8 enum { NONE, ACTIVE, COMPLETED } | Pha LKA. ACTIVE khi LKA đang lái. COMPLETED giữ tới khi LKA rời REQUEST |
| `elk_phase` | uint8 enum { NONE, ACTIVE, COMPLETED } | Pha ELK. ACTIVE khi ELK đang lái. COMPLETED giữ tới khi ELK rời REQUEST |
| `lateral_limit_reached` | bool | Path bị cắt vì giới hạn a_y hoặc jerk của LKA hoặc ELK. Chỉ để ghi log |

Khi hủy can thiệp, pha của chức năng bị hủy về NONE. Trong một InterventionStatus, pha của chức năng vừa hoàn tất có thể là COMPLETED đồng thời pha của chức năng tiếp quản là ACTIVE.

### 6.4 LateralLimits {#lateral-limits}

LCC planner gửi, kể cả khi LKA/ELK planner đang được chọn.

| Trường | Kiểu [đơn vị] | Ý nghĩa |
|---|---|---|
| `v_max` | float32 [m/s] | √(aysmax / κ_max), κ_max là độ cong lớn nhất của đường tham chiếu trong tầm nhìn (PP-SWR-151) |
| `distance` | float32 [m] | Khoảng cách dọc tới điểm có κ_max (PP-SWR-152) |
| `lateral_limit_reached` | bool | Cùng giá trị với LccStatus của cùng chu kỳ (PP-SWR-009) |

## Revision history {#revision-history}

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 1.0–1.10 | 2026-11-10–2026-11-13 | Baseline BL1; chuẩn hóa schema, API, timeout, quy ước chuyển động, tầm nhìn và các tín hiệu path. |
| 1.11–1.12 | 2026-11-14 | Làm rõ kiểm counter và nhận lại message sau timeout theo AUTOSAR E2E Profile 5 (PP-PR-035, 047). |
| 1.13 | 2026-11-18 | Hai planner. Mục 3, 4: contract gọi hàm theo từng planner (`pp_lcc_`, `pp_lkaelk_`), arbitrator nhận Trajectory của cả hai. Mục 5: thêm LeadTarget (5.9); ObjectList chỉ cho LCC planner; FunctionRequests đổi tên HWA thành LCC. Mục 6: PathStatus tách thành LccStatus (có `lcc_mode`, `follow_distance`) và InterventionStatus (`active_function` chỉ NONE, LKA, ELK); Trajectory thêm `planner_id`; LateralLimits chỉ từ LCC planner. Lý do: mentor đổi sản phẩm ngày 18/11 (SRS 1.24, PP-ADR-016). Ảnh hưởng: PP-SWR-009, 019, 150, 170 đến 178, 180, 181; schema trong `interfaces/schema/` và C API cần sinh lại |
| 1.14 | 2026-11-30 | Làm rõ cách công bố tầm quan sát khi FOLLOW và lane model vẫn báo tầm nhìn (PP-SWR-018, PP-PR-114) |
| 1.15 | 2026-12-02 | Mục 5.1: thêm bốn đảm bảo P1–P4 của Lane Model về FOV, đoạn cubic biểu diễn được, sai số và báo mất, kèm mức. Planner tin các trường đó; simulator mặc định mô phỏng đúng P1–P4 (PP-PR-126) |
| 1.16 | 2026-12-04 | Mục 4: làm rõ ngữ nghĩa xác nhận mất LeadTarget đã có ở PP-SWR-176. Giữ schema và chu kỳ truyền. |
| 1.17 | 2026-12-04 | Mục 5.3 quy định tốc độ đo khi STANDSTILL (PP-PR-138). Mục 5.7 làm rõ dải kiểm tra gia tốc dọc (PP-PR-140). |
