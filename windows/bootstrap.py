#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a stand-alone Windows source kit from a trusted GNU build and the pinned suite."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

import elan_rebuild as elan
import lean_rebuild as lean
from tool_images import HEADER, HERE, NAME, digest, invoke, require

KIT = "LeanAsm-Bootstrap"
SUITE = "92359120cfa03bf91321f5de5678bc6bdcce691e134d0b6e0d9e21e81b70145b"
SEEDS = ("lean-assemble", "lean-object", "lean-link")
GROUPS = (lean, elan)
ROOT = HERE.parent


def dos(text):
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("ascii")


def inventory(archive, group):
    prefix = "LeanAsm/" + group.NAME + "/"
    name = prefix + group.LIST
    items = {}
    for line in archive.read(name).decode("ascii").splitlines():
        stamp, key = line.split("  ")
        require(key not in items, key)
        items[lean.safe(key)] = stamp
    require(set(items) == {k[len(prefix):] for k in archive.namelist()
                           if k.startswith(prefix) and k != name}, group.NAME)
    if group is lean:
        lean.validate_inventory(items)
    else:
        elan.validate({k: h for k, h in items.items() if k != group.EXE})
    return items


def inputs(archive, listings):
    for group in GROUPS:
        count = files = 0
        for name, stamp in sorted(listings[group.NAME].items()):
            if name.endswith(".exe"):
                continue
            require(not name.lower().endswith((".obj", ".exe", ".o", ".a", ".dll")), name)
            if name.lower().endswith(".lib"):
                require(name.startswith("LICENSES/") and name.endswith("/COPYING.LIB"), name)
            key = group.NAME + "/" + name
            data = archive.read("LeanAsm/" + key)
            require(digest(data) == stamp, key)
            files += 1
            count += name.endswith(".s")
            yield "Inputs/" + key, data
        require((files, count) == ((12415, 12326) if group is lean else (1613, 785)), group.NAME)


def examples(archive, work):
    files = {}
    for suffix in ("", ".server", ".private"):
        key = "Init/Prelude.olean" + suffix
        data = archive.read("LeanAsm/Lean-4.39/lib/lean/" + key)
        files["Example/" + key] = data
        (work/key).parent.mkdir(exist_ok=True)
        (work/key).write_bytes(data)
    for name in ("LICENSE", "LICENSES"):
        files["Lean-" + name + ".txt"] = archive.read("LeanAsm/Lean-4.39/LICENSES/Lean/" + name)
    meta = lean.profile()["products"]
    progs = {name+".exe": meta[name+".exe"] for name in lean.GROUPS.values()}
    libs = {k: h for k, h in meta.items() if "/" in k}
    files["Expected/Lean.txt"] = dos("LeanAsm Windows x64 / SHA-256 MATCH\n" +
                                     "".join(h + "  " + k + "\n" for k, h in {**libs, **progs}.items()))
    files["Expected/Elan.txt"] = elan.report()
    # The reference compilers are used only at packaging time.
    ref = work/"versions"
    ref.mkdir()
    env = dict(os.environ, LEAN_PATH=str(work), LEAN_SYSROOT=str(work/"empty"),
               ELAN_HOME=str(work/"empty-elan"), LEAN_NUM_THREADS="1",
               PATH=str(Path(os.environ["SystemRoot"])/"System32"), TEMP=str(work), TMP=str(work))
    for kind, directory, cmd, pin in [("Lean", "Lean-4.39", "lean.exe", progs["lean.exe"]),
                                      ("Lake", "Lean-4.39", "lake.exe", progs["LakeMain.exe"]),
                                      ("Elan", "Elan-4.2.4", "elan.exe", elan.products()["elan.exe"])]:
        program = ref/cmd
        with archive.open(f"LeanAsm/{directory}/bin/{cmd}") as src, program.open("xb") as dst:
            while chunk := src.read(1 << 20):
                dst.write(chunk)
        require(lean.hash_path(program) == pin, cmd)
        version = subprocess.run([program, "--version"], cwd=work, env=env, input=b"",
                                 capture_output=True, timeout=300, check=True)
        require(not version.stderr and version.stdout, cmd)
        files[f"Expected/{kind}-version.txt"] = version.stdout
    text = (ROOT/"examples/Rebuilt.lean").read_text("utf-8").encode("utf-8")
    term = b"Nat.le_trans a b"
    require(text.count(term) == 1, "unexpected example")
    files["Example/Rebuilt.lean"] = text
    files["Example/Alternate.lean"] = text.replace(term, b"Nat.le_trans (Nat.le_trans a (Nat.le_refl m)) b")
    files["Example/Wrong.lean"] = text.replace(term, b"Nat.le_trans b a")
    (work/"Rebuilt.lean").write_bytes(text)
    subprocess.run([ref/"lean.exe", "-j1", "-o", "Rebuilt.olean", "-c", "Rebuilt.c", "Rebuilt.lean"],
                   cwd=work, env=env, input=b"", check=True, timeout=900)
    c = (work/"Rebuilt.c").read_bytes()
    require(digest(c) == "5a8d7887ceaae7b8d71cc0095ce9ce2d50433ace9a526208cbbee8f471bb9791", "wrong C")
    files["Expected/Rebuilt.c"] = c
    files["Expected/Proofs.tsv"] = b"checked\tRebuilt.order\nchecked\tRebuilt.identity\nmodule\t2\t2\t0\t0\n"
    return files


def references(work, build, listings):
    refs = {k: build/"bin"/(k+".exe") for k in (*SEEDS, "lean-pack", "lean-v5-check")}
    for path, value in elan.BOOT_TOOLS.items():
        require(lean.hash_path(build/path) == value, path)
    old = {k: h for k, h in listings[elan.NAME].items() if k != elan.EXE}
    for group, table, directory in [(lean, lean.generate(lean.profile(), True, True, bootstrap=True), "drv"),
                                     (elan, elan.generate(old, bootstrap=True), "proxy")]:
        lean.build_driver(work, group.EXE, table, native=True, from_text=group is lean,
                          elan=group is elan, objects=work/directory)
        refs[group.EXE[:-4]] = work/group.EXE
    plan = {}
    for line in (build/"LINKS.tsv").read_text("ascii").splitlines()[1:]:
        path, entry, args = line.split("\t")
        stem = Path(path).stem
        if stem not in refs:
            continue
        require(entry == "win_start" and stem not in plan, path)
        units = args.split()
        require(units and all(o.endswith(".o") and NAME.fullmatch(o[:-2]) for o in units), args)
        plan[stem] = [o[:-2] for o in units]
    require(set(plan) == set(SEEDS) | {"lean-pack", "lean-v5-check"}, "use --tests --with-linker")
    objects = {stem: build/"obj"/(stem+".o") for row in plan.values() for stem in row}
    objects.update({"driver-lean": work/"drv/driver.o", "driver-elan": work/"proxy/driver.o",
                    "driver-inputs": work/"drv/inputs.o"})
    plan["LeanRebuild"] = ["driver-lean", "mathlib4-sha256", "driver-inputs"]
    plan["ElanRebuild"] = ["driver-elan", "mathlib4-sha256"]
    require(len(objects) == 42 and len(plan) == 7 and refs.keys() == plan.keys(), "wrong inputs")
    return refs, plan, objects


def tools(work, refs, plan, objects):
    files = {"Seeds/"+key+".exe": refs[key].read_bytes() for key in SEEDS}
    table = [HEADER]
    for name, obj in sorted(objects.items()):
        path, result = work/(name+".s"), work/(name+".o")
        want = obj.read_bytes()
        invoke(refs["lean-object"], "--image", obj, path)
        src = path.read_bytes()
        invoke(refs["lean-assemble"], "--expect", digest(want), path, result)
        require(result.read_bytes() == want, name)
        files["Sources/" + name + ".s"] = src
        table.append("\t".join(map(str, (name, digest(want), digest(src), len(want),
                                         len(src), len(src.splitlines())))))
    files["OBJECTS.tsv"] = ("\n".join(table)+"\n").encode("ascii")
    commands = ["@echo off", "if not defined tools exit /b 1", "if not defined dest exit /b 1"]
    manifest = []
    for name, row in plan.items():
        desired = refs[name].read_bytes()
        stamp = digest(desired)
        opt = ["--win62"] if name.endswith("Rebuild") else []
        target = work/("test-"+name+".exe")
        invoke(refs["lean-link"], *opt, "--expect", stamp, "win_start", target,
               *(work/(k+".o") for k in row))
        require(target.read_bytes() == desired, name)
        inputs = " ".join(f'"%dest%\\obj\\{key}.o"' for key in row)
        args = " ".join([*opt, "--expect", stamp, "win_start"])
        commands += ["echo Linking " + name,
                     f'"%tools%\\lean-link.exe" {args} "%dest%\\bin\\{name}.exe" {inputs} || exit /b 1']
        manifest.append(stamp + "  " + name + ".exe")
    files["Link-Tools.cmd"] = dos("\n".join(commands+["exit /b 0"])+"\n")
    files["PROGRAMS.txt"] = ("\n".join(manifest)+"\n").encode("ascii")
    return files


def create(args):
    build, suite = args.build.resolve(strict=True), args.suite.resolve(strict=True)
    require(os.name == "nt" and not os.path.lexists(args.out), "use Windows and a fresh output path")
    require(lean.hash_path(suite) == SUITE, "expected the original stage 112 complete x64 archive")
    with zipfile.ZipFile(suite) as archive, tempfile.TemporaryDirectory(dir=args.scratch) as tmp:
        work = Path(tmp).resolve()
        listings = {group.NAME: inventory(archive, group) for group in GROUPS}
        files = examples(archive, work)
        refs, plan, objects = references(work, build, listings)
        files.update(tools(work, refs, plan, objects))
        files["Build.cmd"] = dos((HERE/"Bootstrap.cmd").read_text("ascii"))
        files["README.txt"] = (HERE/"Bootstrap.txt").read_text("utf-8").replace("\n", "\r\n").encode("utf-8-sig")
        files["LICENSE"] = (ROOT/"LICENSE").read_text("utf-8").encode("utf-8")
        print("GNU references, example, 42 objects and 7 executables verified", flush=True)

        hashes = {}

        def emit(name, body):
            require(name not in hashes and "\\" not in name and ".." not in name, name)
            hashes[name] = digest(body)
            entry = zipfile.ZipInfo(KIT + "/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=5)

        with zipfile.ZipFile(args.out, "x") as out:
            for name, body in sorted(files.items()):
                emit(name, body)
            for i, (name, body) in enumerate(inputs(archive, listings), 1):
                emit(name, body)
                if i % 2000 == 0:
                    print("Added", i, "upstream inputs", flush=True)
            emit("SHA256SUMS.txt", "".join(h + "  " + k + "\n" for k, h in sorted(hashes.items())).encode())
    require(sum(k.endswith(".s") for k in hashes) == 13153, "source count")
    require({k for k in hashes if k.lower().endswith(".exe")} ==
            {"Seeds/"+k+".exe" for k in SEEDS}, "unexpected executable")
    with zipfile.ZipFile(args.out) as check:
        require(check.namelist() == [KIT + "/" + k for k in hashes], "extra or missing member")
        for k, h in hashes.items():
            require(digest(check.read(KIT + "/" + k)) == h, k)
    print("Verified", len(hashes), "files", args.out.stat().st_size, lean.hash_path(args.out))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("build", "suite", "scratch", "out"):
        parser.add_argument("--"+key, type=Path, required=True)
    create(parser.parse_args())
