#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the literal runtime profiles, optionally testing real offline inputs."""
import argparse
import json
from pathlib import Path
import re
import shutil
import tempfile

from pack_check import check, digest, run
from runtime_images import INPUTS, LIBRARIES, members

ROOT = Path(__file__).resolve().parents[2]


def profile(target, spec):
    # Directory names are derived only from the tracked reference.
    result = dict(spec["archives"].values())
    check(list(result) == [spec["archives"][k][0] for k in LIBRARIES])
    result.update(spec["programs"])
    result.update(spec["metadata"])
    label = "win" if target == "windows" else "elf"
    text = (ROOT / "lean4/pack-profiles.inc").read_text(encoding="ascii")
    part = text.split(f"rp_{label}_records:\n", 1)[1]
    pairs, dirs = part.split(f"rp_{label}_dirs:\n", 1)
    records = re.findall(r'    \.ascii "([0-9a-f]{64})"\n    \.asciz "([^"]+)"\n', pairs)
    check([(name, value) for value, name in records] == list(result.items()), target)
    paths = {p.as_posix() for name in spec["metadata"] for p in Path(name).parents if p.parts}
    check(re.findall(r'    \.asciz "([^"]+)"', dirs.split("    .byte 0", 1)[0]) == sorted(paths))
    print(target, len(result), "pinned archive, driver and metadata records")
    return result


def table(root):
    return {p.relative_to(root).as_posix(): digest(p.read_bytes())
            for p in root.rglob("*") if p.is_file()}


def verify(exe, base, original, specs):
    src = base / "输入 images"
    shutil.copytree(original, src)
    target = (src / "TARGET.txt").read_text(encoding="ascii").strip()
    spec = specs[target]
    expected = profile(target, spec)
    snapshot = table(src)
    check(not any(name.endswith((".o", ".a")) for name in snapshot))
    # The fixed-layout and typed listings ship different inspection reports.
    # Neither is an input to the packer. Only change the disposable copy.
    if (src / "RELOCATIONS.tsv").exists():
        (src / "RELOCATIONS.tsv").unlink()
    else:
        (src / "IMAGES.json").unlink()
    (src / "UNITS.tsv").unlink()
    files = table(src)
    dst = base / "输出 support"
    check(b"MATCH" in run(exe, "--check-images", src).stdout)
    check(not dst.exists())
    check(b"MATCH" in run(exe, "--images", src, dst).stdout)
    check(table(dst) == expected)
    run(exe, "--images", src, dst, fail=True)
    check(table(dst) == expected)
    total = len(spec["programs"])
    for group, count in LIBRARIES.items():
        raw = (dst / spec["archives"][group][0]).read_bytes()
        records = "".join(f"{key}\t{digest(data)}\n" for key, data in members(raw, count))
        check((src / group / "MEMBERS.tsv").read_bytes() == records.encode())
        run(exe, "--archive", src / group, base / group)
        check((base / group / "libImages.a").read_bytes() == raw)
        total += count
    check(files == table(src))

    # Each edit is isolated in the disposable copy. In particular, swapping
    # two valid rows tests the final archive digest, not the member hashes.
    absent = base / "rejected"

    def reject(name, transform):
        file = src / name
        old = file.read_bytes()
        new = transform(old)
        check(new != old, name)
        file.write_bytes(new)
        run(exe, "--images", src, absent, fail=True)
        check(not absent.exists())
        file.write_bytes(old)

    reject("TARGET.txt", lambda _: b"windows\n" if target == "linux" else b"linux\n")
    reject("TARGET.txt", lambda v: v.rstrip(b"\n"))
    first = (src / "Core/MEMBERS.tsv").read_bytes().split(b"\t")[0].decode("ascii")
    reject("Core/" + first[:-2] + ".s", lambda v: v[:-9])
    reject("Core/MEMBERS.tsv", lambda v: v[72:144] + v[:72] + v[144:])
    reject("Core/MEMBERS.tsv", lambda v: v[:7] + b"x" + v[8:])
    reject("Programs/MEMBERS.tsv", lambda v: v[:-1])
    reject("Programs/MEMBERS.tsv", lambda v: b"../" + v[3:])
    reject("Metadata/RUNTIME.json", lambda v: v + b"\n")
    check(files == table(src) and snapshot == table(original))
    print(target, total, "objects, three libraries, 8 negative controls passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path)
    parser.add_argument("sources", nargs="*", type=Path)
    args = parser.parse_args()
    specs = json.loads(INPUTS.read_bytes())
    if not args.exe and not args.sources:
        for target, spec in specs.items():
            profile(target, spec)
        return
    if not args.exe or not args.sources:
        parser.error("pass both --exe and one or more Runtime-Images directories")
    for original in args.sources:
        with tempfile.TemporaryDirectory() as folder:
            verify(args.exe.resolve(strict=True), Path(folder), original.resolve(strict=True), specs)


if __name__ == "__main__":
    main()
