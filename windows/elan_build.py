#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build Elan from the pinned upstream tarball in an isolated Windows directory.

Run only with trusted tools and a private, prepared Cargo cache. All compiler
wrappers, Rust target files and native compiler outputs stay in the work area.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib

from elan_native import TARGET, canonical, require, rust_arguments, windows_env
from rebuild_sdk import hash_path, wait_memory

HERE = Path(__file__).resolve().parent
COMMIT = "227caca133724d5516bee25c2aeb3e609478f2d8"
TREE = "cf9003cae82cb3e492a9addfdf82d6049e4e437c"
FLAGS = ["-Ccodegen-units=1", "--emit=obj", "-Cllvm-args=-x86-asm-syntax=intel",
         "-Clink-arg=-Wl,--no-insert-timestamp"]


def git_id(kind, content):
    # Compare with the tree ID of the pinned commit, including Unix modes.
    head = kind + b" " + str(len(content)).encode("ascii") + b"\0"
    return hashlib.sha1(head + content).digest()


def tree(path, base, modes):
    entries = []
    for p in path.iterdir():
        require(p.resolve() == p, "unexpected redirection inside source tree")
        if p.is_dir():
            value = tree(p, base, modes)
            mode = "40000"
        else:
            value = git_id(b"blob", p.read_bytes())
            mode = modes[p.relative_to(base).as_posix()]
        name = p.name.encode("utf-8")
        entries.append((name + (b"/" if p.is_dir() else b""), mode.encode() + b" " + name + b"\0" + value))
    return git_id(b"tree", b"".join(e[1] for e in sorted(entries)))


def checkout(archive, source):
    source.mkdir(parents=True)
    modes = {}
    with tarfile.open(archive, mode="r:gz") as t:
        for item in t:
            if item.isdir():
                continue
            require(item.isfile() and item.size < 10 << 20
                    and item.name.startswith("elan-" + COMMIT + "/"), "unexpected archive member")
            name = item.name.split("/", 1)[1]
            target = source / name
            require(not set(name.split("/")).intersection(("", ".", ".."))
                    and not re.search(r'[\x00-\x1f\\:*?"<>|]', name)
                    and target.resolve().is_relative_to(source) and name not in modes,
                    "bad source name")
            modes[name] = "100755" if item.mode & 0o111 else "100644"
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as dst, t.extractfile(item) as src:
                shutil.copyfileobj(src, dst)
    require(len(modes) == 68 and tree(source, source, modes).hex() == TREE,
            "sources differ from the pinned Git tree")
    return modes


def crates(source, cache):
    lock = tomllib.loads((source / "Cargo.lock").read_text(encoding="utf-8"))
    result = {}
    for pkg in lock["package"]:
        if "source" not in pkg:
            continue
        require(pkg["source"] == "registry+https://github.com/rust-lang/crates.io-index",
                "unsupported dependency source")
        archive = pkg["name"] + "-" + pkg["version"] + ".crate"
        files = list((cache / "registry/cache").glob("index.crates.io-*/" + archive))
        require(files and all(hash_path(f) == pkg["checksum"] for f in files),
                "missing or different Cargo cache entry: " + archive)
        result[archive] = pkg["checksum"]
    require(len(result) == 268, "wrong Cargo.lock")
    return result


def build(args):
    require(os.name == "nt" and 1 <= args.jobs <= 16 and 0 <= args.reserve_mib <= 1048576,
            "use x64 Windows with 1..16 jobs and a valid memory reserve")
    root = args.out.resolve()
    rust, mingw, cache = (p.resolve(strict=True) for p in (args.rust, args.mingw, args.cargo_home))
    msys = [p.resolve(strict=True) for p in args.msys_bin]
    inputs = [rust, mingw, cache, *msys]
    ssl = args.openssl.resolve(strict=True) if args.openssl else None
    if ssl:
        inputs.append(ssl)
    require(not any(root.is_relative_to(p) or p.is_relative_to(root) for p in inputs) and
            not args.archive.resolve(strict=True).is_relative_to(root),
            "keep the work directory separate from the tools and archives")
    require(args.resume == root.is_dir() and not (root / "SOURCE.json").exists(),
            "choose a new work directory or --resume an interrupted build")
    require(not any(ch in str(root) for ch in (" ", ",", ";")) and str(root).isascii(),
            "use a short ASCII build path for the upstream GNU makefiles")
    source = root / "source"
    if args.resume:
        with tempfile.TemporaryDirectory(dir=root) as scratch:
            modes = checkout(args.archive, Path(scratch) / "check")
        require(tree(source, source, modes).hex() == TREE, "changed source directory")
    else:
        modes = checkout(args.archive, source)
    packages = crates(source, cache)
    print("Verified source tree and", len(packages), "locked crate archives", flush=True)
    wrappers, tmp, native = root / "bin", root / "tmp", root / "asm"
    home = root / "home"
    for p in (wrappers, tmp, native, home, home / "Roaming", home / "Local", root / "target"):
        require(p.resolve().is_relative_to(root), "redirected build directory")
        p.mkdir(exist_ok=args.resume)
    system = Path(os.environ["SystemRoot"])
    rustc, cargo = (rust / "bin" / name for name in ("rustc.exe", "cargo.exe"))
    # cc1 must find the MinGW thread runtime that came with GCC.
    cfg = windows_env([mingw, rust / "bin", system / "System32", system, *msys], tmp)
    cfg.update(HOME=str(home), USERPROFILE=str(home), LOCALAPPDATA=str(home / "Local"),
               APPDATA=str(home / "Roaming"), RUSTUP_HOME=str(root / "rustup"),
               CARGO_HOME=str(cache), CARGO_TARGET_DIR=str(root / "target"),
               RUSTC=str(rustc), RUSTDOC=str(rust / "bin/rustdoc.exe"),
               CARGO_INCREMENTAL="0", CARGO_TERM_COLOR="never", CARGO_NET_OFFLINE="true",
               CARGO_ENCODED_RUSTFLAGS="\x1f".join(FLAGS), CARGO_PROFILE_RELEASE_DEBUG="0",
               CARGO_PROFILE_RELEASE_STRIP="none", CARGO_PROFILE_RELEASE_CODEGEN_UNITS="1",
               MAKE="make", OPENSSL_SRC_PERL="perl", PERL="perl")
    ssl_hashes = {}
    if ssl:
        for path in ("include/openssl/ssl.h", "include/openssl/opensslv.h", "lib/libssl.a", "lib/libcrypto.a"):
            ssl_hashes[path] = hash_path(ssl / path)
        cfg.update(OPENSSL_NO_VENDOR="1", OPENSSL_STATIC="1", OPENSSL_DIR=str(ssl), OPENSSL_LIBS="ssl:crypto")
    if args.perl_lib:
        cfg["PERL5LIB"] = args.perl_lib
    identity = dict(commit=COMMIT, tree=TREE, crates=len(packages), cargo_lock=hash_path(source / "Cargo.lock"),
                    flags=FLAGS, rustc=hash_path(rustc), cargo=hash_path(cargo), gcc=hash_path(mingw / "gcc.exe"),
                    wrapper=hash_path(HERE / "emit_assembly.rs"), openssl=ssl_hashes)
    state = root / "INPUTS.json"
    if args.resume:
        require(state.read_bytes() == canonical(identity), "build inputs changed")
    else:
        with state.open("xb") as f:
            f.write(canonical(identity))
    for key in ("SYSTEMDRIVE", "PATHEXT", "OS", "NUMBER_OF_PROCESSORS"):
        if key in os.environ:
            cfg[key] = os.environ[key]
    wait_memory(args.reserve_mib)
    emitter = wrappers / "emit.exe"
    subprocess.run([rustc, HERE / "emit_assembly.rs", "--edition=2021", "-o", emitter,
                    "-Clink-arg=-Wl,--no-insert-timestamp"], cwd=root, env=cfg, check=True)
    shutil.copyfile(emitter, wrappers / "leanasm-gcc.exe")
    cfg.update(PATH=str(wrappers) + os.pathsep + cfg["PATH"], RUSTC_WRAPPER=str(emitter),
               CC_x86_64_pc_windows_gnu="leanasm-gcc.exe", LEANASM_GCC=str(mingw / "gcc.exe"),
               LEANASM_ASM_TEMP=str(native))
    command = [cargo, "rustc", "--offline", "--locked", "--release", "--target", TARGET, "--bin",
               "elan-init", "--jobs", str(args.jobs), "--", "-Csave-temps=yes", "--print", "link-args"]
    recipe = root / "link.txt"
    exe = root / "target" / TARGET / "release/elan-init.exe"
    if not recipe.is_file() or not exe.is_file():
        wait_memory(args.reserve_mib)
        with tempfile.NamedTemporaryFile(dir=tmp, delete=False) as log:
            subprocess.run(command, cwd=source, env=cfg, stdout=log, stdin=subprocess.DEVNULL, check=True)
        rust_arguments(Path(log.name).read_text(encoding="utf-8"))
        Path(log.name).replace(recipe)
    rust_arguments(recipe.read_text(encoding="utf-8"))
    require(tree(source, source, modes).hex() == TREE, "source tree changed")
    result = dict(**identity, input_exe_sha256=hash_path(exe), recipe_sha256=hash_path(recipe))
    (root / "SOURCE.json").write_bytes(canonical(result))
    print("Reference", exe, result["input_exe_sha256"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("archive", "rust", "mingw", "cargo-home", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--msys-bin", type=Path, action="append", required=True)
    parser.add_argument("--perl-lib", help="optional POSIX path for PERL5LIB")
    parser.add_argument("--openssl", type=Path, help="optional trusted local static OpenSSL prefix")
    parser.add_argument("--resume", action="store_true", help="reuse an interrupted build with matching inputs")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--reserve-mib", type=int, default=4096)
    build(parser.parse_args())
