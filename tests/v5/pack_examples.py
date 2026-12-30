#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make the offline x64 examples ZIP from trusted, locally built inputs."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import tarfile
import tempfile
import zipfile

from proof_fixtures import PIN
from proofs import require

HERE = Path(__file__).resolve().parent
PREFIX = "LeanAsm-Examples/"
SAMPLES = [
    ("SmallNat", "t", 12, 1),
    ("Heterogeneous", "add", 13, 3),
    ("DataFields", "cast", 14, 3),
    ("Bounded", "value", 22, 6),
    ("Indexed", "enter", 11, 5),
    ("Rigid", "long", 9, 2),
    ("Shared", "depth10", 13, 0),
    ("Scoped", "four", 10, 1),
]
PARTS = (".olean", ".olean.server", ".olean.private")


def binaries(win, linux):
    # Read the two known files in memory. Do not extract archive paths.
    with zipfile.ZipFile(win) as z:
        entries = [f for f in z.infolist() if f.filename == "LeanAsm-Windows-x64/bin/lean-v5-check.exe"]
        require(len(entries) == 1 and 0 < entries[0].file_size <= 2**21, "Windows assembly checker")
        pe = z.read(entries[0])
    with tarfile.open(linux, "r:gz") as t:
        entries = [f for f in t if f.name == "LeanAsm-Linux-x64/bin/lean-v5-check"]
        require(len(entries) == 1 and entries[0].isfile() and 0 < entries[0].size <= 2**21,
                "Linux assembly checker")
        with t.extractfile(entries[0]) as file:
            elf = file.read()
    require(pe.startswith(b"MZ") and elf.startswith(b"\x7fELF\x02\x01"), "checker format")
    return {"bin/lean-v5-check.exe": pe, "bin/lean-v5-check": elf}


def inputs(root, tc, work):
    # Compile each source in fresh scratch space with the matching copied SDK.
    lean = tc/"bin"/("lean.exe" if os.name == "nt" else "lean")
    env = dict(os.environ, LEAN_SYSROOT=str(tc), ELAN_HOME=str(work/"unused"),
               LEAN_PATH=os.pathsep.join((str(work), str(tc/"lib/lean"))), LEAN_NUM_THREADS="1",
               TMPDIR=str(work), TEMP=str(work), TMP=str(work), HOME=str(work))
    require(subprocess.check_output([lean, "--githash"], cwd=work, env=env, timeout=300).strip() == PIN,
            "copy the pinned Lean 4.39 toolchain first")
    notices = next((p for p in (tc/"LICENSES/Lean", tc)
                    if (p/"LICENSE").is_file() and (p/"LICENSES").is_file()), None)
    require(notices is not None, "missing Lean notices")
    data = {"LICENSE": (root/"LICENSE").read_bytes(),
            "Lean-LICENSE.txt": (notices/"LICENSE").read_bytes(),
            "Lean-NOTICES.txt": (notices/"LICENSES").read_bytes()}
    for part in PARTS:
        rel = "Init/Prelude"+part
        data["examples/"+rel] = (tc/"lib/lean"/rel).read_bytes()
    for name, _, _, _ in SAMPLES:
        src = name+".lean"
        source = (HERE/src).read_bytes()
        (work/src).write_bytes(source)
        subprocess.run([lean, "-j1", "-o", name+".olean", src], cwd=work, env=env, check=True, timeout=1800)
        data["examples/"+src] = source
        for part in PARTS:
            data["examples/"+name+part] = (work/(name+part)).read_bytes()
    return data


def reports(exe, data, work):
    for name, blob in list(data.items()):
        if name.startswith("examples/"):
            path = work/name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(blob)
    env = dict(os.environ, PATH="", HOME=str(work), TEMP=str(work), TMP=str(work), TMPDIR=str(work),
               LEAN_PATH=str(work/"examples"), ELAN_HOME=str(work/"unused"))
    total = 0
    for name, single, good, unsupported in SAMPLES:
        target = "examples/"+name+".olean"
        for key in (name+"."+single, "--all"):
            p = subprocess.run([exe, "--explain", target, key, "--lean-path"], input=b"",
                               env=env, cwd=work, timeout=900, capture_output=True)
            if key != "--all":
                require(p.returncode == 0 and not p.stdout and not p.stderr,
                        name, p.returncode, p.stderr[:180])
                continue
            require(p.returncode == int(unsupported > 0) and not p.stderr, name, p.returncode, p.stderr[:180])
            lines = p.stdout.decode().splitlines()
            expected = ["module", str(good+unsupported), str(good), str(unsupported), "0"]
            require(len(lines) == good+unsupported+1 and lines[-1].split("\t") == expected,
                    name, lines[-1:])
            states = {}
            for row in lines[:-1]:
                state, theorem, *why = row.split("\t")
                require(theorem.startswith(name+".") and theorem not in states, row)
                require((state == "checked" and not why) or
                        (state == "unsupported" and len(why) == 3), row)
                states[theorem] = state
            require(sum(v == "checked" for v in states.values()) == good and
                    states.get(name+"."+single) == "checked", name)
            data["reports/"+name+".tsv"] = p.stdout
            total += len(states)
    require(total == sum(good+blocked for _, _, good, blocked in SAMPLES), total)


def package(data, output):
    data["Test-Examples.cmd"] = (HERE/"Test-Examples.cmd").read_text(encoding="ascii").replace("\n", "\r\n").encode()
    data["Test-Examples.sh"] = (HERE/"Test-Examples.sh").read_text(encoding="ascii").encode()
    data["README.txt"] = (HERE/"Examples-Readme.txt").read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8-sig")
    lines = [hashlib.sha256(v).hexdigest()+"  "+k+"\n" for k, v in sorted(data.items())]
    data["SHA256SUMS.txt"] = "".join(lines).encode("ascii")
    with zipfile.ZipFile(output, "x") as target:
        for name, blob in sorted(data.items()):
            desc = zipfile.ZipInfo(PREFIX+name, (1980, 1, 1, 0, 0, 0))
            desc.create_system = 3
            mode = 0o755 if name.startswith("bin/") or name.endswith(".sh") else 0o644
            desc.external_attr = (stat.S_IFREG | mode) << 16
            target.writestr(desc, blob, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [PREFIX+name for name in sorted(data)], "unexpected ZIP contents")
        for name, blob in data.items():
            require(z.read(PREFIX+name) == blob, name)
    total = sum(good+blocked for _, _, good, blocked in SAMPLES)
    print(f"Verified {len(data)} files and {total} verdicts, ZIP SHA256 {hashlib.sha256(output.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checker", type=Path, help="local trusted executable matching the package for this OS")
    parser.add_argument("--windows", type=Path, required=True, help="Windows package ZIP")
    parser.add_argument("--linux", type=Path, required=True, help="Linux package tar.gz")
    parser.add_argument("--toolchain", type=Path, required=True, help="copy of the pinned Lean toolchain")
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new ZIP path")
    args = parser.parse_args()
    tc = args.toolchain.resolve(strict=True)
    scratch = args.scratch.resolve(strict=True)
    dest = args.output.resolve()
    if dest.exists() or dest.is_relative_to(tc) or scratch.is_relative_to(tc):
        parser.error("use new output and scratch paths outside the copied toolchain")
    programs = binaries(args.windows, args.linux)
    checker = args.checker.resolve(strict=True)
    require(programs["bin/lean-v5-check"+(".exe" if os.name == "nt" else "")] == checker.read_bytes(),
            "the host checker and the packaged one differ")
    with tempfile.TemporaryDirectory(dir=scratch) as d:
        work = Path(d).resolve()
        data = inputs(HERE.parent.parent, tc, work)
        reports(checker, data, work)
        package({**data, **programs}, dest)


if __name__ == "__main__":
    main()
