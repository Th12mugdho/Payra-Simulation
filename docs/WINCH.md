# Winch / Payload Control

## What is included

The repository includes:

- Linux joystick / evdev button discovery and mapping;
- saved config in `~/.config/fusion_hexa/winch_gamepad.json`;
- safety logic in `design_approach_B_winch_controller.py`;
- a persistent Gazebo Transport publisher bridge built from `WinchPublisher.cc`;
- the final supplied full SDF showing the expected winch-plugin configuration.

## What is missing

The actual Gazebo system plugin source that consumes `/model/fusion_hexa_0/winch/cmd_vel` and simulates tension/payout (`libFusionHexaWinch.so`) was not provided. The dynamic rope visualization plugin source is also absent. Therefore the public repository cannot reproduce the complete winch mechanics yet.

## Build publisher bridge

```bash
./setup/build_winch_bridge.sh
```

## Configure buttons

```bash
./scripts/setup_gamepad.sh
```

The development mapping recorded in the supplied README was:

```text
LOWER = 312
RAISE = 313
PAUSE = 304
```

The setup utility can detect and store a controller instead of relying on those exact codes.

## Grant current-session access

```bash
./scripts/grant_gamepad_access.sh
```

This uses `setfacl` on the configured `/dev/input/...` node. Device nodes can change after reconnect/reboot, so rerun the command when needed or install an appropriate udev rule for your specific controller.

## Run

```bash
./scripts/run_winch.sh
```

The controller's documented target speed remains 0.12 m/s with responsive acceleration/deceleration logic. Its safety checks depend on SDF/plugin telemetry and must be revalidated when the missing physics plugin source is recovered.
