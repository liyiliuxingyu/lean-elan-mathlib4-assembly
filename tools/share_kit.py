#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compose the independent proof-checker kit from two validated assembly builds."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests/v5"
sys.path.insert(0, str(FIX))
from sharing import Module, PARTS, require


def digest(data):
    return sha256(data).hexdigest()


def kit(base, windows, linux, gui, elf_linker, cross, cases, extra, notices, output, record_mode=False,
        rule_mode=False, default_mode=False, depth_mode=False):
    """Supply the extracted GUI kit plus its Linux.sh output in cross."""
    if depth_mode:
        from depth_fixture import source
        from saturated import mutations
        scripts, program, previous = "saturated", "lean-v5-depth", "lean-v5-defaults"
        fields, library = "depth-fields", "liblean-asm-depth.a"
        fixture, archive = "Depth", "LeanAsm-Proof-Depth"
        reference = base / (previous + ".exe")
    elif default_mode:
        from defaults import BASELINE, NAMES, inspect
        scripts, program, previous = "defaults", "lean-v5-defaults", "lean-v5-rules"
        fields, library = "defaults-fields", "liblean-asm-records.a"
        fixture, archive = "Default", "LeanAsm-Proof-Defaults"
        reference = base / (previous + ".exe")

        def source():
            return (FIX/"Default.lean").read_bytes()
    elif rule_mode:
        import structures
        from rules import inspect
        scripts, program, previous = "rules", "lean-v5-rules", "lean-v5-records"
        fields, library = "rules-fields", "liblean-asm-records.a"
        fixture, archive = "Rules", "LeanAsm-Proof-Rules"
        reference = base / (previous + ".exe")

        def source():
            return (FIX/"Rules.lean").read_bytes()
    elif record_mode:
        from structures import inspect, source
        scripts, program, previous = "records", "lean-v5-records", "lean-v5-share"
        fields, library = "records-fields", "liblean-asm-records.a"
        fixture, archive = "Telescope", "LeanAsm-Proof-Records"
        reference = base / (previous + ".exe")
    else:
        from sharing import inspect, source
        scripts, program, previous = "sharing", "lean-v5-share", "lean-v5-check"
        fields, library = "share-fields", "liblean-asm-standalone.a"
        fixture, archive = "Sharing", "LeanAsm-Proof-Sharing"
        reference = base / "bin" / (previous + ".exe")
    templates = FIX / scripts
    records = {}
    pins = json.loads((templates/"pins.json").read_bytes())

    def add(name, data):
        require(name not in records and ".." not in name and not name.startswith("/"), name)
        require(data, name)
        records[name] = data

    def file(name, path):
        add(name, path.read_bytes())

    file("LICENSE", ROOT/"LICENSE")
    for n in ("LICENSE", "LICENSES"):
        file("LICENSES/Lean/"+n, notices/n)
    for dest, path in {
        "Windows/lean-fieldview.exe": gui/"Ready/lean-fieldview.exe",
        "Windows/lean-link.exe": gui/"Windows/lean-link.exe",
        "Windows/VerifyAssembly.exe": gui/"Windows/VerifyAssembly.exe",
        "Windows/lean-link-elf.exe": elf_linker,
        "Windows/" + previous + ".exe": reference,
        "Linux/lean-fieldview": cross/"lean-fieldview",
        "Linux/lean-link-elf": gui/"Linux/lean-link-elf",
        "Linux/lean-gui-link": cross/"lean-gui-link",
        "Linux/" + previous: linux/previous,
    }.items():
        file(dest, path)
    expected = {
        "PE": digest((windows/(program + ".exe")).read_bytes()),
        "ELF-SHA": digest((linux/fields/"Rebuilt").read_bytes()),
        "ARCHIVE": digest((linux/fields/library).read_bytes()),
    }

    direct_count = 8 if default_mode or depth_mode else 7

    def objects(folder, platform, total):
        with (folder/"Objects.tsv").open(encoding="ascii", newline="") as f:
            data = list(csv.DictReader(f, delimiter="\t"))
        require(len(data) == total, platform)
        names = set()
        for i, item in enumerate(data):
            key, name = item["number"], item["object"]
            require(key == f"{i:03d}" and re.fullmatch(r"[a-zA-Z0-9_.-]+\.o", name), item)
            require(name.casefold() not in names, name)
            names.add(name.casefold())
            require(item.get("group", "direct") == ("direct" if i < direct_count or platform == "Windows" else "archive"), item)
            file(platform + "/" + key + ".s", folder/(key+".s"))
        add(platform+"/Objects.tsv", (folder/"Objects.tsv").read_text(encoding="ascii").encode())
        return data

    win = objects(windows/"Windows", "Windows", 35 if default_mode or depth_mode else 34)
    lin = objects(linux/fields, "Linux", 34 if default_mode or depth_mode else 33)
    for stem, path in [(fixture, cases), ("ExtProof", extra)]:
        for suffix in (".lean", *PARTS):
            file("Examples/"+stem+suffix, path/(stem+suffix))
    if rule_mode:
        for suffix in (".lean", *PARTS):
            file("Examples/Telescope"+suffix, cases/("Telescope"+suffix))
        require(records["Examples/Telescope.lean"] == structures.source(), "provider")
    require(records["Examples/"+fixture+".lean"] == source(), "example")
    names = ["New.tsv", "Old.tsv", "Changes.tsv", "Lean.txt"]
    if not (default_mode or depth_mode):
        names.append("Graph.json")
    for n in names:
        file("Examples/"+n, cases/n)
    for n in ["Conditional.tsv", "Strict.tsv"]:
        file("Examples/"+n, extra/n)
    for name in ("Core", "SizeOf", "Tactics", "Notation", "Coe", "Prelude"):
        for suffix in PARTS:
            item = "Init/" + name + suffix
            file("Examples/"+item, extra/item)
            if name == "Prelude" or (default_mode and name in {"Tactics", "Notation", "Coe"}):
                require((cases/item).read_bytes() == records["Examples/"+item], item)
    add("Examples/Root.nul", fixture.encode() + b"\0")
    add("Examples/Mapped.tsv", b"unit\t0\t"+fixture.encode()+b".olean\n"+records["Examples/New.tsv"])
    add("Examples/Notice.txt", b"lean-v5-check: conditional on propext\n")

    # Copy altered examples for the assembly verifier only.
    # Never load these negative fixtures into the official compiler.
    image = Module(cases/(fixture+".olean"))
    if depth_mode:
        file("Windows/depth-edges.exe", windows/"depth-edges.exe")
        file("Linux/depth-edges", linux/"depth-edges")
        file("Source/DepthCheck.s", FIX/"DepthCheck.s")
        file("Source/lean4/core-depth.inc", ROOT/"lean4/core-depth.inc")
        add("Examples/Limit.tsv", b"issue\tproof\tkernel-limit\t-\n")
        add("Examples/LimitType.tsv", b"issue\ttype\tkernel-limit\t-\n")
        add("Examples/Limit.txt", b"lean-v5-check: unsupported or malformed term\n")
        changes = {key: (target, addr, new) for key,target,addr,new in mutations(image)}
        expected_rows = {
            row["mutation"]: row for row in csv.DictReader(
                records["Examples/Changes.tsv"].decode().splitlines(), delimiter="\t")
            if row["mode"]=="--explain"
        }
        require(len(changes)==24 and set(expected_rows)==set(changes), "controls")
        for directory, key, targets in [
            ("Invalid","wrong-local",["wrong81","wrong149","wrong202"]),
            ("Signature","signature-wrong202",["wrong202"])
        ]:
            target, slot, new = changes[key]
            row = expected_rows[key]
            path, data, pos = image.where(slot, len(new))
            require(row["name"]==target and row["part"]==path.name and pos==int(row["offset"])
                    and row["after"]==new.hex() and row["before"]==data[pos:pos+len(new)].hex(),key)
            for suffix in PARTS:
                item = fixture + suffix
                b = records["Examples/"+item]
                if item==path.name:
                    require(data==b,key)
                    b = b[:pos]+new+b[pos+len(new):]
                add(directory+"/"+item,b)
            bad = records["Examples/New.tsv"]
            for name in targets:
                original = f"checked\tDepth.{name}\n".encode()
                require(bad.count(original)==1,key)
                bad = bad.replace(original,f"rejected\tDepth.{name}\tproof\tkernel\t-\n".encode())
            n = len(targets)
            bad = bad.replace(b"module\t36\t28\t8\t0\n",f"module\t36\t{28-n}\t8\t{n}\n".encode())
            require(digest(bad)==row["sha256"],key)
            add(directory+"/Expected.tsv",bad)
    elif default_mode:
        annotation = Module(cases/"Init/Tactics.olean")
        prelude = Module(cases/"Init/Prelude.olean")
        changes = inspect(image, annotation, prelude)
        require(len(changes) == 100, "mutation count")
        expected_rows = {
            row["mutation"]: row for row in csv.DictReader(
                records["Examples/Changes.tsv"].decode().splitlines(), delimiter="\t")
            if row["mode"] == "--explain"
        }
        require(len(expected_rows) == 100, "missing strict mutation")
        good = records["Examples/New.tsv"]
        require(good.endswith(b"module\t21\t21\t0\t0\n"), "default baseline")

        def variant(label, offset, folder, kind, phase, why, cause, targets):
            (owner, _, address, patch, candidate), = [x for x in changes if x[1] == label]
            path, before, pos = owner.where(address, len(patch))
            row = expected_rows[label]
            require(pos == offset and pos == int(row["offset"]) and candidate in targets, label)
            stem = "Init/Tactics" if owner is annotation else fixture
            require(owner in [image, annotation] and len(patch) == 8, label)
            require(row["before"] == before[pos:pos+8].hex() and row["after"] == patch.hex(), label)
            for suffix in PARTS:
                key = stem+suffix
                data = records["Examples/"+key]
                if key == row["part"]:
                    require(path == cases/key and data == before and patch != data[pos:pos+8], key)
                    data = data[:pos]+patch+data[pos+8:]
                add(folder + "/" + key, data)
            result = good
            for target in sorted(targets):
                a = f"checked\t{target}\n".encode()
                b = f"{kind}\t{target}\t{phase}\t{why}\t{cause}\n".encode()
                require(result.count(a) == 1, target)
                result = result.replace(a, b)
            nr = len(targets)
            totals = [21, 21-nr, nr if kind == "unsupported" else 0, nr if kind == "rejected" else 0]
            line = "module\t" + "\t".join(map(str, totals)) + "\n"
            result = result.replace(b"module\t21\t21\t0\t0\n", line.encode())
            require(digest(result) == row["sha256"], label)
            add(folder + "/Expected.tsv", result)

        variant("annotation-return-data", 40088, "Domain", "unsupported", "type",
                "default-domain", "autoParam", set(NAMES) - BASELINE)
        variant("data-unbound", 87560, "Data", "unsupported", "type",
                "default-data", "Default.phrase", {"Default.proof", "Default.carrier", "Default.keep"})
        variant("type-universe", 35144, "Universe", "rejected", "type", "kernel", "-", {"Default.carrier"})
        variant("proof-wrong-field", 5456, "Invalid", "rejected", "proof", "kernel", "-", {"Default.remember"})
    else:
        if rule_mode:
            provider = Module(cases/"Telescope.olean")
            graph, changes = inspect(provider, image)
        else:
            graph, changes = inspect(image)
        require(graph == json.loads(records["Examples/Graph.json"]), "graph")
        if rule_mode:
            # Compare the same theorem with a malformed producer and a
            # well-formed producer used by an incorrect consumer.
            (owner, name, slot, new, target), = [x for x in changes if x[1] == "wide-permutation"]
            path, before, start = provider.where(slot, len(new))
            require(owner is provider and path.name == "Telescope.olean" and target == "Rules.last", name)
            require(start == 25608 and len(new) == 40 and
                    new == before[start+32:start+40] + before[start+8:start+32] + before[start:start+8], name)
            for suffix in PARTS:
                key = "Telescope"+suffix
                b = records["Examples/"+key]
                if key == path.name:
                    require(b == before, name)
                    b = b[:start]+new+b[start+len(new):]
                add("Swapped/"+key, b)
            observed = records["Examples/New.tsv"].replace(
                b"checked\tRules.last\n", b"unsupported\tRules.last\ttype\trecursor\tTelescope.Wide.rec\n")
            observed = observed.replace(b"module\t23\t23\t0\t0\n", b"module\t23\t22\t1\t0\n")
            require(digest(observed).encode() in records["Examples/Changes.tsv"], "recursor control")
            add("Swapped/Expected.tsv", observed)
            (owner, name, slot, new, target), = [x for x in changes if x[1] == "proof-last"]
            path, before, start = image.where(slot, len(new))
            require(owner is image and path.name == "Rules.olean" and target == "Rules.last", name)
            require(start == 21504 and image.word(image.word(slot)+8) == 1 and
                    image.word(int.from_bytes(new, "little")+8) == 3, name)
            delta, size = "Rules.last", 23
        elif record_mode:
            bad_id = "eta-last"
            (name, slot, new, target), = [x for x in changes if x[0] == bad_id]
            path, before, start = image.where(slot, len(new))
            require(path.name == "Telescope.olean" and target == "Telescope.many", "projection")
            require(new == (29).to_bytes(8, "little") and before[start:start+8] == (31).to_bytes(8, "little"),
                    "expected field 15 to 14")
            delta, size = "Telescope.many", 29
        else:
            name, slot, new, issue, targets = changes[0]
            require((name, issue, targets) == ("bad-right", "kernel", "doubled"), name)
            path, before, start = image.where(slot, len(new))
            require(path.name == "Sharing.olean.private" and start == graph[0]["second"][1], "edge")
            delta, size = "Sharing.doubled", 5
        for suffix in PARTS:
            key = fixture+suffix
            b = records["Examples/"+key]
            if key == path.name:
                require(b == before and b[start:start+8] != new and len(new) == 8, name)
                b = b[:start]+new+b[start+8:]
            add("Invalid/"+key, b)
        good = records["Examples/New.tsv"]
        bad = good.replace(f"checked\t{delta}\n".encode(), f"rejected\t{delta}\tproof\tkernel\t-\n".encode())
        bad = bad.replace(f"module\t{size}\t{size}\t0\t0\n".encode(), f"module\t{size}\t{size-1}\t0\t1\n".encode())
        require(digest(bad).encode() in records["Examples/Changes.tsv"], "negative check")
        add("Invalid/Expected.tsv", bad)

    checks = dict(expected, **{k: digest(b) for k, b in records.items()})
    require(checks == pins, ("fixed input changed", sorted(set(checks) ^ set(pins)),
                             [k for k in pins if k in checks and pins[k] != checks[k]]))
    add("Pins.json", (json.dumps(checks, indent=2, sort_keys=True)+"\n").encode())

    def script(name, windows):
        sep, out = ("\\", "%out%") if windows else ("/", "$out")
        actions = dict(checks)

        def path(folder, item):
            return '"' + sep.join([out, folder, item["object"]]) + '"'

        for tag, folder, rows in [("COFF", "Windows", win), ("ELF", "Linux", lin)]:
            lines = []
            for item in rows:
                text = folder + sep + item["number"] + ".s"
                cmd = '"%view%"' if windows else '"$view"'
                line = cmd + ' build "' + text + '" ' + path(tag, item)
                lines.append(line + (" || goto done" if windows else ""))
            actions[tag] = "\n".join(lines)
        for key, tag, group in [("DIRECT", "ELF", lin[:direct_count]), ("MEMBERS", "ELF", lin[direct_count:]),
                                ("WIN-OBJECTS", "COFF", win)]:
            actions[key] = " ".join(path(tag, item) for item in group)
        original = (templates/name).read_text(encoding="ascii")
        complete = re.sub(r"@([a-zA-Z0-9./-]+)@", lambda m: actions[m[1]], original)
        require(max(map(len, complete.splitlines())) < 3800, "command length")
        add(name, (complete.replace("\n", "\r\n") if windows else complete).encode("ascii"))

    script("Win7-Test.cmd", True)
    script("Linux.sh", False)
    for name in ("README.txt", "Index.html"):
        add(name, (templates/name).read_text(encoding="utf-8").encode())
    add("SHA256SUMS.txt", "".join(digest(records[k])+"  "+k+"\n" for k in sorted(records)).encode())
    require(len({name.casefold() for name in records}) == len(records), "duplicate")
    with zipfile.ZipFile(output, mode="x") as z:
        for k, data in sorted(records.items()):
            f = zipfile.ZipInfo(archive+"/"+k, (2026, 12, 31, 0, 0, 0))
            executable = k.endswith((".exe", ".cmd", ".sh")) or (k.startswith("Linux/") and not k.endswith((".s", ".tsv")))
            f.create_system = 3
            f.external_attr = (0o100755 if executable else 0o100644) << 16
            z.writestr(f, data, zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS proof kit", len(records), sum(map(len, records.values())), digest(output.read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("base", "windows", "linux", "gui", "elf_linker", "cross", "cases", "extra", "notices", "output"):
        cli.add_argument(item, type=Path)
    variants = cli.add_mutually_exclusive_group()
    variants.add_argument("--depth", dest="depth_mode", action="store_true")
    variants.add_argument("--defaults", dest="default_mode", action="store_true")
    variants.add_argument("--rules", dest="rule_mode", action="store_true")
    variants.add_argument("--records", dest="record_mode", action="store_true")
    kit(**vars(cli.parse_args()))
