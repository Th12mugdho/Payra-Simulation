# Contributing

Contributions are welcome, especially re-implementations of the [missing Gazebo plugins](docs/LIMITATIONS.md#missing-gazebo-plugins), reproducibility testing, parameter identification, and documentation corrections.

## Development rules

1. Do not commit virtual environments, build output, credentials, or generated captures.
2. Keep scripts repository-relative and support `PX4_ROOT` rather than hard-coded home-directory paths.
3. Run `./scripts/static_check.sh` before opening a pull request.
4. For control changes, document the physical/sign convention and provide before/after simulation evidence.
5. Do not weaken safety limits merely to make a demo appear stable.
6. Third-party code must have a compatible redistribution license and attribution.

## Missing-plugin contributions

A replacement for a missing system plugin must include source, build instructions, documented topics/parameters, and at least one repeatable test. Do not submit an opaque `.so` alone.
