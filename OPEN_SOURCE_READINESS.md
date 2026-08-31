# Open-Source Readiness Audit

This file records what was found while converting the supplied development archives into a public GitHub repository.

## Critical findings

### 1. Four custom Gazebo system-plugin sources are missing

The supplied final `model.sdf` references:

- `libFusionHexaWinch.so` — `fusion_hexa::TensionWinch`
- `libFusionHexaRopeVisual.so` — `fusion_hexa::DynamicRopeVisual`
- `libFusionHexaWindComparison.so` — `fusion_hexa::WindComparison`
- `libFusionHexaBoxStability.so` — `fusion_hexa::BoxStability`

No source files or those binaries were present in the provided project archives. The winch **publisher bridge** source (`WinchPublisher.cc`) is present, but it is not the winch physics plugin.

**Impact:** the exact `full` model is not reproducible on a clean machine yet. The `core` profile removes that dependency and is the recommended public starting point.

**To close this blocker:** recover the original C++ source for all four plugins, add CMake build files, document their Gazebo APIs, and make `setup/build_plugins.sh` compile/install them. Do not publish binary-only `.so` files as a substitute for source if the goal is complete open source.

### 2. Secrets were present in the supplied Human_Detection copy

The uploaded vision archive contained real `.env` files in the nested Human_Detection repository. Those files are deliberately **not included** here. Anyone publishing the original archive should rotate/revoke the corresponding SMTP/Gmail app password and any other credentials that were present.

### 3. Nested repository / generated content was removed

The original archives contained development-only material that should not be committed:

- nested `.git/` metadata;
- Python `venv/` and `.venv/` environments;
- CMake `build/` output and compiled executables;
- Python caches;
- many timestamped `.bak` SDF snapshots;
- captured photos containing unrelated development data.

The clean repository keeps source, configs, models, essential assets, and documentation only.

### 4. Third-party Human_Detection repository

The supplied copy referenced `https://github.com/Th12mugdho/Human_Detection`. No project license file was found in the supplied clone. Because absence of a license does not grant redistribution rights, that repository is **not vendored** here. The Fusion Hexa vision node contains its own OpenCV HOG person-detector implementation and does not require that external repository.

### 5. Novelty claim

The statement that this Gazebo hexacopter model "has never been used before" cannot be established from the supplied files alone. Public documentation should describe it as a **custom Fusion Hexa model** unless a separate prior-art / publication search supports a stronger novelty claim.

## Release gate

Before calling the project "fully open-source and fully reproducible," complete all items below:

- [ ] Recover and publish source for the four missing custom Gazebo plugins.
- [ ] Build those plugins successfully on a clean Ubuntu 24.04 system.
- [ ] Run core flight, vision, auto-hover, and full winch tests from a fresh clone.
- [ ] Confirm ownership / redistribution permission for all STL and media assets.
- [ ] Rotate credentials that existed in the old `.env` files.
- [ ] Replace `<YOUR-GITHUB-URL>` and repository metadata before release.
- [ ] Create a tagged release and archive exact dependency versions / test logs.
