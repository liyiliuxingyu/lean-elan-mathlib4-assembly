#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an offline, inspectable proof-erasure example on Windows x64."""
import argparse
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
NAMES = ("Left.lean", "Right.lean", "Invalid.lean")
DESCRIPTIONS = {
    "Program.lean": "源码", "Program.olean": "Lean 模块", "Program.ilean": "编辑器信息",
    "Program.c": "生成的 C", "Direct.obj": "原始 COFF", "Program.s": "重组用的汇编",
    "Program.o": "重组后的 COFF", "Program.disasm.txt": "指令清单", "Program.exe": "已链接程序",
}
DISTINCT = {"Program.lean", "Program.olean", "Program.ilean"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def identical(a, b):
    with a.open("rb") as x, b.open("rb") as y:
        while chunk := x.read(1 << 20):
            if chunk != y.read(len(chunk)):
                return False
        return not y.read(1)


def run(work, kit):
    require((kit/"Lean-Builder/LeanAsmBuild.exe").is_file() and
            (kit/"Compare-Routes.cmd").is_file(), "use the complete kit")
    for name in NAMES:
        (work/name).write_bytes((HERE/name).read_text(encoding="utf-8").encode())
    for name in ("README.txt", "Test-Erasure.cmd"):
        text = (HERE/name).read_text(encoding="utf-8").replace("\n", "\r\n")
        (work/name).write_bytes(text.encode("ascii" if name.endswith(".cmd") else "utf-8-sig"))
    (work/"LICENSE").write_bytes((HERE.parents[1]/"LICENSE").read_bytes())
    system = Path(os.environ["SystemRoot"])/"System32"
    env = dict(os.environ, PATH=str(system), TEMP=str(work), TMP=str(work),
               LEANASM_COMPLETE=str(kit), LEAN_PATH="", LEAN_SYSROOT="", LEAN_SRC_PATH="")
    p = subprocess.run([system/"cmd.exe", "/d", "/c", "Test-Erasure.cmd", "--batch"],
                       cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=10800)
    if p.returncode or p.stderr:
        for path in sorted(work.glob("Proof-*/*.log")):
            print(path.name, path.read_bytes()[-600:].decode("utf-8", "replace"))
        raise ValueError((p.returncode, p.stderr[:300], p.stdout[-400:]))
    require(p.stdout.count(b"MATCH      ") == 6 and p.stdout.count(b"DIFFERENT  ") == 2
            and p.stdout.count(b"returned 22.") == p.stdout.count(b"PASS - ") == 2,
            "incomplete output")
    output, = work.glob("Proof-*-*")
    require(output.is_dir() and re.fullmatch(r"Proof-\d+-\d+", output.name), "test directory")
    # Keep the local folder name and the random suffix out of the report.
    record = p.stdout.split(b"\n", 1)[1].decode("ascii")
    return output, record


def trace(assembly, listing, obj):
    block = listing.split("\nl_mix:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    require(len(block) == 7 and block[0].endswith("bytes 14"), "unexpected function size")
    op = bytearray()
    rows = []
    for line in block[2:]:
        offset, file_offset, *parts = line.split()
        chunk = []
        while parts and re.fullmatch("[0-9a-f]{2}", parts[0]):
            chunk.append(parts.pop(0))
        data = bytes.fromhex(" ".join(chunk))
        start = int(file_offset, 16)
        require(data and len(op) == int(offset, 16) and obj[start:start+len(data)] == data,
                "listing differs from the COFF image")
        op.extend(data)
        instruction = " ".join(parts)
        rows.append(f'<tr><td class="mono">+{offset[-2:]}</td><td class="mono">{" ".join(chunk)}</td>'
                    f'<td><code>{escape(instruction)}</code></td></tr>')
    require(op.hex() == "4889c84829d0488d04404801c8c3" and
            "lea\trax, [rax + 2*rax]" in assembly, "change the viewer for this compiler")
    return "".join(rows)


def evidence(work, output, log):
    inputs = [*NAMES, "Test-Erasure.cmd", "README.txt", "LICENSE"]
    data = {name: (work/name).read_bytes() for name in inputs}
    left, right = output/"Left", output/"Right"
    a0 = data["Left.lean"]
    require(a0 == (left/"Program.lean").read_bytes() and
            data["Right.lean"] == (right/"Program.lean").read_bytes() and
            a0.replace(b"Nat.add_comm x y", b"Eq.symm (Nat.add_comm y x)") == data["Right.lean"]
            and a0.replace(b"Nat.add_comm x y", b"by rfl") == data["Invalid.lean"], "different inputs")
    info = {}
    rows, hashes = [], []
    for k, note in DESCRIPTIONS.items():
        a, b = left/k, right/k
        same = identical(a, b)
        x, y = checksum(a), checksum(b)
        n, m = a.stat().st_size, b.stat().st_size
        require(same == (k not in DISTINCT) and (x == y) == same, k)
        if same and k != "Program.exe":
            data["Evidence/"+k] = a.read_bytes()
        if k == "Program.olean":
            data["Evidence/Left.olean"] = a.read_bytes()
            data["Evidence/Right.olean"] = b.read_bytes()
        cls, label = ("match", "相同") if same else ("changed", "不同")
        rows.append(f'<tr><td><code>{k}</code></td><td class="mono">{n:,}</td><td class="mono">{m:,}</td>'
                    f'<td class="tag {cls}">{label}</td><td class="scroll">{note}</td></tr>')
        hashes.append(f'<tr><td><code>{k}</code></td><td class="dig">{x}</td><td class="dig">{y}</td></tr>')
        info[k] = dict(a_bytes=n, b_bytes=m, a_sha256=x, b_sha256=y, identical=same)
    require(data["Evidence/Program.o"] == data["Evidence/Direct.obj"], "round trip")
    invalid = (output/"Invalid.log").read_text(encoding="utf-8")
    require("error:" in invalid and "rfl" in invalid and not (output/"Invalid/Program.c").exists()
            and not (output/"Invalid/Program.exe").exists(), "negative control")
    data["Evidence/Invalid.txt"] = invalid.encode("utf-8-sig")
    data["Evidence/Result.txt"] = log.encode("utf-8-sig")
    doc = dict(imports="Mathlib", module="Program", lean="4.39.0", valid=2, invalid_rejected=1, files=info)
    data["Evidence/Checks.json"] = (json.dumps(doc, sort_keys=True, indent=2)+"\n").encode()
    c = data["Evidence/Program.c"].decode()
    start = c.index("LEAN_EXPORT uint64_t l_mix(uint64_t v_")
    snippet = c[start:c.index("\n}\n}", start)+4]
    code = trace(data["Evidence/Program.s"].decode(), data["Evidence/Program.disasm.txt"].decode(),
                 data["Evidence/Program.o"])
    html = (HERE/"Viewer.html").read_text(encoding="utf-8")
    for name, section in (("CODE", code), ("C", escape(snippet)), ("ROWS", "".join(rows)),
                          ("HASH", "".join(hashes))):
        marker = "@@"+name+"@@"
        require(html.count(marker) == 1, "missing placeholder")
        html = html.replace(marker, section)
    require("@@" not in html and all(name in data for name in re.findall('href="([^"]+)"', html)),
            "missing local link")
    data["查看证明和机器码.html"] = html.encode()
    data["SHA256SUMS.txt"] = "".join(digest(v)+"  "+k+"\n" for k, v in sorted(data.items())).encode()
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit", type=Path, required=True, help="unpacked complete LeanAsm directory")
    p.add_argument("--scratch", type=Path, required=True, help="empty space outside the installation")
    p.add_argument("--output", type=Path, required=True, help="new ZIP path")
    args = p.parse_args()
    if os.name != "nt":
        p.error("the builder runs on Windows x64")
    kit = args.kit.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    dest = args.output.resolve()
    if os.path.lexists(dest) or dest.is_relative_to(kit) or scratch.is_relative_to(kit):
        p.error("use a fresh ZIP and keep the scratch folder outside the installation")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        work = Path(tmp).resolve()
        output, log = run(work, kit)
        entries = evidence(work, output, log)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        draft = Path(tmp)/"proof.zip"
        with zipfile.ZipFile(draft, "x") as z:
            for k, v in sorted(entries.items()):
                info = zipfile.ZipInfo("Proof-Lab/"+k)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, v, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(draft) as z:
            require(len(z.infolist()) == len(entries), "directory size")
            for k, v in entries.items():
                require(z.read("Proof-Lab/"+k) == v, k)
        draft.rename(dest)
    print("PASS - proof erasure and rejected proof,", len(entries), "files", checksum(dest))


if __name__ == "__main__":
    main()
