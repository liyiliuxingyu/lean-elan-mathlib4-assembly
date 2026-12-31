#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the offline x64 Windows Lean rebuild kit from trusted, pinned exports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from link_assembly import HERE, hash_path, require
from assembly_suite import LIBS, LIBRARIES, GROUPS, PROGRAMS
from build import coff

NAME = "Lean-Rebuild"
RUNTIME = "Windows-Runtime-Images"
PROFILE = HERE / "lean-rebuild.json"
EXE = "LeanRebuild.exe"
SOURCE_PACKER = "5246358595d90ec64340b7cd097edf5f7e214b2cb783b7bf87798e96da90e7ce"
BOOT_PACKER = "b8215d568fd8edb87fa3dbce3ecb8dfb22ffdd7783725ab61c1bdd1a2cd9a01c"
FIXED_PACKER = "3a869e9a5eca7a2af769792392ec1ba4f17764771d15ea8b1b6524f6403b0ad4"
FIXED_CATALOG = "4b767e0c1c3c95a5bb47d2794bd728e6bbf2703d464d3747cbb4073cf9490103"
REPACK_PACKER = "4bef9fa4a2d1e782d72f2611070541c599d2c6929c774720b38c7343aea2760a"
REPACK_CATALOG = "ba96b4883dfb5b635494f8c2fbc906f1beab9e6338689c42e7eae72366dfbf77"
REPACK_RUNTIME = "91dedebfb7a249300fde8d20c9b83d958389b12414e3ae8b33e5e5967f9f1aa0"
FIELD_PACKER = "5aa1bc8c2f1b68baf3709dc16d2552f3b22c2331750a4089a316496b738d92d8"
FIELD_CATALOG = "d967baa600f01ae703dcee35f25970dff813a9d49dbc7369a125dd9b4321ee65"
FIELD_RUNTIME = "5bdf4890877966f846e33e627040be337baf053dece2b6fe4e2f7c5f5de06feb"
FIELD_LIBRARIES = "422468811a252704bae405662e24c065ceb3bee5ac55c550c26c1e930c70a9c6"
LIST = "SHA256SUMS"
ENTRY = ("Build-Lean.cmd", "README.txt", EXE)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(key):
    # All exported paths are ASCII and relative.
    require(re.fullmatch(r"[a-zA-Z0-9_.+/-]{1,128}", key) and
            all(s and not s.endswith(".") and
                not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])", s.split(".")[0])
                for s in key.split("/")), "bad path " + key)
    return key


def profile():
    meta = json.loads(PROFILE.read_bytes())
    require(meta["schema"] == 1 and
            set(meta) == {"modules", "support", "packer", "exports", "tools", "licenses",
                          "inputs", "products", "schema", "source_manifest"}, "unrecognized kit profile")
    for key in ("modules", "support", "packer", "exports", "source_manifest"):
        require(re.fullmatch("[0-9a-f]{64}", meta[key]), "invalid digest " + key)
    for field in ("inputs", "licenses", "tools", "products"):
        rows = meta[field]
        require(len(rows) == len(set(k.lower() for k in rows)), "duplicate " + field)
        for k, v in rows.items():
            safe(k)
            require(re.fullmatch("[0-9a-f]{64}", v), "invalid digest " + k)
    require(all(k.startswith("LICENSES/") for k in meta["licenses"]), "bad notice path")
    tools = meta["tools"]
    require(len(tools) == 41 and "bin/ld.lld.exe" in tools and
            all(k in ("bin/ld.lld.exe",) or
                k.startswith("bin/") and k.endswith(".dll") or
                k.startswith("lib/") and k.endswith((".a", ".o")) for k in tools),
            "wrong LLVM inputs")
    drivers = {*("Native/programs/" + k + ".o" for k in PROGRAMS),
               *("Support/" + k + ".o" for k in ["lean", "shell", "Everything", "Solver",
                                                "ReplayModules", "replay_budget", "utf8"])}
    require(set(meta["products"]) ==
            drivers | {"Native/libLeanAsm.a"} | {"Support/" + k for k in LIBRARIES.values()} |
            {v + ".exe" for v in GROUPS.values()}, "wrong output inventory")
    return meta


def response(name, tool="../Link", lib="Native", runtime="Support", plan="../Plan"):
    driver = f"{runtime}/{name}.o"
    extra = []
    if name == "lean":
        extra.append(f"{runtime}/shell.o")
    elif name in PROGRAMS:
        driver = f"{lib}/programs/{name}.o"
    elif name == "ReplayModules":
        extra.append(f"{runtime}/replay_budget.o")
    extra.append(f"{runtime}/utf8.o")
    if name == "lean":
        extra.append(f"{plan}/frontend.def")
    args = (["-m", "i386pep", "-Bstatic", "--threads=2", "-o", name+".exe",
             f"{tool}/lib/crt2.o", f"{tool}/lib/crtbegin.o", f"-L{tool}/lib",
             "--stack", "104857600", "--gc-sections", "--no-insert-timestamp",
             driver, f"{lib}/libLeanAsm.a"] +
            [f"{runtime}/{x}" for x in LIBRARIES.values()] + ["-l"+x for x in LIBS] +
            extra + ["-lc++", "--start-group", "-lmingw32",
                     f"{tool}/lib/clang/23/lib/windows/libclang_rt.builtins-x86_64.a",
                     "-l:libunwind.a", "-lmoldname", "-lmingwex", "-lmsvcrt",
                     "-ladvapi32", "-lshell32", "-luser32", "-lkernel32",
                     "--end-group", f"{tool}/lib/crtend.o"])
    return "".join('"'+s+'"\n' for s in args).encode("utf-8")


def layouts():
    profile = json.loads((HERE / "lean-layout.json").read_bytes())
    plans = profile["layouts"]
    require(profile["schema"] == 1 and set(plans) == set(GROUPS.values()), "wrong layouts")
    for key, row in plans.items():
        require(row["program"] == key and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) and
                0 < row["size"] == row["statistics"]["layout"] < 64 * 1024 * 1024,
                "invalid layout for " + key)
    return {"Plan/" + n + ".layout": row["sha256"] for n, row in plans.items()}


def link_inputs(meta):
    # Indices are shared by the map reader and the assembly linker.
    names = {k: h for k, h in meta["products"].items() if "/" in k}
    names.update({"Link/" + k: h for k, h in meta["tools"].items() if k.startswith("lib/")})
    require(len(names) == 48, "wrong COFF input count")
    return dict(sorted(names.items()))


def text_inputs(meta, *, typed=False, fields=False):
    """Return source paths and the corresponding flattened output names in linker order."""
    require(not (fields and typed), "choose one dependency format")
    name = "link-fields.json" if fields else "link-reloc.json" if typed else "link-sources.json"
    body = (HERE / name).read_bytes()
    if fields:
        require(digest(body) == FIELD_LIBRARIES, "unexpected field library profile")
    if typed:
        require(digest(body) == "6cf302aa48144ecc36c4ee96ff1f8743df2c25b2c574974e34e8804d3f311167",
                "unexpected typed library profile")
    data = json.loads(body)
    rows = data["inputs"]
    required = [k[5:] for k in link_inputs(meta) if k.startswith("Link/")]
    require(data["schema"] == (3 if fields else 2 if typed else 1) and list(rows) == required and len(rows) == 32,
            "wrong assembly input order")
    src, obj, sizes = {}, {}, []
    for key, record in rows.items():
        name = Path(key).name
        require(record["source"] == name + ".s" and
                re.fullmatch("[0-9a-f]{64}", record["source_sha256"]) and
                0 < record["size"] <= 64 * 1024 * 1024 and
                0 < record["source_bytes"] <= 128 * 1024 * 1024, "bad assembly profile")
        src["Link-Sources/" + safe(record["source"])] = record["source_sha256"]
        obj[name] = meta["tools"][key]
        sizes.append(record["size"])
    require(len(src) == len({k.lower() for k in obj}) == 32, "duplicate flat names")
    return src, obj, sizes


def controls(meta, native=False, from_text=False):
    if from_text:
        require(native, "assembly dependencies require reviewed layouts")
        return {**meta["inputs"], **meta["licenses"], "bin/lean-pack.exe": SOURCE_PACKER,
                **text_inputs(meta)[0], **layouts()}
    if native:
        return {**meta["inputs"], **meta["licenses"], "bin/lean-pack.exe": meta["packer"],
                **{k: h for k, h in link_inputs(meta).items() if k.startswith("Link/")},
                **layouts()}
    return {**meta["inputs"], **meta["licenses"],
            **{"Link/" + k: v for k, v in meta["tools"].items()},
            "bin/lean-pack.exe": meta["packer"], "Plan/frontend.def": meta["exports"],
            **{"Plan/" + k + ".rsp": digest(response(k)) for k in GROUPS.values()}}


def unpack(src, sha, dest, prefix, expected, inventory):
    require(hash_path(src) == sha, "wrong export digest " + src.name)
    with zipfile.ZipFile(src) as z:
        rows = z.infolist()
        require(sum(x.filename.endswith(".s") for x in rows) == expected, "wrong source count")
        for row in rows:
            k = safe(prefix + row.filename)
            require(k.startswith(prefix or RUNTIME + "/"), "wrong source prefix")
            f = dest / k
            f.parent.mkdir(exist_ok=True, parents=True)
            h = hashlib.sha256()
            with z.open(row) as source, f.open("xb") as out:
                while data := source.read(1024 * 1024):
                    out.write(data)
                    h.update(data)
            inventory[k] = h.hexdigest()


def prepare(dest, modules, support, builder, exports, packer, *, layout_dir=None, sources=None):
    native = layout_dir is not None
    from_text = sources is not None
    require(not from_text or native, "assembly inputs require --layouts")
    meta = profile()
    require(dest.name == NAME and not dest.exists() and not dest.is_relative_to(builder),
            "use a separate new Lean-Rebuild folder")
    require(os.name != "nt" or len(str(dest).encode("utf-16-le")) <= 256, "use a shorter path")
    dest.mkdir(parents=True)
    inventory = {}
    unpack(modules, meta["modules"], dest, "Modules/", 12120, inventory)
    unpack(support, meta["support"], dest, "", 174, inventory)
    require({k: v for k, v in inventory.items() if not k.endswith(".s")} == meta["inputs"],
            "unrecognized archive metadata")

    def put(key, source):
        target = dest / safe(key)
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open("xb") as f:
            if isinstance(source, bytes):
                f.write(source)
            else:
                with source.open("rb") as file:
                    shutil.copyfileobj(file, f, 1024 * 1024)
        inventory[key] = hash_path(target)

    if from_text:
        for key in text_inputs(meta)[0]:
            put(key, sources / Path(key).name)
    else:
        for key in meta["tools"]:
            if not native or key.startswith("lib/"):
                put("Link/" + key, builder / "llvm" / key)
    for key in meta["licenses"]:
        put(key, builder / key)
    put("bin/lean-pack.exe", packer)
    if native:
        for name in GROUPS.values():
            put("Plan/" + name + ".layout", layout_dir / (name + ".layout"))
    else:
        put("Plan/frontend.def", exports)
        for name in GROUPS.values():
            put("Plan/" + name + ".rsp", response(name))
    require(controls(meta, native, from_text).items() <= inventory.items(), "changed tool, plan or license")
    suite = json.loads((dest / RUNTIME / "Metadata/SUITE.json").read_bytes())
    for group, name in GROUPS.items():
        key = name + ".exe"
        require(meta["products"][key] == suite["links"][group]["files"][key], "wrong " + key)
    print("Prepared", len(inventory), "inputs", flush=True)
    return inventory


def generate(meta, native=False, from_text=False, *, bootstrap=False, fixed=False, repack=None,
             typed=False, fields=False):
    require(not (typed or fields) or (from_text and repack is not None),
            "typed libraries require repack")
    inputs = controls(meta, native, from_text)
    if bootstrap:
        require(native and from_text, "bootstrap requires native linking and assembly inputs")
        inputs["bin/lean-pack.exe"] = BOOT_PACKER
    if fixed:
        require(bootstrap, "fixed profile requires the assembly bootstrap")
        inputs["bin/lean-pack.exe"] = FIXED_PACKER
        inputs["Modules/ASSEMBLY.json"] = FIXED_CATALOG
    if repack is not None:
        expected = FIELD_RUNTIME if fields else REPACK_RUNTIME
        require(bootstrap and not fixed and digest(inventory_bytes(repack)) == expected,
                "unexpected runtime inputs")
        inputs = {k: h for k, h in inputs.items() if not k.startswith(RUNTIME + "/")}
        inputs.update({RUNTIME + "/" + k: h for k, h in sorted(repack.items())})
        inputs["bin/lean-pack.exe"] = FIELD_PACKER if fields else REPACK_PACKER
        inputs["Modules/ASSEMBLY.json"] = FIELD_CATALOG if fields else REPACK_CATALOG
    if from_text:
        sources, binaries, sizes = text_inputs(meta, typed=typed, fields=fields)
        inputs = {k: h for k, h in inputs.items() if k not in sources}
    libraries = {k: v for k, v in meta["products"].items() if "/" in k}
    programs = {v + ".exe": meta["products"][v + ".exe"] for v in GROUPS.values()}
    data = ['.section .rdata,"dr"']
    tables = []
    groups = [("sources", inputs), ("objects", libraries), ("programs", programs)]
    if from_text:
        groups.extend([("dep_sources", sources), ("dep_results", binaries)])
    if native:
        groups.append(("link_inputs", link_inputs(meta)))
        groups.append(("link_plans", {"Plan/" + k + ".layout": inputs["Plan/" + k + ".layout"]
                                      for k in GROUPS.values()}))
    for label, rows in groups:
        tables.extend([".balign 8", label + ":"])
        for i, (key, h) in enumerate(rows.items()):
            path = safe(key).replace("/", "\\")
            if label == "link_plans" or (label == "link_inputs" and key.startswith("Link/")):
                path = "..\\" + path
            tag = label + str(i)
            data.append(tag + ": .asciz " + json.dumps(path))
            tables.extend([".quad " + tag, ".byte " + ",".join(map(str, bytes.fromhex(h)))])
            if label == "dep_sources":
                tables.append(".quad " + str(sizes[i]))
            elif label == "programs" and native:
                tables.append(".quad link_plans+" + str(i * 40))
            elif label == "programs":
                arg = "@../Plan/" + key[:-4] + ".rsp"
                data.append(tag + "_arg: .asciz " + json.dumps(arg))
                tables.append(".quad " + tag + "_arg")
        tables.append(".quad 0")
    for mode in ("lean", "all"):
        report = "LeanAsm Windows x64 / SHA-256 MATCH\r\n" + "".join(
            h + "  " + key + "\r\n" for key, h in {**libraries, **programs}.items()
            if mode == "all" or "/" in key or key == "lean.exe")
        data.append("report_" + mode + ": .ascii " + json.dumps(report))
        data.append(".set report_" + mode + "_size, " + str(len(report)))
    if from_text:
        text = "LeanAsm Windows x64 / SHA-256 MATCH\r\n" + "".join(
            h + "  " + k + "\r\n" for k, h in binaries.items())
        data.append("report_inputs: .ascii " + json.dumps(text))
        data.append(".set report_inputs_size, " + str(len(text)))
    return "\n".join(data + tables) + "\n"


def compile_driver(dest, native=False, from_text=False):
    build_driver(dest, EXE, generate(profile(), native, from_text), native=native, from_text=from_text)


def build_driver(dest, exe, tables, *, native, from_text=False, elan=False, objects=None,
                 typed=False, fields=False):
    require(not (fields and typed), "choose one dependency format")
    require(not (typed or fields) or (native and from_text and not elan),
            "typed dependencies on the Lean driver")
    require(not elan or (native and not from_text and exe == "ElanRebuild.exe"), "driver profile")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        w = Path(tmp)
        (w / "rebuild-data.inc").write_bytes(tables.encode("ascii"))
        code = "\n".join(coff(HERE.parent / "mathlib4/sha256.s")) + "\n"
        (w / "sha256.s").write_bytes(code.encode("utf-8"))
        units = [("hash", "sha256.s"), ("driver", HERE / "rebuild.s")]
        if from_text:
            units.append(("inputs", HERE / ("link-typed.s" if (typed or fields) else "link-inputs.s")))
        for key, source in units:
            opts = ["--defsym", "LEAN_COFF=1", "-I", HERE] if native and key == "driver" else []
            if from_text and key == "driver":
                opts += ["--defsym", "LEAN_SOURCES=1"]
            if elan and key == "driver":
                opts += ["--defsym", "ELAN_COFF=1"]
            if key == "inputs":
                opts = ["-I", HERE.parent]
                if fields:
                    opts += ["--defsym", "PAYLOAD_TEXT=1"]
            subprocess.run(["as", "--64", *opts, source, "-o", key + ".o"], cwd=w, check=True)
        subprocess.run(["ld", "-m", "i386pep", "--subsystem", "console:6.2", "--major-os-version",
                        "6", "--minor-os-version", "2", "--no-insert-timestamp", "--dynamicbase",
                        "--nxcompat", "--high-entropy-va", "-s", "-e", "win_start", "driver.o",
                        "hash.o", *(["inputs.o"] if from_text else []), "-lkernel32", "-lshell32",
                        "-o", exe], cwd=w, check=True)
        with (dest / exe).open("xb") as f:
            f.write((w / exe).read_bytes())
        if objects is not None:
            objects.mkdir()
            for key, _ in units:
                (objects / (key + ".o")).write_bytes((w / (key + ".o")).read_bytes())
        result = subprocess.check_output([dest / exe, "--help"], cwd=w, timeout=30)
        require((Path(exe).stem + " / Windows x64").encode("ascii") in result, "driver did not start")


def inventory_bytes(files):
    return "".join(files[k] + "  " + safe(k) + "\n" for k in sorted(files)).encode("ascii")


def validate_inventory(contents):
    """Bind the 12,294 module and runtime sources plus optional link sources to their profiles."""
    meta = profile()
    sources = {k: h for k, h in contents.items() if k.endswith(".s") and
               k.startswith(("Modules/", RUNTIME + "/"))}
    native = "Plan/lean.layout" in contents
    from_text = any(k.startswith("Link-Sources/") for k in contents)
    fixed = controls(meta, native, from_text)
    for key, src, enc in launcher_files(native, from_text):
        fixed[key] = digest(launch_bytes(src, enc))
    require(len(sources) == 12294 and sum(k.startswith("Modules/") for k in sources) == 12120
            and all(k.startswith(("Modules/", RUNTIME + "/")) for k in sources)
            and digest(inventory_bytes(sources)) == meta["source_manifest"]
            and set(contents) == set(sources) | set(fixed) | {EXE} and
            fixed.items() <= contents.items() and re.fullmatch("[0-9a-f]{64}", contents[EXE]),
            "kit changed, missing inputs or extra files (verify before running)")


def launcher_files(native=False, from_text=False):
    guide = "Lean-Relink.txt" if native else "Lean-Rebuild.txt"
    return [("Build-Lean.cmd", "Build-Lean.cmd", "ascii"),
            ("README.txt", "Lean-Sources.txt" if from_text else guide, "utf-8-sig")]


def launch_bytes(src, enc):
    return (HERE / src).read_text(encoding=enc).replace("\n", "\r\n").encode(enc)


def finish(dest, inventory):
    native = "Plan/lean.layout" in inventory
    from_text = any(k.startswith("Link-Sources/") for k in inventory)
    compile_driver(dest, native, from_text)
    for key, src, enc in launcher_files(native, from_text):
        with (dest / key).open("xb") as f:
            f.write(launch_bytes(src, enc))
    for key in ENTRY:
        inventory[key] = hash_path(dest / key)
    validate_inventory(inventory)
    with (dest / LIST).open("xb") as f:
        f.write(inventory_bytes(inventory))


def verify(dest):
    require(dest.name == NAME and dest.is_dir(), "expected Lean-Rebuild folder")
    contents = {}
    for path in sorted(dest.rglob("*")):
        require(not path.is_symlink() and path.resolve().is_relative_to(dest),
                "unexpected link outside kit")
        if path.is_file() and path != dest / LIST:
            key = safe(path.relative_to(dest).as_posix())
            contents[key] = hash_path(path)
    validate_inventory(contents)
    require(inventory_bytes(contents) == (dest / LIST).read_bytes(), "kit checksum list changed")
    print("Verified", len(contents), "files", flush=True)
    return contents


def pack(dest, target, files, *, root=NAME, checksum=LIST):
    require(not target.is_relative_to(dest), "choose a ZIP location outside the kit")
    require(dest.name == root and checksum not in files, "wrong archive root or checksum path")
    names = {**files, checksum: hash_path(dest / checksum)}
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for key in sorted(names):
            item = zipfile.ZipInfo(root + "/" + key)
            item.create_system = 3
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = (0o100644 << 16)
            with (dest / key).open("rb") as src, z.open(item, "w") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
    with zipfile.ZipFile(target) as z:
        require(z.namelist() == [root + "/" + k for k in sorted(names)], "ZIP paths")
        for k, h in names.items():
            with z.open(root + "/" + k) as file:
                check = hashlib.sha256()
                while block := file.read(1024 * 1024):
                    check.update(block)
                require(h == check.hexdigest(), "ZIP mismatch " + k)
    print("ZIP", len(names), hash_path(target), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--create", type=Path, help="new Lean-Rebuild directory")
    action.add_argument("--verify", type=Path, help="pristine Lean-Rebuild directory")
    options = "modules support builder packer".split()
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--layouts", type=Path, help="reviewed .layout directory for the x64 linker")
    mode.add_argument("--exports", type=Path, help="frontend.def for the LLVM variant")
    p.add_argument("--sources", type=Path, help="32 generated .s files for the --layouts kit")
    for opt in options + ["zip"]:
        p.add_argument("--" + opt, type=Path)
    args = p.parse_args()
    if args.sources and not (args.create and args.layouts):
        p.error("--sources requires --create and --layouts")
    dest = (args.create or args.verify).resolve()
    if args.create:
        if not all(getattr(args, k) for k in options) or not (args.layouts or args.exports):
            p.error("--create needs --modules, --support, --builder, --packer and "
                    "either --layouts or --exports")
        inputs = {k: getattr(args, k).resolve(strict=True) for k in options}
        finish(dest, prepare(dest, **inputs, exports=args.exports, layout_dir=args.layouts,
                             sources=args.sources))
    files = verify(dest)
    if args.zip:
        pack(dest, args.zip.resolve(), files)


if __name__ == "__main__":
    main()
