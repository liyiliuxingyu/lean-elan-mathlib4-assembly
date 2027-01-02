#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise policy checks, bounds, count verification and late failures on a tiny example."""
import argparse
from pathlib import Path
import subprocess
import struct

HEADER = b"module\ttheorem\tassembly\tofficial_axioms\n"
UNIT = b"unit\t0\tA/B.olean\n"
EMPTY = b"unit\t1\tC.olean\n"
DIRECT = (UNIT + b"checked\tfree\nconditional-propext\tprop\nunsupported\tfuture\ttype\tinductive\tField\n"
          b"module\t3\t1\t1\t0\t1\n" + EMPTY + b"module\t0\t0\t0\t0\t0\n")
STRICT = (UNIT + b"checked\tfree\nunsupported\tprop\tproof\taxiom\tpropext\n"
          b"unsupported\tfuture\tproof\taxiom\tpropext\nmodule\t3\t1\t2\t0\n" + EMPTY + b"module\t0\t0\t0\t0\n")
OFFICIAL = HEADER + b"A.B\tfree\tchecked\t\nA.B\tprop\tconditional-propext\tpropext\n"
TOTAL = b"modules=2 declarations=3 checked=1 propext=1 unsupported=1\n"


def frame(d=DIRECT, s=STRICT, o=OFFICIAL):
    return struct.pack("<4sIII", b"LPR1", len(d), len(s), len(o)) + d + s + o


def wrong():
    data = frame()
    yield b""
    yield b"X" + data[1:]
    yield data[:15]
    yield data[:-1]
    yield data + b"\n"
    yield data[:4] + b"\xff"*4 + data[8:]
    yield data[:8] + b"\xff"*4 + data[12:]
    yield data[:12] + b"\xff"*4 + data[16:]
    yield frame(b"", b"", HEADER)
    for old, new in (
        (b"checked", b"rejected"), (b"free\n", b"\n"), (b"free", b"fr\x00e"),
        (b"free", b"fr\re"), (b"free", b"x"*4096), (b"A/B", b"A//B"),
        (b"prop\n", b"prop\tx\n"), (b"module\t3", b"module\t03"),
        (b"unit\t1", b"unit\t0"), (b"type", b"unknown"), (b"inductive", b"inductiv"),
        (b"module\t3", b"module\t4"), (b"\t0\t1\n", b"\t1\t1\n"),
        (b"unit\t0\t", b"unit\t999999999\t"), (b"future", b"future\t1\t2"),
        (b"module\t0\t0\t0\t0\t0\n", b"module\t0\t0\t0\t0\t0")):
        assert old in DIRECT
        yield frame(d=DIRECT.replace(old, new, 1))
    for old, new in (
        (b"\t2\t0\n", b"\t1\t0\n"), (b"free", b"Free"), (b"propext", b"Classical.choice"),
        (b"proof\taxiom", b"proof\tkernel"), (b"proof\taxiom", b"bad\taxiom"),
        (b"checked", b"unsupported"), (b"A/B", b"A/C"), (b"unit\t1", b"unit\t2")):
        yield frame(s=STRICT.replace(old, new, 1))
    for old, new in (
        (b"official_axioms", b"axioms"), (b"checked\t\n", b"checked\tpropext\n"),
        (b"propext\tpropext", b"propext\t"), (b"A.B", b"A/C"), (b"free", b"f"),
        (b"propext\tpropext", b"propext\tchoice"), (b"propext\tpropext", b"propext\tpropext\t"),
        (b"checked", b"conditional-propext")):
        yield frame(o=OFFICIAL.replace(old, new, 1))
    yield frame(o=HEADER)
    yield frame(o=OFFICIAL+b"x\n")
    yield frame(s=STRICT+b"x\n")
    yield frame(d=DIRECT+b"x\n")
    for new in (b"A/B.olean", b"../C.olean", b"/C.olean", b"C/.olean", b"C.o", b"C\\.olean"):
        yield frame(DIRECT.replace(b"C.olean", new), STRICT.replace(b"C.olean", new))
    yield frame(*(x.replace(b"prop\t", b"free\t").replace(b"\tprop\n", b"\tfree\n")
                  for x in (DIRECT, STRICT, OFFICIAL)))


def test(exe):
    exe = exe.resolve()
    def run(content, args, rc, want=b""):
        p = subprocess.run([exe, *args], input=content, capture_output=True, timeout=45)
        if (p.returncode, p.stdout, bool(p.stderr)) != (rc, want, rc != 0):
            raise ValueError((args, len(content), rc, p.returncode, p.stdout[:300], p.stderr[:100]))
    run(frame(), [], 0, TOTAL)
    for index, line in enumerate([b"A.B\tfree\tchecked", b"A.B\tprop\tconditional-propext",
                                   b"A.B\tfuture\tunsupported\ttype\tinductive\tField"]):
        run(frame(), [str(index)], 0, line+b"\n"+TOTAL)
    run(frame(), ["3"], 6)
    for args in (["-1"], ["+"], ["q"], ["123456789"], [""], ["0","1"]):
        run(frame(), args, 2)
    # Force the same slot in the spelling table. Both different keys must survive.
    seen = {}
    for i in range(65537):
        word = ("thm"+str(i)).encode()
        h = 0
        for c in word:
            h = (h*131 + c) % 65536
        if h in seen:
            first, second = seen[h], word
            break
        seen[h] = word
    collision = frame(*(x.replace(b"free",first).replace(b"future",second) for x in (DIRECT,STRICT,OFFICIAL)))
    run(collision, [], 0, TOTAL)
    run(collision.replace(second, first) if len(second)==len(first) else
        frame(*(x.replace(b"future", b"free") for x in (DIRECT,STRICT,OFFICIAL))), ["0"], 4)
    # UTF-8 names are compared byte for byte, without normalization.
    translated = frame(*(x.replace(b"free", "定理.α".encode()) for x in (DIRECT,STRICT,OFFICIAL)))
    run(translated, ["0"], 0, "A.B\t定理.α\tchecked\n".encode()+TOTAL)
    for i, data in enumerate(wrong(), 1):
        if data == frame():
            raise ValueError(("ineffective mutation", i))
        try:
            run(data, ["0"], 4)
        except ValueError as e:
            raise ValueError(("negative case", i, data[:110])) from e
    print("PASS 6 accepted, 7 argument/range and", i+1, "malformed reports")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("exe", type=Path)
    test(**vars(cli.parse_args()))
