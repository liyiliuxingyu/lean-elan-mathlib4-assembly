#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test the assembly-linked Elan with a private home and explicit local toolchains."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "windows"))
from replay import sha, require, record


def run(executable, kit, work):
    require(os.name == "nt", "run on Windows x64")
    exe, kit = executable.resolve(strict=True), kit.resolve(strict=True)
    out = work.resolve()
    require(not out.exists() and not any(out.is_relative_to(p) for p in (exe.parent, kit)),
            "choose a new separate output directory")
    offline = json.loads((kit / "OFFLINE.json").read_bytes())
    binaries = [kit / "bin" / name for name in ("lean.exe", "lake.exe")]
    for p in binaries:
        require(sha(p) == offline["files"]["bin/" + p.name], "changed tool " + p.name)
    base = out / "离线 测试"
    home = base / "home"
    root = home / "elan"
    tmp = base / "temp"
    project = base / "project"
    inner = project / "nested"
    for p in [root / "bin", tmp, inner, home / "Roaming", home / "Local"]:
        p.mkdir(parents=True)
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC", "PROCESSOR_ARCHITECTURE")
           if k in os.environ}
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "Roaming"),
               LOCALAPPDATA=str(home / "Local"), ELAN_HOME=str(root), TEMP=str(tmp), TMP=str(tmp),
               PATH=str(Path(env["SystemRoot"]) / "System32"), LEAN_NUM_THREADS="1")
    checksum = sha(exe)
    for f in ("elan", "lean", "lake"):
        proxy = root / "bin" / (f + ".exe")
        shutil.copyfile(exe, proxy)
        require(sha(proxy) == checksum, "incomplete executable copy")
    tests = []

    def invoke(label, *args, tool="elan", cwd=base, status=0, expect=b"", extra=None):
        program = root / "bin" / (tool + ".exe")
        p = subprocess.run([program, *args], env={**env, **(extra or {})}, cwd=cwd,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=900,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        combined = p.stdout + p.stderr
        (out / (label + ".txt")).write_bytes(combined)
        require(p.returncode == status and expect in combined,
                f"{label} returned {p.returncode}: {combined[-400:]!r}")
        tests.append(dict(test=label, exit=p.returncode))
        print(label, p.returncode, flush=True)
        return p.stdout.decode("utf-8").strip()

    def state(label, cwd=base):
        spec = json.loads(invoke(label, "dump-state", "--no-net", cwd=cwd))
        require(spec["elan_version"]["current"] == "4.2.4" and
                "Err" in spec["elan_version"]["newest"], "unexpected version lookup")
        return spec["toolchains"]

    invoke("version", "--version", expect=b"4.2.4")
    invoke("help", "--help", expect=b"toolchain")
    invoke("recursion", "--version", status=1, extra={"LEAN_RECURSION_COUNT": "10"})
    invoke("empty", "toolchain", "list", expect=b"no installed toolchains")
    initial = state("empty-state")
    require(not initial["installed"] and initial["default"] is None, "home is not isolated")
    invoke("missing-local", "run", "./missing", "lean", "--version", status=1,
           expect=b"no Lean toolchain found")
    invoke("bad-link", "toolchain", "link", "invalid", tmp, status=1)
    invoke("default", "default", kit)
    chosen = state("default-state")
    require(Path(chosen["resolved_active"]["live"]["Ok"]).samefile(kit), "wrong default toolchain")
    for program in ("lean", "lake"):
        where = invoke("which-" + program, "which", program)
        require(Path(where).samefile(kit / "bin" / (program + ".exe")), "wrong " + program)
    lean_version = invoke("run", "run", kit, "lean", "--version", expect=b"4.39.0")
    require(invoke("default-proxy", "--version", tool="lean") == lean_version, "proxy differs")
    require(invoke("explicit-proxy", "+" + str(kit), "--version", tool="lean") == lean_version,
            "explicit toolchain argument differs")
    prefix = invoke("environment", "--print-prefix", tool="lean", extra={"ELAN_TOOLCHAIN": str(kit)})
    require(Path(prefix).samefile(kit), "proxy used the wrong Lean prefix")
    invoke("lake-proxy", "--version", tool="lake", expect=b"Lake version")
    # Only link to a disposable copy. No operation may unlink the actual kit.
    local = base / "local"
    (local / "bin").mkdir(parents=True)
    copy = local / "bin/lean.exe"
    shutil.copyfile(binaries[0], copy)
    invoke("link", "toolchain", "link", "asm-test", local)
    invoke("linked-list", "toolchain", "list", expect=b"asm-test")
    require((root / "toolchains/asm-test").samefile(local), "wrong linked directory")
    (project / "lean-toolchain").write_bytes(b"../local\n")
    where = invoke("nested-project", "which", "lean", cwd=inner)
    require(Path(where).samefile(copy), "relative toolchain was not resolved from the project")
    # Elan 4.2.4 serializes paths for defaults but lists overrides as toolchain names.
    (project / "lean-toolchain").write_bytes((str(kit) + "\n").encode())
    invoke("override", "override", "set", "asm-test", cwd=project)
    invoke("overrides", "override", "list", cwd=inner, expect=b"project")
    require(Path(invoke("override-which", "which", "lean", cwd=inner)).samefile(copy),
            "override did not take precedence")
    invoke("unset", "override", "unset", cwd=project)
    require(Path(invoke("after-unset", "which", "lean", cwd=inner)).samefile(binaries[0]),
            "project toolchain was not restored")
    (project / "lean-toolchain").write_bytes(b"../absent\n")
    invoke("bad-project", "--version", tool="lean", cwd=inner, status=1,
           expect=b"no Lean toolchain found")
    (project / "lean-toolchain").write_bytes((str(kit) + "\n").encode())
    source = project / "演示.lean"
    source.write_bytes("def main : IO Unit := IO.println (6 * 7)\n".encode())
    value = invoke("run-source", "--run", source, tool="lean", cwd=inner)
    require(value == "42", "wrong program result")
    source.write_bytes(b"theorem wrong : False := True.intro\n")
    invoke("reject-proof", source, tool="lean", cwd=inner, status=1, expect=b"Type mismatch")
    final = state("final-state", cwd=inner)
    require(len(final["installed"]) == 1 and Path(final["resolved_active"]["live"]["Ok"]).samefile(kit),
            "unexpected toolchain installed")
    for p in binaries:
        require(sha(p) == offline["files"]["bin/" + p.name], "changed tool " + p.name)
    record(out / "TESTS.json", dict(version="4.2.4", sha256=checksum, tests=tests,
           lean=offline["files"]["bin/lean.exe"], lake=offline["files"]["bin/lake.exe"],
           output_sha256=hashlib.sha256(value.encode()).hexdigest()))
    print("Passed", len(tests), "Elan CLI and proxy cases", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("exe", "kit", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    run(args.exe, args.kit, args.out)
