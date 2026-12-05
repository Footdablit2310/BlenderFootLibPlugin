#!/usr/bin/env bash
set -euo pipefail

# Build the FootLib Blender extension using the Flatpak Blender installation.
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BLENDER_APP_ID="${BLENDER_APP_ID:-org.blender.Blender}"
OUTPUT_DIR="$ROOT_DIR/builds"

mkdir -p "$OUTPUT_DIR"

echo "Validating extension manifest..."
flatpak run --command=blender "$BLENDER_APP_ID" \
  --command extension validate \
  "$ROOT_DIR"

echo
echo "Building extension..."
flatpak run --command=blender "$BLENDER_APP_ID" \
  --command extension build \
  --source-dir "$ROOT_DIR" \
  --output-dir "$OUTPUT_DIR"

echo
echo "Build complete. ZIP files are in:"
echo "  $OUTPUT_DIR"
