#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Join the six import graphs by (module, theorem) using the replay inventory."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from check_axioms import require, compare, execute, split, sha, GROUPS

INVENTORY = "362f7a08df352add58d8076676da63e299b376f3598b8f9500dd43158bbd1117"
CHECKER = "2d95ba39e465c4f5cb3816204fcaef1e1ad8e2a25ca63db8be10a7f4ba89810e"


def summary(out, coverage, checked, load):
    require(sha(coverage.read_bytes()) == INVENTORY and sha(checked.read_bytes()) == CHECKER,
            "use the pinned full 4.39 inventory and stage 138 direct report")
    out.mkdir()
    modules = {}
    with coverage.open("rb") as f:
        next(f)
        for line in f:
            lib, mod, first, _, _, _, rows, _ = split(line)
            require(mod not in modules and first.decode() in GROUPS, mod)
            modules[mod] = lib, first, int(rows)
    require(len(modules) == 12120, "incomplete modules")
    native = {}
    copies = Counter()
    differences = []

    def collect(key, index, mod, name, text, labels):
        lib, first, _ = modules[mod]
        pair = mod, name
        if key.encode() == first:
            require(pair not in native, ("duplicate within module", pair))
            native[pair] = first, index, labels
        else:
            owner, j, prev = native[pair]
            if prev != labels:
                differences.append([mod.decode(), name.decode(), owner.decode(), int(j),
                                    prev.decode(), key, int(index), labels.decode()])
            copies[key] += 1

    reports = {}
    for key in GROUPS:
        reports[key] = compare(key, *load(key), collect)
    count = sum(len(r["per_record_changes"]) for r in reports.values())
    states, histogram, libraries = Counter(), Counter(), defaultdict(Counter)
    by_module = Counter()
    axiom_usage = Counter()
    seen = set()
    per_state = defaultdict(Counter)
    with (out/"Theorems.tsv").open("xb") as log, checked.open("rb") as f:
        log.write(b"library\tmodule\ttheorem\tgroup\tid\taxioms\tproof_status\n")
        for line in f:
            row = split(line)
            if row[0] == b"unit":
                mod = row[2][:-6].replace(b"/", b".")
                require(int(row[1]) == len(seen) and mod not in seen, row)
                lib, source, expected = modules[mod]
                seen.add(mod)
            elif row[0] == b"module":
                require(by_module[mod] == expected == int(row[1]), (mod, expected, by_module[mod]))
            else:
                state, name = row[:2]
                first, index, labels = native.pop((mod, name))
                require(first == source, mod)
                if state == b"checked":
                    require(labels == b"", name)
                elif state == b"conditional-propext":
                    require(labels == b"propext", name)
                else:
                    require(state == b"unsupported", row)
                log.write(b"\t".join((lib, mod, name, source, index, labels, state))+b"\n")
                by_module[mod] += 1
                label = labels.decode()
                states[state.decode()] += 1
                histogram[label] += 1
                libraries[lib.decode()][label] += 1
                per_state[state.decode()][label] += 1
                if label:
                    axiom_usage.update(label.split(","))
    require(not native and modules.keys() == seen, ("missing", len(native)))
    require(states == {"checked": 15077, "conditional-propext": 12591, "unsupported": 558136}, states)
    result = dict(source_graphs=reports, statements=sum(histogram.values()), modules=len(seen),
                  distinct_used_axioms=len(axiom_usage), axiom_usage=axiom_usage, by_library=libraries,
                  by_state=per_state, dependencies=histogram, statuses=states, shared_rows=copies,
                  cross_graph_changes=differences, body_specific_changes=count,
                  constants_compared=sum(x["constants"] for x in reports.values()),
                  statements_compared=sum(x["statements"] for x in reports.values()),
                  sha256=sha((out/"Theorems.tsv").read_bytes()))
    with (out/"Inventory.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Compared", result["constants_compared"], "constants and", result["statements_compared"],
          "statements across six graphs")
    print("Joined", result["statements"], "theorems. Overlaps", sum(copies.values()),
          "changed", len(differences), "names differing from bodies", count, "sha256", result["sha256"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--graphs", type=Path, required=True)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--checked", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True, nargs=6, metavar=GROUPS)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()

    def reader(key):
        graph = a.graphs/(key+".bin")
        masks, table = execute(a.exe.resolve(strict=True), graph, a.out, key)
        return a.reference[GROUPS.index(key)], graph, masks, table

    summary(a.out, a.coverage, a.checked, reader)
