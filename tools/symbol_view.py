#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Make a self-contained teaching page from the checked Windows cross-link results."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
from symbol_demo import difference, swap, verify, require

TEST = Path(__file__).resolve().parents[1]/"tests/symbols"


def load(file, pin):
    data = file.read_bytes()
    require(sha256(data).hexdigest() == pin, file)
    return data


def build(kit, results, dest):
    expected = json.loads((TEST/"expected.json").read_bytes())
    require(json.loads((kit/"expected.json").read_bytes()) == expected, "exercise version")
    record = expected["demo"]
    for t, ref in record.items():
        win = t == "Windows"
        listings, objects = {}, {}
        for k, meta in ref["files"].items():
            listings[k] = load(kit/t/(k+".s"), meta["source"])
            objects[k] = load(results/t/(k+".o"), meta["object"])
        require(swap(listings["Original"]) == listings["Swapped"], t)
        require(verify(objects["Original"], objects["Swapped"]) == ref["edits"], t)
        lines = listings["Main"].splitlines()
        sym = b"lp_mathlib_Bool_xor3"
        call, = (line for line in lines if b"\tcall\t" in line and line.endswith(sym))
        offset = int(call[:8], 16)
        require(objects["Main"][offset:offset+5] == b"\xe8\0\0\0\0", t)
        fixup = b"00000033" if win else b"0000002e"
        reloc, = (line for line in lines if b"\t.reloc " in line and fixup in line
                  and line.endswith(sym))
        binaries = {}
        for k in ("Original", "Swapped"):
            prog = ref["apps"][k]
            binary = load(results/t/(k+".exe" if win else k), prog["exe"])
            binaries[k] = binary
            address = prog["call"]
            require(binary[address:address+5].hex() == prog["bytes"], "call bytes")
            shift, = unpack_from("<i", binary, address+1)
            require(address+5+shift == prog["target"], "relative address")
            body = ref["functions"]["Sum" if k == "Original" else "Carry"]
            code = bytes.fromhex(body["code"])
            require(objects["Basic"][body["offset"]:][:len(code)] == code and
                    objects[k][body["origin"]:][:len(code)] == code and
                    binary[prog["target"]:][:len(code)] == code, "function body")
            require(binary.count(code) == 1, "ambiguous definition")
            mask = sum((int(bin(i).count("1") >= 2) if k == "Swapped"
                        else bin(i).count("1") % 2) << i for i in range(8))
            require(mask == prog["mask"], "truth table")
        require(difference(binaries["Original"], binaries["Swapped"]) == ref["linked"], t)
        ref["caller"] = [call.decode(), reloc.decode()]
        ref["listings"] = {k: v.decode("ascii") for k, v in listings.items()}
        ref["raw"] = {k: objects[k].hex() for k in ("Original", "Swapped")}
    page = (TEST/"View.html").read_text("utf-8")
    payload = json.dumps(record, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    require(page.count("@@RECORD@@") == 1, "template")
    doc = page.replace("@@RECORD@@", payload).encode()
    with dest.open("xb") as f:
        f.write(doc)
    print("PASS", len(doc), sha256(doc).hexdigest())


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for k in ("kit", "results", "out"):
        ap.add_argument("--"+k, type=Path, required=True)
    a = ap.parse_args()
    build(a.kit, a.results, a.out)
