<p align="center">
  <img src="branding/tvara-lockup-light-bg.png" alt="Tvara OS" width="420">
</p>

# Tvara OS

A fast-booting, developer-first Linux desktop built on Debian 13 (trixie) with KDE Plasma 6.
*Tvarā* is Sanskrit for speed.

Published by **THINGXCLOUD TECHNOLOGIES Ltd** · <https://thingx.cloud>

> **Status:** early scaffold. The configuration has not yet produced a tested ISO.
> Expect to fix package names and boot issues on the first builds.

## Design principles

| Principle | What it means here |
|---|---|
| Thin layer over Debian | Package lists and config only. No forked packages, so Debian security updates apply unchanged. |
| Fast boot | No network-wait at boot, zstd initramfs, zram swap, hidden GRUB menu, short systemd timeouts. |
| Clean base, containerised toolchains | Git, Podman, Distrobox and Flatpak in the base. Language SDKs live in containers. |
| Reproducible | The whole OS is defined in this repo and built by `live-build`. |

## What's included

- **GPU drivers:** AMD and Intel (Mesa), NVIDIA (proprietary 550 series via DKMS), plus CPU microcode and Wi-Fi, Bluetooth and audio firmware.
- **Browsers:** Firefox Developer Edition and Brave in the ISO. Google Chrome and Microsoft Edge install automatically on first boot of the installed system.
- **Languages and runtimes:** .NET SDK 8, 9, 10 and 11, PowerShell, Node.js LTS with TypeScript, Python 3.
- **Editors and IDEs:** Vim in the ISO. Visual Studio Code and PyCharm install automatically on first boot.
- **Dev tools:** Git, GitHub CLI, build tools, Docker, Podman, Distrobox, Flatpak, FileZilla, database clients.

Details and known limitations (Secure Boot with NVIDIA, very new GPUs) are in `docs/ARCHITECTURE.md`.

## Build

On a Debian 13 machine or VM (the ISO matches the host architecture):

```bash
sudo apt install live-build
git clone https://github.com/ThingXCloud/tvara-os.git
cd tvara-os
./build.sh
```

The result is `tvara-os-0.1-<arch>.hybrid.iso`. Test it with:

```bash
qemu-system-x86_64 -enable-kvm -m 4G -smp 4 -bios /usr/share/ovmf/OVMF.fd \
  -cdrom tvara-os-0.1-amd64.hybrid.iso
```

Measure boot time inside the VM with `systemd-analyze` and `systemd-analyze blame`.

## Pipelines

| Workflow | Trigger | What it does |
|---|---|---|
| `ci.yml` | Every push to `main` and every pull request | ShellCheck, actionlint, checks that every listed package exists on trixie, and that `lb config` generates |
| `build-iso.yml` | Manual run, weekly schedule | Builds the ISO, uploads it with `SHA256SUMS`, then boot-tests it |
| `smoke-test.yml` | After every ISO build, or manually with a run ID | Boots the ISO in a VM and checks desktop, branding, toolchains and installers |
| `release.yml` | Tag push, e.g. `git tag v0.1.0 && git push --tags` | Builds the ISO and publishes a GitHub Release (ISOs over 2 GiB are split into parts) |

## Repository layout

```text
auto/config                     live-build options (base, ISO metadata)
build.sh                        one-command build
config/package-lists/           what gets installed (desktop, dev)
config/hooks/normal/            build-time scripts (fast boot, branding)
config/includes.chroot/         files copied into the image
branding/                       logo, wordmark, wallpaper (SVG + PNG)
tools/gen_art.py                regenerates everything in branding/
docs/ARCHITECTURE.md            decisions and roadmap
tools/check-packages.sh         CI check that package lists resolve
.github/workflows/              CI, ISO build and release pipelines
```

## Licence

- Build scripts and configuration: MIT (see `LICENSE`).
- Artwork in `branding/`: CC BY-SA 4.0. "Tvara OS" and the Tvara logo are
  marks of THINGXCLOUD TECHNOLOGIES Ltd.
- Tvara OS is not affiliated with or endorsed by the Debian Project.
  Debian is a registered trademark of Software in the Public Interest, Inc.
