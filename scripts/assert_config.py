#!/usr/bin/env python3
import re, sys

variant = sys.argv[1] if len(sys.argv) > 1 else 'standard'
cfg_path = sys.argv[2] if len(sys.argv) > 2 else '.config'
release = sys.argv[3] if len(sys.argv) > 3 else ''

cfg = {}
for line in open(cfg_path):
    line = line.rstrip('\n')
    m = re.match(r'^(CONFIG_[A-Za-z0-9_]+)=(.*)$', line)
    if m:
        cfg[m.group(1)] = m.group(2); continue
    m = re.match(r'^# (CONFIG_[A-Za-z0-9_]+) is not set$', line)
    if m:
        cfg[m.group(1)] = 'n'

def get(k): return cfg.get(k, '<absent>')
rows = []
def expect(k, val, cat):
    actual = get(k)
    ok = (actual == val)
    # A symbol that is absent from .config has unmet dependencies / is off;
    # for "not set" expectations an absent symbol is equivalent to off.
    if val == 'n' and actual == '<absent>':
        actual = 'n(absent)'
        ok = True
    rows.append((cat, k, val, actual, ok))

base = [
 ('CONFIG_ARM64_4K_PAGES','y'), ('CONFIG_ARM64_16K_PAGES','n'), ('CONFIG_ARM64_64K_PAGES','n'),
 ('CONFIG_LTO_NONE','y'), ('CONFIG_LTO_CLANG_THIN','n'), ('CONFIG_LTO_CLANG_FULL','n'),
 ('CONFIG_CFI_CLANG','y'), ('CONFIG_MODVERSIONS','y'), ('CONFIG_DEBUG_KERNEL','y'),
 ('CONFIG_KVM','y'), ('CONFIG_GUNYAH','y'), ('CONFIG_GUNYAH_PLATFORM_HOOKS','y'),
 ('CONFIG_GUNYAH_IRQFD','y'), ('CONFIG_GUNYAH_IOEVENTFD','y'), ('CONFIG_GUNYAH_DRIVERS','y'),
 ('CONFIG_CFS_BANDWIDTH','n'), ('CONFIG_CGROUP_PIDS','n'), ('CONFIG_TRIM_UNUSED_KSYMS','n'),
 ('CONFIG_CLANG_VERSION','220002'),
]
stock_net = [
 ('CONFIG_NET_NS','y'), ('CONFIG_OVERLAY_FS','y'), ('CONFIG_BRIDGE','y'), ('CONFIG_VETH','y'),
 ('CONFIG_IP_NF_NAT','y'), ('CONFIG_IP_NF_TARGET_MASQUERADE','y'), ('CONFIG_WIREGUARD','y'),
 ('CONFIG_TCP_CONG_BBR','y'), ('CONFIG_NET_SCH_FQ','y'), ('CONFIG_UNICODE','y'),
]
common_opt = [
 ('CONFIG_USER_NS','y'), ('CONFIG_DEFAULT_BBR','y'), ('CONFIG_DEFAULT_TCP_CONG','"bbr"'),
 ('CONFIG_MQ_IOSCHED_ADIOS','y'), ('CONFIG_MQ_IOSCHED_DEFAULT_ADIOS','y'),
 ('CONFIG_BBG','y'), ('CONFIG_BBG_BLOCK_BOOT','n'), ('CONFIG_BBG_BLOCK_RECOVERY','n'),
 ('CONFIG_LSM','"landlock,lockdown,yama,loadpin,safesetid,selinux,smack,tomoyo,apparmor,bpf,baseband_guard"'),
]
ksu = [
 ('CONFIG_KSU','y'), ('CONFIG_KSU_SUSFS','y'), ('CONFIG_KSU_SUSFS_INLINE_HOOK','y'),
 ('CONFIG_KSU_SUSFS_SUS_PATH','y'), ('CONFIG_KSU_SUSFS_SUS_MOUNT','y'), ('CONFIG_KSU_SUSFS_SUS_KSTAT','y'),
 ('CONFIG_KSU_SUSFS_SPOOF_UNAME','y'), ('CONFIG_KSU_SUSFS_ENABLE_LOG','y'),
 ('CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS','y'), ('CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG','y'),
 ('CONFIG_KSU_SUSFS_OPEN_REDIRECT','y'), ('CONFIG_KSU_SUSFS_SUS_MAP','y'),
 ('CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER','y'), ('CONFIG_KPM','y'),
 ('CONFIG_KALLSYMS','y'), ('CONFIG_KALLSYMS_ALL','y'),
]
docker = [
 ('CONFIG_SYSVIPC','y'), ('CONFIG_POSIX_MQUEUE','y'), ('CONFIG_PID_NS','y'), ('CONFIG_IPC_NS','y'),
 ('CONFIG_DEVTMPFS','y'), ('CONFIG_MACVLAN','y'), ('CONFIG_IP_SET','y'), ('CONFIG_IP_SET_HASH_IP','y'),
 ('CONFIG_IP_SET_HASH_NET','y'), ('CONFIG_NETFILTER_XT_MATCH_ADDRTYPE','y'), ('CONFIG_NETFILTER_XT_SET','y'),
 ('CONFIG_IP6_NF_NAT','y'), ('CONFIG_IP6_NF_TARGET_MASQUERADE','y'),
 ('CONFIG_TMPFS_POSIX_ACL','y'), ('CONFIG_TMPFS_XATTR','y'),
]
docker_absent = [k for k,_ in docker]
docker_absent += ['CONFIG_IPC_NS']  # ensure covered by previous list
# For standard, these must remain stock 'n'
if variant == 'standard':
    for k,_ in docker:
        expect(k, 'n', 'docker-reverted')
else:
    for k,v in docker:
        expect(k, v, 'docker-full')

for k,v in base: expect(k,v,'base')
for k,v in stock_net: expect(k,v,'stock-kept')
for k,v in common_opt: expect(k,v,'optimizations')
for k,v in ksu: expect(k,v,'ksu-susfs-kpm')

print(f'=== .config assertions [{variant}] ===')
print(f'config: {cfg_path}')
if release:
    print(f'kernelrelease: {release}')
fails = 0
for cat in ['base','stock-kept','optimizations','ksu-susfs-kpm','docker-reverted'] + (['docker-full'] if variant != 'standard' else []):
    print(f'\n[{cat}]')
    for c,k,v,a,ok in rows:
        if c != cat: continue
        if not ok: fails += 1
        print(f'  {"PASS" if ok else "FAIL"}  {k} expected={v} actual={a}')
print(f'\nRESULT: {"PASS" if fails == 0 else "FAIL"} ({fails} failures)')
sys.exit(0 if fails == 0 else 1)
