# SPDX-License-Identifier: Apache-2.0
"""Independent fixture audit. Read only pinned Lean 4.19.0 modules.

Record immediate syntactic references in theorem types and bodies, including
the structure name of Expr.proj. This neither expands dependencies nor calls
the assembly checker. Keep names as typed component tuples to avoid confusing
numeric name parts with strings, or dots within strings with separators.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import struct
import sys


def classify(path):
    data = path.read_bytes()

    def word(at):
        return struct.unpack_from("<Q", data, at)[0]

    base = word(80)

    def ptr(at):
        pos = word(at) - base
        assert 96 <= pos < len(data) and pos % 8 == 0
        return pos

    @lru_cache(None)
    def name(node):
        if data[node + 7] == 1:
            start = ptr(node + 16) + 32
            part = data[start:data.index(0, start)].decode()
        else:
            assert data[node + 7] == 2 and word(node + 16) & 1
            part = word(node + 16) >> 1
        prefix = () if word(node + 8) == 1 else name(ptr(node + 8))
        return prefix + (part,)

    def references(root):
        seen = set()
        result = set()
        stack = [root]
        while stack:
            at = stack.pop()
            if at in seen:
                continue
            seen.add(at)
            tag = data[at + 7]
            if tag == 4:                    # const
                result.add(name(ptr(at + 8)))
            elif tag == 5:                  # app
                stack.extend((ptr(at + 8), ptr(at + 16)))
            elif tag in (6, 7):             # lam / forallE
                stack.extend((ptr(at + 16), ptr(at + 24)))
            elif tag == 8:                  # letE
                stack.extend((ptr(at + 16), ptr(at + 24), ptr(at + 32)))
            elif tag == 10:                 # mdata
                stack.append(ptr(at + 16))
            elif tag == 11:                 # proj
                result.add(name(ptr(at + 8)))
                stack.append(ptr(at + 24))
            else:
                assert tag in (0, 3, 9), (path, at, tag)
        return result

    module = ptr(88)
    names, constants = ptr(module + 16), ptr(module + 24)
    n = word(names + 8)
    assert n == word(constants + 8)
    local = {}
    theorems = []
    for i in range(n):
        key = name(ptr(names + 24 + 8*i))
        info = ptr(constants + 24 + 8*i)
        assert key not in local
        local[key] = data[info + 7]
        if local[key] == 2:
            theorems.append((key, ptr(info + 8)))
    for key, theorem in theorems:
        ty = references(ptr(ptr(theorem + 8) + 24))
        proof = references(ptr(theorem + 16))
        refs = ty | proof
        external = refs - local.keys()
        other = {k: local[k] for k in refs if k in local and local[k] != 2}
        yield key, ty, proof, external, other
    name.cache_clear()


def audit(mode, directory):
    count = Counter()
    names = Counter()
    independent = []
    local_only = []
    files = sorted(directory.rglob("*.olean"))
    for path in files:
        for key, ty, proof, external, other in classify(path):
            count["all"] += 1
            count["type"] += bool(ty)
            count["proof"] += bool(proof)
            count["external"] += bool(external)
            count["local_other"] += bool(other)
            names.update(external)
            if not external and (ty or proof):
                local_only.append((key, other))
            if not (ty or proof):
                independent.append(key)
    actual = (len(files), count["all"], count["type"], count["proof"],
              count["external"], count["local_other"])
    if mode == "mathlib":
        assert actual == (6, 817, 812, 815, 813, 397), actual
        assert sorted(independent) == [("BAll", "imp_left"), ("BAll", "imp_right")]
        assert sorted(local_only) == [(("Fact", k), {("Fact",): 5})
                                      for k in ("elim", "out")], local_only
        assert names[("Eq",)] == 549
    elif mode == "toolchain":
        assert actual == (1471, 48940, 48936, 48938, 48756, 15961), actual
        assert sorted(independent) == [("forall_imp",), ("imp_intro",)]
        assert all(other for _, other in local_only)
        assert names[("Eq",)] == 44227
    else:
        raise ValueError(mode)
    print(f"{mode}: {actual[0]} modules, {count['all']} theorems, "
          f"{count['external']} with external references, "
          f"{len(local_only)} with only local references, "
          f"{len(independent)} without references, {names[('Eq',)]} referencing external Eq")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions for the dependency audit")
    audit(sys.argv[1], Path(sys.argv[2]))
