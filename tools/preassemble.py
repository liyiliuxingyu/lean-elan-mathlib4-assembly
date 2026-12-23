#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Optional in-process LLVM 23 assembler for the trusted module source archives."""
import argparse
import ctypes as c
import os
from pathlib import Path
import threading
import zipfile

from assembly_only import (cache_object, cached_object, catalog, checked_source, hash_path,
                           ordered, wait_memory)
from assembly_export import digest, normalize, require, TRIPLE

COFF_MARKER = (b"\t.def\t@feat.00;\n\t.scl\t3;\n\t.type\t0;\n\t.endef\n"
               b"\t.globl\t@feat.00\n@feat.00 = 0\n")
SOURCE_NAME = b'\t.file\t"input.c"\n'


def inline_source(code, platform):
    """The module emitter already writes the source filename and COFF feature marker."""
    text = code.replace(b"\r\n", b"\n")
    if platform == "windows":
        require(text.startswith(COFF_MARKER), "unknown COFF feature marker")
        text = text[len(COFF_MARKER):]
    require(platform in TRIPLE and text.startswith(b"\t.intel_syntax noprefix\n"+SOURCE_NAME)
            and text.count(SOURCE_NAME) == 1 and b"@feat.00" not in text, "unknown assembly preamble")
    return text.replace(SOURCE_NAME, b"", 1)


class LLVM:
    """Use only the public C interface. No host code is executed from input modules."""
    def __init__(self, path, platform):
        if os.name == "nt":
            self.search = os.add_dll_directory(str(path.parent))
        self.lib = c.CDLL(str(path))
        self.platform = platform
        self.triple = TRIPLE[platform].encode("ascii")
        p, b, n, i = c.c_void_p, c.c_char_p, c.c_size_t, c.c_int
        pb, pp, pu = c.POINTER(b), c.POINTER(p), c.POINTER(c.c_uint)

        def fn(name, ret, *types):
            f = getattr(self.lib, "LLVM"+name)
            f.argtypes, f.restype = types, ret
            return f

        version = [c.c_uint() for _ in range(3)]
        fn("GetVersion", None, pu, pu, pu)(*(c.byref(v) for v in version))
        self.version = ".".join(str(x.value) for x in version)
        require(version[0].value == 23, "this path is tested with LLVM 23")
        for name in ("TargetInfo", "Target", "TargetMC", "AsmParser", "AsmPrinter"):
            fn("InitializeX86"+name, None)()
        self.target = p()
        error = b()
        if fn("GetTargetFromTriple", i, b, pp, pb)(self.triple, c.byref(self.target), c.byref(error)):
            raise ValueError(error.value)
        self.machine = fn("CreateTargetMachine", p, p, b, b, b, i, i, i)
        self.context = fn("ContextCreate", p)
        self.module = fn("ModuleCreateWithNameInContext", p, b, p)
        self.layout = fn("CreateTargetDataLayout", p, p)
        self.set_layout = fn("SetModuleDataLayout", None, p, p)
        self.set_target = fn("SetTarget", None, p, b)
        self.set_file = fn("SetSourceFileName", None, p, b, n)
        self.add_asm = fn("SetModuleInlineAsm2", None, p, b, n)
        self.emit = fn("TargetMachineEmitToMemoryBuffer", i, p, p, i, pb, pp)
        self.start = fn("GetBufferStart", p, p)
        self.size = fn("GetBufferSize", n, p)
        self.free_buffer = fn("DisposeMemoryBuffer", None, p)
        self.free_module = fn("DisposeModule", None, p)
        self.free_message = fn("DisposeMessage", None, b)
        self.free_data = fn("DisposeTargetData", None, p)
        self.free_machine = fn("DisposeTargetMachine", None, p)
        self.free_context = fn("ContextDispose", None, p)
        self.local = threading.local()
        self.resources = []
        self.lock = threading.Lock()

    def workspace(self):
        if not hasattr(self.local, "objects"):
            with self.lock:
                ctx = self.context()
                # Codegen level none, default relocation and code models.
                tm = self.machine(self.target, self.triple, b"x86-64", b"+fast-15bytenop", 0, 0, 0)
                require(tm and ctx, "failed to create LLVM context or machine")
                self.local.objects = ctx, tm, self.layout(tm)
                self.resources.append(self.local.objects)
        return self.local.objects

    def assemble(self, code):
        text = inline_source(code, self.platform)
        ctx, machine, layout = self.workspace()
        module = self.module(b"", ctx)
        result, error = c.c_void_p(), c.c_char_p()
        try:
            self.set_target(module, self.triple)
            self.set_layout(module, layout)
            self.set_file(module, b"input.c", 7)
            self.add_asm(module, text, len(text))
            # LLVMObjectFile = 1
            if self.emit(machine, module, 1, c.byref(error), c.byref(result)):
                raise RuntimeError(error.value)
            return normalize(c.string_at(self.start(result), self.size(result)), self.platform)
        finally:
            if result:
                self.free_buffer(result)
            if error:
                self.free_message(error)
            self.free_module(module)

    def close(self):
        for ctx, machine, data in self.resources:
            self.free_data(data)
            self.free_machine(machine)
            self.free_context(ctx)
        self.resources.clear()
        if os.name == "nt":
            self.search.close()


def build(args):
    require(1 <= args.jobs <= 16 and 0 <= args.reserve_mib <= 1048576, "invalid resource limits")
    path, lib = (p.resolve(strict=True) for p in (args.archive, args.llvm))
    cache = args.cache.resolve()
    require(not cache.is_relative_to(lib.parent.parent) and not path.is_relative_to(cache),
            "keep the cache separate from the assembly archive and LLVM")
    require(hash_path(path) == args.sha256, "unexpected assembly archive digest")
    with zipfile.ZipFile(path) as z:
        meta, rows, spec = catalog(z)
        cache.mkdir(parents=True, exist_ok=True)
        wait_memory(args.reserve_mib)
        api = LLVM(lib, meta["platform"])
        print("LLVM", api.version, meta["target"], len(rows), "modules", flush=True)

        def unit(row):
            h = row[5]
            folder = cache / h[:2]
            require(folder.resolve().is_relative_to(cache), "external cache")
            folder.mkdir(exist_ok=True)
            item = folder / (h+".o")
            code = checked_source(z, spec, row)
            if cached_object(item, h, row[0]) is not None:
                return True
            wait_memory(args.reserve_mib)
            data = api.assemble(code)
            require(digest(data) == h, "object comparison failed: " + row[0])
            cache_object(item, data, h, row[0])
            return False

        cached = 0
        try:
            for i, hit in enumerate(ordered(rows, args.jobs, unit), 1):
                cached += int(hit)
                if i == 1 or i % 250 == 0:
                    print(meta["platform"], i, "verified,", cached, "already present", flush=True)
        finally:
            api.close()
        print("Verified", len(rows), "objects,", len(rows)-cached, "assembled with LLVM", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--sha256", required=True, help="expected digest from a trusted build")
    parser.add_argument("--llvm", type=Path, required=True, help="trusted LLVM 23 shared library")
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--reserve-mib", type=int, default=4096)
    build(parser.parse_args())
