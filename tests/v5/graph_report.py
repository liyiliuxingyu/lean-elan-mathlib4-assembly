# SPDX-License-Identifier: Apache-2.0
"""Count expression objects per root, preserving the meaning of Lean.Expr.numObjs."""
from collections import defaultdict
import hashlib

from corpus import VIEWS, row


def report(dest, batches):
    dest.mkdir(parents=True, exist_ok=True)
    digests = defaultdict(dict)
    counts = defaultdict(lambda: [0]*7)
    with (dest/"EXPRESSIONS.tsv").open("x", encoding="utf-8", newline="") as output:
        output.write(row("library", "module", "view", "name", "kind", "type_nodes", "type_sorry",
                         "proof_nodes", "proof_sorry"))
        for items, blobs in batches:
            for view in VIEWS:
                stream = iter(blobs[view].split(b"\n"))
                for lib, module, _ in items:
                    key = lib, view
                    total = counts[key]
                    sha = hashlib.sha256()
                    n = t = 0
                    for line in stream:
                        sha.update(line + b"\n")
                        if line.startswith(b"module\t"):
                            cells = list(map(int, line.split(b"\t")[1:]))
                            if len(cells) != 11 or n != cells[2] or t != cells[5]:
                                raise ValueError("declaration counts disagree")
                            break
                        kind, name, size, hole, proof, sorry = line.decode("utf-8").split("\t")
                        if not kind.startswith("stored-") or int(size) <= 0 or hole not in ("0", "1"):
                            raise ValueError("invalid type summary")
                        n += 1
                        total[1] += 1
                        total[2] += int(size)
                        total[3] += int(hole)
                        if kind == "stored-theorem":
                            if int(proof) <= 0 or sorry not in ("0", "1"):
                                raise ValueError("invalid proof summary")
                            t += 1
                            total[4] += 1
                            total[5] += int(proof)
                            total[6] += int(sorry)
                        elif (proof, sorry) != ("-", "-"):
                            raise ValueError("unexpected proof column")
                        output.write(row(lib, module, view, name, kind[7:], size, hole, proof, sorry))
                    else:
                        raise ValueError("truncated module")
                    total[0] += 1
                    if module in digests[key]:
                        raise ValueError("duplicate module")
                    digests[key][module] = sha.digest()
                if list(stream) != [b""]:
                    raise ValueError("trailing module data")
    with (dest/"EXPR_RESULTS.tsv").open("x", encoding="utf-8", newline="") as table:
        table.write(row("library", "view", "modules", "types", "type_nodes", "types_with_sorry",
                        "proofs", "proof_nodes", "proofs_with_sorry", "sha256"))
        for key in sorted(counts):
            h = hashlib.sha256()
            for mod, value in sorted(digests[key].items()):
                h.update(mod.encode("utf-8")+b"\0"+value)
            table.write(row(*key, *counts[key], h.hexdigest()))
    for view in VIEWS:
        values = [v for k, v in counts.items() if k[1] == view]
        print(view, "modules, types, nodes, sorryAx, proofs, nodes, sorryAx:",
              *map(sum, zip(*values)), flush=True)
