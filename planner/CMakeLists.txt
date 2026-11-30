cmake_minimum_required(VERSION 3.20)
project(pp_planner VERSION 0.3.0 LANGUAGES C)

if(DEFINED PP_T7 AND NOT PP_T7 STREQUAL "quintic_duration")
    message(FATAL_ERROR "planner always uses quintic_duration. Configure research/generator for lab variants.")
endif()
if(PP_T7_TELEMETRY OR PP_REF_SAMPLED OR PP_AY_MARGIN_GATE)
    message(FATAL_ERROR "Research switches require the research/generator entry point.")
endif()

set(PP_PLANNER_DIR "${CMAKE_CURRENT_SOURCE_DIR}")
set(PP_T7_NAME quintic_duration)
set(PP_T7_SOURCES "${PP_PLANNER_DIR}/src/generators/quintic_duration.c")
set(PP_T7_QUINTIC_SEARCH_SOURCES
    "${PP_PLANNER_DIR}/src/generators/t7_common.c"
    "${PP_PLANNER_DIR}/src/generators/quintic.c")
set(PP_T7_HEADER generators/quintic_duration.h)
set(PP_T7_TELEMETRY OFF)
set(PP_T7_DEFINES "")
set(PP_T7_INCLUDE_DIRS "")
set(PP_T7_CALIBRATION "")
set(PP_T7_FILES_LIST "")
set(PP_T7_TESTS "")
set(PP_LKAELK_DEFINES "")

include(cmake/build_planner.cmake)
