#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the assembly-linked Lean kernel on the trusted offline snapshot."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess

ROOTS = {
    "Mathlib": ("Mathlib",),
    "Lake": ("Lake.All", "LakeMain"),
    "Leanc": ("Leanc",),
    "LeanChecker": ("LeanChecker",),
    "LeanExport": ("LeanExport",),
    "LeanIR": ("LeanIR",),
}
FIELDS = ("constants", "unsafe_or_partial", "axioms", "theorems",
          "duplicates_rechecked", "direct_sorry")
COVERAGE = tuple(k for k in FIELDS if k != "duplicates_rechecked")
CONTROL = b"Controls passed: valid copy accepted, bad fresh and duplicate proofs rejected"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path, data):
    """Keep incomplete results separate from successfully validated reports."""
    tmp = path.with_suffix(path.suffix + ".partial")
    tmp.write_bytes(data)
    tmp.replace(path)


def record(path, meta):
    write(path, (json.dumps(meta, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode())


def inventory(path):
    # Stage 33's separate assembly reader, cross-checked with readModuleDataParts.
    expected = {}
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["view"] != "full":
                continue
            name = r["module"]
            require(name not in expected, "duplicate inventory module " + name)
            expected[name] = r["library"], int(r["declarations"]), int(r["theorem"])
    require((len(expected), sum(x[1] for x in expected.values()), sum(x[2] for x in expected.values()))
            == (12120, 884765, 585804), "wrong inventory snapshot")
    return expected


def parse(data, expected):
    lines = data.decode("utf-8").splitlines()
    require(lines and lines[0].split("\t") == ["module", *FIELDS], "unexpected result header")
    result = {}
    for line in lines[1:]:
        name, *raw = line.split("\t")
        require(name in expected and name not in result, "unexpected or repeated module " + name)
        require(len(raw) == len(FIELDS) and all(n.isascii() and n.isdigit() for n in raw),
                "bad row " + name)
        stats = dict(zip(FIELDS, map(int, raw)))
        _, constants, theorems = expected[name]
        require((stats["constants"], stats["theorems"]) == (constants, theorems),
                "record count differs from inventory: " + name)
        require(stats["unsafe_or_partial"] + stats["axioms"] + theorems <= constants and
                stats["duplicates_rechecked"] <= theorems and stats["direct_sorry"] <= theorems,
                "inconsistent counters " + name)
        result[name] = stats
    require(result, "empty replay")
    return result


def validate(table, errors, expected, tag, roots, signature):
    rows = parse(table.read_bytes(), expected)
    want = [f"Accepted {len(rows)} modules".encode()]
    if tag == "Controls":
        want.insert(0, CONTROL)
        require(set(rows) == {"Init.Prelude"}, "self-test did not replay Init.Prelude")
    else:
        require(set(roots) <= rows.keys(), "a requested root was not replayed")
    require(errors.read_bytes().splitlines() == want, "incomplete acceptance message: " + tag)
    totals = {k: sum(r[k] for r in rows.values()) for k in FIELDS}
    return rows, dict(tag=tag, roots=list(roots), modules=len(rows), **totals, inputs=signature,
                      table_sha256=sha(table), log_sha256=sha(errors))


def run_case(tag, roots, cfg):
    out, exe, kit, expected, signature, reserve = cfg
    table, log, report = (out / (tag + ext) for ext in (".tsv", ".log", ".json"))
    if report.exists():
        rows, hit = validate(table, log, expected, tag, roots, signature)
        require(json.loads(report.read_bytes()) == hit, "changed result or inputs: " + tag)
        print("Verified", tag, len(rows), "modules", flush=True)
        return rows, hit
    tmp = out / ("tmp-" + tag)
    tmp.mkdir(exist_ok=True)
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC") if k in os.environ}
    env.update(PATH=os.pathsep.join(map(str, (kit / "bin", Path(env["SystemRoot"]) / "System32"))),
               TEMP=str(tmp), TMP=str(tmp), HOME=str(tmp), USERPROFILE=str(tmp),
               LEAN_NUM_THREADS="1", LEAN_SYSROOT=str(kit), LEANASM_RESERVE_MIB=str(reserve))
    print("Replaying", tag, "->", table, flush=True)
    with table.open("wb") as stream, log.open("wb") as diag:
        reply = subprocess.run([exe, *roots], cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                               stdout=stream, stderr=diag,
                               creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)
    require(reply.returncode == 0, f"{tag}: exit {reply.returncode}, see {log}")
    rows, meta = validate(table, log, expected, tag, roots, signature)
    record(report, meta)
    print("Accepted", tag, len(rows), "modules", meta["theorems"], "theorem records,",
          meta["duplicates_rechecked"], "duplicate bodies checked again", flush=True)
    return rows, meta


def merge(groups, expected):
    """Count modules once. The choice of first occurrence of a theorem depends
    on import order, so duplicate counts belong only to individual runs."""
    items = {}
    for tag, (rows, _) in groups.items():
        for name, stats in rows.items():
            counts = {k: stats[k] for k in COVERAGE}
            if name in items:
                require(items[name][1] == counts, "different counts across roots: " + name)
            else:
                items[name] = tag, counts
    require(items.keys() == expected.keys(), "missing modules: " +
            str(sorted(expected.keys() - items.keys())[:10]))
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    writer.writerow(["library", "module", "first_run", *COVERAGE])
    libraries = {}
    for name in sorted(items):
        tag, counts = items[name]
        lib = expected[name][0]
        writer.writerow([lib, name, tag, *counts.values()])
        totals = libraries.setdefault(lib, Counter())
        totals["modules"] += 1
        totals.update(counts)
    totals = {k: sum(c[k] for c in libraries.values()) for k in ["modules", *COVERAGE]}
    return buf.getvalue().encode(), libraries, totals


def check_solver(kit, manifest, link):
    """The replay driver must use the solver recorded with this compiler."""
    key = "reports/SOLVER.json"
    expected = manifest["files"].get(key)
    require(expected == link.get("solver_build_sha256") == manifest.get("solver_build_sha256"),
            "mixed solver builds")
    if expected is not None:
        solver = kit / key
        require(solver.resolve().is_relative_to(kit) and sha(solver) == expected, "changed solver report")
        files = json.loads(solver.read_bytes())["files"]
        require(files["libcadical.a"] == link["runtime"]["libcadical.a"], "different solver library")


def execute(args):
    require(os.name == "nt", "use modern x64 Windows")
    exe, kit, modules = (p.resolve(strict=True) for p in (args.exe, args.kit, args.modules))
    out = args.out.resolve()
    require(not out.is_relative_to(kit) and not out.is_relative_to(exe.parent),
            "choose a separate report folder")
    info = kit / "OFFLINE.json"
    manifest = json.loads(info.read_bytes())
    expected = inventory(modules)
    listed = {n[9:-6].replace("/", ".") for n in manifest["files"]
              if n.startswith("lib/lean/") and n.endswith(".olean")}
    require(manifest["modules"] == len(expected) and listed == expected.keys(),
            "offline kit and inventory name different modules")
    link = json.loads((exe.parent / "LINK.json").read_bytes())
    check_solver(kit, manifest, link)
    signature = dict(exe=sha(exe), kit=sha(info), inventory=sha(modules))
    require(signature["exe"] == link["files"][exe.name] and
            link["cpp_build_sha256"] == manifest["files"]["reports/RUNTIME.json"] and
            link["archive_sha256"] == json.loads((kit / "reports/NATIVE.json").read_bytes())["archive_sha256"],
            "driver or assembly build mismatch")
    if args.verify_inputs:
        for name, digest in manifest["files"].items():
            path = (kit / name).resolve(strict=True)
            require(path.is_relative_to(kit) and sha(path) == digest, "file differs: " + name)
        print("Verified", len(manifest["files"]), "offline files", flush=True)
    out.mkdir(exist_ok=True, parents=True)
    require(0 <= args.reserve_mib <= 1048576, "reserve must be 0..1048576 MiB")
    cfg = out, exe, kit, expected, signature, args.reserve_mib
    if args.case != "all":
        if args.case == "Controls":
            run_case("Controls", ("--self-test",), cfg)
        elif args.case == "Init":
            run_case("Init", ("Init",), cfg)
        else:
            run_case(args.case, ROOTS[args.case], cfg)
        return
    _, controls = run_case("Controls", ("--self-test",), cfg)
    groups = {tag: run_case(tag, roots, cfg) for tag, roots in ROOTS.items()}
    data, libraries, totals = merge(groups, expected)
    write(out / "COVERAGE.tsv", data)
    record(out / "RESULT.json", dict(inputs=signature, controls=controls, libraries=libraries,
                                      runs={k: r[1] for k, r in groups.items()}, totals=totals,
                                      coverage_sha256=sha(out / "COVERAGE.tsv")))
    print("Complete:", totals, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="unpacked offline kit")
    parser.add_argument("--exe", type=Path, required=True, help="ReplayModules.exe next to LINK.json")
    parser.add_argument("--modules", type=Path, required=True, help="Stage 33 MODULES.tsv")
    parser.add_argument("--out", type=Path, required=True, help="work folder, one writer per case")
    parser.add_argument("--case", choices=("Controls", "Init", *ROOTS, "all"), default="Controls")
    parser.add_argument("--verify-inputs", action="store_true", help="hash every installed kit file")
    parser.add_argument("--reserve-mib", type=int, default=0,
                        help="pause between modules below this free physical or commit level")
    execute(parser.parse_args())
