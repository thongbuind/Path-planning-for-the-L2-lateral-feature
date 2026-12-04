# qp_jerk_admm_mlp_warmstart

Sổ tay phát triển, không phải kết quả. Kết quả chính thức chỉ nằm ở PP-TS-031 và `research/runs/`.

## Ý tưởng

Cùng bài toán QP, trọng số mặc định và đúng `qp_iters` vòng như `qp_jerk_admm`. Chỉ khác điểm xuất phát: khối jerk của
x là chuỗi jerk do MLP dự đoán (kẹp vào hàng jerk cứng), qua `pp_generate_qp_seeded`. Model, đặc trưng, dữ liệu:
`../training/mlp/notes.md`, `../training/mlp/data_card.md` (model vòng 1).

## Thay đổi so với generator gốc

- Đầu vào trong miền: jerk MLP thay khối jerk; biến nới, y, rho giữ như warm start của `qp_jerk_admm`.
- Ngoài miền (mã 1, 2): warm start dịch thời gian của luồng A
  (`src/shift.c`, dùng nguyên, chỉ đọc): dịch ba khối x, không dịch y (luồng A đo được
  dịch y xấu hơn). Không dịch được thì như `qp_jerk_admm`.
- Không có calibration riêng: luôn dùng MLP khi trong miền, đúng thiết kế PP-TS-031.
- work = số vòng ADMM (luôn đúng qp_iters); infer_ops = 3 962 khi suy luận, 0 khi không.

## Kiểm L0 (ctest, telemetry OFF và ON, 19/19, không cảnh báo)

Đặc trưng C trùng Python; suy luận trùng numpy (1e-4); gương đúng tuyệt đối; ngoài miền bị từ chối (ops 0, jerk không
ghi); MLP seed trùng từng bit `pp_generate_qp_seeded` với đúng 10/25/50/75/150 vòng; ngoài miền lần đầu trùng
`qp_jerk_admm`; ngoài miền có nghiệm trước trùng bản dịch của luồng A, y không đổi; seed MLP gần nghiệm 1000 vòng hơn khởi động lạnh ở 10 vòng; test contract chung.

## Lần dò bằng quick bench

Lệch output vòng hở 0–1 s so với `qp_jerk_admm-708cc600` (1000 vòng), max / p99 [mm], 6 lượt vòng hở. Mọi số sau
commit 28c4995 (rho thích nghi theo qp_iters). Bản dịch của luồng A lấy từ thư mục của luồng A (chạy sau 28c4995), K = 75
chưa có bản mới.

| K | qp_jerk_admm | Dịch (luồng A) | MLP |
|---|---|---|---|
| 10 | 29,2 / 24,8 | 42,9 / 36,5 | 71,8 / 70,9 |
| 25 | 9,4 / 5,6 | 6,4 / 4,1 | 22,3 / 12,6 |
| 50 | 2,2 / 0,86 | 3,3 / 1,13 | 11,5 / 8,0 |
| 75 | 0,8 / 0,40 | — | 2,2 / 1,30 |

- Mặc định 150 vòng: 0,2 / 0,04 mm. Không lượt nào trượt requirement mới ở mọi K (bộ QUICK 10–11 lượt).
- Tỉ lệ không dùng MLP (telemetry, K = 10): S1d 0, S1g F01a 5 %, S1b a 75 % (ngoài miền a_y), S24 a 15 %, S24 b 23 %.
- Trung vị p99 thời gian LCC (bản không telemetry, chạy tuần tự, nhiễu tải lớn): MLP ở K = 10/25/50/75 là 0,92 /
  1,72 / 1,79 / 1,32 ms; qp_jerk_admm cùng K 0,96 / 1,29 / 1,32 / 1,21 ms; mặc định 1,42 ms. Suy luận chỉ 1,1 µs nên
  chênh lệch này là nhiễu đo, không phải chi phí MLP.

Kết luận dò (nháp):

- H4a (cùng K, lệch nhỏ hơn cả `qp_jerk_admm_itk` và bản dịch ít nhất 5 mm): không đạt ở K nào; MLP xấu hơn ở mọi K.
- H4b (có K với lệch ≤ lệch của `qp_jerk_admm` và p99 ≤ 0,90 lần): không đạt.
- Lý do: ở trạng thái ổn định, nghiệm của chu kỳ trước lệch nhãn p99 0,7–3 mm, MLP lệch p50 7,5 mm, p99 77 mm
  (validation). Thay khối jerk bằng MLP làm hỏng một warm start vốn đã tốt, và x mới không khớp y cũ.

| Ngày | Lệnh (quick.py, --jobs 1) | Thay đổi | Nhận xét |
|---|---|---|---|
| 2026-11-24 | `--set qp_iters={10,25,50,75}` ×4, `--telemetry qp_iters=10` | qp.c cũ (trước 28c4995) | Bỏ, qp.c đã đổi |
| 2026-11-24 | `--set qp_iters={10,25,50,75} --against qp_jerk_admm-708cc600` | qp.c mới, model vòng 1 | Bảng trên |
| 2026-11-24 | `--telemetry --set qp_iters=10`, `--telemetry --set qp_iters=50` | chẩn đoán | Tỉ lệ fallback như trên |

Tổng 17 lần quick bench cho generator này (giới hạn 20).

## Vấn đề còn mở

- Ở trạng thái ổn định, nghiệm `mlp_hybrid` dùng `pp_qp_prefer_seed` giữ warm start dịch + đối ngẫu `y` khi điểm `J(x_shift) ≤ J(x_mlp)` và chuyển sang `MLP + slack nhất quán` khi khởi động lạnh, nhảy `d_target` (> 0,05 m), đổi mode hoặc khi `J(x_mlp) < J(x_shift)`.

## Kết quả Giai đoạn 2 (Model vòng 2 + QP v4, 2026-12-02)

### So sánh A/B tại `qp_iters = 10` (Tier 1, `n = 44`, `telem = True`, 35 509 chu kỳ)

| Chế độ | Fails (vs Quintic 8) | Fallback OOD | Primal max_all | p99_ms (med) |
|---|---|---|---|---|
| `m0_no_mlp` | 4/44 | 0,00 % | 9,99e-01 | 1,413 ms |
| `m1_shift_only` | 4/44 | 0,00 % | 9,99e-01 | 1,400 ms |
| `m2_mlp_pure_keep_y` (Phương án A) | 5/44 (lỗi mới `S44-c`) | 0,00 % | 1,08e+00 | 1,364 ms |
| `m3_mlp_pure_reset_y` (Phương án A) | 5/44 (lỗi mới `S44-c`) | 0,00 % | 9,33e-01 | 1,350 ms |
| **`m4_mlp_hybrid` (Phương án B, chốt)** | **4/44 (0 lỗi mới)** | **0,00 %** | **2,88e-01** | **1,465 ms** |

### Quét `qp_iters` với `mlp_hybrid` & Lý do chốt `qp_iters = 50`

- Trên Tier 1 (`n=44`): `K = 15, 25, 35, 50, 75` đều đạt `fails = 4/44`; `K = 25` trên Tier 2 (`n=92`) đạt `fails = 2/92`.
- Tuy nhiên `lab_test_qp` (`test_curve_beyond_limit_assists_at_the_limit`) kiểm tra `pp_generate_qp` khởi động lạnh (fallback khi ngoài miền) cần `qp_iters ≥ 50` để đạt biên `a_y ± 1e-2` không dùng MLP.
- Chốt **`qp_iters = 50`** (giảm 3× từ 150 vòng, 20× từ 1000 vòng); đối chiếu với `quintic_duration` nâng cấp trên cùng commit `e8867b3-dirty` (28 ca parity 0/12 400 lệch):
  - **Tier 1 (`n=44`)**: `fails = 4/44` (vs Quintic mới `5/44`, sửa `S14e`/`S44-p`/`S36-c`), `compute_p99 med = 1,066 ms` (vs Quintic mới `1,175 ms`, `qp_1000` `7,917 ms`).
  - **Tier 2 (`n=92`)**: `fails = 2/92` (vs Quintic mới `4/92`, 0 lỗi mới, sửa `S14e` ×2), `compute_p99 med = 1,109 ms` (vs Quintic mới `2,175 ms`, `qp_1000` `4,564 ms`).
  - **Tier 3 (`n=303`)**: `fails = 18/303` (vs Quintic mới `17/303`; Quintic mới đã sửa các ca `S43-*` `051` so với mức `23` cũ), QP thắng phần lớn chỉ số êm/liên tục (`068` +88,9 %, `069` +95,8 %, `004` steer +93,5 %, `003` +89,5 %, `102` +68,3 %), `compute_p99 med = 1,117 ms` (vs Quintic mới `2,295 ms`, `qp_1000` `5,636 ms`).
  - Cổng kiểm: `ctest` 22/22 (`qp_jerk_admm_mlp_warmstart`), 21/21 (`teacher`), 20/20 (`quintic_duration`), `pytest` 33/33, `conformance` Đạt C1/C2, Tích hợp được.
