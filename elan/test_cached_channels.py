# SPDX-License-Identifier: MIT OR Apache-2.0
"""Verify real manager entry points with offline channel resolution in a temporary home."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile


STABLE = "other/repo:v4.21.0"
PREVIOUS = "leanprover/lean4:v4.9.0"
BETA = "leanprover/lean4:v4.22.0-rc.12"
NIGHTLY = "leanprover/lean4-nightly:nightly-2025-05-01"
RELEASES = [PREVIOUS, STABLE, BETA, NIGHTLY, "other/repo:v4.22.0-rc.2",
            "other/repo:nightly-2025-04-29", "other/repo:v999999999999999999999.0.0"]
OFFLINE = "http://127.0.0.1:9"


def encoded(descriptor):
    return descriptor.replace("/", "--").replace(":", "---")


def run_suite(manager, root):
    home = root / "home"
    tools = home / "toolchains"
    project = root / "project"
    nested = project / "sub"
    nested.mkdir(parents=True, exist_ok=True)
    new = project / "lean-toolchain"
    old = project / "leanpkg.toml"
    settings = home / "settings.toml"
    registry = home / "known-projects"
    driver = root / "drivers"
    driver.mkdir(exist_ok=True)
    for name in ("lean", "lake"):
        alias = driver / name
        alias.unlink(missing_ok=True)
        alias.symlink_to(manager)
    env = dict(HOME=str(root), ELAN_HOME=str(home), PATH="/usr/bin:/bin",
               https_proxy=OFFLINE, HTTPS_PROXY=OFFLINE, ALL_PROXY=OFFLINE)
    outcomes = []

    def seed(default=None, releases=RELEASES):
        shutil.rmtree(home, ignore_errors=True)
        tools.mkdir(parents=True)
        new.unlink(missing_ok=True)
        old.unlink(missing_ok=True)
        lines = ['version = "12"']
        if default:
            lines.append(f'default_toolchain = "{default}"')
        settings.write_text("\n".join([*lines, "[overrides]", ""]))
        for name in releases:
            bindir = tools / encoded(name) / "bin"
            bindir.mkdir(parents=True)
            for binary in ("lean", "lake"):
                path = bindir / binary
                path.write_text('#!/bin/sh\nif [ "$1" = --version ]; then echo "Lean test"; exit 0; fi\n'
                                'printf "%s\\n" "$ELAN_TOOLCHAIN" "$@"\nexit 37\n')
                path.chmod(0o755)

    def call(args, *, alias=None, channel=None, status=0, warnings=()):
        e = env if not channel else dict(env, ELAN_TOOLCHAIN=channel)
        cmd = driver / alias if alias else manager
        proc = subprocess.run([cmd, *args], cwd=nested, env=e, capture_output=True, timeout=10)
        observed = [x for x in proc.stderr.decode().splitlines() if x.startswith("warning:")]
        expected = [f"warning: failed to query latest release, using existing version '{d}'"
                    for d in warnings]
        assert (proc.returncode, observed) == (status, expected), (args, proc, observed, expected)
        state = (settings.read_text(), registry.read_text() if registry.exists() else None,
                 sorted(item.name for item in tools.iterdir()))
        outcomes.append((proc.returncode, proc.stdout, proc.stderr, state))
        return proc.stdout.decode()

    for channel, release in (("stable", STABLE), ("beta", BETA), ("nightly", NIGHTLY),
                             ("example/custom:stable", STABLE), ("example/custom:nightly", NIGHTLY),
                             ("leanprover/lean4-nightly:beta", BETA)):
        seed(channel)
        expected_binary = str(tools / encoded(release) / "bin/lean") + "\n"
        assert call(["which", "lean"], warnings=[release]) == expected_binary
        assert release in call(["show"], warnings=[release, release])
        seed()
        assert call(["which", "lean"], channel=channel, warnings=[release]) == expected_binary
        assert call(["run", channel, "lean", "a b", ""], status=37, warnings=[release]
                    ) == f"{release}\na b\n\n"
        new.write_text(f"\t{channel}\nignored\n")
        assert call(["which", "lean"], warnings=[release]) == expected_binary
        assert registry.read_text() == str(project)
        assert "overridden by" in call(["show"], warnings=[release])
        for binary in ("lean", "lake"):
            assert call(["arg"], alias=binary, status=37, warnings=[release]) == f"{release}\narg\n"
        assert call(["+" + channel, "first"], alias="lean", channel="unused",
                    status=37, warnings=[release]) == f"{release}\nfirst\n"
        gc = json.loads(call(["toolchain", "gc", "--json"], warnings=[release]))
        assert gc["used_toolchains"] == [dict(user=str(project), toolchain=release)]
        new.unlink()
        old.write_text(f'[package]\nlean_version = "{channel}"\n')
        assert call(["which", "lean"], warnings=[release]) == expected_binary
        call(["override", "set", channel], warnings=[release])
        assert release in settings.read_text()
        assert call(["which", "lean"]) == expected_binary
        call(["toolchain", "install", channel, channel], warnings=[release, release])

    seed()
    call(["uninstall", "stable", "stable", "beta", "nightly"],
         warnings=[STABLE, PREVIOUS, BETA, NIGHTLY])
    assert all(not (tools / encoded(n)).exists() for n in (STABLE, PREVIOUS, BETA, NIGHTLY))

    # Force multiple 64 KiB list arenas, then rescan after each removal.
    seed(releases=[STABLE, PREVIOUS])
    for n in range(384):
        (tools / ("extra--repo---" + "x" * 195 + str(n))).mkdir()
    call(["toolchain", "remove", "stable", "stable"], warnings=[STABLE, PREVIOUS])
    assert len(list(tools.iterdir())) == 384

    seed(releases=[STABLE, PREVIOUS, BETA])
    new.write_text("stable\n")
    registry.write_text(str(project))
    call(["toolchain", "gc", "--delete"], warnings=[STABLE])
    assert [item.name for item in tools.iterdir()] == [encoded(STABLE)]

    seed("stable")
    (tools / "stable").symlink_to(tools / encoded(PREVIOUS))
    assert call(["which", "lean"]) == str(tools / "stable/bin/lean") + "\n"
    assert call(["run", "any/origin:stable", "lean", "ok"], status=37) == "stable\nok\n"
    return outcomes


def failure_checks(manager, base):
    home = base / "home"
    tools = home / "toolchains"
    project = base / "project"
    project.mkdir(parents=True)
    tools.mkdir(parents=True)
    (home / "settings.toml").write_text('version = "12"\n[overrides]\n')
    registry = home / "known-projects"
    registry.write_text(str(project))
    keep = tools / encoded(PREVIOUS)
    keep.mkdir()
    for name in ("beta", "nightly", "example/repo:beta", "example/repo:lean-toolchain"):
        (project / "lean-toolchain").write_text(name)
        for args in (["which", "lean"], ["toolchain", "gc", "--delete"]):
            result = subprocess.run([manager, *args], cwd=project, env=dict(HOME=str(base), ELAN_HOME=str(home)),
                                    capture_output=True, timeout=10)
            assert result.returncode == 1 and not result.stdout and result.stderr, (name, result)
            assert list(tools.iterdir()) == [keep]
    # In one install process a newly added archive must affect the next lookup.
    new = "leanprover/lean4:v5.1.0"
    archives = base / "archives"
    archives.mkdir()
    with tarfile.open(archives / (encoded(new) + ".tar"), "w", format=tarfile.USTAR_FORMAT) as archive:
        compiler = b"#!/bin/sh\necho Lean-fixture\n"
        info = tarfile.TarInfo("release/bin/lean")
        info.size = len(compiler)
        info.mode = 0o755
        archive.addfile(info, io.BytesIO(compiler))
    result = subprocess.run([manager, "install", "stable", "5.1.0", "stable"], cwd=base,
                            env=dict(HOME=str(base), ELAN_HOME=str(home), ELAN_DIST_ARCHIVE_DIR=str(archives)),
                            capture_output=True, timeout=10)
    assert result.returncode == 0, result
    warnings = [line for line in result.stderr.decode().splitlines() if line.startswith("warning:")]
    assert [line.split("'")[1] for line in warnings] == [PREVIOUS, new], result
    assert (tools / encoded(new) / "bin/lean").read_bytes() == compiler
    return 8


if __name__ == "__main__":
    manager = Path(sys.argv[1]).absolute()
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        results = run_suite(manager, base)
        if len(sys.argv) == 3:
            oracle = Path(sys.argv[2]).absolute()
            version = subprocess.check_output([oracle, "--version"])
            assert version.startswith(b"elan 4.2.4 (227caca13"), version
            reference = run_suite(oracle, base)
            for i, (left, right) in enumerate(zip(results, reference, strict=True)):
                assert left == right, (i, left, right)
        failures = failure_checks(manager, base / "unresolved")
        suffix = " matched official Elan 4.2.4" if len(sys.argv) == 3 else " passed"
        print(f"elan cached channels: {len(results)} manager calls{suffix}; {failures} offline failure checks and local archive install/refresh passed")
