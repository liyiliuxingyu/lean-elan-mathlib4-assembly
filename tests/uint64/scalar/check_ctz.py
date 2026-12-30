#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the checked compiler for the two nonzero Batteries trailing-zero loops."""
import argparse
from pathlib import Path

from check_library import compile_one, inventory, rename, require, run, selected, source
from check_scalar import call, source as snippet, unit

HERE = Path(__file__).resolve().parent
MAX64 = (1 << 64) - 1


def example(width=64, step=1):
    word = f"uint{width}_t"
    op = f"lean_uint{width}"
    suffix = "ULL" if width == 64 else ""
    return snippet(unit(f"""{word} v_one_; {word} v_bit_; {word} v_zero_; uint8_t v_test_;
v_one_ = 1{suffix};
v_bit_ = {op}_land(v_x_, v_one_);
v_zero_ = 0{suffix};
v_test_ = {op}_dec_eq(v_bit_, v_zero_);
if (v_test_ == 0)
{{
  return v_y_;
}}
else
{{
  {word} v_quotient_; uint8_t v_step_; uint8_t v_next_;
  v_quotient_ = {op}_shift_right(v_x_, v_one_);
  v_step_ = {step};
  v_next_ = lean_uint8_add(v_y_, v_step_);
  v_x_ = v_quotient_;
  v_y_ = v_next_;
  goto _start;
}}""", (width, 8)))


def invalid():
    for before, after in (
        ("uint8_t l_fn", "uint16_t l_fn"), ("uint64_t, uint8_t", "uint64_t"),
        ("uint8_t v_y_", "uint64_t v_y_"), ("v_one_;", "v_x_;"),
        ("v_test_;", "v_bit_;"), ("v_step_;", "v_one_;"),
        ("1ULL;", "2ULL;"), ("1ULL;", "0ULL;"), ("1ULL;", "01ULL;"),
        ("1ULL;", "1;"), ("1ULL;", "1u;"), ("0ULL;", "1ULL;"),
        ("uint64_land", "uint64_lor"), ("uint64_land", "uint32_land"),
        ("v_x_, v_one_", "v_x_, v_x_"), ("v_x_, v_one_", "v_one_, v_x_"),
        ("v_bit_ =", "v_one_ ="), ("uint64_dec_eq", "uint64_dec_lt"),
        ("v_bit_, v_zero_", "v_bit_, v_one_"), ("v_bit_, v_zero_", "v_x_, v_zero_"),
        ("v_test_ = lean", "v_zero_ = lean"), ("uint8_t v_test_", "uint32_t v_test_"),
        ("if (v_test_", "if (v_bit_"), ("== 0)", "== 1)"), ("== 0)", "= = 0)"),
        ("== 0)", "!= 0)"), ("== 0)", "== 00)"), ("return v_y_", "return v_x_"),
        ("return v_y_", "return v_test_"), ("return v_y_;", "return v_y_; return v_y_;"),
        ("uint64_t v_quotient_", "uint32_t v_quotient_"), ("uint64_shift", "uint32_shift"),
        ("shift_right", "shift_left"), ("shift_right(v_x_", "shift_right(v_bit_"),
        ("shift_right(v_x_, v_one_", "shift_right(v_x_, v_zero_"),
        ("v_step_ = 1;", "v_step_ = 256;"), ("v_step_ = 1;", "v_step_ = 1ULL;"),
        ("v_step_ = 1;", "v_step_ = -1;"), ("v_step_ = 1;", "v_step_ = 01;"),
        ("uint8_add", "uint8_sub"), ("uint8_add", "uint64_add"),
        ("v_y_, v_step_", "v_y_, v_test_"), ("v_y_, v_step_", "v_y_, v_next_"),
        ("v_y_, v_step_", "v_x_, v_step_"), ("v_x_ = v_quotient_;", ""),
        ("v_x_ = v_quotient_;", "v_x_ = v_x_;"), ("v_y_ = v_next_;", ""),
        ("v_y_ = v_next_;", "v_y_ = v_step_;"), ("goto _start", "goto _other"),
        ("goto _start;", "goto _start"), ("goto _start;", "goto _start; goto _start;"),
        ("goto _start;", "return v_next_;"), ("_start:", "begin:"),
        ("v_bit_ = lean", "v_bit_ = l_helper(v_x_); v_bit_ = lean"),
        ("else\n{", "else\n{ uint8_t v_extra_;"), ("v_zero_ = 0ULL;", ""),
        ("v_quotient_ = lean", "v_next_ = lean"), ("v_one_;", "v_a_;"),
        ("uint64_t v_bit_", "uint32_t v_bit_"),
    ):
        b = example()
        require(before.encode() in b, before)
        yield b.replace(before.encode(), after.encode(), 1)
    yield example(32).replace(b"v_one_ = 1;", b"v_one_ = 1ULL;")
    yield example(8).replace(b"v_y_ = v_next_;", b"v_x_ = v_next_;")
    yield example(16).replace(b"v_quotient_;", b"v_quotient_; uint16_t v_unused_;", 1)
    yield snippet(unit("return v_y_;", (64, 8)))
    yield snippet(unit("return v_x_;"))


def expected(width, x, c, step):
    value = x % (1 << width)
    if not value:
        return 256
    # Deliberately compute by division, without the bit-mask optimization.
    while value % 2 == 0:
        value //= 2
        c += step
    return c % 256


def boundaries(top, tool, driver):
    top.mkdir()
    help_text = call(tool, "--help", cwd=top)
    require(b"lean-c-ctz" in help_text and b"256" in help_text, "help")
    bad = list(invalid())
    require(len(set(bad)) == len(bad), "duplicate negative")
    for i, data in enumerate(bad):
        for args in (["--asm"], ["--object", "Rejected"], ["--program", "Rejected"]):
            try:
                call(tool, args[0], "l_fn", "-", *args[1:], data=data, cwd=top, rc=1)
            except ValueError as err:
                raise ValueError(i, args, data[480:]) from err
            require(not list(top.iterdir()), i, "partial file")
    saved = top/"Saved"
    saved.write_bytes(b"preserve")
    for mode in ("--program", "--object"):
        call(tool, mode, "l_fn", "-", saved, cwd=top, data=example(), rc=2)
        require(saved.read_bytes() == b"preserve", mode)
    count = cases = 0
    for width in (8, 16, 32, 64):
        high = 1 << (width - 1)
        for step in (0, 1, 7, 255):
            d = top/f"W{width}K{step}"
            d.mkdir()
            data = example(width, step)
            (d/"Input.c").write_bytes(data)
            row = dict(name="l_fn", status="checked", signature=f"uint8_t(uint{width}_t,uint8_t)",
                       example_output="2")
            require(compile_one(row, d/"Input.c", d, tool, driver), d)
            original = (d/"Record.s").read_bytes()
            if step == 1:
                for other in (b"\xef\xbb\xbf"+data, data.replace(b"\n", b"\r\n"),
                              data.replace(b"v_", b"v_again_").replace(b"; ", b";\t")):
                    require(call(tool, "--asm", "l_fn", "-", cwd=d, data=other) == original, width)
                for mode, output in [("--object", "Direct.o"), ("--program", "Native.exe")]:
                    require(call(tool, mode, "l_fn", "-", "-", cwd=d, data=data)
                            == (d/output).read_bytes(), width)
            for x, c in ((0, 0), (1, MAX64), (2, 255), (high, 254), (high + 1, 1), (96, 249),
                         (high >> 1, 256), (high * 2 & MAX64, 7), (MAX64 - 1, MAX64),
                         (MAX64, 511), (high + 24, 3), ((high * 2 + 8) & MAX64, 257)):
                result = call(d/"Native.exe", str(x), str(c), cwd=d)
                require(result == f"{expected(width, x, c, step)}\n".encode(), width, x, c, result)
                cases += 1
            for args in ([], ["0"], ["1", "2", "3"], ["-1", "0"], [str(1 << 64), "1"]):
                call(d/"Native.exe", *args, cwd=d, rc=2)
            count += 1
    print(f"PASS - {count} typed loops and {cases} answers, {len(bad)} refusals in each of three modes",
          flush=True)


def suite(top, tool, driver, roots):
    rows = inventory()
    real = [r for r in rows if r["module"] == "Batteries.Data.Float.Basic"]
    cache = {}
    require(len(real) == 2, "unexpected loop inventory")
    for row, width in zip(real, (64, 32)):
        require(row["status"] == "unsupported" and row["name"].endswith("_trailingZeros")
                and row["signature"] == f"uint8_t(uint{width}_t,uint8_t)", row)
        path = source(row, roots, cache)
        row.update(status="checked", example_output="2")
        d = top/f"W{width}"
        d.mkdir()
        require(compile_one(row, path, d, tool, driver), width)
        for x, c in ((0, 0), ((1 << width) & MAX64, 255), (1 << (width-1), 255), (96, 3)):
            require(call(d/"Native.exe", str(x), str(c), cwd=d)
                    == f"{expected(width, x, c, 1)}\n".encode(), row["name"], x, c)
    (top/"Loops.c").write_bytes(selected(real))
    defines = "".join(f'#define ref{width} {row["name"]}\n' for width, row in zip((64, 32), real))
    (top/"Harness.c").write_bytes(defines.encode()+(HERE/"ctz/Compare.c").read_bytes())
    print("PASS - two unmodified Batteries functions, both object paths and checked narrowed zero")
    return real


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", type=Path)
    parser.add_argument("driver", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    parser.add_argument("--ir", action="append", type=Path, help="directory containing Batteries")
    parser.add_argument("--cc")
    parser.add_argument("--include", type=Path)
    parser.add_argument("--objcopy", default="objcopy")
    a = parser.parse_args()
    if a.cc and not (a.ir and a.include):
        parser.error("--cc requires --ir and --include")
    work = a.out.resolve()
    work.mkdir()
    tool = a.tool.resolve(strict=True)
    driver = a.driver.resolve(strict=True)
    boundaries(work/"boundaries", tool, driver)
    if a.ir:
        rows = suite(work, tool, driver, [x.resolve(strict=True) for x in a.ir])
        if a.cc:
            for name in ("Loops", "Harness"):
                run(work, [a.cc, "-O2", "-fno-ident", "-I", a.include.resolve(strict=True),
                           "-c", name+".c", "-o", name+".o"])
            aliases = rename(work, rows, a.objcopy)
            run(work, [a.cc, "Loops.o", "Harness.o", *aliases, "-o", "Compare.exe"])
            require(not run(work, [work/"Compare.exe"]), "unexpected output")
            print("PASS - 35126784 nonzero comparisons with original C, 768 guarded zero checks")
