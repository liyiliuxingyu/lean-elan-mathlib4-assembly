# SPDX-License-Identifier: Apache-2.0
"""Extract exact assembly fixture bytes. PE/COFF pads sections to alignment."""
from pathlib import Path
import subprocess
import tempfile

from build import ROOT, coff


def fixture(directory, stem, sections, defs=()):
    lines = list(coff(ROOT / "mathlib4" / (stem + ".s")))
    for s in sections:
        lines += [f'.section .{s},"dr"', f".globl fixture_end_{s}", f"fixture_end_{s}:"]
    src = ("\n".join(lines) + "\n").encode("utf-8")
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        path = Path(temp)
        subprocess.run(["as", "--64", *(arg for d in defs for arg in ("--defsym", d)),
                        "-o", "data.o", "-"], cwd=path, input=src, check=True)
        symbols = subprocess.check_output(["nm", "data.o"], cwd=path)
        sizes = {line.split()[-1][len(b"fixture_end_"):].decode(): int(line.split()[0], 16)
                 for line in symbols.splitlines() if b" fixture_end_" in line}
        result = {}
        for s in sections:
            subprocess.run(["objcopy", "-O", "binary", "-j", "." + s, "data.o", "part"],
                           cwd=path, check=True)
            data = (path / "part").read_bytes()
            if not 0 < sizes[s] <= len(data) or any(data[sizes[s]:]):
                raise ValueError(f"invalid fixture length: {s}")
            result[s] = data[:sizes[s]]
        return result
