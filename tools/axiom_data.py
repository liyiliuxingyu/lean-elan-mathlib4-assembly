#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Publish an offline, read-only theorem index with shared shortest-path suffixes."""
import argparse
from collections import Counter
import json
from pathlib import Path
from axiom_routes import Graph
from check_axioms import GROUPS, sha, require

CHUNK = 4096
STATES = ("unsupported", "checked", "conditional-propext")
PICKS = (("Mathlib", 213440), ("Mathlib", 965), ("Mathlib", 7), ("Mathlib", 1438),
         ("Mathlib", 365283), ("Mathlib", 136797))
MAIN = ("Classical.choice", "Quot.sound", "propext")


def js(data):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def emit(dest, name, body):
    with (dest/name).open("x", encoding="utf-8", newline="\n") as f:
        f.write(body+";\n")


def build(inventory, graphs, routes, dest):
    info = json.loads((inventory/"Inventory.json").read_bytes())
    files = json.loads((routes/"Routes.json").read_bytes())
    index = inventory/"Theorems.tsv"
    require(info["sha256"] == sha(index.read_bytes()), "table hash")
    libs = list(sorted(info["by_library"]))
    axes = list(MAIN)+sorted(set(info["axiom_usage"])-set(MAIN))
    variations = {}
    for m, nm, k, i, ax, alt, j, other in info["cross_graph_changes"]:
        variations.setdefault((k, i), []).append([alt, j, other, m, nm, ax])
    groups = {k: [] for k in GROUPS}
    by_module, modules, rows, variants, selected = {}, [], [], {}, {}
    largest, most = 0, 0
    first_cond = None
    with index.open(encoding="utf-8", newline="") as f:
        next(f)
        for line in f:
            lib, mod, name, key, i, labels, verdict = line[:-1].split("\t")
            ident, row = len(rows), int(i)
            if mod not in by_module:
                by_module[mod] = len(modules)
                modules.append([mod, GROUPS.index(key), libs.index(lib)])
            slot = by_module[mod]
            require(modules[slot] == [mod, GROUPS.index(key), libs.index(lib)], mod)
            target = []
            rows.append([slot, name, STATES.index(verdict), row, target])
            groups[key].append((row, mod, name, labels, target))
            if (key, row) in PICKS:
                selected[(key, row)] = ident
            if first_cond is None and verdict == "conditional-propext" and lib == "Mathlib":
                first_cond = ident
            if labels and (n := labels.count(",")+1) > largest:
                largest, most = n, ident
            for other, j, deps, m, nm, old in variations.pop((key, row), []):
                require((m, nm, old) == (mod, name, labels), name)
                rest = []
                variants.setdefault(ident, []).append([GROUPS.index(other), j, rest])
                groups[other].append((j, m, nm, deps, rest))
    require(not variations and len(variants) == 155 and len(rows) == 585804, len(rows))
    require(first_cond is not None and len(selected) == len(PICKS), "examples")
    paths, primary = [], Counter()
    for key, records in groups.items():
        data = (graphs/(key+".bin")).read_bytes()
        expected = info["source_graphs"][key]
        require(sha(data) == expected["graph"], key)
        g = Graph(data)
        tasks = {}
        for i, mod, nm, used, target in records:
            vertex = g.n+i
            require(g.names[vertex] == mod and g.names[g.nodes[4*vertex+3]] == nm, (key, i))
            if used:
                for ax in used.split(","):
                    tasks.setdefault(ax, []).append((vertex, target))
        for ax in axes:
            if ax not in tasks:
                continue
            axis = axes.index(ax)
            fn, pin = files[key][ax]
            require(Path(fn).name == fn and fn.endswith(".u32"), fn)
            raw = (routes/fn).read_bytes()
            require(sha(raw) == pin and len(raw) == 4*g.total, (key, ax))
            hops = memoryview(raw).cast("I")
            seen = {}
            root = g.axes[ax]
            for start, target in tasks[ax]:
                chain = []
                j = hops[start]
                while j not in seen:
                    require(j < g.n and len(chain) < 1024, (start, key, ax))
                    chain.append(j)
                    if j == root:
                        break
                    j = hops[j]
                for v in reversed(chain):
                    tail = -1 if v == root else seen[hops[v]]
                    seen[v] = len(paths)
                    paths.append([g.names[v], chr(g.nodes[4*v+3]), v, tail, axis])
                target.append(seen[hops[start]])
        print(key, len(records), "records and variants,", len(paths), "path nodes so far", flush=True)

    dest.mkdir()
    for _, _, _, _, p in rows:
        primary.update(axes[paths[i][4]] for i in p)
    require(primary == info["axiom_usage"], "index contains a missing or duplicate path")
    examples = [selected[x] for x in PICKS]+[first_cond, most]
    meta = dict(total=len(rows), chunk=CHUNK, labels=axes, groups=GROUPS, libs=libs, modules=modules,
                examples=examples, variants=variants, states=STATES, inputs=info["modules"],
                counts=info["statuses"], primary=sum(primary.values()), different=len(variants),
                shared=sum(info["shared_rows"].values()), changes=len(info["cross_graph_changes"]),
                usage=info["axiom_usage"], lengths={k: v["constants"] for k, v in info["source_graphs"].items()})
    emit(dest, "Meta.js", "window.meta="+js(meta))
    emit(dest, "Paths.js", "window.steps="+js(paths))
    for i in range(0, len(rows), CHUNK):
        part = i//CHUNK
        emit(dest, f"Part{part}.js", f"window.receive({part},"+js(rows[i:i+CHUNK])+")")
    print("Verified", len(rows), "theorems,", sum(primary.values()), "paths,", len(paths),
          "shared suffix nodes,", len(variants), "variable contexts")
    print("Examples", [(i, rows[i][1], len(rows[i][4])) for i in examples])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("inventory", "graphs", "routes", "out"):
        parser.add_argument("--"+k, type=Path, required=True)
    a = parser.parse_args()
    build(a.inventory, a.graphs, a.routes, a.out)
