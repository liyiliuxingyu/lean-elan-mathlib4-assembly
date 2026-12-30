#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prepare a single self-contained annotated example for the pinned Bool.xor3."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

NAME = "lp_mathlib_Bool_xor3"
MASK = 0x96
PROFILES = {
    "Windows": (1631, "d340a77157a120e62540116615d275c8a62b924072b7873532d4ea5703597b4c",
                "c2a32bf804f881fa68cb31840e98ee699714327db1478e6a88754acc7aa2015b"),
    "Linux": (208, "43a054aa97f1e3e694d40bb3df1cf057a7dffadd214ee3b04ebc420c9e8dd850",
              "ed934ee2759e8b82df65a024af25554c747c9000da09eef609a371034cf0ec1a")
}


def check(value, context):
    if not value:
        raise ValueError(context)


def digest(b):
    return sha256(b).hexdigest()


def code_ref(text):
    label = NAME + ":"
    code = text[text.index(label):].split("# -- End function", 1)[0]
    return "\n".join(v.rstrip() for v in code.splitlines() if v.strip())


def lines(image, binary, start):
    block = image.split(NAME + "\n", 1)[1].split(".endcode", 1)[0].splitlines()
    pos = [int(line[:8], 16) for line in block]
    check(len(pos) == 17 and pos[0] == start and pos[-1] == start + 36, "wrong function")
    result = []
    for i, line in enumerate(block[:-1]):
        addr, op, *args = line.split("\t")
        raw = binary[pos[i]:pos[i+1]]
        check(int(addr, 16) == pos[i] and raw and len(args) < 2, line)
        arg = args[0] if args else ""
        result.append([pos[i], raw.hex(" "), op, arg])
    return result


def trace(rows, windows, n):
    """A trace for these 16 instructions only. Input arguments are zero-extended."""
    x, y, c = (n >> 2), (n >> 1) & 1, n & 1
    regs = {"eax": None, "ecx": x if windows else None, "edx": y if windows else c,
            "r8d": c, "edi": x, "esi": y}
    alias = {"al": "eax", "cl": "ecx", "dl": "edx", "dil": "edi", "r8b": "r8d"}
    addr = {r[0]: i for i, r in enumerate(rows)}
    out = []
    zero = None
    i = 0
    while True:
        check(0 <= i < len(rows) and len(out) < 20, "invalid path")
        pos, raw, op, args = rows[i]
        a, _, b = args.partition(", ")
        dst = alias.get(a, a)
        value = int(b) if b.isdigit() else regs.get(alias.get(b, b))
        j = i + 1
        if op == "test":
            check(a == b and value is not None, args)
            zero = int(value == 0)
            desc = f"检查 {a} 的值 {value}，ZF 置为 {zero}"
        elif op in ("je", "jmp"):
            check(op == "jmp" or zero is not None, op)
            target = pos + len(bytes.fromhex(raw)) + int(a)
            check(target in addr, target)
            if op == "jmp" or zero:
                j = addr[target]
                desc = f"跳转至 0x{target:x}"
            else:
                desc = "ZF 为 0，继续执行下一条"
        elif op == "xor":
            check(a == b, args)
            zero = 1
            regs[dst] = 0
            desc = f"{a} 清零，ZF 置为 1"
        elif op in ("mov", "movzx", "cmove"):
            check(value is not None and (a != "al" or b == "1"), args)
            # Only AL will be read before EAX is completely overwritten.
            if op == "cmove" and zero == 0:
                desc = f"ZF 为 0，保留 {a} 的值 {regs[dst]}"
            else:
                regs[dst] = value
                desc = ("ZF 为 1，" if op == "cmove" else "") + f"{a} 得到 {value}"
        elif op == "ret":
            check(regs["eax"] == x ^ y ^ c == (MASK >> n) & 1, n)
            desc = f"由 AL 返回 {regs['eax']}"
        else:
            raise ValueError(op)
        out.append([i, desc, regs["eax"], regs["ecx"], regs["edx"], zero])
        if op == "ret":
            return out
        i = j


def examples(folder):
    source = (folder/"Mathlib/Data/Bool/Basic.lean").read_text("utf-8")
    c = (folder/"Windows/input.c").read_bytes()
    check(c == (folder/"Linux/input.c").read_bytes() and
          digest(c) == "f96fa00b637cec8f637c1b21eb3043f050e0ae691e91ea8b3f8eb8bc9a8c7391", "C")
    lean = source[source.index("protected def xor3"):].split("\n\n", 1)[0]
    check("xor (xor x y) c" in lean, "Lean")
    text = c.decode("utf-8").splitlines()
    first = next(i for i, s in enumerate(text) if s.startswith("LEAN_EXPORT uint8_t " + NAME + "(")
                 and not s.endswith(";"))
    last = next(i for i in range(first+1, len(text)) if text[i].startswith("LEAN_EXPORT"))
    check(first == 75, "expected line 76")
    data = dict(lean=lean, c="\n".join(text[first:last]), cHash=digest(c), symbol=NAME)
    for k, (offset, h, tiny) in PROFILES.items():
        root = folder/k
        raw = (root/"Module.o").read_bytes()
        check(digest(raw) == h and digest(raw[offset:offset+36]) == tiny, k)
        for name in ("Direct.o", "ViaText.o", "Again.o"):
            check(raw == (root/name).read_bytes(), name)
        asm = (root/"Compiler.s").read_bytes()
        fixed = (root/"Recovered.s").read_bytes()
        ops = lines(fixed.decode("ascii"), raw, offset)
        listing = code_ref(asm.decode("utf-8"))
        matches = [v.split()[0] for v in listing.splitlines()
                   if re.match(r"^\s+[a-z]", v)]
        check(matches == [x[2] for x in ops], "mnemonics or order changed")
        data[k] = dict(rows=ops, traces=[trace(ops, k == "Windows", value) for value in range(8)],
                       assembly=listing, offset=offset, size=len(raw), hash=h, compilerHash=digest(asm),
                       sourceHash=digest(fixed), compilerSize=len(asm), sourceSize=len(fixed))
    return data


def render(folder, out):
    template = Path(__file__).with_name("Fixed-Trace.html").read_text("utf-8")
    check(template.count("@@MODEL@@") == 1, "template")
    payload = json.dumps(examples(folder), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    with out.open("xb") as file:
        file.write(template.replace("@@MODEL@@", payload).encode("utf-8"))
    print("PASS 2 object formats, 16 native results, annotated trace", digest(out.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    render(args.folder, args.out)
