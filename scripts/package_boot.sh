#!/usr/bin/env bash
# Replace only the kernel inside the stock boot.img.
# Usage: package_boot.sh <Image> <stock-boot.img> <output-boot.img> [magiskboot]
set -euo pipefail

if [ $# -lt 3 ]; then
    echo "usage: $0 <Image> <stock-boot.img> <output-boot.img> [magiskboot]" >&2
    exit 1
fi

IMAGE="$1"
STOCK="$2"
OUT="$3"
MB="${4:-${MAGISKBOOT:-magiskboot}}"

if [ ! -f "$IMAGE" ] || [ ! -f "$STOCK" ]; then
    echo "input file missing" >&2
    exit 1
fi
if ! command -v "$MB" >/dev/null 2>&1 && [ ! -x "$MB" ]; then
    echo "magiskboot not found: $MB" >&2
    exit 1
fi

WD="$(mktemp -d)"
trap 'rm -rf "$WD"' EXIT
cd "$WD"
cp "$STOCK" stock_boot.img
"$MB" unpack stock_boot.img
cp "$IMAGE" kernel
"$MB" repack stock_boot.img boot_custom.img
cp boot_custom.img "$OUT"
echo "packed: $OUT"
sha256sum "$IMAGE" "$OUT"
python3 - "$OUT" "$IMAGE" <<'PY'
import sys, struct
img = open(sys.argv[1], 'rb').read()
newk = open(sys.argv[2], 'rb').read()
ks = struct.unpack_from('<I', img, 8)[0]
rs = struct.unpack_from('<I', img, 12)[0]
hv = struct.unpack_from('<I', img, 40)[0]
assert img[:8] == b'ANDROID!', 'bad magic'
assert ks == len(newk), f'kernel_size {ks} != {len(newk)}'
assert img[4096:4096 + ks] == newk, 'kernel bytes mismatch'
print(f'verify OK: header_v={hv} kernel_size={ks} ramdisk_size={rs} image_size={len(img)}')
PY
