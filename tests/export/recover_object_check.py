#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Local, small regressions for conversion in the .o -> .s direction."""
from pathlib import Path
import json
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / part) for part in ("tools", "windows", "linux")]
from assembly_export import digest
from assembly_only import ModuleArchive, ordered
from native_archive import write_member
import elf_fixture
from object_fixture import sample, SOURCE
from decoder_sections import sections
from preassemble import COFF_MARKER, SOURCE_NAME
from native_recovery_report import builder_result
from recovery_report import audit_source
from recover_coff import Coff
from recover_elf import Elf
from recover_object import identity, modules, reader
from x86_recovery import Decoder, Emitter, addrsig, cstring, identifier, literals

LIB = None
if "--llvm" in sys.argv:
    offset = sys.argv.index("--llvm")
    LIB = Path(sys.argv[offset + 1]).resolve(strict=True)
    del sys.argv[offset:offset+2]


def render(instructions, refs=()):
    fake = SimpleNamespace(decode=lambda _: instructions)
    output = Emitter(fake, "input.c")
    output.instructions(7, bytes(sum(i[1] for i in instructions)), refs,
                        lambda ref, end: "external")
    return output.finish()


class RoundTrip(unittest.TestCase):
    def test_portable_sample(self):
        raw = sample()
        self.assertEqual(list(sections(raw, "windows")), [(220, 0), (220, 27)])
        self.assertEqual(len(raw), 574)
        self.assertIn(b".Lbranch4_22", SOURCE)
        self.assertIn(b"[rip + item]", SOURCE)
        self.assertIn(b"jmp\tworker", SOURCE)
        self.assertNotIn(b".byte", SOURCE)
        self.assertEqual(list(sections(elf_fixture.sample(), "linux")), [(64, 0), (64, 27)])
        self.assertIn(b"worker@PLT", elf_fixture.SOURCE)
        self.assertIn(b"item@GOTPCREL", elf_fixture.SOURCE)

    def test_instruction_census(self):
        head = b'\t.intel_syntax noprefix\n\t.section .text$f,"xr",one_only,f\nf:\n'
        code = b"\tpush\trbx\n\t.nops 4\n\tpop\trbx\n\tret\n"
        data = b"\n\t.section .rdata\n\t.byte 0\n"
        census = audit_source(head + code + data, "Windows")
        self.assertEqual((census["functions"], census["instructions"]), (1, 4))
        for raw in (b"\t.byte 195\n", b"\t.incbin \"body\"\n", b"\t.long 0\n"):
            with self.assertRaises(ValueError):
                audit_source(head + raw, "Windows")

    def test_recovery_receipts(self):
        labels = ("recover COFF", "recover theory", "link recovered", "native Lean", "native C",
                  "native ASM", "native recovered")
        errors = ["refuse existing folder"] + ["reject invalid object " + str(i) for i in range(6)]
        tests = [dict(test=x, exit=0) for x in labels] + [dict(test=x, exit=1) for x in errors]
        data = dict(program="Probe", builder_sha256="driver", runtime_inputs=262, tests=tests,
                    exe_bytes=99, files={"Program.exe": "exe"}, normalized_coff_sha256="coff",
                    reference_sha256="expected")
        with tempfile.TemporaryDirectory() as root:
            file = Path(root) / "TESTS.json"
            file.write_text(json.dumps(data))
            self.assertEqual(builder_result(file, "Probe", "driver")["inputs"], 262)
            with self.assertRaises(ValueError):
                builder_result(file, "Probe", "other")
            for changed in (tests[:-1], tests + tests[:1], [dict(test=labels[0], exit=1)] + tests[1:]):
                file.write_text(json.dumps(dict(data, tests=changed)))
                with self.assertRaises(ValueError):
                    builder_result(file, "Probe", "driver")

    def test_label_width(self):
        src = render([(0, 6, "\tjne\t1"), (6, 1, "\tret"), (7, 2, "\tjmp\t-9")])
        self.assertIn(b".Lbranch7_0:\n\t{disp32} jne\t.Lbranch7_7", src)
        self.assertIn(b".Lbranch7_7:\n\tjmp\t.Lbranch7_0", src)
        self.assertNotIn(b".byte", src)

    def test_relocation_and_padding(self):
        src = render([(0, 5, "\tcall\t0"), (5, 7, "\tcmp\tbyte ptr [rip - 1], 1"),
                      (12, 3, "\tnop\tdword ptr [rax]")], [(1,), (7,)])
        self.assertIn(b"call\texternal", src)
        self.assertIn(b"cmp\tbyte ptr [rip + external], 1", src)
        self.assertIn(b".nops 3", src)

    def test_mid_instruction_and_unused_reference(self):
        with self.assertRaisesRegex(ValueError, "boundary"):
            render([(0, 2, "\tjmp\t-1")])
        with self.assertRaisesRegex(ValueError, "unused"):
            render([(0, 1, "\tret")], [(2,)])
        with self.assertRaisesRegex(ValueError, "misplaced"):
            render([(0, 5, "\tcall\t0")], [(2,)])
        with self.assertRaisesRegex(ValueError, "unknown"):
            render([(0, 5, "\tmov\teax, 0")], [(1,)])

    def test_strings_and_names(self):
        self.assertEqual(cstring(b"\0abc\0", 1), "abc")
        for table, off in ((b"abc", 1), (b"\0", 1), (b"\0", -1)):
            with self.assertRaises(ValueError):
                cstring(table, off)
        for name in ("bad; .byte 0", "x\ny", "a:b", ".Lbranch9_0", ".Lsec4", "a #"):
            with self.assertRaises(ValueError):
                identifier(name)
        with self.assertRaises(ValueError):
            Emitter(None, 'x"\n.c')
        self.assertEqual(list(literals(b'a"b\\c\0')), [r'	.asciz "a\"b\\c"'])
        self.assertEqual(list(literals(bytes(19))), ["\t.zero 19"])

    def test_address_significance(self):
        self.assertEqual(list(addrsig(b"\x01\x82\x01", str)),
                         ["\t.addrsig", "\t.addrsig_sym 1", "\t.addrsig_sym 130"])
        for blob in (b"\x80", b"\x80"*6 + b"\0"):
            with self.assertRaises(ValueError):
                list(addrsig(blob, str))

    def test_header_bounds(self):
        bad = struct.pack("<HHLLLHH", 0x8664, 4, 0, 180, 1, 0, 0) + bytes(182)
        with self.assertRaisesRegex(ValueError, "string table"):
            Coff(bad)
        with self.assertRaises(ValueError):
            Elf(b"\x7fELF" + bytes(60))

    def test_timestamp_only(self):
        obj = b"\x64\x86" + bytes(61)
        self.assertEqual(identity(obj, obj[:4]+b"abcd"+obj[8:], "windows"), obj)
        for data in (obj[:-1], obj+b"\0", obj[:8]+b"x"+obj[9:]):
            with self.assertRaises(ValueError):
                identity(obj, data, "windows")
        elf = b"\x7fELF\x02\x01\x01\0"+bytes(8)+b"\x01\0\x3e\0"+bytes(64)
        with self.assertRaises(ValueError):
            identity(elf, elf[:-1]+b"x", "linux")

    def test_threaded_member_lifetimes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "modules.zip"
            files = {str(i): bytes([i])*8193 for i in range(32)}
            with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as output:
                for name, blob in files.items():
                    output.writestr(name, blob)
            with ModuleArchive(path) as archive:
                names = list(files)*32
                for name, blob in zip(names, ordered(names, 4, archive.read), strict=True):
                    self.assertEqual(files[name], blob)
                self.assertEqual(files["0"], archive.read("0"))

    def test_archive_order_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "programs").mkdir()
            (folder / "programs/Leanc.o").write_bytes(b"xyz")
            lib = folder / "libLeanAsm.a"
            with lib.open("wb") as f:
                f.write(b"!<arch>\n")
                write_member(f, "", b"ix")
                write_member(f, "m000000.o", b"abc")
                write_member(f, "m000001.o", b"defg")
            rows = [("A", "", "", "m000000.o", "", digest(b"abc")),
                    ("Leanc", "", "", "programs/Leanc.o", "", digest(b"xyz")),
                    ("B", "", "", "m000001.o", "", digest(b"defg"))]
            self.assertEqual([b for _, b in modules(folder, rows)], [b"abc", b"xyz", b"defg"])
            with self.assertRaisesRegex(ValueError, "trailing"):
                list(modules(folder, rows[:-1]))
            with self.assertRaisesRegex(ValueError, "wrong ar"):
                list(modules(folder, rows[::-1]))
            (folder / "programs/Leanc.o").write_bytes(b"xyZ")
            with self.assertRaisesRegex(ValueError, "changed"):
                list(modules(folder, rows))

    @unittest.skipUnless(LIB, "supply --llvm for real LLVM code generation")
    def test_real_objects(self):
        for platform in ("windows", "linux"):
            with self.subTest(target=platform):
                win = platform == "windows"
                prefix = (COFF_MARKER if win else b"") + b"\t.intel_syntax noprefix\n" + SOURCE_NAME
                section = ('.def test_fn; .scl 2; .type 32; .endef\n'
                           '.section .text$test_fn,"xr",one_only,test_fn' if win
                           else '.section .text.test_fn,"ax",@progbits\n.type test_fn,@function')
                after = ('.section .bss$flag,"bw",one_only,flag' if win else
                         '.size test_fn, .-test_fn\n.type flag,@object\n.section .bss.flag,"aw",@nobits')
                text = (section + "\n.globl test_fn\n.p2align 4\ntest_fn:\n"
                        "cmp byte ptr [rip + flag], 3\n{disp32} jne .Lstop\n"
                        "call other\n.Lstop:\nret\n" + after + "\nflag:\n.zero 1\n"
                        + ("" if win else '.size flag,1\n.section .note.GNU-stack,"",@progbits\n')
                        + ".addrsig\n.addrsig_sym flag\n")
                decoder = Decoder(LIB, platform)
                try:
                    if win:
                        self.assertEqual(sample(), decoder.assemble(SOURCE))
                    else:
                        self.assertEqual(elf_fixture.sample(), decoder.assemble(elf_fixture.SOURCE))
                    original = decoder.assemble(prefix + text.encode())
                    code, counts = reader(platform)(original, decoder)
                    self.assertEqual(original, decoder.assemble(code))
                    self.assertEqual((counts["instructions"], counts["text_relocations"]), (4, 2))
                    self.assertIn(b"{disp32} jne", code)
                    self.assertNotIn(b".incbin", code)
                    self.assertIn(b"call\tother", code)
                    with self.assertRaises(ValueError):
                        reader(platform)(original[:-1], decoder)
                finally:
                    decoder.close()


if __name__ == "__main__":
    unittest.main()
