# SPDX-License-Identifier: MIT OR Apache-2.0
"""Install the actual Lean executable as an archive hard link and compile via its proxy."""
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

manager = Path(sys.argv[1]).resolve()
dist = Path(sys.argv[2]).resolve()
pin = b"6caaee842e9495688c1567e78c0e68dbb96942aa"
lean = dist / "bin/lean"
if subprocess.check_output([lean, "--githash"]).strip() != pin:
    raise SystemExit("expected the official Linux x86-64 distribution of Lean v4.19.0")

with tempfile.TemporaryDirectory() as scratch:
    work = Path(scratch)
    env = dict(HOME=scratch, ELAN_HOME=str(work / "elan"), ELAN_DIST_ARCHIVE_DIR=scratch,
               PATH="/no-external-tools")
    encoded = "leanprover--lean4---v4.19.0"
    root = "lean-4.19.0-linux"
    with tarfile.open(work / (encoded + ".tar"), "w", format=tarfile.GNU_FORMAT) as archive:
        archive.add(lean, f"{root}/libexec/lean-core")
        link = tarfile.TarInfo(f"{root}/bin/lean")
        link.type = tarfile.LNKTYPE
        link.linkname = f"{root}/libexec/lean-core"
        archive.addfile(link)
        for basename in ("libInit_shared.so", "libleanshared.so", "libleanshared_1.so", "Init/Prelude.olean"):
            relative = "lib/lean/" + basename
            archive.add(dist / relative, f"{root}/{relative}")
    def run(*args):
        return subprocess.check_output(args, cwd=work, env=env)

    run(manager, "toolchain", "install", "4.19.0")
    installed = work / "elan/toolchains" / encoded
    assert (installed / "bin/lean").samefile(installed / "libexec/lean-core")
    proxy = manager.with_name("lean")
    assert run(proxy, "+4.19.0", "--githash").strip() == pin
    (work / "Proof.lean").write_text("prelude\nimport Init.Prelude\n"
                                    "theorem hardLinkIdentity (n : Nat) : Eq n n := Eq.refl n\n")
    run(lean, "-o", "expected.olean", "Proof.lean")
    run(proxy, "+4.19.0", "-o", "actual.olean", "Proof.lean")
    artifact = (work / "actual.olean").read_bytes()
    assert artifact == (work / "expected.olean").read_bytes()
    run(manager, "toolchain", "uninstall", "4.19.0")
    assert not installed.exists()
    print(f"archive hard-linked Lean v4.19.0 compiled {len(artifact)} matching .olean bytes")
