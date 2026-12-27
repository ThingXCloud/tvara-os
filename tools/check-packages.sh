#!/bin/sh
# Verify that every package in config/package-lists resolves on Debian trixie
# with the same archive areas the image uses. Run inside debian:trixie as root.
set -eu

cat > /etc/apt/sources.list.d/tvara-check.sources <<'EOF'
Types: deb
URIs: http://deb.debian.org/debian
Suites: trixie trixie-updates trixie-backports
Components: main contrib non-free non-free-firmware

Types: deb
URIs: http://security.debian.org/debian-security
Suites: trixie-security
Components: main contrib non-free non-free-firmware
EOF
rm -f /etc/apt/sources.list.d/debian.sources

apt-get update -qq

pkgs=$(cat config/package-lists/*.list.chroot | sed 's/#.*//' | tr -s ' \n' '\n' | sed '/^$/d' | sort -u)

missing=0
for p in $pkgs; do
  if ! apt-cache show "$p" >/dev/null 2>&1; then
    echo "::error::package not found in trixie: $p"
    missing=1
  fi
done
[ "$missing" -eq 0 ] || exit 1

# Check the whole set installs together (dependency conflicts).
# shellcheck disable=SC2086
apt-get install --dry-run -qq $pkgs >/dev/null

echo "All $(echo "$pkgs" | wc -l) packages resolve."
