# Tvara OS: project context for Claude Code

Tvara OS is a Debian 13 (trixie) based desktop distribution published by
THINGXCLOUD TECHNOLOGIES Ltd. Goals: fast boot, developer-ready out of the
box, modern KDE Plasma 6 desktop. Owner: Nithin (GitHub org `ThingXCloud`).

## How it is built

- `live-build` configuration only; no forked packages. See `docs/ARCHITECTURE.md`.
- `build.sh` builds the ISO (needs root, Debian trixie). The ISO is amd64.
- Package lists: `config/package-lists/*.list.chroot`.
- Build-time scripts: `config/hooks/normal/*.hook.chroot` (run in order).
- Files copied into the image: `config/includes.chroot/`.
- Third-party apps: `config/includes.chroot/usr/lib/tvara/install-apps`.

## Pipelines

- `ci.yml`: lint + package-resolution check on every push/PR (fast).
- `build-iso.yml`: full ISO build (about 20-30 min), then `smoke-test.yml`.
- `smoke-test.yml`: boots the ISO in QEMU and runs `tools/smoke-test.py`.
- `release.yml`: tag `v*` builds and publishes a GitHub Release.

Verify changes by running CI, then `gh workflow run build-iso.yml`, and
reading the smoke-test job log.

## Rules

- Scripts are POSIX `sh` and must pass `shellcheck --shell=sh`; workflows
  must pass `actionlint`.
- Proprietary software (Chrome, Edge, VS Code, PyCharm, anything similar) is
  installed on first boot, not placed in the ISO, unless the owner explicitly
  opts in with `TVARA_BUNDLE_PROPRIETARY=1`.
- Keep boot fast: no new services enabled at boot without a reason; prefer
  socket activation.
- Never commit vendor signing keys or secrets.

## Open items

- Alpha release `v0.1.0-alpha.1` not yet published.
- Not yet tested on physical hardware (GPU drivers, Wi-Fi, Secure Boot,
  Calamares install).
- Backports kernel option for very new GPUs (for example Radeon RX 9000),
  to be validated against the NVIDIA DKMS module.
- Plasma look-and-feel package, SDDM/GRUB/Calamares branding.
- Confirm `non-free` stays in APT sources after a Calamares install.
