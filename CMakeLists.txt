
cmake_minimum_required(VERSION 3.15)

project(skia-simplify LANGUAGES CXX)

find_package(Threads REQUIRED)

set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

file(GLOB_RECURSE SKIA_PUBLIC_HEADERS RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "include/*.h" "include/*.hpp")
file(GLOB_RECURSE SKIA_PRIVATE_HEADERS RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "src/*.h" "src/*.hpp")
file(GLOB_RECURSE SKIA_SOURCES RELATIVE ${CMAKE_CURRENT_SOURCE_DIR} "src/*.c" "src/*.cpp")

add_library(skia-simplify ${SKIA_PUBLIC_HEADERS} ${SKIA_PRIVATE_HEADERS} ${SKIA_SOURCES})
target_compile_features(skia-simplify PUBLIC cxx_std_20)
target_compile_definitions(skia-simplify PRIVATE SKVX_DISABLE_SIMD)
target_include_directories(skia-simplify PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(skia-simplify PRIVATE Threads::Threads)

add_executable(skia-simplify-test ${CMAKE_CURRENT_SOURCE_DIR}/test-main.cpp)
target_link_libraries(skia-simplify-test PRIVATE skia-simplify)

source_group(TREE ${CMAKE_CURRENT_SOURCE_DIR} FILES ${SKIA_PUBLIC_HEADERS} ${SKIA_PRIVATE_HEADERS} ${SKIA_SOURCES})
set_property(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR} PROPERTY VS_STARTUP_PROJECT skia-simplify-test)
