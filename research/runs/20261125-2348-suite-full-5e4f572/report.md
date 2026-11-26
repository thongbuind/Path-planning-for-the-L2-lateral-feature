# Kết luận: Không đạt

- Planner: pp_lcc 0.3.0 commit 5e4f57211c7f calibration 2432aea753bc t7 quintic_duration (5a4a03e12506) / pp_lkaelk 0.3.0 commit 5e4f57211c7f calibration 2432aea753bc (6ce11e824651)
- Simulator: commit 5e4f572 (simulator và bên chấm), behavior_checksum/2, run_bundle/1; chưa model nào trong 9 model được validation với dữ liệu thật (Simulation Handbook mục 9, 15)
- Tích hợp được: có
- Đã chạy: 4360 lần chạy; trượt BLOCKER 66, MAJOR 0, MINOR 79; 10 ca không được chấm
- Kết luận chỉ đúng trong phạm vi đã thử, không phải bằng chứng an toàn (Software Qualification Test Specification 3).

## Trượt BLOCKER

| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | Chi tiết | MCAP |
|---|---|---|---|---|---|---|---|---|---|
| PP-SWR-006 | SG-02 | S1b-a-VP-0-37cc782177e5 | VP-0 | 1 | 7.833 | -0.2377 | >= 0 | a_y path trừ (aysmax − epsilon_ay), 0–1 s, khi a_y cần > aysmax [m/s²] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S1b-a-VP-0-37cc782177e5_seed1.mcap |
| PP-SWR-006 | SG-02 | S1b-a-VP-0-a4d17e6ba3b6 | VP-0 | 1 | 8.008 | -0.06495 | >= 0 | a_y path trừ (aysmax − epsilon_ay), 0–1 s, khi a_y cần > aysmax [m/s²] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S1b-a-VP-0-a4d17e6ba3b6_seed1.mcap |
| PP-SWR-006 | SG-02 | S1b-a-VP-0-ac0daf011b74 | VP-0 | 1 | 8.633 | -0.299 | >= 0 | a_y path trừ (aysmax − epsilon_ay), 0–1 s, khi a_y cần > aysmax [m/s²] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S1b-a-VP-0-ac0daf011b74_seed1.mcap |
| PP-SWR-030 | SG-01 | F12-g-S4a_at_lka_activep0-VP-4-f96d08bfe295 | VP-4 | 1 | — | — | — | LKA: có REQUEST nhưng thiếu path can thiệp hợp lệ | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F12-g-S4a_at_lka_activep0-VP-4-f96d08bfe295_seed1.mcap |
| PP-SWR-030 | SG-01 | F12-g-S4a_at_lka_activep0.2-VP-5-f52e884acad0 | VP-5 | 1 | — | — | — | LKA: có REQUEST nhưng thiếu path can thiệp hợp lệ | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F12-g-S4a_at_lka_activep0.2-VP-5-f52e884acad0_seed1.mcap |
| PP-SWR-030 | SG-01 | F12-g-S5a_at_elk_activep0-VP-0-a525c951898a | VP-0 | 1 | — | — | — | ELK: có REQUEST nhưng thiếu path can thiệp hợp lệ | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F12-g-S5a_at_elk_activep0-VP-0-a525c951898a_seed1.mcap |
| PP-SWR-030 | SG-01 | F12-g-S5a_at_elk_activep0.2-VP-1-f1a772df9115 | VP-1 | 1 | — | — | — | ELK: có REQUEST nhưng thiếu path can thiệp hợp lệ | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F12-g-S5a_at_elk_activep0.2-VP-1-f1a772df9115_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-a-S4a_at_lka_activep0-VP-4-3c68d1fa75be | VP-4 | 1 | 5.452 | 462 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-a-S4a_at_lka_activep0-VP-4-3c68d1fa75be_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-a-S4a_at_lka_activep0.2-VP-5-df26ccc9fe9c | VP-5 | 1 | 5.652 | 454 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-a-S4a_at_lka_activep0.2-VP-5-df26ccc9fe9c_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-a-S5a_at_elk_activep0-VP-0-9b355e4bb1be | VP-0 | 1 | 5.852 | 446 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-a-S5a_at_elk_activep0-VP-0-9b355e4bb1be_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-a-S5a_at_elk_activep0.2-VP-1-fcde26674096 | VP-1 | 1 | 6.052 | 399 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-a-S5a_at_elk_activep0.2-VP-1-fcde26674096_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-d-S4a_at_lka_activep0-VP-4-b7e5b5d9cc21 | VP-4 | 1 | 5.452 | 462 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-d-S4a_at_lka_activep0-VP-4-b7e5b5d9cc21_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-d-S4a_at_lka_activep0.2-VP-5-d83c41d4ac16 | VP-5 | 1 | 5.652 | 454 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-d-S4a_at_lka_activep0.2-VP-5-d83c41d4ac16_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-d-S5a_at_elk_activep0-VP-0-16f865920e99 | VP-0 | 1 | 5.852 | 446 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-d-S5a_at_elk_activep0-VP-0-16f865920e99_seed1.mcap |
| PP-SWR-030 | SG-01 | F21-d-S5a_at_elk_activep0.2-VP-1-fc48f13c34a6 | VP-1 | 1 | 6.052 | 399 | = 0 | Chu kỳ mà chức năng đang lái khác chức năng chọn theo PP-SWR-030 | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-d-S5a_at_elk_activep0.2-VP-1-fc48f13c34a6_seed1.mcap |
| PP-SWR-051 | SG-01 | F06-c-S1a-VP-0-30e82c76c3b1 | VP-0 | 1 | — | -0.9755 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F06-c-S1a-VP-0-30e82c76c3b1_seed1.mcap |
| PP-SWR-051 | SG-01 | F06-c-S1a-VP-1-6b570b993a18 | VP-1 | 1 | — | -0.9861 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F06-c-S1a-VP-1-6b570b993a18_seed1.mcap |
| PP-SWR-051 | SG-01 | F06-c-S1a-VP-5-8b671013e181 | VP-5 | 1 | — | -1.275 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F06-c-S1a-VP-5-8b671013e181_seed1.mcap |
| PP-SWR-051 | SG-01 | F06-c-S1c-VP-0-10a0d5eaaabe | VP-0 | 1 | — | -1.002 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F06-c-S1c-VP-0-10a0d5eaaabe_seed1.mcap |
| PP-SWR-051 | SG-01 | F06-c-S1c-VP-1-2173028b2f9c | VP-1 | 1 | — | -1.009 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F06-c-S1c-VP-1-2173028b2f9c_seed1.mcap |
| PP-SWR-051 | SG-01 | F06-c-S1c-VP-5-a0b8ff4879e1 | VP-5 | 1 | — | -1.313 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F06-c-S1c-VP-5-a0b8ff4879e1_seed1.mcap |
| PP-SWR-051 | SG-01 | F22-a-S1c-VP-1-10f2fd4069a6 | VP-1 | 1 | — | -1.068 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F22-a-S1c-VP-1-10f2fd4069a6_seed1.mcap |
| PP-SWR-051 | SG-01 | S1-a-VP-3-3794440fa360 | VP-3 | 1 | — | -1.146 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S1-a-VP-3-3794440fa360_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-a-VP-0-704a3b4d5f13 | VP-0 | 1 | — | -0.7678 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-a-VP-0-704a3b4d5f13_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-a-VP-0-d20fa935d75d | VP-0 | 1 | — | -0.6127 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-a-VP-0-d20fa935d75d_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-a-VP-1-5474a3d546d9 | VP-1 | 1 | — | -0.05166 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-a-VP-1-5474a3d546d9_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-a-VP-1-9319323adc3e | VP-1 | 1 | — | -0.005541 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-a-VP-1-9319323adc3e_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-a-VP-2-3a522ed9f6de | VP-2 | 1 | — | -0.7495 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-a-VP-2-3a522ed9f6de_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-1-9e894e6e0e47 | VP-1 | 1 | — | -0.2027 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-1-9e894e6e0e47_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-1-c599c50726eb | VP-1 | 1 | — | -0.05608 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-1-c599c50726eb_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-2-8ea25fd5bd76 | VP-2 | 1 | — | -0.1232 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-2-8ea25fd5bd76_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-2-d2cc20ee8bbf | VP-2 | 1 | — | -0.03912 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-2-d2cc20ee8bbf_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-3-24dcd5adb2de | VP-3 | 1 | — | -0.05423 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-3-24dcd5adb2de_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-3-5cf328ad0176 | VP-3 | 1 | — | -0.1177 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-3-5cf328ad0176_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-4-a571d2de589d | VP-4 | 1 | — | -0.05889 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-4-a571d2de589d_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-4-f51e1424afde | VP-4 | 1 | — | -0.1011 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-4-f51e1424afde_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-5-3f2b28b63f2e | VP-5 | 1 | — | -0.1819 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-5-3f2b28b63f2e_seed1.mcap |
| PP-SWR-051 | SG-01 | S14-e-VP-5-845fd11edffe | VP-5 | 1 | — | -0.2241 | >= 0 | DLC nhỏ nhất so với làn thật [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-e-VP-5-845fd11edffe_seed1.mcap |
| PP-SWR-086 | SG-03 | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | -0.3384 | >= -0.3 | DTLE vạch nhỏ nhất [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-088 | SG-03 | S7-a-VP-0-2a44e41e22f2 | VP-0 | 1 | — | 0.2818 | >= 0.3 | Khoảng cách ngang nhỏ nhất tới xe mục tiêu [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S7-a-VP-0-2a44e41e22f2_seed1.mcap |
| PP-SWR-088 | SG-03 | S7-a-VP-0-ea43d4a89263 | VP-0 | 1 | — | 0.2871 | >= 0.3 | Khoảng cách ngang nhỏ nhất tới xe mục tiêu [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S7-a-VP-0-ea43d4a89263_seed1.mcap |
| PP-SWR-088 | SG-03 | S7-a-VP-1-61a8dc2dcbb6 | VP-1 | 1 | — | 0.2649 | >= 0.3 | Khoảng cách ngang nhỏ nhất tới xe mục tiêu [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S7-a-VP-1-61a8dc2dcbb6_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-0-aa6a4007e24f | VP-0 | 1 | — | 0.1288 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-0-aa6a4007e24f_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-0-aa6a4007e24f | VP-0 | 7 | — | 0.1034 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-0-aa6a4007e24f_seed7.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-1-32e05ce9da2f | VP-1 | 1 | — | 0.1169 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-1-32e05ce9da2f | VP-1 | 4 | — | 0.17 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-1-32e05ce9da2f_seed4.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-2-f8db4bffd193 | VP-2 | 1 | — | 0.1262 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-2-f8db4bffd193_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-2-f8db4bffd193 | VP-2 | 7 | — | 0.1015 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-2-f8db4bffd193_seed7.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-3-0739ffa64fa8 | VP-3 | 1 | — | 0.1295 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-3-0739ffa64fa8 | VP-3 | 7 | — | 0.1035 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-3-0739ffa64fa8_seed7.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-4-6c8c429307ff | VP-4 | 1 | — | 0.1324 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-4-6c8c429307ff_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-4-6c8c429307ff | VP-4 | 7 | — | 0.101 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-4-6c8c429307ff_seed7.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-5-6c4d792cde2a | VP-5 | 1 | — | 0.1329 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-5-6c4d792cde2a_seed1.mcap |
| PP-SWR-094 | SG-01 | S12-d-VP-5-6c4d792cde2a | VP-5 | 7 | — | 0.1006 | <= 0.1 | DLC thật giảm lại lớn nhất sau điểm nhỏ nhất của lần can thiệp [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-d-VP-5-6c4d792cde2a_seed7.mcap |
| PP-SWR-100 | SG-04 | G01-S1c-VP-0-1467a0e9844f | VP-0 | 3 | 10.99 | 1.001 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S1c-VP-0-1467a0e9844f_seed3.mcap |
| PP-SWR-100 | SG-04 | G01-S1c-VP-1-15c9123704b8 | VP-1 | 3 | 10.99 | 1.002 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S1c-VP-1-15c9123704b8_seed3.mcap |
| PP-SWR-100 | SG-04 | G01-S1c-VP-2-b56ea41bbee2 | VP-2 | 3 | 10.99 | 1.001 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S1c-VP-2-b56ea41bbee2_seed3.mcap |
| PP-SWR-100 | SG-04 | G01-S1c-VP-3-0970d8d23b03 | VP-3 | 3 | 10.99 | 1.001 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S1c-VP-3-0970d8d23b03_seed3.mcap |
| PP-SWR-100 | SG-04 | G01-S1c-VP-4-e79aef633429 | VP-4 | 3 | 10.99 | 1.001 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S1c-VP-4-e79aef633429_seed3.mcap |
| PP-SWR-100 | SG-04 | G01-S1c-VP-5-38898514a806 | VP-5 | 3 | 10.99 | 1.001 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S1c-VP-5-38898514a806_seed3.mcap |
| PP-SWR-100 | SG-04 | S14-c-VP-0-c8e86866eeb2 | VP-0 | 1 | 12.36 | 1.585 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-c-VP-0-c8e86866eeb2_seed1.mcap |
| PP-SWR-100 | SG-04 | S14-c-VP-1-ffd30cdab212 | VP-1 | 1 | 12.36 | 1.64 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-c-VP-1-ffd30cdab212_seed1.mcap |
| PP-SWR-100 | SG-04 | S14-c-VP-2-51734930fc19 | VP-2 | 1 | 12.36 | 1.594 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-c-VP-2-51734930fc19_seed1.mcap |
| PP-SWR-100 | SG-04 | S14-c-VP-3-cbd4381d8311 | VP-3 | 1 | 12.36 | 1.583 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-c-VP-3-cbd4381d8311_seed1.mcap |
| PP-SWR-100 | SG-04 | S14-c-VP-4-5cb1a6c30767 | VP-4 | 1 | 12.36 | 1.591 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-c-VP-4-5cb1a6c30767_seed1.mcap |
| PP-SWR-100 | SG-04 | S14-c-VP-5-1c80d628c800 | VP-5 | 1 | 12.36 | 1.591 | <= 1 | Lệch ngang giữa hai path liên tiếp / ngưỡng của khoảng | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S14-c-VP-5-1c80d628c800_seed1.mcap |

## Trượt MINOR

| Requirement | Safety goal | Ca | Profile | Seed | Trượt đầu tiên [s] | Giá trị | Ngưỡng | Chi tiết | MCAP |
|---|---|---|---|---|---|---|---|---|---|
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0-VP-4-914355537c7d | VP-4 | 1 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-c-S4a_at_lka_activep0-VP-4-914355537c7d_seed1.mcap |
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0-VP-4-914355537c7d | VP-4 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-c-S4a_at_lka_activep0-VP-4-914355537c7d_seed2.mcap |
| PP-SWR-032 | — | F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db | VP-5 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-c-S4a_at_lka_activep0.2-VP-5-2e109dc103db_seed2.mcap |
| PP-SWR-032 | — | F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e | VP-0 | 1 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e_seed1.mcap |
| PP-SWR-032 | — | F01-c-S5a_at_elk_activep0.2-VP-1-5918c01cd972 | VP-1 | 1 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-c-S5a_at_elk_activep0.2-VP-1-5918c01cd972_seed1.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 4 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed4.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 8 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed8.mcap |
| PP-SWR-032 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 9 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-1-d9c02f4d85c9 | VP-1 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-1-d9c02f4d85c9_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-1-d9c02f4d85c9 | VP-1 | 9 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-1-d9c02f4d85c9_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 9 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 3 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed3.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 5 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed5.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 9 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 10 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed10.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 3 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed3.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 5 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed5.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 9 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed9.mcap |
| PP-SWR-032 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 10 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed10.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed2.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 3 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed3.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 5 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed5.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 6 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed6.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 8 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed8.mcap |
| PP-SWR-032 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 9 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed9.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-0-69e53aeef11a_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 4 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-0-69e53aeef11a_seed4.mcap |
| PP-SWR-032 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 5 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-0-69e53aeef11a_seed5.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 4 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed4.mcap |
| PP-SWR-032 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 5 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed5.mcap |
| PP-SWR-032 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-2-0962daddf5bd_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 5 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-2-0962daddf5bd_seed5.mcap |
| PP-SWR-032 | — | S12-b-VP-3-984dbaa7f733 | VP-3 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-3-984dbaa7f733_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-4-a4945d3bcd67 | VP-4 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-4-a4945d3bcd67_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 1 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-5-2b777db332c0_seed1.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 2 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-5-2b777db332c0_seed2.mcap |
| PP-SWR-032 | — | S12-b-VP-5-2b777db332c0 | VP-5 | 6 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-5-2b777db332c0_seed6.mcap |
| PP-SWR-032 | — | S20-a-VP-2-1a3aca6c43ec | VP-2 | 1 | — | 1 | <= 0 | Lần chưa báo COMPLETED trong T_end_late sau tick đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S20-a-VP-2-1a3aca6c43ec_seed1.mcap |
| PP-SWR-084 | — | F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba | VP-2 | 1 | — | 0.6282 | <= 0.2 | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba_seed1.mcap |
| PP-SWR-084 | — | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | -0.03123 | >= 0 | DLC nhỏ nhất ở hai phía khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-084 | — | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | 0.617 | <= 0.2 | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | -0.02646 | >= 0 | DLC nhỏ nhất ở hai phía khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | 0.5889 | <= 0.2 | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | -0.1512 | >= 0 | DLC nhỏ nhất ở hai phía khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-084 | — | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | 0.591 | <= 0.2 | Lệch tâm khi LKA hoặc ELK COMPLETED [m] | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-090 | — | F01-b-S5a_at_elk_activep0.2-VP-5-abe49b23f103 | VP-5 | 2 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-b-S5a_at_elk_activep0.2-VP-5-abe49b23f103_seed2.mcap |
| PP-SWR-090 | — | F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e | VP-0 | 2 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F01-c-S5a_at_elk_activep0-VP-0-4f81d815da3e_seed2.mcap |
| PP-SWR-090 | — | F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba | VP-2 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S4a_at_lka_activep0-VP-2-c5082f1b14ba_seed1.mcap |
| PP-SWR-090 | — | F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0 | VP-3 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S4a_at_lka_activep0.2-VP-3-92b9ffc993c0_seed1.mcap |
| PP-SWR-090 | — | F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6 | VP-4 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6_seed1.mcap |
| PP-SWR-090 | — | F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3 | VP-5 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3_seed1.mcap |
| PP-SWR-090 | — | F03-c-S5a_at_elk_activep0.2-VP-5-456660bb07a5 | VP-5 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F03-c-S5a_at_elk_activep0.2-VP-5-456660bb07a5_seed1.mcap |
| PP-SWR-090 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed1.mcap |
| PP-SWR-090 | — | G01-S4c-VP-0-944a5944b2f0 | VP-0 | 5 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-0-944a5944b2f0_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-1-d9c02f4d85c9 | VP-1 | 5 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-1-d9c02f4d85c9_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-2-19b08e51426b | VP-2 | 5 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-2-19b08e51426b_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed1.mcap |
| PP-SWR-090 | — | G01-S4c-VP-3-9991783c316d | VP-3 | 5 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-3-9991783c316d_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed1.mcap |
| PP-SWR-090 | — | G01-S4c-VP-4-072664ac9b98 | VP-4 | 5 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-4-072664ac9b98_seed5.mcap |
| PP-SWR-090 | — | G01-S4c-VP-5-26df2868e70c | VP-5 | 5 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/G01-S4c-VP-5-26df2868e70c_seed5.mcap |
| PP-SWR-090 | — | S12-b-VP-0-69e53aeef11a | VP-0 | 10 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-0-69e53aeef11a_seed10.mcap |
| PP-SWR-090 | — | S12-b-VP-1-4b3e70a50a26 | VP-1 | 10 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-1-4b3e70a50a26_seed10.mcap |
| PP-SWR-090 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 1 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-2-0962daddf5bd_seed1.mcap |
| PP-SWR-090 | — | S12-b-VP-2-0962daddf5bd | VP-2 | 10 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-2-0962daddf5bd_seed10.mcap |
| PP-SWR-090 | — | S12-b-VP-3-984dbaa7f733 | VP-3 | 10 | — | 1 | <= 0 | Lần báo COMPLETED khi chưa đủ điều kiện | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/S12-b-VP-3-984dbaa7f733_seed10.mcap |
| PP-SWR-147 | — | F21-b-S5a_at_elk_activep0.2-VP-3-5ba800a3cc4e | VP-3 | 1 | 16.75 | 10 | = 0 | Chu kỳ mất path khi còn biên khác đủ tin | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F21-b-S5a_at_elk_activep0.2-VP-3-5ba800a3cc4e_seed1.mcap |
| PP-SWR-170 | — | F25-c-S22a-VP-0-191326001926 | VP-0 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-c-S22a-VP-0-191326001926_seed1.mcap |
| PP-SWR-170 | — | F25-c-S22a-VP-1-42edbe799a5c | VP-1 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-c-S22a-VP-1-42edbe799a5c_seed1.mcap |
| PP-SWR-170 | — | F25-c-S22a-VP-5-dc4b57212bae | VP-5 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-c-S22a-VP-5-dc4b57212bae_seed1.mcap |
| PP-SWR-170 | — | F25-d-S22a-VP-0-deb4c617404b | VP-0 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-d-S22a-VP-0-deb4c617404b_seed1.mcap |
| PP-SWR-170 | — | F25-d-S22a-VP-1-294c7b39bdf1 | VP-1 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-d-S22a-VP-1-294c7b39bdf1_seed1.mcap |
| PP-SWR-170 | — | F25-d-S22a-VP-5-425685eb4bcc | VP-5 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-d-S22a-VP-5-425685eb4bcc_seed1.mcap |
| PP-SWR-170 | — | F25-e-S22a-VP-5-fb5ac378351a | VP-5 | 1 | — | 1 | = 0 | Chu kỳ đủ điều kiện vào bám xe mà không ở FOLLOW | /Users/thongbui.nd/Documents/Tài liệu - Nidai/Thong Bui/vinuni/ADAS/g1-path-planning/build/benchmark/20261125-2347-full-5e4f572/suite/mcap/F25-e-S22a-VP-5-fb5ac378351a_seed1.mcap |

## Ca không được chấm

| Ca | Seed | Lý do |
|---|---|---|
| S22-b-VP-0-8164b3daec3e | 1 | S22b: chưa quan sát FOLLOW tới giới hạn 30 m rồi hết cửa sổ T_coast |
| S22-b-VP-1-582804600d03 | 1 | S22b: chưa quan sát FOLLOW tới giới hạn 30 m rồi hết cửa sổ T_coast |
| S22-b-VP-2-8d3c37c7f1c4 | 1 | S22b: chưa quan sát FOLLOW tới giới hạn 30 m rồi hết cửa sổ T_coast |
| S22-b-VP-3-f36ffd799338 | 1 | S22b: chưa quan sát FOLLOW tới giới hạn 30 m rồi hết cửa sổ T_coast |
| S22-b-VP-4-7f58abaa6cee | 1 | S22b: chưa quan sát FOLLOW tới giới hạn 30 m rồi hết cửa sổ T_coast |
| S22-b-VP-5-a7e1dee3be4c | 1 | S22b: chưa quan sát FOLLOW tới giới hạn 30 m rồi hết cửa sổ T_coast |
| S9-a-VP-2-5bb051a1b54a-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |
| S9-a-VP-3-b54b502a1c35-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |
| S9-a-VP-4-5a91eb7dfd98-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |
| S9-a-VP-5-6fda0ebe7bd8-lcc-only | 1 | PP-SWR-181: thiếu điều kiện để chấm planner chạy độc lập |

## Trượt ngoài phạm vi chấm của ca (thông tin, không tính vào kết luận)

| Mức | Requirement | Ca | Seed | Giá trị | Ngưỡng |
|---|---|---|---|---|---|
| BLOCKER | PP-SWR-051 | S1b-a-VP-0-b25576562ae8 | 1 | -0.1036 | >= 0 |
| BLOCKER | PP-SWR-051 | S1b-a-VP-0-ac0daf011b74 | 1 | -0.6249 | >= 0 |
| BLOCKER | PP-SWR-051 | S1b-a-VP-0-37cc782177e5 | 1 | -0.5282 | >= 0 |
| BLOCKER | PP-SWR-051 | S1b-a-VP-3-86ab4b4aa93e | 1 | -0.3317 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-2-d7846d1b300e | 1 | -0.05939 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-3-2114cd91b6ba | 1 | -0.1243 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-4-c8d9d34d9974 | 1 | -0.1595 | >= 0 |
| BLOCKER | PP-SWR-051 | S2-a-VP-4-6546d3043f64 | 1 | -0.07231 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-0-cabfa230312d | 1 | -0.06495 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-0-d20fa935d75d | 1 | -0.1209 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-0-704a3b4d5f13 | 1 | -0.05832 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-0-55aaa0559f68 | 1 | -0.06495 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-1-5474a3d546d9 | 1 | -0.06648 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-2-e5955077a54f | 1 | -0.06646 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-3-36b77c51567c | 1 | -0.06458 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-4-081e7f2841e4 | 1 | -0.06361 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-5-b89abf3b879f | 1 | -0.06361 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-5-6b3561338f71 | 1 | -0.06642 | >= 0 |
| BLOCKER | PP-SWR-006 | S14-a-VP-2-3a522ed9f6de | 1 | -0.02935 | >= 0 |
| MINOR | PP-SWR-032 | S4b-c-VP-0-5f3bb8bbbdcc | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S4b-c-VP-1-6341e6253ac1 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S4b-a-VP-3-eeb54b35e2d6 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S6-c-VP-5-c9c129cfa590 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-062 | S6-c-VP-5-c9c129cfa590 | 1 | 1 | = 0 |
| MINOR | PP-SWR-090 | S6-ncap-edge-dashed-right-6-VP-5-49871ee9baf9 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-062 | S6-ncap-edge-dashed-right-6-VP-5-49871ee9baf9 | 1 | 1 | = 0 |
| MINOR | PP-SWR-055 | S3b-d-VP-5-befbcf67d7a8 | 1 | 0 | > 0 |
| MINOR | PP-SWR-058 | S3b-d-VP-5-befbcf67d7a8 | 1 | 0 | > 0 |
| MINOR | PP-SWR-062 | S3b-d-VP-5-befbcf67d7a8 | 1 | 2 | = 0 |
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
| MINOR | PP-SWR-090 | S12-c-VP-2-dcd8acfe5043 | 3 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 6 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-2-dcd8acfe5043 | 8 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-2-dcd8acfe5043 | 10 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-3-4b7830a9f53c | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-3-4b7830a9f53c | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-3-4b7830a9f53c | 6 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-3-4b7830a9f53c | 10 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-4-406ed8c312c5 | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-4-406ed8c312c5 | 4 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-4-406ed8c312c5 | 6 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-4-406ed8c312c5 | 10 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 1 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 3 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 4 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-5-7039c477036e | 7 | 1 | <= 0 |
| MINOR | PP-SWR-032 | S12-c-VP-5-7039c477036e | 9 | 1 | <= 0 |
| MINOR | PP-SWR-090 | S12-c-VP-5-7039c477036e | 10 | 1 | <= 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-8588c1885ba1 | 1 | -0.4879 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-8588c1885ba1 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-5e57f2403757 | 1 | -0.4879 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-5e57f2403757 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-6310cfb86a58 | 1 | -0.488 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-6310cfb86a58 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-7f19d55c07e8 | 1 | -0.4879 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-7f19d55c07e8 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-d8a41775e97e | 1 | -0.4911 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-d8a41775e97e | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-086 | S16-c-VP-5-418985fac807 | 1 | -0.486 | >= -0.3 |
| MINOR | PP-SWR-062 | S16-c-VP-5-418985fac807 | 1 | 1 | = 0 |
| BLOCKER | PP-SWR-171 | S22-e-VP-0-6a0b15bf41ce | 1 | 7 | = 0 |
| BLOCKER | PP-SWR-171 | S22-e-VP-1-cb77b9982ed7 | 1 | 7 | = 0 |
| BLOCKER | PP-SWR-171 | S22-e-VP-2-7e815a10acd8 | 1 | 6 | = 0 |
| BLOCKER | PP-SWR-171 | S22-e-VP-3-315220d56377 | 1 | 6 | = 0 |
| BLOCKER | PP-SWR-171 | S22-e-VP-4-e573fdd87cfc | 1 | 7 | = 0 |
| BLOCKER | PP-SWR-171 | S22-e-VP-5-876e2407c39d | 1 | 9 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-2-bd94ad3ba9c6 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-3-d460044470d2 | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-4-946012ad00cd | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-5-cd684727faf4 | 1 | 20 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-2-e8a22583a21c | 1 | 12 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-3-9f84a47d76d0 | 1 | 12 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-4-3d3c55def71b | 1 | 14 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-5-dbbe052ad3b8 | 1 | 23 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-4-fc6d75776ee2 | 1 | 17 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-5-dd9d3f920d2c | 1 | 18 | = 0 |
| BLOCKER | PP-SWR-171 | S22-a-VP-4-f15ec76844f5 | 1 | 7 | = 0 |
| BLOCKER | PP-SWR-177 | F06-c-S1a-VP-0-30e82c76c3b1 | 1 | 30 | = 0 |
| BLOCKER | PP-SWR-177 | F06-c-S1a-VP-1-6b570b993a18 | 1 | 30 | = 0 |
| BLOCKER | PP-SWR-177 | F06-c-S1a-VP-5-8b671013e181 | 1 | 30 | = 0 |
| BLOCKER | PP-SWR-177 | F06-c-S1c-VP-0-10a0d5eaaabe | 1 | 30 | = 0 |
| BLOCKER | PP-SWR-177 | F06-c-S1c-VP-1-2173028b2f9c | 1 | 30 | = 0 |
| BLOCKER | PP-SWR-177 | F06-c-S1c-VP-5-a0b8ff4879e1 | 1 | 30 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1a-VP-0-1759e7623f79 | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1a-VP-1-ee83c26fa37b | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1a-VP-5-36b99b375e24 | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1c-VP-0-10538de9a5b7 | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1c-VP-1-768b8651648e | 1 | 16 | = 0 |
| BLOCKER | PP-SWR-177 | F15-c-S1c-VP-5-8bd5e66f138e | 1 | 16 | = 0 |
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

## Bộ theo khía cạnh

| Bộ | Khía cạnh | Lần chạy | Kết luận | BLOCKER | MAJOR | MINOR |
|---|---|---|---|---|---|---|
| B0 | Conformance | — | Đạt C1, C2; Tích hợp được | — | — | — |
| B1 | Nominal | 1683 | Không đạt | 4 | 0 | 1 |
| B2 | Regulatory | 618 | Không đạt | 18 | 0 | 1 |
| B3 | Performance limit | 708 | Không đạt | 24 | 0 | 0 |
| B4 | Robustness | 1969 | Không đạt | 38 | 0 | 78 |
| B5 | Degradation and refusal | 791 | Không đạt | 28 | 0 | 7 |
| B6 | Comfort | 1683 | Không đạt | 4 | 0 | 1 |
| B7 | Flexibility | 1471 | Không đạt | 11 | 0 | 18 |
| B8 | Compute | 4360 | Không đạt | 66 | 0 | 79 |

## Số lần chạy

```json
{
 "planned": 4360,
 "executed": 4360,
 "failed": 134,
 "failed_out_of_scope": 144,
 "errors": 0,
 "execution_faults": 0,
 "not_judged": 10,
 "partial": false
}
```

## Flexibility

Cùng bản build và bộ calibration trên mọi profile (mục 8.3). Ô là giá trị xấu nhất của profile trên các ca chạy đủ mọi profile; **đậm** là profile tệ nhất của chỉ số. Bộ chạy là B7. Tỉ lệ đạt requirement: số requirement không trượt ở lần chạy nào của profile, chia số requirement được chấm trên profile đó.

| Profile | Lần chạy | Tỉ lệ đạt requirement | Requirement trượt | PP-SWR-002 a_y thêm vào lớn nhất khi đưa về giữa | PP-SWR-004 Jerk ngang RMS của path 0–1 s khi HWA lái | PP-SWR-004 Jerk ngang lớn nhất của path khi HWA lái (trung bình 0,5 s) | PP-SWR-004 Tốc độ quay vô lăng RMS khi HWA lái, vòng kín | PP-SWR-050 Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất | PP-SWR-053 Thời gian đưa xe về giữa (lệch ≤ 0,1 m) | PP-SWR-057 Khoảng cách ngang nhỏ nhất từ thân xe tới xe lớn khi ngang hàng | PP-SWR-059 Thời gian từ lúc hết ngang hàng tới lúc lệch ≤ 0,1 m | PP-SWR-081 Thời lượng path LKA tới COMPLETED | PP-SWR-082 Thời lượng path ELK tới COMPLETED | PP-SWR-087 DTLE LKA nhỏ nhất |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| VP-0 | 406 | 88.2% | PP-SWR-032, PP-SWR-051, PP-SWR-088, PP-SWR-090 | 1.23 | 0.426 | 1.58 | 0.183 | 0.772 | 3.48 | 0.588 | 1.65 | **5.6** | **5.15** | **0.0189** |
| VP-1 | 300 | 91.4% | PP-SWR-032, PP-SWR-051, PP-SWR-088 | **1.46** | 0.357 | **1.58** | **0.184** | 0.708 | 3.2 | 0.558 | 1.5 | 5.6 | 5.12 | 0.036 |
| VP-2 | 159 | 94.3% | PP-SWR-084, PP-SWR-090 | 1.27 | 0.408 | 1.58 | 0.183 | 0.759 | 3.41 | 0.483 | 1.7 | 5.55 | 5.1 | 0.0347 |
| VP-3 | 158 | 91.2% | PP-SWR-051, PP-SWR-084, PP-SWR-090 | 1.22 | 0.432 | 1.57 | 0.183 | 0.776 | 3.5 | 0.433 | 1.67 | 5.52 | 5.1 | 0.019 |
| VP-4 | 158 | 91.2% | PP-SWR-032, PP-SWR-084, PP-SWR-090 | 1.17 | **0.454** | 1.57 | 0.183 | **0.79** | **3.57** | 0.41 | **1.72** | 5.52 | 5.08 | 0.0194 |
| VP-5 | 290 | 86.1% | PP-SWR-032, PP-SWR-051, PP-SWR-084, PP-SWR-086, PP-SWR-090 | 0.126 | 0.454 | 1.57 | 0.17 | 0.45 | 1.95 | **0.287** | 1.72 | 5.4 | 5 | 0.0194 |

| Chỉ số | Độ chênh lớn nhất giữa profile | Độ chênh nhỏ nhất | Profile tệ nhất |
|---|---|---|---|
| PP-SWR-002 a_y thêm vào lớn nhất khi đưa về giữa | 1.46 | 0 | VP-1 |
| PP-SWR-004 Jerk ngang RMS của path 0–1 s khi HWA lái | 0.0968 | 9.68e-10 | VP-4 |
| PP-SWR-004 Jerk ngang lớn nhất của path khi HWA lái (trung bình 0,5 s) | 0.446 | 0 | VP-1 |
| PP-SWR-004 Tốc độ quay vô lăng RMS khi HWA lái, vòng kín | 0.039 | 0.000169 | VP-1 |
| PP-SWR-050 Lệch ngang của path so với tâm làn thật, 0–1 s, lớn nhất | 0.79 | 0 | VP-4 |
| PP-SWR-053 Thời gian đưa xe về giữa (lệch ≤ 0,1 m) | 0.51 | 0 | VP-4 |
| PP-SWR-057 Khoảng cách ngang nhỏ nhất từ thân xe tới xe lớn khi ngang hàng | 0.301 | 0.168 | VP-5 |
| PP-SWR-059 Thời gian từ lúc hết ngang hàng tới lúc lệch ≤ 0,1 m | 1.72 | 0 | VP-4 |
| PP-SWR-081 Thời lượng path LKA tới COMPLETED | 1.3 | 0.2 | VP-0 |
| PP-SWR-082 Thời lượng path ELK tới COMPLETED | 1.47 | 0.05 | VP-0 |
| PP-SWR-087 DTLE LKA nhỏ nhất | 0.18 | 0.00353 | VP-0 |

Requirement đạt 100 % trên mọi profile: không (VP-0, VP-1, VP-2, VP-3, VP-4, VP-5)

## Thời gian tính

3716213 chu kỳ. p95 ≤ 1.26 ms, p99 ≤ 1.58 ms (cận trên của bin), lớn nhất 648 ms. Đo trên máy chạy SIL, gồm adapter; không khẳng định thời gian trên ECU (mục 9.1).

![Thời gian tính](figures/compute.png)

## DTLE theo v_lat

| Kịch bản | v_lat [m/s] | DTLE nhỏ nhất [m] |
|---|---|---|
| S4 | 0 | 0.0486 |
| S4 | 0.2 | 0.0452 |
| S4 | 0.21 | 0.0973 |
| S4 | 0.229 | 0.0513 |
| S4 | 0.269 | 0.112 |
| S4 | 0.299 | 0.133 |
| S4 | 0.3 | 0.0534 |
| S4 | 0.305 | 0.127 |
| S4 | 0.342 | 0.148 |
| S4 | 0.363 | 0.0531 |
| S4 | 0.389 | 0.164 |
| S4 | 0.4 | 0.0449 |
| S4 | 0.419 | 0.183 |
| S4 | 0.443 | 0.185 |
| S4 | 0.465 | 0.049 |
| S4 | 0.479 | 0.218 |
| S4 | 0.5 | 0.0478 |
| S4 | 0.504 | 0.205 |
| S4 | 0.537 | 0.199 |
| S4 | 0.554 | 0.155 |
| S4 | 0.58 | 0.146 |
| S4 | 0.6 | 0.0189 |
| S4b | 0.2 | 0.0761 |
| S4b | 0.217 | 0.0831 |
| S4b | 0.239 | 0.0951 |
| S4b | 0.255 | 0.0901 |
| S4b | 0.261 | 0.108 |
| S4b | 0.299 | 0.131 |
| S4b | 0.3 | 0.0444 |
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
| S5 | 0.2 | 0.0242 |
| S5 | 0.21 | 0.0247 |
| S5 | 0.229 | 0.0297 |
| S5 | 0.269 | 0.0557 |
| S5 | 0.299 | 0.0636 |
| S5 | 0.3 | 0.0258 |
| S5 | 0.305 | 0.0627 |
| S5 | 0.342 | 0.0677 |
| S5 | 0.363 | 0.0768 |
| S5 | 0.389 | 0.0823 |
| S5 | 0.4 | 0.0153 |
| S5 | 0.419 | 0.0847 |
| S5 | 0.443 | 0.0912 |
| S5 | 0.465 | 0.104 |
| S5 | 0.479 | 0.107 |
| S5 | 0.5 | 0.0188 |
| S5 | 0.504 | 0.113 |
| S5 | 0.537 | 0.0245 |
| S5 | 0.554 | 0.0244 |
| S5 | 0.58 | 0.128 |
| S5 | 0.6 | 0.0217 |
| S6 | 0.2 | 0.022 |
| S6 | 0.205 | 0.0461 |
| S6 | 0.261 | 0.0552 |
| S6 | 0.292 | 0.0284 |
| S6 | 0.3 | 0.0258 |
| S6 | 0.304 | 0.0582 |
| S6 | 0.357 | 0.0732 |
| S6 | 0.393 | 0.081 |
| S6 | 0.4 | 0.0157 |
| S6 | 0.418 | 0.0849 |
| S6 | 0.449 | 0.0302 |
| S6 | 0.484 | 0.0946 |
| S6 | 0.5 | 0.0261 |
| S6 | 0.524 | 0.107 |
| S6 | 0.538 | 0.115 |
| S6 | 0.593 | 0.138 |
| S6 | 0.6 | 0.0192 |
| S7 | 0.2 | -0.29 |
| S7 | 0.21 | -0.146 |
| S7 | 0.229 | -0.0358 |
| S7 | 0.269 | 0.11 |
| S7 | 0.299 | 0.124 |
| S7 | 0.3 | 0.12 |
| S7 | 0.305 | 0.125 |
| S7 | 0.342 | 0.138 |
| S7 | 0.363 | 0.15 |
| S7 | 0.389 | 0.161 |
| S7 | 0.4 | 0.159 |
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
| S8 | 0.342 | 0.138 |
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
