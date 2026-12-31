# SPDX-License-Identifier: Apache-2.0
"""Independent expected fixed-layout text for the two existing Demo.o fixtures."""


def reference(raw, coff, typed=False):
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
    if typed:
        source[0] = source[0].replace(".image64", ".reloc64")
        if coff:
            records = {8: "00000008 0000000c REL32\t# item",
                       18: "00000012 0000000d REL32\t# worker"}
            for pos in (247, 257):
                source.append(f"{pos:08x}\t.reloc 00000004 " + records[raw[pos]])
            end = 267
        else:
            data(end, 248)
            source.extend([
                "000000f8\t.reloc 00000003 00000008 00000004 fffffffffffffffc REX_GOTPCRELX\t# item",
                "00000110\t.reloc 00000003 00000012 00000005 fffffffffffffffc PLT32\t# worker",
            ])
            end = 296
    data(end, len(raw))
    source.append(f"{len(raw):08x}\t.end")
    return ("\n".join(source) + "\n").encode("ascii")


def vector_sample():
    """COFF data only for disassembly, never linked or executed."""
    from struct import pack

    rows = [
        ("674901c3", "addr32 add\tr11, rax"),
        ("660f38dd542400", "{disp8} aesenclast\txmm2, xmmword ptr [rsp]"),
        ("620175c6effc", "{evex} vpxord\tzmm31 {k6} {z}, zmm17, zmm28"),
        ("62a1d503efcf", "{evex} vpxorq\txmm17 {k3}, xmm21, xmm23"),
        ("6201dd2afb44ac80", "{evex} vpsubq\tymm24 {k2}, ymm4, ymmword ptr [r12 + 4*r13 - 4096]"),
        ("62c17d486f4d7f", "{evex} vmovdqa32\tzmm17, zmmword ptr [r13 + 8128]"),
        ("62c17d486f8d00200000", "{evex} vmovdqa32\tzmm17, zmmword ptr [r13 + 8192]"),
        ("62417f4b7fbb3f000000", "{evex} vmovdqu8\tzmmword ptr [r11 + 63] {k3}, zmm31"),
        ("6272fd48594b80", "{evex} vpbroadcastq\tzmm9, qword ptr [rbx - 1024]"),
        ("6291954073d615", "{evex} vpsrlq\tzmm29, zmm30, 21"),
        ("62c1fd086e5001", "{evex} {load} vmovq\txmm18, qword ptr [r8 + 8]"),
        ("62c1fd087e79ff", "{evex} {store} vmovq\tqword ptr [r9 - 8], xmm23"),
        ("8fc878c2cd1b", "vprotd\txmm1, xmm13, 27"),
        ("c443fbf0da03", "rorx\tr11, r10, 3"),
        ("dff4", "fcomip\tst, st(4)"),
        ("c3", "ret"),
    ]
    code = bytes.fromhex("".join(h for h, _ in rows))
    end = 60 + len(code)
    raw = (pack("<HHIIIHH", 0x8664, 1, 0, end, 1, 0, 0)
           + pack("<8sIIIIIIHHI", b".text", 0, 0, len(code), 60, 0, 0, 0, 0, 0x60500020)
           + code + pack("<8sIhHBBI", b"vector", 0, 1, 0x20, 2, 0, 4))
    lines = [".image64 COFF", "00000000\t.hex " + raw[:32].hex(),
             "00000020\t.hex " + raw[32:60].hex(), "0000003c\t.code 00000001\t# .text"]
    pos = 60
    for op, instruction in rows:
        lines.append(f"{pos:08x}\t{instruction}")
        pos += len(op) // 2
    lines.extend([f"{end:08x}\t.endcode", f"{end:08x}\t.hex {raw[end:].hex()}",
                  f"{len(raw):08x}\t.end"])
    return raw, ("\n".join(lines) + "\n").encode("ascii")


def write_vectors(folder):
    raw, expected = vector_sample()
    (folder / "Vector.obj").write_bytes(raw)
    (folder / "Vector.s").write_bytes(expected)


if __name__ == "__main__":
    from pathlib import Path
    import sys

    write_vectors(Path(sys.argv[1]))
