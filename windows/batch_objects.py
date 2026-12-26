#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Optional batched Clang backend for pinned, trusted Windows-hosted rebuilds.

Each generated module occupies its own directory with the basename input.c.
The driver supplies frontend options. Every unit still takes a separate
C-to-object path and a C-to-assembly-to-object path, compared byte for byte.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

from rebuild_sdk import wait_memory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from assembly_export import EXTENSIONS, TRIPLE, canonical, digest, entry, normalize, require
from assembly_only import ordered
from preassemble import LLVM


def frontend_options(diagnostic, cc, mode, output, platform):
    lines = [line.strip() for line in diagnostic.decode().splitlines() if '"-cc1"' in line]
    require(len(lines) == 1, "expected a single Clang frontend")
    decoder, argv, line = json.JSONDecoder(), [], lines[0]
    while line:
        word, n = decoder.raw_decode(line)
        require(isinstance(word, str) and word and "\0" not in word, "bad driver argument")
        argv.append(word)
        line = line[n:].lstrip()
    require(Path(argv[0]).samefile(cc) and argv[1:4] == ["-cc1", "-triple", TRIPLE[platform]]
            and argv.count("-o") == 1 and argv[-1] == "input.c" and mode in argv,
            "unexpected driver recipe")
    pos = argv.index("-o")
    require(argv[pos+1] == output and argv[-3:-1] == ["-x", "c"], "unexpected driver paths")
    return argv[1:pos] + argv[pos+2:-1]


def setup(root, builder):
    if "target.h" in builder.flags:
        (root / "target.h").write_bytes((
            '#include <lean/version.h>\n#undef LEAN_PLATFORM_TARGET\n'
            f'#define LEAN_PLATFORM_TARGET "{builder.triple}"\n').encode())


def recipes(builder):
    result = {}
    with tempfile.TemporaryDirectory(dir=builder.out) as td:
        root = Path(td)
        setup(root, builder)
        (root / "input.c").write_bytes(b"")
        for ext, mode, args in (("s", "-S", ["-S", "-masm=intel"]), ("o", "-emit-obj", ["-c"])):
            output = "code." + ext
            wait_memory(builder.reserve_mib)
            reply = subprocess.run([builder.cc, "-###", "--target=" + builder.triple, *builder.flags,
                                    "-I", builder.sdk / "include",
                                    "-ffile-prefix-map=" + str(builder.sdk) + "=LeanSDK", *args,
                                    "input.c", "-o", output], cwd=root, env=builder.env, **builder.options)
            require(reply.returncode == 0 and not reply.stdout, "failed to obtain frontend options")
            result[ext] = frontend_options(reply.stderr, builder.cc, mode, output, builder.platform)
    return result


def listings(text, paths, platform):
    """Only the filename in the objdump banner changes when a directory is supplied."""
    fmt = {"windows": b"coff-x86-64", "linux": b"elf64-x86-64"}[platform]
    suffix = b":\tfile format " + fmt + b"\n"
    headers = [b"\n" + path.encode("ascii") + suffix for path in paths]
    require(headers and text.startswith(headers[0]), "unexpected first object banner")
    pos = 0
    for i, header in enumerate(headers):
        require(text.startswith(header, pos), "unexpected object order")
        data = pos + len(header)
        end = text.find(headers[i+1], data) if i+1 < len(headers) else len(text)
        require(end >= data, "missing disassembly")
        yield b"\ncode.o"+suffix+text[data:end]
        pos = end


def groups(builder, size):
    # Bound the number of LLVM modules and Clang's combined allocation.
    batch, used = [], 0
    for key in builder.keys:
        if builder.lookup(key).exists():
            continue
        count = builder.c_file(key).stat().st_size
        if batch and (len(batch) >= size or used + count > 8 * 1024 * 1024):
            yield batch
            batch, used = [], 0
        batch.append(key)
        used += count
    if batch:
        yield batch


def install(builder, key, meta, files, folder):
    item = builder.lookup(key)
    item.parent.mkdir(exist_ok=True)
    temp = folder / "result.zip"
    with zipfile.ZipFile(temp, "x") as z:
        entry(z, "info.json", canonical(meta))
        for ext in EXTENSIONS:
            entry(z, "code" + ext, files[ext])
    if not item.exists():
        try:
            temp.rename(item)
        except FileExistsError:
            pass
    builder.read_cache(key, meta)


def batch(builder, refs, emit, plans, keys, check):
    with tempfile.TemporaryDirectory(dir=builder.out, prefix="cc-") as td:
        root = Path(td)
        setup(root, builder)
        inputs, records, names = [], [], []
        for i, key in enumerate(keys):
            path = root / f"u{i:03}"
            path.mkdir()
            data, meta = builder.inputs(key)
            (path / "input.c").write_bytes(data)
            inputs.append(path.name + "/input.c")
            names.append(path.name + "/code.o")
            records.append((key, path, meta))
        for ext in ("s", "o"):
            builder.run(root, builder.cc, *plans[ext], *inputs)
        for key, path, meta in records:
            wait_memory(builder.reserve_mib)
            source = (path / "input.s").read_bytes()
            direct = normalize((path / "input.o").read_bytes(), builder.platform)
            obj = emit(source)
            require(direct == obj and b"\n"+meta["init"].encode()+b":" in source,
                    "different object or missing initializer: " + key)
            (path / "code.o").write_bytes(obj)
        output = builder.run(root, builder.objdump, "-dr", "--x86-asm-syntax=intel", *names)
        for (key, path, meta), dis in zip(records, listings(output, names, builder.platform), strict=True):
            files = {".s": (path / "input.s").read_bytes(), ".o": (path / "code.o").read_bytes(),
                     ".disasm.txt": dis}
            require(b"<"+meta["init"].encode()+b">:" in dis, "no initializer in disassembly")
            meta["files"] = {k: [len(v), digest(v)] for k, v in files.items()}
            meta["direct_sha256"] = digest(files[".o"])
            require(not any(str(builder.sdk).encode() in data or builder.sdk.as_posix().encode() in data
                            for data in files.values()), "embedded absolute toolchain path")
            meta["relocations"] = dis.count(b"IMAGE_REL_AMD64_") + dis.count(b"R_X86_64_")
            check(meta, refs[meta["module"]])
            install(builder, key, meta, files, path)
    return len(keys)


def build(builder, refs, llvm, jobs, size):
    from rebuild_objects import check_product
    require(os.name == "nt" and builder.platform in TRIPLE and builder.triple == TRIPLE[builder.platform]
            and 1 <= size <= 64 and 1 <= jobs <= 16, "invalid batch target, size or job count")
    library = llvm.resolve(strict=True)
    require(library.parent == builder.cc.parent and library.name.lower() == "libllvm-23.dll",
            "use the LLVM 23 DLL from the same Clang installation")
    queue = list(groups(builder, size))
    new = sum(map(len, queue))
    print("Batches", len(queue), "new", new, "cached", len(builder.keys)-new, flush=True)
    if not queue:
        return
    plans = recipes(builder)
    wait_memory(builder.reserve_mib)
    api = LLVM(library, builder.platform)
    try:
        require("clang version "+api.version+" " in builder.config["clang"], "different LLVM version")

        def work(keys):
            return batch(builder, refs, api.assemble, plans, keys, check_product)

        start = time.monotonic()
        done = 0
        for n in ordered(queue, jobs, work):
            done += n
            print("Batch verified", done, "/", new, "elapsed", round(time.monotonic()-start, 1), flush=True)
    finally:
        api.close()
