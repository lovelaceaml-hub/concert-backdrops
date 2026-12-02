#!/usr/bin/env bash
# The concert's fonts (Cormorant Garamond, Jost) from Fontsource, converted into fonts/ (the npm registry sometimes
# stalls, so it tries again before giving up).
set -euo pipefail
pip install -q fonttools brotli
mkdir -p /tmp/fs && cd /tmp/fs
for attempt in 1 2 3 4; do
  npm pack -q --fetch-timeout=60000 --fetch-retries=4 @fontsource/cormorant-garamond @fontsource/jost @fontsource/outfit >/dev/null && break
  [ $attempt = 4 ] && exit 1; rm -f ./*.tgz; sleep $((attempt * 10))
done
for f in *.tgz; do d="${f%.tgz}"; mkdir -p "$d"; tar xzf "$f" -C "$d"; done
cd "$GITHUB_WORKSPACE" && python tools/setup_fonts.py /tmp/fs fonts
