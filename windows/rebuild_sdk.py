#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the 4.39 SDK from Lean sources with one assembly-built lean.exe.

The new compiler prefix initially has no compiled modules. Only sources from
the SDK ZIP are extracted. No installed SDK, Lake, Elan or network is used.
"""
import argparse
from collections import defaultdict
import concurrent.futures as futures
import csv
import ctypes
import graphlib
import hashlib
import heapq
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
import zipfile


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hash_path(p):
    h = hashlib.sha256()
    with p.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def stable(data):
    return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def record(file, data):
    temp = file.with_suffix(file.suffix + ".writing")
    temp.write_bytes(stable(data))
    temp.replace(file)


def graph(native):
    meta = json.loads((native / "NATIVE.json").read_bytes())
    table = native / "MODULES.tsv"
    require(meta["platform"] == "windows" and hash_path(table) == meta["modules_sha256"],
            "unverified Windows module table")
    rows = [s.split("\t") for s in table.read_text(encoding="utf-8").splitlines()[1:]]
    require(all(len(r) == 7 for r in rows), "bad module table")
    sdk = [r for r in rows if r[1] == "sdk"]
    by_init = {r[4]: r[0] for r in sdk}
    require(all(n in by_init for row in sdk for n in row[6].split()), "unknown SDK import")
    deps = {r[0]: [by_init[i] for i in r[6].split()] for r in sdk}
    require(len(sdk) == len(deps) == len(by_init) == 2890 and "Init.Prelude" in deps,
            "expected the 4.39 snapshot")
    require(all(re.fullmatch(r"[\w']+(\.[\w']+)*", k) for k in deps), "invalid module names")
    return deps, meta


def prepare(args, root, deps, meta):
    exe = root / "bin/lean.exe"
    target = root / "lib/lean"
    index = root / "STAGE.json"
    compiler = args.compiler.resolve(strict=True)
    spec = dict(schema=1, compiler=hash_path(compiler), graph=meta["modules_sha256"],
                archive=hash_path(args.sdk))
    if root.exists():
        require(index.is_file() and json.loads(index.read_bytes()) == spec, "use a fresh --out")
    else:
        root.mkdir(parents=True)
        record(index, spec)
    for d in ("bin", "lib/lean", "src", "ir", "state", "logs", "tmp"):
        (root / d).mkdir(parents=True, exist_ok=True)
    if not exe.exists():
        with exe.open("xb") as out, compiler.open("rb") as src:
            for chunk in iter(lambda: src.read(1048576), b""):
                out.write(chunk)
    require(hash_path(exe) == spec["compiler"] and len(list(exe.parent.iterdir())) == 1,
            "compiler directory must contain only the selected lean.exe")
    with zipfile.ZipFile(args.sdk) as z:
        info = json.loads(z.read("BUILD.json"))
        table = z.read("INDEX.tsv")
        require(info["kind"] == "sdk" and info["platform"] == "windows" and
                digest(table) == info["index_sha256"], "invalid SDK source ZIP")
        rows = list(csv.DictReader(io.StringIO(table.decode()), delimiter="\t"))
        require(len(rows) == len(deps) and {r["module"] for r in rows} == deps.keys(),
                "expected matching source and import sets")
        references = {}
        for row in rows:
            key = row["module"]
            name = key.replace(".", "/") + ".lean"
            text = z.read(name)
            require(digest(text) == row["lean_sha256"], "damaged input " + name)
            path = root / "src" / name
            if path.exists():
                require(path.read_bytes() == text, "edited SDK source " + name)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text)
            references[key] = row["c_sha256"]
    return exe, target, references


def environment(root):
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    work = str(root / "tmp")
    env.update(PATH=str(root / "bin") + os.pathsep + str(Path(env["SystemRoot"]) / "System32"),
               HOME=work, USERPROFILE=work, TEMP=work, TMP=work, TMPDIR=work, LEAN_NUM_THREADS="1")
    return env


def resource_failure(status, output):
    """A Windows process may fail before its runtime can print a diagnostic."""
    return ((status & 0xffffffff) in (0xC0000017, 0xC000012D, 0xC0000142)
            or b"failed to allocate" in output or b"bad_alloc" in output)


def wait_memory(limit):
    """Leave headroom for other work. This gates starts, not total memory use."""
    if not limit:
        return
    stats = (ctypes.c_uint64 * 8)()
    stats[0] = ctypes.sizeof(stats)  # DWORD dwLength, DWORD dwMemoryLoad
    while True:
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stats)):
            raise ctypes.WinError()
        if min(stats[2], stats[4]) >= limit * 1048576:
            return
        time.sleep(2)


def compile_lean(args, root, mod, command, env):
    for attempt in range(3):
        wait_memory(args.reserve_mib)
        try:
            result = subprocess.run(command, cwd=root / "src", env=env, stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=args.timeout,
                                    creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
        except OSError as exc:
            code = getattr(exc, "winerror", None)
            if attempt == 2 or code not in (8, 14, 1455):
                raise
        else:
            code = result.returncode
            msg = result.stdout + result.stderr
            if msg or code:
                (root / "logs" / (mod + ".txt")).write_bytes(msg)
            if not code:
                return
            if attempt == 2 or not resource_failure(code, msg):
                raise RuntimeError(f"{mod}: exit {code}")
        print("Retrying", mod, "after error", code, flush=True)
        time.sleep(8)


def build(args):
    start = time.monotonic()
    require(os.name == "nt" and 1 <= args.jobs <= 16, "use Windows and 1 to 16 workers")
    require(0 <= args.reserve_mib <= 1048576 and args.timeout > 0, "invalid resource limit")
    root = args.out.resolve()
    for path in (args.compiler.parent, args.sdk.parent, args.native):
        require(not root.is_relative_to(path.resolve()), "separate output and inputs")
    deps, meta = graph(args.native)
    exe, target, references = prepare(args, root, deps, meta)
    env = environment(root)
    wait_memory(args.reserve_mib)
    p = subprocess.run([exe, "--print-prefix"], env=env, cwd=root, capture_output=True, check=True)
    require(Path(p.stdout.decode().strip()).samefile(root), "unexpected Lean search prefix")
    print("compiler", hash_path(exe), flush=True)

    def compile_one(mod, dep_hashes):
        stem = mod.replace(".", "/")
        stamp = root / "state" / (mod + ".json")
        c = root / "ir" / (stem + ".c")
        o = target / (stem + ".olean")
        outs = {".c": c, **{k: target / (stem + k) for k in
                           (".olean", ".ilean", ".olean.server", ".olean.private", ".ir", ".ir.sig")}}
        prior = digest(stable(dep_hashes))

        def current():
            return dict(deps=prior, hashes={k: hash_path(p) for k, p in outs.items() if p.exists()})

        if stamp.exists():
            old = json.loads(stamp.read_bytes())
            if old == current() and all(k in old["hashes"] for k in (".olean", ".ilean", ".c")):
                return old, True
        c.parent.mkdir(parents=True, exist_ok=True)
        o.parent.mkdir(parents=True, exist_ok=True)
        command = [exe, "-j1", "--root=.", "-o", o, "-i", outs[".ilean"], "-c", c, stem + ".lean"]
        compile_lean(args, root, mod, command, env)
        require(c.is_file() and o.is_file() and outs[".ilean"].is_file(), "missing output")
        data = current()
        record(stamp, data)
        return data, False

    schedule(args, root, deps, references, compile_one, start)


def schedule(args, root, deps, references, compile_one, start):
    """Prefer the longest remaining import chain. Propagate hashes only on success."""
    require(deps and deps.keys() == references.keys() and
            all(n in deps for row in deps.values() for n in row), "incomplete module graph")
    order = list(graphlib.TopologicalSorter(deps).static_order())
    distances = defaultdict(int)
    for mod in reversed(order):
        for parent in deps[mod]:
            distances[parent] = max(distances[parent], distances[mod] + 1)
    sorter = graphlib.TopologicalSorter(deps)
    sorter.prepare()
    todo, running, completed, failed, changed = [], {}, {}, {}, []

    resumed = 0
    print("modules", len(order), "longest chain", max(distances.values()) + 1,
          flush=True)
    with futures.ThreadPoolExecutor(args.jobs) as pool:
        while sorter.is_active():
            for k in sorter.get_ready():
                heapq.heappush(todo, (-distances[k], k))
            while todo and len(running) < args.jobs:
                key = heapq.heappop(todo)[1]
                running[pool.submit(compile_one, key, {k: completed[k] for k in deps[key]})] = key
            if not running:
                break
            finished, _ = futures.wait(running, return_when=futures.FIRST_COMPLETED)
            for job in finished:
                mod = running.pop(job)
                try:
                    data, cached = job.result()
                except (OSError, ValueError, subprocess.SubprocessError) as e:
                    failed[mod] = str(e)
                    print("FAIL", mod, str(e)[:140], flush=True)
                    continue
                resumed += int(cached)
                completed[mod] = digest(stable(data))
                if data["hashes"][".c"] != references[mod]:
                    changed.append(mod)
                    print("DIFFERENT C", mod, flush=True)
                if not cached or len(completed) % 100 == 0:
                    print(len(completed), mod, int(time.monotonic() - start), "s", flush=True)
                sorter.done(mod)
    result = dict(modules=len(order), rebuilt=len(completed), resumed=resumed,
                  matched_c=len(completed) - len(changed), changed_c=sorted(changed), failed=failed,
                  blocked=sorted(set(deps) - completed.keys() - failed.keys()),
                  build_root=digest(stable(completed)))
    record(root / "RESULT.json", result)
    print("completed", len(completed), "matching C", result["matched_c"],
          "failed", len(failed), "blocked", len(result["blocked"]), flush=True)
    require(not failed and len(completed) == len(order) and not changed,
            "see RESULT.json and per-module logs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "native", "sdk", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--reserve-mib", type=int, default=0)
    build(parser.parse_args())
