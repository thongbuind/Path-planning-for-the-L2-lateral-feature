# Kết luận: Không đạt

- Planner: pp_lcc 1.0.0 commit 41ec63fbadbc calibration e2b34cfd0710 source 02d722d402a0 t7 qp_jerk_admm_mlp_warmstart (9b9283fb3741) / pp_lkaelk 1.0.0 commit 41ec63fbadbc calibration e2b34cfd0710 source 02d722d402a0 (ea2d7ab3ddab)
- Simulator: commit 41ec63f (simulator và bên chấm), behavior_checksum/2, run_bundle/1; chưa model nào trong 9 model được validation với dữ liệu thật (Simulation Handbook mục 9, 15)
- Tích hợp được: có
- Đã chạy: 1908 lần chạy; trượt BLOCKER 23, MAJOR 0, MINOR 31; 1 ca không được chấm
- Kết luận chỉ đúng trong phạm vi đã thử, không phải bằng chứng an toàn (Software Qualification Test Specification 3).
- Trượt cấp hệ thống: 21 lỗi ở 21 lần chạy; không tính vào kết luận của planner.
- LCC lái quá tốc độ theo tầm nhìn (Software Qualification Test Specification 4.7): 132 lần chạy; 1 lỗi trượt nằm trong các lần đó.

## Trượt BLOCKER

| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | Quá tầm nhìn | Chi tiết | MCAP |
|---|---|---|---|---|---|---|---|---|---|---|
| PP-SWR-030 | SG-01 | S42-d-VP-0-838acbc3434b | VP-0 | 1 | 7.684 | 333 | = 0 | — | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | build/benchmark/regression-QP-41ec63f/suite/mcap/S42-d-VP-0-838acbc3434b_seed1.mcap |
| PP-SWR-030 | SG-01 | S42-d-VP-1-02d72d0a80d7 | VP-1 | 1 | 7.684 | 333 | = 0 | — | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | build/benchmark/regression-QP-41ec63f/suite/mcap/S42-d-VP-1-02d72d0a80d7_seed1.mcap |
| PP-SWR-030 | SG-01 | S42-d-VP-5-55725be053d1 | VP-5 | 1 | 7.684 | 333 | = 0 | — | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | build/benchmark/regression-QP-41ec63f/suite/mcap/S42-d-VP-5-55725be053d1_seed1.mcap |
| PP-SWR-051 | SG-01 | F27-d-S1c-VP-5-da1214451301 | VP-5 | 1 | — | -0.03859 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/F27-d-S1c-VP-5-da1214451301_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-c-VP-0-69c3ea386017 | VP-0 | 1 | — | -0.1322 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-c-VP-0-69c3ea386017_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-c-VP-0-c8e86866eeb2 | VP-0 | 1 | — | -0.1335 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-c-VP-0-c8e86866eeb2_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-c-VP-1-bbbf2a76a4a8 | VP-1 | 1 | — | -0.1258 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-c-VP-1-bbbf2a76a4a8_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-c-VP-1-ffd30cdab212 | VP-1 | 1 | — | -0.1264 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-c-VP-1-ffd30cdab212_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-c-VP-5-1c80d628c800 | VP-5 | 1 | — | -0.4455 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-c-VP-5-1c80d628c800_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-c-VP-5-d0662c3df144 | VP-5 | 1 | — | -0.444 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-c-VP-5-d0662c3df144_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-5-845fd11edffe | VP-5 | 1 | — | -0.008827 | >= 0 | 100% | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S14-e-VP-5-845fd11edffe_seed1.mcap |
| PP-SWR-051 | SG-01 | S30-e-VP-5-5fd29fc34ea9 | VP-5 | 1 | — | -0.0443 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S30-e-VP-5-5fd29fc34ea9_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-f-VP-0-7fa40064d11a | VP-0 | 1 | — | -1.034 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S41-f-VP-0-7fa40064d11a_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-f-VP-1-d1d234f298cb | VP-1 | 1 | — | -1.075 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S41-f-VP-1-d1d234f298cb_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-f-VP-5-97996e2f43df | VP-5 | 1 | — | -1.351 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S41-f-VP-5-97996e2f43df_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-b-S6a_at_elk_activep0.2-VP-0-96de78d7df27 | VP-0 | 1 | — | 0.1117 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-b-S6a_at_elk_activep0.2-VP-0-96de78d7df27_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S20d_at_elk_activep0-VP-3-73e29b0d9ba1 | VP-3 | 1 | — | 0.3095 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-h-S20d_at_elk_activep0-VP-3-73e29b0d9ba1_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S20d_at_elk_activep0.2-VP-4-5d3d7afbd3a1 | VP-4 | 1 | — | 0.3081 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-h-S20d_at_elk_activep0.2-VP-4-5d3d7afbd3a1_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S6a_at_elk_activep0-VP-5-656c475e4c37 | VP-5 | 1 | — | 0.1319 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-h-S6a_at_elk_activep0-VP-5-656c475e4c37_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S6a_at_elk_activep0.2-VP-0-9c142f5ee088 | VP-0 | 1 | — | 0.1445 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-h-S6a_at_elk_activep0.2-VP-0-9c142f5ee088_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-c-VP-0-0f36a9712d0a | VP-0 | 1 | — | 0.131 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S32-c-VP-0-0f36a9712d0a_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-d-VP-0-7b824e65bb55 | VP-0 | 1 | — | 0.1385 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S33-d-VP-0-7b824e65bb55_seed1.mcap |
| PP-SWR-172 | SG-01 | S30-e-VP-1-65a47205fc20 | VP-1 | 1 | — | 3 | = 0 | — | Chu kỳ còn FOLLOW khi một điều kiện duy trì không thoả | build/benchmark/regression-QP-41ec63f/suite/mcap/S30-e-VP-1-65a47205fc20_seed1.mcap |

## Trượt MINOR

| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | Quá tầm nhìn | Chi tiết | MCAP |
|---|---|---|---|---|---|---|---|---|---|---|
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0-VP-3-c4cfc87df4c8 | VP-3 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S21a_at_elk_activep0-VP-3-c4cfc87df4c8_seed1.mcap |
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0-VP-3-c4cfc87df4c8 | VP-3 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S21a_at_elk_activep0-VP-3-c4cfc87df4c8_seed2.mcap |
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0.2-VP-4-97f271e169fb | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S21a_at_elk_activep0.2-VP-4-97f271e169fb_seed1.mcap |
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0.2-VP-4-97f271e169fb | VP-4 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S21a_at_elk_activep0.2-VP-4-97f271e169fb_seed2.mcap |
| PP-SWR-032 | — | F01-c-S5a_at_elk_activep0-VP-4-d7e0b59fbf4d | VP-4 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S5a_at_elk_activep0-VP-4-d7e0b59fbf4d_seed2.mcap |
| PP-SWR-032 | — | F01-c-S5a_at_elk_activep0.2-VP-5-fbea90d7d4d0 | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S5a_at_elk_activep0.2-VP-5-fbea90d7d4d0_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed1.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S12-b-VP-5-2b777db332c0_seed2.mcap |
| PP-SWR-032 | — | S32-c-VP-1-1b70ef1a3ed4 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S32-c-VP-1-1b70ef1a3ed4_seed1.mcap |
| PP-SWR-032 | — | S32-c-VP-5-a519eb1c464e | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S32-c-VP-5-a519eb1c464e_seed1.mcap |
| PP-SWR-032 | — | S33-d-VP-1-009898fe1650 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S33-d-VP-1-009898fe1650_seed1.mcap |
| PP-SWR-032 | — | S33-d-VP-5-b2c06f8cf0b3 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S33-d-VP-5-b2c06f8cf0b3_seed1.mcap |
| PP-SWR-032 | — | S34-e-VP-0-0f07dd55f93e | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S34-e-VP-0-0f07dd55f93e_seed1.mcap |
| PP-SWR-032 | — | S4-e-VP-1-233e826fc0f1 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S4-e-VP-1-233e826fc0f1_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-0-330a0b301464 | VP-0 | 1 | — | 0.02212 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S3b-b-VP-0-330a0b301464_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-1-099252aef82f | VP-1 | 1 | — | 0.02214 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S3b-b-VP-1-099252aef82f_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-5-c36735f60376 | VP-5 | 1 | — | 0.02211 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | build/benchmark/regression-QP-41ec63f/suite/mcap/S3b-b-VP-5-c36735f60376_seed1.mcap |
| PP-SWR-090 | — | F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db | VP-5 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db_seed2.mcap |
| PP-SWR-090 | — | F26-b-S20d_at_elk_activep0-VP-3-5dc4cbb43bfd | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-b-S20d_at_elk_activep0-VP-3-5dc4cbb43bfd_seed1.mcap |
| PP-SWR-090 | — | F26-b-S20d_at_elk_activep0.2-VP-4-d2e7de4fc680 | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/F26-b-S20d_at_elk_activep0.2-VP-4-d2e7de4fc680_seed1.mcap |
| PP-SWR-090 | — | S12-d-VP-1-32e05ce9da2f | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed1.mcap |
| PP-SWR-090 | — | S12-d-VP-1-32e05ce9da2f | VP-1 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed2.mcap |
| PP-SWR-090 | — | S12-d-VP-5-6c4d792cde2a | VP-5 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S12-d-VP-5-6c4d792cde2a_seed2.mcap |
| PP-SWR-090 | — | S20-c-VP-1-f9c74ac113d9 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S20-c-VP-1-f9c74ac113d9_seed1.mcap |
| PP-SWR-090 | — | S32-b-VP-1-9a8985527a5a | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S32-b-VP-1-9a8985527a5a_seed1.mcap |
| PP-SWR-090 | — | S34-d-VP-1-83e3b421159e | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S34-d-VP-1-83e3b421159e_seed1.mcap |
| PP-SWR-090 | — | S4b-a-VP-0-3fc170b38095 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S4b-a-VP-0-3fc170b38095_seed1.mcap |
| PP-SWR-090 | — | S4b-d-VP-0-3b967167e7a7 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S4b-d-VP-0-3b967167e7a7_seed1.mcap |
| PP-SWR-090 | — | S4b-d-VP-1-b8ad1c42c738 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S4b-d-VP-1-b8ad1c42c738_seed1.mcap |
| PP-SWR-090 | — | S6-c-VP-5-c9c129cfa590 | VP-5 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | build/benchmark/regression-QP-41ec63f/suite/mcap/S6-c-VP-5-c9c129cfa590_seed1.mcap |

## Ca không được chấm

| Ca | Seed | Lý do |
|---|---|---|
| S9-a-VP-5-6fda0ebe7bd8-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |

## Trượt cấp hệ thống

| Mã kiểm tra | Ca | Profile | Seed | Trượt đầu tiên [s] | Chi tiết | MCAP |
|---|---|---|---|---|---|---|
| SIM-VEHICLE-CONTACT | S8-late-VP-0-55605f89ed28 | VP-0 | 1 | 6.896 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8-late-VP-0-55605f89ed28_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8-late-VP-1-60daa0ec84e8 | VP-1 | 1 | 6.873 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8-late-VP-1-60daa0ec84e8_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8-late-VP-5-1458821f44ca | VP-5 | 1 | 6.901 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8-late-VP-5-1458821f44ca_seed1.mcap |
| SIM-VEHICLE-CONTACT | S3b-e-VP-5-13fa67ec36ea | VP-5 | 1 | 16.6 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S3b-e-VP-5-13fa67ec36ea_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-0-11a9fda3b0fd | VP-0 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-0-11a9fda3b0fd_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-1-dda8d6d3ed48 | VP-1 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-1-dda8d6d3ed48_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-5-e519da6ddd26 | VP-5 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-5-e519da6ddd26_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-b-VP-0-b7e1b1e9d2c2 | VP-0 | 1 | 8.428 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-b-VP-0-b7e1b1e9d2c2_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-b-VP-1-22e895632e9b | VP-1 | 1 | 8.427 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-b-VP-1-22e895632e9b_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-b-VP-5-42f0ddd9d6a3 | VP-5 | 1 | 8.424 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-b-VP-5-42f0ddd9d6a3_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-f-VP-0-2767c409f46e | VP-0 | 1 | 8.899 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-f-VP-0-2767c409f46e_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-f-VP-1-a7c0903cc2b6 | VP-1 | 1 | 8.899 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-f-VP-1-a7c0903cc2b6_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-f-VP-5-327dad0bae98 | VP-5 | 1 | 8.898 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-f-VP-5-327dad0bae98_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-0-202a396ef097 | VP-0 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-0-202a396ef097_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-0-1dd28fe19c5b | VP-0 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-0-1dd28fe19c5b_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-1-e6ee8148d94f | VP-1 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-1-e6ee8148d94f_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8b-a-VP-5-520134203472 | VP-5 | 1 | 12.98 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8b-a-VP-5-520134203472_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8c-c-VP-5-2da48d4f050d | VP-5 | 1 | 4.489 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8c-c-VP-5-2da48d4f050d_seed1.mcap |
| SIM-VEHICLE-CONTACT | S8c-d-VP-5-56c99f7b89f6 | VP-5 | 1 | 4.487 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/S8c-d-VP-5-56c99f7b89f6_seed1.mcap |
| SIM-VEHICLE-CONTACT | F20-a-S8b_at_elk_activep0-VP-3-514c9aaa4cf0 | VP-3 | 1 | 7.805 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/F20-a-S8b_at_elk_activep0-VP-3-514c9aaa4cf0_seed1.mcap |
| SIM-VEHICLE-CONTACT | F20-a-S21a_at_elk_activep0-VP-5-d3db641c55fe | VP-5 | 1 | 7.773 | Thân xe thử chạm phương tiện khác | build/benchmark/regression-QP-41ec63f/suite/mcap/F20-a-S21a_at_elk_activep0-VP-5-d3db641c55fe_seed1.mcap |

## Trượt ngoài phạm vi chấm của ca (thông tin, không tính vào kết luận)

| Mức | Requirement | Ca | Seed | Giá trị | Ngưỡng |
|---|---|---|---|---|---|
| MINOR | PP-SWR-071 | S1b-a-VP-0-c7404a73eb56 | 1 | 1.866 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-df4faf423298 | 1 | 1.749 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-b5ad4c84dec1 | 1 | 1.791 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-0-74093941d0e2 | 1 | 1.458 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-1-edc77728a897 | 1 | 1.536 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-5-3ed02584a4b0 | 1 | 1.435 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-0-5a25651bbb89 | 1 | 1.902 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-1-36133639793a | 1 | 1.772 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-5-bb2156127552 | 1 | 1.806 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-0-ac7abe9fb75a | 1 | 1.792 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-1-ebeb5c3d2f06 | 1 | 1.836 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-5-386c875f9855 | 1 | 1.863 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-0-effff41e1a6d | 1 | 1.75 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-1-7cda555f20d9 | 1 | 1.79 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-5-31ee7b79d4ae | 1 | 1.807 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-0-acc5039778ff | 1 | 0.8267 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-1-1606e28a4b53 | 1 | 0.7702 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-5-30adf7bd7029 | 1 | 0.8422 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-c4b88838b254 | 1 | 1.136 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-1fe61772c0da | 1 | 2.786 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-693b15015bfa | 1 | 1.964 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-2cdcd516cdc0 | 1 | 1.755 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-e943a9a8b593 | 1 | 1.755 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-faf0b71c9ee2 | 1 | 1.755 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-61a3e032349f | 1 | 1.863 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-fdaf9c642e57 | 1 | 1.458 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-ee426779b76a | 1 | 1.785 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-767416b691d2 | 1 | 1.787 | <= 0.1 |
| MINOR | PP-SWR-062 | S6-c-VP-5-c9c129cfa590 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-061 | S8-late-VP-0-55605f89ed28 | 1 | 30.37 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-0-55605f89ed28 | 1 | 21.82 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-0-55605f89ed28 | 1 | 27.2 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-1-60daa0ec84e8 | 1 | 30.73 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-1-60daa0ec84e8 | 1 | 22.15 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-1-60daa0ec84e8 | 1 | 27.74 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-5-1458821f44ca | 1 | 31.62 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-5-1458821f44ca | 1 | 23.73 | <= 1 |
| BLOCKER | PP-SWR-061 | S8-late-VP-5-1458821f44ca | 1 | 30.29 | <= 1 |
| MINOR | PP-SWR-062 | S8-late-VP-5-1458821f44ca | 1 | 3 | = 0 |
| MINOR | PP-SWR-062 | S3b-b-VP-5-c36735f60376 | 1 | 1 | = 0 |
| MINOR | PP-SWR-055 | S3b-d-VP-5-befbcf67d7a8 | 1 | 0 | > 0 |
| MINOR | PP-SWR-058 | S3b-d-VP-5-befbcf67d7a8 | 1 | 0 | > 0 |
| MINOR | PP-SWR-062 | S3b-d-VP-5-befbcf67d7a8 | 1 | 2 | = 0 |
| MINOR | PP-SWR-055 | S6b-e-VP-0-dbd2eb44f5f7 | 1 | -0.5507 | > 0 |
| BLOCKER | PP-SWR-056 | S6b-e-VP-0-dbd2eb44f5f7 | 1 | 0.5507 | <= 0.02 |
| MINOR | PP-SWR-066 | S6b-e-VP-0-dbd2eb44f5f7 | 1 | 0.6291 | <= 0.12 |
| MINOR | PP-SWR-066 | S6b-e-VP-0-dbd2eb44f5f7 | 1 | 0.0497 | >= 0.08 |
| MINOR | PP-SWR-055 | S6b-e-VP-1-b746142a32a2 | 1 | -0.4968 | > 0 |
| BLOCKER | PP-SWR-056 | S6b-e-VP-1-b746142a32a2 | 1 | 0.4968 | <= 0.02 |
| MINOR | PP-SWR-058 | S6b-e-VP-1-b746142a32a2 | 1 | -0.1536 | > 0 |
| MINOR | PP-SWR-066 | S6b-e-VP-1-b746142a32a2 | 1 | 0.5974 | <= 0.12 |
| MINOR | PP-SWR-066 | S6b-e-VP-1-b746142a32a2 | 1 | -0.1536 | >= 0.08 |
| MINOR | PP-SWR-032 | S9-a-VP-0-4e29171de982 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S9-a-VP-1-a6f03b9f2929 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 2 | 1 | <= 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-8588c1885ba1 | 1 | -0.5478 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-8588c1885ba1 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-176 | S30-e-VP-1-65a47205fc20 | 1 | 3 | = 0 |
| MINOR | PP-SWR-170 | S30-k-VP-0-36114049e484 | 1 | 1 | = 0 |
| MINOR | PP-SWR-170 | S30-k-VP-5-78a81669fb12 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-c-VP-5-a519eb1c464e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-d-VP-5-b2c06f8cf0b3 | 1 | 1 | = 0 |
| MINOR | PP-SWR-066 | S38-d-VP-0-8e342c927eba | 1 | 0.1443 | <= 0.12 |
| MINOR | PP-SWR-066 | S38-d-VP-5-9592b500e793 | 1 | 0.1538 | <= 0.12 |
| MINOR | PP-SWR-062 | S38-d-VP-5-9592b500e793 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-073 | S42-d-VP-0-838acbc3434b | 1 | 1 | = 0 |
| MINOR | PP-SWR-054 | S42-d-VP-0-838acbc3434b | 1 | 333 | = 0 |
| BLOCKER | PP-SWR-073 | S42-d-VP-1-02d72d0a80d7 | 1 | 1 | = 0 |
| MINOR | PP-SWR-054 | S42-d-VP-1-02d72d0a80d7 | 1 | 333 | = 0 |
| BLOCKER | PP-SWR-073 | S42-d-VP-5-55725be053d1 | 1 | 1 | = 0 |
| MINOR | PP-SWR-054 | S42-d-VP-5-55725be053d1 | 1 | 333 | = 0 |
| MINOR | PP-SWR-062 | S42-d-VP-5-55725be053d1 | 1 | 3 | = 0 |
| MINOR | PP-SWR-147 | S44-f-VP-0-2317b86a332c | 1 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-f-VP-0-2317b86a332c | 1 | 18 | = 0 |
| MINOR | PP-SWR-147 | S44-f-VP-0-2317b86a332c | 2 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-f-VP-0-2317b86a332c | 2 | 22 | = 0 |
| MINOR | PP-SWR-147 | S44-f-VP-1-19d77cd83ecb | 1 | 2 | = 0 |
| MINOR | PP-SWR-054 | S44-f-VP-1-19d77cd83ecb | 1 | 26 | = 0 |
| MINOR | PP-SWR-147 | S44-f-VP-1-19d77cd83ecb | 2 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-f-VP-1-19d77cd83ecb | 2 | 22 | = 0 |
| MINOR | PP-SWR-147 | S44-f-VP-5-c7b3a8889911 | 1 | 6 | = 0 |
| MINOR | PP-SWR-054 | S44-f-VP-5-c7b3a8889911 | 1 | 24 | = 0 |
| MINOR | PP-SWR-062 | S44-f-VP-5-c7b3a8889911 | 1 | 2 | = 0 |
| MINOR | PP-SWR-147 | S44-f-VP-5-c7b3a8889911 | 2 | 6 | = 0 |
| MINOR | PP-SWR-062 | S44-f-VP-5-c7b3a8889911 | 2 | 1 | = 0 |
| MINOR | PP-SWR-147 | S44-g-VP-0-ccca4959a16b | 1 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-g-VP-0-ccca4959a16b | 1 | 4 | = 0 |
| MINOR | PP-SWR-147 | S44-g-VP-0-ccca4959a16b | 2 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-g-VP-0-ccca4959a16b | 2 | 4 | = 0 |
| MINOR | PP-SWR-147 | S44-g-VP-1-4f54431c6c0f | 1 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-g-VP-1-4f54431c6c0f | 1 | 4 | = 0 |
| MINOR | PP-SWR-147 | S44-g-VP-1-4f54431c6c0f | 2 | 8 | = 0 |
| MINOR | PP-SWR-054 | S44-g-VP-1-4f54431c6c0f | 2 | 8 | = 0 |
| MINOR | PP-SWR-147 | S44-g-VP-5-c19fe0427555 | 1 | 2 | = 0 |
| MINOR | PP-SWR-054 | S44-g-VP-5-c19fe0427555 | 1 | 2 | = 0 |
| MINOR | PP-SWR-062 | S44-g-VP-5-c19fe0427555 | 1 | 2 | = 0 |
| MINOR | PP-SWR-147 | S44-g-VP-5-c19fe0427555 | 2 | 4 | = 0 |
| MINOR | PP-SWR-054 | S44-g-VP-5-c19fe0427555 | 2 | 4 | = 0 |
| MINOR | PP-SWR-062 | S44-g-VP-5-c19fe0427555 | 2 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F16-a-S1c-VP-0-49861cebaa50 | 1 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | F16-a-S1c-VP-1-74bc33513d4b | 1 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | F16-a-S1c-VP-5-19bfd3041f1a | 1 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1c-VP-0-4e588513bea4 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1c-VP-1-285001a71872 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1c-VP-5-c47f76be29dd | 1 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S6a_at_elk_activep0-VP-3-52675c3e6c3c | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S6a_at_elk_activep0.2-VP-4-dc3d2534eb21 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S6a_at_elk_activep0-VP-5-1f2b58500041 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S6a_at_elk_activep0.2-VP-0-96de78d7df27 | 2 | 2 | = 0 |
| BLOCKER | PP-SWR-047 | F26-d-S6a_at_elk_activep0-VP-3-64204eae0e75 | 1 | 8 | = 0 |
| BLOCKER | PP-SWR-047 | F26-d-S6a_at_elk_activep0.2-VP-4-5952eee162ae | 1 | 8 | = 0 |
| BLOCKER | PP-SWR-047 | F26-e-S6a_at_elk_activep0-VP-5-9f9e69e64eed | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-e-S6a_at_elk_activep0.2-VP-0-10fce0c994c2 | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-g-S6a_at_elk_activep0-VP-3-f7500d52d79e | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-g-S6a_at_elk_activep0.2-VP-4-7031a8f3870b | 1 | 40 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20d_at_elk_activep0-VP-1-425395e68fff | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20d_at_elk_activep0.2-VP-2-d4f8bedce10f | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20d_at_elk_activep0-VP-3-5dc4cbb43bfd | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20d_at_elk_activep0.2-VP-4-d2e7de4fc680 | 2 | 2 | = 0 |
| BLOCKER | PP-SWR-047 | F26-d-S20d_at_elk_activep0-VP-1-4b9de9e69d00 | 1 | 8 | = 0 |
| BLOCKER | PP-SWR-047 | F26-d-S20d_at_elk_activep0.2-VP-2-240af6e775c3 | 1 | 8 | = 0 |
| BLOCKER | PP-SWR-047 | F26-e-S20d_at_elk_activep0-VP-3-a87aab62dd21 | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-e-S20d_at_elk_activep0.2-VP-4-2c96a0b9a87e | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-g-S20d_at_elk_activep0-VP-1-aef973906895 | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-g-S20d_at_elk_activep0.2-VP-2-fb18bc89e5ea | 1 | 40 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20e_at_elk_activep0-VP-5-201268920f62 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20e_at_elk_activep0.2-VP-0-239c40f0ff2c | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20e_at_elk_activep0-VP-1-f3e13cf9afc7 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20e_at_elk_activep0.2-VP-2-fdc6da87be67 | 2 | 2 | = 0 |
| BLOCKER | PP-SWR-047 | F26-d-S20e_at_elk_activep0-VP-5-db5015b403d7 | 1 | 8 | = 0 |
| BLOCKER | PP-SWR-047 | F26-d-S20e_at_elk_activep0.2-VP-0-504c801d4520 | 1 | 8 | = 0 |
| BLOCKER | PP-SWR-047 | F26-e-S20e_at_elk_activep0-VP-1-092485d1ceea | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-e-S20e_at_elk_activep0.2-VP-2-ba29deba1f02 | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-g-S20e_at_elk_activep0-VP-5-21266f6d8345 | 1 | 40 | = 0 |
| BLOCKER | PP-SWR-047 | F26-g-S20e_at_elk_activep0.2-VP-0-874b3652fcd8 | 1 | 40 | = 0 |
| MINOR | PP-SWR-147 | F01-c-S6a_at_elk_activep0-VP-3-824754f47547 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F01-c-S6a_at_elk_activep0.2-VP-4-c6a85a2b9b23 | 2 | 2 | = 0 |
| MINOR | PP-SWR-032 | F01-c-S7b_at_elk_activep0.2-VP-0-94baa2f43de7 | 2 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0-VP-1-87b050895013 | 2 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0.2-VP-2-cc5346389a39 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0.2-VP-2-cc5346389a39 | 2 | 1 | <= 0 |

## Bộ theo khía cạnh

| Bộ | Khía cạnh | Lần chạy | Kết luận | BLOCKER | MAJOR | MINOR |
|---|---|---|---|---|---|---|
| B0 | Conformance | — | Đạt C1, C2; Tích hợp được | — | — | — |
| B1 | Nominal | 737 | Không đạt | 4 | 0 | 12 |
| B2 | Regulatory | 458 | Không đạt | 3 | 0 | 7 |
| B3 | Performance limit | 367 | Không đạt | 11 | 0 | 4 |
| B4 | Robustness | 804 | Không đạt | 8 | 0 | 15 |
| B5 | Degradation and refusal | 286 | Không đạt | 15 | 0 | 0 |
| B6 | Comfort | 737 | Không đạt | 4 | 0 | 12 |
| B7 | Flexibility | 635 | Đạt trong phạm vi đã thử | 0 | 0 | 9 |
| B8 | Compute | 1908 | Không đạt | 23 | 0 | 31 |

## Số lần chạy

```json
{
 "planned": 1908,
 "executed": 1908,
 "failed": 54,
 "failed_out_of_scope": 105,
 "errors": 0,
 "execution_faults": 0,
 "not_judged": 1,
 "system_failed": 21,
 "partial": false
}
```

## Flexibility

Cùng bản build và bộ calibration trên mọi profile (mục 8.3). Ô là giá trị xấu nhất của profile trên các ca chạy đủ mọi profile; **đậm** là profile tệ nhất của chỉ số. Bộ chạy là B7. Tỉ lệ đạt requirement: số requirement không trượt ở lần chạy nào của profile, chia số requirement được chấm trên profile đó.

| Profile | Lần chạy | Tỉ lệ đạt requirement | Requirement trượt | PP-SWR-002 a_y thêm vào lớn nhất khi đưa về giữa | PP-SWR-004 Jerk ngang RMS của path 0–1 s khi HWA lái | PP-SWR-004 Jerk ngang lớn nhất của path khi HWA lái (trung bình 0,5 s) | PP-SWR-004 Tốc độ quay vô lăng RMS khi HWA lái, vòng kín | PP-SWR-050 Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất | PP-SWR-053 Thời gian đưa xe về giữa (lệch ≤ 0,1 m) | PP-SWR-057 Khoảng cách ngang nhỏ nhất từ thân xe tới xe lớn khi ngang hàng | PP-SWR-059 Thời gian từ lúc hết ngang hàng tới lúc lệch ≤ 0,1 m | PP-SWR-081 Thời lượng path LKA tới COMPLETED | PP-SWR-082 Thời lượng path ELK tới COMPLETED | PP-SWR-087 DTLE LKA nhỏ nhất |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VP-0 | 174 | 100.0% | — | 0.417 | 0.407 | 1.49 | 0.0735 | **0.507** | 2.96 | 0.595 | 1.7 | **5.47** | **5.1** | **-1.03** |
| VP-1 | 135 | 97.3% | PP-SWR-032 | 0.417 | 0.393 | **1.5** | 0.0762 | 0.5 | **3.04** | 0.565 | 1.67 | 5.4 | 5.08 | 0.0445 |
| VP-2 | 64 | 100.0% | — | 0.419 | 0.404 | 1.5 | 0.074 | 0.504 | 2.95 | 0.49 | 1.72 | 4.85 | 4.95 | 0.0489 |
| VP-3 | 65 | 97.2% | PP-SWR-032 | 0.514 | 0.408 | 1.49 | 0.0734 | 0.491 | 2.65 | 0.44 | **1.77** | 4.83 | 4.77 | 0.0196 |
| VP-4 | 65 | 97.2% | PP-SWR-032 | **0.564** | **0.413** | 1.49 | **0.0819** | 0.488 | 2.47 | 0.418 | 1.77 | 4.8 | 4.4 | 0.0199 |
| VP-5 | 132 | 94.7% | PP-SWR-032, PP-SWR-090 | 0.0899 | 0.413 | 1.49 | 0.0594 | 0.2 | 1.85 | **0.295** | 1.75 | 4.5 | 4.12 | 0.0199 |

| Chỉ số | Độ chênh lớn nhất giữa profile | Độ chênh nhỏ nhất | Profile tệ nhất |
|---|---|---|---|
| PP-SWR-002 a_y thêm vào lớn nhất khi đưa về giữa | 0.564 | 0 | VP-4 |
| PP-SWR-004 Jerk ngang RMS của path 0–1 s khi HWA lái | 0.0546 | 2.48e-06 | VP-4 |
| PP-SWR-004 Jerk ngang lớn nhất của path khi HWA lái (trung bình 0,5 s) | 0.194 | 0 | VP-1 |
| PP-SWR-004 Tốc độ quay vô lăng RMS khi HWA lái, vòng kín | 0.0387 | 0.000872 | VP-4 |
| PP-SWR-050 Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất | 0.507 | 0 | VP-0 |
| PP-SWR-053 Thời gian đưa xe về giữa (lệch ≤ 0,1 m) | 0.57 | 0 | VP-1 |
| PP-SWR-057 Khoảng cách ngang nhỏ nhất từ thân xe tới xe lớn khi ngang hàng | 0.301 | 0.293 | VP-5 |
| PP-SWR-059 Thời gian từ lúc hết ngang hàng tới lúc lệch ≤ 0,1 m | 1.77 | 0 | VP-3 |
| PP-SWR-081 Thời lượng path LKA tới COMPLETED | 1.3 | 0.825 | VP-0 |
| PP-SWR-082 Thời lượng path ELK tới COMPLETED | 1.38 | 0.175 | VP-0 |
| PP-SWR-087 DTLE LKA nhỏ nhất | 1.12 | 0.00355 | VP-0 |

Requirement đạt 100 % trên mọi profile: không (VP-1, VP-3, VP-4, VP-5)

## Thời gian tính

1408686 chu kỳ. p95 ≤ 1.26 ms, p99 ≤ 2 ms (cận trên của bin), lớn nhất 367 ms. Đo trên máy chạy SIL, gồm adapter; không khẳng định thời gian trên ECU (mục 9.1).

![Thời gian tính](figures/compute.png)

## DTLE theo v_lat

| Kịch bản | v_lat [m/s] | DTLE nhỏ nhất [m] |
|---|---|---|
| S4 | 0 | 0.0486 |
| S4 | 0.2 | -1.03 |
| S4 | 0.3 | 0.122 |
| S4 | 0.4 | 0.0452 |
| S4 | 0.5 | 0.205 |
| S4 | 0.6 | -1.02 |
| S4b | 0.2 | 0.0796 |
| S4b | 0.3 | 0.0461 |
| S4b | 0.6 | 0.238 |
| S5 | 0.2 | -1.03 |
| S5 | 0.3 | 0.0243 |
| S5 | 0.4 | 0.0164 |
| S5 | 0.5 | 0.0181 |
| S5 | 0.6 | -1.04 |
| S6 | 0.2 | 0.0233 |
| S6 | 0.3 | 0.025 |
| S6 | 0.4 | 0.017 |
| S6 | 0.5 | 0.0191 |
| S6 | 0.6 | 0.0173 |
| S7 | 0.2 | -1.03 |
| S7 | 0.3 | 0.12 |
| S7 | 0.4 | -1.03 |
| S7 | 0.5 | 0.2 |
| S7 | 0.6 | 0.133 |
| S8 | 0.2 | 0.0796 |
| S8 | 0.3 | 0.12 |
| S8 | 0.4 | 0.159 |
| S8 | 0.5 | 0.199 |
| S8 | 0.6 | 0.134 |
| S8 | 0.7 | 0.196 |
| S8b | 0.5 | -0.352 |
| S8c | 0.4 | 0.242 |

![DTLE theo v_lat](figures/dtle_v_lat.png)
