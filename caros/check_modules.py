#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Check K706 factory module version requirements against a kernel build."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


def run(*args):
    return subprocess.run(args, capture_output=True, text=True,
                          env={**os.environ, "LC_ALL": "C"})


def module_symbols(module, option):
    result = run("modprobe", option, module)
    if option == "--show-exports" and result.returncode == 1 and "No data available" in result.stderr:
        return {}
    if result.returncode:
        raise ValueError(f"{module.name}: {result.stderr.strip()}")
    symbols = {}
    for line in result.stdout.splitlines():
        crc, name = line.split()
        symbols[name] = int(crc, 16)
    if option == "--show-modversions" and not symbols:
        raise ValueError(f"{module.name}: missing symbol versions")
    return symbols


def read_socko(image, work):
    listing = run("debugfs", "-R", "ls -p /", image)
    listing.check_returncode()
    modules = []
    for line in listing.stdout.splitlines():
        fields = line.split("/")
        if len(fields) < 7 or not fields[5].endswith(".ko"):
            continue
        name = fields[5]
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+\.ko", name):
            raise ValueError(f"Unexpected module name: {name!r}")
        target = work / name
        dump = run("debugfs", "-R", f"dump /{name} {target}", image)
        if dump.returncode or not target.exists() or target.stat().st_size != int(fields[6]):
            raise ValueError(f"Could not extract {name}: {dump.stderr.strip()}")
        modules.append(target)
    if len(modules) != 17:
        raise ValueError(f"Expected 17 K706 socko modules, found {len(modules)}")
    return sorted(modules)


def check(inputs, kernel, peers):
    ok = True
    stats = {"kernel": set(), "peer": set(), "mismatch": set(), "missing": set()}
    for module, imports in inputs.items():
        errors = []
        for symbol, expected in imports.items():
            if symbol in kernel:
                origin, actual = "kernel", kernel[symbol]
            elif symbol in peers:
                origin, actual = "peer", peers[symbol]
            else:
                stats["missing"].add(symbol)
                errors.append(f"{symbol} missing (expected {expected:#010x})")
                continue
            stats[origin].add(symbol)
            if actual != expected:
                stats["mismatch"].add(symbol)
                errors.append(f"{symbol} from {origin}: expected {expected:#010x}, got {actual:#010x}")
        print(f"{module}: {len(imports) - len(errors)}/{len(imports)}")
        for error in errors:
            print(f"  {error}")
        if errors:
            ok = False
    print("Distinct symbols: " + ", ".join(f"{key}={len(val)}" for key, val in stats.items()))
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symvers", type=Path)
    parser.add_argument("socko", type=Path, help="raw ext4 factory module partition")
    parser.add_argument("mali", type=Path, help="carOS r27p0 replacement module")
    args = parser.parse_args()
    kernel = {}
    for line in args.symvers.read_text().splitlines():
        crc, name, provider, *_ = line.split()
        if provider == "vmlinux":
            kernel[name] = int(crc, 16)
    with tempfile.TemporaryDirectory(prefix="k706-abi-") as work:
        modules = read_socko(args.socko, Path(work))
        imports, peers = {}, {}
        for module in modules:
            imports[module.name] = module_symbols(module, "--show-modversions")
            for name, crc in module_symbols(module, "--show-exports").items():
                if name in peers or name in kernel:
                    raise ValueError(f"Ambiguous export {name} in {module.name}")
                peers[name] = crc
        print(args.socko.name)
        stock_ok = check(imports, kernel, peers)
        print("carOS replacement GPU driver")
        gpu = module_symbols(args.mali.resolve(), "--show-modversions")
        mali_ok = check({args.mali.name: gpu}, kernel, {})
    return 0 if stock_ok and mali_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
