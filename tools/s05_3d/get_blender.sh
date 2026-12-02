#!/usr/bin/env bash
# The pinned official Blender (infra/toolchain.lock.json). download.blender.org sometimes refuses cloud runners
# (HTTP 403), so when the cached archive is missing it tries the official site, then Blender's public mirrors;
# scripts/install-blender.py then verifies the archive's SHA-256 against the pinned official checksum before use.
set -uo pipefail
read -r ARCH URL < <(python3 -c "import json; b=json.load(open('infra/toolchain.lock.json'))['blender']; print(b['archive'], b['url'])")
DL=.tools/blender-download
mkdir -p "$DL"
if [ ! -s "$DL/$ARCH" ]; then
  REL=${URL#https://download.blender.org/release/}
  for u in "$URL" "https://mirrors.ocf.berkeley.edu/blender/release/$REL" "https://mirror.clarkson.edu/blender/release/$REL" \
           "https://ftp.nluug.nl/pub/graphics/blender/release/$REL" "https://mirrors.dotsrc.org/blender/blender-release/$REL"; do
    for attempt in 1 2; do
      curl -fsSL --retry 2 --connect-timeout 30 -A "concert-video-pipeline/1.0" -o "$DL/$ARCH.partial" "$u" && mv "$DL/$ARCH.partial" "$DL/$ARCH" && break 2
      rm -f "$DL/$ARCH.partial"; sleep 20
    done
  done
fi
python3 scripts/install-blender.py
