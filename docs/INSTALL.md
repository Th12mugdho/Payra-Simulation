# Installation Guide

## 1. Supported / recommended host

Use **Ubuntu 24.04 LTS** for the cleanest path. PX4 currently documents Ubuntu 24.04 and 22.04 as supported development hosts, with Ubuntu 24.04 as its CI/release target. The PX4 Ubuntu setup installs the simulator toolchain including Gazebo Harmonic.

Reference baseline for this repository:

| Component | Baseline |
|---|---|
| OS | Ubuntu 24.04 LTS x86_64 |
| PX4 | v1.17.0 stable |
| Gazebo | Harmonic |
| Python | 3.12 (Ubuntu 24.04 default) |
| Gazebo Python bindings | `gz.transport13`, `gz.msgs10` |
| MAVSDK-Python | 3.17.2 (version observed in supplied development venv) |
| OpenCV | distro package or contrib build with `cv2.aruco` |
| QGroundControl | optional but recommended |

Official references:

- PX4 Ubuntu environment: https://docs.px4.io/main/en/dev_setup/dev_env_linux_ubuntu
- PX4 Gazebo simulation: https://docs.px4.io/v1.17/en/sim_gazebo_gz/
- Gazebo Harmonic Ubuntu install: https://gazebosim.org/docs/harmonic/install_ubuntu/
- MAVSDK Python: https://mavsdk.mavlink.io/main/en/python/quickstart.html
- QGroundControl: https://docs.qgroundcontrol.com/

## 2. Install PX4 and its simulator toolchain

From this repository:

```bash
./setup/install_px4.sh
```

The script clones PX4 v1.17.0 by default to `~/src/PX4-Autopilot` and runs PX4's official Ubuntu setup script for simulation. Override paths/version if required:

```bash
PX4_ROOT="$HOME/work/PX4-Autopilot" PX4_TAG=v1.17.0 ./setup/install_px4.sh
```

The upstream installer may request a reboot/log-out. Do that before continuing.

## 3. Install project-specific OS dependencies

```bash
./setup/install_project_dependencies.sh
```

This installs the Gazebo Transport Python bindings, OpenCV/NumPy, CMake/build tools, and ACL utilities used by the gamepad permission helper.

## 4. Create the Python environment

```bash
./setup/setup_python.sh
```

The venv uses `--system-site-packages` because Ubuntu supplies `gz.transport13` and `gz.msgs10` as system Python packages. It then installs the pinned MAVSDK-Python version.

Verify:

```bash
./scripts/preflight.sh
```

## 5. Build PX4 SITL

```bash
cd "$HOME/src/PX4-Autopilot"
make px4_sitl
```

The project launcher expects:

```text
$PX4_ROOT/build/px4_sitl_default/bin/px4
```

## 6. Install the model and landing target

Recommended public profile:

```bash
./setup/install_model.sh core
```

Exact supplied final profile (requires missing custom plugin implementation):

```bash
./setup/install_model.sh full
```

The installer copies the model into PX4's Gazebo model directory, copies the landing-pad model, and idempotently patches the local Baylands world with the landing pad at `x=8, y=0`.

## 7. Optional QGroundControl

QGroundControl is not required by the Python controllers, but it is strongly recommended for vehicle state, arming, Position mode, and manual test flights. Follow the official QGC Ubuntu installation page for the current release.

For gamepads/USB serial devices you may need membership in `dialout` and/or input-device permissions. QGC and this repository can read the same Linux joystick without exclusive access.

## 8. Validate SDF and topics

With PX4/Gazebo stopped:

```bash
PX4_ROOT="$HOME/src/PX4-Autopilot"
export GZ_SIM_RESOURCE_PATH="$PX4_ROOT/Tools/simulation/gz/models:$PX4_ROOT/Tools/simulation/gz/worlds"
export SDF_PATH="$PX4_ROOT/Tools/simulation/gz/models"
gz sdf -k "$PX4_ROOT/Tools/simulation/gz/models/fusion_hexa/model.sdf"
```

Then launch the simulator and run:

```bash
./scripts/verify_topics.sh
```
