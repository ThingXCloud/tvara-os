#!/bin/sh
# Build the Tvara OS live ISO. Run on Debian 13 (trixie) as root or via sudo.
# The ISO architecture matches the build host (amd64 host -> amd64 ISO).
set -eu

if [ "$(id -u)" -ne 0 ]; then
  exec sudo -E "$0" "$@"
fi

command -v lb >/dev/null 2>&1 || {
  echo "live-build is missing: apt install live-build" >&2
  exit 1
}

cd "$(dirname "$0")"
chmod +x auto/config config/hooks/normal/*.hook.chroot

lb clean
lb config
lb build 2>&1 | tee build.log

ls -lh ./*.iso
