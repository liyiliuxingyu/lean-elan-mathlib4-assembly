# SPDX-License-Identifier: MIT OR Apache-2.0
"""Check Elan 4.2.4's offline state report and its configuration side effects."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


STABLE = "leanprover/lean4:v4.19.0"
BETA = "leanprover/lean4:v4.20.0-rc.2"
NIGHTLY = "leanprover/lean4-nightly:nightly-2025-05-02"
OFFLINE = "Cannot fetch latest release tag under `--no-net`"


def dirname(name):
    return name.replace("/", "--").replace(":", "---")


def exercise(manager, root):
    home = root / 'elan "home" \\ 中文'
    inventory = home / "toolchains"
    settings = home / "settings.toml"
    registry = home / "known-projects"
    project = root / 'nested\t"project" \\ 中文'
    nested = project / "inner"
    nested.mkdir(parents=True, exist_ok=True)
    toolchain = project / "lean-toolchain"
    legacy = project / "leanpkg.toml"
    local = project / "local build"
    (local / "bin").mkdir(parents=True, exist_ok=True)
    (local / "bin/lean").touch()
    observations = []

    def seed(default=None, installed=(), override=None):
        shutil.rmtree(home, ignore_errors=True)
        toolchain.unlink(missing_ok=True)
        legacy.unlink(missing_ok=True)
        inventory.mkdir(parents=True)
        lines = ['version = "12"']
        if default:
            lines.append(f'default_toolchain = "{default}"')
        lines.append("[overrides]")
        if override:
            lines.append(f'{json.dumps(str(project), ensure_ascii=False)} = "{override}"')
        settings.write_text("\n".join([*lines, ""]))
        for name in installed:
            (inventory / dirname(name)).mkdir()

    def run(*args, cwd=nested, env_toolchain=None, status=0):
        env = dict(HOME=str(root), ELAN_HOME=str(home), PATH="/nonexistent")
        if env_toolchain is not None:
            env["ELAN_TOOLCHAIN"] = env_toolchain
        result = subprocess.run([manager, "dump-state", *(args or ["--no-net"])],
                                env=env, cwd=cwd, capture_output=True, timeout=8)
        assert result.returncode == status, (env_toolchain, result)
        state = tuple(f.read_bytes() if f.exists() else None for f in (settings, registry))
        observations.append((result.returncode, result.stdout, result.stderr, state))
        if status:
            assert result.stderr and not result.stdout
            return
        if any(arg in ("--help", "-h") for arg in args):
            assert b"elan dump-state [FLAGS]" in result.stdout
            return
        doc = json.loads(result.stdout)
        assert doc["elan_version"] == {"current": "4.2.4", "newest": {"Err": OFFLINE}}
        assert result.stdout == json.dumps(doc, ensure_ascii=False, indent=2).encode()
        return doc["toolchains"]

    seed()
    settings.unlink()
    assert run() == dict(installed=[], default=None, active_override=None, resolved_active=None)
    assert settings.exists() and not registry.exists()
    for args in (["-h"], ["--help"], ["--no-net", "--help"]):
        run(*args)
    for args in (["--bad"], ["--no-net", "extra"], ["--no-net", "--no-net"],
                 ["--json"], ["--delete"], ["-q"], ["--no-net", "--", "extra"]):
        run(*args, status=1)
    run("--no-net=true")
    run("--no-net", "--")

    # A pinned remote reference is a successful resolution even when absent.
    for installed in ([], [NIGHTLY, BETA, STABLE, "owner/other:v4.8.1"]):
        for raw, expected in (("stable", STABLE), ("beta", BETA), ("nightly", NIGHTLY),
                              ("owner/other:stable", STABLE), ("owner/other:nightly", NIGHTLY),
                              ("leanprover/lean4-nightly:beta", BETA)):
            seed(raw, installed)
            active = run()
            report = active["default"]
            assert report["unresolved"]["Remote"]["from_channel"] == raw.split(":")[-1]
            assert active["resolved_active"] == report["resolved"]
            assert report["resolved"] == {"live": {"Err": OFFLINE},
                                           "cached": expected if installed else None}
            toolchain.write_text(raw + "\n")
            data = run()
            assert data["active_override"]["reason"] == {"ToolchainFile": str(toolchain)}
            assert data["resolved_active"] == report["resolved"]
            assert registry.read_text() == str(project)
            alternate = run(env_toolchain="4.18.0")
            assert alternate["active_override"]["reason"] == "Environment"
            assert alternate["resolved_active"]["cached"] == "leanprover/lean4:v4.18.0"
            assert alternate["default"] == report

    seed("stable", [BETA, STABLE, NIGHTLY])
    (inventory / "local").symlink_to(local)
    (inventory / "dangling").symlink_to(root / "missing")
    (inventory / "ignored").touch()
    for name in ("local", "dangling"):
        data = run(env_toolchain=name)
        assert data["active_override"]["unresolved"] == {"Local": {"name": name}}
        assert data["resolved_active"] == {"live": {"Ok": name}, "cached": name}
        assert len(data["installed"]) == 5
    custom = run(env_toolchain="owner/foreign:beta")["resolved_active"]
    assert custom == {"live": {"Err": "channel 'beta' is not supported for custom origin 'owner/foreign'"},
                      "cached": None}
    toolchain.write_text("local build\n")
    assert run()["active_override"]["unresolved"] == {"Path": {"path": str(local)}}
    assert run(env_toolchain=str(local))["resolved_active"]["cached"] == str(local)
    toolchain.unlink()
    legacy.write_text('[package]\nlean_version = "owner/lean:nightly"\n')
    data = run()
    assert data["active_override"]["reason"] == {"LeanpkgFile": str(legacy)}
    assert data["resolved_active"]["cached"] == NIGHTLY
    inside = inventory / dirname(STABLE)
    assert run(cwd=inside)["active_override"]["reason"] == {"InToolchainDirectory": str(inside)}
    seed("nightly", [STABLE, NIGHTLY], override="owner/foreign:stable")
    toolchain.write_text("4.18.0\n")
    data = run()
    assert data["active_override"]["reason"] == {"OverrideDB": str(project)}
    assert data["active_override"]["unresolved"]["Remote"]["from_channel"] is None
    assert data["resolved_active"]["cached"] == "owner/foreign:stable"
    assert not registry.exists()
    for invalid in (b"", b"invalid::name\n", b"\xff\n", b"../absent\n"):
        seed()
        toolchain.write_bytes(invalid)
        run(status=1)
        assert not registry.exists()
    seed("bad::default")
    run(env_toolchain="4.20.0", status=1)
    seed("4.19.0")
    run(env_toolchain="not/valid", status=1)
    seed("stable", [f"owner/lea:v4.{n}.0" for n in range(256)])
    many = run()
    assert len(many["installed"]) == 256
    assert many["resolved_active"]["cached"] == "owner/lea:v4.255.0"
    return observations


def main():
    manager = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        actual = exercise(manager, root)
        if len(sys.argv) > 2:
            official = Path(sys.argv[2]).resolve()
            assert subprocess.check_output([official, "--version"]).startswith(b"elan 4.2.4 (227caca13")
            reference = exercise(official, root)
            assert len(actual) == len(reference)
            for idx, (got, want) in enumerate(zip(actual, reference)):
                assert got == want, (idx, str(got)[:1800], str(want)[:1800])
            print(f"{len(reference)} offline state reports matched Elan 4.2.4")
        env = {"HOME": str(root), "ELAN_HOME": str(root / "offline")}
        for options, selection in (([], "4.19.0"), (["--no-net"], "owner/project:lean-toolchain")):
            result = subprocess.run([manager, "dump-state", *options],
                                    env=dict(env, ELAN_TOOLCHAIN=selection), cwd=root, capture_output=True)
            assert result.returncode == 1 and not result.stdout and result.stderr
        # A Linux directory name may be invalid UTF-8. Emit no partial JSON
        # or invalid project registration in that case.
        directory = root / os.fsdecode(b"invalid-\xff")
        directory.mkdir()
        (directory / "lean-toolchain").write_text("stable")
        for cwd, home in ((root, directory), (directory, root / "offline")):
            (home / "toolchains/local").mkdir(parents=True)
            result = subprocess.run([manager, "dump-state", "--no-net"], cwd=cwd,
                                    env=dict(env, ELAN_HOME=str(home)), capture_output=True)
            assert result.returncode == 1 and not result.stdout and b"UTF-8" in result.stderr
            assert not (home / "known-projects").exists()
        with open(os.devnull, "rb") as stdin, open("/dev/full", "wb") as sink:
            result = subprocess.run([manager, "dump-state", "--no-net"], stdin=stdin, env=env,
                                    cwd=root, stdout=sink, stderr=subprocess.PIPE)
            assert result.returncode == 1
        print(f"Elan dump-state: {len(actual)} local selections, arguments and configuration checks passed")


if __name__ == "__main__":
    main()
