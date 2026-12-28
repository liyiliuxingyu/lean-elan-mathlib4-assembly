#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check v5 diagnostic output independently from the unmodified verdict stream."""
import argparse
import os
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check import Part
from library_check import sample
from explain_report import report, write


def require(condition, *detail):
    if not condition:
        raise RuntimeError(detail)


def extra(folder):
    """Minimal private reader fixtures. These are never sent to official Lean."""
    p = Part(0)
    empty = p.array()
    sort = p.put(3, (1,), bytes(8))
    x = p.put(0, (1,), bytes(8))
    y = p.put(0, (3,), bytes(8))
    ty = p.put(7, (1, sort, p.put(7, (1, x, y), bytes(9))), bytes(9))
    proof = p.put(6, (1, sort, p.put(6, (1, x, x), bytes(9))), bytes(9))
    names, infos = [], []

    def add(name, make):
        k = p.name(name)
        names.append(k)
        typ, body = make(k)
        cv = p.put(0, (k, 1, typ))
        infos.append(p.put(2, (p.put(0, (cv, body, 1)),)))

    def const(key):
        return p.put(4, (key, 1), bytes(8))

    add("missingType", lambda _: (const(p.name("NotPresent")), proof))
    add("missingProof", lambda _: (ty, const(p.name("other"))))
    add("self", lambda k: (ty, const(k)))
    add("lit", lambda _: (ty, p.put(9, (p.put(0, (3,)),), bytes(8))))
    add("info", lambda _: (ty, p.put(10, (p.array(), proof), bytes(8))))

    def wrap(entries, value=proof):
        return p.put(10, (entries, value), bytes(8))

    key = p.name("borrowed")
    on = p.put(1, (), bytes([1]) + bytes(7))
    off = p.put(1, (), bytes(8))

    def flag(value=on, label=key, tail=1):
        return p.put(1, (p.put(0, (label, value)), tail))

    one = flag()
    add("flag", lambda _: (ty, wrap(one)))
    add("disabled", lambda _: (wrap(flag(off), ty), proof))
    add("nested", lambda _: (ty, wrap(one, wrap(flag(off, p.name("other")), proof))))
    wrong = p.put(6, (1, sort, p.put(6, (1, x, y), bytes(9))), bytes(9))
    add("invalidProof", lambda _: (ty, wrap(one, wrong)))
    add("missingBody", lambda _: (ty, wrap(one, const(p.name("noSuch")))))
    add("badType", lambda _: (wrap(flag(label=1), ty), proof))
    for label, entries in [
        ("badTag", p.put(0, (p.put(0, (key, on)), 1))),
        ("badTail", flag(tail=3)),
        ("twoFlags", flag(tail=one)),
        ("badPair", p.put(1, (p.put(1, (key, on)), 1))),
        ("badKey", flag(label=3)),
        ("badValue", flag(value=3)),
        ("otherType", flag(p.put(0, (), bytes(8)))),
        ("badBool", flag(p.put(1, (), bytes([2])+bytes(7)))),
        ("padding", flag(p.put(1, (), bytes(7)+bytes([1])))),
        ("field", flag(p.put(1, (1,)))),
        ("wrongSize", flag(p.put(1, (), bytes(8), size=9))),
    ]:
        add(label, lambda _, a=entries: (ty, wrap(a)))
    add("after", lambda _: (ty, proof))
    root = p.module(p.array(*names), p.array(*infos), empty, split=False)
    (folder / "More.olean").write_bytes(p.finish(root))


def verify(checker, work):
    here = work / "proof 样本"
    here.mkdir()
    env = dict(os.environ, PATH="", LEAN_PATH=str(here),
               HOME=str(work), ELAN_HOME=str(work / "none"))
    sample(here, "Leaf", proofs=[("keep", True)])
    sample(here, "Mid", ["Leaf"], [("passIt", "keep")])
    sample(here, "Root", ["Mid"], [("across", "passIt")])
    sample(here, "Absent", proofs=[("failIt", "nowhere")])
    sample(here, "Transitive", ["Absent"], [("fromHere", "failIt")])
    sample(here, "Bad", proofs=[("keep", False)])
    sample(here, "Both", ["Leaf", "Bad"], [("unclear", "keep")])
    sample(here, "FromBad", ["Bad"], [("badDep", "keep")])
    sample(here, "Mixed", proofs=[("yes", True), ("unknown", "keep"), ("no", False)])
    extra(here)
    calls = 0

    def path(stem):
        return here / (stem + ".olean")

    def run(args, code, data=b"", error=False):
        nonlocal calls
        r = subprocess.run([checker, *args], cwd=work, env=env, input=data,
                           capture_output=True, timeout=420)
        calls += 1
        require(r.returncode == code and bool(r.stderr) == error,
                args, code, r.returncode, r.stderr[:200], r.stdout[:170])
        return r

    def group(args, code, data=b""):
        plain = run(args, code, data)
        more = run(["--explain", *args], code, data)
        projected = []
        for row in more.stdout.splitlines():
            fields = row.split(b"\t")
            if fields[0] in (b"unsupported", b"rejected"):
                require(len(fields) == 5 and fields[2] in (b"type", b"proof", b"header")
                        and all(fields[3:]), fields)
                row = b"\t".join(fields[:2])
            projected.append(row+b"\n")
        require(b"".join(projected) == plain.stdout, "changed verdicts", args)
        return more.stdout

    unresolved = b"unsupported\tacross\tproof\tunresolved\tpassIt\nmodule\t1\t0\t1\t0\n"
    solved = b"checked\tacross\nmodule\t1\t1\t0\t0\n"
    require(group([path("Root"), "--all"], 1) == unresolved)
    require(group([path("Root"), "--all", "--lean-path"], 0) == solved)
    require(group([path("Root"), "--all", "Mid="+str(path("Mid")), "Leaf="+str(path("Leaf"))], 0) == solved)
    require(group([path("Root"), "--all", "Mid="+str(path("Mid"))], 1) ==
            unresolved.replace(b"passIt", b"keep"))
    require(group([path("Root"), "--closure", "--lean-path"], 0).startswith(b"unit\t0\t-\n"+solved))
    mixed = (b"checked\tyes\nunsupported\tunknown\tproof\tunresolved\tkeep\n"
             b"rejected\tno\tproof\tkernel\t-\nmodule\t3\t1\t1\t1\n")
    require(group([path("Mixed"), "--all"], 1) == mixed)
    bad = b"unsupported\tunclear\tproof\tambiguous\tkeep\nmodule\t1\t0\t1\t0\n"
    require(group([path("Both"), "--all", "--lean-path"], 1) == bad)
    require(group([path("Both"), "--all", "Leaf="+str(path("Leaf")), "Bad="+str(path("Bad"))], 1) == bad)
    closure = group([path("Transitive"), "--closure", "--lean-path"], 1)
    require(closure.count(b"\tproof\tunresolved\tnowhere\n") == 2, closure[:250])
    table = group(["--library", "--lean-path"], 1, b"Root\0Both\0FromBad\0Mixed\0Leaf\0")
    require(b"unit\t0\tRoot.olean\n"+solved in table and b"unit\t1\tBoth.olean\n"+bad in table)
    require(b"unsupported\tbadDep\tproof\tkernel\tkeep\n" in table and mixed in table)
    cases = (b"unsupported\tmissingType\ttype\tunresolved\tNotPresent\n"
             b"unsupported\tmissingProof\tproof\tunresolved\tother\n"
             b"unsupported\tself\tproof\tcircular\tself\n"
             b"unsupported\tlit\tproof\tliteral\t-\n"
             b"unsupported\tinfo\tproof\tmetadata\t-\n"
             b"checked\tflag\nchecked\tdisabled\nchecked\tnested\n"
             b"rejected\tinvalidProof\tproof\tkernel\t-\n"
             b"unsupported\tmissingBody\tproof\tunresolved\tnoSuch\n"
             b"unsupported\tbadType\ttype\tmetadata\t-\n")
    for key in (b"badTag", b"badTail", b"twoFlags", b"badPair", b"badKey", b"badValue",
                b"otherType", b"badBool", b"padding", b"field", b"wrongSize"):
        cases += b"unsupported\t" + key + b"\tproof\tmetadata\t-\n"
    cases += b"checked\tafter\nmodule\t23\t4\t18\t1\n"
    actual = group([path("More"), "--all"], 1)
    require(actual == cases, actual)
    plain = run([path("Mixed"), "--all"], 1).stdout
    result = report(BytesIO(mixed), BytesIO(plain))
    require(result[2]["unsupported", "proof", "unresolved"] == 1)
    require(result[3] == {("unresolved", "keep"): 1})
    write(work / "summary", result)
    require(report(BytesIO(table))[0][1][1] == "Both.olean")
    for altered, prior in [(b"", b""), (mixed[:-1], plain), (mixed, plain + b"x"),
                           (plain, plain), (mixed, plain.replace(b"no", b"bad")),
                           (mixed.replace(b"proof", b"bad"), plain),
                           (mixed.replace(b"kernel", b"bad"), plain),
                           (mixed.replace(b"module\t3", b"module\t4"), None),
                           (b"unit\t1\twrong.olean\n" + mixed, None), (mixed.split(b"module")[0], None)]:
        try:
            report(BytesIO(altered), BytesIO(prior) if prior is not None else None)
        except ValueError:
            pass
        else:
            raise AssertionError("incorrect diagnostic report accepted")
    stream = b"".join(str(path(k)).encode()+b"\0" for k in ("Root", "Mixed", "More"))
    loops = 65536 // len(unresolved+mixed+cases) + 2
    require(group(["--batch"], 1, stream * loops) == (unresolved+mixed+cases) * loops)
    require(group(["--batch"], 1) == b"")
    for stem, key, expected in (
            ("Root", "across", b"proof\tunresolved\tpassIt"),
            ("Both", "unclear", b"proof\tambiguous\tkeep"),
            ("Mixed", "no", b"proof\tkernel\t-"),
            ("Transitive", "fromHere", b"proof\tunresolved\tnowhere")):
        args = [path(stem), key] + (["--lean-path"] if stem in ("Both", "Transitive") else [])
        before = run(args, 1, error=True)
        after = run(["--explain", *args], 1, error=True)
        require(not before.stdout and after.stdout == b"issue\t"+expected+b"\n" and
                after.stderr == before.stderr, stem, after.stdout)
    require(not run(["--explain", path("Root"), "across", "--lean-path"], 0).stdout)
    require(not run(["--explain", path("Mixed"), "notFound"], 1, error=True).stdout)
    for args, data in [([], b""), (["--batch"], b"not-terminated"), (["--library"], b""),
                       (["--library", "--lean-path"], b"Root\0Root\0")]:
        run(["--explain", *args], 2, data, True)
    if os.name == "posix" and Path("/dev/full").exists():
        with open("/dev/full", "wb") as sink:
            r = subprocess.run([checker, "--explain", path("Root"), "across"], env=env, cwd=work,
                               stdout=sink, stderr=subprocess.PIPE, timeout=120)
            require(r.returncode == 2 and b"output error" in r.stderr)
    print("v5 diagnostics:", calls, "commands, named proofs, both lookup paths,",
          loops * 3, "streamed modules and unchanged verdicts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.scratch) as folder:
        verify(args.checker.resolve(strict=True), Path(folder).resolve())
