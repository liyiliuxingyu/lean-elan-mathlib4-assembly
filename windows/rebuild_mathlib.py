#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the Windows Mathlib snapshot on top of a source-rebuilt Lean SDK.

Resources are the nine JavaScript files included by ProofWidgets and the
Mathlib linter configuration. No stock .olean, Lake setup files, plugins or scripts
are used. Use only trusted sources for this exact compiler snapshot.
"""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
import zipfile

from rebuild_sdk import digest, environment, hash_path, record, require, schedule, stable, wait_memory

WIDGETS = {
    "RefreshComponent.js": "9beb5c9fe92bdf55d622ecb9d74e8ad4d51e01dc305d33cb10ca1c6316789f36",
    "exprPresentation.js": "c273723560834d73f1be4469c2210def90565489a147982e882a5b75928a8769",
    "filterDetails.js": "d5a0f80c58c0be1db7d9d2b05d21623f869d20cc12297a42d1b1109d13e989c3",
    "htmlDisplay.js": "3a14e3454e065fec370942833afd1932b5ab46f9d34a7c8a499f1636c239bee8",
    "htmlDisplayPanel.js": "77405258d1bb34a22686da6261bc5f7380fd7b7727349920046de48f0c485160",
    "interactiveExpr.js": "18c98c245d6a8d9f93125926426c5d87ec5f03a0fa597c76a7ac7a8cb253825b",
    "makeEditLink.js": "ad9b49e146566a1552956e89525ff3784660da014027d06e9e5eda6df88ceb4d",
    "ofRpcMethod.js": "19e76563c4a0512c3fde763c5067bd66c1c513604531c4f9b0daf1ddfdebd827",
    "penroseDisplay.js": "9364a664c95a5ab19e8f92920b0a43fe4e1904053e9f38a64085f4a0124d66f6"
}
SETTINGS = {
    "forbiddenDirs.json": "45ada02a4841bda44eeb864ba89db579d80344306d09365c79adcc27939decca",
    "nolints.json": "9570c408c730d15e7e70ba3dfc363b047f9f23ee1242b751473ebc266bab2b4f",
}
MATH_OPTIONS = {
    "weak.linter.unreachableTactic": False,
    "weak.linter.unnecessarySeqFocus": False,
    "weak.linter.style.longFile": 1500,
    "weak.linter.style.header": True,
    "weak.linter.mathlibStandardSet": True,
    "weak.linter.checkInitImports": True,
    "weak.linter.allScriptsDocumented": True,
    "pp.unicode.fun": True,
    "maxSynthPendingDepth": 3,
    "doc.verso.suggestions": False,
    "doc.verso": True,
    "autoImplicit": False,
}
OPTIONS = {"mathlib": MATH_OPTIONS, "batteries": {"linter.missingDocs": True}}
EXTENSIONS = (".olean", ".olean.server", ".olean.private", ".ilean", ".ir", ".ir.sig")


def read_graph(native):
    meta = json.loads((native / "NATIVE.json").read_bytes())
    path = native / "MODULES.tsv"
    require(meta["platform"] == "windows" and hash_path(path) == meta["modules_sha256"],
            "wrong Windows module graph")
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    require(all(len(r) == 7 and re.fullmatch(r"[\w']+(\.[\w']+)*", r[0])
                and r[1] in ("sdk", "packages", "mathlib") for r in rows), "bad module row")
    names = {r[4]: r[0] for r in rows}
    libs = {r[0]: r[2] for r in rows if r[1] != "sdk"}
    sdk = {r[0] for r in rows if r[1] == "sdk"}
    require(len(names) == len(rows) == 12120 and len(libs) == 9230 and len(sdk) == 2890 and
            not sdk.intersection(libs), "incompatible snapshot")
    require(all(m in names for r in rows for m in r[6].split()), "unknown initializer")
    deps = {r[0]: [names[m] for m in r[6].split() if names[m] not in sdk]
            for r in rows if r[0] not in sdk}
    return sdk, libs, deps, meta["modules_sha256"]


def completed_stage(stage, modules, *, split, check_hashes):
    """Authenticate the state map before trusting any cached module paths.

    The offline packer passes check_hashes=False and verifies the data while
    copying. For a compiler search path check all files before use.
    """
    stage = stage.resolve(strict=True)
    summary = json.loads((stage / "RESULT.json").read_bytes())
    require(summary["modules"] == summary["rebuilt"] == summary["matched_c"] == len(modules)
            and modules and not (summary["blocked"] or summary["failed"] or summary["changed_c"]),
            "incomplete source rebuild")
    require({p.stem for p in (stage / "state").glob("*.json")} == set(modules),
            "incorrect module state set")
    signatures = {}
    expected = {}
    for mod in modules:
        require(re.fullmatch(r"[\w']+(\.[\w']+)*", mod), "invalid module name")
        state = json.loads((stage / "state" / (mod + ".json")).read_bytes())
        signatures[mod] = digest(stable(state))
        present = set(state["hashes"])
        require({".c", ".olean", ".ilean"} <= present <= {".c", *EXTENSIONS}
                and (".olean.server" in present) == (".olean.private" in present)
                and (not split or present == {".c", *EXTENSIONS}), "bad output set " + mod)
        for suffix, h in state["hashes"].items():
            if suffix == ".c":
                continue
            file = stage / "lib/lean" / (mod.replace(".", "/") + suffix)
            require(file.resolve(strict=True).is_relative_to(stage), "external artifact " + mod)
            if check_hashes:
                require(hash_path(file) == h, "artifact changed: " + file.name)
            expected[file] = h
    require(digest(stable(signatures)) == summary["build_root"], "module state changed")
    require(expected.keys() == {p for p in (stage / "lib/lean").rglob("*") if p.is_file()},
            "unexpected compiler artifacts")
    return summary["build_root"], expected


def seed(stage, graph):
    spec = json.loads((stage / "STAGE.json").read_bytes())
    exe = stage / "bin/lean.exe"
    require(spec["graph"] == graph and hash_path(exe) == spec["compiler"]
            and list(exe.parent.iterdir()) == [exe], "different compiler or module index")
    return exe


def check_sdk(stage, sdk, graph):
    exe = seed(stage, graph)
    root, _ = completed_stage(stage, sdk, split=False, check_hashes=True)
    return exe, root


def rebuilt_inputs(tc, ml, native):
    """Collect only the outputs of two complete, matching source stages."""
    sdk, libs, _, graph = read_graph(native)
    compiler = hash_path(seed(tc, graph))
    sdk_id, a = completed_stage(tc, sdk, split=False, check_hashes=False)
    spec = json.loads((ml / "STAGE.json").read_bytes())
    require(spec["sdk"] == sdk_id and spec["graph"] == graph and spec["widgets"] == WIDGETS
            and spec["options"] == OPTIONS, "mismatched library build")
    lib_id, b = completed_stage(ml, libs, split=True, check_hashes=False)
    return dict(compiler=compiler, graph=graph, sdk=sdk_id, libraries=lib_id), a | b


def install(path, data, root):
    require(path.resolve().is_relative_to(root), "external source destination")
    if path.exists():
        require(path.read_bytes() == data, "edited input " + path.name)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)


def prepare(args, root, libs, graph, sdk_id):
    specs = {}
    for key in ("packages", "mathlib"):
        with zipfile.ZipFile(getattr(args, key)) as z:
            meta = json.loads(z.read("BUILD.json"))
            require(meta["kind"] == key and meta["platform"] == "windows", "wrong source ZIP")
            specs[key] = meta["index_sha256"]
    signature = dict(schema=1, sdk=sdk_id, graph=graph, sources=specs, widgets=WIDGETS, options=OPTIONS)
    state = root / "STAGE.json"
    if root.exists():
        require(state.is_file() and json.loads(state.read_bytes()) == signature, "use a fresh --out")
    else:
        root.mkdir(parents=True)
        record(state, signature)
    for name in ("src", "lib/lean", "ir", "setup", "state", "logs", "tmp"):
        (root / name).mkdir(parents=True, exist_ok=True)
    for name, h in SETTINGS.items():
        src = (args.scripts / name).resolve(strict=True)
        data = src.read_bytes()
        require(src.is_relative_to(args.scripts.resolve()) and digest(data) == h,
                "wrong Mathlib linter configuration: " + name)
        install(root / "src/scripts" / name, data, root)
    for name, h in WIDGETS.items():
        src = (args.widgets / name).resolve(strict=True)
        data = src.read_bytes()
        require(src.is_relative_to(args.widgets.resolve()) and digest(data) == h,
                "wrong ProofWidgets resource: " + name)
        install(root / "src/widget/js" / name, data, root)
    references = {}
    for kind, signature in specs.items():
        with zipfile.ZipFile(getattr(args, kind)) as z:
            table = z.read("INDEX.tsv")
            require(digest(table) == signature, "bad index " + kind)
            for row in csv.DictReader(io.StringIO(table.decode()), delimiter="\t"):
                mod = row["module"]
                require(mod not in references and mod in libs and libs[mod] == row["package"]
                        and (kind == "mathlib") == (libs[mod] == "mathlib"), "invalid module " + mod)
                name = mod.replace(".", "/") + ".lean"
                text = z.read(name)
                require(digest(text) == row["lean_sha256"], "changed source " + mod)
                install(root / "src" / name, text, root)
                references[mod] = row["c_sha256"]
    require(references.keys() == libs.keys(), "module sets differ")
    return references


def build(args):
    start = time.monotonic()
    require(os.name == "nt" and 1 <= args.jobs <= 16, "use Windows and 1 to 16 workers")
    require(0 <= args.reserve_mib <= 1048576 and args.timeout > 0, "invalid resource limit")
    root = args.out.resolve()
    stage = args.stage.resolve(strict=True)
    for path in (stage, args.packages.parent, args.mathlib.parent, args.widgets, args.scripts, args.native):
        require(not root.is_relative_to(path.resolve()), "keep output outside all inputs")
    sdk, libs, deps, graph = read_graph(args.native)
    exe, sdk_id = check_sdk(stage, sdk, graph)
    print("Verified SDK", len(sdk), sdk_id, flush=True)
    references = prepare(args, root, libs, graph, sdk_id)
    if args.module:
        queue, subset = list(args.module), set()
        while queue:
            key = queue.pop()
            require(key in deps, "unknown package module " + key)
            if key not in subset:
                subset.add(key)
                queue.extend(deps[key])
        deps = {k: deps[k] for k in subset}
        references = {k: references[k] for k in subset}
    env = environment(root)
    env["PATH"] = str(Path(env["SystemRoot"]) / "System32")
    env["LEAN_PATH"] = str(root / "lib/lean")
    wait_memory(args.reserve_mib)
    p = subprocess.run([exe, "--print-prefix"], env=env, cwd=root, capture_output=True, check=True)
    require(Path(p.stdout.decode().strip()).samefile(stage), "unexpected Lean prefix")

    def compile_one(mod, dep_hashes):
        key = mod.replace(".", "/")
        stamp = root / "state" / (mod + ".json")
        setup = root / "setup" / (mod + ".json")
        # The package name controls the C symbol namespace. Resolve imports
        # locally instead of reusing Lake's absolute module cache paths.
        cfg = dict(name=mod, package=libs[mod], options=OPTIONS.get(libs[mod], {}),
                   plugins=[], dynlibs=[], importArts={}, isModule=True)
        prior = digest(stable(dict(deps=dep_hashes, setup=cfg)))
        out = {ext: root / "lib/lean" / (key + ext) for ext in EXTENSIONS}
        out[".c"] = root / "ir" / (key + ".c")

        def current():
            return dict(deps=prior, hashes={k: hash_path(p) for k, p in out.items() if p.is_file()})

        if stamp.exists():
            old = json.loads(stamp.read_bytes())
            if old == current() and old["hashes"].keys() == out.keys():
                return old, True
        record(setup, cfg)
        for ext in (".c", ".olean"):
            out[ext].parent.mkdir(parents=True, exist_ok=True)
        command = [exe, "-j1", "--root=.", "--setup=" + str(setup), "-o", out[".olean"],
                   "-i", out[".ilean"], "-c", out[".c"], key + ".lean"]
        for trial in range(3):
            wait_memory(args.reserve_mib)
            res = subprocess.run(command, cwd=root / "src", env=env, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=args.timeout,
                                 creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
            msg = res.stdout + res.stderr
            if msg or res.returncode:
                (root / "logs" / (mod + ".txt")).write_bytes(msg)
            if not res.returncode:
                break
            if b"failed to allocate" not in msg and b"bad_alloc" not in msg:
                break
            if trial < 2:
                time.sleep(8)
        require(res.returncode == 0, f"exit {res.returncode}")
        data = current()
        require(data["hashes"].keys() == out.keys(), "missing artifacts")
        record(stamp, data)
        return data, False

    schedule(args, root, deps, references, compile_one, start)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("stage", "native", "packages", "mathlib", "widgets", "scripts", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--module", action="append", help="build just this module and its dependencies")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--reserve-mib", type=int, default=4096)
    p.add_argument("--timeout", type=int, default=3600)
    build(p.parse_args())
