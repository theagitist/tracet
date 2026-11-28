#!/usr/bin/env python3
"""Fail if any Mach-O under the given paths imports a non-public Apple symbol,
or needs a newer macOS than the app's minimum.

App Review calls a symbol non-public when a system framework exports it but
no public SDK header declares it (0.2.1 was rejected for Tk's
_NSWindowDidOrderOnScreenNotification and Accelerate's BLAS internals).
Apple's list isn't published, so this approximates it: every symbol a binary
imports from /System/Library/Frameworks must appear in that framework's
headers.

Usage: check-private-api.py --min-macos 14.0 <path>...
"""
import argparse, os, re, subprocess, sys
from pathlib import Path

# Emitted by clang itself for literals (@"...", @[], @{}, CFSTR), never
# written in source, so no header names them.
ALLOWED = {"___CFConstantStringClassReference", "___NSArray0__", "___NSDictionary0__",
           "_OBJC_CLASS_$_NSConstantArray", "_OBJC_CLASS_$_NSConstantDictionary",
           "_OBJC_EHTYPE_$_NSException"}

def machos(paths):
    for root in paths:
        for p in Path(root).rglob("*"):
            if p.is_file() and not p.is_symlink():
                with open(p, "rb") as f:
                    if f.read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
                        yield p

def sdk_header_words():
    sdk = subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
    words = set()
    for d in ("System/Library/Frameworks", "usr/include"):
        for h in Path(sdk, d).rglob("*.h"):
            try:
                words.update(re.findall(rb"[A-Za-z_][A-Za-z0-9_]*", h.read_bytes()))
            except OSError:
                pass
    return {w.decode() for w in words}

def minos(p):
    out = subprocess.run(["otool", "-l", str(p)], capture_output=True, text=True).stdout
    m = re.search(r"LC_BUILD_VERSION.*?minos (\S+)", out, re.S) or \
        re.search(r"LC_VERSION_MIN_MACOSX.*?version (\S+)", out, re.S)
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-macos", required=True)
    ap.add_argument("paths", nargs="+")
    a = ap.parse_args()
    floor = tuple(int(x) for x in a.min_macos.split("."))
    words = sdk_header_words()
    bad = 0
    for p in machos(a.paths):
        if minos(p) > floor:
            print(f"needs macOS {'.'.join(map(str, minos(p)))} > {a.min_macos}: {p}")
            bad += 1
        out = subprocess.run(["nm", "-m", "-u", str(p)], capture_output=True, text=True).stdout
        for line in out.splitlines():
            m = re.search(r"external (\S+) \(from (\S+)\)", line)
            if not m:
                continue
            sym, lib = m.groups()
            # Only frameworks: libSystem/libc++ imports are compiler runtime
            # and C++ internals that headers never spell out.
            if not os.path.exists(f"/System/Library/Frameworks/{lib}.framework") or sym in ALLOWED:
                continue
            # Variant suffixes ($NEWLAPACK$ILP64, $INODE64) come from header macros.
            name = sym.split("$")[0] if "$" in sym[1:] and not sym.startswith("_OBJC_") else sym
            name = name[1:] if name.startswith("_") else name
            if name.startswith("OBJC_CLASS_$_") or name.startswith("OBJC_METACLASS_$_"):
                name = name.split("$_", 1)[1]
            if name not in words:
                print(f"non-public {sym} (from {lib}): {p}")
                bad += 1
    if bad:
        sys.exit(f"{bad} problem(s): App Store review would reject this bundle")
    print("No non-public framework symbols; all binaries run on macOS", a.min_macos)

if __name__ == "__main__":
    main()
