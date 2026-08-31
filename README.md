# Fusion Hexa — PX4 + Gazebo Hexacopter Simulation

Open-source project package for a custom **Hexarotor +** PX4 SITL vehicle in modern Gazebo, with a delivery payload/winch experiment, gimballed RGB vision, a dedicated downward ArUco camera, human/face detection, and an ArUco XY auto-hover controller.

> **Recommended host:** Ubuntu 24.04 LTS · PX4 v1.17.0 · Gazebo Harmonic · Python 3.12

![Fusion Hexa demo](docs/media/demo_screenshot.jpg)

## Project status

| Subsystem | Source included | Public reproducibility |
|---|---:|---:|
| PX4 hexacopter flight model / meshes | ✅ | ✅ using `core` profile |
| Gimbal RGB camera | ✅ | ✅ |
| Dedicated down-facing landing camera | ✅ | ✅ |
| ArUco ID 33 landing pad | ✅ | ✅ |
| Human detection (OpenCV HOG) | ✅ | ✅ |
| Face detection (OpenCV Haar cascade) | ✅ | ✅ |
| MAVSDK ArUco XY auto-hover | ✅ | ✅ |
| Gamepad winch input controller | ✅ | ⚠️ controller source is included |
| Persistent Gazebo winch publisher bridge | ✅ | ✅ |
| Winch physics / dynamic rope system plugin | ❌ original source not supplied | ❌ full payload mode incomplete for new machines |
| Wind comparison plugin | ❌ original source not supplied | ❌ |
| Box stability plugin | ❌ original source not supplied | ❌ |

The repository therefore ships two model profiles:

- **`core`** — fully source-available flight + cameras; recommended for public users.
- **`full`** — exact final model supplied by the project, including references to four custom `.so` plugins whose source was not included in the uploaded material.

See [`OPEN_SOURCE_READINESS.md`](OPEN_SOURCE_READINESS.md) before making a public "fully reproducible" claim.

## Features

- 5.575 kg first-pass flight model (5.425 kg body + six 0.025 kg rotors).
- PX4 airframe **7001 Generic Hexarotor +**.
- Six Gazebo multicopter motor plugins with recorded geometry and rotation directions.
- 1280×720, 20 Hz, 110° gimballed RGB camera.
- 960×720, 30 Hz, 80° dedicated downward landing camera.
- ArUco `DICT_7X7_50`, marker ID `33`, 1.0 m marker on a 1.6 m pad.
- OpenCV HOG person detection and frontal-face detection (detection only; no identity recognition).
- MAVSDK Offboard XY centering with altitude held and automatic descent disabled.
- Linux gamepad winch control path and low-latency Gazebo Transport publisher bridge.

## Quick start

```bash
git clone <YOUR-GITHUB-URL>.git
cd fusion-hexa-gazebo-open-source

# 1) PX4 + simulator toolchain (fresh Ubuntu 24.04 recommended)
./setup/install_px4.sh
# Log out/reboot if the PX4 setup script asks you to.

# 2) Project dependencies + Python environment
./setup/install_project_dependencies.sh
./setup/setup_python.sh

# 3) Install the public/reproducible model profile
./setup/install_model.sh core

# 4) Build the PX4 SITL target
PX4_ROOT="$HOME/src/PX4-Autopilot" make -C "$HOME/src/PX4-Autopilot" px4_sitl
```

Then run the three public/reproducible terminals:

```bash
# Terminal 1 — PX4 + Gazebo
./scripts/launch_sim.sh

# Terminal 2 — Human / face / general ArUco vision
./scripts/run_vision.sh

# Terminal 3 — dedicated ArUco auto-hover
./scripts/run_auto_hover.sh
```

For the supplied **full** payload/winch design, read [`docs/WINCH.md`](docs/WINCH.md) and [`OPEN_SOURCE_READINESS.md`](OPEN_SOURCE_READINESS.md) first.

## Original four-terminal workflow

After a full-profile installation and once the missing custom system plugins are supplied/built, the original workflow becomes:

```bash
./scripts/launch_sim.sh       # Terminal 1
./scripts/run_vision.sh       # Terminal 2
./scripts/run_auto_hover.sh   # Terminal 3
./scripts/run_winch.sh        # Terminal 4
```

One-time gamepad setup:

```bash
./scripts/setup_gamepad.sh
./scripts/grant_gamepad_access.sh
```

This replaces the long manual JSON / `setfacl` sequence used during development.

## Safety scope

This repository is for **simulation/research**. The vehicle mass properties and inertia are documented as engineering estimates, not measured CAD properties. Auto-hover does not automatically descend. Do not transfer controller gains or safety assumptions directly to a real aircraft without system identification, validation, failsafes, and controlled flight testing.

## Documentation

- [`docs/INSTALL.md`](docs/INSTALL.md) — software installation from a fresh Ubuntu host.
- [`docs/QUICKSTART.md`](docs/QUICKSTART.md) — exact terminal sequence.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — components, topics, data flow.
- [`docs/WINCH.md`](docs/WINCH.md) — gamepad and payload/winch details.
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) — common failures.
- [`docs/PUBLISHING.md`](docs/PUBLISHING.md) — final GitHub publication and release checklist.
- [`docs/SOURCE_AUDIT.md`](docs/SOURCE_AUDIT.md) — mapping from the supplied archives to the clean repository.
- [`OPEN_SOURCE_READINESS.md`](OPEN_SOURCE_READINESS.md) — publication blockers and audit findings.
- [`SECURITY.md`](SECURITY.md) — secrets, permissions, and reporting.
- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) — upstream projects and attribution.

## License

Repository-original code, docs, and project assets are released under the MIT License, subject to the third-party notices and to the maintainer having the rights to publish the supplied CAD/media assets. See [`LICENSE`](LICENSE) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
