# Publishing to GitHub

This repository has been cleaned for public source control. Complete this checklist before the first public push.

## 1. Resolve the release gate

Read `../OPEN_SOURCE_READINESS.md`. The most important unresolved item is the missing source for the four custom Gazebo system plugins used by `model.full.sdf`. Until those sources are recovered, publish the `core` profile as the reproducible reference and describe `full` as an archival/incomplete profile.

Also confirm that you own or have redistribution permission for the CAD/STL and demonstration media in `assets/` and `docs/media/`.

## 2. Rotate credentials from the old development archive

The supplied development material contained `.env` credentials inside a nested Human_Detection checkout. They are excluded from this repository, but the original credentials should be revoked/rotated **before** any historical archive is published or shared.

Never add `.env`, passwords, API keys, application passwords, private keys, or access tokens to Git.

## 3. Choose the repository URL

Replace both placeholders after creating the GitHub repository:

- `<YOUR-GITHUB-URL>` in `README.md`
- `https://github.com/REPLACE_ME/fusion-hexa-gazebo-open-source` in `CITATION.cff`

Recommended repository name:

```text
fusion-hexa-gazebo
```

A concise GitHub description:

```text
Open PX4 SITL + Gazebo Harmonic hexacopter simulation with dual-camera vision, ArUco landing/hover control, and experimental payload/winch tooling.
```

Suggested topics:

```text
px4 gazebo gazebo-harmonic uav drone hexacopter sitl mavsdk opencv aruco computer-vision robotics simulation
```

## 4. Run the release checks

From the repository root:

```bash
./scripts/static_check.sh
```

On the target Ubuntu/PX4 machine also run:

```bash
./scripts/preflight.sh
gz sdf -k "$PX4_ROOT/Tools/simulation/gz/models/fusion_hexa/model.sdf"
```

Then perform a smoke test of the `core` profile from a fresh clone:

```bash
./setup/install_model.sh core
./scripts/launch_sim.sh
./scripts/run_vision.sh
./scripts/run_auto_hover.sh
```

Record the OS, PX4 commit/tag, Gazebo version, Python version, and test result in the GitHub release notes.

## 5. Git LFS recommendation

All current files are below GitHub's 100 MB per-file hard limit, but STL and MP4 files are large binary assets. Git LFS is recommended so repository history does not grow rapidly.

Before the first `git add`:

```bash
sudo apt install git-lfs
git lfs install
git lfs track "*.stl"
git lfs track "*.mp4"
```

Commit the resulting `.gitattributes` file together with the project.

## 6. Create the repository history

```bash
git init
git branch -M main
git add .
git status
git commit -m "Initial open-source release of Fusion Hexa Gazebo simulation"
```

Create an empty public GitHub repository, then attach and push it:

```bash
git remote add origin https://github.com/YOUR_USERNAME/fusion-hexa-gazebo.git
git push -u origin main
```

Do not use `git add -f` to bypass the `.gitignore` rules.

## 7. GitHub repository settings

Recommended settings:

- enable **Issues** and **Discussions**;
- enable **Dependabot alerts** and **secret scanning** where available;
- protect `main` after the initial push;
- require the `Static repository checks` workflow before merge;
- disable force-pushes to `main`;
- add the repository topics listed above.

## 8. Create the first release

After a clean-machine smoke test:

```bash
git tag -a v0.1.0 -m "Fusion Hexa public source release"
git push origin v0.1.0
```

Create a GitHub Release for `v0.1.0`. State explicitly whether the release is:

- **Core reproducible:** flight model + cameras + vision + auto-hover; or
- **Full reproducible:** only after all four missing custom Gazebo plugin sources are recovered and clean-machine tested.

Attach the checksum manifest (`SHA256SUMS`) if distributing release archives outside GitHub.

## 9. Citation and attribution

Update `CITATION.cff` with the final GitHub URL and maintainer/author details you want publicly associated with the project. Keep `THIRD_PARTY_NOTICES.md` with the repository and add attribution/license entries whenever new third-party assets or code are imported.
