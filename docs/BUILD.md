# 构建说明

目标：OnePlus 13T（paganic / SM8750）uwuAOSP 6.6.144 GKI 内核，产出 `Image`、`vmlinux.symvers`、`boot_custom.img` 与 AnyKernel3 刷机包。

## 基线

- Kernel：`LineageOS/android_kernel_oneplus_sm8750` @ `01ee97578159bc9cb2a60f559d20510ce33add6a`（lineage-24.0 分支历史）
- Config 基线：原厂 `uwu_stock.config`（见 `configs/uwu_stock.config`）
- 工具链：AOSP Clang r596125（build 15071444，clang / LLD 22.0.2）
  - 可从 AOSP prebuilts 获取 `clang-r596125`（`android17-release` 分支）
  - 与原厂 `CONFIG_CC_VERSION_TEXT` 一致
- 构建命令：`make ARCH=arm64 LLVM=1 Image`

## 组件版本

| 组件 | 版本 / commit |
|---|---|
| SukiSU-Nova (`builtin-new`) | `5a3ec4145059ed2c4f22c70a16a28a616e104c33` |
| susfs4ksu (`gki-android15-6.6`) | `5391c3b97e52e2b3554893cec6ee57f9f921dd61` (SUSFS_VERSION v2.4.0) |
| ADIOS 6.6 适配补丁 | `brokestar233/android_kernel_common_oneplus_sm8750` commit `21a2f5acd267b59caf06620a38df69aef9b6483e`（源自 firelzrd/adios，ADIOS 3.2.0） |
| Baseband-Guard | `vc-teahouse/Baseband-guard` @ `48d9fdea643bcb41d204541400e9d8656b97a54f` |
| Unicode 修复 | 6.6.y `ac20736861f3c9c8e0a78273a4c57e9bcb0d8cc6`（upstream `5c26d2f1d3f5`） |
| Droidspaces SYSVIPC kABI（docker-full） | `ravindu644/Droidspaces-OSS` @ `0595f961392fe755ef0da6dacc592064d41cc3a7`，`001.GKI-below-6.12-fix_sysvipc_kabi_6_7_8.patch` |
| 配套源码树 | `LineageOS/android_kernel_oneplus_sm8750-modules`、`android_kernel_oneplus_sm8750-devicetrees`（lineage-24.0，用于源码树内符号链接） |
| magiskboot | Magisk @ `abfc69364d5b8b9ea39c4cd2f0b3e13c534bc3d6` |
| AnyKernel3 | osm0sis/AnyKernel3（master） |

## 补丁说明

- `patches/standard.patch`：相对 `01ee97578159` 的全部改动，包括：
  - SUSFS v2.4.0 内核补丁及 `fs/susfs.c`、`include/linux/susfs.h`、`susfs_def.h`
  - SukiSU-Nova `builtin-new` 集成（`drivers/Kconfig`、`drivers/Makefile`、`drivers/kernelsu` 符号链接）
  - ADIOS 3.2.0（`block/adios.c`、`block/Kconfig.iosched`、`block/Makefile`、`block/elevator.c` 默认调度器）
  - Baseband-Guard LSM（`security/baseband-guard/`、`security/Kconfig`、`security/Makefile`、`CONFIG_LSM` 默认值）
  - Unicode 修复（`fs/unicode/mkutf8data.c`、`utf8data.c_shipped`）
  - `scripts/setlocalversion` 固定本地版本后缀为 `-g01ee97578159`
- `patches/dockerfull-kabi.patch`：仅修改 `include/linux/sched.h`，把 `sysvsem`/`sysvshm` 放入 `task_struct` 的 `android_kabi_reserved` 槽位 6/7/8，保持结构体偏移。
- `drivers/kernelsu` 是符号链接，指向 `../../SukiSU-Nova-builtin-new/kernel`；`scripts/build.sh` 会自动在 `<KDIR>/../SukiSU-Nova-builtin-new` 检出对应 SukiSU-Nova。
- 未使用 `patch_linux` / `kptools` 向 `Image` 注入 kpimg；KPM 仅编译内核侧桥接入口。

## 一键构建

```bash
# 依赖：git、make、Clang r596125、bison、flex、libssl-dev、libelf-dev、pahole 等
export CLANG_DIR=/path/to/clang-r596125
export JOBS=$(nproc)
scripts/build.sh standard      # 生成 out-standard/
scripts/build.sh dockerfull    # 生成 out-dockerfull/
```

脚本会：拉取内核源码到 `kernel_src/` → 检出 SukiSU-Nova `builtin-new` → 应用补丁 → 复制最终 `.config` → `olddefconfig` → 编译 `Image`。

## 配置与断言

- `configs/standard.config` / `configs/dockerfull.config`：最终内核配置
- `configs/*.config.diff`：相对 `uwu_stock.config` 的差异
- `configs/*.config_assertions.txt`：关键开关断言（两版均 PASS）
- 断言脚本：`scripts/assert_config.py <standard|dockerfull> <config> "<kernelrelease>"`

## CRC / KMI 门禁

需要从原厂镜像提取模块作为基准：

```bash
fsck.erofs --extract=vendor_dlkm /path/to/vendor_dlkm.img
fsck.erofs --extract=system_dlkm /path/to/system_dlkm.img
python3 scripts/verify_crc.py \
  --symvers out-standard/vmlinux.symvers \
  --vendor-dir vendor_dlkm --extra-dir system_dlkm --extra-export-only \
  --report out-standard/crc_report.txt
```

标准：`vendor_dlkm` 498 个 + `system_dlkm` 95 个模块的全部 4698 个唯一导入符号，对照 `vmlinux.symvers` 结果应为 0 缺失、0 CRC 不匹配。两版报告保存在 `configs/standard.crc_report.txt` 与 `configs/dockerfull.crc_report.txt`。

> 403 个 exporter CRC 冲突来自原厂 `qca_cld3_kiwi_v2.ko` 与 `qca_cld3_wcn7750.ko` 两套互为替代的 WLAN 驱动，属原厂既有，不计入门禁。

## 打包 boot.img

```bash
scripts/package_boot.sh out-standard/Image /path/to/stock/boot.img out-standard/boot_custom.img /path/to/magiskboot
```

脚本只替换 `boot.img` 中的 kernel（`ramdisk_size=0`，header v4），并校验解包后 kernel 字节与新 `Image` 一致。

## 打包 AnyKernel3

```bash
git clone --depth 1 https://github.com/osm0sis/AnyKernel3.git AnyKernel3
scripts/make_anykernel3.sh out-standard/Image standard out/AnyKernel3-standard.zip AnyKernel3
```

AnyKernel3 脚本固定 `BLOCK=boot;`，设备检查为 `paganic`，通过 `split_boot` + `flash_boot` 仅替换内核（不处理无 ramdisk 的 boot）。`NO_MAGISK_CHECK=1` 避免在无 ramdisk 时误触发 Magisk 检测逻辑。

## 验证结果

- 版本字符串：`6.6.144-4k-g01ee97578159`
- standard：`Image` sha256 `c7baeeec2d42820fb13eedc74c7236d24d200a6ed95f240e88927a7cc5925c9c`；`boot_custom.img` sha256 `5b8562305e9c253c56166d517a00f287c17fac8819a778d94cdbe58c539ae0cb`
- docker-full：`Image` sha256 `650129288dc58fdeade973a02f8320579f70295ad10b13a99ac36670ad663838`；`boot_custom.img` sha256 `f92ec86399163ff21a8be2466820ec4296e46b0f1ffe90494958f0f995a71ef6`

> 未在真机刷入验证；boot 镜像未重新生成 AVB 签名。
