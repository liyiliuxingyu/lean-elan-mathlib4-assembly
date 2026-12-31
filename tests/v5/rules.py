#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check dependent structure recursors, their serialized rules and consumer proofs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from history import altered, u64
from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke
import structures

PARTS = structures.PARTS
MODE = structures.MODE
NAMES = sorted("Rules." + n for n in """bits concrete dependent direct family fin first fixed guarded
    known last nested packed pair plain primitive product proofArg simple sortCase sub swapped twice""".split())
BASELINE = {"Rules." + n for n in ("fin", "sub", "primitive", "product", "simple")}
EXPECTED = "\n".join(f"'{k}' does not depend on any axioms" for k in NAMES).encode()


def spine(u, start, tag):
    result = []
    while u(start) >> 56 == tag:
        result.append(start)
        start = u(start+24)
        require(len(result) < 32, "oversized fixture telescope")
    return result, start


def inspect(img, consumer):
    """Get offsets from trusted fixtures. Do not traverse mutations in this reader."""
    u = img.word
    changes = []
    graph = {}

    def edit(label, loc, value, goal="fixed", file=img):
        patch = u64(value) if isinstance(value, int) else value
        path, data, pos = file.where(loc, len(patch))
        require(data[pos:pos+len(patch)] != patch, "empty change", label)
        changes.append((file, label, loc, patch, "Rules." + goal))

    def record(name, key):
        rec = img.value("Telescope." + name + ".rec")
        cv = u(rec+8)
        rt = u(cv+24)
        p = u(rec+24) >> 1
        entry = u(u(rec+56)+8)
        ctor = img.value(img.name(u(entry+8)))
        fields = u(entry+16) >> 1
        typ, result = spine(u, rt, 7)
        lam, body = spine(u, u(entry+24), 6)
        minor, motive = spine(u, u(typ[p+1]+16), 7)
        args, _ = spine(u, u(u(ctor+8)+24), 7)
        require(1 <= fields <= 16 and len(minor) == fields and len(args) == p+fields, name)
        require(len(typ) == p+3 and len(lam) == p+2+fields, name)
        beta = []
        while u(body) >> 56 == 5:
            arg = u(body+16)
            require(u(arg) >> 56 == 0, name)
            beta.append([img.where(body+16, 8)[2], u(arg+8) >> 1])
            body = u(body+8)
            require(len(beta) <= fields, name)
        require([x[1] for x in beta] == list(range(fields)) and u(body+8) == 2*fields+1, name)
        graph[name] = dict(parameters=p, fields=fields, binder=p+1, constructor=img.name(u(entry+8)),
                           offset=img.where(entry, 32)[2], labels=key, arguments=beta[::-1])
        return rec, cv, entry, typ, lam, minor, motive, result, args

    ch, cv, entry, typ, lam, minor, ret, result, args = record("Choice", "fixed")
    fam = record("Family", "family")
    tw = record("Twin", "swapped")
    wide = record("Wide", "last")
    guard = record("Guard", "guarded")
    pack = record("Pack", "packed")
    plain = record("Plain", "plain")
    outer = record("Outer", "nested")
    xs = u(ch+56)
    parent = u(ch+16)
    levels = u(cv+16)
    major = typ[-1]
    motive = u(typ[-3]+16)
    body = u(lam[-1]+24)
    edit("unsafe", ch+65, b"\1")
    edit("k-rule", ch+64, b"\1")
    for name, off, val in [
        ("wrong-parameters", 24, 5), ("non-nat-parameters", 24, 2), ("parameter-limit", 24, 19),
        ("indices", 32, 3), ("no-motive", 40, 1), ("two-motives", 40, 5),
        ("no-minor", 48, 1), ("two-minors", 48, 5), ("no-parent", 16, 1),
        ("no-rules", 56, 1), ("wrong-rules", 56, parent), ("other-rules", 56, u(tw[0]+56)),
        ("other-parent", 16, u(tw[0]+16))]:
        edit(name, ch+off, val)
    edit("parent-cycle", parent+16, parent)
    edit("rule-cycle", xs+16, xs)
    edit("empty-rule", xs+8, 1)
    edit("rule-tag", entry+7, b"\1")
    edit("rule-length", entry+4, b"\x18")
    edit("constructor-name", entry+8, u(tw[2]+8))
    edit("arity-zero", entry+16, 1)
    edit("arity-limit", entry+16, 35)
    edit("arity-non-nat", entry+16, 4)
    edit("arity-off-by-one", entry+16, 5)
    edit("rule-null", entry+24, 1)
    edit("rule-address", entry+24, u(entry+24)+2)
    edit("rule-result", entry+24, body)
    edit("wrong-closure", entry+24, u(tw[2]+24))
    edit("no-levels", cv+16, 1)
    edit("recursive-levels", levels+16, levels)
    edit("short-levels", levels+16, 1)
    edit("duplicate-level", levels+8, u(u(levels+16)+8))
    edit("invalid-level-name", levels+8, 1)
    edit("parent-levels", levels+16, u(fam[1]+16))
    edit("motive-level", u(motive+24)+8, 1)
    edit("motive-binder", motive+40, b"\4")
    edit("motive-domain", motive+16, u(typ[0]+16))
    edit("motive-argument", u(motive+16)+16, u(body+8))
    edit("bad-motive", typ[1]+16, u(typ[0]+16))
    edit("wrong-minor", typ[2]+16, motive)
    edit("major-domain", major+16, u(motive+16))
    edit("missing-major", typ[2]+24, result)
    edit("major-binder", major+40, b"\4")
    edit("major-argument", u(major+16)+16, u(body+16))
    edit("result-head", result+8, u(result+16))
    edit("result-argument", result+16, u(result+8))
    edit("minor-conclusion", ret+8, u(body+16))
    edit("minor-constructor", ret+16, u(body+8))
    edit("minor-missing-field", u(ret+16)+8, u(u(u(ret+16)+8)+8))
    edit("minor-last-field", u(ret+16)+16, u(ret+8))
    edit("minor-capture", minor[0]+16, u(args[1]+16))
    edit("body-capture", lam[3]+16, u(args[1]+16))
    edit("minor-function", minor[1]+16, u(args[2]+16))
    edit("body-function", lam[4]+16, u(args[2]+16))
    edit("minor-proof", minor[2]+16, u(args[3]+16))
    edit("body-proof", lam[5]+16, u(args[3]+16))
    edit("nonlambda", lam[0]+7, b"\7")
    edit("bad-lambda", lam[1]+40, b"\x7f")
    edit("lambda-cycle", lam[0]+24, lam[0])
    edit("missing-param", lam[0]+16, u(lam[1]+16))
    edit("missing-motive", lam[1]+16, u(lam[0]+16))
    edit("missing-minor", lam[2]+16, u(lam[1]+16))
    edit("missing-field", lam[-2]+24, body)
    edit("missing-application", lam[-1]+24, u(body+8))
    edit("cycle-application", body+8, body)
    edit("extra-application", body+16, body)
    edit("minor-bvar", u(u(body+8)+8)+8, u(body+16))
    edit("other-bvar", body+16, u(u(body+8)+16))
    edit("wrong-guard", guard[2]+16, 3, "guarded")
    edit("wrong-levels", fam[1]+16, levels, "family")
    edit("wrong-family", fam[2]+8, u(tw[2]+8), "family")
    edit("outer-owner", outer[0]+16, parent, "nested")
    edit("pack-count", pack[0]+24, 5, "packed")
    edit("monomorphic", plain[0]+48, 5, "plain")
    def swap(label, a, b, goal):
        # Patch both links atomically in one scratch copy. Preserve all
        # intervening bytes, including object headers.
        lo, hi = sorted((a, b))
        path, data, start = img.where(lo, hi-lo+8)
        require(0 < hi-lo < 65536 and u(lo) != u(hi), label)
        patch = u64(u(hi)) + data[start+8:start+hi-lo] + u64(u(lo))
        edit(label, lo, patch, goal)

    # Distinct permutations of same-typed fields. Replace links in the
    # application spine, never mutate the shared bvar object itself.
    for label, spec, target in [("twin", tw, "swapped"), ("wide", wide, "last")]:
        end = u(spec[4][-1]+24)
        head = u(end+8)
        left = u(head+16)
        right = u(end+16)
        require(left != right, label)
        edit(label+"-duplicate", end+16, left, target)
        edit(label+"-reverse", head+16, right, target)
        arg = u(spec[6]+16)
        edit(label+"-wrong-constructor-arg", arg+16, left, target)
        swap(label+"-permutation", head+16, end+16, target)
        swap(label+"-permuted-ctor", u(arg+8)+16, arg+16, target)

    def patch_minor(name, old, new):
        word = consumer.word
        info = consumer.value("Rules." + name)
        _, eq = spine(word, word(word(info+8)+24), 7)
        app = word(word(eq+8)+16)
        minor_arg = word(word(app+8)+16)
        fields, output = spine(word, minor_arg, 6)
        require(word(output) >> 56 == 0 and word(output+8) == old*2+1, name)
        # Find a fixture bvar with the correct new index.
        choices = [word(x+16) for x in fields] + [word(app+16)]
        if name == "known":
            choices.append(word(word(word(app+16)+8)+16))
        other = next(z for z in choices if word(z) >> 56 == 0 and word(z+8) == 2*new+1)
        edit("proof-"+name, fields[-1]+24, other, name, consumer)

    patch_minor("swapped", 1, 0)
    patch_minor("concrete", 0, 1)
    patch_minor("known", 0, 1)
    patch_minor("last", 0, 1)
    require(len({x[1] for x in changes}) == len(changes), "duplicate test")
    return graph, changes


HEADER = {"recursive-levels", "duplicate-level", "invalid-level-name", "parent-levels"}


def result(app, work, env, mode, change="", target=None, old=False):
    p = invoke(app, work, env, [mode, "Rules.olean", "--all", "--lean-path"])
    if change in HEADER:
        require((p.returncode, p.stdout, p.stderr) == (2, b"", structures.BAD_IMAGE), change, p.returncode)
        return p.stderr, "header"
    require(not p.stderr and p.returncode == int(old or bool(change)), change, p.returncode,
            p.stderr[:200], p.stdout[:160])
    *lines, last = p.stdout.decode().splitlines()
    found = {}
    counts = Counter()
    for line in lines:
        verdict, name, *why = line.split("\t")
        require(name in NAMES and name not in found, name)
        require(verdict in {"checked", "unsupported", "rejected"}, verdict)
        require(len(why) == (0 if verdict == "checked" else 3), line)
        if old:
            require(verdict == ("checked" if name in BASELINE else "unsupported"), line)
        elif not change or name == "Rules.simple":
            require(verdict == "checked", line)
        counts[verdict] += 1
        found[name] = (verdict, why)
    require(sorted(found) == NAMES, change, sorted(found))
    total = [len(NAMES), counts["checked"], counts["unsupported"], counts["rejected"]]
    if mode == MODE:
        total.append(0)
    require(last == "module\t" + "\t".join(map(str, total)), change, last)
    issue = ""
    if change:
        kind, why = found[target]
        if change.startswith("proof-"):
            require(kind == "rejected" and why == ["proof", "kernel", "-"], change, target, kind, why)
        else:
            issue = {"parent-cycle": "inductive", "motive-argument": "kernel"}.get(change, "recursor")
            require(kind == "unsupported" and why[1] == issue, change, target, kind, why)
        issue = kind + "/" + why[1]
    return p.stdout, issue


def series(checker, work, env, flag, expected):
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Rules\0")
    require((packed.returncode, packed.stderr, packed.stdout[:8]) == (0, b"", b"L4LIBV01"), "pack")
    for args, data, ctx in [(["--library", "--lean-path"], b"Rules\0", env),
                            (["--packed-library"], packed.stdout, dict(env, LEAN_PATH=""))]:
        p = invoke(checker, work, ctx, [flag, *args], data)
        rc = int(b"unsupported\t" in expected or b"rejected\t" in expected)
        require(p.returncode == rc and not p.stderr and p.stdout == b"unit\t0\tRules.olean\n" + expected,
                args, p.returncode, p.stderr[:100])


def verify(exe, previous, work, env, stress):
    telescope = Module(work / "Telescope.olean")
    rules = Module(work / "Rules.olean")
    graph, cases = inspect(telescope, rules)
    require(len(graph) == 8 and len(cases) == 89 and len(NAMES) == 23, "test size")
    export = {}
    rows = ["mode\tmutation\tname\treason\tpart\toffset\tbefore\tafter\tsha256"]
    for mode in ("--explain", MODE):
        prior = result(previous, work, env, mode, old=True)[0]
        good = result(exe, work, env, mode)[0]
        for stress_exe in stress:
            require(good == result(stress_exe, work, env, mode)[0], stress_exe)
        series(exe, work, env, mode, good)
        for name in NAMES:
            p = invoke(exe, work, env, [mode, "Rules.olean", name, "--lean-path"])
            require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stderr[:100])
        if mode == "--explain":
            export.update({"Old.tsv": prior, "New.tsv": good})
        for img, label, address, patch, key in cases:
            path, data, pos = img.where(address, len(patch))
            before = data[pos:pos + len(patch)]
            with altered(img, address, patch):
                text, issue = result(exe, work, env, mode, label, key)
                if label.endswith(("permutation", "permuted-ctor")) or label.startswith("proof-"):
                    series(exe, work, env, mode, text)
                for alternate in stress:
                    other = result(alternate, work, env, mode, label, key)
                    require(other == (text, issue), alternate, label, "cache behaviour")
            rows.append("\t".join([mode, label, key, issue, path.name, str(pos), before.hex(),
                                   patch.hex(), sha256(text).hexdigest()]))
        require(good == result(exe, work, env, mode)[0], "restore")
    for img in (telescope, rules):
        for file, (_, original) in img.images.items():
            require(file.read_bytes() == original, "changed input")
    export["Changes.tsv"] = ("\n".join(rows) + "\n").encode()
    export["Graph.json"] = (json.dumps(graph, sort_keys=True, indent=2) + "\n").encode()
    return export


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checker", type=Path)
    cli.add_argument("previous", type=Path)
    cli.add_argument("--stress", nargs=2, type=Path, default=())
    cli.add_argument("--scratch", required=True, type=Path)
    cli.add_argument("--export", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample", type=Path)
    mode.add_argument("--toolchain", type=Path)
    opt = cli.parse_args()
    root = (opt.toolchain or opt.sample).resolve(strict=True)
    tmp = opt.scratch.resolve(strict=True)
    require(not tmp.is_relative_to(root), "use scratch outside the input")
    with tempfile.TemporaryDirectory(dir=tmp) as fresh:
        work = Path(fresh).resolve()
        (work/"Init").mkdir()
        env = dict(os.environ, HOME=str(work), USERPROFILE=str(work), ELAN_HOME=str(work/"home"),
                   LEAN_NUM_THREADS="1", TMP=str(work), TEMP=str(work), TMPDIR=str(work))
        src = {"Telescope": structures.source(), "Rules": Path(__file__).with_name("Rules.lean").read_bytes()}
        for stem, data in src.items():
            (work/(stem+".lean")).write_bytes(data)
        if opt.toolchain:
            lib = root / "lib/lean"
            cc = root / "bin" / ("lean.exe" if os.name == "nt" else "lean")
            env.update(LEAN_SYSROOT=str(root), LEAN_PATH=os.pathsep.join((str(lib), str(work))),
                       PATH=str(root/"bin"))
            require(PIN in invoke(cc, work, env, ["--version"]).stdout, "unexpected Lean version")
            for stem, expected in [("Telescope", structures.EXPECTED), ("Rules", EXPECTED)]:
                compiler = subprocess.run([cc, "-j1", "-o", stem+".olean", stem+".lean"], cwd=work,
                                          stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=1800)
                require(compiler.returncode == 0 and compiler.stdout.replace(b"\r\n", b"\n").strip() == expected
                        and not compiler.stderr, compiler.stdout[:260], compiler.stderr[:260])
            oracle = EXPECTED + b"\n"
        else:
            lib = root
            for stem, data in src.items():
                require((root/(stem+".lean")).read_bytes() == data, "wrong fixture")
                for part in PARTS:
                    shutil.copyfile(root/(stem+part), work/(stem+part))
            oracle = (root/"Lean.txt").read_bytes()
            require(oracle.strip() == EXPECTED, "wrong oracle")
        for part in PARTS:
            name = "Init/Prelude"+part
            shutil.copyfile(lib/name, work/name)
        env.update(PATH="", LEAN_PATH=str(work))
        results = verify(opt.checker.resolve(strict=True), opt.previous.resolve(strict=True), work, env,
                         [p.resolve(strict=True) for p in opt.stress])
        results["Lean.txt"] = oracle
        if opt.sample:
            for name, data in results.items():
                require((root/name).read_bytes() == data, name)
        if opt.export:
            dest = opt.export
            dest.mkdir()
            (dest/"Init").mkdir()
            for stem, data in src.items():
                (dest/(stem+".lean")).write_bytes(data)
            for name, data in results.items():
                (dest/name).write_bytes(data)
            for part in PARTS:
                for stem in ["Init/Prelude", *src]:
                    name = stem + part
                    shutil.copyfile(work/name, dest/name)
    print("PASS 8 structure recursors, 23 theorems, 89 corruptions in each mode, named, mapped and packed")


if __name__ == "__main__":
    main()
