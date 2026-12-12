# SPDX-License-Identifier: MIT OR Apache-2.0
"""Use the installed Elan, Lean and Lake entries with a pinned local release."""
from pathlib import Path
import subprocess
import sys
import tempfile


installer = Path(sys.argv[1]).absolute()
release = Path(sys.argv[2]).resolve()
pin = b"6caaee842e9495688c1567e78c0e68dbb96942aa"

with tempfile.TemporaryDirectory(prefix="elan-init-lean-") as scratch:
    root = Path(scratch)
    home = root / "user home"
    home.mkdir()
    env = dict(HOME=str(home), PATH="")
    installed = home / ".elan/bin"

    def run(*args):
        return subprocess.check_output(args, cwd=root, env=env, timeout=40)

    assert run(release / "bin/lean", "--githash").strip() == pin
    run(installer, "-y", "--no-modify-path", "--default-toolchain=none")
    run(installed / "elan", "toolchain", "link", "local", release)
    run(installed / "elan", "default", "local")
    assert run(installed / "lean", "--githash").strip() == pin
    assert run(installed / "lake", "--version") == run(release / "bin/lake", "--version")
    (root / "Check.lean").write_text(
        "import Std\ntheorem addZeroViaInstalledProxy (n : Nat) : n + 0 = n := by simp\n")
    run(release / "bin/lean", "-o", "reference.olean", "Check.lean")
    run(installed / "lean", "-o", "actual.olean", "Check.lean")
    artifact = (root / "actual.olean").read_bytes()
    assert artifact == (root / "reference.olean").read_bytes()
    run(installed / "elan", "toolchain", "uninstall", "local")
    assert not (home / ".elan/toolchains/local").is_symlink()
    assert run(release / "bin/lean", "--githash").strip() == pin
    print(f"Installed elan-init proxies matched Lake and {len(artifact)} Lean 4.19.0 .olean bytes")
