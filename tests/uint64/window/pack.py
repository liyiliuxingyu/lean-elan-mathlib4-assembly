#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the interval lab from trusted local outputs. Never execute an input."""
import argparse
import hashlib
from pathlib import Path
import stat
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from conditions import WINDOW, cases, require

PREFIX = "LeanAsm-Window/"


def blob(file):
    require(file.is_file() and not file.is_symlink() and 0 < file.stat().st_size < 16 << 20, file)
    return file.read_bytes()


def text(file):
    return blob(file).decode("utf-8-sig").replace("\r\n", "\n")


def platform(path, win):
    prefix = "Windows/" if win else "Linux/"
    ext = ".exe" if win else ""
    files = {}
    for name in ("lean"+ext, "Window"+ext, "Window.s", "Window.o"):
        data = blob(path / name)
        if name.endswith(".s"):
            require(data.startswith(b".intel_syntax noprefix") and b".globl lean_u64_eval" in data,
                    "unexpected source", name)
        elif win:
            require(data.startswith(b"\x64\x86" if name.endswith(".o") else b"MZ"), "COFF or PE", name)
        else:
            require(data.startswith(b"\x7fELF\x02\x01") and data[18:20] == b"\x3e\x00", "ELF64", name)
        files[prefix+name] = data
    return files


def inputs(args):
    files = {**platform(args.windows, True), **platform(args.linux, False)}
    for name in ("Window.lean", "WindowMain.lean"):
        files[name] = text(ROOT / "examples" / name).encode()
    require(files["Window.lean"] == WINDOW.encode() and files["WindowMain.lean"].startswith(WINDOW.encode()),
            "the two programs must share the definition")
    for name in ("Program.c", "Program.o", "Program.s", "Program.disasm.txt"):
        files["Official/"+name] = blob(args.official / name)
    require(text(args.official/"Program.lean").encode() == files["WindowMain.lean"], "entry point")
    require(files["Official/Program.o"] == blob(args.official/"Direct.obj") and
            files["Official/Program.o"].startswith(b"\x64\x86"), "COFF round trip")
    require(b"listing only" in files["Official/Program.disasm.txt"][:150] and
            b"listing only" not in files["Official/Program.s"][:150], "listing")
    require(b"l_inWindow" in files["Official/Program.c"] and
            b"l_inWindow" in files["Official/Program.s"], "missing definition")
    for name in ("Test-Window.cmd", "Test-Window-Full.cmd", "Test-Window.sh", "README.txt"):
        body = text(HERE / name)
        if not name.endswith(".sh"):
            body = body.replace("\n", "\r\n")
        files[name] = body.encode("utf-8-sig" if name == "README.txt" else "ascii")
    # The web page shows exactly the Windows function also used by the offline tests.
    assembly = files["Windows/Window.s"].decode("ascii").rstrip()
    page = text(HERE / "Trace.html.in")
    require("<" not in assembly and page.count("@@ASM@@") == 1, "assembly template")
    files["Index.html"] = page.replace("@@ASM@@", assembly).encode()
    points = cases()
    require(len(set(points)) == len(points) == 32, "cases")
    # Independent check by distance on the ring of unsigned 64-bit words.
    mask = (1 << 64) - 1
    rows = [(x, lo, hi, int(((x-lo) & mask) < ((hi-lo) & mask))) for x, lo, hi in points]
    files["Cases.tsv"] = ("x\tlo\thi\tresult\n" + "".join(
        f"{x}\t{lo}\t{hi}\t{ok}\n" for x, lo, hi, ok in rows)).encode()
    files["Expected.txt"] = "".join(f"{ok}\n" for _, _, _, ok in rows).encode()
    files["LICENSE"] = blob(ROOT/"LICENSE")
    notices = args.toolchain / "LICENSES/Lean"
    if not notices.is_dir():
        notices = args.toolchain
    files["Lean-LICENSE.txt"] = blob(notices/"LICENSE")
    files["Lean-NOTICES.txt"] = blob(notices/"LICENSES")
    files["SHA256SUMS.txt"] = "".join(hashlib.sha256(b).hexdigest()+"  "+k+"\n"
                                         for k, b in sorted(files.items())).encode("ascii")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("windows", "linux", "official", "toolchain", "output"):
        parser.add_argument("--"+flag, type=Path, required=True)
    args = parser.parse_args()
    files = inputs(args)
    output = args.output.resolve()
    for folder in (args.windows, args.linux, args.official, args.toolchain):
        if output.is_relative_to(folder.resolve(strict=True)):
            parser.error("put the new ZIP outside every input directory")
    with zipfile.ZipFile(output, "x") as z:
        for k, b in sorted(files.items()):
            item = zipfile.ZipInfo(PREFIX+k, (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            executable = k in ("Linux/lean", "Linux/Window", "Test-Window.sh")
            item.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
            z.writestr(item, b, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [PREFIX+k for k in sorted(files)], "file list")
        for k, b in files.items():
            require(z.read(PREFIX+k) == b, k)
    print(f"Verified {len(files)} files with 32 cases. SHA256 {hashlib.sha256(output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
