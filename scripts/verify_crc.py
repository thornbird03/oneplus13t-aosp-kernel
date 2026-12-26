#!/usr/bin/env python3
"""Compare vendor_dlkm/*.ko __versions CRCs against a newly built vmlinux.symvers.

Usage:
  verify_crc.py --symvers vmlinux.symvers --vendor-dir extracted/vendor_dlkm \
                [--extra-dir extracted/system_dlkm] --report report.txt
"""
import argparse, glob, os, struct, sys
from collections import defaultdict
from elftools.elf.elffile import ELFFile

# include/linux/module.h: struct modversion_info { unsigned long crc; char name[MODULE_NAME_LEN]; }
# MODULE_NAME_LEN = MAX_PARAM_PREFIX_LEN = 64 - sizeof(unsigned long) = 56 on 64-bit
MODVERSIONS_ENTRY_SIZE = 64


def parse_symvers(path):
    syms = {}
    with open(path, "r", errors="replace") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            try:
                crc = int(parts[0], 16)
            except ValueError:
                continue
            name = parts[1]
            if name in syms and syms[name] != crc:
                print(f"[warn] symvers duplicate {name}: {syms[name]:#x} vs {crc:#x}", file=sys.stderr)
            syms[name] = crc
    return syms


def scan_dir(base):
    """Return (modules, imports, exports).
    imports: name -> list of (module_relpath, crc)
    exports: name -> dict(module_relpath -> crc)
    """
    imports = defaultdict(list)
    exports = defaultdict(dict)
    mods = sorted(glob.glob(os.path.join(base, "**", "*.ko"), recursive=True))
    warnings = []
    for m in mods:
        rel = os.path.relpath(m, base)
        with open(m, "rb") as f:
            try:
                e = ELFFile(f)
            except Exception as ex:
                warnings.append(f"{rel}: not ELF: {ex}")
                continue
            sec = e.get_section_by_name("__versions")
            if sec is not None:
                d = sec.data()
                if len(d) % MODVERSIONS_ENTRY_SIZE:
                    warnings.append(f"{rel}: __versions size {len(d)} not multiple of {MODVERSIONS_ENTRY_SIZE}")
                for i in range(0, len(d) - MODVERSIONS_ENTRY_SIZE + 1, MODVERSIONS_ENTRY_SIZE):
                    crc, = struct.unpack_from("<Q", d, i)
                    name = d[i + 8:i + MODVERSIONS_ENTRY_SIZE].split(b"\0", 1)[0].decode("ascii", "replace")
                    if name:
                        imports[name].append((rel, crc))
            syms = e.get_section_by_name(".symtab")
            if syms is not None:
                for s in syms.iter_symbols():
                    if not s.name.startswith("__crc_"):
                        continue
                    name = s.name[6:]
                    sh = s["st_shndx"]
                    if not isinstance(sh, int):
                        continue
                    es = e.get_section(sh)
                    val = s["st_value"]
                    if es is None or val + 4 > es["sh_size"]:
                        continue
                    crc, = struct.unpack_from("<I", es.data(), val)
                    exports[name][rel] = crc
    return mods, imports, exports, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symvers", required=True)
    ap.add_argument("--vendor-dir", required=True)
    ap.add_argument("--extra-dir", action="append", default=[])
    ap.add_argument("--extra-export-only", action="store_true",
                    help="scan --extra-dir modules for exported symbols only (do not gate their imports)")
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    out = []
    def p(s=""):
        out.append(s)
        print(s)

    vmlinux = parse_symvers(args.symvers)
    p(f"vmlinux.symvers: {args.symvers}  ({len(vmlinux)} symbols)")

    dirs = [("vendor_dlkm", args.vendor_dir)] + [(os.path.basename(d.rstrip('/')), d) for d in args.extra_dir]
    all_imports = {}   # name -> list of (part, module, crc)
    mod_exports = {}   # name -> list of (part, module, crc)
    export_conflicts = []
    all_warnings = []
    mod_counts = {}
    for part, d in dirs:
        mods, imps, exps, warns = scan_dir(d)
        mod_counts[part] = len(mods)
        all_warnings += [f"[{part}] {w}" for w in warns]
        if part == "vendor_dlkm" or not args.extra_export_only:
            for name, lst in imps.items():
                for rel, crc in lst:
                    all_imports.setdefault(name, []).append((part, rel, crc))
        for name, dct in exps.items():
            for rel, crc in dct.items():
                mod_exports.setdefault(name, []).append((part, rel, crc))

    for name, lst in mod_exports.items():
        crcs = {c for _, _, c in lst}
        if len(crcs) > 1:
            export_conflicts.append((name, lst))

    p("modules scanned: " + ", ".join(f"{k}={v}" for k, v in mod_counts.items()))
    p(f"unique imported symbols: {len(all_imports)}")
    p(f"unique module-exported symbols: {len(mod_exports)}")

    vmlinux_ok = 0
    vmlinux_mismatch = []
    mod_ok = 0
    mod_mismatch = []
    missing = []
    for name in sorted(all_imports):
        users = all_imports[name]
        crcs = sorted({c for _, _, c in users})
        want = crcs[0]
        if len(crcs) > 1:
            p(f"[warn] importers disagree on CRC for {name}: {[hex(c) for c in crcs]}")
        if name in vmlinux:
            if vmlinux[name] == want:
                vmlinux_ok += 1
            else:
                vmlinux_mismatch.append((name, want, vmlinux[name], users))
        elif name in mod_exports:
            ecrcs = {c for _, _, c in mod_exports[name]}
            if want in ecrcs:
                mod_ok += 1
            else:
                part, rel, ecrc = mod_exports[name][0]
                mod_mismatch.append((name, want, ecrc, part, rel, users))
        else:
            missing.append((name, want, users))

    p("")
    p("=== CRC gate vs vmlinux.symvers ===")
    p(f"symbols matched against vmlinux: {vmlinux_ok}")
    p(f"CRC mismatches vs vmlinux:       {len(vmlinux_mismatch)}")
    p(f"missing from vmlinux:            {len(missing)}")
    p("")
    p("=== module-to-module symbol check ===")
    p(f"symbols resolved by module exports: {mod_ok}")
    p(f"CRC mismatches vs exporter module:  {len(mod_mismatch)}")
    p(f"exporter CRC conflicts:             {len(export_conflicts)}")
    p(f"parse warnings:                     {len(all_warnings)}")

    if vmlinux_mismatch:
        p("")
        p("--- vmlinux CRC mismatches ---")
        for name, want, got, users in vmlinux_mismatch[:200]:
            p(f"{name}: module_expects={want:#010x} vmlinux_has={got:#010x} used_by={len(users)} first={users[0][0]}:{users[0][1]}")
    if missing:
        p("")
        p("--- missing symbols ---")
        for name, want, users in missing[:200]:
            p(f"{name}: module_expects={want:#010x} used_by={len(users)} first={users[0][0]}:{users[0][1]}")
    if mod_mismatch:
        p("")
        p("--- module-exporter CRC mismatches ---")
        for name, want, ecrc, part, rel, users in mod_mismatch[:200]:
            p(f"{name}: module_expects={want:#010x} exporter_has={ecrc:#010x} exporter={part}:{rel}")
    if export_conflicts:
        p("")
        p("--- exporter CRC conflicts (informational, alternative driver variants) ---")
        pairs = {}
        for name, lst in export_conflicts:
            key = tuple(sorted((part + ":" + rel) for part, rel, _ in lst))
            pairs[key] = pairs.get(key, 0) + 1
        for key, cnt in sorted(pairs.items(), key=lambda kv: -kv[1]):
            p(f"{cnt} symbols exported with differing CRCs by: {', '.join(key)}")
    if all_warnings:
        p("")
        p("--- warnings ---")
        for w in all_warnings[:100]:
            p(w)

    # Gate: all imports resolvable to vmlinux.symvers or to an exporting module,
    # with matching CRCs. Exporter conflicts between alternative driver variants
    # that are shipped side by side in the stock vendor_dlkm are informational.
    ok = not vmlinux_mismatch and not missing and not mod_mismatch
    p("")
    p("RESULT: " + ("PASS (0 missing, 0 CRC mismatch)" if ok else "FAIL"))

    if args.report:
        with open(args.report, "w") as f:
            f.write("\n".join(out) + "\n")
    print(f"\n[verify_crc] report: {args.report or '(stdout only)'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
