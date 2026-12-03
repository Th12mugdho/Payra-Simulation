# How to run Payra

Finish the [installation](INSTALL.md) first. Run every command from the repository folder.

## 1. Choose a model

| Model | What it is | Command |
|---|---|---|
| Approach B | Drone and compact box with fins | `./setup/install_model.sh full B` |
| Approach A | Drone and larger box with two fans | `./setup/install_model.sh full A` |
| Core | Drone only, no box or winch | `./setup/install_model.sh core` |

PX4 holds one model at a time. To switch, run the command again and restart the simulation.

Check that everything is ready. Every line should say `[OK]`:

```bash
./scripts/preflight.sh
```

## 2. Start the simulation

Open a terminal for each part.

### Terminal 1: PX4 and Gazebo

```bash
./scripts/launch_sim.sh
```

Wait for Gazebo to open and PX4 to print `Ready for takeoff!`. With the `full` models, a few `Failed to load system plugin` messages are [expected](LIMITATIONS.md#missing-gazebo-plugins).

### Terminal 2: take off

Start QGroundControl. It connects by itself. Set a take-off height of 3–5 m, which suits the marker camera, and take off.

PX4 refuses to arm without QGroundControl. To fly without it, type this in the PX4 console (Terminal 1):

```text
param set NAV_DLL_ACT 0
commander takeoff
```

`commander land` brings it back down. The setting is saved; `param set NAV_DLL_ACT 2` restores it.

### Terminal 3: vision

```bash
./scripts/run_vision.sh
```

A window shows the gimballed camera. Point it from another terminal:

```bash
./controllers/vision/camera_forward.sh      # also: oblique, landing_down, left, right
```

### Terminal 4: hover over the marker

```bash
./scripts/run_auto_hover.sh
```

Fly the drone over the landing pad, 8 m along the x axis. When the camera sees marker 33, the drone centres itself above it and holds its height. It never descends on its own. Press `Ctrl+C` to stop, then switch to Hold or Land in QGroundControl.

### Terminal 5: winch

```bash
./scripts/run_winch.sh
```

Use the gamepad's LOWER, RAISE and PAUSE buttons. Lowering is blocked while the drone is on the ground or too low.

To test without a gamepad:

```bash
./scripts/run_winch.sh --lower-test 3       # lower for 3 seconds
./scripts/run_winch.sh --raise-test 3
```

## 3. Set up the gamepad

```bash
./scripts/setup_gamepad.sh          # once: choose the three buttons
./scripts/grant_gamepad_access.sh   # after every reboot or reconnect
```

## 4. Useful commands

```bash
PX4_GZ_MODEL_POSE="3,2,0.535,0,0,0" ./scripts/launch_sim.sh    # start somewhere else
./scripts/verify_topics.sh                                     # check the topics while it runs
pkill -x px4; pkill -f "gz sim"                                # stop everything
```

Something not working? See [Troubleshooting](TROUBLESHOOTING.md).
