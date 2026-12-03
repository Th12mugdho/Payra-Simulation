# Design Approaches A and B

The project evaluates two payload-delivery designs on the same Payra airframe.
Both use the same hexacopter, cameras, PX4 airframe (7001), 10 m winch, vision node,
ArUco auto-hover controller, and gamepad winch controller. They differ only in the
**payload box** and how it is stabilized against wind.

| | Design Approach A | Design Approach B |
|---|---|---|
| Payload CAD | `assets/cad/approach_A/Abox.stl` | `assets/cad/approach_B/Bbox.stl` |
| Drone + payload CAD | `assets/cad/approach_A/Drone_Abox.stl` | `assets/cad/approach_B/Drone_Bbox.stl` |
| Simulation payload mesh | `models/payra/meshes/approach_A_box.stl` | `models/payra/meshes/payload_box.stl` |
| Full model SDF | `models/payra/approach_A/model.full.sdf` | `models/payra/approach_B/model.full.sdf` |
| Payload collision box (m) | 0.289 × 0.401 × 0.259 | 0.241 × 0.275 × 0.259 |
| Payload inertia Ixx / Iyy / Izz (kg·m²) | 0.01622 / 0.01074 / 0.01741 | 0.01015 / 0.00889 / 0.00950 |
| Payload CG z offset (m) | −0.1294 | −0.1369 |
| Crosswind projected area (m²) | 0.1037 | 0.0711 |
| Wind stabilization | **Active** two-fan PID (`fan_kp 2.5`, `fan_ki 0.8`, `fan_kd 0.9`, max 1.40 N) | **Passive** (no fans) |
| Landing camera sensor name | `design_approach_A_landing_camera` | `design_approach_B_landing_camera` |
| Demo recording | `docs/media/approach_A/` | `docs/media/approach_B/` |

The Gazebo model and all topics keep the name `payra` for both approaches,
so every controller works unchanged. Only one approach is installed into PX4 at a time.

The `core` profile has no payload, so it is the same for A and B.

## Running Approach A

```bash
./setup/install_model.sh full A      # or: make install-A
./scripts/launch_sim.sh              # Terminal 1 — PX4 + Gazebo
./scripts/run_vision.sh              # Terminal 2 — vision
./scripts/run_auto_hover.sh          # Terminal 3 — ArUco auto-hover
./scripts/run_winch.sh               # Terminal 4 — winch
```

## Running Approach B

```bash
./setup/install_model.sh full B      # or: make install-B
./scripts/launch_sim.sh
./scripts/run_vision.sh
./scripts/run_auto_hover.sh
./scripts/run_winch.sh
```

## Switching approaches

Re-run `./setup/install_model.sh full A` or `full B` and restart Terminal 1. The
installer records the approach in `payra/PAYRA_APPROACH` inside the
PX4 model directory, and the run scripts read it so their console banners show
the active approach. You can override it for one run with
`PAYRA_APPROACH=A ./scripts/run_vision.sh`.
