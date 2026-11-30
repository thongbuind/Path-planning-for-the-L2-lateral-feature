# Đọc bởi CMakeLists.txt của lab khi PP_T7=qp_jerk_admm_teacher. Đường dẫn theo PP_T7_SOURCE_DIR, trong ngoặc kép.
set(PP_T7_SOURCES "${PP_T7_SOURCE_DIR}/src/qp_jerk_admm_teacher.c")
set(PP_T7_HEADER qp_jerk_admm_teacher.h)
set(PP_T7_INCLUDE_DIRS "${PP_T7_SOURCE_DIR}/src")
set(PP_T7_TESTS "${PP_T7_SOURCE_DIR}/tests/test_qp_jerk_admm_teacher.c")
# Đặc trưng MLP dùng chung với các generator MLP.
include("${PP_T7_SOURCE_DIR}/../mlp/c/mlp.cmake")
