# Troubleshooting

## `PX4 executable not found`

Build PX4:

```bash
./setup/install_airframe.sh
```

Or set a non-default root:

```bash
export PX4_ROOT=/path/to/PX4-Autopilot
```

## `model://payra/...` mesh not found

Reinstall the model and check the resource path:

```bash
./setup/install_model.sh core
export GZ_SIM_RESOURCE_PATH="$PX4_ROOT/Tools/simulation/gz/models:$PX4_ROOT/Tools/simulation/gz/worlds"
```

## `cv2.aruco` missing

Run:

```bash
./setup/setup_python.sh
```

The setup checks ArUco support and installs `opencv-contrib-python` into the project venv only when required.

## `No module named gz.transport13`

Install system Gazebo Python bindings:

```bash
./setup/install_project_dependencies.sh
```

The venv intentionally uses `--system-site-packages` so those bindings remain visible.

## Auto-hover cannot connect

PX4 normally exposes MAVSDK traffic on UDP 14540. Confirm SITL is running. If your MAVSDK version rejects the configured `udp://:14540`, set the `connection` field in `controllers/auto_hover/auto_hover_v2_config.json` to `udpin://0.0.0.0:14540`.

## Marker is visible but controller says SEARCHING

Use the dedicated V2 camera window, not only the general gimbal-camera window. Check:

```bash
gz topic -i -t /payra/landing_camera/image
```

Target must be `DICT_7X7_50`, ID `33`.

## Vehicle moves away from marker

Do not change gains first. Flip only `forward_sign` or `right_sign` in `controllers/auto_hover/auto_hover_v2_config.json` for the affected axis.

## `Failed to load system plugin libFusionHexa...`

For `libFusionHexaWinch.so`, run `./setup/build_plugins.sh`. The other three are not in this repository, and the simulation runs without them. See [Known limitations](LIMITATIONS.md#missing-gazebo-plugins).

## The box stays on the ground or falls off

The winch plugin is not installed. Run `./setup/build_plugins.sh` and restart the simulation.

## `Error: no autostart file found`

PX4 does not have the Payra airframe. Run `./setup/install_airframe.sh`.

## `Preflight Fail: No connection to the GCS`

Start QGroundControl, or see [flying without it](HOW_TO_RUN.md#terminal-2-take-off).

## The drone is invisible, or `The 3D meshes were not downloaded`

The repository was cloned without Git LFS. Run `git lfs install && git lfs pull`, then install the model again.

## Gamepad permission denied

```bash
./scripts/grant_gamepad_access.sh
```

If the configured device disappeared, rerun:

```bash
./scripts/setup_gamepad.sh
```
