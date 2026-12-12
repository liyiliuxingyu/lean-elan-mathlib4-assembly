#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integration tests for native restoration and read-only replay of pinned module closures."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
DECL = "Mathlib.Tactic.DeclarationNames"
HEADER = "Mathlib.Tactic.Linter.Header"
LEAF = "Mathlib.Tactic.Linter.DirectoryDependency"
BATTERIES = "Batteries.Data.Nat.Basic"
ROOTS = [BATTERIES, DECL, HEADER, DECL]
MODULES = {DECL, HEADER, LEAF, BATTERIES}
LIST_BASIC = "Batteries.Data.List.Basic"
LIST_LEAF = "Batteries.CodeAction.Attr"
LIST_ORDER = [LIST_BASIC, "Batteries.Data.List.Init.Lemmas", "Batteries.Tactic.Alias",
              "Batteries.CodeAction.Deprecated", "Batteries.CodeAction.Basic", LIST_LEAF]


def tree_state(root):
    state = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"unexpected symlink {path}")
        if path.is_dir():
            state[path.relative_to(root)] = None
        elif path.is_file():
            state[path.relative_to(root)] = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            raise ValueError(f"unexpected entry {path}")
    return state


def checked(condition, message):
    if not condition:
        raise AssertionError(message)


def exercise(work, reader, corpus, lean):
    libdir = subprocess.check_output([lean, "--print-libdir"], text=True).strip()
    oracle = [sys.executable, HERE / "cache-closure.py", "--reader", reader, "--lean", lean]
    archives = work / "selected archives"
    archives.mkdir()

    def select(modules, *roots):
        listing = subprocess.check_output([*oracle, "--archives", corpus, "list", *roots],
                                          text=True)
        selected = {m: f for m, f, _ in (line.split("\t") for line in listing.splitlines())}
        checked(set(selected) == set(modules), f"unexpected oracle closure: {selected}")
        for name in selected.values():
            shutil.copyfile(corpus / name, archives / name)
        return selected

    # Restrict all restores to precisely four archives. The Python traversal must
    # discover the intermediate/leaf when only DeclarationNames is specified.
    records = select(MODULES, BATTERIES, DECL)
    originals = tree_state(archives)

    reference = work / "reference"
    subprocess.run([*oracle, "--archives", archives, "restore", reference, *ROOTS], check=True)
    expected = tree_state(reference)
    prefix = Path(".lake/build/lib/lean")
    pkg = Path(".lake/packages/batteries") / prefix
    files = {(pkg if mod == BATTERIES else prefix) / (mod.replace(".", "/") + ".olean")
             for mod in MODULES}
    checked({p for p, value in expected.items() if value is not None} == files,
            "unexpected oracle file paths")
    env = dict(os.environ, PATH="", LEAN_PATH="", TMPDIR=str(work))
    publish = work / "publish"
    publish.mkdir()

    def command(dest, *roots, toolchain=libdir):
        return [reader, "--restore-module", dest, archives, toolchain, *roots]

    def reject(label, *args):
        before = tree_state(publish)
        run = subprocess.run(args, cwd=work, env=env, capture_output=True)
        checked(run.returncode == 2 and run.stderr,
                f"{label}: expected a diagnostic and exit 2, got {run.returncode}, {run.stderr!r}")
        checked(tree_state(publish) == before, f"{label}: altered output or left a staging tree")

    # The per-archive command supplies the row bytes and exit status. Specify
    # the expected breadth-first order independently of the native traversal.
    rows = {}

    def read_rows(modules):
        for mod, name in modules.items():
            run = subprocess.run([reader, "--replay-all", archives / name], cwd=work,
                                 env=env, capture_output=True)
            checked(run.returncode in (0, 1) and not run.stderr,
                    f"individual replay of {mod} failed: {run.stderr!r}")
            rows[mod] = b"".join(mod.encode() + b"\t" + line
                                 for line in run.stdout.splitlines(keepends=True))
            checked(run.returncode == int(b"\tunverified\t" in rows[mod]),
                    f"unexpected individual replay status for {mod}")

    def state():
        # ctime also detects same-byte overwrites and temporary staging trees
        # removed before the command returns. Reads can change atime only.
        return {p: p.lstat().st_ctime_ns for p in [work, *work.rglob("*")]}

    def replay(roots, order=(), *, error=None, toolchain=libdir, out=subprocess.PIPE):
        expected_rows = b"".join(rows[m] for m in order)
        before = state()
        run = subprocess.run([reader, "--replay-module", archives, toolchain, *roots],
                             cwd=work, env=env, stdout=out, stderr=subprocess.PIPE)
        checked(state() == before, f"replay of {roots} modified the working tree")
        if error is None:
            status = int(b"\tunverified\t" in expected_rows)
            checked(run.returncode == status and not run.stderr and run.stdout == expected_rows,
                    f"replay of {roots} differs from individual replays in {order}: "
                    f"exit {run.returncode}, {run.stderr!r}")
        else:
            checked(run.returncode == 2 and error in run.stderr,
                    f"replay of {roots}: expected {error!r}, got {run.returncode}, {run.stderr!r}")
            if run.stdout:
                checked(expected_rows.startswith(run.stdout) and run.stdout.endswith(b"\n"),
                        f"replay of {roots} emitted invalid rows before failure")

    read_rows(records)
    checked(rows[HEADER] and rows[BATTERIES] and not rows[LEAF], "unexpected replay fixtures")
    replay([LEAF], [LEAF])  # No theorems, exit 0.
    replay([DECL, BATTERIES, DECL], [DECL, BATTERIES, HEADER, LEAF])
    replay(ROOTS, [BATTERIES, DECL, HEADER, LEAF])
    replay([HEADER, BATTERIES, HEADER], [HEADER, BATTERIES, LEAF])
    replay([], error=b"usage:")
    replay([BATTERIES, "Missing.Root"], error=b"Missing.Root")
    replay(["Mathlib/../Init"], error=b"unknown pinned cache module")
    replay(["Init"], error=b"unknown pinned cache module")
    with open("/dev/full", "wb") as full:
        replay([BATTERIES], error=b"output error", out=full)

    # Repeated roots must be deduplicated while external package paths stay intact.
    dest = publish / "compiled library"
    subprocess.run(command(dest, *ROOTS), check=True, cwd=work, env=env)
    checked(tree_state(dest) == expected, "native paths or content differ from the oracle")
    reject("existing nonempty destination", *command(dest, BATTERIES))
    (publish / "occupied").write_text("keep me")
    reject("destination file", *command(publish / "occupied", BATTERIES))
    pending = publish / "next"
    reject("unknown root after a valid root", *command(pending, BATTERIES, "Missing.Root"))
    reject("malformed root", *command(pending, "Mathlib/../Init"))
    reject("missing roots", *command(pending))
    reject("toolchain-only root", *command(pending, "Init"))
    reject("absent parent", *command(publish / "no parent" / "library", DECL))

    # A partial cache must still serve a disjoint root. Neither a missing nor a
    # parseable but incorrectly hashed transitive input may publish a partial tree.
    leaf = archives / records[LEAF]
    saved = leaf.read_bytes()
    leaf.unlink()
    replay([BATTERIES], [BATTERIES])
    replay([BATTERIES, DECL], [BATTERIES, DECL, HEADER], error=records[LEAF].encode())
    limited = publish / "batteries only"
    subprocess.run(command(limited, BATTERIES), check=True, cwd=work, env=env)
    checked({p: v for p, v in tree_state(limited).items() if v is not None}
            == {p: v for p, v in expected.items() if p in files and p.is_relative_to(pkg)},
            "missing unrelated archive changed the package-only restore")
    reject("missing transitive archive", *command(pending, BATTERIES, DECL))
    leaf.write_bytes(saved[:len(saved) // 2])
    reject("truncated transitive archive", *command(pending, BATTERIES, DECL))
    annotated = saved.replace(b"git=mathlib4@", b"Git=mathlib4@", 1)
    checked(annotated != saved, "fixture lacks the expected version comment")
    leaf.write_bytes(annotated)
    subprocess.run([reader, "--imports", leaf], check=True, stdout=subprocess.DEVNULL, env=env)
    reject("valid module with altered archive checksum", *command(pending, BATTERIES, DECL))
    replay([DECL], [DECL, HEADER], error=b"SHA-256 mismatch")
    leaf.write_bytes(saved)

    partial_lib = work / "partial toolchain"
    partial_lib.mkdir()
    shutil.copyfile(Path(libdir, "Init.olean"), partial_lib / "Init.olean")
    replay([BATTERIES, DECL], [BATTERIES], error=b"Lean/DeclarationRange.olean",
           toolchain=partial_lib)
    reject("missing transitive toolchain input", *command(pending, BATTERIES, DECL,
                                                          toolchain=partial_lib))
    init_file = partial_lib / "Init.olean"
    data = init_file.read_bytes()
    wrong_version = data.replace(b"4.19.0", b"4.18.0", 1)
    checked(wrong_version != data, "missing expected version in toolchain fixture")
    init_file.write_bytes(wrong_version)
    replay([BATTERIES], error=b"Init.olean", toolchain=partial_lib)
    reject("toolchain version mismatch", *command(pending, BATTERIES, toolchain=partial_lib))
    wrong_commit = data.replace(b"6caaee842e9495688c1567e78c0e68dbb96942aa", b"0" * 40, 1)
    checked(wrong_commit != data, "missing expected commit in toolchain fixture")
    init_file.write_bytes(wrong_commit)
    replay([BATTERIES], error=b"Init.olean", toolchain=partial_lib)
    reject("toolchain commit mismatch", *command(pending, BATTERIES, toolchain=partial_lib))
    init_file.unlink()
    (partial_lib / "Init.olean").mkdir()
    reject("toolchain module is a directory", *command(pending, BATTERIES, toolchain=partial_lib))
    checked(tree_state(archives) == originals, "input archives changed")

    # Publication must be exclusive even when two invocations share the output.
    race = publish / "race"
    before = set(publish.iterdir())
    with subprocess.Popen(command(race, *ROOTS), cwd=work, env=env, stderr=subprocess.PIPE) as a, \
         subprocess.Popen(command(race, *ROOTS), cwd=work, env=env, stderr=subprocess.PIPE) as b:
        errors = [a.communicate()[1], b.communicate()[1]]
        checked(sorted([a.returncode, b.returncode]) == [0, 2], f"competing publishes: {errors}")
    checked(tree_state(race) == expected and set(publish.iterdir()) - before == {race},
            "competing publishes left incorrect files")

    # Consume the result with stock Lean, resolving Mathlib and Batteries from
    # separate output package paths. Do this only after the native run ended.
    source = work / "Consume.lean"
    source.write_text("import Mathlib.Tactic.DeclarationNames\nimport Batteries.Data.Nat.Basic\n"
                      "#check Mathlib.Linter.getNamesFrom\nexample : Nat.sqrt 81 = 9 := by decide\n")
    for i, root in enumerate([reference, dest]):
        paths = os.pathsep.join(str(root / p) for p in [prefix, pkg])
        subprocess.run([lean, "-o", f"consume-{i}.olean", source.name], cwd=work,
                       env=dict(os.environ, LEAN_PATH=paths), check=True, stdout=subprocess.DEVNULL)
    checked((work / "consume-0.olean").read_bytes() == (work / "consume-1.olean").read_bytes(),
            "Lean compiler products differ")

    # A six-module package closure crosses the 8 KiB output buffer, with
    # theorem rows in the root, an intermediate module and a transitive leaf.
    package = select(LIST_ORDER, LIST_BASIC)
    read_rows(package)
    checked(sum(len(rows[m]) for m in LIST_ORDER) > 8192 and rows[LIST_LEAF],
            "package fixture lacks a second output block or leaf rows")
    replay([LIST_BASIC, BATTERIES, LIST_BASIC], [LIST_BASIC, BATTERIES, *LIST_ORDER[1:]])
    replay([LIST_LEAF, LIST_BASIC, LIST_LEAF], [LIST_LEAF, *LIST_ORDER[:-1]])
    with open("/dev/full", "wb") as full:
        replay([LIST_BASIC], error=b"output error", out=full)
    package_leaf = archives / package[LIST_LEAF]
    shutil.copyfile(archives / records[BATTERIES], package_leaf)
    replay([LIST_BASIC], LIST_ORDER[:-1], error=b"SHA-256 mismatch")
    package_leaf.unlink()
    replay([LIST_BASIC], LIST_ORDER[:-1], error=package_leaf.name.encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader", type=Path)
    parser.add_argument("archives", type=Path)
    parser.add_argument("lean", help="stock Lean 4.19.0 executable for the independent control")
    opts = parser.parse_args()
    stock = shutil.which(opts.lean)
    if not stock:
        parser.error(f"cannot find Lean: {opts.lean}")
    with tempfile.TemporaryDirectory(prefix="native-closure-") as temporary:
        exercise(Path(temporary), opts.reader.resolve(), opts.archives.resolve(), Path(stock).resolve())
    print("native restoration matched stock Lean, read-only replay matched ten pinned modules, "
          "failure and publication checks passed")
