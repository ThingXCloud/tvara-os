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
