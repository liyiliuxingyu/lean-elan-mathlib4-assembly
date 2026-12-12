# SPDX-License-Identifier: MIT OR Apache-2.0
"""Exercise offline elan-init in disposable homes, optionally against 4.2.4."""
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import sys
import tempfile


FLAGS = ["-y", "--no-modify-path"]
NONE = [*FLAGS, "--default-toolchain", "none"]
TOOLS = ("lean", "leanpkg", "leanchecker", "leanc", "leanmake", "lake")
FIXED = "leanprover/lean4:v4.19.0"
RELEASE = "leanprover--lean4---v4.19.0"


def environment(root):
    # The two proxy addresses force upstream to exercise its cached-channel branch.
    return dict(HOME=str(root), PATH="", ELAN_INIT_SKIP_SUDO_CHECK="yes",
                http_proxy="http://127.0.0.1:1", https_proxy="http://127.0.0.1:1")


def check_bin(home, manager):
    directory = home / "bin"
    assert {p.name for p in directory.iterdir()} == {"elan", *TOOLS}
    installed = directory / "elan"
    assert installed.read_bytes() == manager.read_bytes() and not installed.samefile(manager)
    assert installed.stat().st_nlink == 7 and (installed.stat().st_mode & 0o7777) == 0o755
    for path in directory.iterdir():
        assert not path.is_symlink() and installed.samefile(path), path


def exercise(root, manager, probe):
    env = environment(root)
    home = root / ".elan"
    profile = root / ".profile"
    profile.write_bytes(b"# leave this alone\n")
    installer = root / "elan-init"
    installer.symlink_to(manager)
    setup = root / "elan-setup (2).exe"
    setup.symlink_to(manager)
    observations = []

    def run(*args, tool=installer, status=0):
        result = subprocess.run([tool, *args], cwd=root, env=env, timeout=8, capture_output=True)
        assert result.returncode == status, result
        assert profile.read_bytes() == b"# leave this alone\n"
        state = []
        for name in ("env", "settings.toml", "known-projects"):
            path = home / name
            state.append((path.stat().st_mode, path.read_bytes()) if path.exists() else None)
        observations.append((result.returncode, result.stdout, result.stderr, state))
        return result

    for flag in ("-h", "--help", "-V", "--version"):
        assert run(flag).stdout.startswith(b"elan-init 4.2.4 ")
    assert not home.exists()
    run(*NONE)
    check_bin(home, manager)
    assert {p.name for p in home.iterdir()} == {"env", "bin"}
    assert (home / "env").read_bytes() == b'export PATH="$HOME/.elan/bin:$PATH"\n'
    run("--no-modify-path", "-yv", "--default-toolchain=4.19.0", tool=setup)
    check_bin(home, manager)
    settings = home / "settings.toml"
    saved = settings.read_bytes()
    assert saved.startswith(b'default_toolchain = "4.19.0"\n')
    run(*NONE)
    assert settings.read_bytes() == saved
    # A fixed default configures a name without fetching or running Lean.
    assert not (home / "toolchains").exists()
    target = home / "toolchains" / RELEASE / "bin"
    target.mkdir(parents=True)
    for name in TOOLS:
        shutil.copy(probe, target / name)
    for name in TOOLS:
        result = run("space arg", "", "+later", tool=home / "bin" / name, status=37)
        assert result.stdout.startswith(os.fsencode(target / name) + b"\nspace arg\n\n+later\n")
        assert f"ELAN_TOOLCHAIN={FIXED}\n".encode() in result.stdout
    # The implicit stable lookup can resolve to an existing installation.
    run(*FLAGS)
    assert settings.read_bytes().startswith(b'default_toolchain = "stable"\n')
    assert (target / "lean").exists()
    check_bin(home, manager)
    run("toolchain", "list", tool=home / "bin/elan")
    # Reinstall over a mix of missing, regular and symlinked proxy names.
    (home / "bin/lake").unlink()
    (home / "bin/lean").unlink()
    (home / "bin/lean").write_bytes(b"old")
    (home / "bin/leanc").unlink()
    (home / "bin/leanc").symlink_to(profile)
    env["ELAN_HOME"] = str(home) + "/"
    run(*FLAGS, "--default-toolchain", FIXED)
    check_bin(home, manager)
    assert (home / "env").read_bytes() == b'export PATH="$HOME/.elan/bin:$PATH"\n'
    # Explicit homes can be absolute or relative to the invocation directory.
    home = root / "nested" / "elan 路径"
    env["ELAN_HOME"] = str(home.relative_to(root))
    run("--default-toolchain", "4.19.0", "--verbose", *FLAGS)
    check_bin(home, manager)
    assert (home / "env").read_text() == f'export PATH="{home}/bin:$PATH"\n'
    env["ELAN_HOME"] = str(home)
    registry = home / "known-projects"
    registry.write_bytes(b"/old-project")
    settings = home / "settings.toml"
    settings.write_text('version = "12"\ntelemetry = true\n[overrides]\n"/project" = "dev"\n')
    run(*FLAGS, "--default-toolchain", str(target.parent))
    assert b'telemetry = true' in settings.read_bytes() and b'"/project" = "dev"' in settings.read_bytes()
    assert registry.read_bytes() == b"/old-project"
    run("which", "lean", tool=home / "bin/elan")
    # Validate a bad selection after installing the executable and proxies,
    # before writing settings or env, as in self_update::install.
    for i, invalid in enumerate(("", "4:19:0", "./absent")):
        home = root / f"invalid-{i}"
        env["ELAN_HOME"] = str(home)
        assert run(*FLAGS, "--default-toolchain=" + invalid, status=1).stderr
        check_bin(home, manager)
        assert {p.name for p in home.iterdir()} == {"bin"}
        shutil.rmtree(home)
    return observations


def failure_cases(root, installer):
    home = root / ".elan"
    env = environment(root)
    options = dict(cwd=root, env=env, timeout=8, capture_output=True)

    def reject(*args, **kwargs):
        result = subprocess.run([installer, *args], **options, **kwargs)
        assert result.returncode == 1 and not result.stdout and result.stderr, result

    for bad in ([], ["-y"], ["--no-modify-path"], [*NONE, "-y"], [*NONE, "--bad"],
                [*FLAGS, "--default-toolchain"], [*NONE, "--default-toolchain=none"]):
        reject(*bad)
        assert not home.exists()
    reject(*FLAGS)  # stable is not cached, but the manager has been installed.
    check_bin(home, installer)
    assert not (home / "env").exists() and not (home / "settings.toml").exists()
    shutil.rmtree(home)
    home.mkdir()
    directory = home / "bin"
    external = root / "external"
    external.mkdir()
    directory.symlink_to(external)
    reject(*NONE)
    assert not list(external.iterdir())
    directory.unlink()
    directory.mkdir()
    marker = directory / "elan"
    marker.write_bytes(b"original")
    (directory / "lake").mkdir()
    reject(*NONE)
    assert marker.read_bytes() == b"original"
    (directory / "lake").rmdir()

    def limit():
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (16, 16))

    reject(*NONE, preexec_fn=limit)
    assert marker.read_bytes() == b"original" and list(directory.iterdir()) == [marker]
    # A link to someone else's env file must not redirect a write.
    saved = external / "env"
    saved.write_bytes(b"keep")
    (home / "env").symlink_to(saved)
    jobs = [subprocess.Popen([installer, *NONE], cwd=root, env=env) for _ in range(6)]
    for job in jobs:
        assert job.wait(timeout=8) == 0
    check_bin(home, installer)
    assert saved.read_bytes() == b"keep" and not (home / "env").is_symlink()
    assert set(home.iterdir()) == {directory, home / "env"}
    # A redirected settings file must not deadlock the installer's bin/ lock.
    (home / "settings.toml").symlink_to("bin/settings.toml")
    subprocess.run([installer, *FLAGS, "--default-toolchain", "4.19.0"], check=True, **options)
    assert (directory / "settings.toml").read_bytes().startswith(b'default_toolchain = "4.19.0"')
    # Test shell escaping for custom homes that would otherwise interpolate.
    env["ELAN_HOME"] = str(root / 'a "$HOME" \\ `pwd`')
    subprocess.run([installer, *NONE], check=True, **options)
    result = subprocess.run(["/bin/sh", "-c", '. "$ELAN_HOME/env"; printf %s "$PATH"'],
                            check=True, **options)
    assert result.stdout == os.fsencode(env["ELAN_HOME"] + "/bin:")


if __name__ == "__main__":
    os.umask(0o022)
    init = Path(sys.argv[1]).absolute()
    probe = Path(sys.argv[2]).resolve()
    with tempfile.TemporaryDirectory(prefix="setup-check-") as d:
        root = Path(d) / "fixture"
        root.mkdir()
        observations = exercise(root, init.resolve(), probe)
        shutil.rmtree(root)
        root.mkdir()
        failure_cases(root, init)
        if len(sys.argv) > 3:
            oracle = Path(sys.argv[3]).resolve(strict=True)
            assert oracle.read_bytes() != init.read_bytes(), "oracle must be the official 4.2.4 binary"
            shutil.rmtree(root)
            root.mkdir()
            reference = exercise(root, oracle, probe)
            assert len(observations) == len(reference)
            for i, (actual, expected) in enumerate(zip(observations, reference)):
                assert actual == expected, (i, actual, expected)
        print(f"elan-init offline installation, proxy execution and failures passed "
              f"({len(observations)} calls{', compared with 4.2.4' if len(sys.argv) > 3 else ''})")
