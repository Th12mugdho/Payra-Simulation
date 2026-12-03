# Architecture

```mermaid
flowchart LR
    PX4["PX4 SITL<br/>airframe 7001"] <--> GZ["Gazebo Harmonic<br/>Payra model"]
    GZ --> CAM1["Gimbal camera"]
    GZ --> CAM2["Downward camera"]
    CAM1 --> VIS["Vision node<br/>people, faces, marker"]
    CAM2 --> AH["Auto-hover<br/>marker 33"]
    AH -->|MAVSDK| PX4
    PAD["Gamepad"] --> WIN["Winch controller"]
    WIN --> BR["Publisher bridge"]
    BR --> WP["Winch plugin"]
    WP --> GZ
```

The parts talk over Gazebo Transport and MAVSDK. ROS 2 is not needed.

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
| `/payra/camera/image` | 2-axis gimbal RGB | 1280×720 @ 20 Hz, 110° HFOV |
| `/payra/landing_camera/image` | dedicated downward RGB | 960×720 @ 30 Hz, 80° HFOV |

## Vision outputs

`/payra/vision/status` is a Gazebo `StringMsg` containing JSON status.

`/payra/vision/marker_offset` is a Gazebo `Vector3d`:

- `x`: normalized horizontal image-center error;
- `y`: normalized vertical image-center error;
- `z`: estimated marker range in metres.

## Auto-hover control

The auto-hover node directly detects ID 33 from the dedicated camera and sends MAVSDK `VelocityBodyYawspeed` Offboard commands. It applies deadband, low-pass filtering, proportional control, speed saturation, and acceleration rate limiting. Altitude command remains zero.
