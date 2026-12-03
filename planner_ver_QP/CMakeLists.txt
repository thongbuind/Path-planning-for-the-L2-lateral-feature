cmake_minimum_required(VERSION 3.20)
project(pp_qp VERSION 1.0.0 LANGUAGES C)

set(t7_name qp_jerk_admm_mlp_warmstart)
set(PP_WASM_OUTPUT_NAME pp_planner_qp CACHE STRING "WASM output filename")
set(PP_WASM_EXPORT_NAME createPpPlannerQp CACHE STRING "WASM modularize export name")
set(lcc_sources
    "${CMAKE_CURRENT_SOURCE_DIR}/src/lcc/plan.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/qp_candidate.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/qp.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/shift.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/mlp_features.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/mlp_infer.c")
set(weights "${CMAKE_CURRENT_SOURCE_DIR}/src/generator/weights.h")
set(provenance "${CMAKE_CURRENT_SOURCE_DIR}/training_provenance.json")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${weights}" "${provenance}")
file(SHA256 "${weights}" model_hash)
file(READ "${provenance}" provenance_json)
string(JSON expected_hash GET "${provenance_json}" weights_sha256)
if(NOT model_hash STREQUAL expected_hash)
    message(FATAL_ERROR "QP weights.h does not match training_provenance.json")
endif()
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/planner.cmake")

if(BUILD_TESTING AND PP_BUILD_TESTS AND NOT EMSCRIPTEN)
    add_executable(test_qp_contract tests/test_qp_contract.c)
    target_include_directories(test_qp_contract PRIVATE
        "${tests_dir}" "${root}/src/lcc" "${root}/src/generator"
        $<TARGET_PROPERTY:pp_core,INTERFACE_INCLUDE_DIRECTORIES>)
    target_link_libraries(test_qp_contract PRIVATE pp_lcc pp_build_options)
    add_test(NAME qp_candidate_contract COMMAND test_qp_contract)
endif()
