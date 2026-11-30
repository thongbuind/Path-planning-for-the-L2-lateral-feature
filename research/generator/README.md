# Generator lab

Lab phát triển hai generator T7 của LCC. [PP-TS-031](../studies/PP-TS-031-t7-generator-campaign/study.md) lưu campaign trước đợt tách lab. Baseline `quintic_duration` có bản sao mã C riêng để thử nghiệm. Ứng viên `qp_jerk_admm_mlp_warmstart` dùng MLP để khởi tạo nghiệm ADMM và có warm start dịch theo thời gian dự phòng. [Registry](registry.yaml) là danh sách ứng viên của lab.

- Contract ở [pp_t7.h](../../planner/src/generators/pp_t7.h), input ở [pp_t7_input.h](../../planner/src/generators/pp_t7_input.h).
- [Regression SIL](../../benchmark/suites/regression.json) dùng để đánh giá hai ứng viên. Quick bench dùng phần tuning của [PP-T7](../../benchmark/suites/PP-T7.yaml). Chỉ số và dung sai theo Software Qualification Test Specification mục 9.1, 9.2.

## Thư mục

| Đường dẫn | Nội dung |
|---|---|
| `CMakeLists.txt`, `registry.yaml` | Build lab và danh sách ứng viên |
| `quintic_duration/` | Mã Quintic của lab |
| `qp/solver/` | Bộ giải, bài toán, calibration mặc định và unit test QP |
| `qp/warmstart/` | Generator triển khai MLP warm start, hàm dịch, trọng số và unit test |
| `qp/training/` | Teacher, công cụ huấn luyện và xuất trọng số |
| `bench/` | Quick bench, regression SIL và quản lý slot |
| `dashboard/` | Dashboard tĩnh của regression ghép cặp |

## Build và unit test

Từ thư mục gốc của repository:

```bash
cmake -S research/generator -B build/lab/mlp-tests -DPP_T7=qp_jerk_admm_mlp_warmstart -DCMAKE_BUILD_TYPE=Release
cmake --build build/lab/mlp-tests
ctest --test-dir build/lab/mlp-tests --output-on-failure
```

`PP_T7` mặc định là `quintic_duration`. Dùng `-DPP_T7_TELEMETRY=ON` để đọc khối lượng việc, lý do dùng nghiệm thay thế, số phép tính MLP, residual, slack và mức T10 sửa path qua `pp_lcc_t7_telemetry(state)`. Tắt telemetry khi đo thời gian. `PP_T7_LAB_CALIBRATION` nhận bản `generator.yaml` thay thế khi sweep thay đổi tham số riêng của ứng viên.

`pp_version()` ghi tên generator. Bản lab ghi thêm `t7_src` để truy nguồn mã đã build. Mã lab chưa commit thêm cờ `-dirty` và chỉ dùng cho lần chạy nháp.

## Benchmark

| Tầng | Cách chạy | Kết quả |
|---|---|---|
| L0 unit | `ctest` của build lab | Kiểm contract chung và unit test của ứng viên |
| L1 quick bench | `python3 research/generator/bench/quick.py <tên> [--set tên=giá_trị] [--telemetry] [--against <nhãn>]` | Chạy một phần tuning, xuất nháp dưới `build/lab/<nhãn>/` |
| L2 regression | `python3 research/generator/bench/regression.py --jobs 2` | Build cả hai thư viện, chạy cùng một concrete manifest rồi dựng dashboard tại thư mục kết quả |

Quick bench từ chối seed 3–4 và các dòng chỉ có ở phần test. Dùng `--runs tuning` để chạy toàn phần tuning.

## Regression SIL

Từ thư mục gốc của repository, xem số ca và số cặp sẽ chạy:

```bash
python3 research/generator/bench/regression.py --plan-only
```

Chạy nháp trên cây làm việc hiện tại hoặc ghi một lần chạy chính thức từ commit sạch:

```bash
python3 research/generator/bench/regression.py --jobs 2
python3 research/generator/bench/regression.py --jobs 2 --record --artifact-dir /path/to/artifact-store
```

Dùng `--max-runs N` để kiểm tra luồng trên N lượt đầu của mỗi ứng viên. Mỗi lần chạy tạo thư mục riêng dưới `build/lab/regression/`. Hai thư viện dùng cùng input, seed, profile và bộ chấm. Thư mục từng ứng viên chứa `suite/results.jsonl` và `suite/report.md`. Thư mục chung chứa `comparison.json`, manifest và `dashboard/index.html`. Khi đủ mọi cặp, runner cập nhật cả dashboard của lab. Lần chạy rút gọn chỉ ghi dashboard riêng. Có thể dựng lại hai trang HTML từ số liệu đã lưu:

```bash
python3 research/generator/dashboard/build.py build/lab/regression/<run>/comparison.json --out research/generator/dashboard
```

Dashboard lịch sử PP-T7 nằm trong [hồ sơ PP-TS-031](../studies/PP-TS-031-t7-generator-campaign/dashboard/index.html).

## Huấn luyện MLP

[Data card](qp/training/mlp/data_card.md) ghi nguồn dữ liệu, chia tập, cấu hình huấn luyện và cách xuất trọng số. `qp/training/mlp/collect.py` build teacher với `-DPP_T7=qp_jerk_admm_teacher -DPP_T7_TRAINING=ON -DPP_T7_TELEMETRY=ON`, rồi đọc bản ghi qua `pp_lcc_t7_workspace(state)`. Teacher giải QP để lái và dùng chuỗi 1000 vòng riêng để sinh nhãn.

Quick bench, regression và thu dữ liệu đều dùng `bench/slots.py`. Lab dùng tối đa hai slot trên máy 8 GB. Dữ liệu huấn luyện loại phần test PP-T7. Generator chỉ nhận dữ liệu qua interface của planner.
