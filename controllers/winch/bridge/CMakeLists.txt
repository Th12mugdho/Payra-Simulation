cmake_minimum_required(VERSION 3.16)
project(PayraWinchPublisher LANGUAGES CXX)

find_package(gz-transport13 REQUIRED)
find_package(gz-msgs10 REQUIRED)

add_executable(payra_winch_pub
  src/WinchPublisher.cc)

set_property(
  TARGET payra_winch_pub
  PROPERTY CXX_STANDARD 17)

set_property(
  TARGET payra_winch_pub
  PROPERTY CXX_STANDARD_REQUIRED ON)

target_link_libraries(
  payra_winch_pub
  PRIVATE
    gz-transport13::gz-transport13
    gz-msgs10::gz-msgs10)
