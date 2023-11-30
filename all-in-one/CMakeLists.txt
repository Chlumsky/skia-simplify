
cmake_minimum_required(VERSION 3.15)

project(skia-simplify-all-in-one LANGUAGES CXX)

find_package(Threads REQUIRED)

set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

add_executable(skia-simplify-test ${CMAKE_CURRENT_SOURCE_DIR}/test-main.cpp)
target_link_libraries(skia-simplify-test PRIVATE Threads::Threads)
target_compile_features(skia-simplify-test PUBLIC cxx_std_17)

set_property(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR} PROPERTY VS_STARTUP_PROJECT skia-simplify-test)
