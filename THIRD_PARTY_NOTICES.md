# Third-Party Notices

This project interoperates with or derives runtime capability from the following upstream projects. Their own licenses apply to their software.

- **PX4-Autopilot** — flight stack / SITL. Upstream: https://github.com/PX4/PX4-Autopilot
- **Gazebo (Harmonic)** — simulator and Gazebo Transport. Upstream: https://gazebosim.org/
- **MAVSDK-Python** — Python Offboard API. Upstream: https://github.com/mavlink/MAVSDK-Python (BSD-3-Clause at the time of this audit).
- **OpenCV** — image processing, HOG people detector, Haar cascade, and ArUco. Upstream: https://opencv.org/
- **QGroundControl** — optional ground-control UI. Upstream: https://qgroundcontrol.com/

## Human_Detection reference

The development archive referenced:

`https://github.com/Th12mugdho/Human_Detection`

No repository license file was found in the supplied clone during this audit, so its source is not redistributed here. The Fusion Hexa vision node independently uses OpenCV's built-in HOG detector and does not require that repository.

## Supplied CAD and media

`assets/cad/Drone.stl`, `assets/cad/Bbox.stl`, the processed simulation meshes, marker textures, and demo media came from the supplied project files. The maintainer should confirm ownership and redistribution rights before public release.
