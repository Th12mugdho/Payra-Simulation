<div align="center">

<img src="docs/images/logo.png" alt="Payra logo: a pigeon formed from a drone" width="200">

# Payra

**A delivery drone that never lands.** It hovers over the target and lowers the package on a winch.

PX4 SITL + Gazebo Harmonic simulation of a hexacopter with ArUco marker guidance, computer vision and two delivery-box designs.

[![Static checks](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Ubuntu 24.04](https://img.shields.io/badge/Ubuntu-24.04-E95420?logo=ubuntu&logoColor=white)
![PX4 v1.17.0](https://img.shields.io/badge/PX4-v1.17.0-0A3D62)
![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-F58113)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[**Watch the demo**](https://youtu.be/VV3mfUrWGZs) · [**Run it**](#run-the-simulation) · [**Design report**](docs/report/Payra_Design_Report.pdf) · [**Poster**](docs/report/Payra_Poster.pdf)

<a href="https://youtu.be/VV3mfUrWGZs"><img src="docs/images/delivery.gif" alt="The drone hovers over the marker, lowers the box to it, then reels it back in" width="720"></a>

<sub>Left: the Gazebo world. Right: the drone's downward camera tracking the marker. Click for the full video.</sub>

</div>

## Why Payra

In a dense city like Dhaka, road traffic slows down deliveries of medicine, food and emergency supplies. Most delivery drones need a clear place to land, and crowded streets and rooftops rarely have one.

Payra (পায়রা, "pigeon") stays in the air. It flies to the delivery point by GPS, lines itself up over a printed marker, lowers the box on a rope, reels the rope back in and flies home.

This repository holds the simulation from our final year design project at BRAC University: the drone and box models, the flight and vision controllers, and the winch.

## How a delivery works

```mermaid
flowchart LR
    A[Take off] --> B[Fly to the<br/>GPS target]
    B --> C[Find the<br/>ArUco marker]
    C --> D[Centre and hover<br/>above it]
    D --> E[Lower the box<br/>on the winch]
    E --> F[Reel the rope in]
    F --> G[Return home]
```

| 1. Lock on to the marker | 2. Lower the box | 3. Reel in |
|:---:|:---:|:---:|
| ![The camera view outlines the marker in green](docs/images/b2_marker_lock.jpg) | ![The box hangs on its rope just above the marker](docs/images/b3_lowering.jpg) | ![The box is pulled back up to the drone](docs/images/b4_reel_in.jpg) |

**In the [demo video](https://youtu.be/VV3mfUrWGZs)** (Design Approach B):
[0:24 take-off](https://youtu.be/VV3mfUrWGZs?t=24) ·
[1:12 marker found](https://youtu.be/VV3mfUrWGZs?t=72) ·
[1:48 lowering the box](https://youtu.be/VV3mfUrWGZs?t=108) ·
[2:50 reeling in](https://youtu.be/VV3mfUrWGZs?t=170) ·
[3:44 wind gust test](https://youtu.be/VV3mfUrWGZs?t=224)

## Two box designs

A box on a rope swings in the wind. We designed and simulated two ways to steady it, on the same drone.

| | Approach A: active | Approach B: passive ✅ selected |
|---|:---:|:---:|
| | <img src="docs/images/cad_drone_A.png" width="300" alt="Drone carrying the Approach A box"> | <img src="docs/images/cad_drone_B.png" width="300" alt="Drone carrying the Approach B box"> |
| Box | <img src="docs/images/cad_box_A.png" width="220" alt="Box with two fans"> | <img src="docs/images/cad_box_B.png" width="220" alt="Box with fins"> |
| How it stays steady | Two fans driven by an IMU and PID control | Fins and a weighted base |
| Peak swing in a 4 m/s gust ¹ | **5°** | 21° |
| Time to settle ¹ | **3 s** | 12 s |
| Target delivery accuracy | **±1 m** | ±2–3 m |
| Battery left after the mission ² | 8% | **16%** |
| Peak current ² | 165 A | **146.5 A** |
| Box weight, empty | 855 g | **735 g** |
| Total cost | 137,100 BDT | **129,200 BDT** |

**We chose Approach B.** It is lighter, cheaper and has no extra electronics to fail. It is also the only one that meets our 15% battery reserve. The price is more swing: in the gust test it missed our 5° limit, which Approach A met.

<sub>¹ Simulated with a 0.20 kg box. A loaded box is about ten times heavier and would swing less. See [Known limitations](docs/LIMITATIONS.md).<br>
² MATLAB model of a 492-second mission on a 16 Ah battery.</sub>

<details>
<summary><b>Power and battery charts (MATLAB)</b></summary>

Red is Approach A, blue is Approach B. The high plateau is the hover while the winch runs.

| Power over the mission | Battery charge over the mission |
|:---:|:---:|
| ![Approach A draws more power in every phase](docs/images/power_profile.png) | ![Approach B finishes with more charge left](docs/images/battery_soc.png) |

</details>

<details>
<summary><b>Approach A in simulation</b></summary>

| Approach | Marker lock | Lowering | Reeling in |
|:---:|:---:|:---:|:---:|
| ![Flying towards the marker](docs/images/a1_approach.jpg) | ![Hovering above the marker](docs/images/a2_marker_lock.jpg) | ![Box on its way down](docs/images/a3_lowering.jpg) | ![Box on its way up](docs/images/a4_reel_in.jpg) |

</details>

<details>
<summary><b>More screenshots</b></summary>

| Take-off, still searching for the marker | Wind gust test (Approach B) |
|:---:|:---:|
| ![Drone flying with the box attached, marker not found yet](docs/images/b1_takeoff.jpg) | ![Box hanging on its rope while the gust test runs in a terminal](docs/images/b5_gust_test.jpg) |
| **Marker tracking with a real camera** | **Anti-theft circuit, normal state** |
| ![A printed marker tracked indoors at 0.95 m](docs/images/vision_aruco_webcam.jpg) | ![Proteus circuit with the green LED on](docs/images/circuit_normal.png) |

</details>

## What's inside

- **Flight model:** a 5.6 kg hexacopter in PX4 and Gazebo, with its own PX4 airframe.
- **Marker hover:** finds ArUco marker 33 with a downward camera and centres the drone over it using MAVSDK.
- **Vision:** detects people, faces and the landing marker from a gimballed camera. It does not identify anyone.
- **Winch:** a rope-and-drum physics plugin, controlled with a gamepad. It refuses to lower the box when the drone is too low.
- **Anti-theft circuit:** designed and simulated in Proteus. If someone pulls the rope, it sounds an alarm and cuts it.

| Marker detection | Person detection | Anti-theft circuit, triggered |
|:---:|:---:|:---:|
| ![Marker found at 8.76 m](docs/images/vision_marker.jpg) | ![Person outlined from above](docs/images/vision_human.jpg) | ![Proteus circuit with the red alarm LED on](docs/images/circuit_triggered.png) |

## Run the simulation

You need **Ubuntu 24.04**. WSL 2 works too. The first setup downloads and builds PX4, so allow some time.

**1. Download**

The 3D models are stored with Git LFS, so install it before you clone.

```bash
sudo apt install git git-lfs && git lfs install
git clone https://github.com/Th12mugdho/fusion-hexa-gazebo.git payra
cd payra
```

**2. Set up (once)**

```bash
./setup/install_px4.sh                   # PX4 v1.17.0 and Gazebo; log out and back in afterwards
./setup/install_project_dependencies.sh
./setup/setup_python.sh
./setup/install_airframe.sh              # adds the Payra drone to PX4 and builds it
./setup/build_plugins.sh                 # builds the winch
```

**3. Choose a box design**

```bash
./setup/install_model.sh full B          # or: full A, or: core (drone only)
```

**4. Fly**, with each command in its own terminal:

```bash
./scripts/launch_sim.sh                  # PX4 + Gazebo
./scripts/run_vision.sh                  # people, face and marker detection
./scripts/run_auto_hover.sh              # centre over the marker
./scripts/run_winch.sh                   # lower and raise the box (gamepad)
```

Open [QGroundControl](https://qgroundcontrol.com/) to arm and take off. The [full run guide](docs/HOW_TO_RUN.md) covers gamepad setup and how to fly without QGroundControl.

## Repository layout

```text
payra/
├── models/            Gazebo models
│   ├── payra/           the drone: core, approach_A and approach_B versions
│   └── payra_landing_pad/   the ArUco landing pad
├── controllers/       Python controllers
│   ├── auto_hover/      marker centring
│   ├── vision/          person, face and marker detection
│   └── winch/           gamepad winch control
├── plugins/winch/     winch and rope physics for Gazebo (C++)
├── px4/               PX4 airframe and compass fix
├── config/            motor geometry and flight-model data
├── setup/             one-time install scripts
├── scripts/           scripts you run to fly
├── assets/cad/        original CAD meshes (STL)
└── docs/              guides, report, poster, images and videos
```

## Documentation

| Guide | What it covers |
|---|---|
| [How to run](docs/HOW_TO_RUN.md) | Every command, step by step |
| [Installation](docs/INSTALL.md) | Setup in detail |
| [Design approaches](docs/DESIGN_APPROACHES.md) | How the two models differ |
| [Architecture](docs/ARCHITECTURE.md) | Components, topics and data flow |
| [Winch](docs/WINCH.md) | Winch plugin and gamepad |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Common problems |
| [Known limitations](docs/LIMITATIONS.md) | What the simulation does not cover |

## Team

Final Year Design Project (EEE 499), Group 03, Department of Electrical and Electronic Engineering, **BRAC University**, 2026.

| Member | Work |
|---|---|
| Md. Tasneemul Hassan | Gazebo world and payload physics |
| Mahedi Hasan Tamim | Flight control and navigation |
| Ahamad Sajid Rejwan | Computer vision |
| Fairooz Aniqa Protiva | Power analysis and circuit design |
| Ziya Mohammad Sayef Ullah | 3D design |

**Supervisors:** Dr. A.K.M. Abdul Malek Azad, Ihteyaz Aqaeed Avash and Saif Ahmed Sunny.

## License

[MIT](LICENSE). Third-party software is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). This is a research simulation: do not use its control gains on a real aircraft without your own testing.
