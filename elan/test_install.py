# SPDX-License-Identifier: MIT OR Apache-2.0
"""Create local release fixtures and exercise the actual manager and proxy."""
import concurrent.futures
import io
import os
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile

manager = Path(sys.argv[1]).resolve()
oracle = Path(sys.argv[2]).absolute() if len(sys.argv) > 2 else None
compiler = b'#!/bin/sh\nprintf "test compiler %s\\n" "$1"\n'
long_name = "lean-dist/share/" + "a" * 101 + "/data"
regular = tarfile.REGTYPE
symlink = tarfile.SYMTYPE
hardlink = tarfile.LNKTYPE


def archive(entries, fmt=tarfile.GNU_FORMAT):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=fmt) as output:
        for path, kind, data, mode in entries:
            member = tarfile.TarInfo(path)
            member.type = kind
            member.mode = mode
            if kind == regular:
                member.size = len(data)
                output.addfile(member, io.BytesIO(data))
            else:
                member.linkname = data
                output.addfile(member)
    return buf.getvalue()


def frame(data):
    # One dictionary-free Zstandard frame with a raw final block.
    return (b'\x28\xb5\x2f\xfd\xa0' + struct.pack('<I', len(data)) +
            (len(data) * 8 + 1).to_bytes(3, 'little') + data)


with tempfile.TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    home = tmp / "elan home"
    home.mkdir()
    cache = tmp / "release archives"
    cache.mkdir()
    tools = home / "toolchains"
    encoded = "leanprover--lean4---v4.19.0"
    descriptor = "leanprover/lean4:v4.19.0"
    release = cache / (encoded + ".tar")
    compressed = cache / (encoded + ".tar.zst")
    installed = tools / encoded
    env = dict(HOME=scratch, ELAN_HOME=str(home), ELAN_DIST_ARCHIVE_DIR=str(cache),
               PATH="/no-external-tools")

    def run(args, exe=manager, status=0):
        proc = subprocess.run([exe, *args], cwd=tmp, env=env, capture_output=True, timeout=20)
        assert proc.returncode == status, (args, proc.returncode, proc.stdout, proc.stderr)
        return proc.stdout, proc.stderr

    lean = ("lean-dist/bin/lean", regular, compiler, 0o4755)
    entries = [lean, (long_name, regular, b"data\x00", 0o644),
               ("lean-dist/bin/lake", symlink, "lean", 0o777),
               ("lean-dist/bin/leanc", hardlink, "lean-dist/bin/lean", 0o640),
               ("lean-dist/bin/leanchecker", hardlink, "./lean-dist/bin/leanc", 0),
               ("lean-dist/copy", hardlink, long_name, 0o777),
               ("lean-dist/NOTICE", regular, b"release", 0o444),
               ("lean-dist/share/notice", hardlink, "lean-dist/NOTICE", 0)]
    data = archive(entries)
    release.write_bytes(data)
    command = ["toolchain", "install", "4.19.0"]
    expected = f"\n{descriptor} installed - test compiler --version\n\n".encode()
    assert run(command) == (expected, b"")
    assert (installed / "bin/lean").stat().st_mode & 0o7777 == 0o755
    assert (installed / "bin/lake").readlink() == Path("lean")
    assert (installed / long_name.split("/", 1)[1]).read_bytes() == b"data\x00"

    def check_hardlinks(root):
        for name in ("leanc", "leanchecker"):
            assert (root / "bin/lean").samefile(root / "bin" / name)
            assert (root / "bin" / name).stat().st_mode & 0o777 == 0o755
        assert (root / "copy").samefile(root / long_name.split("/", 1)[1])
        assert (root / "NOTICE").samefile(root / "share/notice")
        assert (root / "share/notice").read_bytes() == b"release"

    def compare_gnu_tar(contents, label):
        tree = tmp / label
        tree.mkdir()
        subprocess.run(["tar", "-xf", "-", "-C", tree], input=contents, check=True)
        root = tree / "lean-dist"
        check_hardlinks(root)
        for relative in ("bin/leanchecker", "copy", "share/notice"):
            assert (installed / relative).read_bytes() == (root / relative).read_bytes()

    check_hardlinks(installed)
    compare_gnu_tar(data, "gnu-format-reference")
    assert not (home / "settings.toml").exists()
    (tmp / "lean-toolchain").write_text("4.19.0\n")
    assert run(["hello"], manager.with_name("lake")) == (b"test compiler hello\n", b"")

    assert run(["probe"], manager.with_name("leanchecker")) == (b"test compiler probe\n", b"")

    # The official program can compare the existing/install-argument cases
    # on these exact paths without fetching a release or executing a compiler.
    (tools / "dev").symlink_to(installed)
    (tools / "dangling").symlink_to("absent")
    upstream_cases = [
        (command, 0), (["install", "dev", "4.19.0", "dangling"], 0),
        (["install", str(installed)], 0), (["install", "--", "4.19.0"], 0),
        (["toolchain", "install", "--help"], 0), (["install", "-h"], 0),
        (["toolchain", "install"], 1), (["install"], 1),
        (["toolchain", "install", "--weird"], 1), (["install", "dev", "bad/name"], 1),
    ]
    if oracle:
        assert b"elan 4.2.4 " in run(["--version"], oracle)[0]
        for args, status in upstream_cases:
            assert run(args, status=status) == run(args, oracle, status), args
    assert run(command) == (b"", f"info: toolchain '{descriptor}' is already installed\n".encode())
    run(["uninstall", "4.19.0"])

    def clean_failed():
        assert not installed.exists()
        assert list((home / "tmp").iterdir()) == []

    def reject(contents):
        release.write_bytes(contents)
        out, err = run(command, status=1)
        assert not out and err
        clean_failed()

    malformed = [
        ("lean-dist/../../escape", regular, b"no", 0o644),
        ("/escape", regular, b"no", 0o644),
        ("other-root/file", regular, b"no", 0o644),
        ("lean-dist/bin/side", symlink, "../../escape", 0o777),
        ("lean-dist/socket", tarfile.FIFOTYPE, "", 0o644),
        ("lean-dist/copy", hardlink, "other-root/bin/lean", 0),
        ("lean-dist/copy", hardlink, "lean-dist/bin/missing", 0),
        ("lean-dist/copy", hardlink, "/lean-dist/bin/lean", 0),
        ("lean-dist/copy", hardlink, "lean-dist/bin/../bin/lean", 0),
        ("lean-dist/copy", hardlink, "lean-dist/bin", 0),
        ("lean-dist/copy", hardlink, "lean-dist", 0),
        ("lean-dist/copy", hardlink, "lean-dist-copy/bin/lean", 0),
        ("lean-dist/copy", hardlink, "", 0),
        ("lean-dist/bin/lean", hardlink, "lean-dist/bin/lean", 0),
        lean,
    ]
    for member in malformed:
        reject(archive([lean, member]))
    reject(archive([lean, ("lean-dist/link", symlink, "bin", 0o777),
                    ("lean-dist/link/new", regular, b"no", 0o644)]))
    for target in ("lean-dist/link", "lean-dist/link/lean"):
        reject(archive([lean, ("lean-dist/link", symlink, "bin", 0o777),
                        ("lean-dist/alias", hardlink, target, 0)]))
    reject(archive([lean, ("lean-dist/link", symlink, "bin", 0o777),
                    ("lean-dist/link/alias", hardlink, "lean-dist/bin/lean", 0)]))
    reject(archive([("lean-dist/bin/new", hardlink, "lean-dist/bin/lean", 0), lean]))
    reject(archive([("lean-dist/bin/lean", regular, compiler, 0o644)]))
    reject(archive([("lean-dist/lib/file", regular, b"", 0o644)]))
    reject(b"X" + data[1:])
    reject(data[:700])
    reject(data[:1024])
    assert not (tmp / "escape").exists()
    release.write_bytes(data)
    compressed.write_bytes(b"broken zstd")
    run(command, status=1)           # preferred .zst is not silently ignored
    clean_failed()

    # PAX long paths, concatenated frames, race between several installers,
    # and a loser encountering a pre-existing non-toolchain file.
    pax = archive(entries, tarfile.PAX_FORMAT)
    compressed.write_bytes(frame(pax[:601]) + frame(pax[601:]))
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda _: run(command), range(6)))
    assert sum(out == expected for out, _ in results) == 1
    assert list((home / "tmp").iterdir()) == []
    assert (installed / "bin/lean").read_bytes() == compiler
    check_hardlinks(installed)
    compare_gnu_tar(pax, "pax-format-reference")
    run(["uninstall", "4.19.0"])
    installed.write_text("keep this file")
    run(command, status=1)
    assert installed.read_text() == "keep this file"
    assert list((home / "tmp").iterdir()) == []
    installed.unlink()

    # On-demand command launch follows the same installation path.
    assert run(["run", "--install", "4.19.0", "lean", "run"]) == (b"test compiler run\n", b"")
    run(["uninstall", "4.19.0"])
    assert run(["proof"], manager.with_name("lean")) == (b"test compiler proof\n", b"")
    run(["uninstall", "4.19.0"])
    out, err = run(["install", "4.19.0", "bad/name"], status=1)
    assert out == expected and b"invalid toolchain name" in err
    assert installed.is_dir()
    print("elan offline installation tests passed" +
          (f" ({len(upstream_cases)} official CLI comparisons)" if oracle else ""))
