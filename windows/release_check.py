#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Optional end-to-end Elan check with the original Lean 4.19.0 Windows tar.zst."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from check import check, ROOT


def verify(out, archive, temp):
    # Identify the exact archive used by this test, before executing its tools.
    with archive.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    check(actual == "cf2eab6eb2a688d07bacdfa7fb60751d93f959aca04865ee5656523f6e885c8b", actual)
    desc = "leanprover--lean4---v4.19.0"
    home = temp / "home"
    dist = temp / "dist"
    dist.mkdir()
    shutil.copyfile(archive, dist / (desc + ".tar.zst"))
    env = dict(os.environ, HOME=str(temp), TEMP=str(temp), TMP=str(temp), ELAN_HOME=str(home),
               ELAN_DIST_ARCHIVE_DIR=str(dist))
    for key in ("ELAN_TOOLCHAIN", "LEAN_PATH", "LEAN_SYSROOT", "LEAN_RECURSION_COUNT"):
        env.pop(key, None)
    manager = out / "elan/elan.exe"
    proxy = out / "elan/lean.exe"
    tool = home / "toolchains" / desc

    def invoke(*cmd):
        p = subprocess.run([str(a) for a in cmd], env=env, cwd=temp, capture_output=True, timeout=1200)
        check(p.returncode == 0, cmd, p.returncode, p.stdout[:300], p.stderr[:512])
        return p.stdout

    print("Archive digest matches. Installing in a separate temporary Elan home.", flush=True)
    result = invoke(manager, "toolchain", "install", "4.19.0")
    print(result.decode().strip(), flush=True)
    check(b"4.19.0" in result)
    invoke(manager, "default", "4.19.0")
    check(invoke(proxy, "--githash").strip() == b"6caaee842e9495688c1567e78c0e68dbb96942aa")
    count = sum(1 for p in tool.rglob("*") if p.is_file())
    print(f"Installed {count} files. Proxy resolves to the pinned release.", flush=True)
    data = (ROOT / "windows/examples/Mix.lean").read_bytes() + b"\n#eval mix 7 2\n"
    (temp / "Mix.lean").write_bytes(data)
    check(invoke(proxy, "-j1", "-o", "Mix.olean", "-c", "Mix.c", "Mix.lean").strip() == b"22")
    check(b"l_mix" in (temp / "Mix.c").read_bytes())
    invoke(out / "bin/lean-cache-check.exe", tool / "lib/lean/Init/Core.olean", "imp_intro")
    check(b"Lake version" in invoke(out / "elan/lake.exe", "--version"))
    print("Proxy: #eval = 22, C output, Lake version and imp_intro OK", flush=True)
    invoke(manager, "toolchain", "uninstall", "4.19.0")
    check(not tool.exists())
    print("Uninstalled the isolated copy.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/windows")
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=args.out.resolve().parent, prefix="offline-") as temp:
        verify(args.out.resolve(), args.archive.resolve(), Path(temp))
