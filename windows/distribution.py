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
BOOT = ("Stage142/LeanAsm-Fixed-Build.zip", "9614f8cea4beb5e832008c36c40718285cf19e80d0b6c3f26e9692b5873ccc6b")
KITS = {
    "LeanAsm-Cast": (129, "57e353a6f294f126b38bf50bd3794f8bd3fcf902d71f0c54e70eb338a8a6b917"),
    "LeanAsm-Ctz": (130, "5dc11adc7e0f34d4cd8237ee29b263b6f1b126184fcdcb2de4b4cdc489c2f24b"),
    "LeanAsm-MathChars": (131, "3058819508c40ef39afc593c63cdb4aa9539bd0578e2889b5028f44292afb66f"),
    "LeanAsm-Span": (132, "90b7c3a9bfe188f51d5addccc8b0a13427a7d081fa62320b3cfa3c80e8a75eae"),
    "LeanAsm-Functions": (133, "ca2cb54ab9698c30cdd24df26c7005af0011098b90c5cfb60e35944fc11fd084"),
    "LeanAsm-Closed": (134, "dda6833fb939f431b0a4e78f7b314df21dfd77c3a82d1bcbd81dd621c687c7a2"),
    "LeanAsm-Extern": (135, "0f7ff1b718bd4cbba2ad333a8ff04d0fa67295c21620a020983f02eb4b0bb028"),
    "LeanAsm-216": (136, "6a5270692d913bdc6e591e901f86d18cb16d6a229f4c64129f464628b8a635f0"),
    "LeanAsm-Examples": (128, "ead6613335f13738b4cac3ea9a9b285cc382099f982ce12820d4d5f29009dcae"),
    "LeanAsm-Pairs": (126, "64d5c6e66e8b868df5b9429d594046d26839960f82c0b33d64ffa3fd0857df88"),
    "LeanAsm-Signs": (127, "adbe01c8399f1ecae16c705ab16b0c5939e6314c81e552b42bd673b847fe925e"),
    "LeanAsm-From-C": (120, "8e52e31d76370e5c22923ea4cccb3c7417a57e4bf5f054beda52da897ad33dbc"),
    "LeanAsm-Mathlib-C": (121, "d3fa24b4a498d6fe335aa77b88861f551501d788693431e4b0b7b4e99770f9ff"),
    "LeanAsm-Add8": (122, "fa9a1afdd6507abf9044e4f04f79447683cc27455a919beddf9b986be3830489"),
    "LeanAsm-Windows-x64": (138, "1cda7baa9866489eec0055c4de9d772ae5393aa7bd55522817aca18a3dd65788"),
    "LeanModule-Windows-x64": (125, "ac3079e6432c4ab483b98b81efdb725b4acac149db2cd0a78d2bf805829bf833"),
    "LeanAsm-Kernel": (125, "047658751579445c9c88e493a2f121d265325d825d063775a5b3ff1cdeb917d3"),
    "LeanAsm-Theorems": (125, "ad0698f64f1312dd1c3b7eed128fcd53e342cb72d28cb5286964866186b1427f"),
    "LeanAsm-Assembly-Build": (138, "a6c9f7ec9c1396c7460e95c3fdbe4e78cf71f90e7e080275c0f0d554c9c957da"),
    "LeanAsm-Propext": (138, "bc417bfcdd4a18f435feb498fba3183c1c950453ff6db934d737cecbbed433c6"),
    "LeanAsm-Axioms": (139, "e69d60b74f7ef829a4601eba7e22503e8331a44e415c7bfa9031ff70ce9afacd"),
    "LeanAsm-Edges": (140, "b638aff62f70d1db6ec9c8575b58210dc272331b0b5b3fe229c30b7c3b1e7dc6"),
    "LeanAsm-ELF-Build": (141, "5424bfdec15f1127d6b737291c4b83c97d348be81e4e2c6c31939c6602007d1b"),
    "LeanAsm-Fixed": (142, "28db3d5e63008fc79a82cc334701ffc84933a29a9ff7455364a7f41fccb87df9"),
    "LeanAsm-Xor3": (142, "0a5b3a9661966efb0f047dd369a1e6bdb9a44d2b9668d636227ef883b67233c8"),
}
MAP = {
    "Module-Map.html": "cad9385624c01de5fd8d8a40a06470a4cb3acb38a1a974833e31153c96119077",
    "Module-Map.tsv": "4c1b109da704322c79bb6ed5484df52f58f88577ef411eed59371da977700414",
    "CONGRUENCE.tsv": "b6df409a1006be20f5f1f0dfded69db7931ae17b8859018a4fa004fae6a4e421",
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
        data = checked(root, ("Stage125/" + name, stamp)).read_bytes()
        if name.endswith(".html"):
            page = data.decode()
            for start, end, body in [
                    ("<nav ", "</nav>", '<nav class="nav"><a href="./README.txt">本包说明</a>'
                     '<a href="./Module-Map.tsv">导出表格</a><a href="./LeanAsm-Theorems/README.txt">定理查询</a>'),
                    ("<p>在 Linux 把程序名", "</p>", "<p>在 LeanAsm-Theorems 文件夹打开命令提示符，运行上方命令。"
                     "可用 Find-Theorem.cmd 查找完整名称。更多模块的提取见本包说明。"),
                    ("<footer>", "</footer>", "<footer>模块数据来自第 102 阶段，证明结果来自第 125 阶段。"
                     "可查 1,081 条新增记录。查询只读取已保存的结果。")]:
                require(page.count(start) == 1, "unexpected map markup")
                i = page.index(start)
                page = page[:i] + body + page[page.index(end, i):]
            require("../../" not in page and "00-按定理" not in page, "map points outside the kit")
            data = page.encode()
        add(files, name, data)


def bool_probe(files):
    """The batch test fills the empty instruction range from a fresh module image."""
    for system, start, dest in (("Windows", 1631, 220), ("Linux", 208, 144)):
        source = "LeanAsm-Xor3/" + system + "/"
        raw = files[source + "Module.o"]
        code = files[source + "xor3.bin"]
        require(len(code) == 36 and raw[start:start + 36] == code, "wrong function span")
        for name in ("Direct.o", "ViaText.o", "Again.o"):
            require(files[source + name] == raw, "inconsistent module object")
        recovered = files[source + "Recovered.s"]
        require(recovered == files[f"LeanAsm-Fixed/Sample/{system}/src/Mathlib.Data.Bool.Basic.s"],
                "inconsistent recovered module")
        lines = recovered.decode("ascii").splitlines()
        at, = [i for i, row in enumerate(lines) if row.startswith(f"{start:08x}\t.code ")
               and row.endswith("lp_mathlib_Bool_xor3")]
        probe = (HERE / "distribution" / f"Probe-{system}.s").read_text("ascii").splitlines(keepends=True)
        first, = [i for i, row in enumerate(probe) if row.startswith(f"{dest:08x}\ttest\t")]
        require(lines[at + 17] == f"{start + 36:08x}\t.endcode" and
                probe[first + 16].startswith(f"{dest + 36:08x}\t"), "invalid xor3 size")
        mapping = []
        for i in range(16):
            original, ins = lines[at + 1 + i].split("\t", 1)
            target, copy = probe[first + i].rstrip("\n").split("\t", 1)
            require(ins == copy and int(original, 16) - start == int(target, 16) - dest,
                    "mismatch in extracted instruction")
            mapping.append(original + "\t" + target + "\n")
        add(files, f"Bool/{system}.tsv", "".join(mapping).encode())
        add(files, f"Bool/{system}-Start.inc", "".join(probe[:first]).encode())
        add(files, f"Bool/{system}-End.inc", "".join(probe[first + 16:]).encode())
    inputs = "".join(f"100 {n >> 2} {(n >> 1) & 1} {n & 1}\n" for n in range(8))
    add(files, "Bool/Inputs.txt", inputs.encode())
    add(files, "Bool/Expected.txt", "".join(f"{n.bit_count() & 1}\n" for n in range(8)).encode())
    add(files, "Bool-Test.cmd", local("Bool-Test.cmd"))


def portable(root, full):
    with zipfile.ZipFile(checked(root, BASE)) as z:
        old = {name: z.read(e) for e, name in members(z, c.FOLDER)}
    require(len(old) == 435 and old[c.LIST] == checksums(old), "wrong portable baseline")
    replaced = {c.LIST, "Win7-Test.cmd", "README.txt", "Win7-PE.txt"}
    files = {k: v for k, v in old.items() if k not in replaced and
             not k.startswith((c.PORTABLE, "LeanModule-Windows-x64/", "LeanAsm-Examples/"))}
    for name, (stage, stamp) in KITS.items():
        filename = "LeanAsm-Examples-125" if name == "LeanAsm-Examples" else name
        if name == "LeanAsm-Functions":
            filename += "-Demo"
        spec = (f"Stage{stage}/{filename}.zip", stamp)
        with zipfile.ZipFile(checked(root, spec)) as z:
            for e, key in members(z, name + "/"):
                add(files, name + "/" + key, z.read(e))
    checker = files[c.PORTABLE + "bin/lean-v5-check.exe"]
    require(checker == files["LeanAsm-Propext/Windows/lean-v5-check.exe"], "proof checker mismatch")
    require(files["LeanAsm-Theorems/lean-module.exe"] == files["LeanModule-Windows-x64/lean-module.exe"],
            "module reader mismatch")
    require(files["LeanAsm-Examples/bin/lean-v5-check.exe"] == files["LeanAsm-Kernel/Windows/lean-v5-check.exe"] and
            files["LeanAsm-Examples/bin/lean-v5-check"] == files["LeanAsm-Kernel/Linux/lean-v5-check"],
            "different checkers in the proof samples")
    update_example(files, "LeanAsm-Window/", "LeanAsm-Window/Windows/lean.exe",
                   files[c.PORTABLE + "bin/lean.exe"])
    shared = 0
    for row in files["LeanAsm-Assembly-Build/PROGRAMS.txt"].decode("ascii").splitlines():
        stamp, name = row.split("  ")
        if c.PORTABLE + name in files:
            require(digest(files[c.PORTABLE + name]) == stamp, "desktop and rebuild disagree on " + name)
            shared += 1
    require(shared == 30, "missing desktop reference programs")
    module_map(root, files)
    bool_probe(files)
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
    require(report.count("\nPASS\t") == 160, "expected 160 portable programs")
    if full:
        report = report.replace("in this folder", "in the portable components")
    add(files, "Win7-PE.txt", report.replace("\n", "\r\n").encode())
    add(files, "Win7-Test.cmd", local("Win7-Test.cmd"))
    add(files, "README.txt", local("Full.txt" if full else "Portable.txt"))
    return files


def extras(root, files):
    add(files, "Portable.txt", local("Portable.txt"))
    for k in ("Test-All.cmd", "Test-Bootstrap.cmd", "Bool-Compile.cmd"):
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
        for info, key in members(z, "LeanAsm-Fixed-Build/"):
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
    parser.add_argument("--inputs", type=Path, required=True, help="parent of Stage112 through Stage142 releases")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--full", action="store_true", help="include Lean 4.39, complete SDK and bootstrap")
    parser.add_argument("--reserve-mib", type=int, default=0)
    a = parser.parse_args()
    package(a.inputs, a.full, a.output, a.reserve_mib)
