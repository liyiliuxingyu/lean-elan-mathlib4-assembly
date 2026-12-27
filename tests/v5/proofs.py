#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent v5 proof checks. Only the assembly tools read altered files."""
import argparse
from collections import Counter
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from check import Part
from proof_fixtures import prepare


def require(ok, *details):
    if not ok:
        raise RuntimeError(details)


class Module:
    """Find fields in the small trusted fixtures. Keys here have plain components."""
    def __init__(self, path):
        self.images = {}
        for suffix in ("", ".server", ".private"):
            p = Path(str(path)+suffix)
            data = p.read_bytes()
            base, _, root = struct.unpack_from("<QQQ", data, 80)
            self.images[p] = base, data
        names, values = self.word(root+16), self.word(root+24)
        self.info = {self.name(self.word(names+24+i*8)): self.word(values+24+i*8)
                     for i in range(self.word(names+8))}

    def where(self, addr, n):
        for path, (base, data) in self.images.items():
            if base+104 <= addr and addr+n <= base+len(data):
                return path, data, addr-base
        raise ValueError(hex(addr))

    def word(self, addr):
        _, data, off = self.where(addr, 8)
        return struct.unpack_from("<Q", data, off)[0]

    def name(self, addr):
        fields = []
        while addr != 1:
            require(len(fields) < 64, "name too long")
            v = self.word(addr+16)
            if v & 1:
                fields.append(str(v >> 1))
            else:
                n = self.word(v+8)-1
                _, data, off = self.where(v+32, n)
                fields.append(data[off:off+n].decode())
            addr = self.word(addr+8)
        return ".".join(reversed(fields))

    def value(self, name):
        return self.word(self.info[name]+8)

    def body(self, name):
        return self.word(self.value(name)+16)


def simple(folder):
    a, b, c = (Part(i) for i in range(3))
    empty = a.array()
    key = a.name("identity")
    sort = a.put(3, (1,), bytes(8))
    x = a.put(0, (1,), bytes(8))
    y = a.put(0, (3,), bytes(8))
    arrow = a.put(7, (1, x, y), bytes(9))
    ty = a.put(7, (1, sort, arrow), bytes(9))
    cv = a.put(0, (key, 1, ty))
    axi = a.put(0, (a.put(0, (cv,), b"\0"),))
    names = a.array(key)
    public = a.module(names, a.array(axi), empty)
    part = b.put(6, (1, x, x), bytes(9))
    proof = c.put(6, (1, sort, part), bytes(9))
    theorem = c.put(2, (c.put(0, (cv, proof, 1)),))
    private = c.module(names, c.array(theorem), empty)
    path = folder/"Split.olean"
    for ext, data in [("", a.finish(public)), (".server", b.finish(public)),
                      (".private", c.finish(private))]:
        Path(str(path)+ext).write_bytes(data)
    return path, part, x, y


def verify(checker, reader, work, saved=None, sdk=None):
    cases = work/"证明 fixtures"
    if saved is not None:
        shutil.copytree(saved, cases)
    else:
        cases.mkdir()
    env = dict(os.environ, HOME=str(work), ELAN_HOME=str(work/"off"), PATH="", LEAN_PATH=str(cases))
    counts = Counter()
    mutations = 0
    batches = 0

    def batch(args, code, data=b"", fail=False, environment=env):
        nonlocal batches
        p = subprocess.run([checker, *args], cwd=work, env=environment, input=data,
                           capture_output=True, timeout=240)
        require(p.returncode == code and bool(p.stderr) == fail,
                args, code, p.returncode, p.stdout[-170:], p.stderr[:170])
        batches += 1
        return p.stdout

    def run(exe, args, code, why=b"", environment=env):
        p = subprocess.run([exe, *args], cwd=work, env=environment, input=b"",
                           capture_output=True, timeout=180)
        require(p.returncode == code and (not code or why in p.stderr) and
                (bool(code) == bool(p.stderr)) and (exe != checker or not p.stdout),
                args, mutations, code, p.returncode, p.stdout[:160], p.stderr[:220])
        if exe == checker:
            counts[code] += 1
        return p.stdout

    def check(stem, name, code=0, *extra, why=b""):
        path = cases/(stem+".olean")
        run(checker, [path, name, *extra], code, why)

    def change(image, slot, new, stem, name, code=1, why=b"", inspect=False):
        nonlocal mutations
        if type(new) is int:
            new = struct.pack("<Q", new)
        path, data, off = image.where(slot, len(new))
        require(data[off:off+len(new)] != new, name, slot, "no change")
        mutations += 1
        path.write_bytes(data[:off]+new+data[off+len(new):])
        try:
            if inspect:
                out = run(reader, ["--expr", cases/(stem+".olean"), name], 0)
                require(out.startswith(b"stored-theorem\t"), out)
                out = batch([cases/(stem+".olean"), "--all"], 1)
                require(b"rejected\t"+name.encode() in out.splitlines(), out)
            check(stem, name, code, why=why)
        finally:
            path.write_bytes(data)

    path, part, x, y = simple(cases)
    image = Module(path)
    check("Split", "identity")
    item = b"checked\tidentity\nmodule\t1\t1\t0\t0\n"
    require(batch([path, "--all"], 0) == item, "successful report")
    data = str(path).encode()+b"\0"
    many = 66000 // len(data)+1
    require(batch(["--batch"], 0, data*many) == item*many, "state leaked across modules")
    require(batch(["--batch"], 1) == b"", "empty stream")
    for broken in (b"\0", data[:-1], data+b"\0"):
        batch(["--batch"], 2, broken, fail=True)
    batch(["--wrong"], 2, fail=True)
    if os.name == "posix" and Path("/dev/full").exists():
        with open("/dev/full", "wb") as out:
            p = subprocess.run([checker, path, "--all"], env=env, cwd=work,
                               stdout=out, stderr=subprocess.PIPE, timeout=60)
            require(p.returncode == 2 and b"output error" in p.stderr, "write error")
    check("Split", "absent", 1, why=b"not found")
    run(checker, [], 2, b"usage")
    run(checker, [path], 2, b"usage")
    check("Split", "identity", 2, "NoEqualsSign")
    check("Split", "identity", 2, "M="+str(path), "M="+str(path))
    # The expression below is closed and acyclic, but returns the wrong binder.
    change(image, part+24, y, "Split", "identity", why=b"rejected by core", inspect=True)
    change(image, part+24, part, "Split", "identity")
    change(image, part+24, x+1, "Split", "identity")
    change(image, part+24, part-104, "Split", "identity")
    change(image, part+24, image.images[path][0]+len(image.images[path][1]), "Split", "identity")
    change(image, part+4, b"\x30", "Split", "identity")
    change(image, part+40, b"\x04", "Split", "identity")
    change(image, image.value("identity")+16, x, "Split", "identity")
    change(image, image.value("identity")+16, 1, "Split", "identity", 2)
    change(image, image.info["identity"]+7, b"\x08", "Split", "identity", 2)
    missing = cases/"Public.olean"
    shutil.copyfile(path, missing)
    check("Public", "identity", 2)
    shutil.copyfile(str(path)+".server", str(missing)+".server")
    check("Public", "identity", 2)
    legacy = bytearray(path.read_bytes())
    legacy[5] = 2
    (cases/"Other.olean").write_bytes(legacy)
    check("Other", "identity", 2)
    check("Split", "identity")

    if saved is not None:
        # Compare stream mode to per-file reports. Flip the order and
        # repeat files so a result cannot be reused by module position.
        names = ("ChoiceProof", "RelationTests", "RecordForward", "CacheImportRoot", "PlainExample")
        catalog = []
        for stem in names:
            p = cases/(stem+".olean")
            result = batch([p, "--all"], int(stem != "PlainExample"))
            expected = [line.split(b"\t")[1] for line in run(reader, ["--list", p], 0).splitlines()
                        if line.startswith(b"stored-theorem\t")]
            lines = result.splitlines()
            require([r.split(b"\t")[1] for r in lines[:-1]] == expected, stem)
            totals = Counter(s.split(b"\t")[0] for s in lines[:-1])
            want = [len(expected), *(totals[k] for k in (b"checked", b"unsupported", b"rejected"))]
            require(lines[-1] == b"module\t"+b"\t".join(str(n).encode() for n in want), stem)
            catalog.append((str(p).encode()+b"\0", result))
        pair = catalog+list(reversed(catalog))
        require(batch(["--batch"], 1, b"".join(a for a, _ in pair)) == b"".join(b for _, b in pair),
                "combined reports")
        dep = cases/"RelationForward.olean"
        through = batch([dep, "--all", "--lean-path"], 0)
        require(through.endswith(b"module\t4\t4\t0\t0\n"), through)
        require(through == batch([dep, "--all", "RelationTests="+str(cases/"RelationTests.olean")], 0),
                "explicit mapping")
        require(batch([cases/"CacheImportRoot.olean", "--all", "--lean-path"], 0)
                .endswith(b"module\t3\t3\t0\t0\n"), "transitive report")
        def group(stem, names, code=0):
            for part in names.split():
                check(stem, stem+"."+part, code)

        group("ChoiceProof", "left right restore dependent usesPrivate")
        group("ChoiceProof", "commute distribute absorb nested branch positive")
        group("ChoiceProof", "assumed usesAssumption", 1)
        group("RecordTests", "make get beta via pair left right swap last unfold fold useIdent")
        group("RecordTests", "viaAxiom unsupported keep", 1)
        group("RelationTests", "self repeatSelf symm trans transport reduce zero one towers distinct "
              "sameEnd differentEnds functions mixed Both.forward Both.back apply swap beta openTerms "
              "combine Combination.first Combination.second Combination.third "
              "impossible point otherPoint sole unitBeta acrossSelf acrossSymm acrossTrans "
              "acrossBeta acrossSame acrossDifferent compound proofEnds acrossCompound "
              "distinctApps acrossApps")
        group("RelationTests", "viaAxiom notReflexivity unverified", 1)
        check("PlainExample", "plain")
        for stem, parent, names in (
            ("RecordForward", "RecordTests", "throughRecord throughDefinition throughConstructor throughUniverse"),
            ("RelationForward", "RelationTests", "reverse chained backward forwardTransport")):
            for name in names.split():
                check(stem, name, 1)
                check(stem, name, 0, "--lean-path")
                check(stem, name, 0, parent+"="+str(cases/(parent+".olean")))
        for name in ("direct", "transitive", "transitiveLevel"):
            key = "CacheImportRoot."+name
            check("CacheImportRoot", key, 0, "--lean-path")
            check("CacheImportRoot", key, 0, *[n+"="+str(cases/(n+".olean")) for n in
                                               ("CacheImportLeaf", "CacheImportMiddle")])
            check("CacheImportRoot", key, 1, "CacheImportLeaf="+str(cases/"CacheImportLeaf.olean"))
        choice = Module(cases/"ChoiceProof.olean")
        left, right = "ChoiceProof.left", "ChoiceProof.right"
        for target, wrong in ((left, right), (right, left)):
            change(choice, choice.value(target)+16, choice.body(wrong), "ChoiceProof", target,
                   why=b"rejected by core", inspect=True)
        change(choice, choice.value(left)+16, choice.body(right), "ChoiceProof", "ChoiceProof.restore")
        rec = Module(cases/"RecordTests.olean")
        change(rec, rec.value("RecordTests.ident")+40, b"\x00", "RecordTests", "RecordTests.useIdent")
        change(rec, rec.value("RecordTests.Wrap")+60, b"\0", "RecordTests", "RecordTests.get")
        change(rec, rec.value("RecordTests.Conj.mk")+48, b"\1", "RecordTests", "RecordTests.pair")
        rel = Module(cases/"RelationTests.olean")
        for off in range(56, 63):
            addr = rel.value("RelationTests.Same")+off
            _, data, pos = rel.where(addr, 1)
            change(rel, addr, bytes([data[pos] ^ 1]),
                   "RelationTests", "RelationTests.symm")
        for off in (64, 65):
            change(rel, rel.value("RelationTests.Same.rec")+off,
                   b"\0" if off == 64 else b"\1", "RelationTests", "RelationTests.symm")

        def val(name):
            return rel.value("RelationTests."+name)

        def cv(name):
            return rel.word(val(name)+8)

        def bad(case, slot, new):
            change(rel, slot, new, "RelationTests", "RelationTests."+case)

        for name, case in (("VoidCase", "impossible"), ("Only", "sole"), ("Across", "acrossSymm")):
            recursor = val(name+".rec")
            for base, span in ((val(name), range(56, 63)), (recursor, (64, 65))):
                for off in span:
                    _, data, pos = rel.where(base+off, 1)
                    bad(case, base+off, bytes([data[pos] ^ 1]))
            for field in (24, 32, 40, 48):
                bad(case, recursor+field, rel.word(recursor+field) ^ 2)
            bad(case, rel.word(recursor+16)+4, b"\x20")
            bad(case, cv(name+".rec")+16, 1)
            bad(case, cv(name+".rec")+24, rel.word(cv("Same.rec")+24))

        empty, unit = val("VoidCase.rec"), val("Only.rec")
        for field in (16, 56):
            bad("impossible", empty+field, rel.word(unit+field))
            bad("sole", unit+field, rel.word(empty+field))
        bad("point", val("point")+16, rel.word(val("otherPoint")+16))
        bad("acrossSelf", val("Across")+24, 3)
        bad("acrossSelf", cv("Across.base")+24, rel.word(cv("Same.base")+24))
        same_rule = rel.word(rel.word(val("Same.rec")+56)+8)
        for name, case in (("Only", "sole"), ("Across", "acrossSymm")):
            rule = rel.word(rel.word(val(name+".rec")+56)+8)
            bad(case, rule+4, b"\x28")
            bad(case, rule+8, rel.word(cv("Second.point")+8))
            bad(case, rule+16, 3)
            bad(case, rule+24, rel.word(same_rule+24))

        # Keep the same type and all ten lambda binders. Change only
        # the last body from hz (index 1) to hb (index 0).
        zero = rel.word(rel.word(rel.body("RelationTests.self")+24)+16)
        for case in ("acrossDifferent", "distinctApps", "acrossApps"):
            body = rel.body("RelationTests."+case)
            for _ in range(9):
                body = rel.word(body+24)
            change(rel, body+24, zero, "RelationTests", "RelationTests."+case,
                   why=b"rejected by core", inspect=True)
        check("ChoiceProof", left)

    if sdk is not None:
        le = dict(env, LEAN_PATH=str(sdk))
        for module, names in (("Prelude", "Eq.symm Eq.trans Eq.subst congrArg And.left And.right "
                               "eq_of_heq heq_of_eq List.brecOn.eq"),
                              ("Core", "imp_intro Iff.mp Iff.mpr id_def proof_irrel cast_eq "
                               "trivial apply_eqRec HEq.symm HEq.trans HEq.subst false_ne_true "
                               "Option.some.inj List.cons.inj Sum.inr.inj PSum.nonemptyLeft "
                               "Array.mk.inj gt_iff_lt ge_iff_le Task.pure.inj recSubsingleton")):
            for name in names.split():
                run(checker, [sdk/"Init"/(module+".olean"), name, "--lean-path"], 0, environment=le)
        order = sdk/"Init/Data/Nat/Basic.olean"
        if order.is_file():
            for name in ("Nat.le.refl", "Nat.le.step", "Nat.le_of_eq", "Nat.succ_le_iff",
                         "Nat.lt.base", "Nat.lt.step", "Nat.lt_of_succ_le", "Nat.lt_succ_of_lt"):
                run(checker, [order, name, "--lean-path"], 0, environment=le)
    print("lean-v5-check:", sum(counts.values()), "tests,", counts[0], "accepted,", counts[1],
          "rejected or unsupported,", counts[2], "input errors,", mutations, "independent changes")
    print("batch checks:", batches, "commands, including", many, "streamed roots")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checker", type=Path)
    p.add_argument("reader", type=Path)
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--prepared", type=Path)
    choice.add_argument("--toolchain", type=Path)
    p.add_argument("--sdk-lib", type=Path, help="optional copied lib/lean for Init tests")
    p.add_argument("--scratch", type=Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
        work = Path(tmp).resolve()
        if args.toolchain:
            args.prepared = work/"generated"
            prepare(args.toolchain, args.prepared)
            args.sdk_lib = args.toolchain/"lib/lean"
        verify(args.checker.resolve(), args.reader.resolve(), work, args.prepared,
               args.sdk_lib.resolve() if args.sdk_lib else None)
