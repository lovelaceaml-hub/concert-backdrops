#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v ffmpeg
command -v ffprobe
encoders=$(ffmpeg -hide_banner -encoders 2>/dev/null)
if [[ "$encoders" != *libx264* ]]; then
    echo "FFmpeg with libx264 is required." >&2
    exit 1
fi
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
LIBGL_ALWAYS_SOFTWARE=1 .venv/bin/python - <<'PY'
import moderngl

with moderngl.create_standalone_context(backend="egl") as ctx:
    print("EGL renderer:",ctx.info["GL_RENDERER"])
PY
