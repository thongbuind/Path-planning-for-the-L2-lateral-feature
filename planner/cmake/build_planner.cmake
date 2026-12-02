set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

find_package(Python3 REQUIRED COMPONENTS Interpreter)

set(PP_INTERFACES_DIR ${PP_PLANNER_DIR}/../interfaces/c)
set(PP_CALIBRATION_FILE ${PP_PLANNER_DIR}/calibration/calibration.yaml
    CACHE FILEPATH "Calibration data set built into the library")
set(PP_GENERATED_DIR ${CMAKE_CURRENT_BINARY_DIR}/generated)

file(CONFIGURE OUTPUT ${PP_GENERATED_DIR}/pp_t7_selected.h
     CONTENT "/* Sinh từ planner/cmake/build_planner.cmake: T7 của LCC là ${PP_T7_NAME}. */\n#include \"${PP_T7_HEADER}\"\n")

# Sinh calibration để biên dịch vào thư viện (PP-ADR-013). Generator lab thêm tham số riêng có tiền tố.
set(PP_CALIBRATION_ARGS --input ${PP_CALIBRATION_FILE} --out-dir ${PP_GENERATED_DIR})
foreach(calibration IN LISTS PP_T7_CALIBRATION)
    list(APPEND PP_CALIBRATION_ARGS --extra "${calibration}")
endforeach()
# Rebuild when switching calibration files in an existing build directory.
set(PP_CALIBRATION_INPUTS "${PP_GENERATED_DIR}/pp_calibration_inputs.txt")
file(CONFIGURE OUTPUT "${PP_CALIBRATION_INPUTS}" CONTENT "${PP_CALIBRATION_FILE};${PP_T7_CALIBRATION}\n")
add_custom_command(
    OUTPUT ${PP_GENERATED_DIR}/pp_calibration.c ${PP_GENERATED_DIR}/pp_calibration.h
    COMMAND Python3::Interpreter ${PP_PLANNER_DIR}/calibration/gen_calibration.py
            ${PP_CALIBRATION_ARGS}
    DEPENDS ${PP_CALIBRATION_INPUTS} ${PP_CALIBRATION_FILE} ${PP_T7_CALIBRATION} ${PP_PLANNER_DIR}/calibration/gen_calibration.py
    COMMENT "Generating calibration from ${PP_CALIBRATION_FILE}"
    VERBATIM)
add_custom_target(pp_generate_calibration
    DEPENDS ${PP_GENERATED_DIR}/pp_calibration.c ${PP_GENERATED_DIR}/pp_calibration.h)

# Kiểm lại commit ở mỗi build vì HEAD có thể đổi dù tệp C giữ nguyên.
add_custom_target(pp_build_info ALL
    COMMAND ${CMAKE_COMMAND} -DOUT=${PP_GENERATED_DIR}/pp_build_info.h
            -DREPO=${PP_PLANNER_DIR}/.. -DCAL=${PP_CALIBRATION_FILE}
            -DVERSION=${PROJECT_VERSION} -DT7=${PP_T7_NAME} -DT7_FILES=${PP_T7_FILES_LIST} "-DCAL_EXTRA=${PP_T7_CALIBRATION}"
            -DT7_TELEMETRY=${PP_T7_TELEMETRY}
            -P ${PP_PLANNER_DIR}/cmake/gen_build_info.cmake
    BYPRODUCTS ${PP_GENERATED_DIR}/pp_build_info.h
    COMMENT "Build identification for pp_version()"
    VERBATIM)
add_dependencies(pp_build_info pp_generate_calibration)

# PP-TS-036: lựa chọn của T5, bỏ khi study được quyết định. Mặc định là bản hiện tại.
set(PP_T5_YAW "always" CACHE STRING "When T5 measures road curvature with r/v: always, near_view or off")
set_property(CACHE PP_T5_YAW PROPERTY STRINGS always near_view off)
if(PP_T5_YAW STREQUAL "always")
    add_compile_definitions(PP_T5_YAW_MODE=1)
elseif(PP_T5_YAW STREQUAL "near_view")
    add_compile_definitions(PP_T5_YAW_MODE=2)
elseif(PP_T5_YAW STREQUAL "off")
    add_compile_definitions(PP_T5_YAW_MODE=0)
else()
    message(FATAL_ERROR "PP_T5_YAW must be always, near_view or off, got '${PP_T5_YAW}'")
endif()
option(PP_T5_ANCHOR "T5 keeps y and y' at an anchor when the view starts ahead of the car" OFF)
if(PP_T5_ANCHOR)
    add_compile_definitions(PP_AB_ANCHOR=1)
endif()

option(PP_ROAD_ESTIMATOR "Joint road state estimator in place of T5 (PP-TS-036 V6)" ON)
if(PP_ROAD_ESTIMATOR)
    add_compile_definitions(PP_USE_ROAD_ESTIMATOR=1)
else()
    add_compile_definitions(PP_USE_ROAD_ESTIMATOR=0)
endif()
# PP-TS-037: cách bộ ước lượng đường chọn vạch, bỏ khi study được quyết định. Mặc định là bản hiện tại.
set(PP_ROAD_SELECT "current" CACHE STRING "How the road estimator selects lane lines: current, hypothesis or flag")
set_property(CACHE PP_ROAD_SELECT PROPERTY STRINGS current hypothesis flag)
if(PP_ROAD_SELECT STREQUAL "current")
    add_compile_definitions(PP_ROAD_SELECT_MODE=0)
elseif(PP_ROAD_SELECT STREQUAL "hypothesis")
    add_compile_definitions(PP_ROAD_SELECT_MODE=1)
elseif(PP_ROAD_SELECT STREQUAL "flag")
    add_compile_definitions(PP_ROAD_SELECT_MODE=2)
else()
    message(FATAL_ERROR "PP_ROAD_SELECT must be current, hypothesis or flag, got '${PP_ROAD_SELECT}'")
endif()

set(PP_WARNINGS -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wshadow
                -Wstrict-prototypes -Wmissing-prototypes -Wcast-qual -Wundef)

set(PP_CORE_SOURCES
    ${PP_PLANNER_DIR}/src/pp_math.c
    ${PP_PLANNER_DIR}/src/input_check.c
    ${PP_PLANNER_DIR}/src/latency.c
    ${PP_PLANNER_DIR}/src/reference_line.c
    ${PP_PLANNER_DIR}/src/curvature.c
    ${PP_PLANNER_DIR}/src/road_estimator.c
    ${PP_PLANNER_DIR}/src/stitching.c
    ${PP_PLANNER_DIR}/src/feasibility.c
    ${PP_PLANNER_DIR}/src/lateral_state.c
    ${PP_PLANNER_DIR}/src/output.c
    ${PP_PLANNER_DIR}/src/pp_core.c
    ${PP_GENERATED_DIR}/pp_calibration.c)
set(PP_LCC_UNITS
    ${PP_PLANNER_DIR}/src/offset.c
    ${PP_PLANNER_DIR}/src/follow.c
    ${PP_T7_QUINTIC_SEARCH_SOURCES}
    ${PP_T7_SOURCES})
if(PP_T7_NAME STREQUAL "quintic_duration")
    list(APPEND PP_LCC_UNITS ${PP_PLANNER_DIR}/src/curve_preview.c ${PP_PLANNER_DIR}/src/lane_history.c)
    set(PP_PREVIEW_TEST test_quintic_preview)
endif()
set(PP_LKAELK_UNITS
    ${PP_PLANNER_DIR}/src/selection.c
    ${PP_PLANNER_DIR}/src/intervention.c
    ${PP_PLANNER_DIR}/src/generators/quintic.c)
set(PP_PRIVATE_INCLUDES ${PP_INTERFACES_DIR} ${PP_PLANNER_DIR}/src ${PP_GENERATED_DIR}
    ${PP_T7_INCLUDE_DIRS})

foreach(planner lcc lkaelk)
    if(planner STREQUAL "lcc")
        set(PP_PLANNER_SOURCES ${PP_PLANNER_DIR}/src/pp_lcc.c ${PP_LCC_UNITS})
    else()
        set(PP_PLANNER_SOURCES ${PP_PLANNER_DIR}/src/pp_lkaelk.c ${PP_LKAELK_UNITS})
    endif()
    add_library(pp_${planner} SHARED ${PP_PLANNER_SOURCES} ${PP_CORE_SOURCES})
    target_include_directories(pp_${planner} PRIVATE ${PP_PRIVATE_INCLUDES})
    target_compile_options(pp_${planner} PRIVATE ${PP_WARNINGS})
    add_dependencies(pp_${planner} pp_build_info)
    if(planner STREQUAL "lcc")
        target_compile_definitions(pp_${planner} PRIVATE ${PP_T7_DEFINES})
    else()
        target_compile_definitions(pp_${planner} PRIVATE ${PP_LKAELK_DEFINES})
    endif()
    if(NOT APPLE)
        target_link_libraries(pp_${planner} PRIVATE m)
    endif()
endforeach()

set(PP_TEST_DIR "${PP_PLANNER_DIR}/../tests/planner/c")
set(PP_TESTS_AVAILABLE OFF)
if(EXISTS "${PP_TEST_DIR}/test_lcc_step.c")
    set(PP_TESTS_AVAILABLE ON)
endif()
option(PP_BUILD_TESTS "Build the C unit tests of the planner units" ${PP_TESTS_AVAILABLE})
if(PP_BUILD_TESTS)
    enable_testing()
    set(PP_ALL_UNITS ${PP_LCC_UNITS} ${PP_LKAELK_UNITS} ${PP_CORE_SOURCES})
    list(REMOVE_DUPLICATES PP_ALL_UNITS)
    foreach(name test_math test_latency test_reference_line test_road_estimator test_core_road test_curvature
                 test_quintic test_output
                 test_stitching test_feasibility test_offset test_follow test_selection
                 test_intervention test_input_check test_version test_lcc_step test_lkaelk_step
                 test_t7_contract ${PP_PREVIEW_TEST})
        set(PP_TEST_PLANNER "")
        if(name STREQUAL "test_lcc_step" OR name STREQUAL "test_version")
            list(APPEND PP_TEST_PLANNER ${PP_PLANNER_DIR}/src/pp_lcc.c)
        endif()
        if(name STREQUAL "test_lkaelk_step" OR name STREQUAL "test_version")
            list(APPEND PP_TEST_PLANNER ${PP_PLANNER_DIR}/src/pp_lkaelk.c)
        endif()
        add_executable(${name} ${PP_TEST_DIR}/${name}.c ${PP_TEST_PLANNER} ${PP_ALL_UNITS})
        target_include_directories(${name} PRIVATE ${PP_PRIVATE_INCLUDES} ${PP_TEST_DIR})
        target_compile_options(${name} PRIVATE ${PP_WARNINGS})
        target_compile_definitions(${name} PRIVATE ${PP_T7_DEFINES})
        add_dependencies(${name} pp_build_info)
        if(NOT APPLE)
            target_link_libraries(${name} PRIVATE m)
        endif()
        add_test(NAME ${name} COMMAND ${name})
    endforeach()
    foreach(test_source IN LISTS PP_T7_TESTS)
        get_filename_component(name ${test_source} NAME_WE)
        set(name lab_${name})
        add_executable(${name} ${test_source} ${PP_ALL_UNITS})
        target_include_directories(${name} PRIVATE ${PP_PRIVATE_INCLUDES} ${PP_TEST_DIR})
        target_compile_options(${name} PRIVATE ${PP_WARNINGS})
        target_compile_definitions(${name} PRIVATE ${PP_T7_DEFINES})
        add_dependencies(${name} pp_build_info)
        if(NOT APPLE)
            target_link_libraries(${name} PRIVATE m)
        endif()
        add_test(NAME ${name} COMMAND ${name})
    endforeach()
endif()

set(PP_PROBE_SOURCE "${PP_PLANNER_DIR}/../tests/interfaces/pp_layout_probe.c")
set(PP_PROBE_AVAILABLE OFF)
if(EXISTS "${PP_PROBE_SOURCE}")
    set(PP_PROBE_AVAILABLE ON)
endif()
option(PP_BUILD_LAYOUT_PROBE "Build the interface layout probe for tests" ${PP_PROBE_AVAILABLE})
if(PP_BUILD_LAYOUT_PROBE)
    add_library(pp_layout_probe SHARED "${PP_PROBE_SOURCE}")
    target_include_directories(pp_layout_probe PRIVATE ${PP_INTERFACES_DIR})
endif()
