#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compose the two Windows distributions from fixed releases. No compiler is run here."""
import argparse
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile

import audit
import builder
import combined as c
from rebuild_sdk import digest, require, stable
from suite import add, checked, verify_portable

HERE = Path(__file__).resolve().parent
BASE = ("Stage112/LeanAsm-Win7-x64.zip", "bc7480536ae6965048985e611a534477d302a4d94d8d878f47a93ed63218ed9e")
COMPLETE = ("Stage112/LeanAsm-Windows-Complete-x64.zip", "92359120cfa03bf91321f5de5678bc6bdcce691e134d0b6e0d9e21e81b70145b")
NAT = ("Stage114/Nat-Routes.zip", "171b3d1ae8766221dc6b58731874d1467a6be9cea0619e3459098882f748e565")
BOOT = ("Stage118/LeanAsm-Bootstrap.zip", "2d8b5dbbee7f0ad1dc933b99324cf8819269f11d8bd04f6c769931c0f64d9b35")
KITS = {
    "LeanAsm-From-C": (120, "8e52e31d76370e5c22923ea4cccb3c7417a57e4bf5f054beda52da897ad33dbc"),
    "LeanAsm-Mathlib-C": (121, "d3fa24b4a498d6fe335aa77b88861f551501d788693431e4b0b7b4e99770f9ff"),
    "LeanAsm-Add8": (122, "fa9a1afdd6507abf9044e4f04f79447683cc27455a919beddf9b986be3830489"),
    "LeanAsm-Windows-x64": (117, "8a5002963348b417ae05d5875cc62e8f7056c8abc505a353833e21affab1a2bf"),
    "LeanModule-Windows-x64": (117, "1a41b7e7e9360350f7a715e442c9a26d27a647a077f9b68a37008c7ae6bc46c1"),
    "LeanAsm-Kernel": (117, "48d4dce2418ff9dbba6034b85ead2d299e3e275141d219e581ead5946ea00878"),
    "LeanAsm-Theorems": (117, "a555965ff69eb1e1eddc43312ceba06197a9f6f789e831154265cba7892b10c9"),
    "LeanAsm-Assembly-Build": (118, "f7523e0f2cfee148d982b9b7e4eb860e298e9ab99fa1d423c28aa2439da7f4f7"),
}
MAP = {
    "Module-Map.html": "8f606fef6821a00335e6bea9bb91de5546d7679cec0ed0a863914eb8a410eb4b",
    "Module-Map.tsv": "ee13b2c0436fa73850f507379a494c77b648b33bce3353a6225edb40d26cc398",
    "HISTORY.tsv": "e6068a4f9a67f479091850a19cad192fb399483078c68b81821a614e7c1b57b3",
}


def local(name):
    file = HERE / "distribution" / name
    text = file.read_text("utf-8-sig").replace("\n", "\r\n")
    return text.encode("ascii" if name.endswith(".cmd") else "utf-8-sig")


def members(z, prefix):
    seen = set()
    for entry in z.infolist():
        key = entry.filename
        require(key == entry.orig_filename and key.startswith(prefix) and key.casefold() not in seen,
                "bad or duplicate member " + key)
        seen.add(key.casefold())
        name = key[len(prefix):]
        c.validate_name(name)
        yield entry, name


def checksums(files, prefix=""):
    names = sorted(k for k in files if k.startswith(prefix) and k != prefix + c.LIST)
    return "".join(digest(files[k]) + "  " + k[len(prefix):] + "\n" for k in names).encode()


def update_example(files, folder, key, data):
    require(files[folder + c.LIST] == checksums(files, folder), "example manifest " + folder)
    require(key in files, key)
    files[key] = data
    files[folder + c.LIST] = checksums(files, folder)


def module_map(root, files):
    for name, stamp in MAP.items():
        data = checked(root, ("Stage117/" + name, stamp)).read_bytes()
        if name.endswith(".html"):
            page = data.decode()
            for start, end, body in [
                    ("<nav ", "</nav>", '<nav class="nav"><a href="./README.txt">本包说明</a>'
                     '<a href="./Module-Map.tsv">导出表格</a><a href="./LeanAsm-Theorems/README.txt">定理查询</a>'),
                    ("<p>在 Linux 把程序名", "</p>", "<p>在 LeanAsm-Theorems 文件夹打开命令提示符，运行上方命令。"
                     "可用 Find-Theorem.cmd 查找完整名称。更多模块的提取见本包说明。"),
                    ("<footer>", "</footer>", "<footer>模块数据来自第 102 阶段，证明结果来自第 117 阶段。"
                     "查询只读取已保存的结果。")]:
                require(page.count(start) == 1, "unexpected map markup")
                i = page.index(start)
                page = page[:i] + body + page[page.index(end, i):]
            require("../../" not in page and "00-按定理" not in page, "map points outside the kit")
            data = page.encode()
        add(files, name, data)


def portable(root, full):
    with zipfile.ZipFile(checked(root, BASE)) as z:
        old = {name: z.read(e) for e, name in members(z, c.FOLDER)}
    require(len(old) == 435 and old[c.LIST] == checksums(old), "wrong portable baseline")
    replaced = {c.LIST, "Win7-Test.cmd", "README.txt", "Win7-PE.txt"}
    files = {k: v for k, v in old.items() if k not in replaced and
             not k.startswith((c.PORTABLE, "LeanModule-Windows-x64/"))}
    for name, (stage, stamp) in KITS.items():
        spec = (f"Stage{stage}/{name}.zip", stamp)
        with zipfile.ZipFile(checked(root, spec)) as z:
            for e, key in members(z, name + "/"):
                add(files, name + "/" + key, z.read(e))
    checker = files[c.PORTABLE + "bin/lean-v5-check.exe"]
    require(checker == files["LeanAsm-Kernel/Windows/lean-v5-check.exe"], "proof checker mismatch")
    require(files["LeanAsm-Theorems/lean-module.exe"] == files["LeanModule-Windows-x64/lean-module.exe"],
            "module reader mismatch")
    update_example(files, "LeanAsm-Examples/", "LeanAsm-Examples/bin/lean-v5-check.exe", checker)
    update_example(files, "LeanAsm-Window/", "LeanAsm-Window/Windows/lean.exe",
                   files[c.PORTABLE + "bin/lean.exe"])
    module_map(root, files)
    page = (HERE / "distribution" / "Start.html").read_text("utf-8")
    add(files, "Start.html", page.replace("@@MODE@@", "full" if full else "portable").encode())
    c.c_inventory({k: digest(v) for k, v in files.items()}, required=True)
    with tempfile.TemporaryDirectory() as d:
        for k, data in files.items():
            if k.lower().endswith((".exe", ".dll")):
                file = Path(d) / k
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(data)
        report = audit.audit(Path(d))
    require(report.count("\nPASS\t") == 69, "expected 69 portable programs")
    if full:
        report = report.replace("in this folder", "in the portable components")
    add(files, "Win7-PE.txt", report.replace("\n", "\r\n").encode())
    add(files, "Win7-Test.cmd", local("Win7-Test.cmd"))
    add(files, "README.txt", local("Full.txt" if full else "Portable.txt"))
    return files


def extras(root, files):
    add(files, "Portable.txt", local("Portable.txt"))
    for k in ("Test-All.cmd", "Test-Bootstrap.cmd"):
        add(files, k, local(k))
    for k in ("Compare.cmd", "RebuiltChanged.lean", "target.h"):
        text = (HERE / "proof-code" / k).read_text("utf-8")
        add(files, "Proof-Code/" + k, (text.replace("\n", "\r\n") if k.endswith(".cmd") else text).encode())
    with zipfile.ZipFile(checked(root, NAT)) as z:
        example = {k: z.read(e) for e, k in members(z, "Nat-Routes-114/")}
    require(example[c.LIST] == checksums(example), "wrong Nat inputs")
    example["README.txt"] = local("Nat.txt")
    example["Rebuild.cmd"] = local("Nat.cmd")
    example[c.LIST] = checksums(example)
    for name, data in example.items():
        add(files, "Nat-Routes/" + name, data)


def full_components(root, build, files):
    # The standalone bootstrap contains all the upstream assembly inputs.
    # Do not also include the older directories with prebuilt rebuild drivers.
    with zipfile.ZipFile(checked(root, COMPLETE)) as base:
        hashes = c.manifest(base)
        config = json.loads(base.read(c.FOLDER + c.BUILDER + builder.MANIFEST))
        builder.validate(config)
        require(config["compiler"] == hashes[c.OFFLINE + "bin/lean.exe"], "wrong compiler")
        tools = ("lean-v5-check.exe", "lean-assemble.exe", "lean-object.exe")
        for name in tools:
            data = files[c.PORTABLE + "bin/" + name]
            config["files"][name] = digest(data)
            build.add(c.BUILDER + name, io.BytesIO(data))
        builder.validate(config)
        build.add(c.BUILDER + builder.MANIFEST, io.BytesIO(stable(config)))
        for info, name in members(base, c.FOLDER):
            if name in build.sums or name == c.LIST or name.startswith((c.REBUILD, c.LEAN_REBUILD)):
                continue
            require(name.startswith((c.OFFLINE, c.BUILDER, c.KERNEL, c.ELAN, "Proof-Lab/", "Compare/"))
                    or name == "Compare-Routes.cmd", "unmapped legacy file: " + name)
            with base.open(info) as src:
                build.add(name, src, hashes[name])
        for key, checksum in config["files"].items():
            require(build.sums.get(c.BUILDER + key) == checksum, "stale builder member " + key)
    with zipfile.ZipFile(checked(root, BOOT)) as z:
        for info, key in members(z, c.BOOTSTRAP):
            with z.open(info) as src:
                build.add(c.BOOTSTRAP + key, src)
    c.bootstrap_inventory(build.sums)


def package(root, full, output, reserve_mib=0):
    c.headroom(reserve_mib)
    require(output.suffix.lower() == ".zip" and not os.path.lexists(output), "use a fresh .zip path")
    output.parent.mkdir(parents=True, exist_ok=True)
    files = portable(root, full)
    if full:
        extras(root, files)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        draft = Path(tmp) / output.name
        with zipfile.ZipFile(draft, "x", allowZip64=True) as z:
            build = c.Archive(z, reserve_mib)
            for name, data in sorted(files.items()):
                build.add(name, io.BytesIO(data))
            if full:
                full_components(root, build, files)
                build.finish()
            else:
                build.add(c.LIST, io.BytesIO(checksums(files)))
        stamp = (c.check(draft, build.sums, reserve_mib=reserve_mib) if full
                 else verify_portable(draft, build.sums))
        if os.name == "nt":
            draft.rename(output)
        else:
            os.link(draft, output)
    print("Verified", len(build.sums), "members", output.stat().st_size, "bytes", stamp, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="parent of Stage112 through Stage122 releases")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--full", action="store_true", help="include Lean 4.39, complete SDK and bootstrap")
    parser.add_argument("--reserve-mib", type=int, default=0)
    a = parser.parse_args()
    package(a.inputs, a.full, a.output, a.reserve_mib)
