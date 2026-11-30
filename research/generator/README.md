# Generator lab

Lab nội bộ so sánh hai generator T7 của LCC: `quintic_duration` (baseline) và `qp_jerk_admm_mlp_warmstart` (QP ADMM với MLP khởi tạo nghiệm, có warm start dịch theo thời gian dự phòng). Đây là hướng nghiên cứu duy nhất còn lại. [PP-TS-031](../studies/PP-TS-031-t7-generator-campaign/study.md) lưu campaign trước đợt tách lab và không sửa. [Registry](registry.yaml) là danh sách ứng viên.

- Contract ở [pp_t7.h](../../planner/src/generators/pp_t7.h), input ở [pp_t7_input.h](../../planner/src/generators/pp_t7_input.h).
- Mọi so sánh giữa hai ứng viên dùng [regression SIL](../../benchmark/suites/regression.json) qua `bench/regression.py`. Quick bench chỉ để chỉnh một ứng viên so với kết quả cũ của chính nó, không dùng để so Quintic với MLP.
- Chỉ số và dung sai theo Software Qualification Test Specification mục 9.1, 9.2.

## Ranh giới giữa lab và planner giao

Quintic của lab ([quintic_duration/](quintic_duration/src)) là bản sao hành xử giống Quintic trong `planner/`, không hơn. Hai bản giống nhau, không nối với nhau.

| | Build giao (`planner/CMakeLists.txt`) | Build lab (`research/generator/CMakeLists.txt`) |
|---|---|---|
| Generator Quintic của `pp_lcc` | `generators/quintic_duration.c`, `t7_common.c`, `quintic.c` | `quintic_duration/src/quintic_duration.c`, `quintic_search.c`, `lab_quintic.c` |
| Generator MLP của `pp_lcc` | không có | `qp/warmstart/src/*.c`, `qp/solver/src/generators/*.c`, `qp/training/mlp/c/*.c`, và `quintic_search.c`, `lab_quintic.c` của bản sao Quintic lab (T7 dùng chung hàm tìm duration) |
| Phần chung còn lại của `pp_lcc` | `offset.c`, `follow.c`, `curve_preview.c`, `lane_history.c`, T1–T6, T8–T12, contract T7 | dùng nguyên các file của `planner/src/` |
| `pp_lkaelk` | `selection.c`, `intervention.c`, `generators/quintic.c` | dùng nguyên các file của `planner/src/` (Quintic của LKA/ELK) |

- Build giao không nhắc tới lab. `planner/CMakeLists.txt` chỉ có hai thông báo lỗi dặn dùng lab cho biến thể và công tắc nghiên cứu.
- Lab biên dịch generator Quintic từ bản sao của nó, không từ `planner/src/generators/quintic_duration.c` hay `t7_common.c`. Hai bản khác tên hàm (`pp_lab_quintic_*`) và khác file.
- Lab vẫn build trên phần chung của planner (và đọc header contract T7) để hai ứng viên so sánh trên cùng một planner. Sửa phần chung thì cả hai build đổi theo, đúng ý.
- Sửa Quintic ở một bên không tự đổi bên kia. Muốn xem hai bản còn khớp không, chạy công cụ tùy chọn (không phải cổng chặn, không nằm trong test mặc định):

```bash
python3 research/generator/bench/parity.py build/planner build/lab/<thư mục build Quintic của lab>
```

Công cụ so output LCC từng bit trên 28 ca tổng hợp (thẳng, cua hai phía, lệch và hướng, recenter, nhiễu lane model, nhiều tốc độ, chuỗi 3000 chu kỳ giữ state), khoảng 12 400 chu kỳ, mất vài giây, không chạy simulator. Chỉ báo cáo, mã thoát luôn là 0.

## Thư mục

| Đường dẫn | Nội dung |
|---|---|
| `CMakeLists.txt`, `registry.yaml` | Build lab và danh sách ứng viên |
| `quintic_duration/` | Mã Quintic của lab |
| `qp/solver/` | Bộ giải, bài toán, calibration mặc định và unit test QP |
| `qp/warmstart/` | Generator MLP warm start, hàm dịch dự phòng, trọng số, hồ sơ huấn luyện và unit test |
| `qp/training/` | Teacher (công cụ sinh nhãn, không phải ứng viên), pipeline MLP, data card |
| `bench/` | `regression.py`, `quick.py`, `overlap.py`, `parity.py`, `slots.py` |
| `dashboard/` | Dashboard tĩnh của regression ghép cặp |

## Build và unit test

Từ thư mục gốc của repository. Mỗi ứng viên một thư mục build riêng:

```bash
for g in quintic_duration qp_jerk_admm_mlp_warmstart; do
  cmake -S research/generator -B build/lab/$g -DPP_T7=$g -DCMAKE_BUILD_TYPE=Release
  cmake --build build/lab/$g --parallel 2
  ctest --test-dir build/lab/$g --output-on-failure
done
cmake -S research/generator -B build/lab/teacher -DPP_T7=qp_jerk_admm_teacher -DPP_T7_TRAINING=ON -DPP_T7_TELEMETRY=ON -DCMAKE_BUILD_TYPE=Release
python3 -m pytest -q research/generator/qp/training/mlp/tests tests/eval/test_generator_lab.py
```

Máy 8 GB: không chạy hai build song song. `-DPP_T7_TELEMETRY=ON` mở telemetry (khối lượng việc, lý do dùng nghiệm thay thế, số phép tính MLP, residual); bản telemetry không dùng để đo thời gian và regression từ chối nó. `PP_T7_LAB_CALIBRATION` nhận `generator.yaml` thay thế khi sweep đổi tham số riêng.

`pp_version()` ghi tên generator. Bản lab ghi thêm `t7_src` để truy nguồn mã đã build. Mã chưa commit thêm cờ `-dirty` và chỉ dùng cho lần chạy nháp. CI chạy đúng các lệnh build, ctest và pytest ở trên (`.github/workflows/tests.yml`, bước lab).

## Các tầng benchmark

| Tầng | Cách chạy | Dùng để |
|---|---|---|
| L0 unit | `ctest` của build lab | Contract chung và unit test của ứng viên |
| L1 quick bench | `python3 research/generator/bench/quick.py <tên> [--set tên=giá_trị] [--telemetry] [--against <nhãn>]` | Chỉnh một ứng viên so với kết quả cũ của chính nó. Từ chối seed 3–4 và dòng chỉ có ở phần test. Không so Quintic với MLP |
| L2 regression | `python3 research/generator/bench/regression.py --jobs 2` | So hai ứng viên trên cùng concrete manifest |

## Regression ghép cặp

Xem số ca, số cặp và nhãn seen/unseen (nhẹ, không build, không SIL):

```bash
python3 research/generator/bench/regression.py --plan-only
```

Chạy nháp (cây làm việc hiện tại) hoặc chính thức (commit sạch, `--record`):

```bash
python3 research/generator/bench/regression.py --jobs 2
python3 research/generator/bench/regression.py --jobs 2 --record --artifact-dir /path/to/artifact-store
```

Cỡ một lần chạy đủ, trên máy này với `--jobs 2`: khoảng 4 giờ cho hai ứng viên chạy nối tiếp (Quintic trước, MLP sau), cần ít nhất 3 GiB trống. `--max-runs N` chỉ chạy N lượt đầu của mỗi ứng viên để kiểm luồng; không dùng được với `--record`.

Thứ tự của runner:

1. **Preflight, trước khi build.** Liệt kê hết lỗi rồi dừng: registry (hai ứng viên, không công tắc telemetry hay nghiên cứu), thiếu `weights.h` hay calibration, không có cmake hay cc, ổ trống dưới 3 GiB, forkserver không bind được socket (sandbox), và với `--record` thì cây có thay đổi chưa commit. Hồ sơ huấn luyện không dùng được chỉ là cảnh báo: mọi cặp thành `unknown`.
2. **Build cả hai thư viện**, rồi kiểm danh tính: đúng generator, không telemetry, cùng commit, không `-dirty` khi `--record`. Build hỏng lộ ra trước khi chạy ứng viên nào.
3. **Chạy từng ứng viên** bằng `eval.suite` trên cùng một concrete manifest. Mỗi ứng viên xong thì ghi `<ứng viên>/done.json`.
4. **Đối chiếu từng cặp.** Cả hai phải chạy đủ mọi lượt, cùng profile, loop và hash ca đã resolve. Mã nguồn dưới `planner/`, `interfaces/`, `sim/`, `adapters/`, `eval/`, `research/generator/` không được đổi giữa lúc chạy. Lỗi thì dừng, không có kết quả "tạm đạt".
5. **Dựng báo cáo và dashboard.**

`manifest.json` của thư mục chạy ghi `status`: `running`, `interrupted`, `failed` hoặc `complete`. Chỉ `complete` có `comparison.json` và dashboard. Lần chạy dở, lỗi, rút gọn (`--max-runs`) hoặc có lỗi đánh giá không bao giờ ghi lên dashboard của lab (`research/generator/dashboard/`); bản nháp đủ cặp không thay dashboard chính thức. Dashboard riêng của lần chạy vẫn dựng khi chạy xong để xem.

### Chạy tiếp sau khi lỗi

Ứng viên thứ hai hỏng không làm mất ứng viên thứ nhất. Chạy lại đúng thư mục:

```bash
python3 research/generator/bench/regression.py --resume build/lab/regression/paired-XXXX --jobs 2
# lần chạy chính thức: thêm lại --record --artifact-dir <thư mục>
```

Dùng lại ứng viên đã xong chỉ khi mọi thứ trùng đúng: run id, concrete manifest, hash input benchmark, hash mã nguồn, commit, hash thư viện, hash `results.jsonl` và `conformance.json`, và B0 chạy lại trên chính thư viện đó. Khác một thứ là chạy lại ứng viên đó từ đầu; kết quả dở dang được giữ ở `suite.incomplete-*`, không dùng. Lần chạy chính thức dùng lại ứng viên chỉ khi lúc chạy nó cây sạch và thư viện build từ đúng commit; `--resume` phải kèm `--record` đúng như lần đầu, và kiểm chính thức cuối cùng vẫn chạy lại. Bảng kết quả ghi rõ ứng viên nào dùng lại.

Nếu lỗi `PermissionError` ở `multiprocessing/forkserver.py`: sandbox chặn socket, không phải lỗi mã. Chạy ngoài sandbox hoặc đặt `PP_START_METHOD=spawn`.

### Đọc kết quả

Thư mục chạy có `comparison.json`, `report.md`, `dashboard/index.html` (có bản `.en`), và `<ứng viên>/suite/`:

- **Theo dữ liệu huấn luyện.** Mỗi cặp có nhãn `seen`, `unseen` hoặc `unknown` (mục dưới). Dashboard và `report.md` tách kết quả cho `unseen`, `seen` và mọi cặp. Dùng `unseen` khi nói MLP tổng quát hóa; `unknown` không bao giờ được tính là `unseen`.
- **Thời gian tính (PP-SWR-015, 016).** Hai ứng viên chạy ở hai thời điểm nên tải máy có thể khác. Runner đo một probe cố định trước và sau từng ứng viên và ghi vào `comparison.json`. Probe lệch quá 20 % giữa hai ứng viên (máy rảnh dao động khoảng 8 %), hai lần chạy dùng `--jobs` khác nhau, hoặc máy đổi tốc độ trong lúc chạy thì thời gian tính bị đánh dấu không so sánh được (dấu ⚠ và ghi chú trong dashboard). Số đó chỉ để tham khảo; đo thời gian chính thức cần máy rảnh và chạy tuần tự.
- **Trượt cấp hệ thống (ADAS-LE).** Hiện riêng, không tính là planner trượt.

## Dữ liệu huấn luyện MLP và rò rỉ

[Data card](qp/training/mlp/data_card.md) ghi nguồn, chia tập, cấu hình và số liệu trùng với regression. `qp/training/mlp/collect.py` build teacher (`-DPP_T7=qp_jerk_admm_teacher -DPP_T7_TRAINING=ON -DPP_T7_TELEMETRY=ON`) và đọc bản ghi qua `pp_lcc_t7_workspace(state)`. Teacher giải QP để lái và dùng chuỗi 1000 vòng riêng để sinh nhãn; nó là công cụ, không phải ứng viên.

Quy tắc dữ liệu:

- Kịch bản huấn luyện không được trùng ca nào của regression plan hiện tại: cùng ca, cùng anchor, hoặc cùng hình học đường cong (đường chỉ có đoạn thẳng thì cùng tốc độ và làn). Luật nằm ở `bench/overlap.py`; `scenarios.py` lấy danh sách chữ ký từ chính `generate.plan("regression")`; `collect.py` từ chối manifest còn trùng.
- `export.py` ghi `qp/warmstart/model/training_provenance.json` cạnh `weights.h`: sha256 trọng số, hash manifest và chữ ký từng kịch bản. Runner dựa vào đó để gắn nhãn. Trọng số đổi mà hồ sơ không khớp thì mọi cặp là `unknown`.
- Nhãn: `seen` nếu ca trùng một kịch bản train hoặc validation ở mức cùng ca, cùng anchor, cùng hình học, hoặc là đường chỉ có đoạn thẳng (cùng họ hình học nên tính đã thấy). `unseen` nếu không trùng mức nào.

Quick bench, regression và thu dữ liệu dùng chung `bench/slots.py`: tối đa hai slot trên máy 8 GB. Generator chỉ nhận dữ liệu qua interface của planner.

Dashboard lịch sử PP-T7 nằm trong [hồ sơ PP-TS-031](../studies/PP-TS-031-t7-generator-campaign/dashboard/index.html).
