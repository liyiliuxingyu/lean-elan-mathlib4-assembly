#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export a trusted x64 --tests build as Intel assembly. Also used by build.py."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

import audit

HERE = Path(__file__).resolve().parent
KIT = "LeanAsm-Self-Rebuild"
NAME = re.compile(r"[a-zA-Z0-9_-]{1,90}")
HASH = re.compile(r"[0-9a-f]{64}")
HEADER = "stem\tobject_sha256\tsource_sha256\tobject_bytes\tsource_bytes\tlines"


def require(ok, info):
    if not ok:
        raise ValueError(info)


def digest(blob):
    return sha256(blob).hexdigest()


def invoke(*args, status=0):
    p = subprocess.run(args, input=b"", capture_output=True, timeout=300)
    require(p.returncode == status, (args, p.returncode, p.stdout[:120], p.stderr[:120]))
    return p.stdout


def programs(root, *, extra=False):
    result = {}
    for folder, count in (("bin", 19 + int(extra)), ("test", 14), ("elan", 11)):
        entries = sorted((root / folder).glob("*.exe"))
        require(len(entries) == count, (folder, len(entries)))
        for path in entries:
            require(NAME.fullmatch(path.stem) and path.resolve().parent == root / folder, path)
            result[folder + "/" + path.name] = digest(path.read_bytes())
    return "".join(f"{h}  {k}\n" for k, h in result.items()).encode("ascii")


class Rebuild:
    """Rebuild all objects with one verified assembler before invoking the linker."""
    count = 160

    def __init__(self, folder):
        folder = folder.resolve(strict=True)
        self.folder = folder
        self.tool = folder / "bin/lean-assemble.exe"
        self.hashes = {}
        lines = (folder / "OBJECTS.tsv").read_text("ascii").splitlines()
        require(len(lines) == self.count + 1 and lines[0] == HEADER, f"expected {self.count} objects")
        for line in lines[1:]:
            stem, h, source, size, length, rows = line.split("\t")
            require(NAME.fullmatch(stem) and HASH.fullmatch(h) and HASH.fullmatch(source)
                    and stem.lower() not in self.hashes, line)
            path = folder / "Sources" / (stem + ".s")
            require(path.resolve(strict=True).parent == folder / "Sources", path)
            raw = path.read_bytes()
            require(len(raw) == int(length) and digest(raw) == source and raw.startswith(b".image64 COFF\n")
                    and raw.count(b"\n") == int(rows) and 0 < int(size) <= 16777216, stem)
            self.hashes[stem.lower()] = (stem, h, path, int(size))
        manifest = (folder / "SHA256SUMS.txt").read_text("ascii").splitlines()
        require(self.tool.resolve(strict=True).parent == folder / "bin" and
                digest(self.tool.read_bytes()) + "  bin/lean-assemble.exe" in manifest, "assembler changed")

    def assemble(self, pool, expected):
        stems = {row[0] for row in self.hashes.values()}
        require({p.stem for p in expected} == stems and len(expected) == len(stems), "object set changed")

        def one(dest):
            _, h, path, size = self.hashes[dest.stem.lower()]
            invoke(self.tool, "--expect", h, path, dest)
            data = dest.read_bytes()
            require(len(data) == size and digest(data) == h, dest)

        list(pool.map(one, sorted(expected)))
        print(f"Verified {self.count} reconstructed AMD64 COFF files before linking", flush=True)

    def check(self, out):
        require(programs(out) == (self.folder / "PROGRAMS.txt").read_bytes(),
                "linked files differ, check the linker and its import libraries")
        print("Verified 37 linked programs and 7 Elan aliases", flush=True)


def export_files(root, scratch, *, extra=False):
    reader, assembler = (root / "bin" / f"lean-{k}.exe" for k in ("object", "assemble"))
    binaries = [reader, assembler]
    if extra:
        binaries.append(root / "bin/lean-link.exe")
    objects = sorted((root / "obj").glob("*.o"))
    if extra:
        derived = {"prop-raw", "prop-bundle", "u64-raw", "u64-bundle"}
        objects = [p for p in objects if p.stem not in derived]
    require(len(objects) == (157 if extra else 160), "use a clean, complete windows/build.py --tests output")
    files = {"PROGRAMS.txt": programs(root, extra=extra), "LICENSE.txt": (HERE.parent / "LICENSE").read_bytes()}
    entries = [HEADER]
    with tempfile.TemporaryDirectory(dir=scratch.resolve(strict=True)) as tmp:
        temp = Path(tmp)
        for binary in binaries:
            files["bin/" + binary.name] = binary.read_bytes()
            (temp / binary.name).write_bytes(files["bin/" + binary.name])
        report = audit.audit(temp)
        require(f"PASS: {len(binaries)} binaries" in report, "failed PE inspection")
        files["Win7-PE.txt"] = report.replace("\n", "\r\n").encode("ascii")
        for obj in objects:
            require(NAME.fullmatch(obj.stem) and obj.resolve().parent == root / "obj", obj)
            src, rebuilt = temp / (obj.stem + ".s"), temp / obj.name
            raw = obj.read_bytes()
            h = digest(raw)
            invoke(reader, "--image", obj, src)
            text = src.read_bytes()
            require(text.startswith(b".image64 COFF\n") and text.endswith(b"\n"), obj)
            invoke(assembler, "--expect", h, src, rebuilt)
            require(raw == rebuilt.read_bytes() and invoke(reader, "--image", rebuilt, "-") == text, obj)
            files["Sources/" + src.name] = text
            entries.append("\t".join(map(str, (obj.stem, h, digest(text), len(raw), len(text),
                                                text.count(b"\n")))))
    files["OBJECTS.tsv"] = ("\n".join(entries) + "\n").encode("ascii")
    return files


def package(args):
    files = export_files(args.build.resolve(strict=True), args.scratch)
    for key, source, encoding in (("Win7-Test.cmd", "Self-Test.cmd", "ascii"),
                                  ("README.txt", "Self-Rebuild.txt", "utf-8-sig")):
        files[key] = (HERE / source).read_text("utf-8").replace("\n", "\r\n").encode(encoding)
    write_kit(args.out, KIT, files)
    print("Reassembled 160 objects. Verified", len(files), "files", digest(args.out.read_bytes()))


def write_kit(path, folder, files):
    files["SHA256SUMS.txt"] = "".join(f"{digest(b)}  {k}\n" for k, b in sorted(files.items())).encode("ascii")
    with zipfile.ZipFile(path, "x") as z:
        for key, body in sorted(files.items()):
            row = zipfile.ZipInfo(folder + "/" + key)
            row.create_system = 3
            row.external_attr = (0o100755 if key.endswith(".exe") else 0o100644) << 16
            z.writestr(row, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        require(z.namelist() == [folder + "/" + k for k in sorted(files)], "different file list")
        for key, body in files.items():
            require(z.read(folder + "/" + key) == body, key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("build", "scratch", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    package(parser.parse_args())
