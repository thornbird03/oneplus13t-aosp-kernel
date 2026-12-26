### AnyKernel3 Ramdisk Mod Script
## OnePlus 13T (paganic / SM8750) - uwuAOSP kernel
## Based on osm0sis AnyKernel3

### AnyKernel setup
# global properties
properties() { '
kernel.string=__KERNEL_STRING__
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
device.name1=paganic
device.name2=
device.name3=
device.name4=
device.name5=
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; } # end properties

# boot shell variables
# On this device boot.img has no ramdisk (ramdisk_size=0). Only the kernel is
# replaced; no ramdisk unpack/repack is performed.
export NO_MAGISK_CHECK=1;
# Explicitly target the boot partition. Never auto-match init_boot.
BLOCK=boot;
IS_SLOT_DEVICE=1;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

# import functions/variables and setup patching - see for reference (DO NOT REMOVE)
. tools/ak3-core.sh;

# boot install (kernel only)
split_boot;
flash_boot;
## end boot install
