# Data card: MLP của luồng C (PP-TS-031)

Ngày: 2026-11-24; mục Hồ sơ huấn luyện và rò rỉ thêm 2026-11-30. Hash là 16 ký tự đầu của sha256. Tệp dữ liệu nằm ở `build/lab/mlp/` (không vào git); sinh lại theo
mục Cách sinh lại.

## Model đang dùng

| Generator | weights.h | Model | Dataset |
|---|---|---|---|
| `qp_jerk_admm_mlp_warmstart` | `343271974bbcffa6` | `round1/model.npz` `599f8e74cc251718` | `round1/dataset.npz` `5f6a9c6cf7034e03` |

## Nguồn dữ liệu

| Mục | Giá trị |
|---|---|
| Bộ sinh kịch bản | `scenarios.py`; manifest `ec99671d75a1a4d2` (140 kịch bản) |
| Seed | Master 100; kịch bản trong miền 100–219; ngoài miền 5000–5019; lấy mẫu theo seed kịch bản; bỏ cửa sổ cho trần: 100; huấn luyện 100 |
| Loại trừ khi thu dữ liệu vòng 1 | Chỉ PP-T7: mọi lượt tuning và test cùng mọi anchor của các họ PP-T7 dùng (88 chữ ký sau S24 a); 0 kịch bản bị loại. Regression chưa được kiểm (xem mục Hồ sơ huấn luyện và rò rỉ) |
| Loại trừ khi thu lại | Mọi ca của regression plan hiện tại (và PP-T7 cũ), `scenarios.py: exclusion_signatures()`; `collect.py` từ chối manifest còn trùng |
| Miền | 40–100 km/h, VP-0/1/2, làn 2,75–5,0 m, R 180–3000 m |
| Ngoài miền (báo riêng) | 110–130 km/h hoặc VP-3/5 |
| Chia | Theo ô (họ đường, nhiễu) trước khi cắt cửa sổ; ô validation ở `notes.md` |

## Teacher và nhãn

| Mục | Giá trị |
|---|---|
| Teacher | `qp_jerk_admm_teacher`: `.c` `97a19f133ec3dda6`, `.h` `23b7e5d386070afe`; nhãn = ADMM 1000 vòng, chuỗi warm start riêng |
| qp.c | Bản ghi sinh với qp.c ở 28c4995; b38c6e1 trùng từng bit (coordinator); qp.c hiện tại `8dadcb6bc769ed57` |
| Calibration | `build/lab/mlp/teacher/calibration.yaml` `981c00a3e31f52e5` (bản sao `planner/calibration/calibration.yaml` `2432aea753bc5917`, giá trị mặc định) |
| Ngưỡng nhận nhãn | primal ≤ 1e-4, dual ≤ 1e-3, vi phạm hàng cứng (a_y, jerk) ≤ 1e-6; chốt trên validation vòng 1 (max 3,3e-5 / 1,4e-4 / 2,1e-7), lấy lũy thừa 10 nhỏ nhất ở trên |
| Bị loại | 0 |

## Danh sách cửa sổ (scenario:call)

| Danh sách | Số cửa sổ | Hash |
|---|---|---|
| Vòng 1 train | 6 316 | `b9507288d5257204` |
| Vòng 1 validation | 2 176 | `1c5d617763f4d79d` |
| Ngoài miền | 1 387 | `6e0d7c6402220c00` |

## Đặc trưng và chuẩn hóa

- 28 đặc trưng (`c/mlp_features.c` `eedcddf06efa29ea`, Python `common.features`; lệch C so với Python 0).
- Chuẩn hóa theo train, đối xứng gương, sàn σ 1e-6·max(1, |mean|), inv_std = 0 với đặc trưng hằng (trần a_y).
  Hash chuẩn hóa (sha256 của JSON): `d1a883032a812bc1`.
- Ngoài miền khi |x − mean| > 5 σ ở bất kỳ đặc trưng nào.

## Huấn luyện

Cấu hình (hash `ce346e782ef01dac`): 2 × 32 ReLU, đối xứng gương, 20 epoch, batch 32, Adam (0,9; 0,999; 1e-8), lr 1e-2 →
1e-4 cosine, l2 1e-5, seed 100, MSE trên jerk chuẩn hóa với trọng số bước `1 + 4·exp(−k/5)` (tổng 30), chỉ cửa sổ trong
miền, chọn epoch có loss validation trong miền nhỏ nhất (vòng 1: epoch 8).

## Mã C sinh ra

| Tệp | Hash |
|---|---|
| `c/mlp_infer.c` lúc xuất model | `13c95c55b5bd0523` |
| `../../warmstart/tests/mlp_fixture.h` | `ea9e78c4e3675d08` |
| `../../warmstart/model/weights.h` | `343271974bbcffa6` |

Export kiểm float32 kiểu C so với float64 trên validation: lệch lớn nhất 1,2e-6 m/s³.

## Cách sinh lại

```bash
cd research/generator/qp/training/mlp
python3 scenarios.py --per-cell 6 --ood 20
python3 collect.py                      # ~12 phút, 1 tiến trình, slot 'mlp data'
python3 label.py && python3 train.py
mkdir -p ../../../../../build/lab/mlp/round1 && cp ../../../../../build/lab/mlp/{dataset.npz,model.npz,list_*.txt} ../../../../../build/lab/mlp/round1/
python3 export.py --model ../../../../../build/lab/mlp/round1/model.npz --dataset ../../../../../build/lab/mlp/round1/dataset.npz
```

## Hồ sơ huấn luyện và rò rỉ

| Mục | Giá trị |
|---|---|
| Hồ sơ | `../../warmstart/model/training_provenance.json`: sha256 của `weights.h`, hash manifest kịch bản, chữ ký (đường, tốc độ, làn, profile, lệch đầu) của từng kịch bản |
| Kiểm | Manifest sinh lại từ `scenarios.py` (seed 100, 6 mỗi ô, 20 ngoài miền) có hash byte `ec99671d75a1a4d2`, đúng số ghi ở trên; 140 kịch bản: 90 train, 30 validation, 20 ngoài miền |
| Đã dùng để huấn luyện | 90 train (cửa sổ trong miền) và 30 validation (chọn epoch, ngưỡng nhãn). 20 ngoài miền chỉ để báo cáo |
| Không có trong repo | Dữ liệu thô, `dataset.npz` và danh sách cửa sổ (`build/lab/mlp/`, không vào git): chỉ có hash. Hồ sơ dừng ở mức kịch bản |
| Nhãn của regression | `bench/overlap.py`: mỗi cặp là `seen`, `unseen` hoặc `unknown` (thiếu hồ sơ hoặc hồ sơ ghi cho trọng số khác) |
| Quy tắc loại khi thu lại | Cùng ca, cùng anchor hoặc cùng hình học đường cong với một ca của regression plan hiện tại thì loại. Đường chỉ có đoạn thẳng chỉ loại khi cùng tốc độ và làn |

Mức trùng của regression plan, ĐO NGÀY 2026-11-30 (3 117 ca, 3 251 lượt, seed 1 và 2; huấn luyện dùng seed 100–219). Suite đổi thì số đổi (ví dụ khi thêm S44): runner tính lại kế hoạch và nhãn mỗi lần chạy (`regression.py --plan-only` in số mới):

| Mức | Ca | Lượt |
|---|---:|---:|
| Cùng ca (đường, tốc độ, làn, profile, lệch đầu) | 0 | 0 |
| Cùng anchor (quy tắc loại PP-T7 cũ), chỉ qua một kịch bản validation | 330 | 330 |
| Cùng hình học đường cong, khác tốc độ, làn hoặc profile | 0 | 0 |
| Đường chỉ có đoạn thẳng (cùng họ hình học, khác tốc độ, làn, lệch, profile, seed) | 1 509 | 1 565 |
| Không trùng (đường cong): `unseen` | 1 278 | 1 356 |

Chỉ tính 90 kịch bản train: cùng anchor 0, đường thẳng 1 839 ca (1 895 lượt), không trùng như trên. Vậy 1 356 lượt `unseen` đều
là đường cong không giống kịch bản huấn luyện nào; 1 895 lượt `seen` là mọi ca đường thẳng.

`export.py` ghi thêm `training_provenance.json` từ `--manifest` (mặc định `build/lab/mlp/manifest.json`). Thu lại dữ liệu: chạy `scenarios.py` trước (loại ca trùng regression plan hiện tại), `collect.py` sẽ từ chối manifest còn trùng.
