#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Real source-to-library checks, without any assembler or archiver on PATH."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from pack_fixture import canonical, digest, expected, write_example


def check(value, *info):
    if not value:
        raise AssertionError(info)


def run(*argv, fail=False):
    env = dict(PATH="/nonexistent")
    if os.name == "nt":
        root = os.environ["SystemRoot"]
        env.update(SystemRoot=root, WINDIR=root, PATH=str(Path(root) / "System32"))
    r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=60, env=env)
    check(r.returncode == int(fail) and bool(r.stderr) == fail, argv, r)
    return r


def check_images(exe, base, typed=False):
    from pack_fixture import image_fixture
    from image_fixture import reference
    import object_fixture
    import elf_fixture

    for platform in ("windows", "linux"):
        folder = base / (platform + " 新库")
        folder.mkdir()
        files, expected_image = image_fixture(platform, typed)
        for name, data in files.items():
            (folder / name).write_bytes(data)
        out = base / (platform + " 输出")
        run(exe, "--archive", folder, out)
        check((out / "libImages.a").read_bytes() == expected_image)
        run(exe, "--archive", folder, out, fail=True)
        check((out / "libImages.a").read_bytes() == expected_image)

        missing = base / (platform + " edited")
        for mode in ("--images", "--check-images", "--bad-mode"):
            run(exe, mode, folder, *([] if mode == "--check-images" else [missing]), fail=True)
            check(not missing.exists())

        def reject():
            run(exe, "--archive", folder, missing, fail=True)
            check(not missing.exists())

        table = folder / "MEMBERS.tsv"
        rows = table.read_bytes()
        for invalid in [rows[:-1], rows[:70], rows + b"\n", rows + rows,
                        rows.replace(b"s009", b"u015"), rows.replace(b"s009", b"S009"),
                        rows.replace(b"u015", b"../x"), rows.replace(b"u015", b"x/01"),
                        rows.replace(b"u015", b"u:00"), rows.replace(b"u015", b"u014"),
                        rows.replace(b".o\t", b".a\t"), rows.replace(b".o\t", b".o "),
                        rows[:7] + b"x" + rows[8:]]:
            table.write_bytes(invalid)
            reject()
        table.write_bytes(rows)
        source = folder / "u015.s"
        for bad in [files["u015.s"][:-1], files["u015.s"].replace(b"\tje\t", b"\tjne\t")]:
            source.write_bytes(bad)
            reject()
        # The outer digest is correct. Mixing targets must still fail.
        original = object_fixture.sample() if platform == "windows" else elf_fixture.sample()
        other = elf_fixture.sample() if platform == "windows" else object_fixture.sample()
        source.write_bytes(reference(other, platform != "windows", typed))
        table.write_bytes(rows.replace(digest(original).encode(), digest(other).encode()))
        reject()

        # Ensure that the index follows the reconstructed symbol, including
        # its name in the string table or inline COFF record.
        changed = original.replace(b"demo", b"diff")
        source.write_bytes(reference(changed, platform == "windows", typed).replace(b"demo", b"diff"))
        table.write_bytes(rows.replace(digest(original).encode(), digest(changed).encode()))
        run(exe, "--archive", folder, missing)
        check((missing / "libImages.a").read_bytes() == expected_image.replace(b"demo", b"diff"))
        missing = base / (platform + " no output")
        if platform == "windows":
            # An auxiliary count must not skip beyond the COFF table.
            broken = bytearray(changed)
            broken[268 + 8*18 + 17] = 255
        else:
            broken = bytearray(changed)
            broken[104 + 3*24:104 + 3*24 + 4] = b"\xff" * 4
        source.write_bytes(reference(broken, platform == "windows", typed).replace(b"demo", b"diff"))
        table.write_bytes(rows.replace(digest(original).encode(), digest(broken).encode()))
        reject()
        print(platform, "image archive: exact index, renamed symbol, mixed targets and invalid rows checked")


def check_elan(exe, base):
    from elan_fixture import fixture, write

    src = base / "小型 Elan"
    dst = base / "重建 Elan"
    write(src)
    original, expected = fixture()
    check(b"MATCH: Elan" in run(exe, "--check-elan", src).stdout)
    run(exe, "--elan", src, dst)

    def outputs():
        return {p.relative_to(dst).as_posix(): p.read_bytes() for p in dst.rglob("*") if p.is_file()}

    check(outputs() == expected)
    run(exe, "--elan", src, dst, fail=True)
    check(outputs() == expected)
    bad = base / "never created"

    def reject():
        run(exe, "--check-elan", src, fail=True)
        run(exe, "--elan", src, bad, fail=True)
        check(not bad.exists())

    for name, raw in original.items():
        path = src / name
        path.unlink()
        reject()
        path.write_bytes(raw + b"\n")
        reject()
        path.write_bytes(raw)
    plan = src / "ELAN.tsv"
    for old, new in [(b"start.o", b"../xy.o"), (b"e000.o", b"e001.o"),
                     (b"libproject.rlib", b"link.rsp"), (b"\t", b" ")]:
        plan.write_bytes(original["ELAN.tsv"].replace(old, new, 1))
        reject()
    plan.write_bytes(original["ELAN.tsv"])
    # Even a legitimate new assembly file with matching updated SHA in
    # an edited recipe must not silently replace the pinned input.
    source = src / "Images/e000.s"
    raw = source.read_bytes()
    changed = raw.replace(b"\tje\t", b"\tjne\t")
    check(raw != changed)
    source.write_bytes(changed)
    plan.write_bytes(plan.read_bytes().replace(digest(raw).encode(), digest(changed).encode()))
    reject()
    source.write_bytes(raw)
    plan.write_bytes(original["ELAN.tsv"])
    check(outputs() == expected)
    run(exe, "--check-elan", src)
    print("Elan pack: empty index, long names, sorted COFF second linker member and 17 rejections")


def verify(exe, base):
    check_images(exe, base)
    check_elan(exe, base)
    platform = "windows" if os.name == "nt" else "linux"
    check(b"Usage" in run(exe, "--help").stdout)
    run(exe, fail=True)
    run(exe, "--check", base / "gone", fail=True)
    for n in (1, 2):
        src = base / f"文档 {n}"
        dst = base / f"静态库 {n}"
        lib = write_example(platform, src, n)
        snapshot = {p.relative_to(src): p.read_bytes() for p in src.rglob("*") if p.is_file()}
        check(run(exe, "--check", src).stdout == expected(lib))
        result = run(exe, src, dst)
        check(result.stdout.startswith(expected(lib)))
        check((dst / "libLeanAsm.a").read_bytes() == lib)
        check((dst / "programs").is_dir() and not list((dst / "programs").iterdir()))
        for key in ("NATIVE.json", "MODULES.tsv"):
            check((dst / key).read_bytes() == (src / key).read_bytes())
        run(exe, src, dst, fail=True)
        run(exe, src, src, fail=True)
        check((dst / "libLeanAsm.a").read_bytes() == lib)
        check({p.relative_to(src): p.read_bytes() for p in src.rglob("*") if p.is_file()} == snapshot)
    # Recompute outer digests where necessary so the intended inner check
    # actually runs. Only the disposable sample tree is ever modified.
    dst = base / "must not be created"
    cat = src / "ASSEMBLY.json"
    meta = src / "NATIVE.json"
    table = src / "MODULES.tsv"
    a = src / "src/Demo/Unit0.s"
    code = a.read_bytes()
    original = table.read_bytes()
    old = meta.read_bytes()
    saved = cat.read_bytes()
    outcomes = []

    def reject(message):
        r = run(exe, src, dst, fail=True)
        check(message in r.stderr and not dst.exists(), message, r.stderr)
        outcomes.append(message)

    def reset(text=original, **fields):
        table.write_bytes(text)
        record = json.loads(old)
        record.update(modules_sha256=digest(text))
        record.update(fields)
        meta.write_bytes(canonical(record))
        m = json.loads(saved)
        m["native"] = digest(meta.read_bytes())
        cat.write_bytes(canonical(m))

    cat.write_bytes(saved[:23])
    reject(b"incompatible")
    cat.write_bytes(saved)
    meta.write_bytes(old + b" ")
    reject(b"input SHA-256")
    meta.write_bytes(old)
    table.write_bytes(original + b"\n")
    reject(b"incompatible")
    reset()
    a.unlink()
    reject(b"read")
    a.write_bytes(code + b"\n")
    reject(b"input SHA-256")
    for text, warning in ((b"\t.include \"other.s\"\n", b"Assembly failed"),
                          (code.replace(b"+ 16]", b"+ 24]"), b"Object SHA-256")):
        a.write_bytes(text)
        m = json.loads(saved)
        m["sources"]["src/Demo/Unit0.s"] = digest(text)
        cat.write_bytes(canonical(m))
        reject(warning)
    a.write_bytes(code)
    reset(archive_sha256="0"*64)
    reject(b"Archive SHA-256")
    reset(members=3)
    reject(b"incompatible")
    reset(platform="other")
    reject(b"incompatible")
    reset(target="other")
    reject(b"incompatible")
    reset(schema=2)
    reject(b"incompatible")
    for before, after in [(b"Demo.Unit0", b"../escape"), (b"Demo.Unit0", b"Demo..Unit0"),
                          (b"Demo.Unit0", b"Demo\\Unit0"), (b"m000000.o", b"m000001.o"),
                          (b"m000000.o", b"programs/bad.o"), (b"m000001.o", b"m000000.o")]:
        reset(original.replace(before, after))
        reject(b"module row")
    reset(original.replace(b"\tdemo\t", b"\twrong\t"))
    reject(b"initializer")
    reset(original.replace(b"Demo.Unit1", b"Demo.Unit0"))
    reject(b"Unmatched")
    reset(original.rstrip(b"\n"))
    reject(b"module row")
    reset()
    check(run(exe, "--check", src).stdout == expected(lib))
    print(f"{platform} lean-pack: two exact libraries, Unicode, no overwrite, {len(outcomes)} rejections")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        verify(Path(sys.argv[1]).resolve(strict=True), Path(td))
