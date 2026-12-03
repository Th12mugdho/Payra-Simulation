# Known limitations

Payra is at the design and simulation stage. This page lists what the simulation leaves out, and where it differs from the design in the [report](report/Payra_Design_Report.pdf).

## Missing Gazebo plugins

The `full` models ask for four custom plugins. One is in this repository. The source of the other three is not.

| Plugin | In this repository | Without it |
|---|---|---|
| `libFusionHexaWinch.so` | Yes, in `plugins/winch` | |
| `libFusionHexaRopeVisual.so` | No | The rope works but is not drawn |
| `libFusionHexaWindComparison.so` | No | The wind test cannot run |
| `libFusionHexaBoxStability.so` | No | The wind test cannot run |

Gazebo prints `Failed to load system plugin` for each missing one and carries on. Flight, cameras, marker hover and the winch all work.

`plugins/winch` is a re-implementation. The demo videos were recorded with the original plugins.

## Wind test

The swing results (5° for Approach A, 21° for Approach B) come from a stability plugin set to a **0.20 kg** box (`payload_mass` in `model.full.sdf`). The report's loaded boxes weigh about 2.2–2.4 kg. A heavier box swings less in the same wind, so use these numbers to compare the two designs, not to predict the real swing.

## Simulation compared with the design

| | Design | Simulation |
|---|---|---|
| Delivery height | 15 m | about 4–5 m |
| Rope length | 20 m | 10 m |
| Winch speed | 0.3–1 m/s | up to 0.15 m/s |
| Package release | Opens on the ground | Not simulated; the box is lowered and raised |
| Anti-theft rope cutter | Yes | Proteus circuit only |
| Approach A fans | IMU and PID | Needs the missing stability plugin |

The vehicle's mass properties are engineering estimates, not measurements.

## Not in this repository

The MATLAB/Simulink and Proteus project files. Their results are in the report.
