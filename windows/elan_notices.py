#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Collect upstream notices from the verified Elan checkout, crate cache and tools."""
import argparse
from pathlib import Path
import re
import tarfile
import tempfile
import tomllib

from combined import validate_name
from elan_build import COMMIT, TREE, checkout, crates
from rebuild_sdk import hash_path, record, require

NOTICE = re.compile(r"^(?:LICEN[CS]E(?:S)?|COPYING|COPYRIGHT|AUTHORS?|NOTICE|PATENTS)(?:[. _-].*)?$", re.I)


def prepare(archive, cache, rust, mingw, out):
    sources = [p.resolve(strict=True) for p in (archive, cache, rust, mingw)]
    out = out.resolve()
    require(not out.exists() and not any(out.is_relative_to(p) for p in sources),
            "choose a new separate folder")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        d = Path(scratch) / "notices"
        d.mkdir()
        writes = {}

        def put(name, data):
            validate_name(name)
            require(name.casefold() not in writes, "notice collision " + name)
            target = d / name
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as f:
                f.write(data)
            writes[name.casefold()] = name

        source = Path(scratch) / "source"
        checkout(archive, source)
        locked = crates(source, cache)
        for key in ("LICENSE", "LICENSE-APACHE", "LICENSE-MIT", "Cargo.toml", "Cargo.lock"):
            put("Elan/" + key, (source / key).read_bytes())
        licenses = {}
        for i, (name, checksum) in enumerate(sorted(locked.items()), 1):
            item = next((cache / "registry/cache").glob("index.crates.io-*/" + name))
            require(hash_path(item) == checksum, "crate checksum changed")
            pkg = name.removesuffix(".crate")
            dest = f"crates/{i:03d}/"
            info = dict(sha256=checksum, files={}, dir=dest)
            with tarfile.open(item, "r|gz") as tar:
                for member in tar:
                    if not member.isfile():
                        continue
                    parts = member.name.split("/")
                    require(len(parts) > 1 and parts[0] == pkg and ".." not in parts,
                            "invalid crate member")
                    if len(parts) == 2 and parts[1] == "Cargo.toml":
                        data = tar.extractfile(member).read()
                        cargo = tomllib.loads(data.decode())["package"]
                        require(pkg == cargo["name"] + "-" + cargo["version"], "different Cargo name")
                        info["license"] = cargo.get("license", "")
                        info["license_file"] = cargo.get("license-file", "")
                        info["repository"] = cargo.get("repository", "")
                        put(dest + "Cargo.toml", data)
                    elif (NOTICE.fullmatch(parts[-1]) or
                          any(p.lower() == "licenses" for p in parts[1:-1])):
                        require(member.size <= 12 << 20, "oversized notice")
                        # Keep the original relative name in the index. Short,
                        # numbered output names also handle case collisions.
                        file = f"notice-{len(info['files'])+1:03d}.txt"
                        put(dest + file, tar.extractfile(member).read())
                        info["files"][file] = "/".join(parts[1:])
            require("license" in info and (info["license"] or info["license_file"]),
                    "missing crate license " + pkg)
            licenses[pkg] = info
            if i % 50 == 0:
                print("Read", i, "locked dependency archives", flush=True)
        doc = rust / "share/doc/rust"
        for key in ("COPYRIGHT.html", "COPYRIGHT-library.html", "README.md"):
            put("Rust/" + key, (doc / key).read_bytes())
        groups = {"Rust/licenses": doc / "licenses"}
        for name in ("crt", "headers", "gcc", "libgcc", "libstdc++", "libwinpthread", "winpthreads"):
            groups["MinGW/" + name] = mingw / "share/licenses" / name
        for label, root in sorted(groups.items()):
            files = sorted(p for p in root.rglob("*") if p.is_file())
            require(files, "missing notices " + label)
            for p in files:
                require(p.resolve().is_relative_to(root.resolve()), "external notice")
                put(label + "/" + p.relative_to(root).as_posix(), p.read_bytes())
        idx = {v: hash_path(d / v) for v in sorted(writes.values())}
        record(d / "NOTICES.json", dict(schema=1, commit=COMMIT, tree=TREE, crates=licenses, files=idx))
        d.rename(out)
    print("Collected notices for", len(licenses), "locked crates,", len(idx), "files", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("archive", "cargo-home", "rust", "mingw", "out"):
        p.add_argument("--" + k, required=True, type=Path)
    a = p.parse_args()
    prepare(a.archive, a.cargo_home, a.rust, a.mingw, a.out)
