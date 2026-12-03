cmake_minimum_required(VERSION 3.20)
project(pp_quintic VERSION 1.0.0 LANGUAGES C)

set(t7_name quintic_duration)
set(PP_WASM_OUTPUT_NAME pp_planner_quintic CACHE STRING "WASM output filename")
set(PP_WASM_EXPORT_NAME createPpPlannerQuintic CACHE STRING "WASM modularize export name")
set(lcc_sources
    "${CMAKE_CURRENT_SOURCE_DIR}/src/lcc/generate.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/lcc/cont_feas.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/quintic_duration.c")
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/planner.cmake")
