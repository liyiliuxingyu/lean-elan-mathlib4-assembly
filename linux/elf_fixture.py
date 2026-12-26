#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Small LLVM-style x86-64 ELF object and expected assembly for offline checks."""
from pathlib import Path
from struct import pack
import sys

SOURCE = b'''\t.intel_syntax noprefix
\t.file\t"input.c"

\t.section .text.demo,"ax",@progbits
\t.p2align 4
.Lsec3:
\t.globl demo
\t.type demo,@function
demo:
\t.size demo,27
\ttest\trdi, rdi
\tje\t.Lbranch3_16
\tmov\trax, qword ptr [rip + item@GOTPCREL]
\tlea\tr8, [rdi + 4*rax + 16]
\tjmp\tworker@PLT
.Lbranch3_16:
\tpxor\txmm0, xmm0
\tret

\t.type note,@object
\t.section .rodata.note,"a",@progbits
.Lsec5:
note:
\t.size note,9
\t.asciz "Lean ELF"

\t.section .note.GNU-stack,"",@progbits
.Lsec6:
\t.addrsig
\t.addrsig_sym worker
'''


def sample():
    strings = (b"\0.text\0worker\0.rela.text.demo\0item\0.note.GNU-stack\0.llvm_addrsig\0"
               b".rodata.note\0input.c\0.strtab\0.symtab\0")

    def header(name, kind, flags, offset, size, alignment, link=0, info=0, width=0):
        return pack("<LL4Q2L2Q", strings.index(name+b"\0"), kind, flags, 0, offset, size,
                    link, info, alignment, width)

    def symbol(name, info, section, size=0):
        return pack("<LBBHQQ", strings.index(name+b"\0"), info, 0, section, 0, size)

    return b"".join([
        pack("<16s2HL3QL6H", b"\x7fELF\x02\x01\x01", 1, 62, 1, 0, 0, 400, 0, 64, 0, 0, 64, 9, 1),
        bytes.fromhex("4885ff 7411 488b0500000000 4c8d448710 e900000000 660fefc0 c3"),
        b"Lean ELF\0", bytes(4), bytes(24), symbol(b"input.c", 4, 0xfff1),
        symbol(b"note", 1, 5, 9), symbol(b"demo", 18, 3, 27),
        symbol(b"item", 16, 0), symbol(b"worker", 16, 0),
        pack("<QIIq", 8, 42, 4, -4), pack("<QIIq", 18, 4, 5, -4),
        b"\x05", strings, b"\0", bytes(64),
        header(b".strtab", 3, 0, 297, len(strings), 1),
        header(b".text", 1, 6, 64, 0, 4),
        header(b".text.demo", 1, 6, 64, 27, 16),
        header(b".rela.text.demo", 4, 64, 248, 48, 8, 8, 3, 24),
        header(b".rodata.note", 1, 2, 91, 9, 1),
        header(b".note.GNU-stack", 1, 0, 100, 0, 1),
        header(b".llvm_addrsig", 0x6fff4c03, 0x80000000, 296, 1, 1, 8),
        header(b".symtab", 2, 0, 104, 144, 8, 1, 3, 24),
    ])


if __name__ == "__main__":
    for name, data in (("Demo.o", sample()), ("Demo.s", SOURCE)):
        with (Path(sys.argv[1]) / name).open("xb") as f:
            f.write(data)
