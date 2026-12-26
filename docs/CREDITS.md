# 致谢、来源与许可

本项目为 OnePlus 13T（paganic / SM8750）构建的 6.6.144 GKI 内核，基于以下上游项目与提交：

| 组件 | 来源 | 版本 / commit | 许可 |
|---|---|---|---|
| Kernel 源码 | [LineageOS/android_kernel_oneplus_sm8750](https://github.com/LineageOS/android_kernel_oneplus_sm8750) | `01ee97578159bc9cb2a60f559d20510ce33add6a` | GPL-2.0 |
| SukiSU-Nova | [SukiSU-Nova/SukiSU-Nova](https://github.com/SukiSU-Nova/SukiSU-Nova) | `builtin-new` @ `5a3ec4145059ed2c4f22c70a16a28a616e104c33` | GPL-2.0 / GPL-3.0 |
| SUSFS | [simonpunk/susfs4ksu](https://gitlab.com/simonpunk/susfs4ksu) | `gki-android15-6.6` @ `5391c3b97e52e2b3554893cec6ee57f9f921dd61` (v2.4.0) | GPL-2.0 |
| ADIOS | [firelzrd/adios](https://github.com/firelzrd/adios) | 6.6 适配补丁来自 `brokestar233/android_kernel_common_oneplus_sm8750` @ `21a2f5acd267b59caf06620a38df69aef9b6483e`（ADIOS 3.2.0） | GPL-2.0 |
| Baseband-Guard | [vc-teahouse/Baseband-guard](https://github.com/vc-teahouse/Baseband-guard) | `48d9fdea643bcb41d204541400e9d8656b97a54f` | GPL-2.0 |
| Unicode 修复 | Linux stable 6.6.y | `ac20736861f3c9c8e0a78273a4c57e9bcb0d8cc6` (upstream `5c26d2f1d3f5`) | GPL-2.0 |
| SYSVIPC kABI（docker-full） | [ravindu644/Droidspaces-OSS](https://github.com/ravindu644/Droidspaces-OSS) | `0595f961392fe755ef0da6dacc592064d41cc3a7`，`001.GKI-below-6.12-fix_sysvipc_kabi_6_7_8.patch` | GPL-2.0 |
| magiskboot | [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) | `abfc69364d5b8b9ea39c4cd2f0b3e13c534bc3d6` | GPL-3.0 |
| AnyKernel3 | [osm0sis/AnyKernel3](https://github.com/osm0sis/AnyKernel3) | master | BSD 风格许可（见其 LICENSE） |
| 工具链 | AOSP prebuilts Clang | r596125（clang / LLD 22.0.2，build 15071444） | Apache-2.0 with LLVM exception 等 |
| 原厂配置/镜像 | OnePlus 13T uwuAOSP `uwu_stock.config`、`boot.img` | — | 仅用于参考与打包，不再分发原厂镜像 |

## 说明

- 本项目仅发布补丁、配置、构建脚本与编译产物（`Image`、`boot_custom.img`、AnyKernel3 刷机包）；不包含原厂固件、`vendor_dlkm` 模块或私有供应商文件。
- AnyKernel3 刷机包内包含 osm0sis 的 `update-binary`、`ak3-core.sh`、`busybox`、`magiskboot` 以及修改后的 `anykernel.sh`，遵循 AnyKernel3 原始许可（见其仓库 LICENSE）。
- Kernel 及其补丁遵循 GPL-2.0（见根目录 `LICENSE`）；其余脚本与文档按 GPL-2.0 发布。
- `KVM=y`、`GUNYAH=y` 等虚拟化配置保持原厂；docker-full 版本中的 SYSVIPC kABI 补丁使用 `task_struct` 的 `android_kabi_reserved` 槽位 6/7/8。
- 未使用 `patch_linux` / `kptools` 注入 kpimg；KPM 仅保留内核侧桥接入口。
