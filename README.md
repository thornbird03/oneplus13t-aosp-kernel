# 一加 13T 类原生 GKI 内核（uwuAOSP），**ColorOS 禁用！！！**

📱 **OnePlus 13T（paganic / SM8750）CustomRom-KernelBuild（AOSP Clang 编译）**

| 项目 | 内容 |
|---|---|
| **Kernel Version** | `6.6.144-4k-g01ee97578159`（与原厂 `uname -r` 后缀一致，无 `-dirty`） |
| **构建时间** | 2026-12-21 19:47（standard） / 19:52（docker-full） |
| **源码基线** | `LineageOS/android_kernel_oneplus_sm8750` @ `01ee97578159bc9cb2a60f559d20510ce33add6a` |
| **配置基线** | 原厂 `uwu_stock.config`（standard 差异 39 行，docker-full 差异 87 行） |
| **工具链** | AOSP Clang r596125（clang / LLD 22.0.2，与原厂 `CONFIG_CC_VERSION_TEXT` 一致） |
| **KSU 分校** | SukiSU-Nova `builtin-new` @ `5a3ec4145059ed2c4f22c70a16a28a616e104c33` |
| **SuSFS** | true（susfs4ksu `gki-android15-6.6` v2.4.0 @ `5391c3b9`，inline hooks 模式） |
| **KPM** | true（`CONFIG_KPM=y`，仅内核侧桥接入口，未注入 kpimg） |
| **ADIOS IO** | true（ADIOS 3.2.0，设为默认 MQ I/O 调度器） |
| **BBR** | true（默认 BBR，配合 `NET_SCH_FQ`） |
| **Baseband Guard** | true（`CONFIG_BBG=y`；`BBG_BLOCK_BOOT` / `BBG_BLOCK_RECOVERY` 关闭） |
| **Unicode 修复** | true（`ac20736861f3c`，去除 `mkutf8data.c` 的 `ignore_init`） |
| **Droidspaces / Docker** | standard：false / docker-full：true |

---

## 📥 下载（GitHub Releases）

Release 页面：**[v6.6.144-4k-g01ee97578159](https://github.com/thornbird03/oneplus13t-aosp-kernel/releases/tag/v6.6.144-4k-g01ee97578159)**

| 文件 | 说明 |
|---|---|
| `boot-standard-6.6.144-4k-g01ee97578159.img` | standard 版 boot 镜像（仅内核替换，含原厂 ramdisk/header） |
| `boot-dockerfull-6.6.144-4k-g01ee97578159.img` | docker-full 版 boot 镜像 |
| `Image-standard-6.6.144-4k-g01ee97578159` | standard 版裸内核 `Image` |
| `Image-dockerfull-6.6.144-4k-g01ee97578159` | docker-full 版裸内核 `Image` |
| `AnyKernel3-standard-6.6.144-4k-g01ee97578159.zip` | standard 版 AnyKernel3 刷机包 |
| `AnyKernel3-dockerfull-6.6.144-4k-g01ee97578159.zip` | docker-full 版 AnyKernel3 刷机包 |
| `vmlinux.symvers-standard-6.6.144-4k-g01ee97578159` | standard 版 Module.symvers |
| `vmlinux.symvers-dockerfull-6.6.144-4k-g01ee97578159` | docker-full 版 Module.symvers |

校验值见 [`docs/checksums.txt`](docs/checksums.txt)。

---

## 📦 两个构建版本

| 版本 | 说明 |
|---|---|
| **standard** | 无 Docker/容器全套改动；保留原厂虚拟化（`KVM=y`、`GUNYAH=y`） |
| **docker-full** | 在 standard 基础上恢复 SYSVIPC kABI（`task_struct` 槽位 6/7/8）并启用 Docker 全套配置 |

**standard 相对原厂追加的配置**：
- `CONFIG_USER_NS=y`
- `CONFIG_DEFAULT_BBR=y`、`CONFIG_DEFAULT_TCP_CONG="bbr"`
- `CONFIG_MQ_IOSCHED_ADIOS=y`、`CONFIG_MQ_IOSCHED_DEFAULT_ADIOS=y`
- `CONFIG_BBG=y`，`CONFIG_LSM` 追加 `baseband_guard`
- `CONFIG_KSU=y`、`CONFIG_KSU_SUSFS=y` 及 SUSFS 子项、`CONFIG_KPM=y`
- 其余（`NET_NS`、`OVERLAY_FS`、`BRIDGE`、`VETH`、`IP_NF_NAT`、`WIREGUARD`、`ZRAM_WRITEBACK` 等）保持原厂

**docker-full 额外开启**：`SYSVIPC`、`POSIX_MQUEUE`、`PID_NS`、`IPC_NS`、`DEVTMPFS`、`MACVLAN`、`IP_SET`、`IP_SET_HASH_IP`、`IP_SET_HASH_NET`、`NETFILTER_XT_MATCH_ADDRTYPE`、`NETFILTER_XT_SET`、`IP6_NF_NAT`、`IP6_NF_TARGET_MASQUERADE`、`TMPFS_POSIX_ACL`、`TMPFS_XATTR`。

**保持原厂的底座**：4K 页、`LTO_NONE`、`CFI_CLANG`、`MODVERSIONS`、`KVM=y`、`GUNYAH=y`、`DEBUG_KERNEL=y`、`KALLSYMS_ALL=y`；`TRIM_UNUSED_KSYMS` / `CFS_BANDWIDTH` / `CGROUP_PIDS` 保持 not set。

**安全修复核对**：`posix-cpu-timers` UAF（`12a891c773ae`）与 `CVE-2026-43499`（rtmutex）在 6.6.144 基线源码中已存在，未重复合入。

**KMI / CRC 门禁**：两版均 PASS。`vendor_dlkm` 498 个 + `system_dlkm` 95 个模块，4698 个唯一导入符号，**0 缺失、0 CRC 不匹配**。报告见 [`configs/standard.crc_report.txt`](configs/standard.crc_report.txt) 与 [`configs/dockerfull.crc_report.txt`](configs/dockerfull.crc_report.txt)。

---

## 🔧 刷入方法

> ⚠️ **严禁在 ColorOS 上使用。** 本项目仅在 **uwuAOSP** 上按目标环境构建与校验，未做真机刷入验证。刷机前请备份 `boot` 等分区，风险自负。

### 方式一：AnyKernel3 刷机包（推荐）
在支持 AnyKernel3 的 recovery / 内核管理器中刷入对应版本的 zip。脚本已固定：
- `BLOCK=boot;`（只替换 `boot` 分区，**不会**误写 `init_boot`）
- 设备检查 `device.name1=paganic`
- 仅替换内核，不修改 ramdisk

### 方式二：boot 镜像
```bash
fastboot flash boot boot-standard-6.6.144-4k-g01ee97578159.img
# 或 docker-full 版
fastboot flash boot boot-dockerfull-6.6.144-4k-g01ee97578159.img
```
`boot_custom.img` 仅替换原版 `boot.img` 的 kernel，未重新生成 AVB 签名，需解锁 bootloader / 关闭 AVB 校验后刷入。

---

## 🛠️ 从源码构建

```bash
git clone https://github.com/thornbird03/oneplus13t-aosp-kernel.git
cd oneplus13t-aosp-kernel
# 准备 AOSP Clang r596125 到 toolchains/clang-r596125（或设置 CLANG_DIR）
scripts/build.sh standard      # 或 dockerfull
```
详细步骤、补丁与验证命令见 [`docs/BUILD.md`](docs/BUILD.md)。
补丁位于 `patches/standard.patch`（相对 `01ee97578` 的全部改动）和 `patches/dockerfull-kabi.patch`（`task_struct` kABI，仅 docker-full 需要）。

---

## 📱 测试设备与系统
- **设备**：一加 13T（paganic / SM8750）
- **测试系统**：**uwuAOSP**（`boot.img` OS 17.0.0 / 安全补丁 2026-10）
- **其他 SM8750 型号 / ROM**：请自行测试，刷机前务必备份 `boot` 分区及其他相关分区，风险自负。

---

## 📜 致谢与许可
- Kernel 源码：[LineageOS/android_kernel_oneplus_sm8750](https://github.com/LineageOS/android_kernel_oneplus_sm8750)（GPL-2.0）
- Root：[SukiSU-Nova](https://github.com/SukiSU-Nova/SukiSU-Nova)（`builtin-new`）
- 隐藏：[susfs4ksu](https://gitlab.com/simonpunk/susfs4ksu)（`gki-android15-6.6` v2.4.0）
- I/O 调度器：[firelzrd/adios](https://github.com/firelzrd/adios)（ADIOS 3.2.0，6.6 适配补丁来自 brokestar233）
- 安全：[Baseband-guard](https://github.com/vc-teahouse/Baseband-guard)
- 打包：[AnyKernel3](https://github.com/osm0sis/AnyKernel3)（osm0sis）
- 工具链：AOSP Clang r596125
- 完整版本与提交见 [`docs/CREDITS.md`](docs/CREDITS.md)

本项目源码与补丁按 GPL-2.0 发布，见 [`LICENSE`](LICENSE)；打包脚本中的 AnyKernel3 部分遵循其原始 BSD 风格许可（见 `docs/CREDITS.md`）。
