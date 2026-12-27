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

# Version is passed to auto/config via the environment and to the branding
# hook via a file in the image.
TVARA_VERSION="${TVARA_VERSION:-0.1}"
TVARA_VERSION="${TVARA_VERSION#v}"
export TVARA_VERSION
printf '%s\n' "$TVARA_VERSION" > config/includes.chroot/etc/tvara-release

# Google Chrome and Microsoft Edge are only placed in the ISO on request
# (their licences restrict redistribution). Default: installed on first boot.
mkdir -p config/includes.chroot/etc/tvara
rm -f config/includes.chroot/etc/tvara/bundle-proprietary-browsers
if [ "${TVARA_BUNDLE_PROPRIETARY_BROWSERS:-0}" = 1 ]; then
  touch config/includes.chroot/etc/tvara/bundle-proprietary-browsers
fi
chmod +x config/includes.chroot/usr/lib/tvara/install-browsers

lb clean
lb config
# Plain sh has no pipefail, so carry the build's exit status past tee.
status_file=$(mktemp)
{ rc=0; lb build 2>&1 || rc=$?; echo "$rc" > "$status_file"; } | tee build.log
status=$(cat "$status_file")
rm -f "$status_file"
[ "$status" -eq 0 ] || { echo "lb build failed (exit $status); see build.log" >&2; exit "$status"; }

ls -lh ./*.iso
