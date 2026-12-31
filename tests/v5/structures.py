#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and validate real dependent records and check their telescopes and projections."""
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

PARTS = (".olean", ".olean.server", ".olean.private")
MODE = "--with-propext"
NAMES = """Choice.steady Family.ok Guard.ok Guard.unique Outer.fixed Pack.ok Plain.proof
           both family fields guard identity independent inst iota make many marker mix nest
           outer pack pair plain rebuild same take twin unpack""".split()
NAMES = sorted("Telescope." + x for x in NAMES)
EXPECTED = "\n".join(f"'{k}' does not depend on any axioms" for k in NAMES).encode()
HEADER = {"cycle-levels", "non-name", "duplicate-level", "missing-structure"}
KERNEL = {"wrong-projection", "out-of-range", "projection-type", "projection-argument",
          "wrong-iota", "wrong-proof", "eta-first", "eta-last", "eta-middle", "eta-swapped",
          "foreign-subject", "foreign-family"}
BAD_IMAGE = b"lean-v5-check: bad input, incomplete module or incompatible Lean version\n"


def source():
    return Path(__file__).with_name("Telescope.lean").read_bytes()


def inspect(img):
    """Take offsets from the trusted synthetic fixture, never from corrupted input."""
    u = img.word
    ch = img.value("Telescope.Choice")
    mk = img.value("Telescope.Choice.mk")
    fam = img.value("Telescope.Family")
    guard = img.value("Telescope.Guard")
    tw = img.value("Telescope.Twin")

    def cv(t):
        return u(img.value("Telescope." + t) + 8)

    def key(t):
        return u(cv(t) + 8)

    def chain(t):
        cur = u(cv(t) + 24)
        out = []
        while u(cur) >> 56 == 7:
            out.append(cur)
            cur = u(cur + 24)
            require(len(out) < 25, "fixture parameters")
        return out, cur

    def projection(t):
        v = img.body("Telescope." + t)
        for _ in range(9):
            if u(v) >> 56 == 11:
                return v
            require(u(v) >> 56 == 6, t)
            v = u(v + 24)
        raise ValueError(t)

    def loc(addr):
        file, _, pos = img.where(addr, 8)
        return [file.name, pos]

    def describe(t):
        xs, head = chain(t + ".mk")
        info = img.value("Telescope." + t)
        ctor = img.value("Telescope." + t + ".mk")
        params, fields = u(info+16) >> 1, u(ctor+40) >> 1
        require(len(xs) == params + fields, t)
        return dict(name=t, params=params, fields=fields, pi=[loc(a) for a in xs],
                    domains=[loc(u(a+16)) for a in xs], result=loc(head), info=loc(info), constructor=loc(ctor))

    graph = [describe(k) for k in ("Choice", "Family", "Pack", "Twin", "Plain", "Outer", "Guard", "Shadow", "Wide")]
    ca, sa = chain("Choice")
    a, result = chain("Choice.mk")
    b, rt = chain("Family.mk")
    g, gr = chain("Guard.mk")
    d, dr = chain("Twin.mk")
    p, pr = chain("Plain.mk")
    z, _ = chain("Outer.mk")
    head = u(result + 8)
    require(len(a) == 4 and len(b) == 6 and len(g) == 5 and u(head + 8) == key("Choice"), "spines")
    ul = u(cv("Choice") + 16)
    uv = u(cv("Family") + 16)
    args = u(head + 16)
    famhead = u(u(rt+8)+8)
    fargs = u(famhead + 16)
    ca0 = u(a[0] + 16)
    proj = projection("Choice.steady")
    final = projection("Family.ok")
    twin = projection("Twin.y")
    rule = projection("Guard.ok")
    alpha = u(a[1]+16)
    require([u(v+16) for v in (proj, final, twin, rule)] == [5, 7, 3, 1], "projection ids")
    require(u(key("Choice"))>>56 in [1, 2], "family name")
    cases = []

    def add(label, addr, v, target="identity"):
        data = u64(v) if isinstance(v, int) else v
        file, raw, off = img.where(addr, len(data))
        require(raw[off:off+len(data)] != data, label, "not changed")
        cases.append((label, addr, data, "Telescope." + target))

    for i, (name, value) in enumerate((("recursive", 1), ("unsafe", 1), ("impredicative", 1),
                                       ("k", 1), ("no-projection", 0), ("no-eta", 0), ("no-large-elim", 0))):
        add(name, ch+56+i, bytes([value]))
    add("index", ch+24, 3)
    add("nested", ch+48, 3)
    add("mutual", ch+32, u(tw+32))
    add("empty", ch+40, 1)
    add("multiple-ctors", ch+40, uv)
    add("unrelated-ctor", ch+40, u(tw+40))
    add("even-params", ch+16, 2)
    add("too-many-params", ch+16, 19)
    add("mismatched-ctor", mk+16, key("Twin"))
    add("bad-index", mk+24, 3)
    add("bad-params", mk+32, 5)
    add("unsafe-ctor", mk+48, b"\x01")
    add("even-fields", mk+40, 6)
    add("no-fields", mk+40, 1)
    add("miss-field", mk+40, 5)
    add("extra-field", mk+40, 9)
    add("too-many-fields", mk+40, 35)
    add("unrelated-levels", cv("Choice.mk")+16, uv)
    add("missing-levels", cv("Choice")+16, 1)
    add("cycle-levels", ul+16, ul)
    add("level-arity", args+16, args)
    add("missing-level", head+16, 1)
    add("wrong-level", args+8, 1)
    add("non-name", ul+8, 1)
    add("duplicate-level", uv+8, u(u(uv+16)+8), "family")
    add("swapped-level", fargs+8, u(u(fargs+16)+8), "family")
    add("pi-flags", a[2]+40, b"\x04")
    add("wrong-width", a[2]+4, b"\x28")
    add("wrong-arity", a[2]+6, b"\x02")
    add("missing-parameter", a[0]+16, alpha)
    add("wrong-result-name", result+8, u(dr+8))
    add("shared-reference", head+8, key("Twin"), "take")
    add("wrong-result-domain", result+16, alpha)
    add("reordered-result", rt+16, u(u(rt+8)+16), "family")
    add("binder-is-term", a[2]+16, alpha)
    add("loose-parameter", a[1]+16, u(result+16))
    add("field-not-type", a[3]+16, alpha)
    add("higher-field-level", a[3]+16, ca0)
    add("universe-collapse", ca[0]+24, u(p[0]+16))
    add("prop-data-field", g[3]+16, ca0, "guard")
    add("sort-not-a-proof", g[3]+16, u(p[0]+16), "guard")
    add("recursive-field", a[1]+16, u(z[1]+16))
    add("field-cycle", a[2]+16, a[2])
    add("mutual-fields", a[1]+16, u(chain("outer")[0][1]+16))
    add("ill-scoped-domain", d[1]+16, u(dr+16), "twin")
    add("missing-structure", cv("Choice")+24, 1)
    add("wrong-projection", proj+16, 3, "Choice.steady")
    add("out-of-range", proj+16, 7, "Choice.steady")
    add("unboxed-index", proj+16, 4, "Choice.steady")
    add("unknown-index", proj+16, 33, "Choice.steady")
    add("projection-other-record", proj+8, key("Twin"), "Choice.steady")
    add("projection-cycle", proj+24, proj, "Choice.steady")
    add("projection-type", final+16, 5, "Family.ok")
    add("projection-argument", final+24, u(result+16), "Family.ok")
    add("wrong-iota", twin+16, 1, "twin")
    add("wrong-proof", rule+16, 3, "Guard.ok")
    add("eta-first", projection("Twin.x")+16, 3, "fields")
    add("eta-last", projection("Wide.f15")+16, 29, "many")
    add("eta-middle", projection("Wide.f7")+16, 11, "many")
    add("eta-swapped", projection("Shadow.x")+16, 3, "same")
    add("foreign-subject", projection("Shadow.y")+8, key("Twin"), "mix")
    add("foreign-family", projection("Twin.y")+8, key("Shadow"), "mix")
    add("specialized-ctor", u(fargs+16)+8, u(fargs+8), "both")
    add("specialized-field", a[3]+16, ca0, "inst")
    add("wide-field", chain("Wide.mk")[0][16]+16, alpha, "many")
    require(len(cases) == len({t[0] for t in cases}), "variant ids")
    sample = projection("Family.ok")
    proof = {"key": "Telescope.Family.ok", "node": loc(sample),
             "tag": u(sample) >> 56, "index": u(sample+16) >> 1,
             "address": f"0x{sample:x}", "bytes": ""}
    _, contents, offset = img.where(sample, 40)
    proof["bytes"] = contents[offset:offset+40].hex(" ")
    return {"records": graph, "projection": proof}, cases

def result(app, work, env, mode, change="", target=None, old=False):
    p = invoke(app, work, env, [mode, "Telescope.olean", "--all", "--lean-path"])
    if change in HEADER:
        require((p.returncode, p.stdout, p.stderr) == (2, b"", BAD_IMAGE), change, p.returncode)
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
            require(verdict == ("checked" if name == "Telescope.marker" else "unsupported"), line)
        elif not change or name == "Telescope.marker":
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
        issue = "inductive"
        if change in KERNEL:
            issue = "kernel"
        elif change in {"field-cycle", "projection-cycle"}:
            issue = "expression-limit"
        elif change in {"unboxed-index", "unknown-index"}:
            issue = "expression"
        kind, why = found[target]
        dependency = {"foreign-subject": "Telescope.Shadow.y", "foreign-family": "Telescope.Twin.y"}
        rejected = issue == "kernel" and change not in dependency
        require(kind == ("rejected" if rejected else "unsupported"), change, target, found[target])
        if change in dependency:
            require(why == ["type", "kernel", dependency[change]], change, why)
        if rejected:
            require(why == ["proof", "kernel", "-"], change, why)
        require(why[1] == issue, change, why)
    return p.stdout, issue


def verify(exe, previous, work, env, stress):
    img = Module(work / "Telescope.olean")
    graph, cases = inspect(img)
    require(len(graph["records"]) == 9 and len(cases) == 72 and len(NAMES) == 29, "test size")
    packed = invoke(exe, work, env, ["--pack-library", "--lean-path"], b"Telescope\0")
    require((packed.returncode, packed.stderr, packed.stdout[:8]) == (0, b"", b"L4LIBV01"), "pack")
    export = {}
    rows = ["mode\tmutation\tname\treason\tpart\toffset\tbefore\tafter\tsha256"]
    for mode in ("--explain", MODE):
        prior = result(previous, work, env, mode, old=True)[0]
        good = result(exe, work, env, mode)[0]
        for stress_exe in stress:
            require(good == result(stress_exe, work, env, mode)[0], stress_exe)
        for args, data, ctx in [(["--library", "--lean-path"], b"Telescope\0", env),
                                (["--packed-library"], packed.stdout, dict(env, LEAN_PATH=""))]:
            p = invoke(exe, work, ctx, [mode, *args], data)
            require(p.returncode == 0 and not p.stderr and p.stdout == b"unit\t0\tTelescope.olean\n" + good,
                    args, p.returncode, p.stderr[:100])
        for name in NAMES:
            p = invoke(exe, work, env, [mode, "Telescope.olean", name, "--lean-path"])
            require((p.returncode, p.stdout, p.stderr) == (0, b"", b""), name, p.stderr[:100])
        if mode == "--explain":
            export.update({"Old.tsv": prior, "New.tsv": good})
        for label, address, patch, key in cases:
            path, data, pos = img.where(address, len(patch))
            before = data[pos:pos + len(patch)]
            with altered(img, address, patch):
                text, issue = result(exe, work, env, mode, label, key)
                for alternate in stress:
                    other = result(alternate, work, env, mode, label, key)
                    require(other == (text, issue), alternate, label, "cache behaviour")
            rows.append("\t".join([mode, label, key, issue, path.name, str(pos), before.hex(),
                                   patch.hex(), sha256(text).hexdigest()]))
        require(good == result(exe, work, env, mode)[0], "restore")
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
        generated = source()
        (work/"Telescope.lean").write_bytes(generated)
        if opt.toolchain:
            lib = root / "lib/lean"
            cc = root / "bin" / ("lean.exe" if os.name == "nt" else "lean")
            env.update(LEAN_SYSROOT=str(root), LEAN_PATH=str(lib))
            require(PIN in invoke(cc, work, env, ["--version"]).stdout, "unexpected Lean version")
            compiler = subprocess.run([cc, "-j1", "-o", "Telescope.olean", "Telescope.lean"], cwd=work,
                                      stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=1800)
            require(compiler.returncode == 0 and compiler.stdout.replace(b"\r\n", b"\n").strip() == EXPECTED and not compiler.stderr,
                    compiler.stdout[:260], compiler.stderr[:260])
            oracle = EXPECTED + b"\n"
        else:
            lib = root
            require((root/"Telescope.lean").read_bytes() == generated, "wrong fixture")
            oracle = (root/"Lean.txt").read_bytes()
            require(oracle.strip() == EXPECTED, "wrong oracle")
            for part in PARTS:
                shutil.copyfile(root/("Telescope"+part), work/("Telescope"+part))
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
            (dest/"Telescope.lean").write_bytes(generated)
            for name, data in results.items():
                (dest/name).write_bytes(data)
            for part in PARTS:
                for stem in ("Telescope", "Init/Prelude"):
                    name = stem + part
                    shutil.copyfile(work/name, dest/name)
    print("PASS 9 records, 29 clean theorems, 72 corruptions in each mode, named, mapped and packed")


if __name__ == "__main__":
    main()
