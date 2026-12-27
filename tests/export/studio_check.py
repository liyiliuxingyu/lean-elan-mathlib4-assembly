#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise a private Win64 dialog and converters with no Lean or LLVM on PATH."""
import argparse
import shutil
import sys
import tempfile
import ctypes as ct
from ctypes import wintypes as wt
import os
from pathlib import Path
import subprocess as sp
import time

if os.name != "nt":
    raise SystemExit("studio_check.py needs Windows x64")
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "windows"), str(ROOT / "tools")]
import builder
import object_fixture

u = ct.WinDLL("user32", use_last_error=True)
u.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
u.FindWindowExW.restype = wt.HWND
u.GetWindowThreadProcessId.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
u.GetDlgItem.argtypes = [wt.HWND, ct.c_int]
u.GetDlgItem.restype = wt.HWND
u.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT,
                                   ct.POINTER(ct.c_size_t)]
u.IsWindowEnabled.argtypes = [wt.HWND]
u.IsWindowVisible.argtypes = [wt.HWND]


def wait_for(p, probe, timeout=15):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        assert p.poll() is None, p.returncode
        result = probe()
        if result:
            return result
        time.sleep(0.03)
    raise TimeoutError(probe)


def dialog(pid):
    h = None
    while True:
        h = u.FindWindowExW(None, h, "#32770", None)
        if not h:
            return None
        owner = wt.DWORD()
        u.GetWindowThreadProcessId(h, ct.byref(owner))
        if owner.value == pid:
            assert not u.IsWindowVisible(h)
            return h


def send(h, msg, a=0, b=0):
    result = ct.c_size_t()
    if not u.SendMessageTimeoutW(h, msg, a, b, 2, 5000, ct.byref(result)):
        raise ct.WinError(ct.get_last_error())
    return result.value


def get_text(h):
    buf = ct.create_unicode_buffer(8192)
    send(h, 13, len(buf), ct.addressof(buf))
    return buf.value


def inspect_dialog(studio, folder, env, *input_path):
    p = sp.Popen([studio, "--inspect", *input_path], cwd=folder.parent, env=env,
                 stdin=sp.DEVNULL, creationflags=sp.CREATE_NO_WINDOW)
    try:
        h = wait_for(p, lambda: dialog(p.pid))

        def item(n):
            result = u.GetDlgItem(h, n)
            assert result, n
            return result

        def text(n):
            return get_text(item(n))

        def enabled(n):
            return bool(u.IsWindowEnabled(item(n)))

        def click(n):
            assert enabled(n), n
            send(h, 0x111, n, item(n))                  # WM_COMMAND / BN_CLICKED

        def toggle(n):
            send(item(n), 0xf1, 1 - send(item(n), 0xf0))  # BM_SETCHECK, BM_GETCHECK
            click(n)

        wait_for(p, lambda: u.GetDlgItem(h, 116) and text(115))
        if not input_path:
            assert not enabled(108) and not enabled(106) and not enabled(105)
            click(103)
            assert text(101).endswith("Probe.lean") and "Program.exe" in text(107)
            assert "def main" in text(114) and "Direct.obj" in text(107)
            toggle(105)
            assert "Clang" in text(107) and "Program.exe" in text(107)
            toggle(106)
            assert "Clang" in text(107) and "Program.exe" not in text(107)
            click(104)
            assert text(101).endswith("Identity.lean") and "Program.exe" not in text(107)
            assert "check_id" in text(114) and "Direct.obj" in text(107)
            for n in (109, 110, 111, 112, 113):
                assert not enabled(n)
        else:
            source = Path(input_path[0])
            assert Path(text(101)) == source and enabled(108)
            obj = source.suffix.lower() in (".o", ".obj")
            if obj:
                assert not enabled(105) and not enabled(106) and "COFF" in text(107)
            elif source.suffix.lower() == ".c":
                assert enabled(105) and "1 MiB" in text(115) and text(114).startswith("/*")
                assert text(107).startswith("C ") and "Direct.obj" in text(107)
                toggle(105)
                toggle(106)
                assert "Clang" in text(107) and "Program.exe" in text(107)
            else:
                assert "demo:" in text(114) and "手写汇编器" in text(107)
                toggle(105)
                assert "Clang" in text(107)
                toggle(105)
            if source.suffix.lower() != ".c":
                click(108)
                wait_for(p, lambda: enabled(109))
                result = Path(text(116))
                assert result.parent == folder and result.name.startswith("Build-")
                assert (result / "Program.o").read_bytes() == object_fixture.sample()
                assert enabled(111) and enabled(113) and not enabled(110) and not enabled(112)
                assert not (result / "Program.exe").exists()
                assert ("MATCH" in text(114)) == obj
                click(111)
                assert "demo:" in text(114) and "只读" in text(115)
                if not obj:
                    toggle(106)
                    assert "Program.exe" in text(107)
                click(109)
                assert "OK" in text(114) and "Program.exe" not in text(115)
                click(104)
                assert not enabled(109) and not enabled(111) and not text(116)
        send(h, 0x10)
        assert p.wait(10) == 0
    finally:
        if p.poll() is None:
            p.kill()
            p.wait(5)


def exercise(folder, binaries, release):
    examples = folder / "examples"
    examples.mkdir()
    # For preview and checkbox testing only. These two files are never compiled.
    (examples / "Probe.lean").write_bytes(b"def main := pure ()\n")
    (examples / "Identity.lean").write_bytes(b"theorem check_id : True := True.intro\n")
    for name in ("lean-object.exe", "lean-assemble.exe"):
        shutil.copyfile(binaries / name, folder / name)
    builder.build_driver(folder, True)
    if release:
        clean = folder / "Release"
        clean.mkdir()
        builder.build_studio(clean)
        for name, directory in (("LeanAsmStudio.exe", clean), ("LeanAsmBuild.exe", folder)):
            assert (directory / name).read_bytes() == (release / name).read_bytes(), name
    builder.build_studio(folder, test=True)
    studio = folder / "LeanAsmStudio.exe"
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH="", TEMP=str(folder), TMP=str(folder))

    def run(digit, src, result, status=0):
        proc = sp.run([studio, "--test", str(digit), src, folder / result],
                      cwd=folder.parent, env=env, input=b"", capture_output=True,
                      creationflags=sp.CREATE_NO_WINDOW, timeout=60)
        assert proc.returncode == status, (result, proc.returncode, status)
        return folder / result

    sample = object_fixture.sample()
    one = folder / "路径 A & 100% ! (1) ☃.ObJ"
    one.write_bytes(sample)
    restored = run(3, one, "输出 & 特殊字符")
    assert (restored / "Program.o").read_bytes() == one.read_bytes() == sample
    assert not (restored / "Program.exe").exists()
    run(3, one, restored.name, 2)
    assert (restored / "Program.o").read_bytes() == sample
    asm = restored / "Program.s"
    native = run(0, asm, "native")
    assert (native / "Program.o").read_bytes() == sample
    assert (native / "Program.s").read_bytes() == asm.read_bytes()
    again = run(0, native / "Program.o", "again")
    assert asm.read_bytes() == (again / "Program.s").read_bytes()
    for digit in (2, 3):
        missing = run(digit, asm, "missingClang" + str(digit), 1)
        assert not (missing / "Program.o").exists()
    bad = folder / "错误.s"
    bad.write_bytes(b"invalid instruction\n")
    assert not (run(0, bad, "badASM", 1) / "Program.o").exists()
    assert not run(1, studio, "wrongKind", 2).exists()
    assert not run(1, folder / "missing.lean", "missing", 2).exists()
    assert not run(4, one, "wrongMode", 2).exists()
    large = folder / "Large.C"
    large.write_bytes(b"/*" + b"0123456789\n" * 98000 + b"*/")
    inspect_dialog(studio, folder, env)
    for src in (one, asm, large):
        inspect_dialog(studio, folder, env, src)
    assert one.read_bytes() == sample and not list(folder.rglob("Program.exe"))
    print("PASS - Windows studio controls, previews, routes, no execution and no overwrite")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bin", type=Path, required=True, help="directory with both COFF converters")
    ap.add_argument("--scratch", type=Path)
    ap.add_argument("--release", type=Path, help="check both shipped EXEs against fresh builds")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
        target = Path(tmp).resolve() / "离线 & Studio"
        target.mkdir()
        exercise(target, args.bin.resolve(), args.release)
