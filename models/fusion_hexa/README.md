# Fusion Hexa model profiles

`install_model.sh` copies one of these files to PX4 as `fusion_hexa/model.sdf`:

- `model.core.sdf`: source-available flight model + both camera systems; no missing custom FusionHexa system plugins.
- `model.full.sdf`: exact supplied final model, including payload, 15 m winch configuration, dynamic rope visuals, wind comparison, and box-stability plugin references.

The mesh directory is shared by both profiles. `model://fusion_hexa/...` URIs are resolved after installation into PX4's model directory.
