#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise late scheduling and a real child that is still alive at the deadline."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from package import gui, table, run

# Use the production loop with a deterministic clock crossing the 32-bit wrap.
# The first and third children end before their clock reads the deadline.
# The second child is still alive and must be terminated by the runner.
DRIVER = """
.include "wincheck.s"
.bss
tick: .skip 4
.text
GetTickCount:
    inc dword ptr [rip+tick]
    mov eax, -128
    test byte ptr [rip+tick], 1
    jnz .Lreturn
    cmp dword ptr [rip+tick], 4
    je .Llate
    sub rsp, 40
    mov rcx, [rip+wa_process]
    mov edx, 120000
    call WaitForSingleObject
    add rsp, 40
.Llate:
    mov eax, WA_TIMEOUT_MS-128
.Lreturn:
    ret

# The two native examples are outside the scope of this driver.
lean_u64_eval:
    mov eax, 22
    ret
check_six:
    mov eax, 184
    ret
"""
CHILD = """
.intel_syntax noprefix
.globl child
.bss
written: .skip 4
.section .rdata,"dr"
bytes: .byte 65,0,66,13,10
.text
child:
    and rsp, -16
    sub rsp, 64
.ifdef LIVE
    mov ecx, 240000
    call Sleep
.endif
    mov ecx, -11
    call GetStdHandle
    mov rcx, rax
    lea rdx, [rip+bytes]
    mov r8d, 5
    lea r9, [rip+written]
    mov qword ptr [rsp+32], 0
    call WriteFile
    mov ecx, 7
    call ExitProcess
"""


def test(folder):
    for name in ("done", "live"):
        path = folder / (name+".s")
        path.write_text((".equ LIVE, 1\n" if name == "live" else "") + CHILD, encoding="ascii")
        run("as", "--64", path, "-o", name+".o", cwd=folder)
        run("ld", "-m", "i386pep", "-e", "child", "-o", name+".exe", name+".o", "-lkernel32",
            cwd=folder)
    table(folder, [("already done", "done.exe", 7, b"A\0B\r\n"),
                   ("still running", "live.exe", 7, b"A\0B\r\n"),
                   ("wrong answer", "done.exe", 7, b"A\0X\r\n")])
    stub = folder / "test.s"
    stub.write_text(DRIVER, encoding="ascii")
    exe = folder / "check.exe"
    gui(exe, stub, folder)
    proc = subprocess.run([exe, "--batch"], capture_output=True, cwd=folder, timeout=600)
    data = proc.stdout
    if not (proc.returncode == 1 and b"PASS   already done\r\n" in data and
            data.count(b"FAIL ") == 3 and b"FAIL   See the failed lines" in data and
            data.count(b"TIMEOUT") == 1 and b"FAIL   still running" in data and
            b"Win32=0x000005B4  TIMEOUT\r\n" in data and
            b"FAIL   wrong answer   exit=0x00000007  Win32=0x00000000\r\n" in data):
        raise ValueError((proc.returncode, data, proc.stderr))
    print("PASS scheduling delay, tick wrap, binary pipe, timeout and wrong output")


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("requires Windows x64 and GNU Binutils")
    with tempfile.TemporaryDirectory(prefix="WinCheck test ") as tmp:
        test(Path(tmp).resolve())
