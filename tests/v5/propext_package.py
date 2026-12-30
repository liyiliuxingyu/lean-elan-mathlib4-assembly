#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the Windows/Linux comparison kit from a tested, pinned Lean 4.39 sample."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from propext_compare import validate
from propext import DEPS, SUFFIXES, NOTICE, parse
from kernel_package import HERE, ROOT, audit, digest, pinned, require, sources

NAME = "LeanAsm-Propext"
FIXTURES = "62047a9ba6238f620ae8cb44a1be7b64f86301f682fde5617bcb89c81e1973a2"
STRICT = "065826760cf9be0c549538033aa8bbf2f31972ef7a160dd13b0b757c42e5af9a"
CONDITIONAL = "2d95ba39e465c4f5cb3816204fcaef1e1ad8e2a25ca63db8be10a7f4ba89810e"
TAGS = ("checked", "unsupported", "rejected", "conditional-propext")


def listing(files):
    return "".join(f"{digest(v)}  {k}\n" for k, v in sorted(files.items())).encode()


def survey(strict, report):
    one, two = pinned(strict, STRICT), pinned(report, CONDITIONAL)
    items, counts, module, units = [], Counter(), None, 0
    for x, y in zip(one.decode().splitlines(), two.decode().splitlines(), strict=True):
        a, b = x.split("\t"), y.split("\t")
        if a[0] == "unit":
            require(not module and a == b and int(a[1]) == units, y)
            module = a[2].removesuffix(".olean").replace("/", ".")
            units += 1
            local = Counter()
        elif a[0] == "module":
            require(module and b[0] == "module" and
                    list(map(int, b[1:])) == [sum(local.values()), *[local[v] for v in TAGS]], y)
            module = None
        else:
            require(module and a[1] == b[1] and b[0] in TAGS and
                    (a[0] == "checked") == (b[0] == "checked"), y)
            counts[b[0]] += 1
            local[b[0]] += 1
            if b[0] == "conditional-propext":
                require(a[0] == "unsupported" and a[2] in ("type", "proof") and
                        a[3:] == ["axiom", "propext"] and len(b) == 2, x)
                items.append([module, a[1], a[2]])
    require(not module and units == 12120 and sum(counts.values()) == 585804 and
            counts["checked"] == 15077 and not counts["rejected"] and
            len({(m, t) for m, t, _ in items}) == len(items), "report coverage")
    return {"rows": items, "counts": dict(counts), "units": units}


def generate(a):
    names = ["Strict.tsv", "Conditional.tsv", "ExtProof.lean"]
    names.extend(k+".olean"+tag for k in ["ExtProof", *["Init/"+dep for dep in DEPS]]
                 for tag in SUFFIXES)
    cases = {key: (a.sample/key).read_bytes() for key in names}
    require(digest(listing(cases)) == FIXTURES, "unexpected fixture closure")
    require(cases["ExtProof.lean"] == (HERE/"ExtProof.lean").read_text("utf-8").encode(), "source")
    parse(cases["Strict.tsv"], False)
    parse(cases["Conditional.tsv"], True)
    files = {"Examples/"+key: v for key, v in cases.items()}
    files["Windows/lean-v5-check.exe"] = pinned(a.win, "32720c85a6ac27de447c1515aa89151a29ef9c9079bc4d23ed1587d1e51f9fed")
    files["Linux/lean-v5-check"] = pinned(a.elf, "2d177e5011d03255e6c6dcd9eac71f6cb1be125cd66e02d2f2026cd5c9a877fc")
    manifest = validate(a.comparison)
    require(json.loads((a.comparison/"Comparison.json").read_bytes()) == manifest, "code comparison")
    for side, items in manifest["sha256"].items():
        for filename in items:
            files["Proof-Code/"+side+"/"+filename] = (a.comparison/side/filename).read_bytes()
    files["Proof-Code/Comparison.json"] = (a.comparison/"Comparison.json").read_bytes()
    files["Windows/lean-assemble.exe"] = pinned(a.win.parent/"lean-assemble.exe",
         "e43dca3724048cd3d3b47ef2c3b76a1f07fad1bfd01f3b47556db31641ff9b8f")
    files["Windows/lean-object.exe"] = pinned(a.win.parent/"lean-object.exe",
         "5e7f58e15afd0ed1625b411ea403b4dd6585c82fc5b4d9fff29ef890ad259532")
    files["Windows/lean-elf.exe"] = pinned(a.reader,
         "e0bf50b5b98d49d5b3cd9de2b773c2dc75875b310db673f29664869bfdd875db")
    files["Linux/lean-assemble"] = pinned(a.elf.parent/"lean-assemble",
         "afd265973c674c4ec43d2d344b79ef2ab5517ecda9b64941a1138d12f5575203")
    files["Linux/lean-object"] = pinned(a.elf.parent/"lean-object",
         "830b2d646f83258528ba024aecde019262719f090c9a84bc2cbb6a9741f55f29")
    files["Expected/Stream.tsv"] = b"unit\t0\tExtProof.olean\n"+cases["Conditional.tsv"]
    files["Expected/Modules.nul"] = b"ExtProof\0"
    files["Expected/Notice.txt"] = NOTICE
    for tag, key in (("StrictSame", "propext"), ("OtherAxiom", "ExtProof.aliasExt"),
                     ("Shadow", "ExtProof.Pretend.propext")):
        files["Expected/"+tag+".txt"] = b"issue\tproof\taxiom\t"+key.encode()+b"\n"
    files["Lean-LICENSE.txt"] = pinned(a.notices/"LICENSE",
                                       "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e")
    files["Lean-NOTICES.txt"] = pinned(a.notices/"LICENSES",
                                       "0b3a608e1a0026e69d27a994a57717e2a31d0540104a86b4cdd1134f46f304aa")
    files["LICENSE"] = (ROOT/"LICENSE").read_text("utf-8").encode()
    files["Win7-Test.cmd"] = (ROOT/"windows/Propext-Test.cmd").read_text("ascii").replace("\n", "\r\n").encode()
    files["Test-Propext.sh"] = (ROOT/"linux/Propext-Test.sh").read_bytes().replace(b"\r\n", b"\n")
    files["README.txt"] = (HERE/"Propext.txt").read_text("utf-8").replace("\n", "\r\n").encode("utf-8-sig")
    for name in ("cache-check.s", "core-check.s"):
        sources(files, "lean4/"+name)
    with tempfile.TemporaryDirectory(dir=a.scratch.resolve(strict=True)) as name:
        d = Path(name).resolve()
        for key, data in files.items():
            path = d/key
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        check = audit.audit(d/"Windows")
        require("PASS: 4 binaries" in check, "Windows import audit")
        files["Win7-PE.txt"] = check.replace("\n", "\r\n").encode("ascii")
        command = ([os.environ["COMSPEC"], "/d", "/c", "Win7-Test.cmd", "--batch"] if os.name == "nt"
                   else ["/bin/sh", "Test-Propext.sh"])
        if os.name != "nt":
            for item in (d/"Linux").iterdir():
                item.chmod(0o755)
        proc = subprocess.run(command, cwd=d, stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
        require(not proc.returncode and not proc.stderr and b"PASS - direct and packed" in proc.stdout,
                (proc.returncode, proc.stdout[-210:], proc.stderr[:210]))
    info = survey(a.strict, a.report)
    files["Conditional-library.tsv"] = ("module\ttheorem\tstrict_phase\n" +
        "".join("\t".join(row)+"\n" for row in info["rows"])).encode()
    files["Coverage.json"] = (json.dumps(dict(counts=info["counts"], modules=info["units"],
        strict_sha256=STRICT, conditional_sha256=CONDITIONAL), sort_keys=True, indent=2)+"\n").encode()
    info.update(source=cases["ExtProof.lean"].decode(), strict=cases["Strict.tsv"].decode(),
                experimental=cases["Conditional.tsv"].decode())
    payload = json.dumps(info, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (HERE/"Propext.html").read_text("utf-8")
    require(template.count("@@RECORDS@@") == 1, "viewer marker")
    files["Index.html"] = template.replace("@@RECORDS@@", payload).encode()
    return files


def package(a):
    files = generate(a)
    files["SHA256SUMS.txt"] = listing(files)
    executable = {"Linux/lean-v5-check", "Linux/lean-object", "Linux/lean-assemble", "Test-Propext.sh"}
    output = a.out
    with zipfile.ZipFile(output, "x") as z:
        for key, data in sorted(files.items()):
            info = zipfile.ZipInfo(NAME + "/" + key)
            info.create_system = 3
            info.external_attr = (0o100755 if key in executable else 0o100644) << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        require(z.namelist() == [NAME + "/" + k for k in sorted(files)], "unexpected members")
        for k, body in files.items():
            info = z.getinfo(NAME + "/" + k)
            require(bool((info.external_attr >> 16) & 0o111) == (k in executable), k)
            require(z.read(info) == body, k)
    print("Verified", len(files), "files", output.stat().st_size, digest(output.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("win", "elf", "reader", "comparison", "sample", "notices", "strict", "report", "scratch", "out"):
        p.add_argument("--"+arg, type=Path, required=True)
    package(p.parse_args())
