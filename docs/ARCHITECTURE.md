# Tvara OS architecture

## Overview

```mermaid
flowchart LR
    A[Git repo: package lists, hooks, includes, branding] --> B[live-build]
    D[(Debian trixie mirrors + backports)] --> B
    B --> C[Hybrid live ISO]
    C --> E[Live session]
    E -->|Calamares| F[Installed system]
    F -->|apt| D
```

Tvara OS is a configuration layer over Debian. Installed systems update
straight from Debian mirrors; Tvara ships no package repository of its own
in v0.1.

## Decisions

| ID | Decision | Rationale | Trade-off |
|---|---|---|---|
| ADR-001 | Base on Debian 13 stable + backports | Stable core and long security support; newer kernel available when needed | Desktop packages are older than on rolling distros |
| ADR-002 | Build with `live-build` | Official Debian tooling, scriptable, config lives in Git | Less flexible than image-based (mkosi / OSTree) builds |
| ADR-003 | KDE Plasma 6 via `kde-plasma-desktop` | Modern UI without the full KDE app suite | Heavier than XFCE (roughly 300-400 MB more RAM at idle) |
| ADR-004 | Calamares installer | Familiar graphical installer with branding support | Extra packages on the live image |
| ADR-005 | Toolchains in Podman / Distrobox | Base stays small and stable; projects pin their own SDK versions | Slight learning curve for container-based dev |
| ADR-006 | No own APT repo in v0.1 | No signing or hosting burden; no security-update lag | Branding and config cannot be updated after install until a `tvara-*` package repo exists |

## Hardware support

| Hardware | What ships | Notes |
|---|---|---|
| AMD GPUs | Mesa (OpenGL, Vulkan, VA-API) + `firmware-amd-graphics` | Open-source, in-kernel driver. Cards newer than the trixie 6.12 kernel (for example Radeon RX 9000) need a backports kernel, which is not enabled yet. |
| Intel GPUs | Mesa + `intel-media-va-driver` / `i965-va-driver` + firmware | Open-source, in-kernel driver. |
| NVIDIA GPUs | Proprietary `nvidia-driver` (550 series) built with DKMS at image build time | See limitations below. |
| CPUs | `amd64-microcode`, `intel-microcode` | |
| Wi-Fi, Bluetooth, audio | Debian `firmware-*` packages, `firmware-sof-signed`, `bluez` | |

NVIDIA limitations, by design of the proprietary driver:

- **Secure Boot:** the DKMS-built module is not signed with a key the firmware
  trusts, so with Secure Boot on it will not load until the user enrols a
  Machine Owner Key. Until then the machine runs on a basic framebuffer,
  because the NVIDIA packages blacklist the open `nouveau` driver.
- **Older cards:** GPUs dropped from the 550 series are not supported by this
  image and also fall back to a basic framebuffer.
- **Size:** the driver adds several hundred MB to every image, including on
  machines without an NVIDIA card. A separate NVIDIA edition is the usual
  alternative.

The archive area `non-free` is enabled for the NVIDIA driver.

## Applications and toolchains

| Software | How it ships | Updates |
|---|---|---|
| Firefox Developer Edition, Brave | In the ISO, from the vendors' APT repos | apt |
| .NET SDK 8, 9, 10, 11 | In the ISO, from Microsoft's APT repo where a package exists, otherwise the official `dotnet-install` script | apt, or re-run of the script |
| PowerShell | In the ISO (Microsoft APT package, or .NET tool fallback) | apt / `dotnet tool update` |
| Node.js LTS + TypeScript | In the ISO, NodeSource APT repo + global npm package | apt / npm |
| Python, Vim, FileZilla, Git, Docker, Podman, build tools | In the ISO, from Debian | apt |
| Google Chrome, Microsoft Edge, Visual Studio Code | Downloaded from the vendor on first boot of the installed system | apt (vendor repo) |
| PyCharm | Downloaded from JetBrains on first boot into `/opt/pycharm` (checksum verified) | Re-run `/usr/lib/tvara/install-apps pycharm`, or use JetBrains Toolbox |

Chrome, Edge, VS Code and PyCharm are proprietary and their licence terms
restrict redistribution, so the default build does not place them in the ISO.
`tvara-firstboot-apps.service` installs them once the installed system is
online. `TVARA_BUNDLE_PROPRIETARY=1` (or the `bundle_proprietary` workflow
input) bundles them instead; use it only for private images or after
confirming redistribution rights.

.NET 9 is a short-term-support release; check its support status before
relying on it. Docker is socket-activated so it does not slow boot.

Vendor signing keys are fetched over HTTPS at build time and are not yet
pinned by fingerprint; that is a hardening item.

## Testing

`tools/smoke-test.py` (workflow `smoke-test.yml`, run after every ISO build)
boots the ISO in QEMU on the CI runner, logs in over the serial console and
checks the desktop, branding, toolchains and the first-boot install path.
It cannot cover real GPUs, Wi-Fi/Bluetooth hardware, Secure Boot or the
Calamares install flow; those need a physical machine.

## Fast-boot measures

| Measure | Where |
|---|---|
| Network-wait services disabled | `config/hooks/normal/0500-fastboot.hook.chroot` |
| zstd initramfs | same hook |
| Short systemd start/stop timeouts | same hook |
| zram swap instead of disk swap | `config/includes.chroot/etc/systemd/zram-generator.conf` |
| Hidden GRUB menu, zero timeout | `config/includes.chroot/etc/default/grub.d/tvara.cfg` |

## Security notes

- Security updates come directly from `security.debian.org`.
- The ISO is unsigned in v0.1. Publish `SHA256SUMS` with a GPG signature
  before any public release.
- Secure Boot works only while the image uses Debian's signed shim, GRUB and
  kernel. A custom kernel would need its own signing.

## Roadmap

1. First bootable ISO; fix package and boot issues; record a boot-time baseline.
2. Calamares branding (slideshow, logo, product name) and a post-install step
   that sets `MODULES=dep` in the initramfs on the installed system.
3. Plasma look-and-feel package so the Tvara wallpaper and theme are the default,
   plus SDDM and GRUB themes.
4. `tvara-*` meta-packages in a signed APT repository, so installed systems
   receive branding and config updates.
5. Signed releases and a download page.
6. Optional backports kernel build for very new hardware, checked against the
   NVIDIA DKMS module.
7. Confirm the installed system keeps `non-free` in its APT sources after
   Calamares, so the NVIDIA driver keeps receiving updates.
8. Pin vendor APT signing keys by fingerprint.
