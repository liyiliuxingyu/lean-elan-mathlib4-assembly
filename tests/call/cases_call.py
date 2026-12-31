#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract generated pointer wrappers and prove each callee ABI from the pinned table."""
from pathlib import Path
from collections import Counter
import argparse
import csv
import json
import re
import sys
import struct

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"leaf"))
from cases import V, HEADER, DECL, RET, FUNCTIONS, MODULES, frame, unpack, digest, save
from verify import require

CALL = re.compile(r"("+V+r")\s*=\s*(l(?:p)?_\w+)\s*\(([^()]*)\)", re.ASCII)
DEC = re.compile(r"lean_dec(_ref)?\s*\(\s*("+V+r")\s*\)", re.ASCII)
SIGNATURE = re.compile(rb"LEAN_EXPORT lean_object\* (l(?:p)?_\w+)\(([^()]*)\)\{")


def signature(body):
    m = SIGNATURE.match(body)
    if m and (not m[2] or all(DECL.fullmatch(k.decode().strip()) for k in m[2].split(b","))):
        return m[1], 1 + m[2].count(b",") if m[2] else 0


def parse_call(data):
    if not 1 <= len(data) <= 65536 or not data.isascii() or b"\0" in data:
        return
    match = HEADER.fullmatch(data.decode().strip())
    if not match or len(match[1]) > 2047:
        return
    args = []
    if match[2].strip():
        for param in match[2].split(","):
            m = DECL.fullmatch(param.strip())
            if not m or m[1] in args or len(args) >= 64:
                return
            args.append(m[1])
    lines = [s.strip() for s in match[3].split(";")]
    if len(lines) < 4 or lines.pop():
        return
    ret = RET.fullmatch(lines.pop())
    dec = DECL.fullmatch(lines.pop(0))
    call = CALL.fullmatch(lines.pop(0))
    if not ret or not dec or not call or dec[1] in args or dec[1] != ret[1] or call[1] != ret[1]:
        return
    target = call[2]
    if target == match[1] or len(target) > 2047:
        return
    slots = []
    if call[3].strip():
        for a in call[3].split(","):
            a = a.strip()
            if a not in args or len(slots) >= 64:
                return
            slots.append(args.index(a))
    drops = []
    seen = set()
    for s in lines:
        m = DEC.fullmatch(s)
        if not m or m[2] not in args or m[2] in seen:
            return
        seen.add(m[2])
        drops.append(args.index(m[2]) + (64 if m[1] else 0))
    return match[1], len(args), target, tuple(slots), tuple(drops)


def walk(ir, index):
    for file, pin in (("Functions.tsv", FUNCTIONS), ("Modules.tsv", MODULES)):
        require(digest((index / file).read_bytes()) == pin, file)
    with (index / "Functions.tsv").open("rb") as f, (index / "Modules.tsv").open(encoding="utf8", newline="") as h:
        f.readline()
        for i, m in enumerate(csv.DictReader(h, delimiter="\t")):
            group, mod = m["group"], m["module"]
            require(f.tell() == int(m["index_offset"]), mod)
            src = (ir / (group+"-index") / (mod.replace(".", "/") + ".c")).read_bytes()
            require(digest(src) == m["c_sha256"], mod)
            block = f.read(int(m["index_bytes"])).splitlines()
            require(len(block) == int(m["functions"]), mod)
            for row in block:
                module, symbol, _, start, count, _ = row.split(b"\t", 5)
                unit = src[int(start):int(start)+int(count)]
                require(module == mod.encode() and len(unit) == int(count), mod)
                yield mod, group, symbol, unit
            if (i+1) % 3000 == 0:
                print("Processed", i+1, mod, flush=True)
        require(i == 12119 and not f.read(), "incomplete set")


def survey(ir, index, leaf, out):
    out.mkdir(parents=True)
    signatures = {}
    candidates = []
    frequency = Counter()
    seen = 0
    stats = Counter()
    for mod, group, symbol, unit in walk(ir, index):
        seen += 1
        frequency[symbol] += 1
        sig = signature(unit)
        if sig:
            require(sig[0] == symbol, (mod, symbol))
            signatures[symbol] = (mod, sig[1])
        plan = parse_call(unit)
        if plan:
            require(sig and plan[0].encode() == symbol and plan[1] == sig[1], (mod, symbol, plan))
            candidates.append((plan[0], (mod, group, plan, unit)))
    require(seen == 517741, seen)
    stats["examined"] = seen
    stats["pointer_abi"] = len(signatures)
    stats["ambiguous_symbols"] = sum(v > 1 for v in frequency.values())
    stats["grammar"] = len(candidates)
    keep = {}
    rejected = []
    for k,(mod,g,plan,unit) in candidates:
        name, argc, target, slots, drops = plan
        t = signatures.get(target.encode())
        if t is None or t[1] != len(slots) or frequency[name.encode()] != 1 or frequency[target.encode()] != 1:
            rejected.append([k, target, len(slots), t])
            continue
        keep[k] = (mod, g, plan, unit)
        stats[g] += 1
        stats["external_module"] += (t[0] != mod)
        stats["boxed"] += name.endswith("___boxed")
        stats["releasing"] += bool(drops)
        stats["drop"] += sum(v < 64 for v in drops)
        stats["drop_ref"] += sum(v >= 64 for v in drops)
        stats["shuffled_or_omitted"] += (slots != tuple(range(argc)))
        stats["repeated_argument"] += len(set(slots)) < len(slots)
        stats["stack_in_coff"] += any(n >= 4 for n in slots)
        stats["stack_out_coff"] += len(slots) > 4
        stats["stack_in_elf"] += any(n >= 6 for n in slots)
        stats["stack_out_elf"] += len(slots) > 6
        stats["largest_in"] = max(stats["largest_in"], argc)
        stats["largest_out"] = max(stats["largest_out"], len(slots))
        stats["most_drops"] = max(stats["most_drops"], len(drops))
        stats["longest_symbol"] = max(stats["longest_symbol"], len(k), len(target))
        stats["largest_function"] = max(stats["largest_function"], len(unit))
    stats["selected"] = len(keep)
    stats["unsupported_abi"] = len(rejected)
    stats["modules"] = len(set(v[0] for v in keep.values()))
    stats["targets"] = len(set(v[2][2] for v in keep.values()))
    with leaf.open(encoding="utf8", newline="") as f:
        leaves = {r["symbol"] for r in csv.DictReader(f, delimiter="\t")}
    require(len(leaves) == 17556 and not set(keep).intersection(leaves), "prior stage overlap")
    start = {}
    for k in keep:
        t = k
        visited = set()
        while t in keep:
            if t in visited:
                stats["cycles"] += 1
                break
            visited.add(t)
            t = keep[t][2][2]
        start[k] = (len(visited), int(t in leaves))
        stats["depth"] = max(stats["depth"], len(visited))
        stats["ends_in_leaf"] += t in leaves
        stats["single_hop_leaf"] += t in leaves and len(visited) == 1
    print("First unknown ABIs", rejected[:3], flush=True)
    print("Result", dict(stats), flush=True)
    save(out/"Unresolved.json", (json.dumps(rejected)+"\n").encode())
    save(out/"Stats.json", (json.dumps(stats, indent=2, sort_keys=True)+"\n").encode())
    entries = []
    with (out/"Calls.tsv").open("x", newline="", encoding="utf8") as f:
        rows = csv.writer(f, delimiter="\t", lineterminator="\n")
        rows.writerow("number group module name arity target slots releases depth ends_in_leaf c_sha256".split())
        for i,(k,(mod,g,plan,unit)) in enumerate(keep.items()):
            name, argc, target, slots, drops = plan
            rows.writerow([i, g, mod, name, argc, target, ",".join(map(str, slots)), ",".join(map(str, drops)), *start[k], digest(unit)])
            entries.append(frame(unit))
            if len(entries) == 512 or i+1 == len(keep):
                save(out/f"C{i//512:04d}.batch", b"".join(entries))
                entries.clear()
    print("PASS", len(keep), digest((out/"Calls.tsv").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("ir", "index", "leaf", "out"):
        p.add_argument(arg, type=Path)
    survey(**vars(p.parse_args()))
