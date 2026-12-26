#!/usr/bin/env bash
# Build an AnyKernel3 zip (kernel-only, boot partition) for OnePlus 13T (paganic).
# Usage: make_anykernel3.sh <Image> <variant-label> <output.zip> [AnyKernel3-template-dir]
#
# The template directory should be a checkout of https://github.com/osm0sis/AnyKernel3
# containing META-INF/, tools/ak3-core.sh, tools/busybox and tools/magiskboot.
set -euo pipefail

if [ $# -lt 3 ]; then
    echo "usage: $0 <Image> <variant-label> <output.zip> [AnyKernel3-template-dir]" >&2
    exit 1
fi

IMAGE="$1"
LABEL="$2"
OUTZIP="$3"
TEMPLATE="${4:-${AK3_TEMPLATE:-}}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="6.6.144-4k-g01ee97578159"

if [ ! -f "$IMAGE" ]; then
    echo "Image not found: $IMAGE" >&2
    exit 1
fi
if [ -z "$TEMPLATE" ] || [ ! -d "$TEMPLATE" ]; then
    echo "AnyKernel3 template dir not found (pass it as 4th arg or AK3_TEMPLATE)." >&2
    echo "  git clone --depth 1 https://github.com/osm0sis/AnyKernel3.git AnyKernel3" >&2
    exit 1
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cp -a "$TEMPLATE/META-INF" "$WORK/"
mkdir -p "$WORK/tools"
cp -a "$TEMPLATE/tools/ak3-core.sh" "$TEMPLATE/tools/busybox" "$TEMPLATE/tools/magiskboot" "$WORK/tools/"
chmod +x "$WORK/tools/busybox" "$WORK/tools/magiskboot" \
         "$WORK/META-INF/com/google/android/update-binary"

KERNEL_STRING="OnePlus 13T uwuAOSP Kernel ${VERSION} (${LABEL}, SukiSU-Nova + SUSFS + KPM)"
sed "s|__KERNEL_STRING__|${KERNEL_STRING}|g" \
    "$ROOT/scripts/anykernel3/anykernel.sh" > "$WORK/anykernel.sh"

cp "$IMAGE" "$WORK/Image"

# Sanity checks before packing
grep -q '^BLOCK=boot;' "$WORK/anykernel.sh" || { echo "BLOCK=boot; missing" >&2; exit 1; }
if grep -qE '^[[:space:]]*BLOCK=init_boot' "$WORK/anykernel.sh"; then
    echo "refusing: init_boot target found" >&2
    exit 1
fi
sh -n "$WORK/anykernel.sh"
sh -n "$WORK/tools/ak3-core.sh"

OUTDIR="$(dirname "$OUTZIP")"
mkdir -p "$OUTDIR"
OUTZIP="$(cd "$OUTDIR" && pwd)/$(basename "$OUTZIP")"
rm -f "$OUTZIP"
( cd "$WORK" && zip -q -r -9 "$OUTZIP" . )
echo "built: $OUTZIP ($(stat -c%s "$OUTZIP") bytes)"
