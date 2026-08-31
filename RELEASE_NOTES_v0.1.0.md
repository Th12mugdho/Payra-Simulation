# Fusion Hexa v0.1.0 — Public Source Package

Initial GitHub-ready packaging of the supplied Design Approach B development resources.

## Included

- PX4/Gazebo custom Hexarotor + simulation model and meshes;
- reproducible `core` SDF and archival `full` SDF;
- dual camera setup, including dedicated downward landing camera;
- ArUco `DICT_7X7_50` / ID 33 landing-pad model;
- OpenCV human, face, and ArUco vision node;
- MAVSDK dedicated-camera XY auto-hover controller;
- gamepad winch controller and source for its persistent Gazebo Transport publisher bridge;
- CAD source assets supplied with the project;
- compressed simulation demo;
- Ubuntu/PX4/project installers, model installer, launcher scripts, preflight checks, topic checks, CI workflow, contribution/security/citation/publication documentation.

## Validation performed during packaging

- Bash syntax check: PASS
- Python source compilation: PASS
- JSON parsing: PASS
- SDF/XML parsing: PASS
- synthetic clean PX4 model-install test: PASS
- launch-environment smoke test: PASS
- generated/build/nested-repository scan: PASS
- public-tree credential-file scan: PASS

A real PX4 + Gazebo runtime smoke test on a clean Ubuntu host is still required before declaring the release runtime-validated.

## Known blocker

The supplied final `model.full.sdf` references four custom Gazebo plugins whose source/binaries were absent from all provided files:

- `libFusionHexaWinch.so`
- `libFusionHexaRopeVisual.so`
- `libFusionHexaWindComparison.so`
- `libFusionHexaBoxStability.so`

Until their implementation is recovered or independently reimplemented and tested, use the `core` profile for reproducible public use.
