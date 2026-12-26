# SPDX-License-Identifier: Apache-2.0
"""Tiny deterministic LLVM-style AMD64 COFF file for the offline Win7 tests."""
from struct import pack

# One COMDAT, an internal jump, a RIP-relative load, SIB, an external jump,
# an XMM instruction and the address-significance table. No code is executed.
CODE = bytes.fromhex("4885c9 7411 488b0500000000 4c8d448110 e900000000 660fefc0 c3")
SOURCE = b'''\t.def\t@feat.00;
\t.scl\t3;
\t.type\t0;
\t.endef
\t.globl\t@feat.00
@feat.00 = 0
\t.intel_syntax noprefix
\t.file\t"input.c"

\t.def demo; .scl 2; .type 32; .endef
\t.section .text$x,"xr",one_only,demo
\t.globl demo
\t.p2align 4
.Lsec4:
demo:
\ttest\trcx, rcx
\tje\t.Lbranch4_22
\tmov\trax, qword ptr [rip + item]
\tlea\tr8, [rcx + 4*rax + 16]
\tjmp\tworker
.Lbranch4_22:
\tpxor\txmm0, xmm0
\tret
\t.addrsig
\t.addrsig_sym worker
'''


def sample():
    def section(name, flags, offset, size=0, relocs=0):
        return pack("<8s4I2IHHI", name, 0, 0, size, offset, offset+size if relocs else 0, 0,
                    relocs, 0, flags)

    def symbol(name, index=0, kind=2, aux=0, typ=0):
        return pack("<8sIhHBB", name, 0, index, typ, kind, aux)

    def pair(name, index, size=0, refs=0, checksum=0, selection=0):
        return (symbol(name, index, 3, 1) +
                pack("<IHHIHBBH", size, refs, 0, checksum, index, selection, 0, 0))

    return b"".join([
        pack("<HHIIIHH", 0x8664, 5, 0, 268, 16, 0, 0),
        section(b".text", 0x60300020, 220),
        section(b".data", 0xc0300040, 220),
        section(b".bss", 0xc0300080, 0),
        section(b".text$x", 0x60501020, 220, len(CODE), 2),
        section(b"/4", 0x100800, 267, 1),
        CODE, pack("<IIHIIHB", 8, 12, 4, 18, 13, 4, 13),
        pair(b".text", 1), pair(b".data", 2), pair(b".bss", 3),
        pair(b".text$x", 4, len(CODE), 2, 0x7dbc5079, 1), symbol(b"demo", 4, typ=32),
        pair(pack("<II", 0, 4), 5, 1, checksum=0x7eb17cbd),
        symbol(b"@feat.00", -1, 3), symbol(b"item"), symbol(b"worker"),
        symbol(b".file", -2, 103, 1), pack("<18s", b"input.c"),
        pack("<I", 18), b".llvm_addrsig\0",
    ])
