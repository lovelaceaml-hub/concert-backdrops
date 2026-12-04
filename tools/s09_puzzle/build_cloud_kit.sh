#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 || $1 != *.tar.gz ]]; then
    echo "Usage: $0 OUTPUT.tar.gz" >&2
    exit 2
fi

output="$(realpath -m -- "$1")"
repo="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
cd "$repo"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
kit="$work/codex-cloud-concert-render"
mkdir -p "$kit"

source_files=(
    tools/codex_cloud_render.py
    tools/s09_puzzle/README.md
    tools/s09_puzzle/CODEX-CLOUD-SETUP.md
    tools/s09_puzzle/render_review.sh
    engine/p3d/{__init__,api,brand,brand_hearts,brand_symbols,brand_world,words}.py
    assets/p3d/brand/{land_2048.png,README.md}
    assets/p3d/song09/{2_no_clouds_4k.jpg,fair_clouds_4k.jpg,elev_bump_4k.jpg,README.md}
)
mapfile -d '' shaders < <(git ls-files -z -- \
    'tools/s09_puzzle/*.py' 'tools/s09_puzzle/*.frag' 'tools/s09_puzzle/*.vert' 'tools/s09_puzzle/*.glsl')
source_files+=("${shaders[@]}")
for path in "${source_files[@]}"; do
    install -D -m 644 -- "$path" "$kit/$path"
done
chmod +x "$kit/tools/s09_puzzle/render_review.sh"
install -m 755 tools/s09_puzzle/cloud_kit/setup.sh "$kit/setup.sh"
install -m 644 tools/s09_puzzle/cloud_kit/requirements.txt "$kit/requirements.txt"
install -m 644 tools/s09_puzzle/CODEX-CLOUD-SETUP.md "$kit/README.md"

fonts=(
    cormorant-garamond-latin-700-normal
    cormorant-garamond-latin-700-italic
    jost-latin-500-normal
    jost-latin-600-normal
    outfit-latin-700-normal
)
for name in "${fonts[@]}"; do
    if [[ ! -f "fonts/$name.ttf" ]]; then
        echo "Missing fonts/$name.ttf. Prepare the locked fonts with scripts/bootstrap.py --p3d-only --reference-fonts." >&2
        exit 1
    fi
    install -D -m 644 -- "fonts/$name.ttf" "$kit/fonts/$name.ttf"
done
for family in cormorant-garamond jost outfit; do
    install -D -m 644 -- "node_modules/@fontsource/$family/LICENSE" "$kit/fonts/licenses/$family.txt"
done

mkdir -p "$(dirname "$output")"
partial="$(mktemp "$(dirname "$output")/.concert-kit.XXXXXX")"
trap 'rm -rf "$work"; rm -f "$partial"' EXIT
tar --sort=name --mtime='UTC 1970-01-01' --owner=0 --group=0 --numeric-owner \
    -C "$work" -cf - codex-cloud-concert-render | gzip -n >"$partial"
mv -- "$partial" "$output"
printf '%s\n' "$output"
