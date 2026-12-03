set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
find_package(Python3 REQUIRED COMPONENTS Interpreter)

option(PP_BUILD_TESTS "Build C unit tests" ON)
set(PP_LAYOUT_PROBE_SOURCE "" CACHE FILEPATH "Optional generated ABI layout probe for adapter tests")
set(PP_CALIBRATION_FILE "${CMAKE_CURRENT_SOURCE_DIR}/calibration/calibration.yaml" CACHE FILEPATH "Calibration YAML file")

set(root "${CMAKE_CURRENT_SOURCE_DIR}")
if(EXISTS "${root}/interfaces/c/pp_planner.h")
    set(abi "${root}/interfaces/c")
else()
    set(abi "${root}/../interfaces/c")
endif()
if(EXISTS "${root}/adapters/wasm/pp_wasm_bridge.c")
    set(wasm_bridge "${root}/adapters/wasm/pp_wasm_bridge.c")
else()
    set(wasm_bridge "${root}/../adapters/wasm/pp_wasm_bridge.c")
endif()
set(tests_dir "${root}/tests")
set(cal "${PP_CALIBRATION_FILE}")
set(generated "${CMAKE_CURRENT_BINARY_DIR}/generated")
file(MAKE_DIRECTORY "${generated}")
add_custom_command(
    OUTPUT "${generated}/pp_calibration.c" "${generated}/pp_calibration.h"
    COMMAND "${Python3_EXECUTABLE}" -B "${root}/calibration/gen_calibration.py"
            --input "${cal}" --out-dir "${generated}"
    DEPENDS "${cal}" "${root}/calibration/gen_calibration.py"
    VERBATIM)

set(core_sources
    "${root}/src/core/input.c"
    "${root}/src/core/input_check.c"
    "${root}/src/core/latency.c"
    "${root}/src/core/association.c"
    "${root}/src/core/road.c"
    "${root}/src/core/output.c"
    "${root}/src/core/instance.c"
    "${root}/src/core/feasibility.c"
    "${root}/src/core/path_control.c"
    "${root}/src/core/stitching.c"
    "${root}/src/geometry/pp_math.c"
    "${root}/src/geometry/ref_geometry.c"
    "${root}/src/geometry/lateral_state.c"
    "${root}/src/geometry/quintic.c"
    "${generated}/pp_calibration.c")
list(APPEND lcc_sources
    "${root}/src/lcc/pp_lcc.c"
    "${root}/src/lcc/source_mode.c"
    "${root}/src/lcc/lateral_target.c"
    "${root}/src/lcc/coast_path.c"
    "${root}/src/lcc/follow.c"
    "${root}/src/lcc/offset.c")
set(lkaelk_sources
    "${root}/src/lkaelk/pp_lkaelk.c"
    "${root}/src/lkaelk/selection.c"
    "${root}/src/lkaelk/intervention.c"
    "${root}/src/lkaelk/corridor.c"
    "${root}/src/lkaelk/intervention_path.c")

file(GLOB_RECURSE all_headers CONFIGURE_DEPENDS "${root}/src/*.h")
set(version_inputs ${all_headers} ${core_sources} ${lcc_sources}
    ${lkaelk_sources} "${abi}/pp_planner.h" "${abi}/pp_types.h"
    "${root}/calibration/gen_calibration.py"
    "${CMAKE_CURRENT_LIST_FILE}" "${root}/CMakeLists.txt" "${wasm_bridge}")
list(REMOVE_DUPLICATES version_inputs)
list(REMOVE_ITEM version_inputs "${generated}/pp_calibration.c")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${version_inputs} "${cal}")
set(manifest "")
foreach(path IN LISTS version_inputs)
    file(SHA256 "${path}" hash)
    get_filename_component(name "${path}" NAME)
    list(APPEND manifest "${name} ${hash}")
endforeach()
list(SORT manifest)
string(SHA256 source_hash "${manifest}")
string(SUBSTRING "${source_hash}" 0 12 source_id)
file(SHA256 "${cal}" calibration_hash)
string(SUBSTRING "${calibration_hash}" 0 12 calibration_id)
set(revision unknown)
get_filename_component(repo "${root}/.." ABSOLUTE)
if(EXISTS "${repo}/.git")
    get_filename_component(folder_name "${root}" NAME)
    execute_process(COMMAND git rev-parse --short=12 HEAD
        WORKING_DIRECTORY "${repo}" RESULT_VARIABLE revision_status
        OUTPUT_VARIABLE candidate OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
    if(revision_status STREQUAL "0")
        set(revision "${candidate}")
        execute_process(COMMAND git status --porcelain --
            "${folder_name}" interfaces/c adapters/wasm
            WORKING_DIRECTORY "${repo}" RESULT_VARIABLE git_status
            OUTPUT_VARIABLE changes ERROR_QUIET)
        if(NOT git_status STREQUAL "0" OR NOT changes STREQUAL "")
            string(APPEND revision "-dirty")
        endif()
    endif()
endif()
file(CONFIGURE OUTPUT "${generated}/pp_build_info.h" CONTENT [=[
#define PP_BUILD_INFO_LCC "pp_lcc @PROJECT_VERSION@ commit @revision@ calibration @calibration_id@ source @source_id@ t7 @t7_name@"
#define PP_BUILD_INFO_LKAELK "pp_lkaelk @PROJECT_VERSION@ commit @revision@ calibration @calibration_id@ source @source_id@"
]=] @ONLY)

add_library(pp_build_options INTERFACE)
target_include_directories(pp_build_options INTERFACE "${abi}" "${generated}")
if(CMAKE_C_COMPILER_ID MATCHES "Clang|GNU")
    target_compile_options(pp_build_options INTERFACE -Wall -Wextra -Wpedantic -Wconversion
        -Wsign-conversion -Wshadow -Wstrict-prototypes -Wmissing-prototypes -Wcast-qual -Wundef)
endif()
if(NOT APPLE AND NOT MSVC)
    target_link_libraries(pp_build_options INTERFACE m)
endif()

add_library(pp_core OBJECT ${core_sources})
set_target_properties(pp_core PROPERTIES POSITION_INDEPENDENT_CODE ON)
target_link_libraries(pp_core PUBLIC pp_build_options)
target_include_directories(pp_core PUBLIC "${root}/src/core" "${root}/src/geometry")
if(EMSCRIPTEN)
    add_executable(pp_wasm ${lcc_sources} ${lkaelk_sources} "${wasm_bridge}")
    target_link_libraries(pp_wasm PRIVATE pp_core)
    target_include_directories(pp_wasm PRIVATE
        "${root}/src/lcc" "${root}/src/generator" "${root}/src/lkaelk")
    set_target_properties(pp_wasm PROPERTIES OUTPUT_NAME "${PP_WASM_OUTPUT_NAME}" SUFFIX ".js")
    target_link_options(pp_wasm PRIVATE --no-entry -sMODULARIZE=1 "-sEXPORT_NAME=${PP_WASM_EXPORT_NAME}"
        -sENVIRONMENT=worker,web,node -sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=16777216
        -sSTACK_SIZE=131072 -sEXPORTED_RUNTIME_METHODS=HEAPU8,UTF8ToString)
    return()
endif()

add_library(pp_lcc SHARED ${lcc_sources})
target_link_libraries(pp_lcc PRIVATE pp_core)
target_include_directories(pp_lcc PRIVATE "${root}/src/lcc" "${root}/src/generator")
add_library(pp_lkaelk SHARED ${lkaelk_sources})
target_link_libraries(pp_lkaelk PRIVATE pp_core)
target_include_directories(pp_lkaelk PRIVATE "${root}/src/lkaelk")
set_target_properties(pp_lcc pp_lkaelk PROPERTIES WINDOWS_EXPORT_ALL_SYMBOLS ON)

include(CTest)
if(BUILD_TESTING AND PP_BUILD_TESTS)
    if(PP_LAYOUT_PROBE_SOURCE)
        add_library(pp_layout_probe SHARED "${PP_LAYOUT_PROBE_SOURCE}")
        target_link_libraries(pp_layout_probe PRIVATE pp_build_options)
        set_target_properties(pp_layout_probe PROPERTIES WINDOWS_EXPORT_ALL_SYMBOLS ON)
    endif()

    add_executable(test_lcc_step "${tests_dir}/test_lcc_step.c")
    target_include_directories(test_lcc_step PRIVATE "${tests_dir}"
        $<TARGET_PROPERTY:pp_core,INTERFACE_INCLUDE_DIRECTORIES> "${root}/src/lcc")
    target_compile_definitions(test_lcc_step PRIVATE PP_TEST_T7_NAME="${t7_name}")
    if(t7_name STREQUAL "quintic_duration")
        target_compile_definitions(test_lcc_step PRIVATE PP_TEST_QUINTIC_DURATION=1)
        target_include_directories(test_lcc_step PRIVATE "${root}/src/generator")
    endif()
    target_link_libraries(test_lcc_step PRIVATE pp_lcc pp_lkaelk pp_build_options)
    add_test(NAME lcc_step_contract COMMAND test_lcc_step)

    add_executable(test_core_contract "${tests_dir}/test_core_contract.c")
    target_link_libraries(test_core_contract PRIVATE pp_core)
    add_test(NAME shared_core_contract COMMAND test_core_contract)

    add_executable(test_intervention_contract "${tests_dir}/test_intervention_contract.c")
    target_include_directories(test_intervention_contract PRIVATE
        $<TARGET_PROPERTY:pp_core,INTERFACE_INCLUDE_DIRECTORIES> "${root}/src/lkaelk")
    target_link_libraries(test_intervention_contract PRIVATE pp_lkaelk pp_build_options)
    add_test(NAME intervention_contract COMMAND test_intervention_contract)
endif()
