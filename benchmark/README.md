# ASAM benchmark

Nguồn kịch bản là OpenSCENARIO XML 1.3.1; đường là OpenDRIVE 1.8.1. Các giá trị cũ được giữ nguyên trong các neo có mã cố định. `eval/` đọc file và tạo `sim.scenario.Scenario`; simulator và planner không đọc benchmark.

| File | Vai trò |
|---|---|
| `scenarios/<ID>.xosc` | Kịch bản logic, khai báo tham số và giá trị danh định |
| `scenarios/<ID>.anchors.xosc` | `ParameterValueDistribution` với các bộ giá trị neo đi cùng nhau; `variant` giữ mã a, b… |
| `scenarios/<ID>.ranges.xosc` | `ParameterValueDistribution`, dùng `DistributionRange` hoặc `DistributionSet` |
| `scenarios/<ID>.protocol.xosc` | Các bộ giá trị tường minh theo Euro NCAP LSS và EU 2021/646 |
| `roads/<ID><variant>.xodr` | Hình học đường dùng chung giữa các neo khi phù hợp. Đường tham chiếu đi qua tâm làn ego ở đầu đường |
| `faults/<ID>*.xosc` | Cùng cấu trúc; mỗi ca lỗi chạy trên đường và thời lượng của từng neo trong `fault_hosts` của bộ chạy (S1a, S1c) |
| `suites/{smoke,regression,full}.json` | Cách chọn, profile, seed chạy và seed lấy mẫu |
| `schema/` | XSD nguyên bản tải từ ASAM; URL và SHA-256 trong `sources.json` |

XSD dùng bản `local_schema` của gói OpenDRIVE, giữ nguyên các include tương đối. OpenDRIVE có cấu trúc XSD 1.1; kiểm tra bằng `xmlschema.XMLSchema11`, không sửa XSD để dùng bộ kiểm XSD 1.0. Bản quyền và điều khoản ASAM giữ trong file nguồn; xem [ASAM license](https://www.asam.net/license.html).

## Generate and run

Tại thư mục gốc repository, dùng Python có các gói trong `requirements.txt`:

```bash
python3 -m pip install -r requirements.txt
python3 -m eval.validate benchmark
python3 -m eval.generate smoke --plan-only
python3 -m eval.generate smoke
python3 -m eval.suite build/concrete/smoke/manifest.json --jobs 4
python3 -m eval.runner S1 a --seed 1
python3 -m eval.runner S1 a --fault F02 c
python3 -m eval.runner S5 a --seed 1
python3 -m eval.runner S5 a --seed 1 --adas-mode A
python3 -m eval.runner build/concrete/smoke/cases/<case-id>.xosc --seed 1
python3 -m eval.runner S1 a --seed 1 --planner <thư-viện>.so
python3 -m eval.runner S4 a --fault F20 b --at lka_active+0.2
python3 -m eval.runner S1 c --fault F01 c --fault F04 a
python3 -m eval.check_case S11 --run
python3 -m eval.techniques build/suites/reg-quintic build/suites/reg-qp --name quintic --name qp
python3 -m eval.fetch_schemas
```

### Chạy cả bộ full và dashboard

```bash
python3 -m eval.run_full --jobs 4
python3 -m eval.run_full --planner <thư-viện>.so --jobs 4
python3 -m eval.run_full --suite smoke --max-runs 6
python3 -m eval.report_html <thư-mục-suite> [--generation <manifest>] [--conformance <file>]
python3 -m eval.report_html <thư-mục-suite> --lang en
```

`eval.run_full` sinh ca, chạy B0 rồi mọi lần chạy (`eval.suite --continue-after-b0`), và lập dashboard. B0 trượt hay một bộ B1–B8 trượt đều không dừng lần chạy. Mọi thứ nằm trong `build/benchmark/<thời-gian>-<suite>-<commit>/`: `concrete/` (ca), `suite/` (kết quả như `eval.suite`), `run.log` (đầu ra từng bước, có giờ), `report.html`. Dashboard là các slide 16:9, chỉ để xem và in PDF: tổng quan các bộ, B0, rồi một slide cho mỗi bộ B1–B8 (kết luận, số ca, biểu đồ chính, requirement trượt, ca tệ nhất). Bộ chạy dừng giữa chừng vẫn lập được dashboard, có ghi số lần chạy đã có. Full hiện có 7.420 lượt. Thời gian thực phụ thuộc số tiến trình, phần cứng và mức ghi MCAP. MCAP mặc định chỉ ghi lần chạy có trượt; `--mcap all` cho full tốn khoảng 15 GB.

Lệnh `--lang en` tạo `report-en.html` và `report-en-details.html` từ dữ liệu đã chạy. Hai trang dùng cùng ID ca, requirement và bằng chứng với bản tiếng Việt.

Viết ca mới: [AUTHORING.md](AUTHORING.md). `--at` bơm mọi lỗi của lần chạy sau một sự kiện ở output của planner (`lka_active`, `elk_active`, `intervention_active`, `lcc_follow`); `--fault` lặp lại để ghép lỗi. Mỗi lần chạy của `eval.runner` ghi thêm hình theo thời gian (`.png`); `eval.suite` vẽ hình cho lần chạy có trượt (`figures/runs/`) và thêm vào `report.md` các mục Flexibility, Thời gian tính, DTLE theo v_lat (Software Qualification Test Specification 10); `eval.matrix` thêm đồ thị quét. Suite khai báo thêm `event_hosts`, `event_faults`, `event_offsets_s` (lỗi trên ca LKA, ELK theo thời điểm của mục 6) và `combinations` (ca ghép `combinations/G*.yaml`, mục 6.2). Bộ regression và full giảm lặp bằng `sampling_profiles: factor` (profile là một tham số của biên, ghép đôi, Latin hypercube), `scenario_profiles`, `full_profile_scenarios`, `protocol_profiles`, `fault_profiles` (neo của lỗi), `sample_noise_seeds`, `lhs_per_factor`, `event_profiles: rotate`, `event_noise_seeds` (Software Qualification Test Specification 5.2). Phạm vi chấm của mỗi lần chạy ở `suites/scope.yaml`. XSD của ASAM thuộc điều khoản license của ASAM: `eval.fetch_schemas` tải bản chính thức và kiểm SHA-256 theo `schema/sources.json`.

Planner được chấm là thư viện C bất kỳ build theo `interfaces/c/pp_planner.h` (Software Qualification Test Specification mục 11). `eval.runner`, `eval.suite`, `eval.matrix` nhận `--planner <vị trí>`; không có thì dùng `PP_PLANNER_LIB`, rồi `build/planner`. `<file>` là thư mục có `libpp_lcc` và `libpp_lkaelk`, hoặc một thư viện xuất cả hai họ hàm. Thư viện thiếu `pp_lcc_state_size`, `pp_lcc_init`, `pp_lcc_step` hoặc bản `pp_lkaelk_` của chúng bị từ chối trước khi chạy. Chạy B0 conformance trước mọi bộ khác: `python3 -m eval.conformance --planner <thư-viện>.so` (C1, C2, C3; kết quả ở `build/conformance/`; trượt C1 hoặc C2 thì thoát với mã 1). `eval.suite` chạy B0 trước, bị chặn thì dừng (trừ khi có `--continue-after-b0`); `eval.matrix` chạy B0 rồi vẫn chạy tiếp (ma trận phát triển). Mỗi lượt chạy trong một tiến trình riêng: planner crash hoặc treo là lỗi thực thi của lượt đó. Kết luận theo Software Qualification Test Specification 8.4 nằm ở đầu `report.md` (suite) hoặc `summary.md` (matrix), kèm mọi trượt theo mức; `conclusion.json` giữ cùng nội dung. Log MCAP (xem bằng Foxglove) ở `mcap/` cho lượt có trượt trong phạm vi; `eval.suite --mcap all` ghi mọi lượt; `eval.runner` luôn ghi. So sánh giữa các planner (Software Qualification Test Specification 9.2): chạy cùng manifest cho từng thư viện (`eval.suite <manifest> --planner <lib> --out build/suites/<tên>`), rồi `python3 -m eval.compare build/suites/<A> build/suites/<B> [--name A --name B]`; kết quả ở `build/compare/`. Mỗi kịch bản và lỗi khai báo `expected_outcome` (`drive`, `drive_limited`, `refuse`; Software Qualification Test Specification 5.3); lỗi ghép với ca chủ giữ giá trị nghiêm hơn. Độ khó L0–L5 do `eval/labels.py` suy từ giá trị của ca. Bộ B1–B8 là bộ lọc theo nhãn trong `suites/aspects.yaml`: `eval.suite <manifest> --aspect B3` chỉ chạy ca của bộ đó; báo cáo có bảng theo bộ. Với `--record`, thư viện từ nguồn ngoài repository được định danh bằng SHA-256 và `pp_version`; thư viện build từ repository này vẫn phải từ đúng commit.

Thay `smoke` bằng `regression` hoặc `full` để sinh hai bộ còn lại. `--plan-only` chỉ đếm, không chạy simulator. `eval.generate` kiểm XSD và nạp thử từng cặp `.xosc`–`.xodr` trước khi viết manifest. Mỗi thư mục đầu ra phải mới; dùng `--out` để giữ riêng các lần sinh/chạy. Các cặp cụ thể chỉ tham chiếu file đường cùng thư mục, không cần cây benchmark gốc.

| Bộ | Cách chọn | Profile | Seed | Lượt chạy hiện tại |
|---|---|---|---|---|
| Smoke | Mọi neo đã hỗ trợ trừ S19, S8 late và F04 trên ca LKA/ELK. Lỗi theo pha chọn F24a trên S20a, F24b trên S20d và F25b trên S22a | VP-0 | 1 | 333 (1,70 giờ mô phỏng) |
| Regression | Neo, biên kịch bản (trừ S29–S45), lưới chuẩn | Neo S1–S7, S13, G01: VP-0…VP-5. Neo kịch bản khác, lưới chuẩn, neo lỗi: VP-0, VP-1, VP-5. Điểm lấy mẫu, ca theo pha: một profile mỗi ca | 1. Ô có nhiễu: 1, 2 | 1.908 (9,79 giờ mô phỏng) |
| Full | Neo, biên, pairwise, Latin hypercube, lưới chuẩn | Neo kịch bản, lưới chuẩn, G01: VP-0…VP-5. Neo lỗi: VP-0, VP-1, VP-5. Điểm lấy mẫu, ca theo pha: một profile mỗi ca | 1. Neo có nhiễu: 1…10; điểm lấy mẫu, ca theo pha có nhiễu: 1, 2 | 8.362 (47,01 giờ mô phỏng) |

Ca lỗi chạy trên hai đường chủ S1a (cua nhẹ) và S1c (cua chạm aysmax) ở smoke và full, và chỉ trên S1c ở regression (trừ F25 trên S22a); lỗi của `event_faults` chạy thêm trên S4a, S5a lúc pha ACTIVE và 0,2 s sau. Regression và full chạy thêm F24b/d trên S20d/e sau ACTIVE 0,2 s, với các ca S20d/e không lỗi cùng profile và seed làm đối chứng. F25b trên S22b ngắt LeadTarget 1,65 s sau khi LCC vào FOLLOW để kiểm giới hạn cộng dồn 30 m. Báo cáo ghi lượt chưa chấm khi không quan sát được lỗi ở đầu vào planner. Mã ca lỗi ghi đường chủ, ví dụ `F06-e-S1c-VP-0-<hash>`.

Full có thêm S25 cho hành lang ô tô và xe máy, S26 cho làn bên kết thúc, S27 cho đổi xe dẫn khi mất vạch và S28 cho can thiệp qua điểm đổi chiều cong. Bốn họ có 16 neo trên sáu profile.

Cả ba bộ có thêm S29–S41: làn hỗn hợp (S29), biên điều kiện bám xe (S30, S39), Euro NCAP Lane Departure Collisions v1.2 (S31–S34), xe trước phanh, cắt vào, cắt ra theo R171 (S35), đường Việt Nam (S36–S38, S40, S41). F26 (mép đường không ổn định) chỉ bơm theo pha ELK; F27 (vạch tạm chồng vạch cũ) và F28 (tầm nhìn kém) chạy trên S1a, S1c ở full và trên S1c ở regression. Regression chỉ chạy neo của S29–S45 và của toàn bộ họ lỗi F01–F28 (`anchor_only`); lưới `Euro NCAP LDC` của S31–S34 (152 hàng) chạy ở full. `fault_event_groups` thêm F01, F02, F04, F06, F20 lúc ELK trên S6a, S7b, S8b, S21a. `open_loop` chạy thêm vòng hở cho 8 neo sạch ở regression và full, cộng các cặp lỗi của `faulted` ở full.

S42 chạy trong cả ba bộ. Ego xuất phát giữa làn ngoài cùng bên trái, làn này thu về 0 và ba làn bên phải giữ nguyên. Các neo a–c có làn đích trống. Các neo d–f thử làn bị chặn, xe sau áp sát và xe chen. ACC và nguồn bản đồ SIL được bật trong các neo. Full lấy mẫu thêm tốc độ. Chạy riêng ca danh định bằng `python3 -m eval.runner S42 a --seed 1`.

S41 gồm cua chữ S với góc mỗi nhánh khoảng 50°, 64°, 75° và 90°. S43 gồm cua tay áo 150°, 165° và 180°, có cả hai hướng ở 180°. Ca danh định chạy bằng `python3 -m eval.runner S43 a --seed 1`. Các mã S41c/d/e trong `S41.retired.anchors.xosc` phục vụ chạy lại kết quả cũ. Danh sách benchmark và Workbench dùng các neo đang hoạt động.

S44 là ego đi thẳng qua ngã tư có đèn tín hiệu, 8 neo: b, f, g và t đến x. Ca t–x dùng hình vạch cong dần T-3 đến T+0 số hóa từ ảnh của mentor. Các mã a, c, d, e, h, i–k, m–s trong `S44.retired.anchors.xosc` phục vụ chạy lại kết quả cũ; mã l để trống. Đường và kịch bản do `python3 -m eval.s44` sinh từ bảng biến thể; `python3 -m eval.s44 --check` so với file đang có. Đầu vào mỗi biến thể kiểm không cần planner bằng `python3 -m eval.s44_probe S44 <biến thể>`. Camera giao lộ có nhiễu nên chạy theo seed của ca có nhiễu: smoke 8 lượt, regression 48 lượt (chỉ neo, ba profile, hai seed), full 540 lượt (480 lượt neo và 60 lượt lưới tốc độ 20 đến 60 km/h trên cấu hình của ca v). Ca danh định chạy bằng `python3 -m eval.runner S44 b --seed 1`.

S45 là camera không thấy phần gần xe. Cả bốn vạch được fit lại từ các điểm có nhiễu pixel, nên sai số các hệ số tương quan và phương sai khớp với phép fit (`fit_noise`). Biến thể b là đối chứng của a, chỉ khác là camera thấy từ 0 m. Smoke chạy 5 lượt, regression 30 lượt (chỉ neo) và full 402 lượt. Full lấy mẫu thêm điểm đầu tầm nhìn, hệ số nhiễu và phía xuất phát. Ca danh định chạy bằng `python3 -m eval.runner S45 a --seed 1`.

S9a có lượt chạy chung và hai lượt độc lập cho PP-SWR-181. Để chạy lại một lượt độc lập, dùng `eval.runner` với `--planner-only lcc` hoặc `--planner-only lkaelk`.

S14 luôn có cả ACC đọc và bỏ qua LateralLimits. `eval.suite` chạy `--jobs` tiến trình (mặc định 1), mỗi tiến trình chỉ giữ log của một lượt trong RAM; kết quả ghi vào `results.jsonl` theo đúng thứ tự của manifest. Máy 8 GB: tối đa 4; lượt dài nhất khoảng 420 MB. Mỗi lượt tạo từ forkserver đã nạp sẵn simulator và bên chấm (`eval/isolation.py`); `PP_START_METHOD=spawn` dùng interpreter mới cho mỗi lượt. Kết quả tất định không đổi; thời gian tính đo được tăng theo số tiến trình, nên chỉ so giữa các lần chạy cùng `jobs` (Software Qualification Test Specification 8.2). Một lượt lỗi thực thi được ghi rõ, không làm mất các lượt khác. `summary.json` tách trượt trong phạm vi, trượt ngoài phạm vi và lỗi thực thi. Phạm vi chấm dùng P1 như M1 hiện có. `--max-runs N` dành cho kiểm tích hợp một phần, báo `partial`; không được dùng với `--record`.

`--record` vẫn yêu cầu cây làm việc sạch, thư viện planner từ đúng commit và đầu vào benchmark chưa đổi từ lúc sinh. SHA-256 bao gồm kịch bản, đường, dải tham số, bộ chạy và XSD. Khi chạy, hash từng cặp cụ thể được đối chiếu với manifest. Kết quả lưu cả định nghĩa và hash của lần sinh. M1, P1 và các study hiện có tiếp tục dùng API `loader.load()` / `with_fault()` nhưng đọc XML.

## Sampling

- Neo giữ nguyên toàn bộ giá trị, gồm thời gian chạy và hình học. S1f, S1g, S1bf, S14e được thêm theo Software Qualification Test Specification mục 5. S1f dùng đúng sáu chiều dài 30; 57,1; 14; 26; 5,1; 39 m và hai bán kính 787; 374 m của R171 Annex 4, 4.2.4.1; thêm đường tiếp cận và thoát.
- Biên: từng tham số số ở min/max, tham số khác ở danh định. Tham số phân loại dùng mọi giá trị trong tập.
- Pairwise: phủ mọi cặp min/danh định/max; với tham số phân loại là mọi cặp giá trị. Các tham số còn lại ở danh định. Đây là bộ phủ cặp xác định, không tối ưu số ca.
- Latin hypercube: 24 mẫu mỗi kịch bản logic, seed `20261111`; mỗi chiều số dùng một mẫu trong mỗi khoảng chia đều. Tập phân loại dùng chỉ số của khoảng mẫu. Mọi profile được ghép sau bước lấy mẫu.
- Khi lấy mẫu tốc độ, thời gian chạy thay đổi theo tỷ lệ nghịch để giữ quãng đường của ca danh định. Quy tắc này không áp dụng cho neo. Không loại ca vì kết quả planner.
- `curvature_scale` nhân độ cong của đường danh định; `direction` đảo trái/phải. S1 dùng tỷ lệ 1…4 tương ứng R = 1000…250 m; S1b dùng 2/3…4/3 tương ứng R = 300…150 m. Làn 2,5…5,5 m và tốc độ 10…130 km/h lấy từ ODD; biên offset/góc S2 lấy từ các neo. Không thêm ngưỡng đạt/trượt.
- Với lỗi, các mức cũ là bộ neo đi cùng nhau. F04 chỉ lấy mẫu thêm chế độ mất vạch; chế độ giảm độ tin giữ các neo c/d. F06 chỉ lấy mẫu thêm sai c2; sai c3 giữ neo c để không trộn tham số khác đơn vị. F01 lấy mẫu các mức sigma đã có; F02 lấy mẫu giá trị/thời điểm/thời lượng đã có. F22 lấy mẫu loại lỗi tầm nhìn, tầm nhìn 15–126 m, thời điểm, thời lượng, một hay mọi vạch.
- Ca trùng giá trị chỉ xuất một lần, ghi lại mọi cách chọn đã tạo ra nó. Các neo khác mã vẫn được giữ.
- Lưới chuẩn dùng 65 hàng tường minh trong S4, S5, S6, S7, S8. Mỗi hàng giữ nguyên các tham số đi cùng nhau khi ghép profile. `stepWidth` của `*.ranges.xosc` dành cho metadata ASAM.

## Supported simulator subset

Adapter hỗ trợ một ego trên đường phẳng có tối đa bốn làn mỗi mặt cắt. Đường bề rộng không đổi có thể có mép đường và rào chắn, đường bề rộng đổi chỉ có vạch. Hình học dùng `line`, `arc`, `spiral` và biên cố định. Trạng thái ban đầu dùng `RoadPosition`, `Orientation`, `SpeedAction`. Kết thúc dùng `SimulationTimeCondition`.

| Phần mở rộng | Ý nghĩa |
|---|---|
| Vehicle `Properties`, `pp:adapter=single-ego-v1` | Nhận diện contract của adapter |
| `pp:profile` | Vehicle profile simulator; file cụ thể cập nhật bề rộng, wheelbase và khối lượng của Vehicle |
| `pp:acc` | `off`, `on`, `ignore_limits` như simulator hiện có |
| `pp:acc_set_mps` | Tốc độ đặt của ACC chạy thử khi khác tốc độ ban đầu |
| `pp:camera_view_m`, `pp:camera_view_start_m` | Điểm cuối và điểm đầu tầm nhìn của camera trong `base_link` [m], mặc định 80 và 0; tuỳ chọn. Điểm cuối trong 10–126 m, giới hạn xử lý của planner (Interface Control Document 5.1) |
| `pp:hwa_request_s`, `pp:hold_until_hwa` | Thời điểm yêu cầu HWA và giữ offset/góc đến khi HWA bắt đầu |
| `pp:hwa_view_gate` | `true`: HWA theo kịch bản rời REQUEST khi thời gian nhìn trước quá ngắn (Software Qualification Test Specification 4.8); dùng ở F22 |
| `pp:adas_mode`, `pp:lka_enabled`, `pp:elk_enabled` | Chọn stand-in và chức năng. `B` để chấm planner, `A` để đối chiếu thời điểm, `scripted` cho chuỗi yêu cầu cố định |
| `pp:expect_intervention`, `pp:protocol` | Kết quả mong đợi và nguồn lưới chuẩn của bên đánh giá |
| `CustomCommandAction type="pp:departure:v1"` | Dựng cung tạo trôi, tín hiệu tài xế, lực ngang và vị trí ban đầu của xe mục tiêu theo Software Qualification Test Specification mục 4.8. Ca late bơm REQUEST tại thời điểm danh định vượt vạch |
| `CustomCommandAction type="pp:lane_fault:v1"` | JSON có `kind`, `start_s`, `duration_s`, `lines`, `value`, `sigma_c0`, `sigma_c1`; áp dụng theo thời điểm chụp frame; duration −1 là tới cuối ca. `view_short`, `view_flicker`, `view_extend` (F22) dùng `value` là tầm nhìn [m], > 0; `view_extend` được vượt 126 m để kiểm planner cắt an toàn |
| `CustomCommandAction type="pp:lane_fault:v1"`, thêm | `edges` (0 trái, 1 phải) cho `lose_line`, `fade_line`, `confidence`; `lose_all` (F05): mọi biên PREDICTED trong `value` s rồi LOST; `confidence` đặt độ tin bằng `value`, hoặc giữa hai calibration parameter qua `value_between` (F21 e); `fit_unchecked`: camera bỏ P1 đến P4 của Lane Model (Interface Control Document 5.1) và báo cả đoạn vạch quay ngược |
| `CustomCommandAction type="pp:lane_fault:v1"`, lỗi mở rộng | `adopt_outer` (vạch 1 hoặc 2 trong `lines` nhận vạch ngoài cùng phía, vạch ngoài thành LOST, bề rộng báo theo cặp mới); `line_type` (`value` là LineType); `noise` có `edges` thì nhiễu cả mép đường, `lines` được rỗng; `period_s`, `duty`: lỗi chỉ có hiệu lực ở phần đầu mỗi chu kỳ |
| `CustomCommandAction type="pp:channel_fault:v1"` | `kind` (drop, burst, jitter, late, stop, future_stamp, counter_repeat, counter_jump, counter_stuck, invalid, crc), `channel`, `start_s`, `duration_s`, `value` [ms], `every`, `count`; chọn message theo chỉ số trên kênh (`sim/faults/channel.py`). Counter lặp, nhảy, đứng yên, `valid = false`, CRC sai có ca tham chiếu cùng seed (PP-SWR-129, 130) |
| `CustomCommandAction type="pp:sensor_fault:v1"` | `kind` (noise, bias, scale), `signal` (yaw_rate, accel_x, accel_y, speed, steering_angle, lateral_velocity), `value` theo SI; F07, F08 |
| `CustomCommandAction type="pp:clock_fault:v1"` | `kind` (drift, sync_loss), `ecu` (camera, adas), `value` [ppm]; F14 |
| `CustomCommandAction type="pp:ego_motion_fault:v1"` | `kind` (once, continuous, alternate); F20 |
| `"trigger"` trong JSON của mọi lệnh lỗi trừ `pp:clock_fault:v1` | `lka_active`, `elk_active`, `intervention_active`: `start_s` tính từ chu kỳ đầu PathStatus báo pha ACTIVE (`sim/faults/trigger.py`); không có sự kiện thì lỗi không được bơm và kết quả ghi `faults_not_injected` |
| `pp:lane_fault:v1` `lane_change_late` | Cờ `lane_change` đến sau một frame (S17 e) |
| `pp:road_mu`, `pp:eps_delay_s`, `pp:perception_noise_scale`, `pp:camera_latency_ms` | Môi trường của ca (Software Qualification Test Specification 4.1): μ mặt đường, trễ EPS thật (planner vẫn nhận VehicleConfig), hệ số σ của ObjectList, trễ camera |
| `pp:faults` | Tên các định nghĩa lỗi đã ghép vào ca, ghi bởi bộ sinh; dùng để suy L3, L4 |
| `CustomCommandAction type="pp:traffic_speed:v1"` | `entity`, `profile` [[t_s, v_mps], ...]: tốc độ xe khác tuyến tính từng đoạn, bắt đầu ở t = 0 bằng tốc độ ban đầu (S11) |
| `CustomCommandAction type="pp:traffic_lateral:v1"` | `entity`, `start_s`, `duration_s`, `target_offset_m`: xe khác đổi làn hoặc cắt vào (S3b, S8b, S11 d); nhiều lệnh cho một xe là các lần nối tiếp, không chồng thời gian (S38, S39) |
| `CustomCommandAction type="pp:requests:v1"` | `events`: [{`at_s`, `requests` [[state, side, elk_reason] × HWA, LKA, ELK], `driver_override`}]; chuỗi FunctionRequests định sẵn ở chế độ `scripted` (S9, S16) |
| `"enabled"` trong JSON của mọi lệnh; `pp:present` của xe khác | Bật, tắt lệnh hoặc xe theo biến thể; xe khác chỉ nhận thuộc tính `pp:present` |
| `pp:expect_intervention` `none` | Khối ADAS không được gửi REQUEST; có REQUEST thì ca không chấm planner (lỗi phía test) |
| `pp:departure:v1` `target_offset_m`, `impact_pct`, `impact_ref` | Khoảng từ mép trong vạch tới tâm xe mục tiêu (mặc định 1,5 m); điểm va chạm theo Euro NCAP LDC 1.2.1 (bỏ trống thì đồng bộ theo LSS 7.2.4); điểm chuẩn `edge` (ô tô) hoặc `centre` (xe máy) |
| `pp:departure:v1` `repeat_trigger`, `torque_windows` | Lần đánh lái lặp theo pha của planner; khoảng tài xế giữ mô-men (≥ 3,0 Nm thì EPS theo tài xế) |
| `pp:requests:v1` event có `trigger` | `at_s` tính từ lần đầu một pha của planner |
| `pp:departure:v1` `repeats` | [[t_start_s, 1 hoặc −1], ...]: tài xế trôi lại, cùng chiều hoặc ngược chiều (S16, S8c) |
| `pp:can_bus`, `pp:realism`, `pp:loop` | Tín hiệu khung gầm qua CAN ảo theo DBC (F15–F18 trên khung CAN); lô độ thực tế danh định (CAN, đồng hồ ECU, nhiễu tốc độ, góc lái, v_y; mặc định tắt); `open` là vòng hở |
| `lane_width_m`, `curvature_scale`, `direction` | Bộ sinh dựng lại `.xodr` với số cụ thể; OpenDRIVE không chứa biểu thức `$parameter` |

Các phần mở rộng cần adapter tương ứng khi chuyển sang simulator khác. Qua XSD chứng minh đúng cấu trúc, không chứng minh các simulator khác tự hiểu HWA, ACC hay bơm lỗi của dự án.

Các ca chưa được simulator hỗ trợ được giữ ngoài manifest: S14-b/c/d (xe khác/mất LongitudinalPlan), F03-e (giữa lúc ELK), F04-e (làn mở rộng). S1b-d dùng `pp:camera_view_m` = 40: đường phẳng, camera thấy 40 m suốt ca. Loại biên khác, Q1 và các kịch bản chưa có trong phạm vi chuyển đổi này không được tính là đã phủ. Bộ full là đầy đủ theo các nguồn đã triển khai ở trên, không phải toàn bộ bảng kịch bản của tài liệu.
