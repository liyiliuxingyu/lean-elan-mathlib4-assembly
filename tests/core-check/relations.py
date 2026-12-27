#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent fixtures and negative controls for indexed and arrow schemas."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess

from native import Fixture, HERE, PIN, require


class Sample(Fixture):
    def val(self, key):
        return self.ptr(self.infos["RelationTests." + key] + 8)

    def fn(self, pos, count):
        for _ in range(count):
            require(self.data[pos+7] == 5, pos)
            pos = self.ptr(pos+8)
        return pos


def build(folder, tc, leantar, stems=("RelationTests", "RelationForward")):
    folder.mkdir(parents=True, exist_ok=True)
    require(not any(folder.iterdir()), "Use an empty directory for --save")
    base = tc.parent.parent
    env = dict(os.environ, LEAN_SYSROOT=str(base), HOME=str(folder), TEMP=str(folder),
               TMP=str(folder), ELAN_HOME=str(folder/"private"),
               LEAN_PATH=os.pathsep.join((str(folder), str(base/"lib/lean"))))
    require(subprocess.check_output([tc, "--githash"], env=env, cwd=folder,
                                     timeout=60).strip() == PIN, "Lean 4.19.0 required")
    if leantar:
        require(subprocess.check_output([leantar, "--version"], env=env, cwd=folder,
                                         timeout=60).strip() == b"leantar 0.1.15")
    for stem in stems:
        shutil.copyfile(HERE/(stem+".lean"), folder/(stem+".lean"))
        subprocess.run([tc, "-j1", "-o", stem+".olean", stem+".lean"],
                       cwd=folder, env=env, timeout=90, check=True)
        if leantar:
            (folder/(stem+".trace")).write_bytes(b"12345")
            subprocess.run([leantar, stem+".ltar", stem+".trace", stem+".olean"],
                           cwd=folder, env=env, timeout=90, check=True)


def verify(exe, saved, work):
    folder = work/"关系 测试"
    shutil.copytree(saved, folder)
    module = folder/"RelationTests.olean"
    env = dict(os.environ, HOME=str(work), ELAN_HOME=str(work/"private"), PATH="",
               LEAN_PATH=str(folder))
    counts = [0, 0]
    mutations = 0

    def check(name, rc=0, forward=False, ext="olean", args=()):
        stem = "RelationForward" if forward else "RelationTests"
        key = name if forward else "RelationTests."+name
        p = subprocess.run([exe, folder/(stem+"."+ext), key, *args], env=env,
                           cwd=work, input=b"", capture_output=True, timeout=60)
        require(p.returncode == rc and not p.stdout and bool(p.stderr) == bool(rc),
                stem, name, args, mutations, p.returncode, p.stdout, p.stderr)
        if rc:
            require(p.stderr in (b"lean-cache-check: unsupported or malformed term\n",
                                 b"lean-cache-check: type or proof rejected by core\n"), p.stderr)
        counts[rc] += 1

    formats = ["olean"]
    if (folder/"RelationTests.ltar").exists():
        formats.append("ltar")
    for ext in formats:
        for name in ("self", "repeatSelf", "symm", "trans", "transport", "reduce", "zero",
                     "one", "towers", "distinct", "sameEnd", "differentEnds", "functions",
                     "mixed", "Both.forward", "Both.back", "apply", "swap", "beta",
                     "openTerms", "combine", "Combination.first", "Combination.second",
                     "Combination.third", "impossible", "point", "otherPoint", "sole", "unitBeta",
                     "acrossSelf", "acrossSymm", "acrossTrans", "acrossBeta", "acrossSame",
                     "acrossDifferent", "compound", "proofEnds", "acrossCompound",
                     "distinctApps", "acrossApps"):
            check(name, ext=ext)
        for name in ("Same", "Same.base", "Same.rec", "substitute", "unverified",
                     "viaAxiom", "notReflexivity"):
            check(name, 1, ext=ext)
        for name in ("reverse", "chained", "backward", "forwardTransport"):
            check(name, 1, True, ext)  # no accidental search in explicit mode
            check(name, 0, True, ext, ("--lean-path",))
            check(name, 0, True, ext, ("RelationTests="+str(folder/("RelationTests."+ext)),))

    # Only parse the original, freshly generated image in the test driver.
    # Each change is independent. No altered file is given to official Lean.
    f = Sample(module)

    def bad(case, at, value, size=8):
        nonlocal mutations
        edited = bytearray(f.data)
        edited[at:at+size] = int(value).to_bytes(size, "little")
        require(edited != f.data, "ineffective mutation", case, at)
        module.write_bytes(edited)
        mutations += 1
        check(case, 1)

    ix, ctor, rec = (f.val("Same"+s) for s in ("", ".base", ".rec"))
    raw_other = f.word(f.const("Other")+8)
    other_base = f.word(f.const("Other.base")+8)
    bad("self", ix+16, 3)                 # wrong parameter count
    bad("self", ix+24, 1)                 # missing index
    bad("self", ix+32, f.word(f.val("Other")+32))
    bad("self", ix+40, f.word(f.val("Other")+40))
    bad("self", ix+48, 3)
    for offset in (56, 57, 58):
        bad("self", ix+offset, 1, 1)
    bad("self", f.const("Same")+16, 1)
    index = f.descend(f.pi("Same"), 2)
    bad("self", index+16, f.word(f.descend(f.pi("Same"), 1)+16))
    bad("self", index+24, f.word(f.pi("Same")+16))
    bad("self", f.pi("Same")+40, 4, 1)
    for offset, value in ((16,raw_other), (24,3), (32,3), (40,3)):
        bad("self", ctor+offset, value)
    bad("self", ctor+48, 1, 1)
    result = f.descend(f.pi("Same.base"), 2)
    head = f.fn(result, 3)
    bad("self", head+8, raw_other)
    bad("self", head+16, 1)               # missing universe
    bad("self", result+16, f.word(f.fn(result,2)+16))
    bad("self", f.const("Same.base")+16, 1)
    # A distinct family with identical syntax cannot supply this proof.
    bad("self", f.val("self")+16, f.word(f.val("distinct")+16))
    bad("mixed", f.descend(f.body("mixed"),3)+24, f.word(f.descend(f.body("self"),1)+16))

    for offset, value in ((16,f.word(f.val("Other.rec")+16)), (24,3), (32,1), (40,1),
                          (48,1), (56,1)):
        bad("symm", rec+offset, value)
    bad("symm", rec+64, 0, 1)
    bad("symm", rec+65, 1, 1)
    rule_list = f.ptr(rec+56)
    rule = f.ptr(rule_list+8)
    bad("symm", rule_list+16, f.base+rule_list)
    bad("symm", rule+8, other_base)
    bad("symm", rule+16, 3)
    bad("symm", rule+24, f.word(rec+8))
    # The registered rule must return the minor premise, not its motive.
    last = f.descend(f.ptr(rule+24),3)
    bad("symm", last+24, f.word(index+16))
    bad("symm", f.descend(f.pi("Same.rec"),4)+16, f.word(index+16))
    levels = f.ptr(f.const("Same.rec")+16)
    bad("symm", levels+16, 1)
    bad("symm", levels+8, f.word(f.ptr(levels+16)+8))
    bad("symm", f.descend(f.pi("Same.rec"),5)+24, f.word(index+16))
    use = f.fn(f.descend(f.body("symm"),4),6)
    bad("symm", use+16, 1)
    bad("symm", use+8, f.word(f.const("Other.rec")+8))
    # For distinct variable endpoints, the neutral eliminator must not
    # reduce to the input value. This changes the proof from hz to hb.
    bad("differentEnds", f.descend(f.body("differentEnds"),8)+24,
        f.word(f.descend(f.body("self"),1)+16))
    for case in ("distinctApps", "acrossApps"):
        bad(case, f.descend(f.body(case), 9)+24, f.word(f.descend(f.body("self"), 1)+16))
    # Empty and singleton eliminators have different minor counts, K
    # flags and computation rules. Their tails must agree with the parent.
    empty, unit = f.val("VoidCase.rec"), f.val("Only.rec")
    for key, one, other in (("impossible", empty, unit), ("sole", unit, empty)):
        for field in (16, 48, 56):
            bad(key, one+field, f.word(other+field))
        bad(key, one+64, f.data[one+64] ^ 1, 1)
        bad(key, one+65, 1, 1)
        bad(key, f.ptr(one+8)+16, 1)
        bad(key, f.ptr(one+8)+24, f.word(f.ptr(other+8)+24))
    bad("point", f.val("point")+16, f.word(f.val("otherPoint")+16))
    unit_rule = f.ptr(f.ptr(unit+56)+8)
    bad("sole", unit_rule+8, f.word(f.const("Second.point")+8))
    bad("sole", unit_rule+24, f.word(rule+24))
    across = f.val("Across.rec")
    bad("acrossSelf", f.val("Across")+24, 3)
    bad("acrossSelf", f.const("Across.base")+24, f.word(f.const("Same.base")+24))
    bad("acrossSymm", across+32, 3)
    bad("acrossSymm", f.const("Across.rec")+24, f.word(f.const("Same.rec")+24))
    bad("acrossSymm", f.ptr(f.ptr(across+56)+8)+24, f.word(rule+24))
    # The heterogeneous eliminator on different endpoints must stay
    # neutral. Replacing hz by hb would be sound only after a reduction.
    bad("acrossDifferent", f.descend(f.body("acrossDifferent"),9)+24,
        f.word(f.descend(f.body("self"),1)+16))
    # Only parameter-to-parameter arrows are admitted as record fields.
    first = f.descend(f.pi("Both.mk"),2)
    arrow = f.ptr(first+16)
    bad("Both.forward", arrow+16, f.word(f.descend(f.body("self"),1)+16))
    bad("Both.forward", arrow+24, f.word(f.descend(f.body("self"),1)+16))
    bad("Both.forward", arrow+40, 4, 1)
    bad("Both.forward", first+16, f.word(f.descend(first,1)+16))
    bad("Both.forward", f.descend(f.body("Both.forward"),3)+16, 3)
    module.write_bytes(f.data)
    print(f"Relation schemas: {sum(counts)} cases, {counts[0]} accepted, "
          f"{counts[1]} rejected or unsupported, including {mutations} mutations")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("checker", type=Path)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--lean", type=Path)
    src.add_argument("--prepared", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--leantar", type=Path)
    p.add_argument("--scratch", type=Path)
    a = p.parse_args()
    if not a.lean and (a.save or a.leantar):
        p.error("--save and --leantar require --lean")
    with TemporaryDirectory(dir=a.scratch) as temp:
        here = Path(temp).resolve()
        if a.lean:
            folder = a.save.resolve() if a.save else here/"prepared"
            build(folder, a.lean.resolve(), a.leantar.resolve() if a.leantar else None)
        else:
            folder = a.prepared.resolve()
        verify(a.checker.resolve(), folder, here)
