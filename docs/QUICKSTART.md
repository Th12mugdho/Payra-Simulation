# Quick Start — Design Approach B

All commands are repository-relative. No `~/Downloads/...` paths are required.

## Terminal 1 — PX4 + Gazebo

```bash
./scripts/launch_sim.sh
```

Default values:

- airframe: `7001` (Generic Hexarotor +)
- Gazebo model: `fusion_hexa`
- world: `baylands`
- spawn: `3,0,0.535,0,0,0`

Override spawn pose:

```bash
PX4_GZ_MODEL_POSE="3,2,0.535,0,0,0" ./scripts/launch_sim.sh
```

## Terminal 2 — Vision detection

```bash
./scripts/run_vision.sh
```

It consumes `/fusion_hexa/camera/image` and runs:

- OpenCV HOG person detection;
- frontal face detection (no recognition/identity);
- ArUco `DICT_7X7_50`, ID 33 detection;
- marker offset/range telemetry.

Gimbal presets:

```bash
./controllers/vision/camera_forward.sh
./controllers/vision/camera_oblique.sh
./controllers/vision/camera_landing_down.sh
./controllers/vision/camera_left.sh
./controllers/vision/camera_right.sh
```

## Terminal 3 — dedicated ArUco auto-hover

```bash
./scripts/run_auto_hover.sh
```

This consumes `/fusion_hexa/landing_camera/image`, waits for marker ID 33, and when the vehicle is armed + in air engages MAVSDK Offboard XY centering. Down velocity stays zero; automatic descent is disabled.

If an axis moves away from the marker, edit only the corresponding sign in:

```text
controllers/auto_hover/auto_hover_v2_config.json
```

## Terminal 4 — winch controller (full profile only)

Before using it, read `docs/WINCH.md` and the missing-plugin notice.

One-time setup:

```bash
./scripts/setup_gamepad.sh
./scripts/grant_gamepad_access.sh
```

Run:

```bash
./scripts/run_winch.sh
```

## First flight recommendation

Use the `core` profile first. Confirm sensor startup, connect QGroundControl, take off only 1–1.5 m, hover briefly, and land. If the vehicle immediately rolls/flips, stop and verify motor numbering/directions before changing controller gains.

The exact recorded motor allocation geometry is in `config/fusion_hexa_exact_geometry.pxh`.
