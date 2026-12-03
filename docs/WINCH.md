# Winch

The winch lowers the delivery box on a rope and reels it back in. It has three parts.

| Part | Location | Job |
|---|---|---|
| Winch plugin | `plugins/winch/` | Simulates the rope, drum and tension in Gazebo |
| Controller | `controllers/winch/winch_controller.py` | Reads the gamepad and applies the safety rules |
| Publisher bridge | `controllers/winch/bridge/` | Sends the controller's commands to Gazebo with low delay |

```bash
./setup/build_plugins.sh        # plugin
./setup/build_winch_bridge.sh   # bridge; run_winch.sh also builds it when needed
```

## Topics

| Topic | Direction | Meaning |
|---|---|---|
| `/model/payra_0/winch/cmd_vel` | In | Speed in m/s. Positive lowers, negative raises. |
| `/model/payra_0/winch/rope_length` | Out | Rope paid out, in metres |
| `/model/payra_0/winch/tension` | Out | Rope tension, in newtons |

The winch stops if it receives no command for 0.75 seconds. The rope length runs from 0.075 m to 10 m, and the speed is limited to 0.15 m/s. All of these are set in `models/payra/approach_*/model.full.sdf`.

## Safety rules

- Raising is always allowed.
- Lowering needs the drone to be airborne and the box to have enough clearance above the ground.
- If the controller loses the drone's position, lowering is blocked.

For gamepad setup, see [How to run](HOW_TO_RUN.md#3-set-up-the-gamepad).
