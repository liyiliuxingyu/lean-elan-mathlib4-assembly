#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check typed default arguments against real v5 data and isolated mutations."""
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
from rules import spine
import structures

PARTS = structures.PARTS
MODE = structures.MODE
BASELINE = {"Default.plain", "Default.marker"}
WRITTEN = "plain marker projection apply two build elim both carrier proof keep chain remember reverse term".split()
GENERATED = "Gate.once Relation.fixed Duo.same Chain.ab Chain.bc ByTerm.hx".split()
NAMES = sorted("Default." + n for n in WRITTEN + GENERATED)
INIT = ["Init/Prelude", "Init/Coe", "Init/Notation", "Init/Tactics"]
HELPERS = """Lean.Syntax Lean.Syntax.missing Lean.Syntax.node Lean.SourceInfo.none Lean.mkAtom
    Array.empty Array.push Lean.Name.mkStr1 Lean.Name.mkStr2 Lean.Name.mkStr3 Lean.Name.mkStr4
    Lean.Name.mkStr5 Lean.Name.mkStr6 Lean.Name.mkStr7 Lean.Name.mkStr8 Lean.Syntax.atom
    Lean.Syntax.ident String.toRawSubstring List.nil Lean.Syntax.Preresolved""".split()
ALL = ["Default." + n for n in WRITTEN + GENERATED] + HELPERS
EXPECTED = "\n".join(f"'{n}' does not depend on any axioms" for n in ALL).encode()
PINNED = ["eb693d35e9a2cb27a735981f03890fef09620737faf7781a34653d6c16e560d0","bbe8f5ff5d46353c1d20d62d9824ba8a03e270d2ae6f6ac7991ee4bf3eee9c59","1c2a241e19a971d82af4788b34f0e2f428e46b9d17b8054132c5e0d4f1bbb41a"]


def inspect(img, tac, pre):
    """The Python walker only sees trusted source fixtures, never a damaged file."""
    changes = []
    u = img.word
    t = tac.word

    def edit(label, loc, value, goal="proof", file=img):
        patch = u64(value) if isinstance(value, int) else value
        path, data, pos = file.where(loc, len(patch))
        require(data[pos:pos+len(patch)] != patch, "empty change", label)
        changes.append((file, label, loc, patch, "Default." + goal))

    def sig(key):
        return u(u(img.value("Default." + key)+8)+24)

    def args(p):
        out = []
        while u(p) >> 56 == 5:
            out.append(p)
            p = u(p+8)
            require(len(out) <= 16, "spine")
        require(u(p) >> 56 == 4, "head")
        return img.name(u(p+8)), p, out[::-1]

    # Isolated changes to the real annotation, outside the pinned provider.
    av = tac.value("autoParam")
    cv = t(av+8)
    typ, ret = spine(t, t(cv+24), 7)
    lam, var = spine(t, t(av+16), 6)
    require(len(typ) == len(lam) == 2 and t(var+8) == 3, "autoParam")
    lev = t(cv+16)
    sort = t(typ[0]+16)
    syn = t(typ[1]+16)
    for label, loc, value in [
            ("safe", av+40, b"\0"), ("no-u", cv+16, 1), ("many-u", lev+16, lev),
            ("wrong-u", t(sort+8)+8, t(cv+8)), ("level-kind", t(sort+8)+7, b"\3"),
            ("sort-zero", sort+8, 1), ("result", typ[1]+24, syn),
            ("pi-one", typ[0]+16, syn), ("pi-two", typ[1]+16, sort),
            ("lambda-one", lam[0]+16, syn), ("lambda-two", lam[1]+16, sort),
            ("syntax-level", syn+16, lev), ("syntax-source", syn+8, t(cv+8)),
            ("return-data", var+8, 1), ("return-free", var+8, 5),
            ("return-type", lam[1]+24, sort), ("cyclic", lam[0]+24, lam[0]),
            ("binder", lam[0]+40, b"\x7f"), ("function", av+16, t(cv+24)),
            ("proof-tag", lam[1]+7, b"\7"), ("pi-tag", typ[0]+7, b"\6"),
            ("malformed", lam[1]+4, b"\x28")]:
        edit("annotation-" + label, loc, value, file=tac)

    # Modify a non-structural byte in *each* provider image. The original
    # object layout still loads and unrelated theorems must remain usable.
    for path, (base, data) in pre.images.items():
        loc = base + len(data) - 1
        edit("pin-" + path.name.split(".")[-1], loc, bytes([data[-1] ^ 0x40]), file=pre)

    ax, _ = spine(u, sig("proof"), 7)
    proof_domain = u(ax[1]+16)
    head, fn, items = args(proof_domain)
    data_arg = u(items[1]+16)
    level = u(fn+16)
    require(head == "autoParam" and items[1] == proof_domain and u(level+8) == 1, "annotation")
    phrase = img.value("Default.phrase")
    cv = u(phrase+8)
    root = u(phrase+16)
    _, node, fields = args(root)
    info, name, array = [u(a+16) for a in fields]
    _, namefn, names = args(name)
    _, push, array1 = args(array)
    tail = u(array1[1]+16)
    _, _, array2 = args(tail)
    _, empty, array3 = args(u(array2[1]+16))
    _, atom, single = args(u(array2[2]+16))
    require(len(names) == 8 and len(array1) == len(array2) == 3 and len(array3) == len(single) == 1,
            "grammar")
    elem = u(array1[0]+16)
    missing = u(array1[2]+16)
    zero = u(push+16)
    for label, loc, value in [
            ("universe-nil", fn+16, 1), ("universe-tail", level+16, level),
            ("universe-cycle", level+8, level), ("arg-u", data_arg+16, level),
            ("arg-symbol", data_arg+8, u(info+8)), ("arg-self", data_arg+8, u(fn+8)),
            ("opaque", phrase+40, b"\2"), ("wrong-type", cv+24, info),
            ("wrong-type-u", u(cv+24)+16, level), ("type-is-data", cv+24, root),
            ("info-source", fields[0]+16, missing), ("fake-name", fields[1]+16, info),
            ("missing-array", fields[2]+16, elem), ("node-arity", fields[2]+8, fields[0]),
            ("app-cycle", fields[0]+8, fields[2]), ("node-cycle", array1[2]+16, root),
            ("array-cycle", array1[1]+16, array), ("array-arity", array1[2]+8, array1[0]),
            ("array-source", array1[0]+16, info), ("empty-source", array3[0]+16, info),
            ("push-zero", push+16, 1), ("empty-zero", empty+16, 1),
            ("push-kind", push+8, u(empty+8)), ("push-universe", zero+8, elem),
            ("swapped", array1[1]+16, missing), ("atom-argument", single[0]+16, info),
            ("wrong-element", array1[2]+16, info), ("atom-head", atom+8, u(namefn+8)),
            ("name-arity", names[-1]+8, names[-3]), ("name-entry", names[5]+16, elem),
            ("name-atom", names[0]+8, atom), ("name-level", namefn+16, level),
            ("unbound", phrase+16, u(items[0]+16)), ("array-head", empty+8, u(push+8)),
            ("missing-arity", missing+16, level),
            ("syntax-level", node+16, level), ("app-header", root+4, b"\x18"),
            ("wrong-body", phrase+16, name), ("literal-for-syntax", phrase+16, u(names[-1]+16))]:
        edit("data-" + label, loc, value)

    # Distinct encodings exercise all four UTF-8 lengths.
    def string(i):
        expr = u(names[i]+16)
        value = u(expr+8)
        data = u(value+8)
        require(u(data) >> 56 == 249, "literal")
        return expr, value, data

    expr, lit, s1 = string(2)
    s2, s3, s4 = [string(i)[2] for i in (1, 0, 6)]
    require([u(s+8) for s in (s1, s2, s3, s4)] == [2, 3, 4, 5], "UTF-8")
    for label, loc, value in [
            ("expr", expr+7, b"\x08"), ("lit-tag", lit+7, b"\0"),
            ("text-pointer", lit+8, 1), ("tag", s1+7, b"\xf8"), ("size", s1+8, 0),
            ("capacity", s1+16, 3), ("length", s1+24, 2), ("zero", s1+32, b"\0"),
            ("end", s1+33, b"!"), ("truncated", s1+32, b"\xc2"), ("start", s2+32, b"\x80"),
            ("overlong-two", s2+32, b"\xc1"), ("tail", s2+33, b"\xc0"),
            ("overlong-three", s3+32, b"\xe0\x80\x80"), ("surrogate", s3+32, b"\xed\xa0\x80"),
            ("overlong-four", s4+32, b"\xf0\x8f\xbf\xbf"), ("range", s4+32, b"\xf4\x90\x80\x80"),
            ("lead", s4+32, b"\xf5"), ("last", s4+35, b"\x7f")]:
        edit("utf8-" + label, loc, value)

    def walk(p, depth=0):
        require(depth < 90, "syntax depth")
        if u(p) >> 56 == 5:
            key, op, terms = args(p)
            yield key, op, terms
            for term in terms:
                yield from walk(u(term+16), depth+1)

    pairs = {k: (op, terms) for k, op, terms in walk(img.body("Default.ByTerm.hx._autoParam"))}
    ident, fields = pairs["Lean.Syntax.ident"]
    sub, txt = pairs["String.toRawSubstring"]
    nil, nil_args = pairs["List.nil"]
    for label, loc, value in [
            ("source", fields[0]+16, missing), ("raw", fields[1]+16, info),
            ("name", fields[2]+16, missing), ("nil", fields[3]+16, info),
            ("list-type", nil_args[0]+16, elem), ("list-level", nil+16, 1),
            ("substring", txt[0]+16, info), ("substring-name", sub+8, u(atom+8)),
            ("fake", ident+8, u(node+8))]:
        edit("ident-" + label, loc, value, "term")

    # Well-formed syntax cannot validate an incorrect universe, proof
    # or constructor/minor shift. These checks reach the original core.
    pi, _ = spine(u, sig("carrier"), 7)
    _, use, _ = args(u(pi[1]+16))
    edit("type-universe", use+16, level, "carrier")
    proof, result = spine(u, img.body("Default.proof"), 6)
    require(u(img.body("Default.marker")+24) == proof[1], "expected shared inner lambda")
    edit("proof-binder", proof[1]+24, u(proof[0]+16))
    edit("proof-type", proof[1]+16, u(proof[0]+16))
    keep, body = spine(u, img.body("Default.keep"), 6)
    edit("proof-result", body+16, result, "keep")
    _, rec = spine(u, img.body("Default.remember"), 6)
    fields, last = spine(u, u(u(rec+8)+16), 6)
    require(u(last+8) == 3 and u(result+8) == 1, "dependent fields")
    edit("proof-wrong-field", fields[-1]+24, result, "remember")
    rule = img.value("Default.Duo.rec")
    pi, _ = spine(u, u(u(rule+8)+24), 7)
    minor, _ = spine(u, u(pi[2]+16), 7)
    args_lam, _ = spine(u, u(u(u(rule+56)+8)+24), 6)
    edit("rule-minor", minor[2]+16, u(minor[1]+16), "elim")
    edit("rule-lambda", args_lam[-1]+16, u(args_lam[-2]+16), "elim")
    edit("rule-capture", args_lam[-1]+16, u(minor[2]+16), "elim")
    require(len(changes) == len({n for _, n, *_ in changes}), "duplicate label")
    require(len({(loc, data) for _, _, loc, data, _ in changes}) == len(changes), "duplicate edit")
    return changes


HEADER = {"utf8-tag", "utf8-size", "utf8-end"}


def result(app, work, env, mode, change="", target=None, old=False):
    p = invoke(app, work, env, [mode, "Default.olean", "--all", "--lean-path"])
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
        elif name == "Default.marker" and change in {"proof-binder", "proof-type"}:
            # These two mutations touch the lambda shared by marker and proof.
            require(verdict == "rejected" and why == ["proof", "kernel", "-"], change, line)
        elif not change or name in BASELINE:
            require(verdict == "checked", change, line)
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
        if change.startswith(("proof-", "type-")):
            phase = "type" if change.startswith("type-") else "proof"
            require(kind == "rejected" and why == [phase, "kernel", "-"], change, target, kind, why)
        else:
            if change.startswith("rule-"):
                reason = ("proof", "recursor")
            elif change.startswith(("annotation-", "pin-")) or change in {"data-universe-nil", "data-universe-tail"}:
                reason = ("type", "default-domain")
            else:
                reason = ("type", "default-data")
            require(kind == "unsupported" and tuple(why[:2]) == reason, change, target, kind, why)
        issue = kind + "/" + why[1]
    return p.stdout, issue


def series(checker, work, env, flag, expected):
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Default\0")
    require((packed.returncode, packed.stderr, packed.stdout[:8]) == (0, b"", b"L4LIBV01"), "pack")
    for args, data, ctx in [(["--library", "--lean-path"], b"Default\0", env),
                            (["--packed-library"], packed.stdout, dict(env, LEAN_PATH=""))]:
        p = invoke(checker, work, ctx, [flag, *args], data)
        rc = int(b"unsupported\t" in expected or b"rejected\t" in expected)
        require(p.returncode == rc and not p.stderr and p.stdout == b"unit\t0\tDefault.olean\n" + expected,
                args, p.returncode, p.stderr[:100])


def verify(exe, previous, work, env, stress):
    for part, expected in zip(PARTS, PINNED, strict=True):
        require(sha256((work/("Init/Prelude"+part)).read_bytes()).hexdigest() == expected, part)
    modules = [Module(work / (n + ".olean")) for n in ("Default", "Init/Tactics", "Init/Prelude")]
    cases = inspect(*modules)
    require(len(cases) == 100 and len(NAMES) == 21, "test size")
    export = {}
    rows = ["mode\tmutation\tname\treason\tpart\toffset\tbefore\tafter\tsha256"]
    for mode in ("--explain", MODE):
        prior = result(previous, work, env, mode, old=True)[0]
        good = result(exe, work, env, mode)[0]
        for stress_exe in stress:
            require(good == result(stress_exe, work, env, mode)[0], stress_exe)
        series(exe, work, env, mode, good)
        for name in NAMES:
            p = invoke(exe, work, env, [mode, "Default.olean", name, "--lean-path"])
            require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stderr[:100])
        if mode == "--explain":
            export.update({"Old.tsv": prior, "New.tsv": good})
        for img, label, address, patch, key in cases:
            path, data, pos = img.where(address, len(patch))
            before = data[pos:pos + len(patch)]
            with altered(img, address, patch):
                text, issue = result(exe, work, env, mode, label, key)
                if label in {"data-node-cycle", "rule-capture", "pin-private", "annotation-return-data",
                              "utf8-surrogate", "ident-list-type", "type-universe", "proof-wrong-field"}:
                    series(exe, work, env, mode, text)
                for alternate in stress:
                    other = result(alternate, work, env, mode, label, key)
                    require(other == (text, issue), alternate, label, "cache behaviour")
            rows.append("\t".join([mode, label, key, issue, path.relative_to(work).as_posix(), str(pos), before.hex(),
                                   patch.hex(), sha256(text).hexdigest()]))
        require(good == result(exe, work, env, mode)[0], "restore")
    for img in modules:
        for file, (_, original) in img.images.items():
            require(file.read_bytes() == original, "changed input")
    export["Changes.tsv"] = ("\n".join(rows) + "\n").encode()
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
        src = {"Default": Path(__file__).with_name("Default.lean").read_bytes()}
        for stem, data in src.items():
            (work/(stem+".lean")).write_bytes(data)
        if opt.toolchain:
            lib = root / "lib/lean"
            cc = root / "bin" / ("lean.exe" if os.name == "nt" else "lean")
            env.update(LEAN_SYSROOT=str(root), LEAN_PATH=os.pathsep.join((str(lib), str(work))),
                       PATH=str(root/"bin"))
            require(PIN in invoke(cc, work, env, ["--version"]).stdout, "unexpected Lean version")
            for stem, expected in [("Default", EXPECTED)]:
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
            for stem in INIT:
                name = stem + part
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
                for stem in [*INIT, *src]:
                    name = stem + part
                    shutil.copyfile(work/name, dest/name)
    print("PASS 21 typed defaults, 20 data primitives, 100 mutations in each mode, named, mapped and packed")


if __name__ == "__main__":
    main()
