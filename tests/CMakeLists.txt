cmake_minimum_required(VERSION 3.13)
project(StrideTests LANGUAGES C CXX)

if(NOT TARGET gtest)
  include(FetchContent)
  FetchContent_Declare(
    googletest
    GIT_REPOSITORY https://github.com/google/googletest.git
    GIT_TAG        release-1.12.0
  )
  set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
  FetchContent_MakeAvailable(googletest)
endif()

add_executable(stride_tests
  tst_parsertest.cpp
  buildtester.cpp
  buildtester.hpp
)

set_target_properties(stride_tests PROPERTIES
  CXX_STANDARD 20
  CXX_STANDARD_REQUIRED ON
)

if(STRIDE_CODE_COVERAGE)
  message("Building code coverage for tests")
  set_target_properties(stride_tests PROPERTIES COMPILE_FLAGS "-g -O0 -Wall -fprofile-arcs -ftest-coverage")
  target_link_libraries(stride_tests PRIVATE gcov)
endif()

# To generate coverage reports:
# gcov tst_parser.cpp
# lcov --capture --directory . --output-file main_coverage.info
# genhtml main_coverage.info --output-directory out

target_compile_definitions(stride_tests PRIVATE
  "BUILDPATH=\"${CMAKE_SOURCE_DIR}\""
  "STRIDEROOT=\"${STRIDEROOT}\""
  "STRIDEC_BIN=\"$<TARGET_FILE:stridec>\"")
target_link_libraries(stride_tests PRIVATE
  StrideParser StrideCodegen StrideCppGen StridePlugins gtest)
add_dependencies(stride_tests stridec)

# Compiling every program in tests/data takes minutes, so the tests are split
# into shards for ctest -j. Each has its own temporary folder.
set(STRIDE_TESTS_SHARDS 4)
math(EXPR last_shard "${STRIDE_TESTS_SHARDS} - 1")
foreach(shard RANGE ${last_shard})
  set(shard_tmp "${CMAKE_CURRENT_BINARY_DIR}/tmp_${shard}")
  file(MAKE_DIRECTORY "${shard_tmp}")
  add_test(NAME stride_tests_${shard} COMMAND stride_tests)
  set_tests_properties(stride_tests_${shard} PROPERTIES ENVIRONMENT
    "GTEST_TOTAL_SHARDS=${STRIDE_TESTS_SHARDS};GTEST_SHARD_INDEX=${shard};STRIDE_COMPILER_BUILD_HASH=stride_tests_${shard};TMPDIR=${shard_tmp};TEMP=${shard_tmp};TMP=${shard_tmp}")
endforeach()
