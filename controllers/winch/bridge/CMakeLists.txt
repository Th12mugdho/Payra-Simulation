cmake_minimum_required(VERSION 3.16)
project(FusionHexaWinchPublisher LANGUAGES CXX)

find_package(gz-transport13 REQUIRED)
find_package(gz-msgs10 REQUIRED)

add_executable(fusion_hexa_winch_pub
  src/WinchPublisher.cc)

set_property(
  TARGET fusion_hexa_winch_pub
  PROPERTY CXX_STANDARD 17)

set_property(
  TARGET fusion_hexa_winch_pub
  PROPERTY CXX_STANDARD_REQUIRED ON)

target_link_libraries(
  fusion_hexa_winch_pub
  PRIVATE
    gz-transport13::gz-transport13
    gz-msgs10::gz-msgs10)
