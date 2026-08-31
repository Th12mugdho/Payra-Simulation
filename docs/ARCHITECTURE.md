# Architecture

```mermaid
flowchart LR
    PX4[PX4 SITL
Airframe 7001] <-- actuator/sensor bridge --> GZ[Gazebo Harmonic
Fusion Hexa SDF]
    GZ --> CAM1[/fusion_hexa/camera/image]
    GZ --> CAM2[/fusion_hexa/landing_camera/image]
    CAM1 --> VIS[Vision Node
HOG + Face + ArUco]
    VIS --> STAT[/fusion_hexa/vision/status]
    VIS --> OFF[/fusion_hexa/vision/marker_offset]
    CAM2 --> AH[Auto-Hover V2
ArUco ID 33]
    AH -->|MAVSDK UDP 14540| PX4
    PAD[ArUco landing pad
DICT_7X7_50 ID 33] --> CAM1
    PAD --> CAM2
    PAD2[Linux gamepad] --> WIN[Winch Controller]
    WIN --> BR[Persistent gz Transport publisher]
    BR --> WT[/model/fusion_hexa_0/winch/cmd_vel]
    WT -.requires missing custom winch physics plugin.-> GZ
```

## Vehicle geometry

The aircraft is modeled as **Hexarotor +**:

| Motor | Position | Direction |
|---:|---|---|
| 0 | front | CW |
| 1 | rear | CCW |
| 2 | rear-right | CW |
| 3 | front-left | CCW |
| 4 | front-right | CCW |
| 5 | rear-left | CW |

See `config/flight_model_metadata.json` for exact recorded coordinates.

## Camera topics

| Topic | Camera | Nominal config |
|---|---|---|
| `/fusion_hexa/camera/image` | 2-axis gimbal RGB | 1280×720 @ 20 Hz, 110° HFOV |
| `/fusion_hexa/landing_camera/image` | dedicated downward RGB | 960×720 @ 30 Hz, 80° HFOV |

## Vision outputs

`/fusion_hexa/vision/status` is a Gazebo `StringMsg` containing JSON status.

`/fusion_hexa/vision/marker_offset` is a Gazebo `Vector3d`:

- `x`: normalized horizontal image-center error;
- `y`: normalized vertical image-center error;
- `z`: estimated marker range in metres.

## Auto-hover control

The auto-hover node directly detects ID 33 from the dedicated camera and sends MAVSDK `VelocityBodyYawspeed` Offboard commands. It applies deadband, low-pass filtering, proportional control, speed saturation, and acceleration rate limiting. Altitude command remains zero.
