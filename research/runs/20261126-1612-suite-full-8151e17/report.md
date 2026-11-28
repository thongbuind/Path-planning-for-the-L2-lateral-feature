# Kết luận: Không đạt

- Planner: pp_lcc 0.3.0 commit 8151e1782027 calibration 9639a9e96d39 t7 quintic_duration (c25c1f02921b) / pp_lkaelk 0.3.0 commit 8151e1782027 calibration 9639a9e96d39 (9cb868af8e4c)
- Simulator: commit 8151e17-dirty (simulator và bên chấm), behavior_checksum/2, run_bundle/1; chưa model nào trong 9 model được validation với dữ liệu thật (Simulation Handbook mục 9, 15)
- Tích hợp được: có
- Đã chạy: 7322 lần chạy; trượt BLOCKER 137, MAJOR 0, MINOR 433; 4 ca không được chấm
- Kết luận chỉ đúng trong phạm vi đã thử, không phải bằng chứng an toàn (Software Qualification Test Specification 3).
- LCC lái quá tốc độ theo tầm nhìn (Software Qualification Test Specification 4.7): 534 lần chạy; 3 lỗi trượt nằm trong các lần đó.

## Trượt BLOCKER

| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | Quá tầm nhìn | Chi tiết | MCAP |
|---|---|---|---|---|---|---|---|---|---|---|
| PP-SWR-051 | SG-01 | F22-a-S1c-VP-0-c130668ad1bd | VP-0 | 1 | — | -0.9811 | >= 0 | 3% | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F22-a-S1c-VP-0-c130668ad1bd_seed1.mcap |
| PP-SWR-051 | SG-01 | F22-a-S1c-VP-1-933b966bbe0e | VP-1 | 1 | — | -1.001 | >= 0 | 3% | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F22-a-S1c-VP-1-933b966bbe0e_seed1.mcap |
| PP-SWR-051 | SG-01 | F27-d-S1a-VP-5-74b9ae259a38 | VP-5 | 1 | — | -0.06692 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F27-d-S1a-VP-5-74b9ae259a38_seed1.mcap |
| PP-SWR-051 | SG-01 | F27-d-S1c-VP-5-da1214451301 | VP-5 | 1 | — | -0.0494 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F27-d-S1c-VP-5-da1214451301_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-c-VP-0-8a519653b6e7 | VP-0 | 1 | — | -0.1975 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-c-VP-0-8a519653b6e7_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-c-VP-1-d75f33c227c3 | VP-1 | 1 | — | -0.2146 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-c-VP-1-d75f33c227c3_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-c-VP-2-e50cb8788c19 | VP-2 | 1 | — | -0.2995 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-c-VP-2-e50cb8788c19_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-c-VP-3-c21d96bf99e0 | VP-3 | 1 | — | -0.3534 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-c-VP-3-c21d96bf99e0_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-c-VP-4-39edad266b48 | VP-4 | 1 | — | -0.379 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-c-VP-4-39edad266b48_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-c-VP-5-4d6e1747649b | VP-5 | 1 | — | -0.502 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-c-VP-5-4d6e1747649b_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-f-VP-0-11c699e63f57 | VP-0 | 1 | — | -0.0974 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-f-VP-0-11c699e63f57_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-f-VP-1-8125d7565fcc | VP-1 | 1 | — | -0.1054 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-f-VP-1-8125d7565fcc_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-f-VP-2-eebb46aaa1e9 | VP-2 | 1 | — | -0.1982 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-f-VP-2-eebb46aaa1e9_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-f-VP-3-bcc376506802 | VP-3 | 1 | — | -0.2536 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-f-VP-3-bcc376506802_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-f-VP-4-6f5121967942 | VP-4 | 1 | — | -0.2804 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-f-VP-4-6f5121967942_seed1.mcap |
| PP-SWR-051 | SG-01 | S29-f-VP-5-2d2a7bc7624e | VP-5 | 1 | — | -0.4034 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S29-f-VP-5-2d2a7bc7624e_seed1.mcap |
| PP-SWR-051 | SG-01 | S30-e-VP-3-e070e2b8362e | VP-3 | 1 | — | -0.1697 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-e-VP-3-e070e2b8362e_seed1.mcap |
| PP-SWR-051 | SG-01 | S30-e-VP-4-c7e0a13cbf71 | VP-4 | 1 | — | -0.9526 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-e-VP-4-c7e0a13cbf71_seed1.mcap |
| PP-SWR-051 | SG-01 | S30-e-VP-5-5fd29fc34ea9 | VP-5 | 1 | — | -1.359 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-e-VP-5-5fd29fc34ea9_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-c-VP-0-4811e7605156 | VP-0 | 1 | — | -0.4145 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-c-VP-0-4811e7605156_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-c-VP-1-a07659bc624a | VP-1 | 1 | — | -0.5677 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-c-VP-1-a07659bc624a_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-c-VP-2-938cd6626223 | VP-2 | 1 | — | -0.5288 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-c-VP-2-938cd6626223_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-c-VP-3-68909a4ff3d4 | VP-3 | 1 | — | -0.589 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-c-VP-3-68909a4ff3d4_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-c-VP-4-5651d5c2556d | VP-4 | 1 | — | -0.5693 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-c-VP-4-5651d5c2556d_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-c-VP-5-4f318eee6d91 | VP-5 | 1 | — | -0.6923 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-c-VP-5-4f318eee6d91_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-d-VP-0-d1da29dfca7b | VP-0 | 1 | — | -1.218 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-d-VP-0-d1da29dfca7b_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-d-VP-1-7dc18b198cb8 | VP-1 | 1 | — | -1.059 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-d-VP-1-7dc18b198cb8_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-d-VP-2-46b726a26835 | VP-2 | 1 | — | -1.065 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-d-VP-2-46b726a26835_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-d-VP-3-bd351b1741ad | VP-3 | 1 | — | -1.375 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-d-VP-3-bd351b1741ad_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-d-VP-4-dc4815aaf455 | VP-4 | 1 | — | -1.389 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-d-VP-4-dc4815aaf455_seed1.mcap |
| PP-SWR-051 | SG-01 | S41-d-VP-5-5de60c1b26a9 | VP-5 | 1 | — | -1.512 | >= 0 | — | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S41-d-VP-5-5de60c1b26a9_seed1.mcap |
| PP-SWR-085 | SG-01 | F20-a-S6a_at_elk_activep0-VP-3-3e3164786ba0 | VP-3 | 1 | — | -0.9988 | >= 0 | — | DLC phía đối diện qua bàn giao EPS [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F20-a-S6a_at_elk_activep0-VP-3-3e3164786ba0_seed1.mcap |
| PP-SWR-086 | SG-03 | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | -0.3384 | >= -0.3 | — | DTLE vạch nhỏ nhất [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-094 | SG-01 | F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba | VP-2 | 1 | — | 0.361 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba_seed1.mcap |
| PP-SWR-094 | SG-01 | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | 0.458 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-094 | SG-01 | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | 0.5588 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-094 | SG-01 | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | 0.6387 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-094 | SG-01 | F06-d-S4a_at_lka_activep0.2-VP-5-66f120bb4241 | VP-5 | 1 | — | 0.1585 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F06-d-S4a_at_lka_activep0.2-VP-5-66f120bb4241_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-e-S20d_at_elk_activep0.2-VP-2-63f920bb5a7a | VP-2 | 1 | — | 0.1877 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-e-S20d_at_elk_activep0.2-VP-2-63f920bb5a7a_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-e-S20e_at_elk_activep0.2-VP-0-b1a241a739ab | VP-0 | 1 | — | 0.1688 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-e-S20e_at_elk_activep0.2-VP-0-b1a241a739ab_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-f-S20d_at_elk_activep0-VP-3-e2940108e01f | VP-3 | 1 | — | 0.2222 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20d_at_elk_activep0-VP-3-e2940108e01f_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-f-S20d_at_elk_activep0.2-VP-4-ada58e401929 | VP-4 | 1 | — | 0.26 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20d_at_elk_activep0.2-VP-4-ada58e401929_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-f-S20e_at_elk_activep0-VP-1-9795817b2d7a | VP-1 | 1 | — | 0.3803 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20e_at_elk_activep0-VP-1-9795817b2d7a_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-f-S20e_at_elk_activep0.2-VP-2-af6ac13eab3f | VP-2 | 1 | — | 0.3994 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20e_at_elk_activep0.2-VP-2-af6ac13eab3f_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-f-S6a_at_elk_activep0-VP-5-db23c5dbefc5 | VP-5 | 1 | — | 0.2291 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S6a_at_elk_activep0-VP-5-db23c5dbefc5_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-f-S6a_at_elk_activep0.2-VP-0-055707d4cba4 | VP-0 | 1 | — | 0.241 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S6a_at_elk_activep0.2-VP-0-055707d4cba4_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S20d_at_elk_activep0-VP-1-44cf71555450 | VP-1 | 1 | — | 0.1733 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-h-S20d_at_elk_activep0-VP-1-44cf71555450_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S20d_at_elk_activep0.2-VP-2-f77492141634 | VP-2 | 1 | — | 0.1618 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-h-S20d_at_elk_activep0.2-VP-2-f77492141634_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S6a_at_elk_activep0-VP-3-232cb771bbda | VP-3 | 1 | — | 0.1149 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-h-S6a_at_elk_activep0-VP-3-232cb771bbda_seed1.mcap |
| PP-SWR-094 | SG-01 | F26-h-S6a_at_elk_activep0.2-VP-4-7d58cf8a81d3 | VP-4 | 1 | — | 0.1117 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-h-S6a_at_elk_activep0.2-VP-4-7d58cf8a81d3_seed1.mcap |
| PP-SWR-094 | SG-01 | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 2 | — | 0.1015 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed2.mcap |
| PP-SWR-094 | SG-01 | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 5 | — | 0.111 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed5.mcap |
| PP-SWR-094 | SG-01 | G01-S4c-VP-1-d9c02f4d85c9 | VP-1 | 5 | — | 0.1067 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-1-d9c02f4d85c9_seed5.mcap |
| PP-SWR-094 | SG-01 | G01-S4c-VP-2-19b08e51426b | VP-2 | 5 | — | 0.1031 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed5.mcap |
| PP-SWR-094 | SG-01 | S12-c-VP-2-dcd8acfe5043 | VP-2 | 3 | — | 0.1351 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-c-VP-2-dcd8acfe5043_seed3.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-1-32e05ce9da2f | VP-1 | 4 | — | 0.17 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed4.mcap |
| PP-SWR-094 | SG-01 | S31-ldc-ptw-oncoming-100-3-VP-0-a4a5249f00e8 | VP-0 | 1 | — | 0.1305 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S31-ldc-ptw-oncoming-100-3-VP-0-a4a5249f00e8_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-c-VP-0-0f36a9712d0a | VP-0 | 1 | — | 0.1305 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-c-VP-0-0f36a9712d0a_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-intentional-80-4-VP-0-2298078d99e7 | VP-0 | 1 | — | 0.1293 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-intentional-80-4-VP-0-2298078d99e7_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-intentional-90-4-VP-0-c495d0ac266e | VP-0 | 1 | — | 0.1611 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-intentional-90-4-VP-0-c495d0ac266e_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-intentional-90-4-VP-1-b1b147621be4 | VP-1 | 1 | — | 0.1107 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-intentional-90-4-VP-1-b1b147621be4_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-intentional-90-4-VP-2-bb2735e0c687 | VP-2 | 1 | — | 0.1253 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-intentional-90-4-VP-2-bb2735e0c687_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-100-2-VP-1-68aa08167095 | VP-1 | 1 | — | 0.1019 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-2-VP-1-68aa08167095_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-100-2-VP-2-aa74751b05b3 | VP-2 | 1 | — | 0.1153 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-2-VP-2-aa74751b05b3_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-100-7-VP-0-806159e54e97 | VP-0 | 1 | — | 0.147 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-0-806159e54e97_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-100-7-VP-2-257443cc17d0 | VP-2 | 1 | — | 0.1299 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-2-257443cc17d0_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-100-7-VP-3-b0df4151811b | VP-3 | 1 | — | 0.1262 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-3-b0df4151811b_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-100-7-VP-4-76dce2c2b4f4 | VP-4 | 1 | — | 0.129 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-4-76dce2c2b4f4_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-2-VP-1-51c5508d5dd3 | VP-1 | 1 | — | 0.122 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-2-VP-1-51c5508d5dd3_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-2-VP-2-9cb761d3ca05 | VP-2 | 1 | — | 0.1386 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-2-VP-2-9cb761d3ca05_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-2-VP-3-90a4d50cea7e | VP-3 | 1 | — | 0.1328 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-2-VP-3-90a4d50cea7e_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-2-VP-4-defa196bea51 | VP-4 | 1 | — | 0.1338 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-2-VP-4-defa196bea51_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-3-VP-0-80976bfa5551 | VP-0 | 1 | — | 0.1155 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-3-VP-0-80976bfa5551_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-6-VP-0-ce83504cf6ca | VP-0 | 1 | — | 0.1325 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-6-VP-0-ce83504cf6ca_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-7-VP-0-8814deb76cea | VP-0 | 1 | — | 0.1673 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-7-VP-0-8814deb76cea_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-7-VP-2-71a5d55372ab | VP-2 | 1 | — | 0.1526 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-7-VP-2-71a5d55372ab_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-7-VP-3-c549f846bc7e | VP-3 | 1 | — | 0.1487 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-7-VP-3-c549f846bc7e_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-110-7-VP-4-cae5f392463d | VP-4 | 1 | — | 0.152 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-7-VP-4-cae5f392463d_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-2-VP-1-a78257cbd80a | VP-1 | 1 | — | 0.1429 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-2-VP-1-a78257cbd80a_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-2-VP-2-0823af1913c2 | VP-2 | 1 | — | 0.1584 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-2-VP-2-0823af1913c2_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-2-VP-3-a48d861eae67 | VP-3 | 1 | — | 0.1521 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-2-VP-3-a48d861eae67_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-2-VP-4-e6c98de76a20 | VP-4 | 1 | — | 0.1535 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-2-VP-4-e6c98de76a20_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-2-VP-5-05afe10cf40d | VP-5 | 1 | — | 0.125 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-2-VP-5-05afe10cf40d_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-3-VP-0-5400abeb7502 | VP-0 | 1 | — | 0.1322 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-3-VP-0-5400abeb7502_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-4-VP-0-72ccc408fb17 | VP-0 | 1 | — | 0.1305 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-4-VP-0-72ccc408fb17_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-5-VP-0-4a244ed7992b | VP-0 | 1 | — | 0.1251 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-5-VP-0-4a244ed7992b_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-6-VP-0-cf253f781456 | VP-0 | 1 | — | 0.1538 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-6-VP-0-cf253f781456_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-7-VP-0-288e307b0b77 | VP-0 | 1 | — | 0.186 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-0-288e307b0b77_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-7-VP-1-3ed3fa142ba1 | VP-1 | 1 | — | 0.117 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-1-3ed3fa142ba1_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-7-VP-2-383256da9b3f | VP-2 | 1 | — | 0.1743 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-2-383256da9b3f_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-7-VP-3-1a7cc6d69c09 | VP-3 | 1 | — | 0.1703 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-3-1a7cc6d69c09_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-7-VP-4-4b8d580550b3 | VP-4 | 1 | — | 0.174 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-4-4b8d580550b3_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-120-7-VP-5-f11eedbb74fc | VP-5 | 1 | — | 0.1267 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-5-f11eedbb74fc_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-90-2-VP-0-f87740d8a5ce | VP-0 | 1 | — | 0.1267 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-90-2-VP-0-f87740d8a5ce_seed1.mcap |
| PP-SWR-094 | SG-01 | S32-ldc-ptw-overtaking-90-7-VP-0-3bc2491d15b2 | VP-0 | 1 | — | 0.1277 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-90-7-VP-0-3bc2491d15b2_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-d-VP-0-7b824e65bb55 | VP-0 | 1 | — | 0.1376 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-d-VP-0-7b824e65bb55_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-oncoming-100-3-VP-0-d48b97e7195a | VP-0 | 1 | — | 0.1181 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-oncoming-100-3-VP-0-d48b97e7195a_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-100-7-VP-0-578b41313b17 | VP-0 | 1 | — | 0.147 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-0-578b41313b17_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-100-7-VP-2-e7a0b6c169c6 | VP-2 | 1 | — | 0.1299 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-2-e7a0b6c169c6_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-100-7-VP-3-0ff8b3362cd7 | VP-3 | 1 | — | 0.1262 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-3-0ff8b3362cd7_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-100-7-VP-4-8d512f960ddc | VP-4 | 1 | — | 0.129 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-4-8d512f960ddc_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-2-VP-0-f5e7256b31ea | VP-0 | 1 | — | 0.1185 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-2-VP-0-f5e7256b31ea_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-3-VP-0-718081c72614 | VP-0 | 1 | — | 0.1155 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-3-VP-0-718081c72614_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-6-VP-0-d57747bead2b | VP-0 | 1 | — | 0.1325 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-6-VP-0-d57747bead2b_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-7-VP-0-cc0df23de5d4 | VP-0 | 1 | — | 0.1673 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-7-VP-0-cc0df23de5d4_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-7-VP-2-498edcc0d943 | VP-2 | 1 | — | 0.1526 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-7-VP-2-498edcc0d943_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-7-VP-3-76f1ddddd8cd | VP-3 | 1 | — | 0.1487 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-7-VP-3-76f1ddddd8cd_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-110-7-VP-4-fc014e14bafa | VP-4 | 1 | — | 0.152 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-7-VP-4-fc014e14bafa_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-2-VP-0-fff19a015a56 | VP-0 | 1 | — | 0.1376 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-2-VP-0-fff19a015a56_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-3-VP-0-20fc6d743989 | VP-0 | 1 | — | 0.1322 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-3-VP-0-20fc6d743989_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-4-VP-0-42a3dfa174d7 | VP-0 | 1 | — | 0.1305 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-4-VP-0-42a3dfa174d7_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-5-VP-0-f925278ffb3e | VP-0 | 1 | — | 0.1251 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-5-VP-0-f925278ffb3e_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-6-VP-0-bf74f944ec2c | VP-0 | 1 | — | 0.1538 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-6-VP-0-bf74f944ec2c_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-7-VP-0-18f345040b41 | VP-0 | 1 | — | 0.186 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-0-18f345040b41_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-7-VP-1-173d86d7b1f7 | VP-1 | 1 | — | 0.117 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-1-173d86d7b1f7_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-7-VP-2-cdaf9faf8203 | VP-2 | 1 | — | 0.1743 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-2-cdaf9faf8203_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-7-VP-3-7fb737d0abeb | VP-3 | 1 | — | 0.1703 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-3-7fb737d0abeb_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-7-VP-4-0dc02653777f | VP-4 | 1 | — | 0.174 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-4-0dc02653777f_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-120-7-VP-5-02319bbcfe23 | VP-5 | 1 | — | 0.1267 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-5-02319bbcfe23_seed1.mcap |
| PP-SWR-094 | SG-01 | S33-ldc-car-overtaking-90-7-VP-0-59f5efe317c1 | VP-0 | 1 | — | 0.1277 | <= 0.1 | — | DLC thật giảm lại lớn nhất sau khi bắt đầu hồi phục [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-90-7-VP-0-59f5efe317c1_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-2-bd94ad3ba9c6 | VP-2 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-2-bd94ad3ba9c6_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-2-e8a22583a21c | VP-2 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-2-e8a22583a21c_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-3-9f84a47d76d0 | VP-3 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-3-9f84a47d76d0_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-3-d460044470d2 | VP-3 | 1 | — | 4 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-3-d460044470d2_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-4-3d3c55def71b | VP-4 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-4-3d3c55def71b_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-4-946012ad00cd | VP-4 | 1 | — | 6 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-4-946012ad00cd_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-4-f15ec76844f5 | VP-4 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-4-f15ec76844f5_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-4-fc6d75776ee2 | VP-4 | 1 | — | 5 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-4-fc6d75776ee2_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-5-cd684727faf4 | VP-5 | 1 | — | 14 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-5-cd684727faf4_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-5-dbbe052ad3b8 | VP-5 | 1 | — | 14 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-5-dbbe052ad3b8_seed1.mcap |
| PP-SWR-171 | SG-01 | S22-a-VP-5-dd9d3f920d2c | VP-5 | 1 | — | 7 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S22-a-VP-5-dd9d3f920d2c_seed1.mcap |
| PP-SWR-171 | SG-01 | S30-k-VP-0-36114049e484 | VP-0 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-k-VP-0-36114049e484_seed1.mcap |
| PP-SWR-171 | SG-01 | S30-k-VP-2-a7ef4e956413 | VP-2 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-k-VP-2-a7ef4e956413_seed1.mcap |
| PP-SWR-171 | SG-01 | S30-k-VP-3-e2f73fec4692 | VP-3 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-k-VP-3-e2f73fec4692_seed1.mcap |
| PP-SWR-171 | SG-01 | S30-k-VP-4-c9a2b384435a | VP-4 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-k-VP-4-c9a2b384435a_seed1.mcap |
| PP-SWR-171 | SG-01 | S30-k-VP-5-78a81669fb12 | VP-5 | 1 | — | 1 | = 0 | — | Lần vào FOLLOW khi điều kiện vào không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-k-VP-5-78a81669fb12_seed1.mcap |
| PP-SWR-172 | SG-01 | S30-e-VP-1-65a47205fc20 | VP-1 | 1 | — | 3 | = 0 | — | Chu kỳ còn FOLLOW khi một điều kiện duy trì không thoả | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-e-VP-1-65a47205fc20_seed1.mcap |

## Trượt MINOR

| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | Quá tầm nhìn | Chi tiết | MCAP |
|---|---|---|---|---|---|---|---|---|---|---|
| PP-SWR-032 | — | F01-b-S5a_at_elk_activep0-VP-4-e041939a271d | VP-4 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-b-S5a_at_elk_activep0-VP-4-e041939a271d_seed2.mcap |
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0-VP-1-723b93160424 | VP-1 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S21a_at_elk_activep0-VP-1-723b93160424_seed2.mcap |
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0.2-VP-2-83b26aab02dd | VP-2 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S21a_at_elk_activep0.2-VP-2-83b26aab02dd_seed1.mcap |
| PP-SWR-032 | — | F01-c-S21a_at_elk_activep0.2-VP-2-83b26aab02dd | VP-2 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S21a_at_elk_activep0.2-VP-2-83b26aab02dd_seed2.mcap |
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0-VP-4-914355537c7d | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S4a_at_lka_activep0-VP-4-914355537c7d_seed1.mcap |
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0-VP-4-914355537c7d | VP-4 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S4a_at_lka_activep0-VP-4-914355537c7d_seed2.mcap |
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db_seed1.mcap |
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db_seed2.mcap |
| PP-SWR-032 | — | F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e_seed1.mcap |
| PP-SWR-032 | — | F01-c-S5a_at_elk_activep0.2-VP-1-5918c01cd972 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S5a_at_elk_activep0.2-VP-1-5918c01cd972_seed1.mcap |
| PP-SWR-032 | — | F10-c-S5a_at_elk_activep0-VP-2-d4185f061d25 | VP-2 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F10-c-S5a_at_elk_activep0-VP-2-d4185f061d25_seed1.mcap |
| PP-SWR-032 | — | F26-b-S20e_at_elk_activep0-VP-5-b80cb9546331 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-b-S20e_at_elk_activep0-VP-5-b80cb9546331_seed1.mcap |
| PP-SWR-032 | — | F26-b-S20e_at_elk_activep0-VP-5-b80cb9546331 | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-b-S20e_at_elk_activep0-VP-5-b80cb9546331_seed2.mcap |
| PP-SWR-032 | — | F26-d-S20e_at_elk_activep0-VP-3-c68ad42bc1f8 | VP-3 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-d-S20e_at_elk_activep0-VP-3-c68ad42bc1f8_seed1.mcap |
| PP-SWR-032 | — | F26-f-S20d_at_elk_activep0-VP-3-e2940108e01f | VP-3 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20d_at_elk_activep0-VP-3-e2940108e01f_seed1.mcap |
| PP-SWR-032 | — | F26-f-S20d_at_elk_activep0.2-VP-4-ada58e401929 | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20d_at_elk_activep0.2-VP-4-ada58e401929_seed1.mcap |
| PP-SWR-032 | — | F26-f-S20e_at_elk_activep0-VP-1-9795817b2d7a | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20e_at_elk_activep0-VP-1-9795817b2d7a_seed1.mcap |
| PP-SWR-032 | — | F26-f-S20e_at_elk_activep0.2-VP-2-af6ac13eab3f | VP-2 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S20e_at_elk_activep0.2-VP-2-af6ac13eab3f_seed1.mcap |
| PP-SWR-032 | — | F26-f-S6a_at_elk_activep0.2-VP-0-055707d4cba4 | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-f-S6a_at_elk_activep0.2-VP-0-055707d4cba4_seed1.mcap |
| PP-SWR-032 | — | F26-h-S6a_at_elk_activep0.2-VP-4-7d58cf8a81d3 | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-h-S6a_at_elk_activep0.2-VP-4-7d58cf8a81d3_seed1.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 4 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed4.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed8.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-1-d9c02f4d85c9 | VP-1 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-1-d9c02f4d85c9_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-1-d9c02f4d85c9 | VP-1 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-1-d9c02f4d85c9_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed8.mcap |
| PP-SWR-032 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed10.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-3-9991783c316d_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-3-9991783c316d_seed3.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 5 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-3-9991783c316d_seed5.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-3-9991783c316d_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-3-9991783c316d_seed10.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed3.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 5 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed5.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed10.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed3.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 4 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed4.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 5 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed5.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 6 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed6.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed8.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed10.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-0-69e53aeef11a_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-0-69e53aeef11a_seed3.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 4 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-0-69e53aeef11a_seed4.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 5 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-0-69e53aeef11a_seed5.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-0-69e53aeef11a_seed9.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 4 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed4.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 5 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed5.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed9.mcap |
| PP-SWR-032 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-2-0962daddf5bd_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 4 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-2-0962daddf5bd_seed4.mcap |
| PP-SWR-032 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 5 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-2-0962daddf5bd_seed5.mcap |
| PP-SWR-032 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-2-0962daddf5bd_seed9.mcap |
| PP-SWR-032 | — | S12-b-VP-3-984dbaa7f733 | VP-3 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-3-984dbaa7f733_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-3-984dbaa7f733 | VP-3 | 6 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-3-984dbaa7f733_seed6.mcap |
| PP-SWR-032 | — | S12-b-VP-4-a4945d3bcd67 | VP-4 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-4-a4945d3bcd67_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-4-a4945d3bcd67 | VP-4 | 6 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-4-a4945d3bcd67_seed6.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-5-2b777db332c0_seed1.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 2 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-5-2b777db332c0_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 6 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-5-2b777db332c0_seed6.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-5-2b777db332c0_seed8.mcap |
| PP-SWR-032 | — | S12-d-VP-0-aa6a4007e24f | VP-0 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-0-aa6a4007e24f_seed8.mcap |
| PP-SWR-032 | — | S12-d-VP-0-aa6a4007e24f | VP-0 | 9 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-0-aa6a4007e24f_seed9.mcap |
| PP-SWR-032 | — | S12-d-VP-2-f8db4bffd193 | VP-2 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-2-f8db4bffd193_seed3.mcap |
| PP-SWR-032 | — | S12-d-VP-2-f8db4bffd193 | VP-2 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-2-f8db4bffd193_seed8.mcap |
| PP-SWR-032 | — | S12-d-VP-2-f8db4bffd193 | VP-2 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-2-f8db4bffd193_seed10.mcap |
| PP-SWR-032 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed3.mcap |
| PP-SWR-032 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 7 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed7.mcap |
| PP-SWR-032 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed8.mcap |
| PP-SWR-032 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed10.mcap |
| PP-SWR-032 | — | S12-d-VP-4-6c8c429307ff | VP-4 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-4-6c8c429307ff_seed3.mcap |
| PP-SWR-032 | — | S12-d-VP-4-6c8c429307ff | VP-4 | 7 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-4-6c8c429307ff_seed7.mcap |
| PP-SWR-032 | — | S12-d-VP-4-6c8c429307ff | VP-4 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-4-6c8c429307ff_seed8.mcap |
| PP-SWR-032 | — | S12-d-VP-4-6c8c429307ff | VP-4 | 10 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-4-6c8c429307ff_seed10.mcap |
| PP-SWR-032 | — | S12-d-VP-5-6c4d792cde2a | VP-5 | 3 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-5-6c4d792cde2a_seed3.mcap |
| PP-SWR-032 | — | S12-d-VP-5-6c4d792cde2a | VP-5 | 8 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-5-6c4d792cde2a_seed8.mcap |
| PP-SWR-032 | — | S21-a-VP-1-5bd2796de26e | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S21-a-VP-1-5bd2796de26e_seed1.mcap |
| PP-SWR-032 | — | S21-a-VP-1-fd600900b6cb | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S21-a-VP-1-fd600900b6cb_seed1.mcap |
| PP-SWR-032 | — | S31-ldc-ptw-oncoming-100-3-VP-1-1ed5f8603594 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S31-ldc-ptw-oncoming-100-3-VP-1-1ed5f8603594_seed1.mcap |
| PP-SWR-032 | — | S31-ldc-ptw-oncoming-100-4-VP-1-8f49f5651bef | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S31-ldc-ptw-oncoming-100-4-VP-1-8f49f5651bef_seed1.mcap |
| PP-SWR-032 | — | S31-ldc-ptw-oncoming-100-4-VP-5-365040802e3a | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S31-ldc-ptw-oncoming-100-4-VP-5-365040802e3a_seed1.mcap |
| PP-SWR-032 | — | S31-ldc-ptw-oncoming-100-5-VP-5-2a61410a892e | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S31-ldc-ptw-oncoming-100-5-VP-5-2a61410a892e_seed1.mcap |
| PP-SWR-032 | — | S31-ldc-ptw-oncoming-90-3-VP-1-bef13157ffda | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S31-ldc-ptw-oncoming-90-3-VP-1-bef13157ffda_seed1.mcap |
| PP-SWR-032 | — | S32-c-VP-1-1b70ef1a3ed4 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-c-VP-1-1b70ef1a3ed4_seed1.mcap |
| PP-SWR-032 | — | S32-c-VP-5-a519eb1c464e | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-c-VP-5-a519eb1c464e_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-intentional-80-4-VP-0-2298078d99e7 | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-intentional-80-4-VP-0-2298078d99e7_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-intentional-90-4-VP-1-b1b147621be4 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-intentional-90-4-VP-1-b1b147621be4_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-2-VP-1-68aa08167095 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-2-VP-1-68aa08167095_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-2-VP-2-aa74751b05b3 | VP-2 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-2-VP-2-aa74751b05b3_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-3-VP-1-11106bbbd723 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-3-VP-1-11106bbbd723_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-3-VP-5-fb627105e136 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-3-VP-5-fb627105e136_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-4-VP-1-d49fabc96114 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-4-VP-1-d49fabc96114_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-4-VP-5-6466ecc2da5e | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-4-VP-5-6466ecc2da5e_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-5-VP-5-52f4a298cd03 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-5-VP-5-52f4a298cd03_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-7-VP-1-9f50b517aa47 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-1-9f50b517aa47_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-7-VP-3-b0df4151811b | VP-3 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-3-b0df4151811b_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-100-7-VP-4-76dce2c2b4f4 | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-100-7-VP-4-76dce2c2b4f4_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-2-VP-4-defa196bea51 | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-2-VP-4-defa196bea51_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-3-VP-0-80976bfa5551 | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-3-VP-0-80976bfa5551_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-3-VP-1-cb92eaa4e4fd | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-3-VP-1-cb92eaa4e4fd_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-3-VP-5-aad33fe67da4 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-3-VP-5-aad33fe67da4_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-4-VP-1-26385f8292d3 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-4-VP-1-26385f8292d3_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-4-VP-5-98ce8955cb7c | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-4-VP-5-98ce8955cb7c_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-5-VP-1-e57a9e4f9100 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-5-VP-1-e57a9e4f9100_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-5-VP-5-d94089f14947 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-5-VP-5-d94089f14947_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-6-VP-0-ce83504cf6ca | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-6-VP-0-ce83504cf6ca_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-110-7-VP-1-435df05e82a3 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-110-7-VP-1-435df05e82a3_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-2-VP-5-05afe10cf40d | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-2-VP-5-05afe10cf40d_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-3-VP-1-1b850bb66531 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-3-VP-1-1b850bb66531_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-3-VP-5-c70209950c74 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-3-VP-5-c70209950c74_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-4-VP-1-7e716f56b75d | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-4-VP-1-7e716f56b75d_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-4-VP-5-8e60e3fb0991 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-4-VP-5-8e60e3fb0991_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-5-VP-0-4a244ed7992b | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-5-VP-0-4a244ed7992b_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-5-VP-1-439b8bcde6dc | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-5-VP-1-439b8bcde6dc_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-6-VP-1-8131d20de672 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-6-VP-1-8131d20de672_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-120-7-VP-5-f11eedbb74fc | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-120-7-VP-5-f11eedbb74fc_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-80-2-VP-1-1654aec4c2d2 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-80-2-VP-1-1654aec4c2d2_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-80-7-VP-1-b12bbf27f7d9 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-80-7-VP-1-b12bbf27f7d9_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-90-2-VP-0-f87740d8a5ce | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-90-2-VP-0-f87740d8a5ce_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-90-2-VP-1-4dd224c13722 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-90-2-VP-1-4dd224c13722_seed1.mcap |
| PP-SWR-032 | — | S32-ldc-ptw-overtaking-90-7-VP-1-8b4bb7cd33ff | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S32-ldc-ptw-overtaking-90-7-VP-1-8b4bb7cd33ff_seed1.mcap |
| PP-SWR-032 | — | S33-d-VP-1-009898fe1650 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-d-VP-1-009898fe1650_seed1.mcap |
| PP-SWR-032 | — | S33-d-VP-5-b2c06f8cf0b3 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-d-VP-5-b2c06f8cf0b3_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-oncoming-100-3-VP-0-d48b97e7195a | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-oncoming-100-3-VP-0-d48b97e7195a_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-oncoming-100-3-VP-1-2e95089e6c80 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-oncoming-100-3-VP-1-2e95089e6c80_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-oncoming-100-4-VP-1-2c0932e06af7 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-oncoming-100-4-VP-1-2c0932e06af7_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-oncoming-100-4-VP-5-6832e6ce2da3 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-oncoming-100-4-VP-5-6832e6ce2da3_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-oncoming-100-5-VP-5-fcfdab5835b4 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-oncoming-100-5-VP-5-fcfdab5835b4_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-2-VP-1-6b46adef5a36 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-2-VP-1-6b46adef5a36_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-2-VP-5-c35e8061b085 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-2-VP-5-c35e8061b085_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-3-VP-1-da0d2108d81e | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-3-VP-1-da0d2108d81e_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-3-VP-5-501b91f96b36 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-3-VP-5-501b91f96b36_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-4-VP-1-b26172ac78a7 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-4-VP-1-b26172ac78a7_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-4-VP-5-e138334b3359 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-4-VP-5-e138334b3359_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-5-VP-5-cdef967110bb | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-5-VP-5-cdef967110bb_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-7-VP-1-8f99b23fb0da | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-1-8f99b23fb0da_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-7-VP-3-0ff8b3362cd7 | VP-3 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-3-0ff8b3362cd7_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-100-7-VP-4-8d512f960ddc | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-100-7-VP-4-8d512f960ddc_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-2-VP-0-f5e7256b31ea | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-2-VP-0-f5e7256b31ea_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-2-VP-1-7ff824c38e02 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-2-VP-1-7ff824c38e02_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-2-VP-5-709913af993b | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-2-VP-5-709913af993b_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-3-VP-0-718081c72614 | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-3-VP-0-718081c72614_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-3-VP-1-062d04d8d342 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-3-VP-1-062d04d8d342_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-3-VP-5-bf5398eba364 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-3-VP-5-bf5398eba364_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-4-VP-1-356a7e64a297 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-4-VP-1-356a7e64a297_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-4-VP-5-05144921a267 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-4-VP-5-05144921a267_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-5-VP-1-df6afbfcb2b0 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-5-VP-1-df6afbfcb2b0_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-5-VP-5-3df33c0b69f0 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-5-VP-5-3df33c0b69f0_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-6-VP-0-d57747bead2b | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-6-VP-0-d57747bead2b_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-110-7-VP-1-a10514516e5b | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-110-7-VP-1-a10514516e5b_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-2-VP-1-d6e888861cc0 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-2-VP-1-d6e888861cc0_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-2-VP-5-c203a99bf58d | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-2-VP-5-c203a99bf58d_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-3-VP-1-9ec31c7a8de2 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-3-VP-1-9ec31c7a8de2_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-3-VP-5-a49cec1cd7ce | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-3-VP-5-a49cec1cd7ce_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-4-VP-1-4a652b82b77b | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-4-VP-1-4a652b82b77b_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-4-VP-5-aeeccd12ea13 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-4-VP-5-aeeccd12ea13_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-5-VP-0-f925278ffb3e | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-5-VP-0-f925278ffb3e_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-5-VP-1-1c2daddda634 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-5-VP-1-1c2daddda634_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-6-VP-1-6532349a526a | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-6-VP-1-6532349a526a_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-120-7-VP-5-02319bbcfe23 | VP-5 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-120-7-VP-5-02319bbcfe23_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-80-2-VP-1-fac701a24f0d | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-80-2-VP-1-fac701a24f0d_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-80-7-VP-1-b6a85768cf0d | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-80-7-VP-1-b6a85768cf0d_seed1.mcap |
| PP-SWR-032 | — | S33-ldc-car-overtaking-90-7-VP-1-bd10bbcc0725 | VP-1 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S33-ldc-car-overtaking-90-7-VP-1-bd10bbcc0725_seed1.mcap |
| PP-SWR-032 | — | S34-e-VP-0-0f07dd55f93e | VP-0 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S34-e-VP-0-0f07dd55f93e_seed1.mcap |
| PP-SWR-032 | — | S4b-a-VP-2-6752f6ca660a | VP-2 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-a-VP-2-6752f6ca660a_seed1.mcap |
| PP-SWR-032 | — | S4b-a-VP-2-d278231457fb | VP-2 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-a-VP-2-d278231457fb_seed1.mcap |
| PP-SWR-032 | — | S4b-a-VP-3-6e95b85e1e52 | VP-3 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-a-VP-3-6e95b85e1e52_seed1.mcap |
| PP-SWR-032 | — | S4b-a-VP-4-a811c3d9d3d7 | VP-4 | 1 | — | 1 | <= 0 | — | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-a-VP-4-a811c3d9d3d7_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-0-330a0b301464 | VP-0 | 1 | — | 0.02322 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S3b-b-VP-0-330a0b301464_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-1-099252aef82f | VP-1 | 1 | — | 0.02315 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S3b-b-VP-1-099252aef82f_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-2-937d27f11e74 | VP-2 | 1 | — | 0.0232 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S3b-b-VP-2-937d27f11e74_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-3-c7115572e8f4 | VP-3 | 1 | — | 0.02322 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S3b-b-VP-3-c7115572e8f4_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-4-f4b407185807 | VP-4 | 1 | — | 0.02324 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S3b-b-VP-4-f4b407185807_seed1.mcap |
| PP-SWR-065 | — | S3b-b-VP-5-c36735f60376 | VP-5 | 1 | — | 0.02324 | <= 0.02 | — | Lệch ngang lớn nhất của path khi một xe lớn quá gần và có xe ở làn bên kia [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S3b-b-VP-5-c36735f60376_seed1.mcap |
| PP-SWR-066 | — | S36-a-VP-1-06c49cd7bc52 | VP-1 | 1 | — | 0.07978 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-a-VP-1-06c49cd7bc52_seed1.mcap |
| PP-SWR-066 | — | S36-b-VP-0-31e0aaa5f4fc | VP-0 | 1 | — | 0.07236 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-b-VP-0-31e0aaa5f4fc_seed1.mcap |
| PP-SWR-066 | — | S36-b-VP-1-338d92e23079 | VP-1 | 1 | — | 0.06466 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-b-VP-1-338d92e23079_seed1.mcap |
| PP-SWR-066 | — | S36-b-VP-2-b9c20142f3ad | VP-2 | 1 | — | 0.07251 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-b-VP-2-b9c20142f3ad_seed1.mcap |
| PP-SWR-066 | — | S36-b-VP-3-8c83b3b936f7 | VP-3 | 1 | — | 0.076 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-b-VP-3-8c83b3b936f7_seed1.mcap |
| PP-SWR-066 | — | S36-b-VP-4-635424968757 | VP-4 | 1 | — | 0.07783 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-b-VP-4-635424968757_seed1.mcap |
| PP-SWR-066 | — | S36-c-VP-1-e7dd9bd56a61 | VP-1 | 1 | — | 0.07978 | >= 0.08 | — | Lệch trung bình 0–1 s lớn nhất theo hướng tránh xe lớn khi đủ khoảng trống [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S36-c-VP-1-e7dd9bd56a61_seed1.mcap |
| PP-SWR-066 | — | S38-d-VP-0-8e342c927eba | VP-0 | 1 | — | 0.1285 | <= 0.12 | — | Lệch ngang lớn nhất của path khi dời vì đúng một xe lớn [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S38-d-VP-0-8e342c927eba_seed1.mcap |
| PP-SWR-066 | — | S38-d-VP-2-401352f617e8 | VP-2 | 1 | — | 0.1213 | <= 0.12 | — | Lệch ngang lớn nhất của path khi dời vì đúng một xe lớn [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S38-d-VP-2-401352f617e8_seed1.mcap |
| PP-SWR-066 | — | S38-d-VP-3-6837e4313d94 | VP-3 | 1 | — | 0.1306 | <= 0.12 | — | Lệch ngang lớn nhất của path khi dời vì đúng một xe lớn [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S38-d-VP-3-6837e4313d94_seed1.mcap |
| PP-SWR-066 | — | S38-d-VP-4-32d55e43d9f8 | VP-4 | 1 | — | 0.1389 | <= 0.12 | — | Lệch ngang lớn nhất của path khi dời vì đúng một xe lớn [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S38-d-VP-4-32d55e43d9f8_seed1.mcap |
| PP-SWR-066 | — | S38-d-VP-5-9592b500e793 | VP-5 | 1 | — | 0.1389 | <= 0.12 | — | Lệch ngang lớn nhất của path khi dời vì đúng một xe lớn [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S38-d-VP-5-9592b500e793_seed1.mcap |
| PP-SWR-071 | — | S1-a-VP-0-7f05cc7c5b0e | VP-0 | 1 | — | 1.97 | <= 0.1 | 100% | Lệch tâm thật lớn nhất của xe trong 1 s cuối [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S1-a-VP-0-7f05cc7c5b0e_seed1.mcap |
| PP-SWR-071 | — | S1-a-VP-0-c721ec1ac05c | VP-0 | 1 | — | 0.1051 | <= 0.1 | — | Lệch tâm thật lớn nhất của xe trong 1 s cuối [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S1-a-VP-0-c721ec1ac05c_seed1.mcap |
| PP-SWR-071 | — | S1-a-VP-3-3794440fa360 | VP-3 | 1 | — | 0.1507 | <= 0.1 | — | Lệch tâm thật lớn nhất của xe trong 1 s cuối [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S1-a-VP-3-3794440fa360_seed1.mcap |
| PP-SWR-071 | — | S1-a-VP-4-7788843c893f | VP-4 | 1 | — | 0.1216 | <= 0.1 | — | Lệch tâm thật lớn nhất của xe trong 1 s cuối [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S1-a-VP-4-7788843c893f_seed1.mcap |
| PP-SWR-084 | — | F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba | VP-2 | 1 | — | 0.6147 | <= 0.2 | — | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba_seed1.mcap |
| PP-SWR-084 | — | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | -0.01912 | >= 0 | — | DLC nhỏ nhất ở hai phía khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-084 | — | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | 0.6028 | <= 0.2 | — | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | -0.01654 | >= 0 | — | DLC nhỏ nhất ở hai phía khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | 0.5762 | <= 0.2 | — | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | -0.141 | >= 0 | — | DLC nhỏ nhất ở hai phía khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | 0.578 | <= 0.2 | — | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-090 | — | F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e | VP-0 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e_seed2.mcap |
| PP-SWR-090 | — | F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba_seed1.mcap |
| PP-SWR-090 | — | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-090 | — | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-090 | — | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-090 | — | F03-c-S5a_at_elk_activep0.2-VP-5-456660bb07a5 | VP-5 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F03-c-S5a_at_elk_activep0.2-VP-5-456660bb07a5_seed1.mcap |
| PP-SWR-090 | — | F26-b-S20d_at_elk_activep0.2-VP-2-21f21d7bfcfb | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-b-S20d_at_elk_activep0.2-VP-2-21f21d7bfcfb_seed1.mcap |
| PP-SWR-090 | — | F26-b-S6a_at_elk_activep0.2-VP-4-7b4dda4fb4ba | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F26-b-S6a_at_elk_activep0.2-VP-4-7b4dda4fb4ba_seed1.mcap |
| PP-SWR-090 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed1.mcap |
| PP-SWR-090 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 5 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-3-9991783c316d_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 5 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 5 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed5.mcap |
| PP-SWR-090 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 10 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed10.mcap |
| PP-SWR-090 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 10 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-b-VP-2-0962daddf5bd_seed10.mcap |
| PP-SWR-090 | — | S12-d-VP-0-aa6a4007e24f | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-0-aa6a4007e24f_seed1.mcap |
| PP-SWR-090 | — | S12-d-VP-0-aa6a4007e24f | VP-0 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-0-aa6a4007e24f_seed2.mcap |
| PP-SWR-090 | — | S12-d-VP-1-32e05ce9da2f | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed1.mcap |
| PP-SWR-090 | — | S12-d-VP-1-32e05ce9da2f | VP-1 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed2.mcap |
| PP-SWR-090 | — | S12-d-VP-1-32e05ce9da2f | VP-1 | 5 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed5.mcap |
| PP-SWR-090 | — | S12-d-VP-1-32e05ce9da2f | VP-1 | 9 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed9.mcap |
| PP-SWR-090 | — | S12-d-VP-2-f8db4bffd193 | VP-2 | 6 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-2-f8db4bffd193_seed6.mcap |
| PP-SWR-090 | — | S12-d-VP-2-f8db4bffd193 | VP-2 | 9 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-2-f8db4bffd193_seed9.mcap |
| PP-SWR-090 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed2.mcap |
| PP-SWR-090 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 6 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed6.mcap |
| PP-SWR-090 | — | S12-d-VP-3-0739ffa64fa8 | VP-3 | 9 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed9.mcap |
| PP-SWR-090 | — | S12-d-VP-4-6c8c429307ff | VP-4 | 9 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-4-6c8c429307ff_seed9.mcap |
| PP-SWR-090 | — | S12-d-VP-5-6c4d792cde2a | VP-5 | 2 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S12-d-VP-5-6c4d792cde2a_seed2.mcap |
| PP-SWR-090 | — | S20-c-VP-1-f9c74ac113d9 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S20-c-VP-1-f9c74ac113d9_seed1.mcap |
| PP-SWR-090 | — | S20-c-VP-2-be2160ce507b | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S20-c-VP-2-be2160ce507b_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-06fe3106ca43 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-06fe3106ca43_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-0dd62807225e | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-0dd62807225e_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-13ea69169b76 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-13ea69169b76_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-1d1f54b5c6ed | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-1d1f54b5c6ed_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-1e6919d14d8a | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-1e6919d14d8a_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-370c58af0b84 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-370c58af0b84_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-4b9e065b9e46 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-4b9e065b9e46_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-60df2ffcc068 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-60df2ffcc068_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-637c50aef6d4 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-637c50aef6d4_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-677df1266bb9 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-677df1266bb9_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-8fe4d63e3706 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-8fe4d63e3706_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-97e854c32497 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-97e854c32497_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-9e500a0fe7dc | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-9e500a0fe7dc_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-ab8b5cf00979 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-ab8b5cf00979_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-b5f84380beb6 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-b5f84380beb6_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-bc22e0b84a43 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-bc22e0b84a43_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-c567e5425283 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-c567e5425283_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-c948c73ea5d3 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-c948c73ea5d3_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-ce06e94e9091 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-ce06e94e9091_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-0-f723a316ffdf | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-0-f723a316ffdf_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-099802bd221d | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-099802bd221d_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-725b7d2afe46 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-725b7d2afe46_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-792b9379fc3a | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-792b9379fc3a_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-89b7a545de98 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-89b7a545de98_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-90401942d32c | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-90401942d32c_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-98be7774a3bd | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-98be7774a3bd_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-b081f829fefc | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-b081f829fefc_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-b450f37bd500 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-b450f37bd500_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-1-db50052fd037 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-1-db50052fd037_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-187ccc9e96e8 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-187ccc9e96e8_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-200bba585098 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-200bba585098_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-4f55d9167c5d | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-4f55d9167c5d_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-5592a3bd7515 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-5592a3bd7515_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-5c89bab8142d | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-5c89bab8142d_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-655d34c0bfb3 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-655d34c0bfb3_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-ab4894a72dad | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-ab4894a72dad_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-ac22f2337ef2 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-ac22f2337ef2_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-2-c39fa90f8184 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-2-c39fa90f8184_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-3-07eec0a8519b | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-3-07eec0a8519b_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-3-549ec1999273 | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-3-549ec1999273_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-3-94363eb6c734 | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-3-94363eb6c734_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-3-d26d2a375445 | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-3-d26d2a375445_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-3-d4f976b65fae | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-3-d4f976b65fae_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-4-b260bdaea1f8 | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-4-b260bdaea1f8_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-4-edba461a9272 | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-4-edba461a9272_seed1.mcap |
| PP-SWR-090 | — | S28-a-VP-4-f8cf09bab88c | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-a-VP-4-f8cf09bab88c_seed1.mcap |
| PP-SWR-090 | — | S28-c-VP-0-69ec0ae6f568 | VP-0 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-c-VP-0-69ec0ae6f568_seed1.mcap |
| PP-SWR-090 | — | S28-c-VP-1-46f597ea341b | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-c-VP-1-46f597ea341b_seed1.mcap |
| PP-SWR-090 | — | S28-c-VP-2-7b148023f793 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-c-VP-2-7b148023f793_seed1.mcap |
| PP-SWR-090 | — | S28-c-VP-3-42ec1d281dbb | VP-3 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-c-VP-3-42ec1d281dbb_seed1.mcap |
| PP-SWR-090 | — | S28-c-VP-4-6a76a53a6edb | VP-4 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S28-c-VP-4-6a76a53a6edb_seed1.mcap |
| PP-SWR-090 | — | S34-d-VP-1-83e3b421159e | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S34-d-VP-1-83e3b421159e_seed1.mcap |
| PP-SWR-090 | — | S34-d-VP-2-63934afc9fee | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S34-d-VP-2-63934afc9fee_seed1.mcap |
| PP-SWR-090 | — | S4b-a-VP-1-f92e97c3806c | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-a-VP-1-f92e97c3806c_seed1.mcap |
| PP-SWR-090 | — | S4b-a-VP-2-03130f24052e | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-a-VP-2-03130f24052e_seed1.mcap |
| PP-SWR-090 | — | S4b-d-VP-1-b8ad1c42c738 | VP-1 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-d-VP-1-b8ad1c42c738_seed1.mcap |
| PP-SWR-090 | — | S4b-d-VP-2-dfd0071b61c5 | VP-2 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S4b-d-VP-2-dfd0071b61c5_seed1.mcap |
| PP-SWR-090 | — | S6-c-VP-5-c9c129cfa590 | VP-5 | 1 | — | 1 | <= 0 | — | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S6-c-VP-5-c9c129cfa590_seed1.mcap |
| PP-SWR-147 | — | F21-b-S5a_at_elk_activep0.2-VP-3-5ba800a3cc4e | VP-3 | 1 | 16.75 | 10 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F21-b-S5a_at_elk_activep0.2-VP-3-5ba800a3cc4e_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-0a7f965d2ca8 | VP-0 | 1 | 0.158 | 624 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-0a7f965d2ca8_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-13c9f4dff1dd | VP-0 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-13c9f4dff1dd_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-32f7657e31c8 | VP-0 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-32f7657e31c8_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-3bae733c4715 | VP-0 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-3bae733c4715_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-56734d1f729d | VP-0 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-56734d1f729d_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-581377ff06ef | VP-0 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-581377ff06ef_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-75e030873049 | VP-0 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-75e030873049_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-7dd6d59a77ad | VP-0 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-7dd6d59a77ad_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-e7c8945768c8 | VP-0 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-e7c8945768c8_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-e9e359eeb7bd | VP-0 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-e9e359eeb7bd_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-0-fd2d84aa1ccd | VP-0 | 1 | 0.158 | 669 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-0-fd2d84aa1ccd_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-29b442d81ff4 | VP-1 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-29b442d81ff4_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-2c8062f17cd6 | VP-1 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-2c8062f17cd6_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-a6c11c0ff298 | VP-1 | 1 | 0.158 | 747 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-a6c11c0ff298_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-aa9e1b290807 | VP-1 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-aa9e1b290807_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-b1b68d07a8c3 | VP-1 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-b1b68d07a8c3_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-dc0eb9dbf043 | VP-1 | 1 | 0.158 | 535 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-dc0eb9dbf043_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-1-fefb81d76c68 | VP-1 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-1-fefb81d76c68_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-1be1007cf546 | VP-2 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-1be1007cf546_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-5a7a66e8504a | VP-2 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-5a7a66e8504a_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-7d3f5603c1e7 | VP-2 | 1 | 0.158 | 597 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-7d3f5603c1e7_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-bcf1b46a557c | VP-2 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-bcf1b46a557c_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-c05471524c9f | VP-2 | 1 | 0.158 | 492 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-c05471524c9f_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-e048507a02d6 | VP-2 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-e048507a02d6_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-2-f0ced08a7776 | VP-2 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-2-f0ced08a7776_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-4dbe35130a20 | VP-3 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-4dbe35130a20_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-5657e10839c2 | VP-3 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-5657e10839c2_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-8371df3455fe | VP-3 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-8371df3455fe_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-8472ab928c58 | VP-3 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-8472ab928c58_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-a03585b46f1b | VP-3 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-a03585b46f1b_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-b1e2b0c933eb | VP-3 | 1 | 0.158 | 824 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-b1e2b0c933eb_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-3-b744bb641d1f | VP-3 | 1 | 0.158 | 503 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-3-b744bb641d1f_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-56473f1e606e | VP-4 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-56473f1e606e_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-5b2100a24fd8 | VP-4 | 1 | 0.158 | 456 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-5b2100a24fd8_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-a848be2641f3 | VP-4 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-a848be2641f3_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-c2ec0740b272 | VP-4 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-c2ec0740b272_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-d89bb6686470 | VP-4 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-d89bb6686470_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-e22b97abdc4f | VP-4 | 1 | 0.158 | 953 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-e22b97abdc4f_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-4-ef194257a7ac | VP-4 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-4-ef194257a7ac_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-7dcb052a5357 | VP-5 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-7dcb052a5357_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-8810b75477f0 | VP-5 | 1 | 0.158 | 452 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-8810b75477f0_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-8898d438b666 | VP-5 | 1 | 0.158 | 566 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-8898d438b666_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-90f32f5822d9 | VP-5 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-90f32f5822d9_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-b4e2e9288594 | VP-5 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-b4e2e9288594_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-de98263bde6b | VP-5 | 1 | 0.158 | 766 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-de98263bde6b_seed1.mcap |
| PP-SWR-147 | — | S40-a-VP-5-fec595f02e85 | VP-5 | 1 | 0.158 | 966 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-a-VP-5-fec595f02e85_seed1.mcap |
| PP-SWR-147 | — | S40-b-VP-0-6ff1aab83b5e | VP-0 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-b-VP-0-6ff1aab83b5e_seed1.mcap |
| PP-SWR-147 | — | S40-b-VP-1-007691e0fa47 | VP-1 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-b-VP-1-007691e0fa47_seed1.mcap |
| PP-SWR-147 | — | S40-b-VP-2-4f77ff685d94 | VP-2 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-b-VP-2-4f77ff685d94_seed1.mcap |
| PP-SWR-147 | — | S40-b-VP-3-457a4c5fe7d0 | VP-3 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-b-VP-3-457a4c5fe7d0_seed1.mcap |
| PP-SWR-147 | — | S40-b-VP-4-5f4ed0aa699e | VP-4 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-b-VP-4-5f4ed0aa699e_seed1.mcap |
| PP-SWR-147 | — | S40-b-VP-5-de778b010132 | VP-5 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-b-VP-5-de778b010132_seed1.mcap |
| PP-SWR-147 | — | S40-c-VP-0-dbc382321ae6 | VP-0 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-c-VP-0-dbc382321ae6_seed1.mcap |
| PP-SWR-147 | — | S40-c-VP-1-006f02925780 | VP-1 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-c-VP-1-006f02925780_seed1.mcap |
| PP-SWR-147 | — | S40-c-VP-2-64b0dee40342 | VP-2 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-c-VP-2-64b0dee40342_seed1.mcap |
| PP-SWR-147 | — | S40-c-VP-3-7c8e56b96d2c | VP-3 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-c-VP-3-7c8e56b96d2c_seed1.mcap |
| PP-SWR-147 | — | S40-c-VP-4-da1bd58b82b7 | VP-4 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-c-VP-4-da1bd58b82b7_seed1.mcap |
| PP-SWR-147 | — | S40-c-VP-5-6c0a2b65d560 | VP-5 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-c-VP-5-6c0a2b65d560_seed1.mcap |
| PP-SWR-147 | — | S40-d-VP-0-1edb9ce5e2a6 | VP-0 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-d-VP-0-1edb9ce5e2a6_seed1.mcap |
| PP-SWR-147 | — | S40-d-VP-1-3aec8b5432a8 | VP-1 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-d-VP-1-3aec8b5432a8_seed1.mcap |
| PP-SWR-147 | — | S40-d-VP-2-5a123c84206c | VP-2 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-d-VP-2-5a123c84206c_seed1.mcap |
| PP-SWR-147 | — | S40-d-VP-3-3e5cce26d755 | VP-3 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-d-VP-3-3e5cce26d755_seed1.mcap |
| PP-SWR-147 | — | S40-d-VP-4-21b57855d1b3 | VP-4 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-d-VP-4-21b57855d1b3_seed1.mcap |
| PP-SWR-147 | — | S40-d-VP-5-a45120b0f883 | VP-5 | 1 | 0.158 | 554 | = 0 | — | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S40-d-VP-5-a45120b0f883_seed1.mcap |
| PP-SWR-170 | — | F25-d-S22a-VP-0-deb4c617404b | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F25-d-S22a-VP-0-deb4c617404b_seed1.mcap |
| PP-SWR-170 | — | F25-d-S22a-VP-1-294c7b39bdf1 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F25-d-S22a-VP-1-294c7b39bdf1_seed1.mcap |
| PP-SWR-170 | — | F25-d-S22a-VP-5-425685eb4bcc | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/F25-d-S22a-VP-5-425685eb4bcc_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-13bec438f690 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-13bec438f690_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-1e6e025fdd3f | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-1e6e025fdd3f_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-24cabd118e86 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-24cabd118e86_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-25a4b003decd | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-25a4b003decd_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-334b109276d8 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-334b109276d8_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-34c97740ea83 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-34c97740ea83_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-3bffe4345704 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-3bffe4345704_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-3d20344f56e1 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-3d20344f56e1_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-4a5b6bab19ca | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-4a5b6bab19ca_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-4d5961c03f3a | VP-0 | 1 | — | 2 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-4d5961c03f3a_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-5b88f0fc85cd | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-5b88f0fc85cd_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-6082611411f1 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-6082611411f1_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-6babe165d480 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-6babe165d480_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-87173a49c0c7 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-87173a49c0c7_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-8f7b29c57694 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-8f7b29c57694_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-9c04d4c63dd0 | VP-0 | 1 | — | 2 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-9c04d4c63dd0_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-aa71ae83c727 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-aa71ae83c727_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-b0920daa71a9 | VP-0 | 1 | — | 4 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-b0920daa71a9_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-ba36bc1d5e5a | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-ba36bc1d5e5a_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-c65c467b1759 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-c65c467b1759_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-cfe2cc15b018 | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-cfe2cc15b018_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-0-ff1ecb0689de | VP-0 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-0-ff1ecb0689de_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-02834d495e29 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-02834d495e29_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-06607cd91a07 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-06607cd91a07_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-104a214428c0 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-104a214428c0_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-2d860d35f7b7 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-2d860d35f7b7_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-6aa221452d3d | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-6aa221452d3d_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-8010908c8bc4 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-8010908c8bc4_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-a341adcfb649 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-a341adcfb649_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-c60767706ff1 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-c60767706ff1_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-1-d294e3795013 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-1-d294e3795013_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-18f739631f24 | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-18f739631f24_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-2649eac014fb | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-2649eac014fb_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-4c8b44fe893f | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-4c8b44fe893f_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-6f3a10f09638 | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-6f3a10f09638_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-8caf09632ebf | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-8caf09632ebf_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-aa731cd6c10a | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-aa731cd6c10a_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-afee72e15341 | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-afee72e15341_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-b26b566e2fce | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-b26b566e2fce_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-d79df83e252f | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-d79df83e252f_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-2-f39c61d718a8 | VP-2 | 1 | — | 2 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-2-f39c61d718a8_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-19c686e03759 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-19c686e03759_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-1b7a33054b56 | VP-3 | 1 | — | 5 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-1b7a33054b56_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-560431cb7a6e | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-560431cb7a6e_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-5855dbf568fb | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-5855dbf568fb_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-6953f3897371 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-6953f3897371_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-d5144df26453 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-d5144df26453_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-e09a4da80864 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-e09a4da80864_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-e2e2734716a5 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-e2e2734716a5_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-f1365ab16503 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-f1365ab16503_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-3-f98abd94c054 | VP-3 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-3-f98abd94c054_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-0f73ab31251e | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-0f73ab31251e_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-19db89394aa4 | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-19db89394aa4_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-2e9823a2a5cf | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-2e9823a2a5cf_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-5628ec70c770 | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-5628ec70c770_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-6992033b8788 | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-6992033b8788_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-763992dbc55c | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-763992dbc55c_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-7ad68ef2371c | VP-4 | 1 | — | 5 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-7ad68ef2371c_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-a0805ca8927e | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-a0805ca8927e_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-cea9f4572724 | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-cea9f4572724_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-4-fdc1c63c4dac | VP-4 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-4-fdc1c63c4dac_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-5b9732bf3638 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-5b9732bf3638_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-8a692e51114b | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-8a692e51114b_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-9944369418e2 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-9944369418e2_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-bff072976e46 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-bff072976e46_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-c83742f426ae | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-c83742f426ae_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-d0b74617b202 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-d0b74617b202_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-d186c1934538 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-d186c1934538_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-f53065633270 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-f53065633270_seed1.mcap |
| PP-SWR-170 | — | S27-a-VP-5-f8232a599ba3 | VP-5 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S27-a-VP-5-f8232a599ba3_seed1.mcap |
| PP-SWR-170 | — | S30-i-VP-1-0589c6a3db52 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-i-VP-1-0589c6a3db52_seed1.mcap |
| PP-SWR-170 | — | S30-j-VP-1-5035456d46a6 | VP-1 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-j-VP-1-5035456d46a6_seed1.mcap |
| PP-SWR-170 | — | S30-j-VP-2-ee8c3a09386c | VP-2 | 1 | — | 1 | = 0 | — | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261126-1611-full-8151e17/suite/mcap/S30-j-VP-2-ee8c3a09386c_seed1.mcap |

## Ca không được chấm

| Ca | Seed | Lý do |
|---|---|---|
| S9-a-VP-2-5bb051a1b54a-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |
| S9-a-VP-3-b54b502a1c35-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |
| S9-a-VP-4-5a91eb7dfd98-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |
| S9-a-VP-5-6fda0ebe7bd8-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |

## Trượt ngoài phạm vi chấm của ca (thông tin, không tính vào kết luận)

| Mức | Requirement | Ca | Seed | Giá trị | Ngưỡng |
|---|---|---|---|---|---|
| MINOR | PP-SWR-071 | S1b-a-VP-0-c7404a73eb56 | 1 | 1.871 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-df4faf423298 | 1 | 1.771 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-5fd1b6319fec | 1 | 1.813 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-36b37096078b | 1 | 1.75 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-fd75cc5de206 | 1 | 1.772 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-b5ad4c84dec1 | 1 | 1.772 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-0-74093941d0e2 | 1 | 1.655 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-1-edc77728a897 | 1 | 1.702 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-2-b3c56e657294 | 1 | 1.665 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-3-fd77fdd88288 | 1 | 1.652 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-4-83863ab7182d | 1 | 1.639 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-d-VP-5-3ed02584a4b0 | 1 | 1.639 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-0-5a25651bbb89 | 1 | 1.884 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-1-36133639793a | 1 | 1.805 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-2-c2beccb3c0be | 1 | 1.882 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-3-8627376f30ba | 1 | 1.873 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-4-667290c5e76f | 1 | 1.931 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-b-VP-5-bb2156127552 | 1 | 1.931 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-0-ac7abe9fb75a | 1 | 1.464 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-1-ebeb5c3d2f06 | 1 | 1.367 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-2-da7f60989704 | 1 | 1.443 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-3-8a1debb24625 | 1 | 1.505 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-4-c7f79fe27e88 | 1 | 1.568 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-c-VP-5-386c875f9855 | 1 | 1.568 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-0-effff41e1a6d | 1 | 1.795 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-1-7cda555f20d9 | 1 | 1.818 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-2-0d9a57672dbe | 1 | 1.85 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-3-30bb0bfbfa4b | 1 | 1.837 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-4-e0ff325a62a7 | 1 | 1.817 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-e-VP-5-31ee7b79d4ae | 1 | 1.817 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-0-acc5039778ff | 1 | 0.591 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-1-1606e28a4b53 | 1 | 0.546 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-2-b2129149d8c9 | 1 | 0.5822 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-3-00550a1f6b9a | 1 | 0.5935 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-4-1aced4a02bbe | 1 | 0.6035 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-f-VP-5-30adf7bd7029 | 1 | 0.6035 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-c4b88838b254 | 1 | 0.8208 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-1fe61772c0da | 1 | 2.764 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-693b15015bfa | 1 | 2.151 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-2cdcd516cdc0 | 1 | 1.681 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-e943a9a8b593 | 1 | 1.681 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-341539287326 | 1 | 0.1037 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-faf0b71c9ee2 | 1 | 1.681 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-61a3e032349f | 1 | 1.84 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-fdaf9c642e57 | 1 | 1.655 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-ee426779b76a | 1 | 1.806 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-9d46135c45dc | 1 | 1.696 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-43335bb8443b | 1 | 1.677 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-4279474470dc | 1 | 1.66 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-767416b691d2 | 1 | 1.66 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-7594aab96ea3 | 1 | 1.698 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-8a205ef6f957 | 1 | 2.949 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-65ec8a4f3ab8 | 1 | 0.8208 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-8778599db685 | 1 | 2.764 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-46e68188bec5 | 1 | 0.8208 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-b45b88134169 | 1 | 0.1085 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-cf9c8fe34f64 | 1 | 2.764 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-e431a349e5b4 | 1 | 1.326 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-f0f5b1dd1ade | 1 | 2.84 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-5471e317bf85 | 1 | 0.8737 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-c26d47219319 | 1 | 2.755 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-a32bacc1bf42 | 1 | 0.7514 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-99d9c34dd65d | 1 | 2.761 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-54d7fad35521 | 1 | 2.749 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-64a6bc719cb5 | 1 | 2.768 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-131584f5a4a7 | 1 | 2.781 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-4092c4f0720e | 1 | 2.781 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-2450cb59e335 | 1 | 2.151 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-bc0ecb5fc06d | 1 | 2.151 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-35874b829092 | 1 | 1.867 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-45d39dd0be07 | 1 | 2.288 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-66e9cbe67698 | 1 | 2.179 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-44b94ef5689d | 1 | 2.099 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-bdc9bcec7280 | 1 | 2.097 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-9b3e7230edb4 | 1 | 2.166 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-03713b6fc1cf | 1 | 2.038 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-9c970a207743 | 1 | 2.038 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-36702e82946d | 1 | 0.1037 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-47e1e52aba16 | 1 | 1.681 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-cc43fd519417 | 1 | 1.84 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-2d7ecca1b5e1 | 1 | 1.655 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-7189399a8928 | 1 | 1.806 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-cb3187024fdc | 1 | 1.696 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-3a1d63d1b1df | 1 | 1.677 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-dc0c53e77c66 | 1 | 1.66 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-60d760efa20f | 1 | 1.66 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-b25576562ae8 | 1 | 0.3208 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-8c9679fd43ae | 1 | 1.84 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-46685eb6577e | 1 | 1.655 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-0f48ab451488 | 1 | 0.1063 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-3e906c0949f2 | 1 | 0.1046 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-4841dbd9a9ba | 1 | 0.1042 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-7de415bfbe82 | 1 | 0.1019 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-8d192df61581 | 1 | 0.1019 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-42c5e6eff201 | 1 | 1.806 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-e1d0c21a65f8 | 1 | 1.696 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-22e2272affa1 | 1 | 1.677 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-9ccb16307750 | 1 | 1.66 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-1c0dc1edd59c | 1 | 1.66 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-77a564a3deb1 | 1 | 1.876 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-9c268ad73822 | 1 | 1.849 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-5143633cf2fd | 1 | 1.806 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-b9192e2c7ccd | 1 | 1.85 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-7e721c5da939 | 1 | 1.897 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-67668601b355 | 1 | 1.897 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-db24cc7a4cdb | 1 | 1.702 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-c473a15764e6 | 1 | 1.665 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-7559f5beb798 | 1 | 1.652 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-4-d4d81c3a3b91 | 1 | 1.639 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-5-96ad13765c76 | 1 | 1.639 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-72e4919a4fc9 | 1 | 1.131 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-587b1a1e31cf | 1 | 1.131 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-eb955eacbdc7 | 1 | 0.165 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-ec5d6d44c87d | 1 | 0.3466 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-5ecdbe3815bc | 1 | 2.108 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-0-0bba309584cb | 1 | 2.415 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-1-87685686dc29 | 1 | 1.576 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-3-86ab4b4aa93e | 1 | 0.1167 | <= 0.1 |
| MINOR | PP-SWR-071 | S1b-a-VP-2-bca9e4767720 | 1 | 0.4923 | <= 0.1 |
| BLOCKER | PP-SWR-051 | S2-a-VP-2-d7846d1b300e | 1 | -0.05939 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-3-2114cd91b6ba | 1 | -0.1243 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-4-c8d9d34d9974 | 1 | -0.1595 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-4-6546d3043f64 | 1 | -0.07347 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-e-VP-0-dc72ffbcfa45 | 1 | -1.211 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-e-VP-1-9e894e6e0e47 | 1 | -1.234 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-e-VP-2-8ea25fd5bd76 | 1 | -1.219 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-e-VP-3-5cf328ad0176 | 1 | -1.21 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-e-VP-4-f51e1424afde | 1 | -1.208 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-e-VP-5-845fd11edffe | 1 | -1.208 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-2-f2b38e633776 | 1 | -0.02519 | >= 0 |
| MINOR | PP-SWR-062 | S6-c-VP-5-c9c129cfa590 | 1 | 1 | = 0 |
| MINOR | PP-SWR-032 | S7-a-VP-1-73f3cf801f83 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S8-a-VP-1-bd279e8579d9 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S8-a-VP-1-03168601480c | 1 | 1 | <= 0 |
| MINOR | PP-SWR-062 | S3b-b-VP-5-c36735f60376 | 1 | 1 | = 0 |
| MINOR | PP-SWR-055 | S3b-d-VP-5-befbcf67d7a8 | 1 | 0 | > 0 |
| MINOR | PP-SWR-058 | S3b-d-VP-5-befbcf67d7a8 | 1 | 0 | > 0 |
| MINOR | PP-SWR-062 | S3b-d-VP-5-befbcf67d7a8 | 1 | 2 | = 0 |
| MINOR | PP-SWR-032 | S9-a-VP-0-4e29171de982 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S9-a-VP-1-a6f03b9f2929 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-0-425b042b9630 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-0-425b042b9630 | 8 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-0-425b042b9630 | 9 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 3 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 5 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 6 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-1-c5f495806475 | 9 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-1-c5f495806475 | 10 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 3 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 6 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 8 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 9 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-3-4b7830a9f53c | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-3-4b7830a9f53c | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-3-4b7830a9f53c | 6 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-4-406ed8c312c5 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-4-406ed8c312c5 | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-4-406ed8c312c5 | 6 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 3 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 8 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 9 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-5-7039c477036e | 10 | 1 | <= 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-8588c1885ba1 | 1 | -0.5504 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-8588c1885ba1 | 1 | 1 | = 0 |
| MINOR | PP-SWR-032 | S16-d-VP-2-d8db2d5453a8 | 1 | 1 | <= 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-5e57f2403757 | 1 | -0.5504 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-5e57f2403757 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-6310cfb86a58 | 1 | -0.5506 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-6310cfb86a58 | 1 | 1 | = 0 |
| MINOR | PP-SWR-032 | S16-c-VP-5-7f19d55c07e8 | 1 | 1 | <= 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-7f19d55c07e8 | 1 | -0.5504 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-7f19d55c07e8 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-d8a41775e97e | 1 | -0.5697 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-d8a41775e97e | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-418985fac807 | 1 | -0.5573 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-418985fac807 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-3d20344f56e1 | 1 | -0.1231 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-ba36bc1d5e5a | 1 | -0.3611 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-24cabd118e86 | 1 | -0.3489 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-6babe165d480 | 1 | -0.08962 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-ff1ecb0689de | 1 | -0.6187 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-b0920daa71a9 | 1 | -0.9651 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-aa71ae83c727 | 1 | -0.08248 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-8f7b29c57694 | 1 | -0.6011 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-9c04d4c63dd0 | 1 | -0.978 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-1-104a214428c0 | 1 | -0.1769 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-2-18f739631f24 | 1 | -0.2346 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-3-f1365ab16503 | 1 | -0.2764 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-4-fdc1c63c4dac | 1 | -0.2943 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-5-f53065633270 | 1 | -0.1974 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-5b88f0fc85cd | 1 | -0.08125 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-c65c467b1759 | 1 | -0.3498 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-4d5961c03f3a | 1 | -0.3279 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-1-d294e3795013 | 1 | -0.6251 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-2-2649eac014fb | 1 | -0.6388 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-3-1b7a33054b56 | 1 | -1.108 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-4-7ad68ef2371c | 1 | -1.131 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-1-06607cd91a07 | 1 | -0.6242 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-2-b26b566e2fce | 1 | -0.6336 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-3bffe4345704 | 1 | -0.3455 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-2-f39c61d718a8 | 1 | -0.8561 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-1-8010908c8bc4 | 1 | -0.5486 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-3-f98abd94c054 | 1 | -0.5301 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-4-19db89394aa4 | 1 | -0.6797 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-2-aa731cd6c10a | 1 | -0.6185 | >= 0 |
| BLOCKER | PP-SWR-051 | S27-a-VP-0-1e6e025fdd3f | 1 | -0.09655 | >= 0 |
| BLOCKER | PP-SWR-176 | S30-e-VP-1-65a47205fc20 | 1 | 3 | = 0 |
| MINOR | PP-SWR-062 | S31-ldc-ptw-oncoming-100-4-VP-5-365040802e3a | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S31-ldc-ptw-oncoming-100-5-VP-5-2a61410a892e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-c-VP-5-a519eb1c464e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-100-3-VP-5-fb627105e136 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-100-4-VP-5-6466ecc2da5e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-100-5-VP-5-52f4a298cd03 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-110-3-VP-5-aad33fe67da4 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-110-4-VP-5-98ce8955cb7c | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-110-5-VP-5-d94089f14947 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-120-2-VP-5-05afe10cf40d | 1 | 2 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-120-3-VP-5-c70209950c74 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-120-4-VP-5-8e60e3fb0991 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S32-ldc-ptw-overtaking-120-7-VP-5-f11eedbb74fc | 1 | 2 | = 0 |
| MINOR | PP-SWR-062 | S33-d-VP-5-b2c06f8cf0b3 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-oncoming-100-4-VP-5-6832e6ce2da3 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-oncoming-100-5-VP-5-fcfdab5835b4 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-100-2-VP-5-c35e8061b085 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-100-3-VP-5-501b91f96b36 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-100-4-VP-5-e138334b3359 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-100-5-VP-5-cdef967110bb | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-110-2-VP-5-709913af993b | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-110-3-VP-5-bf5398eba364 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-110-4-VP-5-05144921a267 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-110-5-VP-5-3df33c0b69f0 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-120-2-VP-5-c203a99bf58d | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-120-3-VP-5-a49cec1cd7ce | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-120-4-VP-5-aeeccd12ea13 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S33-ldc-car-overtaking-120-7-VP-5-02319bbcfe23 | 1 | 2 | = 0 |
| MINOR | PP-SWR-062 | S38-d-VP-5-9592b500e793 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-7dcb052a5357 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-b-VP-0-6ff1aab83b5e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-b-VP-1-007691e0fa47 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-b-VP-2-4f77ff685d94 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-b-VP-3-457a4c5fe7d0 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-b-VP-4-5f4ed0aa699e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-b-VP-5-de778b010132 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-c-VP-5-6c0a2b65d560 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-d-VP-0-1edb9ce5e2a6 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-d-VP-1-3aec8b5432a8 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-d-VP-2-5a123c84206c | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-d-VP-3-3e5cce26d755 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-d-VP-4-21b57855d1b3 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-d-VP-5-a45120b0f883 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-0-581377ff06ef | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-0-56734d1f729d | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-0-3bae733c4715 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-0-13c9f4dff1dd | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-0-75e030873049 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-0-32f7657e31c8 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-1-b1b68d07a8c3 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-2-5a7a66e8504a | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-3-a03585b46f1b | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-4-a848be2641f3 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-90f32f5822d9 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-1-29b442d81ff4 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-2-bcf1b46a557c | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-3-5657e10839c2 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-4-56473f1e606e | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-b4e2e9288594 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-fec595f02e85 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-8810b75477f0 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-de98263bde6b | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S40-a-VP-5-8898d438b666 | 1 | 1 | = 0 |
| MINOR | PP-SWR-062 | S41-c-VP-5-4f318eee6d91 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1a-VP-0-1759e7623f79 | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1a-VP-1-ee83c26fa37b | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1a-VP-5-36b99b375e24 | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1c-VP-0-10538de9a5b7 | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1c-VP-1-768b8651648e | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1c-VP-5-8bd5e66f138e | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F27-c-S1a-VP-0-49d9defca5d3 | 1 | 80 | = 0 |
| BLOCKER | PP-SWR-177 | F27-c-S1a-VP-1-471d3d5ce8c8 | 1 | 80 | = 0 |
| BLOCKER | PP-SWR-177 | F27-c-S1a-VP-5-a1c531e5f2ae | 1 | 80 | = 0 |
| BLOCKER | PP-SWR-177 | F27-d-S1a-VP-0-1022c27dae59 | 1 | 39 | = 0 |
| BLOCKER | PP-SWR-177 | F27-d-S1a-VP-1-eae2a407e476 | 1 | 39 | = 0 |
| BLOCKER | PP-SWR-177 | F27-d-S1a-VP-5-74b9ae259a38 | 1 | 39 | = 0 |
| BLOCKER | PP-SWR-177 | F27-c-S1c-VP-0-5736c487631d | 1 | 80 | = 0 |
| BLOCKER | PP-SWR-177 | F27-c-S1c-VP-1-6ad1c1f34527 | 1 | 80 | = 0 |
| BLOCKER | PP-SWR-177 | F27-c-S1c-VP-5-6166cc8d73cc | 1 | 80 | = 0 |
| BLOCKER | PP-SWR-177 | F27-d-S1c-VP-0-5a7a8a42ef21 | 1 | 39 | = 0 |
| BLOCKER | PP-SWR-177 | F27-d-S1c-VP-1-491191aa72d3 | 1 | 39 | = 0 |
| BLOCKER | PP-SWR-177 | F27-d-S1c-VP-5-da1214451301 | 1 | 39 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1a-VP-0-de7c016fb168 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1a-VP-1-4dce7eb657a8 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1a-VP-5-5417c9bd89fd | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1c-VP-0-4e588513bea4 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1c-VP-1-285001a71872 | 1 | 2 | = 0 |
| BLOCKER | PP-SWR-177 | F28-f-S1c-VP-5-c47f76be29dd | 1 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S6a_at_elk_activep0-VP-1-a97d853288cc | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S6a_at_elk_activep0.2-VP-2-df3b4df963ef | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S6a_at_elk_activep0-VP-3-2b993237abd7 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S6a_at_elk_activep0.2-VP-4-7b4dda4fb4ba | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20d_at_elk_activep0-VP-5-49e68d2a26bc | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20d_at_elk_activep0.2-VP-0-2eac0acc9696 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20d_at_elk_activep0-VP-1-48f459c1665c | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20d_at_elk_activep0.2-VP-2-21f21d7bfcfb | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20e_at_elk_activep0-VP-3-7d6fe5926078 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-a-S20e_at_elk_activep0.2-VP-4-70dff3d63287 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20e_at_elk_activep0-VP-5-b80cb9546331 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F26-b-S20e_at_elk_activep0.2-VP-0-c0237602d17b | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F01-c-S6a_at_elk_activep0-VP-1-4f2c0dd796e9 | 2 | 2 | = 0 |
| MINOR | PP-SWR-147 | F01-c-S6a_at_elk_activep0.2-VP-2-d872867a4628 | 2 | 2 | = 0 |
| MINOR | PP-SWR-032 | F01-c-S7b_at_elk_activep0-VP-3-49da026818a4 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S7b_at_elk_activep0-VP-3-49da026818a4 | 2 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S7b_at_elk_activep0.2-VP-4-f795c4fb5490 | 2 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0-VP-5-42538a2f21dc | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0-VP-5-42538a2f21dc | 2 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0.2-VP-0-8ef2cfb0b06f | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | F01-c-S8b_at_elk_activep0.2-VP-0-8ef2cfb0b06f | 2 | 1 | <= 0 |
| MINOR | PP-SWR-147 | F20-a-S6a_at_elk_activep0-VP-3-3e3164786ba0 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 2 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 3 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 5 | 10 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 6 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 7 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 8 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 9 | 6 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-0-1467a0e9844f | 10 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 2 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 3 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 5 | 10 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 6 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 7 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 8 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 9 | 6 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-1-15c9123704b8 | 10 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 2 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 3 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 5 | 10 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 6 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 7 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 8 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 9 | 6 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-2-b56ea41bbee2 | 10 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 2 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 3 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 5 | 10 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 6 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 7 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 8 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 9 | 6 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-3-0970d8d23b03 | 10 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 2 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 3 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 5 | 10 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 6 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 7 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 8 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 9 | 6 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-4-e79aef633429 | 10 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 2 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 3 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 5 | 10 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 6 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 7 | 4 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 8 | 8 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 9 | 6 | = 0 |
| BLOCKER | PP-SWR-177 | G01-S1c-VP-5-38898514a806 | 10 | 8 | = 0 |
| MINOR | PP-SWR-147 | F04-b-S4a_at_lka_activep0-VP-2-f5d11e8f860b-open | 1 | 152 | = 0 |
| MINOR | PP-SWR-147 | F04-b-S4a_at_lka_activep0.2-VP-3-7e0ed1d4ce66-open | 1 | 142 | = 0 |
| MINOR | PP-SWR-147 | F04-d-S4a_at_lka_activep0-VP-0-5930bce5ca82-open | 1 | 174 | = 0 |
| MINOR | PP-SWR-147 | F04-d-S4a_at_lka_activep0.2-VP-1-543a4e04d285-open | 1 | 168 | = 0 |
| MINOR | PP-SWR-147 | F04-b-S5a_at_elk_activep0-VP-4-da11508ff66a-open | 1 | 138 | = 0 |
| MINOR | PP-SWR-147 | F04-b-S5a_at_elk_activep0.2-VP-5-30b0b8867e9a-open | 1 | 114 | = 0 |
| MINOR | PP-SWR-147 | F04-d-S5a_at_elk_activep0-VP-2-4d2841b06bc3-open | 1 | 152 | = 0 |
| MINOR | PP-SWR-147 | F04-d-S5a_at_elk_activep0.2-VP-3-098aae9c6551-open | 1 | 142 | = 0 |
| MINOR | PP-SWR-147 | F04-b-S7b_at_elk_activep0-VP-1-12abb5a521b4-open | 1 | 310 | = 0 |
| MINOR | PP-SWR-147 | F04-b-S7b_at_elk_activep0.2-VP-2-c607d83af8de-open | 1 | 302 | = 0 |

## Bộ theo khía cạnh

| Bộ | Khía cạnh | Lần chạy | Kết luận | BLOCKER | MAJOR | MINOR |
|---|---|---|---|---|---|---|
| B0 | Conformance | — | Đạt C1, C2; Tích hợp được | — | — | — |
| B1 | Nominal | 2998 | Không đạt | 66 | 0 | 172 |
| B2 | Regulatory | 1975 | Không đạt | 64 | 0 | 89 |
| B3 | Performance limit | 1320 | Không đạt | 10 | 0 | 66 |
| B4 | Robustness | 3004 | Không đạt | 61 | 0 | 195 |
| B5 | Degradation and refusal | 1062 | Không đạt | 26 | 0 | 76 |
| B6 | Comfort | 2998 | Không đạt | 66 | 0 | 172 |
| B7 | Flexibility | 1727 | Không đạt | 6 | 0 | 27 |
| B8 | Compute | 7322 | Không đạt | 137 | 0 | 433 |

## Số lần chạy

```json
{
 "planned": 7322,
 "executed": 7322,
 "failed": 527,
 "failed_out_of_scope": 378,
 "errors": 0,
 "execution_faults": 0,
 "not_judged": 4,
 "partial": false
}
```

## Flexibility

Cùng bản build và bộ calibration trên mọi profile (mục 8.3). Ô là giá trị xấu nhất của profile trên các ca chạy đủ mọi profile; **đậm** là profile tệ nhất của chỉ số. Bộ chạy là B7. Tỉ lệ đạt requirement: số requirement không trượt ở lần chạy nào của profile, chia số requirement được chấm trên profile đó.

| Profile | Lần chạy | Tỉ lệ đạt requirement | Requirement trượt | PP-SWR-002 a_y thêm vào lớn nhất khi đưa về giữa | PP-SWR-004 Jerk ngang RMS của path 0–1 s khi HWA lái | PP-SWR-004 Jerk ngang lớn nhất của path khi HWA lái (trung bình 0,5 s) | PP-SWR-004 Tốc độ quay vô lăng RMS khi HWA lái, vòng kín | PP-SWR-050 Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất | PP-SWR-053 Thời gian đưa xe về giữa (lệch ≤ 0,1 m) | PP-SWR-057 Khoảng cách ngang nhỏ nhất từ thân xe tới xe lớn khi ngang hàng | PP-SWR-059 Thời gian từ lúc hết ngang hàng tới lúc lệch ≤ 0,1 m | PP-SWR-081 Thời lượng path LKA tới COMPLETED | PP-SWR-082 Thời lượng path ELK tới COMPLETED | PP-SWR-087 DTLE LKA nhỏ nhất |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VP-0 | 528 | 91.4% | PP-SWR-032, PP-SWR-071, PP-SWR-090 | 1.23 | 0.287 | 1.58 | 0.183 | 0.772 | 3.48 | 0.588 | 1.65 | **5.72** | **5.27** | **-1.03** |
| VP-1 | 328 | 97.2% | PP-SWR-032 | **1.46** | **0.303** | **1.58** | **0.184** | 0.708 | 3.2 | 0.558 | 1.5 | 5.72 | 5.25 | 0.036 |
| VP-2 | 187 | 88.9% | PP-SWR-032, PP-SWR-084, PP-SWR-090, PP-SWR-094 | 1.27 | 0.287 | 1.58 | 0.183 | 0.759 | 3.41 | 0.483 | 1.7 | 5.67 | 5.22 | 0.0347 |
| VP-3 | 186 | 88.6% | PP-SWR-071, PP-SWR-084, PP-SWR-090, PP-SWR-094 | 1.22 | 0.288 | 1.57 | 0.183 | 0.776 | 3.5 | 0.433 | 1.67 | 5.65 | 5.22 | 0.019 |
| VP-4 | 184 | 85.7% | PP-SWR-032, PP-SWR-071, PP-SWR-084, PP-SWR-090, PP-SWR-094 | 1.17 | 0.288 | 1.57 | 0.183 | **0.79** | **3.57** | 0.41 | **1.72** | 5.65 | 5.2 | 0.0194 |
| VP-5 | 314 | 86.5% | PP-SWR-032, PP-SWR-084, PP-SWR-086, PP-SWR-090, PP-SWR-094 | 0.126 | 0.288 | 1.57 | 0.17 | 0.45 | 1.95 | **0.287** | 1.72 | 5.52 | 5.12 | 0.0194 |

| Chỉ số | Độ chênh lớn nhất giữa profile | Độ chênh nhỏ nhất | Profile tệ nhất |
|---|---|---|---|
| PP-SWR-002 a_y thêm vào lớn nhất khi đưa về giữa | 1.46 | 0 | VP-1 |
| PP-SWR-004 Jerk ngang RMS của path 0–1 s khi HWA lái | 0.0635 | 9.68e-10 | VP-1 |
| PP-SWR-004 Jerk ngang lớn nhất của path khi HWA lái (trung bình 0,5 s) | 0.446 | 0 | VP-1 |
| PP-SWR-004 Tốc độ quay vô lăng RMS khi HWA lái, vòng kín | 0.0531 | 0.000169 | VP-1 |
| PP-SWR-050 Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất | 0.79 | 0 | VP-4 |
| PP-SWR-053 Thời gian đưa xe về giữa (lệch ≤ 0,1 m) | 0.51 | 0 | VP-4 |
| PP-SWR-057 Khoảng cách ngang nhỏ nhất từ thân xe tới xe lớn khi ngang hàng | 0.301 | 0.169 | VP-5 |
| PP-SWR-059 Thời gian từ lúc hết ngang hàng tới lúc lệch ≤ 0,1 m | 1.72 | 0 | VP-4 |
| PP-SWR-081 Thời lượng path LKA tới COMPLETED | 1.3 | 0.2 | VP-0 |
| PP-SWR-082 Thời lượng path ELK tới COMPLETED | 1.47 | 0 | VP-0 |
| PP-SWR-087 DTLE LKA nhỏ nhất | 1.12 | 0.00353 | VP-0 |

Requirement đạt 100 % trên mọi profile: không (VP-0, VP-1, VP-2, VP-3, VP-4, VP-5)

## Thời gian tính

5784520 chu kỳ. p95 ≤ 1.58 ms, p99 ≤ 2.51 ms (cận trên của bin), lớn nhất 1.26e+03 ms. Đo trên máy chạy SIL, gồm adapter; không khẳng định thời gian trên ECU (mục 9.1).

![Thời gian tính](figures/compute.png)

## DTLE theo v_lat

| Kịch bản | v_lat [m/s] | DTLE nhỏ nhất [m] |
|---|---|---|
| S4 | 0 | 0.0486 |
| S4 | 0.2 | -1.03 |
| S4 | 0.21 | 0.0973 |
| S4 | 0.229 | 0.0446 |
| S4 | 0.269 | 0.112 |
| S4 | 0.299 | 0.133 |
| S4 | 0.3 | 0.0469 |
| S4 | 0.305 | 0.127 |
| S4 | 0.342 | 0.148 |
| S4 | 0.363 | 0.0501 |
| S4 | 0.389 | 0.164 |
| S4 | 0.4 | 0.0435 |
| S4 | 0.419 | 0.183 |
| S4 | 0.443 | 0.185 |
| S4 | 0.465 | 0.0454 |
| S4 | 0.479 | 0.218 |
| S4 | 0.5 | 0.0575 |
| S4 | 0.504 | 0.205 |
| S4 | 0.537 | 0.199 |
| S4 | 0.554 | 0.155 |
| S4 | 0.58 | 0.146 |
| S4 | 0.6 | -1.02 |
| S4b | 0.2 | 0.0439 |
| S4b | 0.217 | 0.0831 |
| S4b | 0.239 | 0.0951 |
| S4b | 0.255 | 0.0901 |
| S4b | 0.261 | 0.108 |
| S4b | 0.299 | 0.131 |
| S4b | 0.3 | 0.0455 |
| S4b | 0.307 | 0.125 |
| S4b | 0.338 | 0.13 |
| S4b | 0.356 | 0.151 |
| S4b | 0.363 | 0.158 |
| S4b | 0.393 | 0.167 |
| S4b | 0.401 | 0.177 |
| S4b | 0.439 | 0.166 |
| S4b | 0.444 | 0.177 |
| S4b | 0.474 | 0.188 |
| S4b | 0.492 | 0.213 |
| S4b | 0.513 | 0.202 |
| S4b | 0.529 | 0.215 |
| S4b | 0.544 | 0.216 |
| S4b | 0.563 | 0.237 |
| S4b | 0.586 | 0.237 |
| S4b | 0.6 | 0.0708 |
| S5 | 0.2 | -1.03 |
| S5 | 0.21 | 0.0236 |
| S5 | 0.229 | 0.0232 |
| S5 | 0.269 | 0.0557 |
| S5 | 0.299 | 0.0636 |
| S5 | 0.3 | 0.0247 |
| S5 | 0.305 | 0.0627 |
| S5 | 0.342 | 0.0677 |
| S5 | 0.363 | 0.0768 |
| S5 | 0.389 | 0.0823 |
| S5 | 0.4 | 0.0154 |
| S5 | 0.419 | 0.0847 |
| S5 | 0.443 | 0.0912 |
| S5 | 0.465 | 0.104 |
| S5 | 0.479 | 0.107 |
| S5 | 0.5 | 0.0182 |
| S5 | 0.504 | 0.113 |
| S5 | 0.537 | 0.0253 |
| S5 | 0.554 | 0.0266 |
| S5 | 0.58 | 0.128 |
| S5 | 0.6 | -1.04 |
| S6 | 0.2 | 0.023 |
| S6 | 0.205 | 0.0461 |
| S6 | 0.261 | 0.0552 |
| S6 | 0.292 | 0.0266 |
| S6 | 0.3 | 0.0247 |
| S6 | 0.304 | 0.0582 |
| S6 | 0.357 | 0.0732 |
| S6 | 0.393 | 0.081 |
| S6 | 0.4 | 0.017 |
| S6 | 0.418 | 0.0849 |
| S6 | 0.449 | 0.0278 |
| S6 | 0.484 | 0.0946 |
| S6 | 0.5 | 0.0186 |
| S6 | 0.524 | 0.107 |
| S6 | 0.538 | 0.115 |
| S6 | 0.593 | 0.138 |
| S6 | 0.6 | 0.0173 |
| S7 | 0.2 | -1.03 |
| S7 | 0.21 | -0.146 |
| S7 | 0.229 | -0.0358 |
| S7 | 0.269 | 0.11 |
| S7 | 0.299 | 0.124 |
| S7 | 0.3 | 0.12 |
| S7 | 0.305 | 0.125 |
| S7 | 0.342 | 0.137 |
| S7 | 0.363 | 0.15 |
| S7 | 0.389 | 0.161 |
| S7 | 0.4 | -1.03 |
| S7 | 0.419 | 0.17 |
| S7 | 0.443 | 0.181 |
| S7 | 0.465 | 0.198 |
| S7 | 0.479 | 0.204 |
| S7 | 0.5 | 0.2 |
| S7 | 0.504 | 0.215 |
| S7 | 0.537 | 0.221 |
| S7 | 0.554 | 0.233 |
| S7 | 0.58 | 0.243 |
| S7 | 0.6 | 0.133 |
| S8 | 0.2 | 0.0796 |
| S8 | 0.21 | 0.0911 |
| S8 | 0.229 | 0.0963 |
| S8 | 0.269 | 0.11 |
| S8 | 0.299 | 0.124 |
| S8 | 0.3 | 0.12 |
| S8 | 0.305 | 0.125 |
| S8 | 0.342 | 0.137 |
| S8 | 0.363 | 0.15 |
| S8 | 0.389 | 0.161 |
| S8 | 0.4 | 0.159 |
| S8 | 0.419 | 0.17 |
| S8 | 0.443 | 0.181 |
| S8 | 0.465 | 0.198 |
| S8 | 0.479 | 0.204 |
| S8 | 0.5 | 0.199 |
| S8 | 0.504 | 0.215 |
| S8 | 0.537 | 0.221 |
| S8 | 0.554 | 0.233 |
| S8 | 0.58 | 0.243 |
| S8 | 0.6 | 0.133 |
| S8 | 0.7 | 0.196 |
| S8b | 0.5 | -0.352 |
| S8c | 0.4 | 0.241 |

![DTLE theo v_lat](figures/dtle_v_lat.png)
