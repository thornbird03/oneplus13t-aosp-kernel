#!/usr/bin/env bash
# Build OnePlus 13T (paganic / SM8750) 6.6.144 kernel image.
# Usage: scripts/build.sh [standard|dockerfull]
# Environment:
#   KDIR       kernel source dir (default: <repo>/kernel_src)
#   CLANG_DIR  AOSP Clang r596125 root (default: <repo>/toolchains/clang-r596125)
#   JOBS       parallel jobs (default: nproc)
#   SKIP_PREPARE=1 skip fetch/patch/config copy (build an already prepared tree)
set -euo pipefail

VARIANT="${1:-standard}"
case "$VARIANT" in
    standard|dockerfull) ;;
    *) echo "usage: $0 [standard|dockerfull]" >&2; exit 1 ;;
esac

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KDIR="${KDIR:-$ROOT/kernel_src}"
CLANG_DIR="${CLANG_DIR:-$ROOT/toolchains/clang-r596125}"
JOBS="${JOBS:-$(nproc)}"

KERNEL_REPO="https://github.com/LineageOS/android_kernel_oneplus_sm8750.git"
KERNEL_COMMIT="01ee97578159bc9cb2a60f559d20510ce33add6a"
SUKISU_REPO="https://github.com/SukiSU-Nova/SukiSU-Nova.git"
SUKISU_COMMIT="5a3ec4145059ed2c4f22c70a16a28a616e104c33"

if [ ! -x "$CLANG_DIR/bin/clang" ]; then
    echo "AOSP Clang r596125 not found at $CLANG_DIR (set CLANG_DIR)" >&2
    exit 1
fi

if [ "${SKIP_PREPARE:-0}" != "1" ]; then
    if [ ! -d "$KDIR/.git" ]; then
        mkdir -p "$KDIR"
        git -C "$KDIR" init -q
        git -C "$KDIR" remote add origin "$KERNEL_REPO" 2>/dev/null || true
        git -C "$KDIR" fetch --depth 1 origin "$KERNEL_COMMIT"
        git -C "$KDIR" checkout -q FETCH_HEAD
    fi

    # drivers/kernelsu in standard.patch is a symlink to
    # ../../SukiSU-Nova-builtin-new/kernel relative to <KDIR>/drivers.
    SUKISU_DIR="$(dirname "$KDIR")/SukiSU-Nova-builtin-new"
    if [ ! -d "$SUKISU_DIR/.git" ]; then
        git clone -q --no-checkout "$SUKISU_REPO" "$SUKISU_DIR"
    fi
    git -C "$SUKISU_DIR" fetch -q --depth 1 origin "$SUKISU_COMMIT"
    git -C "$SUKISU_DIR" checkout -q FETCH_HEAD

    if ! git -C "$KDIR" apply --check "$ROOT/patches/standard.patch" 2>/dev/null; then
        echo "standard.patch does not apply (tree must be at $KERNEL_COMMIT, clean)" >&2
        exit 1
    fi
    git -C "$KDIR" apply "$ROOT/patches/standard.patch"
    if [ "$VARIANT" = "dockerfull" ]; then
        git -C "$KDIR" apply "$ROOT/patches/dockerfull-kabi.patch"
    fi
    cp "$ROOT/configs/$VARIANT.config" "$KDIR/.config"
fi

export ARCH=arm64
export LLVM=1
export PATH="$CLANG_DIR/bin:$PATH"

make -C "$KDIR" olddefconfig
make -C "$KDIR" -j"$JOBS" Image

OUT="$ROOT/out-$VARIANT"
mkdir -p "$OUT"
cp "$KDIR/arch/arm64/boot/Image" "$OUT/Image"
cp "$KDIR/vmlinux.symvers" "$OUT/vmlinux.symvers"
cp "$KDIR/.config" "$OUT/.config"
cp "$KDIR/System.map" "$OUT/System.map"

echo "built variant: $VARIANT"
echo "kernelrelease: $(cat "$KDIR/include/config/kernel.release")"
sha256sum "$OUT/Image"
