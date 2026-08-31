# Security Policy

## Secrets

Never commit `.env`, app passwords, SMTP credentials, tokens, private keys, QGroundControl secrets, or device-specific authentication material. The historical development archive contained real `.env` files; the clean repository intentionally excludes them.

If those credentials are still active, revoke/rotate them before publishing any historical archive.

## Input-device permissions

`grant_gamepad_access.sh` applies an ACL only to the configured Linux input device. Review the selected device path before entering a sudo password. Prefer a narrowly scoped udev rule over broad permissions such as `chmod 666 /dev/input/*`.

## Simulation versus real vehicles

The code is published for simulation/research. Offboard commands, gains, mass properties, estimated inertia, camera geometry, and winch safety assumptions must be independently validated before any real-world use.

## Reporting

Use the repository's private security-reporting mechanism if enabled. Do not post active credentials, sensitive logs, or private infrastructure details in a public issue.
