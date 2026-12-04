# Software Detailed Design

| Mục | Nội dung |
|---|---|
| Mã tài liệu | `PP-SDD` |
| Phiên bản | 1.45 |
| Trạng thái | BL1 |
| Tác giả | thongbui |
| Người review | thongbui |
| Cập nhật | 2026-12-04 |

## 1. Purpose and scope {#dd-scope}

- **Mục đích.** Mô tả thuật toán của từng thành phần của hai path planner (LCC planner, LKA/ELK planner), đủ để viết code.
- **Phạm vi.** Mười hai unit T1 đến T12, cấu trúc code, calibration parameter cấp thuật toán.
- **Ngoài phạm vi.** Kiến trúc và quyết định (Software Architectural Design, Architecture Decision Records); code của simulator và khối chạy thử (Software Qualification Test Specification).

## 2. References {#dd-references}

| Tài liệu | Dùng cho |
|---|---|
| [Software Architectural Design](report.html?doc=path-planner-software-architectural-design&lang=vi) | Thành phần, chu kỳ, calibration parameter cấp thiết kế |
| [Software Requirements Specification](report.html?doc=path-planner-software-requirements-specification&lang=vi) | Requirement, định nghĩa, giới hạn của calibration parameter |
| [Interface Control Document](report.html?doc=path-planner-interface-control-document&lang=vi) | Message và trường |
| [Software Qualification Test Specification](report.html?doc=path-planner-software-qualification-test-specification&lang=vi) | Chọn kỹ thuật lập path và calibration |
| Werling, Ziegler, Kammel, Thrun (2010), ICRA | Quintic và lấy mẫu trong Frenet; đổi Frenet sang Cartesian |

## 3. Units và cấu trúc code {#dd-units}

### 3.1 Interface của từng unit {#dd-unit-interface}

Chu kỳ dùng hệ `base_link` tại `t0`. Trong Frenet, `s` dọc reference và `d` dương về bên trái. Bảng ghi lịch gọi trong chu kỳ. T5 có một lần dự báo mỗi tick và một lần xét sửa trên mỗi frame camera mới. Calibration được hợp nhất lúc build và giữ cố định khi chạy. Tên module tính từ `src/` của từng bản (`planner_ver_Quintic/`, `planner_ver_QP/`). Hai bản là hai planner tách biệt (PP-ADR-023); cột Module ghi tên chung khi hai bản cùng tên, ghi theo bản khi khác.

| Unit | Module | Input → output | State, calibration và lịch gọi | Truy vết |
|---|---|---|---|---|
| T1 Kiểm input và bù trễ | `core/input.c`, `input_check.c`, `latency.c` | ABI, callback ego-motion → input frame ở `t0` | Message và counter, timeout theo ICD. Đầu mỗi tick | PP-SWR-012, 126–134, 143 |
| T2 Liên kết vạch | `core/association.c` | Lane model ở `t0` → vai trò, offset, bề rộng, split | Track và width memory, `conf_ego`, `conf_inferred`, `k_jump`, `T_confirm`. Sau T1 | PP-SWR-050, 060, 061, 121–123, 147 |
| T3 Tạo mục tiêu reference | `lcc/lateral_target.c` | Reference đã ước lượng, requests và profile tốc độ → mục tiêu ngang, giữ lái, recentering và hỗ trợ vào cua | State recenter và override, `recenter_done`. Sau chọn nguồn LCC | PP-SWR-006, 038, 041, 120, 150 |
| T4 Stitching | `core/stitching.c`, `path_control.c` | Path trước đã dời và candidate → trạng thái đầu và path nối | Path đã phát thuộc instance, `stitch_soft_min`, `stitch_reset`, `cont_margin`. Trước và sau T7 | PP-SWR-040, 100–102 |
| T5 Ước lượng đường | `core/road.c` | Ego-motion và biên đã liên kết → reference, trạng thái dự báo và yaw bias | Pose, 34 ô độ cong cách 4 m, hiệp phương sai, bộ đếm mất vạch. `road_gate_sigma`, `sigma_mem0`, `T_coast` | PP-SWR-051, 060, 124, 125, 136, 147 |
| T6 Trạng thái ngang | `geometry/lateral_state.c`, `core/path_control.c` | Reference, chassis và path trước → trạng thái đầu Frenet | Theo tick khi tạo candidate. Dùng tham số stitching của T4 | PP-SWR-040, 100–102 |
| T7 Sinh path | Quintic: `generator/quintic_duration.c`, `lcc/generate.c`, `lcc/cont_feas.c`. QP: `generator/qp.c`, `qp_candidate.c`, `shift.c`, `mlp_features.c`, `mlp_infer.c`, `lcc/plan.c`. Cả hai: `lkaelk/intervention_path.c` | Trạng thái đầu và mục tiêu → 31 điểm candidate | Thời lượng hoặc solver state tùy bản. Profile LKA/ELK được chốt lúc bắt đầu | PP-SWR-030, 055, 088, 094 |
| T8 Offset | `lcc/offset.c` | ObjectList và reference → offset có giới hạn tốc độ | Hold xe bên, `gap_truck_min`, `offset_truck`, `dlc_offset_min`, `ref_rate`. Trong T3 | PP-SWR-055, 056, 058, 065, 066, 120 |
| T9 Chọn can thiệp | `lkaelk/intervention.c`, `selection.c`, `corridor.c` | Requests, road estimate và biên → phase, active function, corridor | Latch request, corridor và biên mép, `corridor_tau`, `T_end_hold`. Sau T5 | PP-SWR-038, 047, 088, 093, 094 |
| T10 Khả thi | `core/feasibility.c`, `path_control.c` | Candidate và VehicleConfig → path trong giới hạn, cờ giới hạn | Cờ hysteresis của LCC, `T_flag`, `delta_ay`. Trước khi phát | PP-SWR-001, 003, 067, 071, 100–102 |
| T11 Output | `core/output.c`, `lcc/pp_lcc.c`, `lkaelk/pp_lkaelk.c` | Path và trạng thái → ABI | Counter riêng từng output. Cuối tick | PP-SWR-010, 011, 019, 150 |
| T12 FOLLOW | `lcc/follow.c`, `source_mode.c` | LeadTarget, LongitudinalPlan, reference và ego-motion → trail, nguồn và distance | Trail theo ID, tâm gốc, `trail_n`, `trail_spacing`, `follow_dist_margin`. Quan sát mỗi tick, commit khi path đã chấp nhận | PP-SWR-170–177 |

## 4. T1 Latency compensation {#dd-t1}

| Bước | Việc |
|---|---|
| 1 | Input check: khung CAN do lớp nhận kiểm (bỏ CRC sai, counter lặp; ghi nhận mất khi counter nhảy). Message pub/sub: kiểm counter theo Interface Control Document mục 4; message được nhận thay message đang giữ, message bị bỏ hoặc có `valid = false` thì giữ message cũ như mất message. LeadTarget đúng thứ tự với `valid = false` thay frame cũ và thu hồi target để T12 rời FOLLOW. Quá timeout hoặc tuổi > 250 ms hoặc stamp ở tương lai > 10 ms: input không hợp lệ. Tuổi > 170 ms: ghi log (PP-SWR-131 đến 134). LongitudinalPlan có một điểm `v` hoặc `a` ngoài dải của Interface Control Document 5.7, kể cả NaN và vô cực: bỏ cả message, T11 dùng tốc độ hiện tại và gia tốc 0 (PP-SWR-154, 156) |
| 2 | Lấy LaneModel mới nhất, stamp t_c. Truy vấn ego-motion (t_c, t0). Không hợp lệ: `path_valid = false` (PP-SWR-143) |
| 3 | Với mỗi vạch và mép đường: lấy mẫu y(x) mỗi 1 m trong tầm nhìn; đổi mẫu sang `base_link` tại t0 bằng p_mới = R(−Δψ)·(p_cũ − [Δx, Δy]); khớp lại đa thức bậc 3 bằng bình phương tối thiểu; dời tầm nhìn đi Δx |
| 4 | Giữa hai frame camera, lặp bước 2–3 với frame mới nhất; không giữ đa thức đã dời từ chu kỳ trước (PP-SWR-128) |
| 5 | Stamp của IMU lùi đi `imu_filter_delay` lúc nhận. Giá trị đo một lần trên xe: độ trễ làm tương quan chéo giữa yaw rate thô và đã lọc lớn nhất, quét 0–200 ms |
| 6 | LCC chấp nhận `STANDSTILL` khi tốc độ bằng 0 và vẫn kiểm các input điều kiện dựng path. LKA/ELK chỉ xử lý hướng FORWARD như trước. REVERSE đặt lại nguồn ngang (PP-SWR-054, 073) |

T1 lấy trạng thái đứng yên từ `ESC_Speed.Direction` theo Interface Control Document mục 5.3. Khi LCC xử lý STANDSTILL, tốc độ đo là 0. LKA/ELK yêu cầu FORWARD.

## 5. T2 Liên kết vạch {#dd-t2}

| Bước | Việc |
|---|---|
| 1 | Đưa track của từng biên về `t0`. So vị trí và hình dạng trên đoạn chung. Giữ track khi frame nhảy. Xác nhận quan sát mới qua `T_confirm` |
| 2 | Kiểm bề rộng, hướng và độ mở của L1/R1. Ghi SPLIT hoặc MERGE và vị trí tách. Chỉ cập nhật bề rộng và offset khi cặp biên đủ tin |
| 3 | Với một biên đủ tin, lấy tâm bằng cách dời nửa bề rộng nhớ được. Khi cần suy từ biên ngoài, dùng offset đã học hoặc trung tuyến cặp mép đủ điều kiện |
| 4 | Chuyển hình học, vai trò biên và thông tin đổi làn cho T5. LCC chọn nguồn LANE, INFERRED, FOLLOW, COAST hoặc NONE từ kết quả association và road estimate |

Khi COAST, nguồn dùng path trước đã đưa về `t0` trong thời hạn `T_coast`. Khi thiếu nguồn còn hạn, LCC phát path invalid. LKA/ELK kiểm biên và corridor theo T9.

### 5.1 T12 Bám xe trước {#dd-t12}

Chỉ LCC planner. Điều kiện vào và duy trì ở Software Requirements Specification mục 8.13 (V1 đến V6, M1 đến M6); tóm tắt ở Software Architectural Design mục 6.3.

| Bước | Việc |
|---|---|
| 1 | Bộ đệm vết: mảng cỡ cố định `trail_n` điểm, xếp từ cũ tới mới. Mỗi chu kỳ có LeadTarget hợp lệ, `existence_probability` ≥ `exist_min`, loại CAR hoặc TRUCK thì thêm tâm xe trước (x, y) khi cách điểm cuối ≥ `trail_spacing`; đầy thì bỏ điểm cũ nhất. Mỗi chu kỳ dời mọi điểm bằng ego-motion; bỏ điểm đã ở sau xe mình. Frame mất, không hợp lệ, sai loại xe, hoặc báo `id` khác mục tiêu ACC đang có vết thì bỏ qua, không xóa bộ đệm: một frame lỗi không làm mất vết. Xe được ghi đổi thật (`id` mới là mục tiêu ACC, hoặc chưa có mục tiêu ACC) thì xóa bộ đệm. Ghi cả lúc còn vạch, để lúc mất vạch đã có sẵn vết |
| 2 | Tâm làn gốc: reference line của T2 ở lần cuối L1, R1 đủ tin, dời bằng ego-motion mỗi chu kỳ; ngoài đoạn đã quan sát thì ngoại suy theo độ cong cuối. Chiếu xe mình và xe trước lên tâm làn gốc: d_ego, d_lead |
| 3 | Đại lượng điều kiện: V3 = \|d_lead − d_ego\|. V4 = thành phần theo pháp tuyến tâm làn gốc của vận tốc xe trước, lấy từ `vx_rel`, `vy_rel` cộng vận tốc xe mình. M1 = lệch lớn nhất của path tới tâm làn gốc trên đoạn 0–1 s (định nghĩa Lệch ngang của path), so với min(0,8 m, s − `dlc_offset_min`), s = (w_mem − `vehicle_width`) / 2. M3, M4 từ `ESC_Speed`, `SAS_Steering`. M5 = quãng đường tích phân từ ego-motion kể từ lúc vào |
| 4 | Reference line ảo: parabol y(x) khớp bình phương tối thiểu qua các điểm của bộ đệm và vị trí xe trước hiện tại, thêm điểm neo ở xe mình (đầu đường) và các điểm neo dọc `heading` của xe trước, phía sau nó, với trọng số bằng nửa số điểm của vết cộng 5: nhiễu của vết không thành hướng tại xe trước, nơi đường tiếp tục theo cung tròn. Không dùng bậc 3 vì hệ số c3 chỉ khuếch đại nhiễu thành độ cong tại xe trước. Sai số khớp RMS > `trail_fit_max` thì không có path bám (M2 sai); không dùng sai số lớn nhất vì một điểm nhiễu của vết tốt đã làm hỏng (nhiễu vị trí xe trước ở 30 m cỡ 0,25 m). Bề rộng làn = w_mem |
| 5 | T7 tạo path về d = 0 trên reference line FOLLOW. T4 và T10 kiểm continuity và giới hạn LCC. Công bố `observed_horizon_s` tại mốc đến trước giữa x của xe dẫn và mép tầm nhìn lane model đã bù ego-motion. Nếu lane model không báo tầm nhìn, chỉ dùng x của xe dẫn. Độ cong của reference FOLLOW lấy từ phép khớp |
| 6 | Một điều kiện M sai: rời mode, về LANE nếu L1, R1 đủ tin trở lại, không thì COAST (mục 5). T4 nối path. Quãng của M5 cộng dồn qua mọi phiên FOLLOW và chỉ đặt lại khi L1, R1 đủ tin; không chạy FOLLOW ở chu kỳ mà quãng đã đi cộng quãng chu kỳ đó đạt 30 m trừ `follow_dist_margin`; `follow_distance` vẫn tính từ lúc vào phiên |
| 7 | Báo `lcc_mode` và `follow_distance` trong LccStatus theo chế độ đã dựng path của chu kỳ đó (PP-SWR-177) |

## 6. T3 Mục tiêu ngang LCC {#dd-t3}

- Lấy mục tiêu ngang theo nguồn LCC và offset của T8. Với FOLLOW, mục tiêu nằm trên reference của T12.
- Khi tài xế ghi đè hoặc LKA/ELK ở REQUEST, giữ theo trạng thái ngang của xe. Trong lúc giữ và tick nhả giữ, đặt `force_start`. Duy trì recentering tới khi đạt `recenter_done`.
- Khi ego đứng yên và kế hoạch dọc không tiến trong toàn horizon, T7 phát path giữ nguyên pose tại xe và tiếp nối profile góc lái còn hiệu lực. T11 giữ gia tốc dọc theo kế hoạch và T4 khởi tạo từ xe ở tick bắt đầu di chuyển.
- `support_curve` tính trợ giúp theo độ cong và authority. `ramp_support_backward` truyền giới hạn trợ giúp lùi về trước điểm vào cua (PP-SWR-006).

## 7. T4 Stitching và continuity {#dd-t4}

| Bước | Việc |
|---|---|
| 1 | Đưa path chu kỳ trước về `base_link` tại t0 bằng ego-motion. Path cũ hơn timeout của Trajectory (75 ms) coi như không hợp lệ |
| 2 | Trạng thái đầu (d, ḋ, d̈, góc lệch) = S_cũ + w·(S_đo − S_cũ): S_cũ là trạng thái của path cũ tại t0, tính theo reference line mới; S_đo là trạng thái đo (T6); w = clamp((trị tuyệt đối của d_cũ − d_đo − `stitch_soft_min`) / (`stitch_reset` − `stitch_soft_min`), 0, 1). Khi `stitch_reset` ≤ `stitch_soft_min`, w = 0 tới `stitch_reset` và 1 khi vượt (PP-TS-021). Khi LKA, ELK bắt đầu luôn dùng trạng thái đo (PP-SWR-080). Với LCC planner, trong khi `driver_override`, hoặc LKA hoặc ELK ở REQUEST, và ở chu kỳ đầu sau khi hết, dùng trạng thái đo (PP-SWR-039, 040); khi không có FunctionRequests dùng được thì giữ giá trị của message dùng được gần nhất |
| 3 | T7 sinh path ứng viên từ trạng thái đầu. Với LCC, T10 bước 2 cắt path ứng viên trước bước 4 |
| 4 | Chiếu về ngưỡng liên tục: tính lệch lớn nhất giữa path ứng viên và path cũ trên đoạn thời gian chung, chỉ ở các điểm có x ≤ `view_end` của reference line (cả path khi bám reference line cũ), cho lệch ngang Δd, hướng Δψ, độ cong Δκ. Lệch của mỗi điểm chia cho hệ số của đoạn chứa điểm đó trước khi lấy giá trị lớn nhất: 1 cho 0–1 s, 2 cho 1–2 s, 4 sau 2 s (điểm đúng 1 s, 2 s thuộc đoạn trước; PP-TS-022 V1). λ = min(1, `cont_margin`·0,05/Δd, `cont_margin`·0,005/Δψ, `cont_margin`·0,0003/Δκ, ngưỡng chặt nhất của PP-SWR-100 đến 102 (đoạn 0–1 s)). Path gửi = path cũ + λ·(path ứng viên − path cũ) |
| 5 | Bỏ bước 4 ở chu kỳ đầu của mỗi lần LKA, ELK bắt đầu (PP-SWR-031, 049), khi path cũ không hợp lệ, và với LCC planner trong khi `driver_override = true` hoặc LKA hoặc ELK ở REQUEST (PP-TS-017) |

- Bước 2 lấy điểm của path cũ tại t0 bằng nội suy Hermite theo hướng tiếp tuyến. Nội suy dây cung lệch vào trong cua κ·L²·f(1−f)/2 và kéo điểm đầu vào trong mỗi chu kỳ.
- Bước 4 trộn trên 31 điểm Cartesian, cùng cách đo và cùng ba đoạn của PP-SWR-100 đến 102. Vẫn một λ cho cả path nên path gửi là tổ hợp lồi của hai path.
- Tổ hợp lồi của hai path đều nằm trong giới hạn a_y, jerk (ràng buộc tuyến tính theo d̈ và d⃛) thì vẫn nằm trong giới hạn.
- c0 jump: T2 loại biên nhảy nên reference line không nhảy. Nếu là thay đổi thật, bước 4 đưa path tới vị trí mới qua nhiều chu kỳ (PP-SWR-121).

## 8. T5 Road estimation {#dd-t5}

Bộ lọc Kalman giữ pose đường, yaw bias, 34 node độ cong cách 4 m và hiệp phương sai. Mỗi tick dự báo theo ego-motion. Bước đo chỉ chạy trên frame camera mới.

1. Dự báo pose đường, độ cong và hiệp phương sai qua ego-motion. Khi đổi làn được xác nhận, dời tâm qua bề rộng đã lưu và kiểm hành lang chứa xe.
2. Với hai biên có đoạn chung, tính innovation và NIS theo phần dư Legendre. Khi khe mở, tích lũy bằng chứng theo thời gian trước khi chọn biên. Hai biên phù hợp cập nhật trung bình. Khi một biên loe, vạch còn lại phải qua cổng NIS đầy đủ. Mọi bước cập nhật bằng một vạch bắt đầu phía trước và trong đoạn prior còn bao phủ đều kiểm sai khác độ cong trên chính đoạn đo.
3. Khi chỉ còn vạch loe, giữ prior còn hạn trong phạm vi đã quan sát. Nếu độ cong ở node cuối nằm trong `k_jump` lần độ bất định của bộ lọc, đưa độ cong và đạo hàm node cuối về 0 để nối tiếp tuyến. Bộ đếm mất vạch vẫn tiến trên frame thiếu reference và xóa cờ loe sau `T_confirm`.
4. Khi còn biên ngoài đủ tin có offset, dựng reference suy ra. Khi prior hết hạn, chỉ cập nhật phép đo sau khi seed qua điều kiện khởi tạo lại. Seed cần hành lang chứa ego ở đầu tầm nhìn, cùng xác nhận của T2 rằng biên không mơ hồ và không có sự kiện tách hoặc nhập làn. Với đầu tầm nhìn xa hơn 10 m, lệch ngang của seed còn phải phù hợp với prior trong cổng bất định.

| Hằng mô hình | Giá trị | Vai trò |
|---|---|---|
| `PP_ROAD_HARD_GATE_FACTOR` | 16 | Bác phép đo khi NIS vượt bội số của cổng |
| `PP_FLARE_C2_MIN`, `PP_FLARE_C1_MIN` | 0,0015 và 0,015 | Phát hiện độ cong và độ dốc của vạch đang loe |
| `PP_FLARE_C2_HOLD`, `PP_FLARE_SIGMA_MIN` | 0,0005 và 0,00005 | Giữ bằng chứng vạch loe và đặt sàn nhiễu |
| `PP_PARALLEL_C1_MAX`, `PP_PARALLEL_C2_MAX` | 0,03 và 0,0015 | Kiểm hai biên song song trên đoạn đo |

## 9. T6 Lateral state {#dd-t6}

Planner tự tính, không dùng chung với khối Chức năng ADAS (PP-ADR-014). Input: lane model tại t0, v_y, r, v, VehicleConfig.

| Đại lượng | Công thức |
|---|---|
| d0 | −c0 của tâm làn (xe ở tâm làn thì d0 = 0) |
| Góc lệch so với làn | −atan(c1 của tâm làn) |
| v_lat so với tâm làn | v_y + r·x_f − v·y_c'(x_f), như ADAS Function Specification mục 5 |
| DLC, TLC hai phía, độ bất định | Như ADAS Function Specification mục 5 |

## 10. T7 Path generation {#dd-t7}

**Interface chung** cho mọi kỹ thuật: `generate(trạng thái đầu, reference line, d mục tiêu, corridor, giới hạn, v(t)) → d(t)` trên lưới 0,1 s, 0–3 s. Corridor là [biên phải + `vehicle_width`/2, biên trái − `vehicle_width`/2]; ELK siết biên phía nguy hiểm để bánh xe không qua vạch phía đó.

| Chức năng | d mục tiêu | Thời lượng |
|---|---|---|
| LCC giữ làn | Offset của T8 (0 khi không có xe lớn) | `T_hwa` |
| LCC đưa về giữa | 0 | `T_recenter`. Bắt đầu khi LCC ở REQUEST mà chu kỳ trước chưa lái, khi hết ghi đè, hoặc khi LKA và ELK cùng rời REQUEST; kết thúc khi lệch ngang ≤ `recenter_done` hoặc LCC rời REQUEST |
| LCC khi tài xế ghi đè, hoặc khi LKA hoặc ELK ở REQUEST | Lệch ngang hiện tại của xe: path song song với làn, không kéo xe về (PP-TS-017) | `T_recenter`. Hết điều kiện thì chuyển sang LCC đưa về giữa |
| LCC bám xe trước | 0 trên reference line ảo của T12 | `T_hwa` |
| LKA | Tâm làn của hành lang can thiệp, d = 0 | Pha chặn đà khởi đầu bằng `T_lka`, pha về tâm `T_return` |
| ELK | Như LKA; biên phía nguy hiểm siết như ở interface chung | Pha chặn đà khởi đầu bằng `T_elk`, pha về tâm `T_return` |

LKA và ELK dùng cùng thuật toán profile quintic ở cả hai bản; mỗi bản giữ mã riêng. Khi T9 chọn lần can thiệp mới, T7 dựng quintic từ trạng thái đo được (PP-SWR-080). T7 thử thời lượng trên lưới `intervention_T_step`, tới `intervention_T_max`, nếu path ban đầu chưa đạt.

- Xét giới hạn a_y, a_y thêm vào và jerk theo PP-SWR-110 đến 115. Ứng viên thoả giới hạn là ứng viên T10 bước 2 không cắt; ứng viên bị cắt chỉ dùng khi không còn ứng viên nào khác. Trong số đó, ưu tiên ứng viên giảm phần lốp trước lấn qua hành lang. TLC thu hẹp khoảng cách dự kiến còn lại đến biên khi xe đang trôi ra. T10 kiểm path sau khi trộn với path cũ.
- Xe đang trôi ra phía `side`: pha chặn đà là quintic từ trạng thái đo (d0, v0, a0) tới đỉnh d0 + 0,4·v0·T + 0,05·a0·T², kết thúc với vận tốc, gia tốc và jerk bằng 0; pha về tâm là quintic từ đỉnh về d = 0 trong `T_return`. Xe đã tự đi về phía tâm: chỉ một quintic về tâm trong `T_return` (PP-TS-026, PP-SWR-094). ELK vì xe ngược chiều hoặc đang vượt về tâm hai tốc độ (PP-TS-030): quintic nhanh trong `T_return_object` từ đỉnh tới `d_return_object` trước tâm, kết thúc với vận tốc 1,5·`d_return_object` / `T_return` hướng về tâm; rồi quintic chậm tới tâm trong `T_return`. Vận tốc, gia tốc liên tục ở điểm nối. Đoạn nhanh rời phía có xe sớm (PP-SWR-088), đoạn chậm không để xe vượt tâm (PP-SWR-094). Đoạn nhanh dựng bằng quintic đảo thời gian. Đỉnh đã gần tâm hơn `d_return_object` thì một quintic trong `T_return`. Ứng viên thời lượng áp cho pha chặn đà.
- ELK vì xe làn bên: đoạn về nhanh dài `T_return_object`, kéo dài thêm theo bước `intervention_T_step` (không quá `T_return`) tới khi jerk của nó nằm trong giới hạn ELK, để bước chọn ứng viên không đẩy đoạn này ra ngoài 3 s của path (PP-PR-084).
- LCC: curve preview không ép thêm độ cong khi xe lệch vào trong cua quá `recenter_done` và a_y cần tại xe không vượt aysmax (PP-PR-087).
- Giữ hệ số quintic và mốc bắt đầu trong suốt lần can thiệp. Mỗi chu kỳ lấy mẫu theo thời gian đã qua, trên hành lang can thiệp của T9 (bước 7), không trên reference line của chu kỳ đó: biên nhảy không được kéo path theo. Sau thời lượng quintic, mẫu ngang giữ đích và vận tốc ngang bằng 0 cho tới khi T9 kết thúc hoặc hủy.
- Với ELK mép đường, dựng reference line từ mép nguy hiểm và biên đối diện đủ tin. Khi biên đối diện mất, dùng lại bề rộng đã nhớ nếu mép còn MEASURED và vị trí khớp mép đã gắn với làn sau bù ego-motion. Vạch ngoài làn đo được ở cùng phía loại mép đó khỏi hành lang làn đang chạy (PP-SWR-047).

### 10.1 Quintic

T7 giải đa thức bậc 5 từ trạng thái Frenet đầu đến `(d_target, 0, 0)`. Thử từ `T_hwa` hoặc `T_recenter`, tăng 0,25 s tới `T_max` và giới hạn 32 lượt thử. T4 nối candidate với path trước. T10 kiểm lại path đã nối.

### 10.2 QP và warm start

- Biến tối ưu là jerk ngang trên 30 bước. Tích phân từ trạng thái đầu để có `d`, vận tốc và gia tốc ngang. Hàm mục tiêu phạt jerk ngang, jerk tổng, sai lệch mục tiêu, vận tốc, gia tốc, sai lệch cuối horizon và sai lệch với path trước. Trọng số continuity giảm bậc hai trong `qp_T_cont`. Thành phần comfort và corridor dùng phạt mềm.
- Cận gia tốc ngang dùng authority của tick nhân `qp_ay_margin` và cận góc bánh theo VehicleConfig. Chiếu cận tuyến tính hóa vào miền đạt được theo jerk. Tầng chấp nhận kiểm giới hạn vật lý trên candidate cuối, gồm tốc độ đánh lái.
- ADMM chạy `qp_iters` vòng. Tính Gram `AᵀRA` một lần mỗi lần giải. Khi số vòng không quá 60, xét thích nghi `rho` theo bước ⌈`qp_iters`/6⌉. Với ngân sách lớn hơn, xét ở các mốc 12, 30, 75 trong ngân sách và vòng cuối.
- Seed dịch dùng nghiệm đã công bố nếu nguồn, ID xe dẫn khi FOLLOW, tuổi path và độ tin làn còn hợp lệ. Khi đổi mục tiêu quá `qp_target_change`, xóa đối ngẫu và đặt lại `rho`. Chỉ thử seed MLP khi trần hiệu dụng là 2,6 m/s² và đặc trưng nằm trong `qp_ood_sigma`. Chấm seed trên cùng hàm mục tiêu và biên hiện hành. Build kiểm hash trọng số từ `training_provenance.json`.
- Kiểm continuity và corridor FOLLOW trước khi ghi nghiệm. Khi FOLLOW bị bác, thử COAST nếu còn hạn. Khi nhả giữ lái trong COAST, kiểm điểm đầu sau blend theo PP-SWR-040. Khi phải clip sau blend trên path được chấp nhận, bật cờ giới hạn ngang. COAST và path invalid đặt lại warm start.

## 11. T8 Offset {#dd-t8}

| Bước | Việc |
|---|---|
| 1 | Gán vật thể vào làn theo biên của reference line. Xe lớn: bề rộng ≥ 2,3 m (Software Requirements Specification mục 4) |
| 2 | Bắt đầu khi TTC tới lúc ngang hàng với xe lớn ≤ `ttc_offset_start`; kết thúc `t_offset_hold` sau khi đuôi xe lớn đã qua đầu xe mình |
| 3 | Khoảng hở tới xe lớn mỗi bên: từ thân xe (± `vehicle_width`/2 quanh tâm làn) tới mép gần nhất của xe lớn phía đó trong cửa sổ ngang hàng; nhiều xe thì lấy nhỏ nhất; giữ giá trị cuối trong `t_offset_hold` |
| 4 | s = (w − `vehicle_width`) / 2. o_lim = max(0, min(`offset_max`, s − `dlc_offset_min`)). Phần thiếu h = max(0, `gap_truck_min` − khoảng hở); h > 0 là xe lớn quá gần. Xe ở làn bên kia: vật thể không phải xe lớn, ngang hàng hoặc có TTC tới lúc ngang hàng ≤ `ttc_offset_start` |
| 5 | o theo bảng ở Software Architectural Design mục 6: một xe lớn có h > 0 và làn bên kia không có xe thì dời ± min(`offset_truck`, o_lim) ra xa; một xe lớn và bên kia có xe không phải xe lớn thì 0; hai xe lớn thì cân bằng (g_T − g_P) / 2. o dương là sang trái, cắt trong [−o_lim, o_lim]; đổi o tối đa `ref_rate` mỗi giây |
| 6 | ObjectList không hợp lệ: o về 0 với cùng tốc độ (PP-SWR-140) |

## 12. T9 Intervention selection {#dd-t9}

Chỉ LKA/ELK planner. Việc chọn giữa hai planner thuộc arbitrator của công ty, không có ở đây (PP-ASM-022). Mỗi chức năng LKA và ELK giữ riêng pha, mốc nhận REQUEST, side, lý do ELK, mốc bắt đầu giữ điều kiện kết thúc và cờ chặn REQUEST. InterventionStatus công bố `lka_phase` và `elk_phase` theo PP-ADR-015.

| Bước | Việc |
|---|---|
| 1 | Kiểm timeout FunctionRequests theo thời gian nhận. Khi quá 75 ms, vô hiệu path ở cả InterventionStatus và Trajectory (PP-SWR-145) |
| 2 | Khi state rời REQUEST, xóa pha và cờ chặn của chức năng đó. Khi vừa nhận ELK REQUEST, chặn yêu cầu nếu lốp trước đã qua vạch phía yêu cầu quá 0,3 m (PP-SWR-089) |
| 3 | Lần can thiệp đang ACTIVE: tính điều kiện kết thúc từ DLC hai phía, lệch tâm, v_lat, góc hướng chuyển động của tâm trục sau so với hành lang (góc thân xe cộng atan(v_y/v)) và trị tuyệt đối a_y thêm vào của path đang áp dụng tại t0, theo hành lang can thiệp (bước 7); ngưỡng `d_end`, `v_lat_end`, `heading_end`, `ay_add_end`. Đưa v_y về t0 bằng ngoại suy tuyến tính từ hai VehicleStateEstimate hợp lệ gần nhất. Đặt COMPLETED khi giữ liên tục `T_end_hold` + `T_end_margin`: điều kiện tính trên ước lượng nên giữ thêm để không báo trước trạng thái thật. Giữ pha tới khi state rời REQUEST (PP-SWR-032, 041, 090) |
| 4 | Chọn ELK > LKA trong các REQUEST đủ điều kiện. LKA, ELK cần biên đủ tin theo PP-SWR-047. Lần mới của LKA, ELK vạch cần vạch làn mình phía `side` đủ tin, không bị T2 loại, trên reference line không coast và không suy ra (PP-SWR-092). Lần mới cần v_y hợp lệ. Lần đang chạy tiếp tục lấy mẫu quintic nếu chỉ mất v_y (PP-SWR-046). Hủy khi không còn đủ điều kiện. Không có mốc cắt thời lượng |
| 5 | Khi hoàn tất hoặc hủy, chọn chức năng kế tiếp ngay trong cùng chu kỳ. Nếu không còn ứng viên, báo NONE và `Trajectory.header.valid = false` (PP-SWR-180). ELK mép đường vẫn xét hành lang theo biên trực tiếp ở tick nhận OFF. Trộn T4 theo PP-SWR-031, 036, 037 |
| 6 | Khi path không hợp lệ, báo NONE. Chặn các REQUEST can thiệp đang giữ cho tới khi rời REQUEST rồi yêu cầu lại (PP-SWR-043, 045) |
| 7 | Hành lang can thiệp: lúc lần can thiệp bắt đầu, chốt reference line (tâm, bề rộng, hai biên) làm hành lang; mỗi chu kỳ dời hành lang bằng ego-motion. Biên phía nguy hiểm mới lệch hành lang không quá `corridor_tol`: hành lang tiến về reference line chu kỳ đó với hằng số thời gian `corridor_tau`. Dịch vào phía xe quá `corridor_tol` và giữ liên tục `corridor_toward`: tiến nhanh gấp bốn. Dịch ra xa thì giữ hành lang cũ tới khi biên vẫn ở ngoài suốt `T_confirm`; khi đó, nếu biên đối diện cũng đổi thì hành lang tiến về reference line với `corridor_tau`, nếu không thì dịch tới biên mới với tốc độ `ref_rate`. Chu kỳ có biên đang chờ xác nhận không tính vào điều kiện kết thúc: bộ đếm `T_end_hold` đặt lại (PP-SWR-093, 094; PP-ADR-019). Với ELK mép đường, khi biên đối diện được đo và còn khớp hành lang, giữ bề rộng theo biên đối diện. Chỉ giảm bề rộng khi mép đi vào được xác nhận liên tục trong `corridor_toward`. Lane model báo đổi làn thì hủy can thiệp |

Kết quả khớp bảng intervention state ở Software Architectural Design mục 5.1; unit test kiểm từng ô của bảng đó.

## 13. T10 Feasibility và giới hạn {#dd-t10}

| Bước | Việc |
|---|---|
| 1 | Trên 31 điểm: a_y = v²·κ; a_y thêm vào = a_y − v²·κ_ref; jerk = đạo hàm a_y, trung bình 0,5 s; `front_wheel_angle` = atan(`wheelbase`·κ); tốc độ quay vô lăng = `steering_ratio` × tốc độ đổi góc bánh |
| 2 | Vượt giới hạn của chức năng đang lái hoặc của VehicleConfig: cắt κ về giới hạn rồi tích phân lại d(t); vẫn giữ a_y ≥ aysmax − `epsilon_ay` khi a_y cần vượt aysmax (PP-SWR-006) |
| 3 | `lateral_limit_reached`: bật khi a_y cần lớn nhất trong tầm nhìn > aysmax + `delta_ay`, tắt khi < aysmax − `delta_ay`; điều kiện phải đúng ở các chu kỳ liên tiếp trong `T_flag` / 2 |
| 4 | LateralLimits: κ_max là trị tuyệt đối lớn nhất của κ(s) trong tầm nhìn; `v_max` = √(giới hạn a_y của chức năng / κ_max); `distance` = s tại κ_max |

- Với LCC, bước 2 chạy hai lần: trên path ứng viên trước T4 bước 4, và trên path gửi sau đó. Tổ hợp lồi của hai path khả thi vẫn khả thi, nên lần sau chỉ gặp phần do tốc độ đổi; T10 không phá liên tục sau khi trộn (PP-TS-003).
- Bước 2 cắt cả độ cong của điểm 0, giữ vị trí. Jerk cắt theo từng bước 0,1 s, chặt hơn trung bình 0,5 s của requirement. Mỗi giới hạn chừa 10⁻⁶ tương đối để giá trị float32 gửi đi không vượt.
- Bước 3 và 4 chỉ chạy ở LCC planner (LccStatus, LateralLimits). LKA/ELK planner chỉ chạy bước 1 và 2, và ghi `lateral_limit_reached` của InterventionStatus khi bước 2 cắt path.
- Với LCC, giới hạn a_y ở bước 2 là aysmax + `ay_margin_hwa` (PP-SWR-001, PP-TS-020). Cờ ở bước 3 và `v_max` ở bước 4 vẫn tính theo aysmax.
- Bước 3 và 4 dùng độ cong lớn hơn giữa reference line của camera và của T5: cờ và `v_max` báo trước cho khối dọc, nên lấy phía an toàn. Path vẫn bám độ cong của T5.

T10 áp giới hạn vật lý tại từng điểm trên path cuối theo tốc độ của điểm đó. LCC dùng trợ giúp vào cua do T3 tính theo PP-SWR-006.

## 14. T11 Output {#dd-t11}

- Lấy mẫu t_k = 0,1·k, k = 0…30; s(t) tích phân v(t).
- Đổi (s, d) sang (x, y, yaw, κ) trong `base_link` theo công thức Frenet sang Cartesian của Werling (2010).
- `heading_rate` = v·κ; `lateral_velocity` = ḋ; `front_wheel_angle` theo T10; `rear_wheel_angle` = 0.
- `observed_horizon_s`: thời điểm path có x vượt `view_end` của reference line, nội suy tuyến tính giữa hai điểm; cả path nằm trong thì 3 s (PP-SWR-018).
- `header.stamp_us` = t0; `counter` tăng 1.
- Đặt `planner_id`. LCC planner gửi Trajectory, LccStatus, LateralLimits; LKA/ELK planner gửi Trajectory, InterventionStatus. Bên gọi đo thời gian tính của mỗi chu kỳ.

## 15. Calibration parameters cấp thuật toán {#dd-calibration}

Bổ sung cho Software Architectural Design mục 11; cùng cách quét (Software Qualification Test Specification, P1).

| Tham số | Đơn vị | Khởi đầu | Dải quét | Unit |
|---|---|---|---|---|
| `tau_mem` | s | 2,0 | 0,5–5,0 | T2 |
| `sigma_mem0` | m | 0,05 | 0,03–0,1 | T2, T5 |
| `q_mem` | m²/s | 0,001 | 0,0002–0,005 | T2 |
| `cont_margin` | — | 0,9 | 0,7–1,0 | T4 |
| `stitch_soft_min` | m | 0,02 | 0–0,05 | T4 |
| `q_kappa` | 1/m³ | 1·10⁻⁹ | 1·10⁻¹⁰–1·10⁻⁸ | T5 |
| `sigma_r` | rad/s | 0,002 | 0,001–0,005 | T5, lane history |
| `sigma_kappa_min` | 1/m | 1·10⁻⁴ | 5·10⁻⁵–5·10⁻⁴ | T2, curve preview, lane history |
| `T_hwa` | s | 3,0 | 2,0–4,0 | T7 |
| `T_max` | s | 5,0 | 4,0–8,0 | T7 |
| `intervention_T_step` | s | 0,25 | 0,1–0,5 | T7 (LKA/ELK) |
| `intervention_T_max` | s | 10,0 | 5,0–10,0 | T7 (LKA/ELK) |
| `recenter_done` | m | 0,1 | 0,05–0,2 | T7 |
| `trail_n` | điểm | 128 | 100–256 | T12 |
| `trail_spacing` | m | 0,5 | 0,25–1,0 | T12 |
| `trail_fit_max` | m | 0,4 | 0,3–0,6 | T12; RMS của phép khớp |
| `follow_dist_margin` | m | 0,5 | 0–2 | T12; dự phòng dưới 30 m của M5 |
| `exist_min` | — | 0,5 | 0,3–0,8 | T12; dưới ngưỡng này LeadTarget coi như không có xe trước |
| `corridor_tol` | m | 0,15 | 0,1–0,3 | T9 bước 7; lệch biên nguy hiểm tới ngưỡng này vẫn là cùng một biên |
| `corridor_tau` | s | 0,5 | 0,25–1,0 | T9 bước 7; lọc nhiễu lane model trong lúc can thiệp |
| `corridor_toward` | s | 0,15 | 0,1–0,3 | T9 bước 7; ba frame camera trước khi coi biên thật sự dịch vào |

Giới hạn của T12: `trail_n`·`trail_spacing` ≥ 50 m, bằng khoảng cách lớn nhất tới xe trước (V2), để vết phủ từ xe mình tới xe trước.

### 15.1 Calibration QP

| Tham số | Đơn vị | Giá trị build | Giới hạn |
|---|---|---|---|
| `qp_w_jerk` | — | 1,0 | > 0 |
| `qp_w_jerk_tot` | — | 0,65 | ≥ 0 |
| `qp_w_dev` | — | 20,0 | > 0 |
| `qp_w_vel` | — | 6,0 | ≥ 0 |
| `qp_w_acc` | — | 3,5 | ≥ 0 |
| `qp_T_ramp` | s | 0,5 | > 0 |
| `qp_w_term_d` | — | 22,0 | ≥ 0 |
| `qp_w_term_v` | — | 12,0 | ≥ 0 |
| `qp_w_term_a` | — | 5,0 | ≥ 0 |
| `qp_w_comfort` | — | 25,0 | ≥ 0 |
| `qp_w_corridor` | — | 500,0 | > 0 |
| `qp_w_cont` | — | 0,4 | ≥ 0 |
| `qp_T_cont` | s | 0,5 | > 0 |
| `qp_recenter_scale` | — | 0,35 | > 0, ≤ 1 |
| `qp_a_comfort` | m/s² | 0,43 | ≥ 0, ≤ 2,5 |
| `qp_ay_margin` | — | 1,0 | > 0, ≤ 1 |
| `qp_corridor_margin` | m | 0,2 | ≥ 0 |
| `qp_iters` | — | 50 | ≥ 1, ≤ 150 |
| `qp_rho0` | — | 2,0 | > 0 |
| `qp_recenter_comfort` | m/s² | 0,35 | ≥ 0, ≤ 2,5 |
| `qp_jerk_share` | — | 0,9 | > 0, ≤ 1 |
| `qp_target_change` | m | 0,05 | > 0 |
| `qp_target_room` | m | 0,05 | ≥ 0 |
| `qp_seed_violation_weight` | — | 1000,0 | > 0 |
| `qp_ood_sigma` | — | 5,0 | > 0 |

## Revision history {#revision-history}

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 0.3–1.11 | 2026-11-10–2026-11-13 | Baseline BL1 và triển khai C11; hoàn thiện bộ nhớ biên, stitching, generator, giới hạn path, can thiệp và ghi đè (PP-ADR-013, 014; PP-TS-003, 014, 016, 017). |
| 1.12–1.25 | 2026-11-14–2026-11-17 | Sửa kiểm input, lane model và tính liên tục; điều chỉnh reset, stitching và bắt đầu can thiệp theo nghiên cứu và problem report (PP-TS-001, 003, 019, 021, 022; PP-PR-035, 041, 048, 052, 055–057, 062). |
| 1.26–1.36 | 2026-11-18–2026-11-26 | Tách hai planner; bổ sung bám xe, hành lang và path hai pha; hoàn thiện interface unit, generator và calibration (PP-ADR-016–021; PP-TS-020, 026, 030–033; PP-PR-070–074, 084, 087). |
| 1.37 | 2026-11-26 | T12 bước 6 và mục 15: `follow_dist_margin` (PP-PR-091) |
| 1.38 | 2026-11-28 | T2 dựng tâm suy ra từ cặp mép đường đủ điều kiện (PP-PR-100) |
| 1.39 | 2026-11-30 | T2 dùng tiếp tuyến khi một vạch xa có ngoại suy không ổn định. T12 giới hạn tầm quan sát theo camera và xe dẫn (PP-PR-113, 114) |
| 1.40 | 2026-12-01 | T5 ước lượng chung vị trí, hướng, bias yaw rate và độ cong của tâm làn (PP-ADR-022) |
| 1.41 | 2026-12-03 | Đặc tả T1–T12, ước lượng đường, Quintic và QP với MLP warm start. |
| 1.42 | 2026-12-03 | Mục 3.1 và T7: module theo từng bản, Quintic và QP là hai planner tách biệt (PP-ADR-023) |
| 1.43 | 2026-12-03 | T5 áp điều kiện khởi tạo lại trước khi cập nhật phép đo sau khi prior hết hạn (PP-PR-135). |
| 1.44 | 2026-12-04 | T1 xử lý LCC khi đứng yên và thu hồi LeadTarget. T3 chặn tốc độ dự trữ theo mức tăng trong một chu kỳ. T9 dùng biên đối diện để ổn định hành lang ELK mép đường (PP-PR-104, 108, 138, 140). |
| 1.45 | 2026-12-04 | T1 xác định trạng thái đứng yên theo Direction (PP-PR-138). T3 và T10 dùng profile dọc hiện hành để tính trợ giúp và giới hạn độ cong (PP-PR-140). |
