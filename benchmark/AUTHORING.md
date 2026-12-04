# Viết kịch bản, lỗi và ca ghép

Hướng dẫn cho người hoặc agent thêm ca vào benchmark. Định nghĩa ca nằm ở [Software Qualification Test Specification](../docs/vi/path-planner-software-qualification-test-specification.md) mục 5, 6. Quy tắc bên chấm và bên bị chấm ở `CLAUDE.md`, mục "Planner và đánh giá phát triển độc lập".

## Nguyên tắc

- Benchmark là bên chấm. Không chọn đường, mức lỗi hay ngưỡng để planner dễ qua. Không sửa ca sau khi đã thấy kết quả.
- Kết quả mong đợi (`pp:expected_outcome`: `drive`, `drive_limited`, `refuse`) suy từ Software Requirements Specification và ADAS Function Specification, không suy từ cách planner đang làm.
- Mỗi ca chỉ ghi điều quan sát được ở output. Không đọc biến nội bộ của planner.
- Mã kịch bản, lỗi, ca ghép cố định: không đánh số lại, không dùng lại.
- Thiếu cơ chế trong `sim/` hoặc `eval/` thì báo lại, không tự thêm. Danh sách cơ chế đã có ở bảng cuối file.

## Các bước

1. Đọc dòng của mã trong Software Qualification Test Specification mục 5 hoặc 6 và các requirement ở cột Kiểm chứng của Software Requirements Specification.
2. Tạo file trong đúng thư mục của mã (bảng Phân chia file). Kịch bản mới cần ba file: `<mã>.xosc` (tham số danh định), `<mã>.anchors.xosc` (một bộ cụ thể cho mỗi biến thể a, b, c...), `<mã>.ranges.xosc` (dải để lấy mẫu). Chép cấu trúc từ một mã gần giống, ví dụ S4 cho ca trôi làn, S3 cho ca có xe khác, F20 cho lỗi ngoài lane model.
3. Đường mới: `roads/<mã><biến thể>.xodr`, OpenDRIVE 1.8.1.
4. Kiểm nhanh:

```bash
python3 -m eval.check_case S11
python3 -m eval.check_case S11 --run
python3 -m eval.check_case F05 --host S4 a --at lka_active+0.2 --run
```

`check_case` kiểm XSD, nạp từng biến thể, nhãn L0–L5 và kết quả mong đợi, truy vết trong Software Requirements Specification. `--run` chạy một lần mỗi biến thể, seed 1. Ca trượt vì planner là kết quả, không phải lỗi của ca. Ca trượt vì `check_case` báo vấn đề thì sửa ca.

`scenario_id` của mọi biến thể phải là mã của file (`check_case` kiểm). Không đặt mã của kịch bản mẫu.

5. Báo lại trong báo cáo cuối: file đã tạo, kết quả `check_case`, các dòng cần thêm ở file dùng chung (bảng dưới). Không tự sửa file dùng chung.

## Phân chia file

| File | Ai sửa |
|---|---|
| `scenarios/<mã>.*`, `faults/<mã>.*`, `roads/<mã>*.xodr`, `combinations/<mã>.yaml` của mã được giao | Agent được giao mã đó |
| `suites/*.json`, `suites/*.yaml`, `README.md`, `AUTHORING.md` | Người tích hợp. Agent ghi đề xuất trong báo cáo |
| `docs/vi/*` (Software Qualification Test Specification mục 5, 6; cột Kiểm chứng của Software Requirements Specification) | Người tích hợp, sau khi chủ dự án duyệt |
| `sim/`, `eval/`, `planner/`, `interfaces/`, `tests/` | Không sửa khi làm ca. Thiếu cơ chế thì báo |

## Làm song song

- Mỗi agent làm trong một git worktree riêng, nhánh riêng, tách từ cùng commit. Hai agent không bao giờ được giao cùng một mã.
- Agent không commit lên nhánh chính và không chạy suite (smoke, regression, full). Chỉ chạy `check_case`.
- Máy 8 GB: `check_case --run` chạy lần lượt từng biến thể; không chạy nhiều tiến trình.

## Cơ chế đã có

| Cần | Cách khai báo | Dùng cho |
|---|---|---|
| Lỗi bắt đầu theo pha của planner | JSON lỗi thêm `"trigger": "lka_active"`, `"elk_active"` hoặc `"intervention_active"`; `start_s` tính từ chu kỳ đầu PathStatus báo pha ACTIVE. Runner: `--at lka_active+0.2` | Mục 6, ba thời điểm bơm |
| Ghép nhiều lỗi | `combinations/G<nn>.yaml`: `hosts`, `faults`, `sim`. Runner: `--fault` lặp lại | Mục 6.2 |
| Ma sát, trễ EPS thật, nhiễu perception, trễ camera | Thuộc tính `pp:road_mu`, `pp:eps_delay_s`, `pp:perception_noise_scale`, `pp:camera_latency_ms` | S12, S13, G01 |
| Tốc độ xe khác đổi theo thời gian | `CustomCommandAction type="pp:traffic_speed:v1"`: `{"entity": "Car1", "profile": [[0, 8.3], [10, 0], ...]}` | S11 |
| ACC bám xe trước | `pp:acc` `on`; FOLLOW theo mục 4.7 | S11, S14 |
| ACC bám xe trước giảm tốc về 0 rồi chạy lại | `pp:acc` `on`; xe trước đã chạy cùng chiều vẫn được theo dõi khi dừng | S11 a–c, [PP-PR-134](../research/problems/PP-PR-134-acc-loses-stopped-lead.md) |
| Tài xế trôi nhiều lần, bẻ rồi trả | `pp:departure:v1` thêm `"repeats": [[t_start, 1 hoặc -1], ...]` | S16, S8c |
| Xe đổi làn | Camera tự đánh chỉ số lại vạch và bật `lane_change` khi trục sau qua nửa làn; evaluator chấm theo làn mới. Lỗi `lane_change_late` cho cờ trễ một frame | S17, S8b |
| Chuỗi FunctionRequests định sẵn | `CustomCommandAction type="pp:requests:v1"`: `{"events": [{"at_s": 3.0, "requests": [["REQUEST", "NONE", "NONE"], ["REQUEST", "LEFT", "NONE"], ["OFF", "NONE", "NONE"]], "driver_override": false}]}`; thứ tự HWA, LKA, ELK; tên enum theo Interface Control Document 5.6; chỉ ở chế độ scripted | S9, S16 |
| FunctionRequests theo pha của planner | Thêm `"trigger": "lka_completed"` (hoặc `*_active`, `*_completed`) vào một event của `pp:requests:v1`; `at_s` tính từ lần đầu pha đó xuất hiện | S16 a, b, e |
| Đánh lái lặp theo pha | `pp:departure:v1` thêm `"repeat_trigger": "lka_completed"`: lần lặp thứ k bắt đầu sau lần thứ k của pha; hệ số trong `repeats` nhân cả độ cong và mô-men | S16 c, d, S8c d |
| Tài xế giữ mô-men ghi đè | `pp:departure:v1` thêm `"torque_windows": [[t0, t1], ...]`; ≥ 3,0 Nm (`torque_override`) thì EPS theo tài xế | S17, S9 c |
| Bật, tắt theo biến thể | Lệnh: `"enabled": $tham_số` trong JSON. Xe khác: `<Property name="pp:present" value="$tham_số" />` trong Vehicle | S10, S14 b–d, S17 e |
| Ca khối ADAS không được can thiệp | `pp:expect_intervention` = `none`; REQUEST nào cũng làm ca không chấm planner | S8b a–c, S8c a–c, S10 |
| Profile cố định theo biến thể | Thêm mã vào `own_profile` của `suites/scope.yaml` (người tích hợp) | S19 |
| Biến thể là anchor khác dưới điều kiện khác | Khai biến thể và anchor trong `hosts` của `suites/scope.yaml` (người tích hợp); ca nhận cả phạm vi của anchor đó (Software Qualification Test Specification 8.1) | S12, S13, S14 a, c |
| Bề rộng làn đổi dọc đường, tách nhánh, thêm làn | Đa thức `width` của lane trong OpenDRIVE (xem S6b) | S6b |
| Làn kết thúc | Thu bề rộng về 0 tại ranh giới hai `laneSection`. Các biên của làn còn lại liên tục qua ranh giới | S26, S42 |
| Một vạch làn mình tách theo lối ra, làn rẽ | Ở đoạn vát biên làn mình `roadMark` `none`, làn bên rộng dần từ 0 và có sơn ở mép ngoài. Camera báo vạch sơn gần làn mình nhất theo hình học, nên mép đường nối liền sang mép lối ra; vạch ngăn làn bắt đầu sau đó là vạch khác (Simulation Handbook mục 9.6) | S46 |
| Làn mình mở rộng hai bên | Làn ego là -2, dải đệm -1 hẹp dần đúng nửa phần mở rộng, `laneOffset` hằng; dải đệm về 0 thì vạch mép trái nối tiếp | S47 |
| Rào chắn, mép đường, nhiều làn | OpenDRIVE `objects`, `lanes` (xem S6 d) | S6, S15 |
| Xe khác đổi làn, cắt vào | `CustomCommandAction type="pp:traffic_lateral:v1"`: `{"entity": "Car1", "start_s": 4.0, "duration_s": 3.0, "target_offset_m": 0.0}` | S3b, S8b, S11 d |
| Loại xe khác (LeadTarget) | `vehicleCategory` của xe: `car`, `van` là CAR; `truck`, `semitrailer`, `bus` là TRUCK; `motorbike`, `bicycle` là MOTORCYCLE. Dùng `$tham_số` khi neo đổi loại | S22, S23 |
| Xe trước là mục tiêu ACC | `pp:acc` `on` và xe nằm trong hành lang của ACC (mục 4.7); perception gửi LeadTarget cho xe ACC chọn. `acc` `off` thì không có LeadTarget | S22, S23 |
| Mất mọi biên làn trong một đoạn | Lệnh `pp:lane_fault:v1` `lose_line` với `lines` `[0,1,2,3]`, `edges` `[0,1]`, `start_s`, `duration_s` ngay trong kịch bản | S22, S23 |
| Lỗi chọn phía đang trôi | `pp:lane_fault:v1` thêm `"side": "drift"`: lúc chạy, `lines` và `edges` đổi thành biên phía tài xế trôi tới, `value` là khoảng cách ra xa xe. `"ramp_s"` cho giá trị tăng dần (`c0_jump`) | F24 |
| Lỗi trên LeadTarget | `pp:channel_fault:v1` kênh `lead_target`: `drop`, `stop`, `lead_id` (cộng `value` vào `id`), `lead_class` (`value` là LeadClass), `lead_noise` (nhiễu vị trí, heading nhân `value`) | F25 |
| Nhiều xe trong ca trôi có xe mục tiêu | `pp:departure:v1` đồng bộ xe đầu tiên của kịch bản; xe còn lại đứng ở vị trí khai báo | S21 e |
| Lỗi chạy trên host riêng | `fault_host_overrides` trong file bộ chạy: `{"F25": [["S22", "a"]]}` | F25 |
| Camera nhận nhầm vạch ngoài, loại vạch sai | `pp:lane_fault:v1` `adopt_outer` (`lines` 1 hoặc 2), `line_type` (`value` là LineType) | S29 |
| Sai số hệ số vạch tương quan, phương sai theo phép fit | `pp:lane_fault:v1` `fit_noise` với `lines`, `value` là hệ số nhân nhiễu điểm (> 0), không dùng cho mép đường | S45 |
| Lỗi chập chờn theo chu kỳ | `pp:lane_fault:v1` thêm `"period_s"`, `"duty"` | S29, F26, F27 |
| Nhiễu hoặc lỗi chỉ trên mép đường | `"lines": []`, `"edges": [..]`; `noise` nhiễu cả mép khi có `edges` | F26 |
| Xe khác chuyển ngang nhiều lần | Nhiều lệnh `pp:traffic_lateral:v1` cùng `entity`, theo thứ tự thời gian, không chồng nhau | S38, S39 |
| ACC có tốc độ đặt khác tốc độ ban đầu | `<Property name="pp:acc_set_mps" ...>` | S30, S35 |
| Điểm va chạm, khoảng cách xe mục tiêu | `pp:departure:v1` thêm `target_offset_m`, `impact_pct`, `impact_ref` | S31–S33, S36 |
| Chỉ chạy neo ở một bộ | `anchor_only` trong file bộ chạy (người tích hợp) | S29–S45 ở regression |
| Đường có giao lộ (nhiều nhánh, đường nối, vạch qua đường, vạch dừng, dải phân cách) | OpenDRIVE 1.8 có `<junction>`, sinh bằng `sim/world/junction_gen.py`; lộ trình ego là ba đường (nhánh đến, đường nối thẳng, nhánh đi) trong `AssignRouteAction` | S44 |
| Camera có phát hiện thô và liên kết cho giao lộ | `CustomCommandAction type="pp:junction_camera:v1"`: `level` (`clean` hoặc `nominal`), `perp_detect_mult`, `perp_noise_mult`, `p_crosswalk_false`, `p_stop_false`, `p_curb_return_false`, `bend_side`, `nose_conf_scale`... (Simulation Handbook, mục camera giao lộ) | S44 |
| Vạch làn ego cong dần khi tới gần giao lộ (hình T-3 đến T+0 của mentor) | Cùng lệnh: `sweep` (`straight`, `left`, `right`), `sweep_step_m`, `sweep_stop_gap_m`, `sweep_conf`, `sweep_after` (`keep`, `lost`), `sweep_flicker_s` | S44 t–x |
| Xe khác đi theo lộ trình, người đi bộ và xe đạp theo quỹ đạo, đèn tín hiệu | `AssignRouteAction` (ba waypoint), `FollowTrajectoryAction` (`WorldPosition`), `TrafficSignalController` với các `Phase`; đèn chỉ để log, planner và ACC không nhận | S44 |
| Ca có xe dẫn: ACC không đọc LateralLimits và tầm nhìn | `pp:acc` `ignore_limits`: thời gian của cảnh không phụ thuộc planner | S41 f; S44 i, j, k, o (chỉ để chạy lại) |
| Ca vòng hở trong bộ chạy | `open_loop` trong file bộ chạy: `anchors`, `faulted` (người tích hợp) | Software Qualification Test Specification 6.2 |

Chưa có:

| Thiếu | Ảnh hưởng |
|---|---|
| Mô hình độ cao mặt đường | S1b d chỉ mô phỏng tầm nhìn (đã ghi trong mục 5) |
| ACC nhận xe đứng yên ngay từ đầu | S44 l (xe dẫn đã đứng ở đèn đỏ) cần cho xe dẫn chạy cùng chiều trước khi dừng nếu muốn ACC theo dõi lúc chờ |
