# Data card: MLP của luồng C (PP-TS-031)

Cập nhật Giai đoạn 2 (2026-12-02) cho QP v4. Hash là 16 ký tự đầu của sha256. Tệp dữ liệu nằm ở `build/lab/mlp/` (không vào git); sinh lại theo mục Cách sinh lại.

## Model đang dùng (vòng 2 — QP v4)

| Generator | weights.h | Model | Dataset |
|---|---|---|---|
| `qp_jerk_admm_mlp_warmstart` | `c8bcf37498db2b63` | `model.npz` `3167d4f013197333` | `dataset.npz` `6eaaad97681b579f` |

## Nguồn dữ liệu

| Mục | Giá trị |
|---|---|
| Bộ sinh kịch bản | `scenarios.py`; manifest `f258a20ccacb39c8` (256 kịch bản) |
| Seed | Master 100; trong miền 100–339; ngoài miền 5000–5015; lấy mẫu theo seed kịch bản; huấn luyện 100 |
| Loại trừ chống rò rỉ | Mọi ca của regression plan hiện tại (1793 ca) và PP-T7 cũ (`scenarios.py: exclusion_signatures()`); 1 kịch bản bị loại; `scenarios.leaks() == []` |
| Miền (vòng 2, phủ hết) | 20–135 km/h (riêng `follow_lead` 25–56 km/h vì `PP_FOLLOW_SPEED_MAX_MPS`), VP-0/1/2/3/5, làn 2,65–5,20 m, R ≥ max(80 m, v²/3,2), ACC off/on/ignore_limits (có `acc_set_mps` biến thiên `ax`), 6 họ gồm `follow_lead`, 20 % vòng hở |
| Ngoài miền (chỉ kiểm riêng) | 140–155 km/h hoặc lệch đầu 0,95–1,20 m với VP-3/5 |
| Chia | Theo ô (họ đường, nhiễu) trước khi cắt cửa sổ: 180 train / 60 validation / 16 ood |

## Teacher và nhãn

| Mục | Giá trị |
|---|---|
| Teacher | `qp_jerk_admm_teacher`: `.c` `d4d39b4aeb0a2287`, `.h` `e9e4b6cb5c6df587`; layout `31002.0`; nhãn = ADMM 1000 vòng |
| qp.c | QP v4 `7e77d70f87d8da92` |
| Ngưỡng nhận nhãn | primal ≤ 1e-6, dual ≤ 1e-6, vi phạm hàng cứng ≤ 1e-6 (max thực tế trên toàn bộ 38.470 cửa sổ: primal 7,80e-10, dual 3,00e-09, vi phạm 6,92e-09) |
| Bị loại | 0 |

## Danh sách cửa sổ (scenario:call)

| Danh sách | Số cửa sổ | Ghi chú |
|---|---:|---|
| Train | 26 187 | `follow` 9,7 %, `recenter` 10,2 %, `from_old=0` 11,0 %, `ax!=0` 28,4 %, `|v²κ|>1,8` 16,3 % |
| Validation | 9 122 | `follow` 8,8 %, `recenter` 6,5 %, `from_old=0` 11,4 %, `ax!=0` 31,9 %, `|v²κ|>1,8` 22,3 % |
| Ngoài miền | 3 161 | Không dùng khi huấn luyện |

## Đặc trưng và chuẩn hóa

- 45 đặc trưng (`c/mlp_features.c` `ab38ca28e0775153`, Python `common.features`; lệch max C vs Python = `1,78e-15`).
- Bổ sung so với vòng 1: `old_d0..old_d4`, `ax[k]` (4 nút), `v²κ` và `j_ref = v³κ' + 2vaxκ` tại 7 nút, cờ `recentering`, `follow`, `from_old`.
- Chuẩn hóa theo train, đối xứng gương, sàn σ 1e-6·max(1, |mean|), inv_std = 0 với đặc trưng hằng (`ay_limit = 2,6`).
- Ngoài miền khi |x − mean| > 5 σ ở bất kỳ đặc trưng nào.

## Huấn luyện

Cấu hình chốt (`phys_strong_d`): 3 × 64 ReLU (`MLP_OPS = 21 259`), đối xứng gương bit-exact, 250 epoch PyTorch AdamW, batch 128, lr 2e-3 → 1e-5 cosine, l2 2e-3, seed 100, Physics-Informed Loss (`lambda_a = 0,5`, `lambda_d = 5,0`, nhân trọng số 2× cho cửa sổ quá độ), chọn epoch theo metric kết hợp validation in-domain (`epoch 158`).

## Mã C sinh ra

| Tệp | Hash |
|---|---|
| `c/mlp_infer.c` lúc xuất model | `6b577bcae284856a` |
| `../../warmstart/tests/mlp_fixture.h` | `0699ebb4de146bf6` |
| `../../warmstart/model/weights.h` | `c8bcf37498db2b63` |

Export kiểm float32 kiểu C so với float64 trên validation: lệch lớn nhất `3,01e-6 m/s³`.

## Cách sinh lại

```bash
cd research/generator/qp/training/mlp
python3 scenarios.py --per-cell 10 --ood 16
python3 collect.py --lib-dir ../../../../../build/lab/teacher --stride 8 --jobs 3
python3 label.py && python3 train.py
python3 export.py --model ../../../../../build/lab/mlp/model.npz --dataset ../../../../../build/lab/mlp/dataset.npz
```

## Hồ sơ huấn luyện và rò rỉ

- `training_provenance.json` khớp `weights.h` (`c8bcf37498db2b63`, 256 kịch bản).
- Kiểm trên `regression` (1.793 ca, 1.908 lượt): `unseen = 674`, `seen = 1.234`, `unknown = 0`.
