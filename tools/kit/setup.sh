#!/bin/bash
# One setup for every concert render machine: Claude cloud, Codex Cloud, GitHub Actions, Antigravity, any Linux box.
#
#   bash tools/kit/setup.sh            installs what is missing, then checks everything; ends with "KIT READY"
#   bash tools/kit/setup.sh --check    only the check
#   bash tools/kit/setup.sh --no-blender   for a machine that only finishes (joins, music, checks, Drive)
#
# Installs the pinned Blender (infra/toolchain.lock.json, the version every film uses), ffmpeg and the headless
# OpenGL libraries, the kit's Python packages (tools/kit/requirements.txt) and the concert fonts. Every download has
# a time limit and is tried again. Everything is kept in KIT_CACHE (default ~/.cache/concert-kit), so a second run
# on the same machine, or another checkout on it, takes seconds. Nothing here reads or prints a secret.
set -euo pipefail
START=$(date +%s)
source "$(dirname "$0")/lib.sh"
CHECK_ONLY=0 NO_BLENDER=0
for a in "$@"; do
  case $a in --check) CHECK_ONLY=1 ;; --no-blender) NO_BLENDER=1 ;; *) echo "unknown option $a"; exit 2 ;; esac
done
mkdir -p "$KIT_CACHE/downloads" "$KIT_CACHE/logs"
LOGS=$KIT_CACHE/logs
say() { echo "kit setup: $*"; }

SUDO=""
if [ "$(id -u)" != 0 ]; then command -v sudo >/dev/null && sudo -n true 2>/dev/null && SUDO=sudo; fi
CAN_APT=0
command -v apt-get >/dev/null && { [ "$(id -u)" = 0 ] || [ -n "$SUDO" ]; } && CAN_APT=1

# ---- 1. system packages (only the missing ones) ------------------------------------------------------------
APT_PKGS="ffmpeg xz-utils curl ca-certificates python3-venv libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0
  libsm6 libgl1 libegl1 libgles2 libgl1-mesa-dri libegl-mesa0"
apt_missing() {
  local p miss=""
  command -v dpkg-query >/dev/null || return 0
  for p in $APT_PKGS; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "install ok installed" || miss="$miss $p"
  done
  echo "$miss"
}
apt_install() {
  local miss; miss=$(apt_missing)
  [ -z "$miss" ] && { echo "system packages present"; return 0; }
  [ "$CAN_APT" = 1 ] || { echo "missing$miss and no root or sudo to install them"; return 0; }
  local o=(-o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 -o Acquire::Retries=3 -o DPkg::Lock::Timeout=120)
  retry 4 300 $SUDO apt-get "${o[@]}" update -qq || return 1
  # shellcheck disable=SC2086
  retry 4 600 $SUDO env DEBIAN_FRONTEND=noninteractive apt-get "${o[@]}" install -y -qq --no-install-recommends $miss \
    || return 1
  echo "system packages installed:$miss"
}

# ---- 2. Blender, pinned and checksum-verified -----------------------------------------------------------------
blender_install() {
  [ "$NO_BLENDER" = 1 ] && { echo "Blender not needed here"; return 0; }
  [ -x "$BLENDER" ] && { echo "Blender present"; return 0; }
  if [ "$(uname -s)" != Linux ]; then
    echo "not Linux: set BLENDER to an installed Blender $BLENDER_VERSION (this script does not change a Mac)"; return 0
  fi
  local repo_copy=$ROOT/.tools/$BLENDER_DIRNAME
  if [ -x "$repo_copy/blender" ] && [ ! -L "$repo_copy" ]; then   # installed earlier by scripts/install-blender.py
    ln -sfn "$repo_copy" "$KIT_CACHE/$BLENDER_DIRNAME"; echo "using $repo_copy"; return 0
  fi
  local spec url sha archive
  spec=$(python3 -c "import json; b=json.load(open('$ROOT/infra/toolchain.lock.json'))['blender']; print(b['url'], b['sha256'], b['archive'])")
  read -r url sha archive <<< "$spec"
  local file=$KIT_CACHE/downloads/$archive rel=${url#https://download.blender.org/release/}
  # the official site first, then two of its listed mirrors (the official site sometimes refuses cloud machines)
  local m mirrors="$url https://mirrors.ocf.berkeley.edu/blender/release/$rel https://ftp.nluug.nl/pub/graphics/blender/release/$rel"
  if [ ! -s "$file" ] || ! echo "$sha  $file" | sha256sum -c --status; then
    for m in $mirrors; do
      echo "downloading Blender $BLENDER_VERSION from ${m%%/release*}"
      if retry 3 900 curl -fsSL --connect-timeout 20 --speed-limit 200000 --speed-time 60 -C - -o "$file.part" "$m" \
          && echo "$sha  $file.part" | sha256sum -c --status; then
        mv "$file.part" "$file"; break
      fi
      rm -f "$file.part"
    done
  fi
  echo "$sha  $file" | sha256sum -c --status || { echo "Blender download failed or its checksum does not match"; return 1; }
  rm -rf "$KIT_CACHE/$BLENDER_DIRNAME.tmp" && mkdir -p "$KIT_CACHE/$BLENDER_DIRNAME.tmp"
  tar -xf "$file" -C "$KIT_CACHE/$BLENDER_DIRNAME.tmp" || return 1
  rm -rf "$KIT_CACHE/$BLENDER_DIRNAME" && mv "$KIT_CACHE/$BLENDER_DIRNAME.tmp/$BLENDER_DIRNAME" "$KIT_CACHE/$BLENDER_DIRNAME" \
    || return 1
  rm -rf "$KIT_CACHE/$BLENDER_DIRNAME.tmp"
  [ "${KIT_KEEP_ARCHIVE:-1}" = 1 ] || rm -f "$file"
  echo "Blender installed"
}

# ---- 3. Python packages -------------------------------------------------------------------------------------------
python_install() {
  local want; want=$(sha256sum "$KIT_DIR/requirements.txt" | cut -c1-16)
  [ -x "$KIT_PY" ] && [ "$(cat "$KIT_VENV/.kit-req" 2>/dev/null)" = "$want" ] && { echo "Python packages present"; return 0; }
  export PIP_CACHE_DIR=$KIT_CACHE/pip UV_CACHE_DIR=$KIT_CACHE/uv
  if [ ! -x "$KIT_PY" ]; then
    if command -v uv >/dev/null; then
      retry 2 300 uv venv -q --python 3.12 "$KIT_VENV" || retry 2 300 uv venv -q "$KIT_VENV" || return 1
    else
      python3 -m venv "$KIT_VENV" 2>/dev/null || { wait_apt; rm -rf "$KIT_VENV"; python3 -m venv "$KIT_VENV" || return 1; }
    fi
  fi
  if command -v uv >/dev/null; then
    retry 3 900 uv pip install -q --python "$KIT_PY" -r "$KIT_DIR/requirements.txt" || return 1
  else
    retry 3 900 "$KIT_PY" -m pip install -q --disable-pip-version-check --timeout 30 --retries 3 -r "$KIT_DIR/requirements.txt" \
      || return 1
  fi
  echo "$want" > "$KIT_VENV/.kit-req"
  echo "Python packages installed"
}

# ---- 4. fonts: the pinned Fontsource families, converted by tools/setup_fonts.py ----------------------------------
fonts_install() {
  [ -f "$ROOT/fonts/jost-latin-500-normal.ttf" ] && [ -f "$ROOT/fonts/cormorant-garamond-latin-700-normal.ttf" ] \
    && { echo "fonts present"; return 0; }
  if [ ! -f "$KIT_CACHE/fonts/jost-latin-500-normal.ttf" ]; then
    local src=$KIT_CACHE/fonts-src fam url
    rm -rf "$src" && mkdir -p "$src"
    for fam in cormorant-garamond jost outfit; do
      url=$(retry 3 60 curl -fsSL --connect-timeout 15 "https://registry.npmjs.org/@fontsource/$fam/latest" \
        | python3 -c "import json,sys; print(json.load(sys.stdin)['dist']['tarball'])") || return 1
      retry 3 300 curl -fsSL --connect-timeout 15 -o "$src/$fam.tgz" "$url" || return 1
      mkdir -p "$src/$fam" && tar xzf "$src/$fam.tgz" -C "$src/$fam" || return 1
    done
    "$KIT_PY" "$ROOT/tools/setup_fonts.py" "$src" "$KIT_CACHE/fonts" >/dev/null || return 1
  fi
  mkdir -p "$ROOT/fonts"
  cp "$KIT_CACHE/fonts/"*.ttf "$ROOT/fonts/" || return 1
  echo "fonts installed"
}

APT_PID=""
wait_apt() { [ -n "$APT_PID" ] && { wait "$APT_PID" || true; APT_PID=""; }; return 0; }

if [ "$CHECK_ONLY" = 0 ]; then
  # apt and the Blender download run side by side; Python waits for apt only if it needs python3-venv
  apt_install > "$LOGS/apt.log" 2>&1 & APT_PID=$!
  blender_install > "$LOGS/blender.log" 2>&1 & BL_PID=$!
  ok=1
  python_install > "$LOGS/python.log" 2>&1 || { ok=0; say "Python packages FAILED:"; tail -5 "$LOGS/python.log"; }
  [ "$ok" = 1 ] && { fonts_install > "$LOGS/fonts.log" 2>&1 || { ok=0; say "fonts FAILED:"; tail -5 "$LOGS/fonts.log"; }; }
  if [ -n "$APT_PID" ]; then wait "$APT_PID" || { ok=0; say "system packages FAILED:"; tail -5 "$LOGS/apt.log"; }; fi
  wait "$BL_PID" || { ok=0; say "Blender FAILED:"; tail -5 "$LOGS/blender.log"; }
  for f in apt blender python fonts; do [ -s "$LOGS/$f.log" ] && say "$(tail -1 "$LOGS/$f.log")"; done
  mkdir -p "$ROOT/.tools" && [ -d "$KIT_CACHE/$BLENDER_DIRNAME" ] && [ ! -e "$ROOT/.tools/$BLENDER_DIRNAME" ] \
    && ln -s "$KIT_CACHE/$BLENDER_DIRNAME" "$ROOT/.tools/$BLENDER_DIRNAME"
  [ -e "$ROOT/.venv-kit" ] || ln -s "$KIT_VENV" "$ROOT/.venv-kit"
fi

# ---- 5. the self-check --------------------------------------------------------------------------------------------
rm -f "$KIT_CACHE/READY"
fail=()
bv="no Blender (finishing machine)"
[ "$NO_BLENDER" = 1 ] || bv=$("$BLENDER" --version 2>/dev/null | head -1 || true)
[ "$NO_BLENDER" = 1 ] || [[ "$bv" == "Blender $BLENDER_VERSION"* ]] || fail+=("Blender $BLENDER_VERSION (found: ${bv:-none at $BLENDER})")
if [ ${#fail[@]} = 0 ] && [ "$NO_BLENDER" = 0 ]; then
  "$BLENDER" -b --factory-startup --python-exit-code 1 --python-expr \
    "import bpy; bpy.context.scene.render.engine = 'CYCLES'; print('KIT-BPY-OK')" 2>&1 | grep -q KIT-BPY-OK \
    || fail+=("Blender starts without a screen and loads Cycles")
  [ -n "$(kit_ocio)" ] || fail+=("Blender colour config")
fi
if command -v ffmpeg >/dev/null; then
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 || fail+=("ffmpeg with libx264")
else
  fail+=("ffmpeg")
fi
py=$("$KIT_PY" - 2>&1 <<'PY' || true
import moderngl, numpy, scipy, PIL, OpenEXR, PyOpenColorIO, librosa, soundfile, fontTools, cv2, googleapiclient, sys
with moderngl.create_standalone_context(backend="egl") as ctx:
    print("KIT-PY-OK", sys.version.split()[0], ctx.info["GL_RENDERER"])
PY
)
[[ "$py" == *KIT-PY-OK* ]] || fail+=("Python packages and headless OpenGL: $(echo "$py" | tail -1)")
for f in jost-latin-500-normal cormorant-garamond-latin-700-normal outfit-latin-700-normal; do
  [ -f "$ROOT/fonts/$f.ttf" ] || fail+=("font $f")
done
SECS=$(( $(date +%s) - START ))
if [ ${#fail[@]} = 0 ]; then
  info=$(echo "$py" | grep KIT-PY-OK | sed 's/KIT-PY-OK //')
  [ "$NO_BLENDER" = 1 ] || date -u +%FT%TZ > "$KIT_CACHE/READY"
  echo "KIT READY: $bv, $(ffmpeg -version | head -1 | cut -d' ' -f1-3), Python and OpenGL ${info}, fonts; ${SECS} s"
  exit 0
fi
echo "KIT NOT READY after ${SECS} s. Missing or broken:"
printf '  - %s\n' "${fail[@]}"
echo "Logs: $LOGS (apt.log, blender.log, python.log, fonts.log)"
exit 1
