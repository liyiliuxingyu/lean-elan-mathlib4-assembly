# SPDX-License-Identifier: Apache-2.0
"""Compare mixed-literal UInt64 expressions with upstream elaboration and evaluation."""
import itertools
from pathlib import Path
import re
import subprocess
import sys
import tempfile

OPERATORS = ("&&&", "|||", "^^^", "<<<", ">>>")
ATOMS = ("x", "y", "1", "(1 : UInt64)", "(x + 1)", "(0 - 1)",
         "(18446744073709551616 : UInt64)", "(0 - 18446744073709551618)", "(x <<< y)")
INPUTS = ((0, 0), (2, 5), (9223372036854775815, 65))
PIN = "6caaee842e9495688c1567e78c0e68dbb96942aa"


def expressions():
    for op, a, b in itertools.product(OPERATORS, ATOMS, ATOMS):
        yield f"{a} {op} {b}"
    for op, outer in itertools.product(OPERATORS, repeat=2):
        yield f"(x {op} 1) {outer} (y {op} 8)"
    for a, b, c in (("x", "y", "1"), ("1", "x", "y"), ("x", "1", "y"), ("1", "2", "3")):
        for op, outer in itertools.product(OPERATORS, repeat=2):
            yield f"{a} {op} {b} {outer} {c}"
    for prefix, (a, b), op in itertools.product(("-", "~~~"),
                                               (("x", "y"), ("1", "y"), ("x", "(1 : UInt64)")),
                                               OPERATORS):
        yield f"{prefix}{a} {op} {b}"
    # The pinned compiler can evaluate large literal subterms before converting to UInt64.
    # Test both operand orders and an inferred variable separately from a closed expression.
    large = "(18446744073709551618 : UInt64)"
    for op in ("+", "-", "*", "/", "%", *OPERATORS):
        for a, b in (("(7 : UInt64)", large), (large, "(7 : UInt64)"), ("x", large),
                     (large, "x"), (large, large)):
            yield f"{a} {op} {b}"


def name(i):
    return f"portBitCase{i}"


def declaration(i, expr):
    return f"def {name(i)} (x y : UInt64) : UInt64 := {expr}\n"


def upstream_verdicts(lean, work, cases):
    source = work / "Matrix.lean"
    source.write_text("set_option linter.unusedVariables false\n"
                      + "".join(declaration(i, expr) for i, expr in enumerate(cases)))
    proc = subprocess.run([lean, source], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    errors = {int(n) - 2 for n in re.findall(r"Matrix\.lean:(\d+):\d+: error:", proc.stdout)}
    if proc.returncode != 1 or len(errors) != 34 or not errors.issubset(range(len(cases))):
        raise RuntimeError("unexpected official diagnostic counts or source positions: " + proc.stdout[:1200])
    return errors


def native_results(work, compiler, cases, errors):
    matched = []
    asm_path = work / "native.s"
    with asm_path.open("w") as asm:
        for i, expr in enumerate(cases):
            proc = subprocess.run([compiler], input=declaration(i, expr), text=True, capture_output=True)
            if proc.returncode == 1 and not proc.stdout and proc.stderr:
                continue
            if proc.returncode or proc.stderr or not proc.stdout or i in errors:
                raise RuntimeError(f"wrong compiler verdict at {i}: {expr}")
            matched.append(i)
            # Each compiled file exports the same entry and has file-local helpers.
            asm.write(proc.stdout.replace("lean_u64_eval", name(i)).replace(".Llean_u64_", f".Lcase{i}_"))
        asm.write(".text\n.globl _start\n_start:\n")
        for i, (a, b) in itertools.product(matched, INPUTS):
            asm.write(f"mov rdi, {a}\nmov rsi, {b}\ncall {name(i)}\n"
                      "push rax\nmov rsi,rsp\nmov eax,1\nmov edi,1\nmov edx,8\nsyscall\nadd rsp,8\n")
        asm.write("xor edi,edi\nmov eax,60\nsyscall\n")
    # Require all operators with typed operands, irrespective of how far inference extends.
    typed = ("x", "y", "(1 : UInt64)")
    required = {f"{a} {op} {b}" for op, a, b in itertools.product(OPERATORS, typed, typed)}
    missing = required.difference(cases[i] for i in matched)
    if missing:
        raise RuntimeError("compiler rejected a required UInt64 expression: " + min(missing))
    obj = work / "native.o"
    exe = work / "native"
    subprocess.run(["as", "--64", "-o", obj, asm_path], check=True)
    subprocess.run(["ld", "-o", exe, obj], check=True)
    data = subprocess.check_output([exe])
    if len(data) != 8 * len(matched) * len(INPUTS):
        raise RuntimeError("incomplete ABI results")
    return matched, [int.from_bytes(data[i:i + 8], "little") for i in range(0, len(data), 8)]


def upstream_values(lean, work, cases, matched):
    src = work / "Values.lean"
    with src.open("w") as out:
        out.write("set_option linter.unusedVariables false\n")
        for i in matched:
            out.write(declaration(i, cases[i]))
        # Keep each literal list short enough for the default upstream recursion limit.
        groups = []
        for pos in range(0, len(matched), 24):
            group = f"portGroup{pos}"
            groups.append(group)
            names = ", ".join(name(i) for i in matched[pos:pos + 24])
            out.write(f"def {group} : List (UInt64 → UInt64 → UInt64) := [{names}]\n")
        out.write("def main : IO Unit := do\n  for group in [" + ", ".join(groups) + "] do\n"
                  "    for f in group do\n")
        for a, b in INPUTS:
            out.write(f"      IO.println (f {a} {b})\n")
    result = subprocess.check_output([lean, "--run", src], text=True)
    return [int(line) for line in result.splitlines()]


def main():
    compiler, lean = sys.argv[1:]
    if subprocess.check_output([lean, "--githash"], text=True).strip() != PIN:
        raise RuntimeError("expected Lean v4.19.0")
    cases = list(expressions())
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        errors = upstream_verdicts(lean, work, cases)
        matched, native = native_results(work, compiler, cases, errors)
        official = upstream_values(lean, work, cases, matched)
        if native != official:
            for pos, (actual, expected) in enumerate(zip(native, official)):
                if actual != expected:
                    raise RuntimeError(f"{cases[matched[pos // len(INPUTS)]]}: {actual} != {expected}")
            raise RuntimeError("official output length differs from native results")
    print(f"{len(cases)} bitwise expressions: both accepted {len(matched)}, "
          f"upstream-only {len(cases) - len(errors) - len(matched)}, both rejected {len(errors)}; "
          f"{len(native)} results matched")


if __name__ == "__main__":
    main()
