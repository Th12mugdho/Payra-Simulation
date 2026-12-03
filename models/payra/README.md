# Payra model

`./setup/install_model.sh` copies one of these into PX4 as `payra/model.sdf`.

| File | Contents |
|---|---|
| `model.core.sdf` | Drone and cameras, no box or winch |
| `approach_A/model.full.sdf` | Drone, winch and the larger box with fans |
| `approach_B/model.full.sdf` | Drone, winch and the compact box with fins |

All three share the `meshes/` folder.
