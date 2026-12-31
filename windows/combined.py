#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and verify a relocatable Windows ZIP64 archive, optionally including Elan."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile

from replay import inventory, require, sha

HERE = Path(__file__).resolve().parent
FOLDER = "LeanAsm/"
LIST = "SHA256SUMS.txt"
OFFLINE = "Lean-4.39/"
BUILDER = "Lean-Builder/"
PORTABLE = "LeanAsm-Windows-x64/"
KERNEL = "Kernel-Replay/"
ELAN = "Elan-4.2.4/"
LEAN_REBUILD = "Lean-Rebuild/"
LEAN_REBUILD_COMMON = {LEAN_REBUILD + k for k in (
    "LeanRebuild.exe", "Build-Lean.cmd", "README.txt", "SHA256SUMS", "bin/lean-pack.exe",
    "Modules/MODULES.tsv",
    "Windows-Runtime-Images/Metadata/SUITE.json", "Windows-Runtime-Images/TARGET.txt")}
LEAN_REBUILD_FILES = LEAN_REBUILD_COMMON | {LEAN_REBUILD + k for k in (
    "Plan/lean.rsp", "Plan/frontend.def", "Link/bin/ld.lld.exe")}
REBUILD = "Elan-Rebuild/"
REBUILD_SRC = REBUILD + "Elan-Windows-Images/"
REBUILD_COMMON = ({REBUILD + name for name in
                  ("Build-Elan.cmd", "README.txt", LIST, "bin/lean-pack.exe", "bin/lean-assemble.exe",
                   "bin/lean-object.exe")}
                 | {REBUILD_SRC + name for name in ("ELAN.tsv", "ALL-UNITS.tsv", "STARTUP.json", "ld.rsp")}
                 | {REBUILD_SRC + f"Images/e{i:03}.s" for i in range(785)})
REBUILD_FILES = REBUILD_COMMON | {REBUILD + "bin/" + name for name in (
    "ld.exe", "libintl-8.dll", "libiconv-2.dll", "libz-1.dll", "libzstd.dll")}
NATIVE_ELAN = {REBUILD + "ElanRebuild.exe", REBUILD + "elan.layout"}
ELAN_FILES = {ELAN + name for name in ("ELAN.json", "Elan-Test.cmd", "bin/elan.exe",
                                         "bin/lean.exe", "bin/lake.exe", "examples/Platform.lean",
                                         "examples/Rejected.lean", "reports/TESTS.json")}
ESSENTIAL = {"README.txt", "Test-All.cmd", OFFLINE + "OFFLINE.json",
             OFFLINE + "bin/lean.exe", OFFLINE + "Offline-Test.cmd", BUILDER + "LeanAsmBuild.exe",
             BUILDER + "Build-File.cmd", BUILDER + "Builder-Test.cmd", PORTABLE + "Win7-Test.cmd",
             PORTABLE + "WinCheck.exe", PORTABLE + "LeanAsm.exe", KERNEL + "ReplayModules.exe",
             KERNEL + "Replay-Test.cmd", KERNEL + "MODULES.tsv", KERNEL + "replay.py"}


def components(names):
    """Keep legacy kits readable and require all inputs of each selected linker."""
    result = ESSENTIAL
    grouped = {k.casefold(): set() for k in (ELAN, REBUILD, LEAN_REBUILD)}
    for name in names:
        prefix, _, key = name.partition("/")
        sub = grouped.get(prefix.casefold() + "/")
        if sub is not None:
            sub.add(key.casefold())
    if grouped[ELAN.casefold()]:
        result = result | ELAN_FILES
    elan = grouped[REBUILD.casefold()]
    if elan:
        if elan & {"elanrebuild.exe", "elan.layout"}:
            require("bin/ld.exe" not in elan, "mixed Elan linkers")
            result = result | REBUILD_COMMON | NATIVE_ELAN
        else:
            result = result | REBUILD_FILES
    lean = grouped[LEAN_REBUILD.casefold()]
    if lean:
        sources = any(k.startswith("link-sources/") for k in lean)
        if sources or any(k.endswith(".layout") for k in lean):
            import lean_rebuild as kit
            require(not any(k.endswith(".rsp") or k == "link/bin/ld.lld.exe" for k in lean),
                    "mixed Lean linkers")
            fixed = kit.controls(kit.profile(), native=True, from_text=sources)
            result = result | LEAN_REBUILD_COMMON | {LEAN_REBUILD + k for k in fixed}
        else:
            result = result | LEAN_REBUILD_FILES
    return result


# Authenticate every file of each reviewed desktop. Elan-Rebuild
# separately checks the tools its own driver was built for.
DESKTOP_MANIFESTS = {
    "5cfafbd78774c8df7e55c72d70b32b7f2dbb66223601776b652af06eb17c38c3",  # Stage 104
    "26d86844e18ff01d561807588b9f3b0361fd385f7af592d0b659b18f43cf93db",  # Stage 108
    "4fd9ddc19c9b358aafeb7b516bcbbc5bcf8bc8dd061d3427b9e7f2487727bd2e",  # Stage 111
}


def desktop_tools(files, expected):
    if all(files.get(PORTABLE + k) == h for k, h in expected.items()):
        return True
    rows = sorted((k[len(PORTABLE):], h) for k, h in files.items() if k.startswith(PORTABLE))
    body = "".join(f"{h}  {k}\n" for k, h in rows).encode()
    return hashlib.sha256(body).hexdigest() in DESKTOP_MANIFESTS


BOOTSTRAP = "LeanAsm-Bootstrap/"
BOOT_INDEX = "8eee38f200bea9570f2477ebd38e3f34029dc1847550fb6a56f9fc3081782294"


# Optional, pinned packages built directly from Lean's generated C.
# Each digest covers sorted SHA256SUMS.txt rows relative to that kit.
C_KITS = {
    "LeanAsm-From-C/": (24, "95eda58a6a17bda877a90764c95eeaf22a50ac79155803e49ec885aa76f6b294"),
    "LeanAsm-Mathlib-C/": (63, "49bd42579419410645655b0b2049e7534d33a5f4185639be0d164f26057d0e29"),
    "LeanAsm-Add8/": (55, "d063f7b1c8dc7ab1040c3b28237b7e4303b20a25453a5ac21470b1c16c9fca47"),
}


EXTENDED_KITS = {
    "LeanAsm-Examples/": (51, "82e241f3ae90911133da333f7c5703192f9a8dee94c8d66c139dd4b730b04315"),
    "LeanAsm-Pairs/": (94, "936978114db004595c4782a03b3ffc32c593394fdd50324c8eb210092cc2cdd5"),
    "LeanAsm-Signs/": (55, "84053abf25a89bb833e27c46d4d339a1c39d9a121c471851bf8a9f59bef04863"),
}
INDEX_123 = {"c948943ef084ff72f8083da639abcc227273f65622ea6a43fc0145dac0b8da56",
             "93c1518197f8d37fffd0c89dcbdc55595fcb7f34c95bbb32aa8b609fcb581048"}
INDEX_128 = {"8c3928a896b8489e9083da4ccaba548f4402066e533a452ec2562d8091826117",
             "38d2e40e0dbb53b81935c7dab7f181998b08adc1bb34005f94baecd842e97b78"}
# Here the hash covers every file, including a kit's own manifest, if present.
COMPANIONS = {
    "LeanAsm-Windows-x64/": (294, "197b1fc409c80216d98ec2a71502ad1a3acd6bc61dd7b8070e7b7863605720a0"),
    "LeanModule-Windows-x64/": (11, "b3773f45df34f6bced9a30993c10b605b4e68c41a8bba9590b0ba07edc5fe4d3"),
    "LeanAsm-Kernel/": (125, "c62b0de21debbe2f053145505050ae0377d03a2c2af8ebac9699f5cbc80aa8e0"),
    "LeanAsm-Theorems/": (24, "915334757c5715580ab34163ac7dd1541835a902110ab228029e95fc5e9000e5"),
    "LeanAsm-Assembly-Build/": (175, "2b6ac9ac63a39728b9e9a17b9d387202e86c8ec91dfc84e5ed49f502b64a1992"),
}


INDEX_137 = {"74956058ae64b1f1db8087e6250943543516d67674e4f87ffd0518ab3b0d1d1c",
             "617aca13b6c02ec6168b75e2430f4d10e57810b315cf4fa10ffe4d15b2f6e13c"}
ADDITIONS_137 = {
    "LeanAsm-Cast/": (45, "dc0f1ead406eafb6035fcf52e5d37b27bc829d5ed1d7a93562d024ad314d9c79"),
    "LeanAsm-Ctz/": (58, "2b2c2f42458fdc257b2018544b42326e03ebba35d5d733f223ec8485c62bf7f3"),
    "LeanAsm-MathChars/": (71, "947354fe9e61a6a01208311cbb3ab836df51ba5e764a8d48767f64707827c2ea"),
    "LeanAsm-Span/": (41, "ac6d2503ccfd6ae65f2afc63e7d1269702f5e6562359e1e5f341ac1715b0c504"),
    "LeanAsm-Functions/": (22, "ed76dbec0e9ab9872a711d7e97cde906ddad330865e33d9cc83973a4e568ea58"),
    "LeanAsm-Closed/": (75, "fbca68311462b4d92e055145efa9ea5c5d85fd1ab594529091923ae1d01282a7"),
    "LeanAsm-Extern/": (104, "188dfffd31540d70c7b80ce6cf9d7bb420e08768fbcd04b9791d75a4af2d5dd2"),
    "LeanAsm-216/": (768, "62d4768507f154c8f8e80d18dd4878975fd10f24dbd36df4cb26cf12721790e0"),
}


INDEX_143_PORTABLE = "0e2180acf47c460df3c8399539002b327cccc5ea42f0fd6b716f1362346af1a9"
INDEX_143_FULL = "d05b192154672048ebe45080bdec6347cde821281f41b417460ce74b60c902a1"
INDEX_143 = {INDEX_143_PORTABLE, INDEX_143_FULL}
BOOT_INDEX_143 = "0cee085ae9ff073f4aca307b2502c4058608663cb98df2304de944d052ee75f8"
UPDATES_143 = {
    "LeanAsm-Windows-x64/": (294, "40ae1901c73b9c1c70b57fdc2ec60bab58d879bb1a283f81d7913eeb49daa2d7"),
    "LeanAsm-Assembly-Build/": (175, "19831bdc806d914ca242ee696db4e343fa20f3c883532b6a26dfc285cd92dfc2"),
    "LeanAsm-Propext/": (154, "822bd29e80cd22ea8eb89a0611868e2797b04367ffac9595efbde5020b689c55"),
    "LeanAsm-Axioms/": (216, "def5f52c038af3a541fa0a2d0b1c368a7e3a3b6b3bd6fbe71378458ef917a356"),
    "LeanAsm-Edges/": (97, "c865b8f3d5b10da884d80c59fc2362547eba62ccba815002e332308fb95f027f"),
    "LeanAsm-ELF-Build/": (214, "570d5ae080155803bad39e4c0ac857af5106d16891329e3ee75bef19179b1b13"),
    "LeanAsm-Fixed/": (86, "b2204bf28737600695defd27422a4cc9db4b7a72aad2e64fc6e38ad219d90cd5"),
    "LeanAsm-Xor3/": (44, "d0e8795c76325fb79de16595a432070da6a47b94e0c2fa5032591a8a598121a5"),
    "Bool/": (8, "dad1c3aeb50666df1b2119a859540a08daab6aee021b8a073047337d05f529dc"),
}
PORTABLE_TEST_143 = "1dc8de0e7fe54825fb642842d08a1d6e05bf9fddb3dde4eef1df3fc1211cfd6f"
COMPILER_TEST_143 = "f6ad3bb244489284f22a0a54ff5b58ad26f6d319db02e6950c220cf5be6b9020"


def c_inventory(files, required=False):
    """Recognize each fixed landing page and avoid silently falling back to three examples."""
    extra = any(k.startswith(("LeanAsm-Pairs/", "LeanAsm-Signs/")) for k in files)
    modern = extra or "CONGRUENCE.tsv" in files
    index = files.get("Start.html")
    added = any(k.startswith(tuple(ADDITIONS_137)) for k in files)
    current = index in INDEX_143
    recent = current or index in INDEX_137
    new_dirs = tuple(UPDATES_143.keys() - COMPANIONS.keys())
    if "Bool-Test.cmd" in files or "Bool-Compile.cmd" in files or any(k.startswith(new_dirs) for k in files):
        require(current, "Stage 143 components require their own index")
    if current:
        require(files.get("Bool-Test.cmd") == PORTABLE_TEST_143, "changed portable Bool test")
    require(not added or recent, "missing or incorrect distribution index")
    if not required and not modern and index is None and not any(k.startswith(tuple(C_KITS)) for k in files):
        return
    if modern or index in INDEX_128 or recent:
        require((index in INDEX_128 or recent) and files.get("CONGRUENCE.tsv") ==
                "b6df409a1006be20f5f1f0dfded69db7931ae17b8859018a4fa004fae6a4e421", "missing or changed distribution index")
        companions = {**COMPANIONS, **UPDATES_143} if current else COMPANIONS
        for prefix, (size, pin) in companions.items():
            subset = {k[len(prefix):]: h for k, h in files.items() if k.startswith(prefix)}
            text = "".join(f"{v}  {k}\n" for k, v in sorted(subset.items())).encode()
            require(len(subset) == size and hashlib.sha256(text).hexdigest() == pin,
                    "mismatched Windows component " + prefix)
        kits = {**C_KITS, **EXTENDED_KITS}
        if recent:
            kits.update(ADDITIONS_137)
    else:
        require(index in INDEX_123, "missing or changed Stage 123 index")
        kits = C_KITS
    for prefix, (size, pin) in kits.items():
        subset = {k[len(prefix):]: h for k, h in files.items() if k.startswith(prefix)}
        found = subset.pop(LIST, None)
        require(len(subset) == size and found == pin, "missing or changed examples in " + prefix)
        text = "".join(f"{v}  {k}\n" for k, v in sorted(subset.items())).encode()
        require(hashlib.sha256(text).hexdigest() == pin, "example digest mismatch in " + prefix)


def bootstrap_inventory(files):
    """Keep the three-seed experiment intact, including the non-executable inputs."""
    local = {k[len(BOOTSTRAP):]: h for k, h in files.items() if k.startswith(BOOTSTRAP)}
    index = files.get("Start.html")
    if index in INDEX_143:
        require(index == INDEX_143_FULL and files.get("Bool-Compile.cmd") == COMPILER_TEST_143 and local,
                "missing test, bootstrap or incorrect full index")
    if not local:
        require("Test-Bootstrap.cmd" not in files, "bootstrap inputs missing")
        return
    expected = local.pop(LIST, None)
    body = "".join(f"{v}  {k}\n" for k, v in sorted(local.items())).encode()
    pin = BOOT_INDEX_143 if index == INDEX_143_FULL else BOOT_INDEX
    require(hashlib.sha256(body).hexdigest() == expected == pin,
            "unexpected bootstrap manifest")
    require(len(local) == 14094 and sum(k.endswith(".s") for k in local) == 13153 and
            {k for k in local if k.lower().endswith(".exe")} ==
            {"Seeds/lean-assemble.exe", "Seeds/lean-link.exe", "Seeds/lean-object.exe"},
            "unexpected bootstrap programs")
    require({"Test-Bootstrap.cmd", "Nat-Routes/Rebuild.cmd", "Proof-Code/Compare.cmd",
             "Proof-Code/RebuiltChanged.lean", "Proof-Code/target.h"} <= files.keys(),
            "incomplete proof and native comparison")
    require(not any(k.startswith((REBUILD, LEAN_REBUILD)) for k in files), "mixed rebuild layouts")
    for name in ("lean-assemble.exe", "lean-object.exe", "lean-link.exe"):
        require(files.get("LeanAsm-Assembly-Build/bin/" + name) == local["Seeds/" + name],
                "different bootstrap seed " + name)
    for name in ("lean-v5-check.exe", "lean-assemble.exe", "lean-object.exe"):
        require(files.get(BUILDER + name) == files[PORTABLE + "bin/" + name],
                "different builder tool " + name)


def native_inventories(files):
    """Check the nested manifests against the source profiles and shipped tools."""
    bootstrap_inventory(files)
    c_inventory(files)
    if REBUILD + "ElanRebuild.exe" in files:
        import elan_rebuild as elan
        entries = {k[len(REBUILD):]: v for k, v in files.items() if k.startswith(REBUILD)}
        checksum = entries.pop(elan.LIST, None)
        require(elan.EXE in entries and
                hashlib.sha256(elan.inventory_bytes(entries)).hexdigest() == checksum,
                "incomplete Elan-Rebuild kit")
        entries.pop(elan.EXE)
        elan.validate(entries)
        require(desktop_tools(files, elan.TOOLS), "different Elan assembly tools")
        if ELAN + "ELAN.json" in files:
            from elan_proxies import verify_proxies
            verify_proxies({k[len(ELAN):]: h for k, h in files.items() if k.startswith(ELAN)}, entries)
    if LEAN_REBUILD + "Plan/lean.layout" in files:
        import lean_rebuild as lean
        entries = {k[len(LEAN_REBUILD):]: v for k, v in files.items() if k.startswith(LEAN_REBUILD)}
        checksum = entries.pop(lean.LIST, None)
        lean.validate_inventory(entries)
        require(hashlib.sha256(lean.inventory_bytes(entries)).hexdigest() == checksum,
                "incomplete Lean-Rebuild kit")
        require(entries["bin/lean-pack.exe"] == files.get(PORTABLE + "bin/lean-pack.exe"),
                "different Lean assembly packers")
        expected = lean.profile()["products"]
        require(expected["lean.exe"] == files.get(OFFLINE + "bin/lean.exe") and
                expected["LakeMain.exe"] == files.get(OFFLINE + "bin/lake.exe") and
                all(files.get(BUILDER + "lib/" + Path(k).name) == h
                    for k, h in expected.items() if k.endswith(".a")),
                "different Lean or library references")


def validate_name(name):
    parts = name.split("/")
    require(all(p and p not in (".", "..") and not p.endswith((" ", ".")) and
                not re.search(r'[\x00-\x1f\\:*?"<>|]', p) and
                not re.fullmatch(r"(CON|AUX|NUL|PRN|COM[1-9]|LPT[1-9])(\..*)?", p, re.I)
                for p in parts), "invalid Windows member " + repr(name))


def headroom(reserve_mib):
    if reserve_mib:
        require(reserve_mib > 0 and os.name == "nt", "use --reserve-mib on Windows only")
        from rebuild_sdk import wait_memory
        wait_memory(reserve_mib)


def transfer(src, dst=None, reserve_mib=0):
    h = hashlib.sha256()
    while True:
        headroom(reserve_mib)
        chunk = src.read(256 << 10)
        if not chunk:
            break
        h.update(chunk)
        if dst is not None:
            dst.write(chunk)
    return h.hexdigest()


def text_file(source):
    text = (HERE / source).read_text(encoding="utf-8-sig").replace("\n", "\r\n")
    return text.encode("ascii" if source.endswith(".cmd") else "utf-8-sig")


def addon(driver, modules, dest):
    """Take only linked files that are explicitly recorded, never local logs."""
    source = driver.resolve(strict=True)
    link = json.loads((source / "LINK.json").read_bytes())
    require(link["executable"] == "ReplayModules.exe" and link["platform"] == "windows"
            and link["linked"] >= link["required"] > 0, "invalid replay link")
    files = link["files"]
    require({"ReplayModules.exe", "ReplayModules.lean", "ReplayModules.s", "ReplayModules.c",
             "ReplayModules.o", "replay_budget.s", "replay_budget.o"} <= files.keys(),
            "incomplete replay build")
    inventory(modules)
    dest.mkdir(parents=True)
    for name, signature in files.items():
        validate_name(name)
        require("/" not in name and sha(source / name) == signature, "linked file changed: " + name)
        with (source / name).open("rb") as src, (dest / name).open("xb") as dst:
            require(transfer(src, dst) == signature, "copy mismatch: " + name)
    (dest / "LINK.json").write_bytes((source / "LINK.json").read_bytes())
    (dest / "MODULES.tsv").write_bytes(modules.read_bytes())
    (dest / "replay.py").write_bytes((HERE / "replay.py").read_bytes())
    (dest / "Replay-Test.cmd").write_bytes(text_file("Replay-Test.cmd"))
    (dest / "README.txt").write_bytes(text_file("Replay-Guide.txt"))
    return link


class Archive:
    def __init__(self, target, reserve_mib=0):
        self.reserve_mib = reserve_mib
        self.target = target
        self.sums = {}
        self.seen = set()

    def add(self, name, src, expected=None):
        validate_name(name)
        require(name.casefold() not in self.seen, "Windows name collision " + name)
        self.seen.add(name.casefold())
        item = zipfile.ZipInfo(FOLDER + name)
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        item.compress_type = zipfile.ZIP_DEFLATED
        # All individual files in the snapshot are below 2 GiB. The central
        # directory uses ZIP64 because there are more than 65535 members.
        with self.target.open(item, "w") as dst:
            checksum = transfer(src, dst, self.reserve_mib)
        if expected is not None:
            require(checksum == expected, "file differs from manifest: " + name)
        self.sums[name] = checksum
        if len(self.sums) % 5000 == 0:
            print("Packed", len(self.sums), flush=True)

    def loaded(self, path, prefix, folder, index=None):
        if path.is_dir():
            require(index, "the portable component must be a ZIP")
            path = path.resolve(strict=True)
            metadata = (path / index).read_bytes()
            files = json.loads(metadata)["files"]
            for name, checksum in sorted(files.items()):
                validate_name(name)
                source = (path / name).resolve(strict=True)
                require(source.is_relative_to(path), "external file in component")
                with source.open("rb") as stream:
                    self.add(folder + name, stream, checksum)
            self.add(folder + index, io.BytesIO(metadata))
            return files
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            require(len(names) == len(set(names)) and all(n.startswith(prefix) for n in names),
                    "unexpected contents in " + path.name)
            files = {}
            if index:
                meta = json.loads(z.read(prefix + index))
                files = meta["files"]
                require(set(names) == {prefix + p for p in (*files, index)}, "manifest mismatch")
            for entry in sorted(names):
                name = entry[len(prefix):]
                with z.open(entry) as src:
                    self.add(folder + name, src, files.get(name))
        return files

    def finish(self):
        required = components(self.sums)
        require(required <= self.sums.keys(), "missing entries " + str(required - self.sums.keys()))
        body = "".join(f"{h}  {n}\n" for n, h in sorted(self.sums.items()))
        self.add(LIST, io.BytesIO(body.encode()))


def metadata(path, prefix, name):
    if path.is_dir():
        return json.loads((path / name).read_bytes())
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read(prefix + name))


def rebuild_kit(build, src):
    """Require a complete GNU or native Elan kit matching the portable tools."""
    require(src.is_file(), "use an Elan-Rebuild ZIP")
    with zipfile.ZipFile(src) as z:
        listing = z.read(REBUILD + LIST)
    files = {}
    for row in listing.decode("utf-8").splitlines():
        h, sep, key = row.partition("  ")
        require(sep and key != LIST and key not in files and re.fullmatch("[0-9a-f]{64}", h),
                "bad Elan-Rebuild checksum entry")
        validate_name(key)
        files[key] = h
    files[LIST] = hashlib.sha256(listing).hexdigest()
    names = {REBUILD + k for k in files}
    native = bool(names & NATIVE_ELAN)
    required = REBUILD_COMMON | NATIVE_ELAN if native else REBUILD_FILES
    require(required <= names, "incomplete Elan-Rebuild kit")
    for name in ("lean-pack.exe", "lean-assemble.exe", "lean-object.exe"):
        require(files["bin/" + name] == build.sums.get(PORTABLE + "bin/" + name),
                "rebuild and portable tools differ")
    launcher = "Build-Elan-Native.cmd" if native else "Build-Elan.cmd"
    require(files["Build-Elan.cmd"] == hashlib.sha256(text_file(launcher)).hexdigest(),
            "different Build-Elan.cmd")
    build.loaded(src, REBUILD, REBUILD)
    require({k[len(REBUILD):]: v for k, v in build.sums.items() if k.startswith(REBUILD)} == files,
            "Elan-Rebuild ZIP differs from its checksums")


def lean_rebuild_kit(build, src, kit, tools):
    """Require the assembly set, links and SDK in the same distribution to agree."""
    import lean_rebuild as lean
    require(src.is_file(), "use a Lean-Rebuild ZIP")
    with zipfile.ZipFile(src) as z:
        body = z.read(LEAN_REBUILD + lean.LIST)
    build.loaded(src, LEAN_REBUILD, LEAN_REBUILD)
    files = {k[len(LEAN_REBUILD):]: v for k, v in build.sums.items()
             if k.startswith(LEAN_REBUILD) and k != LEAN_REBUILD + lean.LIST}
    lean.validate_inventory(files)
    require(body == lean.inventory_bytes(files), "wrong Lean-Rebuild checksum list")
    require(files["bin/lean-pack.exe"] == build.sums.get(PORTABLE + "bin/lean-pack.exe"),
            "different assembly packers")
    meta = lean.profile()
    require(all(tools.get("llvm/" + k) == h for k, h in meta["tools"].items()),
            "different linker inputs")
    products = meta["products"]
    require(products["lean.exe"] == kit["bin/lean.exe"] and
            products["LakeMain.exe"] == kit["bin/lake.exe"] and
            all(tools.get("lib/" + k.split("/")[1]) == h for k, h in products.items()
                if k.endswith(".a")), "wrong compiler or library references")


def package(args, target, replay):
    with zipfile.ZipFile(target, "x", allowZip64=True, compression=zipfile.ZIP_DEFLATED) as archive:
        build = Archive(archive, getattr(args, "reserve_mib", 0))
        build.add("README.txt", io.BytesIO(text_file("Complete-Guide.txt")))
        build.add("Test-All.cmd", io.BytesIO(text_file("Test-All.cmd")))
        kit = build.loaded(args.kit, "", OFFLINE, "OFFLINE.json")
        tools = build.loaded(args.builder, BUILDER, BUILDER, "BUILDER.json")
        build.loaded(args.portable, PORTABLE, PORTABLE)
        if getattr(args, "elan_rebuild", None):
            rebuild_kit(build, args.elan_rebuild)
        if getattr(args, "lean_rebuild", None):
            lean_rebuild_kit(build, args.lean_rebuild, kit, tools)
        if args.elan:
            proxies = build.loaded(args.elan, ELAN, ELAN, "ELAN.json")
            report = metadata(args.elan, ELAN, "ELAN.json")
            require(report["version"] == "4.2.4" and report["compiler"] == kit["bin/lean.exe"]
                    and report["lake"] == kit["bin/lake.exe"] and all(
                    proxies.get("bin/" + n + ".exe") == report["executable"]
                    for n in ("elan", "lean", "lake")), "Elan was tested with a different toolchain")
        link = json.loads((replay / "LINK.json").read_bytes())
        native = metadata(args.kit, "", "reports/NATIVE.json")
        config = metadata(args.builder, BUILDER, "BUILDER.json")
        if config.get("recovery"):
            require(config["recovery"] == 1 and "Recover-Object.cmd" in tools,
                    "missing COFF recovery command")
        if "via_object" in config:
            require(config["via_object"] == 1 and all(
                tools.get(name) and tools[name] == build.sums.get(PORTABLE + "bin/" + name)
                for name in ("lean-object.exe", "lean-assemble.exe")),
                "builder and portable COFF converters differ")
        if "studio" in config or "LeanAsmStudio.exe" in tools:
            require(config.get("studio") == config.get("via_object") == 1 and
                    {"LeanAsmStudio.exe", "examples/Probe.lean", "examples/Identity.lean"} <= tools.keys()
                    and tools.get("lean-v5-check.exe") == build.sums.get(PORTABLE + "bin/lean-v5-check.exe"),
                    "incomplete studio or mismatched proof checker")
        shell = metadata(args.kit, "", "reports/shell.json")
        require(kit.get("reports/SOLVER.json") == tools.get("lib/SOLVER.json") ==
                link.get("solver_build_sha256") == shell.get("solver_build_sha256") and
                tools["lib/libcadical.a"] == shell["runtime"]["libcadical.a"] ==
                link["runtime"]["libcadical.a"], "mixed solver builds")
        resource = shell["files"].get("utf8.o")
        require(resource and resource == link["files"].get("utf8.o") == tools.get("lib/utf8.o"),
                "rebuild the modern components with the same --utf8 resource")
        require(link["archive_sha256"] == native["archive_sha256"] and
                link["cpp_build_sha256"] == kit["reports/RUNTIME.json"] and
                config["compiler"] == kit["bin/lean.exe"] and tools, "mixed builds")
        for path in sorted(replay.iterdir()):
            with path.open("rb") as stream:
                build.add(KERNEL + path.name, stream)
        native_inventories(build.sums)
        build.finish()
        return build.sums


def manifest(z):
    entries = z.infolist()
    seen = set()
    for info in entries:
        path = info.filename
        require(path == info.orig_filename and path.startswith(FOLDER)
                and path.casefold() not in seen, "unexpected or repeated path: " + path)
        validate_name(path[len(FOLDER):])
        seen.add(path.casefold())
    body = z.read(FOLDER + LIST)
    files = {}
    for line in body.decode().splitlines():
        h, sep, name = line.partition("  ")
        require(sep and name != LIST and name not in files and re.fullmatch("[0-9a-f]{64}", h),
                "bad checksum row")
        files[name] = h
    files[LIST] = hashlib.sha256(body).hexdigest()
    require({FOLDER + name for name in files} == set(z.namelist()) and components(files) <= files.keys(),
            "incomplete package")
    native_inventories(files)
    if LEAN_REBUILD + "SHA256SUMS" in files and LEAN_REBUILD + "Plan/lean.layout" not in files:
        entries = {n[len(LEAN_REBUILD):]: h for n, h in files.items()
                   if n.startswith(LEAN_REBUILD) and n != LEAN_REBUILD + "SHA256SUMS"}
        manifest_data = "".join(f"{entries[k]}  {k}\n" for k in sorted(entries)).encode()
        require(sum(k.startswith("Modules/") and k.endswith(".s") for k in entries) == 12120 and
                sum(k.startswith("Windows-Runtime-Images/") and k.endswith(".s")
                    for k in entries) == 174 and
                hashlib.sha256(manifest_data).hexdigest() == files[LEAN_REBUILD + "SHA256SUMS"],
                "incomplete Lean-Rebuild kit")
    return files


def extraction_root(path, digest, resume):
    # A marker ties a partial extraction to one manifest. Only our own
    # temporary files go here. Existing installed files are never replaced.
    path = Path(os.path.abspath(path))
    require(not path.is_symlink() and path.resolve() == path, "use a physical extraction directory")
    marker = path / (".leanasm-" + digest)
    if path.exists():
        require(resume and path.is_dir(), "use a fresh directory or --check --resume")
        require(marker.is_dir() and marker.resolve() == marker,
                "no interrupted extraction for this manifest")
    else:
        path.mkdir(parents=True)
        marker.mkdir()
    return path, marker


def install(src, out, expected, marker, reserve_mib):
    """Leave a complete, verified file or no file at its final name."""
    require(out.resolve() == out and not out.is_symlink(), "redirected output " + str(out))
    if out.exists():
        require(out.is_file(), "expected a file " + str(out))
        with out.open("rb") as stream:
            require(transfer(stream, reserve_mib=reserve_mib) == expected,
                    "existing file differs " + str(out))
        # Existing output cannot vouch for a damaged archive.
        require(transfer(src, reserve_mib=reserve_mib) == expected, "bad entry " + str(out))
        return True
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(prefix="entry-", dir=marker, delete=False)
    staged = Path(tmp.name)
    try:
        with tmp:
            require(transfer(src, tmp, reserve_mib) == expected, "bad entry " + str(out))
        # Windows rename and POSIX link both fail if a target appeared.
        if os.name == "nt":
            staged.rename(out)
        else:
            os.link(staged, out)
    finally:
        staged.unlink(missing_ok=True)
    return False


def check(path, expected=None, extract=None, *, resume=False, reserve_mib=0):
    require(not resume or extract is not None, "--resume needs --extract")
    headroom(reserve_mib)
    with zipfile.ZipFile(path) as z:
        files = manifest(z)
        require(expected is None or files == expected, "archive and inputs differ")
        total = reused = 0
        if extract:
            extract, marker = extraction_root(extract, files[LIST], resume)
        for i, info in enumerate(z.infolist(), 1):
            name = info.filename[len(FOLDER):]
            with z.open(info) as src:
                if extract:
                    reused += install(src, extract / info.filename, files[name], marker, reserve_mib)
                else:
                    require(transfer(src, reserve_mib=reserve_mib) == files[name], "bad content " + name)
            total += info.file_size
            if i % 10000 == 0:
                print("Checked", i, flush=True)
    with path.open("rb") as stream:
        signature = transfer(stream, reserve_mib=reserve_mib)
    if extract:
        # Do not remove unknown leftovers after a forced termination.
        if not any(marker.iterdir()):
            marker.rmdir()
        print("Rechecked", reused, "existing files, installed", len(files) - reused, flush=True)
    print("Verified", len(files), "files,", total, "bytes uncompressed, ZIP", path.stat().st_size,
          signature, flush=True)
    return signature


def build(args):
    reserve = getattr(args, "reserve_mib", 0)
    headroom(reserve)
    archive = args.archive.resolve()
    require(archive.suffix.lower() == ".zip" and not archive.exists(), "choose a new ZIP")
    if args.addon:
        require(not args.addon.exists(), "choose a new directory for --addon")
    if args.extract:
        require(not args.extract.exists(), "choose a new directory for --extract")
    for path in (args.kit, args.builder, args.replay, *([args.elan] if args.elan else [])):
        if path.is_dir():
            require(not archive.is_relative_to(path.resolve()), "keep ZIP separate from inputs")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as scratch:
        folder = Path(scratch) / "Kernel-Replay"
        addon(args.replay, args.modules, folder)
        dest = Path(scratch) / archive.name
        expected = package(args, dest, folder)
        value = check(dest, expected, reserve_mib=reserve)
        if args.addon:
            folder.rename(args.addon)
        os.link(dest, archive)
    # A later extraction failure must not discard a verified multi-GB ZIP.
    if args.extract:
        require(check(archive, expected, args.extract, reserve_mib=reserve) == value,
                "verified ZIP changed during extraction")
    return value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="check an existing archive only")
    parser.add_argument("--extract", type=Path, help="also unpack to a fresh directory")
    parser.add_argument("--resume", action="store_true",
                        help="continue an interrupted --check --extract, checking existing files")
    parser.add_argument("--reserve-mib", type=int, default=0,
                        help="on Windows wait below this physical and commit headroom")
    parser.add_argument("--addon", type=Path, help="keep the replay subdirectory beside the base kit")
    parser.add_argument("--elan", type=Path, help="optional verified Elan-4.2.4 directory or kit ZIP")
    parser.add_argument("--elan-rebuild", type=Path, help="optional Elan-Rebuild ZIP from elan_kit.py or elan_rebuild.py")
    parser.add_argument("--lean-rebuild", type=Path, help="optional Lean-Rebuild ZIP from lean_rebuild.py")
    inputs = ("kit", "builder", "portable", "replay", "modules")
    for key in inputs:
        parser.add_argument("--" + key, type=Path)
    options = parser.parse_args()
    if options.resume and not (options.check and options.extract):
        parser.error("--resume needs --check --extract DIRECTORY")
    if options.reserve_mib < 0 or (options.reserve_mib and os.name != "nt"):
        parser.error("--reserve-mib needs Windows and a nonnegative value")
    if options.check:
        check(options.archive, extract=options.extract, resume=options.resume,
              reserve_mib=options.reserve_mib)
    elif all(getattr(options, key) for key in inputs):
        build(options)
    else:
        parser.error("building needs --kit, --builder, --portable, --replay and --modules")
