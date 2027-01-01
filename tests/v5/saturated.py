#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test saturated term depths with fresh Lean data and isolated mutations."""
import argparse
from collections import Counter
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from depth_fixture import GROUPS, source
from history import altered, u64
from proof_fixtures import PIN
from proofs import Module, require
from rigid import invoke
from rules import spine
import structures

PARTS = structures.PARTS
MODE = structures.MODE
INIT = ["Init/Prelude"]
NAMES = sorted("Depth." + group + str(n) for group, nn in GROUPS.items() for n in nn)
EXPECTED = "\n".join(f"'{name}' does not depend on any axioms" for name in NAMES).encode()
BOUNDARY = {"bind208","bind209","bind218","proof203","proof207","proof212","share8","arrow210"}
BASELINE = {"plain","bind76","bind77","arrow76"}


def mutations(img):
    """Only follow verified pointers from our original, locally generated input."""
    u = img.word
    cases = []
    def body(k):
        args, value = spine(u, img.body("Depth."+k), 6)
        return args, value

    def edit(label, goal, link, replacement):
        require(u(link) != replacement, label)
        cases.append((label, "Depth."+goal, link, u64(replacement)))

    simple, y = body("plain")
    require(len(simple)==2 and u(y)>>56==0 and u(y+8)==1,"zero")
    args, x = body("wrong81")
    require(len(args)==4 and u(x)>>56==0 and u(x+8)==3,"one")
    edit("wrong-local","wrong81",args[-1]+24,y)
    # Each change points at y : q instead of x : p, inside a well-shaped
    # application in an independently type-checked proof.
    for n in (73,77,79,98,150):
        key=f"proof{n}"
        args, out = body(key)
        require(len(args)==4, key)
        for hop in range(n+1):
            require(u(out)>>56==5,key)
            if hop in {0,1,n//2,n-1,n}:
                edit(f"{key}-arg-{hop}",key,out+16,y)
            out=u(out+16)
        require(out==x,key)
    for name in ("wrong81","wrong149","wrong202","proof73","proof98","proof150"):
        # Put another closed and perfectly well-formed proof under the wrong declaration.
        edit("signature-"+name,name,img.value("Depth."+name)+16,img.body("Depth.plain"))
    # A shared suffix can be reached from several roots. Keep each distinct
    # on-disk change only once, and check all affected declarations together.
    unique = {}
    for change in cases:
        unique.setdefault(change[2:],change)
    return list(unique.values())


def classify(name, old=False):
    key = name.removeprefix("Depth.")
    if old and key not in BASELINE:
        if key.startswith("arrow"):
            return ["unsupported","type","kernel","Depth.B"+key[5:]]
        if key.startswith("share"):
            return ["unsupported","type","kernel","Depth.branch0"]
        return ["rejected","proof" if key.startswith("proof") else "type","kernel","-"]
    if not old and key in BOUNDARY:
        detail = {"arrow210":"Depth.B210","share8":"Depth.branch8"}.get(key,"-")
        return ["unsupported","proof" if key.startswith("proof") else "type","kernel-limit",detail]
    return ["checked"]


def result(exe, work, env, mode, old=False, mutant=""):
    p = invoke(exe, work, env, [mode, "Depth.olean", "--all", "--lean-path"])
    require(not p.stderr and p.returncode == 1, p.returncode, p.stderr[:192])
    *lines, last = p.stdout.decode().splitlines()
    found = {}
    counts = Counter()
    for line in lines:
        verdict, name, *why = line.split("\t")
        require(name in NAMES and name not in found, line)
        actual = [verdict,*why]
        expected = classify(name, old)
        if mutant and actual != expected:
            require(actual == ["rejected","proof","kernel","-"] and expected[0] in ("checked","unsupported"),
                    mutant,line,expected)
        else:
            require(actual == expected, line, expected)
        counts[verdict] += 1
        found[name] = actual
    require(sorted(found)==NAMES, "missing or extra rows")
    if mutant:
        require(found[mutant]==["rejected","proof","kernel","-"], mutant,found[mutant])
    total = [len(NAMES),counts["checked"],counts["unsupported"],counts["rejected"]]
    if mode == MODE:
        total.append(0)
    require(last=="module\t"+"\t".join(map(str,total)), last,total)
    return p.stdout


def series(checker, work, env, flag, expected):
    packed = invoke(checker, work, env, ["--pack-library", "--lean-path"], b"Depth\0")
    require((packed.returncode, packed.stderr, packed.stdout[:8]) == (0, b"", b"L4LIBV01"), "pack")
    for args, data, ctx in [(["--library", "--lean-path"], b"Depth\0", env),
                            (["--packed-library"], packed.stdout, dict(env, LEAN_PATH=""))]:
        p = invoke(checker, work, ctx, [flag, *args], data)
        rc = int(b"unsupported\t" in expected or b"rejected\t" in expected)
        require(p.returncode == rc and not p.stderr and p.stdout == b"unit\t0\tDepth.olean\n" + expected,
                args, p.returncode, p.stderr[:100])


def verify(exe, previous, work, env, stress):
    img = Module(work / "Depth.olean")
    cases = mutations(img)
    require(len(NAMES)==36 and len(cases)==24,"test size",len(cases))
    export = {}
    rows = ["mode\tmutation\tname\treason\tpart\toffset\tbefore\tafter\tsha256"]
    for mode in ("--explain", MODE):
        prior = result(previous,work,env,mode,old=True)
        good = result(exe,work,env,mode)
        for other in stress:
            require(good==result(other,work,env,mode),other)
        series(exe,work,env,mode,good)
        for name in NAMES:
            p = invoke(exe,work,env,[mode,"Depth.olean",name,"--lean-path"])
            expected = classify(name)
            if len(expected)==1:
                require((p.returncode,p.stdout,p.stderr)==(0,b"",b""),name)
            else:
                text = ("issue\t"+"\t".join(expected[1:])+"\n").encode()
                require((p.returncode,p.stdout,p.stderr)==(1,text,b"lean-v5-check: unsupported or malformed term\n"),
                        name,p.returncode,p.stdout,p.stderr)
        if mode=="--explain":
            export.update({"Old.tsv":prior,"New.tsv":good})
        for label, key, address, patch in cases:
            path,data,pos = img.where(address,len(patch))
            before = data[pos:pos+len(patch)]
            with altered(img,address,patch):
                text = result(exe,work,env,mode,mutant=key)
                if label in {"wrong-local","proof150-arg-0","signature-wrong202"}:
                    series(exe,work,env,mode,text)
                for other in stress:
                    require(text==result(other,work,env,mode,mutant=key),other,label)
            rows.append("\t".join([mode,label,key,"rejected/kernel",path.relative_to(work).as_posix(),str(pos),
                                   before.hex(),patch.hex(),sha256(text).hexdigest()]))
        require(good==result(exe,work,env,mode),"restore")
    for file, (_, original) in img.images.items():
        require(file.read_bytes()==original, "changed input")
    export["Changes.tsv"] = ("\n".join(rows)+"\n").encode()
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
        src = {"Depth": source()}
        for stem, data in src.items():
            (work/(stem+".lean")).write_bytes(data)
        if opt.toolchain:
            lib = root / "lib/lean"
            cc = root / "bin" / ("lean.exe" if os.name == "nt" else "lean")
            env.update(LEAN_SYSROOT=str(root), LEAN_PATH=os.pathsep.join((str(lib), str(work))),
                       PATH=str(root/"bin"))
            require(PIN in invoke(cc, work, env, ["--version"]).stdout, "unexpected Lean version")
            for stem, expected in [("Depth", EXPECTED)]:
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
    count = (len(results["Changes.tsv"].splitlines())-1)//2
    print("PASS 36 depth cases, 28 checked, 8 limits,",count,"mutations per mode, named, mapped and packed")


if __name__ == "__main__":
    main()
