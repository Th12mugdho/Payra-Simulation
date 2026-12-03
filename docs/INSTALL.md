# Installation

Payra runs on **Ubuntu 24.04**, including WSL 2.

| Component | Version |
|---|---|
| PX4 | v1.17.0 |
| Gazebo | Harmonic |
| Python | 3.12 |
| MAVSDK-Python | 3.17.2 |
| OpenCV | Any build with `cv2.aruco` |
| QGroundControl | Current release, recommended |

## Steps

Run these in order from the repository folder.

| Step | Command | What it does |
|---|---|---|
| 1 | `./setup/install_px4.sh` | Downloads PX4 to `~/src/PX4-Autopilot` and installs its tools and Gazebo. Log out and back in afterwards. |
| 2 | `./setup/install_project_dependencies.sh` | Installs OpenCV, build tools and the Gazebo libraries. |
| 3 | `./setup/setup_python.sh` | Creates the Python environment in `.venv`. |
| 4 | `./setup/install_airframe.sh` | Adds the Payra airframe (7001) to PX4, fixes the simulated compass and builds PX4. |
| 5 | `./setup/build_plugins.sh` | Builds the winch plugin into `~/.gz/sim/plugins`. |
| 6 | `./setup/install_model.sh full B` | Installs the drone model and landing pad. Use `full A` or `core` for the others. |
| 7 | `./scripts/preflight.sh` | Checks everything. Every line should say `[OK]`. |

Next: [How to run](HOW_TO_RUN.md).

## If PX4 is somewhere else

Set `PX4_ROOT` before running any script:

```bash
export PX4_ROOT="$HOME/work/PX4-Autopilot"
```

## What changes in your PX4 folder

- A `payra` and a `payra_landing_pad` model are added. An existing `payra` model is kept as a backup.
- The landing pad is added to the Baylands world, with a backup of the original file.
- `install_airframe.sh` adds one airframe and applies [a compass patch](../px4/px4-gz-magnetometer.patch). Without it, the drone's heading is about 27° off. The script's header explains how to undo it.
