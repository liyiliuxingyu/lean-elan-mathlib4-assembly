# SPDX-License-Identifier: Apache-2.0
"""Read exactly the solver sources for the Lean 4.39 assembly builds."""
import hashlib
import io
import re
import tarfile

REV = "c60730422e758ef1cebe7aeddf2dda31c996bf04"
CADICAL = f"cadical-{REV}.tar.gz"
CADICAL_URL = "https://codeload.github.com/arminbiere/cadical/tar.gz/" + REV
CADICAL_SHA256 = "2dccd6ecc1878348dd70194d51df6b69006bf86439b5b3c395a5c5dd8863201e"


def source_files(data):
    if hashlib.sha256(data).hexdigest() != CADICAL_SHA256:
        raise ValueError("use the pinned CaDiCaL 3.0.1 source archive")
    sources = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
        for item in t:
            if not item.isfile():
                continue
            base, _, key = item.name.partition("/")
            if base != "cadical-" + REV:
                raise ValueError("unexpected solver directory")
            if not (key.startswith("src/") or key in ("LICENSE", "VERSION", "makefile.in")):
                continue
            if key in sources or not re.fullmatch(r"(src/)?[\w-][\w.-]*", key):
                raise ValueError("invalid solver path: " + key)
            sources[key] = t.extractfile(item).read()
    if sources["VERSION"].strip() != b"3.0.1" or "src/cadical.hpp" not in sources:
        raise ValueError("wrong solver version")
    return sources


def library_units(sources):
    result = sorted(name for name in sources if name.endswith((".cpp", ".c"))
                    and name not in ("src/cadical.cpp", "src/mobical.cpp"))
    if len(result) != 92 or "src/kitten.c" not in result:
        raise ValueError("unexpected library source list")
    return result
