#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add the 176 startup and library objects selected by the pinned Elan link."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import tempfile

import elan_pack
from elan_images import file_in, invoke
from elan_imports import read_archive
from elan_native import response
from rebuild_sdk import digest, hash_path, require, stable
from runtime_images import stats

CATALOG = elan_pack.ROOT / "tools/elan-startup.json"
CATALOG_SHA256 = "0784dc18711ac5ef0402067e8cf4af5c71bc2d56a7093698016b4a0ee2123f6f"


def catalog():
    data = CATALOG.read_bytes()
    require(digest(data) == CATALOG_SHA256, "unexpected startup manifest")
    meta = json.loads(data)
    ref = json.loads(elan_pack.REFERENCE.read_bytes())
    require(meta["executable"] == ref["executable"] and len(meta["units"]) == 176
            and len(meta["files"]) == 11, "wrong startup set")
    return meta


def expected(meta):
    files = elan_pack.expected()
    del files["link.rsp"]
    for name, record in meta["files"].items():
        files["lib/" + name] = record["result"]
    files["ld.rsp"] = meta["options"]
    require(len(files) == meta["link_inputs"] == 178 and
            digest(stable(files)) == meta["link_inputs_sha256"], "output manifest mismatch")
    return files


def options(driver, meta):
    # Keep the original order including repeated libraries. The pinned link
    # selected members from only seven of the sixteen searched archives.
    args = ["-m", "i386pep", "-Bdynamic", "-o", "elan.exe", "lib/crt2.o", "lib/crtbegin.o",
            "-Llib", "-nostdlib"]
    it = iter(json.loads(line) for line in driver.splitlines())
    used = set()
    for key in it:
        if key in ("-fno-use-linker-plugin", "-m64", "-nodefaultlibs"):
            continue
        if key == "-o":
            require(next(it) == "elan.exe", "wrong driver output")
        elif key.startswith("-Wl,"):
            args.extend(key[4:].split(","))
        elif key.startswith("-l"):
            name = key[3:] if key.startswith("-l:") else "lib" + key[2:] + ".a"
            if name in meta["files"]:
                used.add(name)
                args.append("lib/" + name)
        else:
            args.append(key)
    args.extend(["lib/default-manifest.o", "lib/crtend.o"])
    raw = response(args)
    require(len(used) == 7 and digest(raw) == meta["options"], "wrong GNU ld options")
    return raw


def plan(source, meta):
    core = elan_pack.plan(source)
    lines = core["ELAN.tsv"].decode("ascii").splitlines()
    require(lines.pop().startswith("R\tlink.rsp\t"), "missing driver file")
    files = expected(meta)
    active = None
    for i, item in enumerate(meta["units"], 609):
        require(item["source"] == f"e{i:03}.s", "image sequence")
        name = item["name"]
        if "/" in name:
            lib, label = name.split("/")
            if active != lib:
                active = lib
                lines.append(f"I\tlib/{lib}\t" + files["lib/" + lib])
            row = "M\t" + label
        else:
            require(files["lib/" + name] == item["object"], "startup object")
            row = "O\tlib/" + name
        lines.append(f"{row}\t{item['sha256']}\te{i:03}.o\t{item['object']}")
    lines.append("R\tld.rsp\t" + meta["options"])
    return {"ELAN.tsv": ("\n".join(lines) + "\n").encode("ascii"),
            "ld.rsp": options(core["link.rsp"], meta)}


def table_row(item, info):
    return ("mingw/" + item["name"] + "\tImages/" + item["source"] + "\t"
            + str(info["instructions"]) + "\t" + str(info["code_relocations"]) + "\t"
            + item["object"] + "\n").encode("ascii")


def check(source):
    meta = catalog()
    for name, data in plan(source, meta).items():
        require(file_in(source, name).read_bytes() == data, "changed plan " + name)
    for key, h in meta["licenses"].items():
        require(hash_path(file_in(source, "LICENSES/MinGW/" + key)) == h, "changed license")
    require(file_in(source, "STARTUP.json").read_bytes() == CATALOG.read_bytes(), "wrong startup table")
    table = file_in(source, "UNITS.tsv").read_bytes()
    totals = Counter()
    for item in meta["units"]:
        text = file_in(source, "Images/" + item["source"]).read_bytes()
        require(digest(text) == item["sha256"], "changed image: " + item["name"])
        info = stats(text, "windows")
        totals.update(info)
        totals["quad_bytes"] += 8 * text.count(b"\t.quad ")
        table += table_row(item, info)
    require(file_in(source, "ALL-UNITS.tsv").read_bytes() == table, "wrong combined index")
    require(all(totals[k] == meta[k] for k in totals), "wrong startup section counts")
    require(not any(p.suffix.lower() in {".a", ".rlib", ".o", ".obj", ".exe", ".dll"}
                    for p in source.rglob("*")), "unexpected binary in source set")
    print("785 sources, 787 uses, 178 link inputs. Startup totals", dict(totals))


def export(source, dest, mingw, reader, assembler):
    meta = catalog()
    profile = plan(source, meta)
    elan_pack.copy_core(source, dest)
    for name, data in profile.items():
        (dest / name).write_bytes(data)
        print(name, len(data), digest(data))
    for key, h in meta["licenses"].items():
        notice = file_in(mingw, key)
        require(hash_path(notice) == h, "license mismatch")
        target = dest / "LICENSES/MinGW" / key
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(notice, target)
    selected = {u["name"] for u in meta["units"]}
    objects = {}
    for name, record in meta["files"].items():
        raw = file_in(mingw, record["source"]).read_bytes()
        require(digest(raw) == record["sha256"], "different toolchain file " + name)
        if name.endswith(".a"):
            members, _ = read_archive(raw)
            for key, _, data in members:
                path = name + "/" + key
                if path in selected:
                    require(path not in objects, "ambiguous member " + path)
                    objects[path] = data
        else:
            objects[name] = raw
    require(objects.keys() == selected, "missing startup members")
    table = (dest / "UNITS.tsv").read_bytes()
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        obj = Path(scratch) / "unit.o"
        for item in meta["units"]:
            data = objects[item["name"]]
            require(digest(data) == item["object"], "startup object mismatch")
            obj.write_bytes(data)
            out = dest / "Images" / item["source"]
            invoke(reader, "--image", obj, out)
            obj.unlink()
            invoke(assembler, out, obj)
            require(obj.read_bytes() == data and hash_path(out) == item["sha256"], "round trip")
            obj.unlink()
            info = stats(out.read_bytes(), "windows")
            table += table_row(item, info)
    (dest / "ALL-UNITS.tsv").write_bytes(table)
    (dest / "STARTUP.json").write_bytes(CATALOG.read_bytes())
    check(dest)


def verify_output(root):
    meta = catalog()
    files = expected(meta)
    for name, h in files.items():
        require(hash_path(file_in(root, name)) == h, "changed link input " + name)
    print("169 libraries, eight standalone objects and ld.rsp verified")
    if (root / "elan.exe").exists():
        require(hash_path(file_in(root, "elan.exe")) == meta["executable"], "different Elan")
        print("Executable matches the regenerated release")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "check-plan", "check-output"):
        sub = cmds.add_parser(name)
        sub.add_argument("folder", type=Path)
        if name == "prepare":
            sub.add_argument("out", type=Path)
            for key in ("mingw", "reader", "assembler"):
                sub.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    root = args.folder.resolve(strict=True)
    if args.command == "prepare":
        export(root, args.out.resolve(), args.mingw.resolve(strict=True),
               args.reader.resolve(strict=True), args.assembler.resolve(strict=True))
    elif args.command == "check-plan":
        check(root)
    else:
        verify_output(root)


if __name__ == "__main__":
    main()
