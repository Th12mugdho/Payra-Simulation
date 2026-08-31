# Supplied-File Audit and Repository Mapping

This document records how the original development resources were normalized into the public repository.

## Source archives and assets

| Supplied resource | Public repository destination | Treatment |
|---|---|---|
| `fusion_hexa_flight_ready_v1.zip` | `models/fusion_hexa/`, `config/`, `scripts/launch_sim.sh` | Final flight model/geometry retained; development backups and generated artifacts excluded. |
| `fusion_hexa_design_approach_B_vision_landing.zip` | `controllers/vision/`, `models/fusion_hexa_landing_pad/` | Fusion vision source and landing target retained. Bundled virtual environments, nested Git history, captures, and external Human_Detection checkout excluded. |
| `fusion_hexa_design_approach_B_aruco_auto_hover_v2_dedicated_camera.zip` | `controllers/auto_hover/` | Dedicated-camera ArUco/MAVSDK controller and configuration retained; bundled `.venv` excluded. |
| `fusion_hexa_design_approach_B_winch_control.zip` | `controllers/winch/` | Gamepad controller and source for the persistent Gazebo Transport publisher bridge retained; CMake build output excluded. |
| `Drone.stl` | `assets/cad/Drone.stl` | Original supplied CAD mesh retained. |
| `Bbox.stl` | `assets/cad/Bbox.stl` | Original supplied payload CAD mesh retained. |
| `B.mp4` | `docs/media/demo.mp4` | A much smaller documentation derivative is included; the ~84 MB development recording is not duplicated in the repository. |

## Development layout -> public commands

The old four-terminal workflow depended on machine-specific `~/Downloads/...` directories. It is now repository-relative:

| Development command | Public command |
|---|---|
| `fusion_hexa_flight_ready_v1/launch_fusion_hexa.sh` | `./scripts/launch_sim.sh` |
| `...vision_landing/vision/run_vision.sh` | `./scripts/run_vision.sh` |
| `...aruco_auto_hover.../controller/run_auto_hover_v2.sh` | `./scripts/run_auto_hover.sh` |
| `...winch_control/controller/run_design_approach_B_winch.sh` | `./scripts/run_winch.sh` |
| long JSON + `setfacl` gamepad sequence | `./scripts/setup_gamepad.sh` then `./scripts/grant_gamepad_access.sh` |

The PX4 checkout location is configurable through `PX4_ROOT`; its default is `$HOME/src/PX4-Autopilot`.

## Removed generated/local material

The following classes of files were intentionally excluded from the public tree:

- `.venv/` and `venv/` Python environments;
- nested `.git/` metadata;
- CMake `build/` output and compiled executables/libraries;
- `__pycache__/` and Python bytecode;
- timestamped `.bak` and SDF backup snapshots;
- local captures and temporary outputs;
- `.env` files and credentials.

These exclusions reduce repository size, avoid publishing machine-specific binaries, and make dependencies reproducible through installer scripts.

## Important missing source

The exact supplied final SDF references four custom runtime libraries that were not present in any supplied archive and could not be located under those unique names in a public-source search performed during packaging:

```text
libFusionHexaWinch.so
libFusionHexaRopeVisual.so
libFusionHexaWindComparison.so
libFusionHexaBoxStability.so
```

For that reason, `models/fusion_hexa/model.full.sdf` is preserved as the exact final configuration, while `model.core.sdf` is the source-available public baseline. See `../OPEN_SOURCE_READINESS.md`.
