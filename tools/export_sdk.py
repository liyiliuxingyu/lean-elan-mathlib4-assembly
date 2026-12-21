#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate C for each Lean source module installed in a copied Lean SDK.

The installed .olean files specify the module set and provide dependencies.
This recompiles individual sources. It is not a bootstrap build.
"""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from assembly_export import INIT, canonical, digest, require


def sources(tc):
    root = tc / "src/lean"
    lib = tc / "lib/lean"
    files = {}
    for f in lib.rglob("*.olean"):
        rel = f.relative_to(lib).with_suffix(".lean")
        key = rel.with_suffix("").as_posix()
        require(re.fullmatch(r"[\w']+(?:/[\w']+)*", key), f"unexpected module path: {key}")
        source = next((p for p in (root / rel, root / "lake" / rel) if p.is_file()), None)
        require(source is not None and source.resolve().is_relative_to(tc), f"missing SDK source for {key}")
        files[key] = source
    require("Init/Prelude" in files and "Lean" in files, "missing standard library")
    return files


def environment(tc, tmp):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    system = str(Path(env["SystemRoot"]) / "System32") if os.name == "nt" else os.defpath
    env.update(PATH=str(tc / "bin") + os.pathsep + system, LEAN_PATH=str(tc / "lib/lean"),
               LEAN_SYSROOT=str(tc), LEAN_NUM_THREADS="1", ELAN_HOME=str(tmp / "no-elan"),
               TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp), HOME=str(tmp), USERPROFILE=str(tmp))
    return env


def export(tc, output, jobs, names, timeout):
    require(not output.is_relative_to(tc) and not tc.is_relative_to(output),
            "choose an output directory separate from the SDK")
    lean = tc / "bin" / ("lean.exe" if os.name == "nt" else "lean")
    files = sources(tc)
    selected = {name.replace(".", "/") for name in names} if names else files.keys()
    require(set(selected) <= files.keys(), "module not installed")
    output.mkdir(parents=True, exist_ok=True)
    ir = output / ".lake/build/ir"
    stamps = output / ".lake/export"
    stamps.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as td:
        version = subprocess.check_output([lean, "--version"], cwd=td, env=environment(tc, Path(td)),
                                          timeout=60).decode().strip()
    pinned = output / "lean-toolchain"
    if pinned.exists():
        require(pinned.read_text(encoding="utf8").strip() == version, "SDK changed, use a new output directory")
    else:
        pinned.write_text(version + "\n", encoding="utf8")
    for f in ("LICENSE", "LICENSES"):
        if (tc / f).is_file():
            (output / f).write_bytes((tc / f).read_bytes())

    def compile_one(key):
        mod = key.replace("/", ".")
        source, c, stamp = (output / (key + ".lean"), ir / (key + ".c"), stamps / (mod + ".json"))
        data = files[key].read_bytes()
        olean = tc / "lib/lean" / (key + ".olean")
        info = dict(module=mod, lean=digest(data), olean=digest(olean.read_bytes()), version=version)
        if source.is_file() and stamp.is_file() and c.is_file():
            try:
                if (digest(source.read_bytes()) == info["lean"] and
                        json.loads(stamp.read_bytes()) == {**info, "c": digest(c.read_bytes())}):
                    return True
            except (ValueError, OSError):
                pass
        source.parent.mkdir(exist_ok=True, parents=True)
        c.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=output) as td:
            tmp = Path(td)
            local = tmp / (key + ".lean")
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(data)
            flags = 0
            if os.name == "nt":
                flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW
            p = subprocess.run([lean, "-j1", "--root=.", "-c", "module.c", key + ".lean"],
                               cwd=tmp, env=environment(tc, tmp), timeout=timeout,
                               stdin=subprocess.DEVNULL, capture_output=True, creationflags=flags)
            if p.returncode:
                raise RuntimeError((p.stdout + p.stderr).decode(errors="replace")[-1800:])
            result = tmp / "module.c"
            b = result.read_bytes()
            require(b.split(b"\n", 2)[1].strip() == b"// Module: " + mod.encode()
                    and len(INIT.findall(b)) == 1, f"incomplete C export of {key}")
            if mod == "Init.Prelude":
                require(b.count(b"LEAN_EXPORT") > 100, "only initialization stubs for Init.Prelude")
            require(str(tmp).encode() not in b and tmp.as_posix().encode() not in b,
                    "C output contains a temporary path")
            os.replace(local, source)
            os.replace(result, c)
            stamp.write_bytes(canonical({**info, "c": digest(b)}))
            return False

    print(version, len(selected), "installed modules selected", jobs, "workers", flush=True)
    start = time.monotonic()
    errors = {}
    cached = 0
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        work = {pool.submit(compile_one, k): k for k in sorted(selected)}
        for i, future in enumerate(concurrent.futures.as_completed(work), 1):
            try:
                cached += future.result()
            except Exception as exc:
                key = work[future]
                errors[key] = str(exc)
                if len(errors) <= 8:
                    print("ERROR", key, errors[key], flush=True)
            if i in (1, 10) or i % 50 == 0 or i == len(selected):
                print(i, "/", len(selected), "cached", cached, "errors", len(errors),
                      "seconds", round(time.monotonic() - start, 1), flush=True)
    (output / "errors.json").write_bytes(canonical(errors))
    require(not errors, f"{len(errors)} modules failed. See errors.json, correct and resume.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", type=Path, required=True, help="copied SDK with source")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--module", action="append", help="dotted name, repeatable")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=1800)
    a = parser.parse_args()
    if not 1 <= a.jobs <= 16 or a.timeout <= 0:
        parser.error("use 1 to 16 jobs and a positive timeout")
    export(a.toolchain.resolve(strict=True), a.out.resolve(), a.jobs, a.module, a.timeout)
