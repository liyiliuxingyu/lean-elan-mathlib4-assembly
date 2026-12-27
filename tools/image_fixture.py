# SPDX-License-Identifier: Apache-2.0
"""Independent expected fixed-layout text for the two existing Demo.o fixtures."""


def reference(raw, coff):
    start = 220 if coff else 64
    end = start + 27
    reg = "rcx" if coff else "rdi"
    source = [".image64 COFF" if coff else ".image64 ELF"]

    def data(begin, stop):
        for pos in range(begin, stop, 32):
            source.append(f"{pos:08x}\t.hex {raw[pos:min(pos+32, stop)].hex()}")

    data(0, start)
    source.append(f"{start:08x}\t.code " + ("00000004\t# .text$x" if coff else "00000003\t# .text.demo"))
    load = "REL32" if coff else "REX_GOTPCRELX"
    branch = "REL32" if coff else "PLT32"
    source.extend([
        f"{start:08x}\ttest\t{reg}, {reg}",
        f"{start+3:08x}\tje\t17",
        f"{start+5:08x}\tmov\trax, qword ptr [rip]\t# fixup {start+8:08x} {load} item",
        f"{start+12:08x}\tlea\tr8, [{reg} + 4*rax + 16]",
        f"{start+17:08x}\t{{disp32}} jmp\t0\t# fixup {start+18:08x} {branch} worker",
        f"{start+22:08x}\tpxor\txmm0, xmm0",
        f"{start+26:08x}\tret",
        f"{end:08x}\t.endcode",
    ])
    data(end, len(raw))
    source.append(f"{len(raw):08x}\t.end")
    return ("\n".join(source) + "\n").encode("ascii")
