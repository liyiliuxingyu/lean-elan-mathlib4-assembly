#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pack a verified export, with both input stages and an offline index."""
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile

from assembly_export import (Builder, INIT, TRIPLE, arguments, canonical, digest,
                             entry, normalize, require)

FILES = {".lean": "lean", ".c": "c", ".s": "assembly", ".o": "object",
         ".disasm.txt": "disassembly"}
COLUMNS = ["module", "package", "initializer", "public_functions", "text_relocations", "direct_sha256"]
GLOBAL = re.compile(rb"^[ \t]*\.globl[ \t]+(\w+)[ \t\r]*(?:#.*)?$", re.M)
IN_CODE = re.compile(rb"^([A-Za-z_]\w*):", re.M)
IN_DUMP = re.compile(rb"^[0-9a-fA-F]+ <([A-Za-z_]\w*)>:", re.M)
SYMBOL_HEADER = b"module\tsymbol\tassembly_byte_offset\tdisassembly_byte_offset\n"
for kind in FILES.values():
    COLUMNS.extend((kind + "_bytes", kind + "_sha256"))
HERE = Path(__file__).resolve().parent
NAME = {"mathlib": "Mathlib", "sdk": "LeanSDK", "packages": "Packages"}


def readme(config, counts):
    return f"""Lean 文本、C、汇编、目标文件与反汇编

请将整个 ZIP 解压到较短的新目录，再双击 index.html。也可以按模块名直接打开子目录。
本包共 {sum(counts.values()):,} 个模块。目标平台为 {config['target']}。
工具链标识为 {config['toolchain']}。

五种文件按相同的模块路径排列
  .lean          源码
  .c             官方 Lean 生成的 C
  .s             Clang 生成的 Intel 语法汇编，可交给兼容版本的 LLVM 汇编器
  .o             由 .s 组装的可重定位目标文件
  .disasm.txt    对 .o 执行 llvm-objdump -dr 得到的指令和重定位记录

每个 .o 都与直接编译 C 的结果逐字节核对。Windows COFF 的时间戳字段规范为零。
INDEX.tsv 保存每个模块的输入及输出大小、SHA-256、初始化符号和代码段重定位数。
SYMBOLS.tsv 列出汇编中声明为全局且在目标代码清单中有同名标签的函数，以及两份文本中的字节偏移量（从零开始）。
index.html 支持按这些符号反查模块。页面预览每个模块的一个代表函数，完整代码见对应的文件。
BUILD.json 保存目标平台、编译参数、工具版本及头文件指纹。LICENSES 保留上游许可。
请用 python -B tools/verify_export.py 压缩包路径 重新检查文件清单、摘要及两条路线的记录。

这些文件用于阅读、比对和后续链接。运行需要匹配的 Lean 运行时与依赖。
编译会擦除证明。仅有初始化逻辑的模块也保留在包中。这里的模块数不代表通过检查的定理数。
生成的汇编与仓库中手写的独立汇编实现分开维护。Windows 7 的自测仅适用于独立便携包。
"""


def licenses(builder):
    items = {"lean4": builder.sdk}
    for package, root in builder.catalog.values():
        if package != "lean4":
            items[package] = root
    result = {}
    for name, folder in sorted(items.items()):
        require((folder / "LICENSE").is_file(), f"missing license for {name}")
        for f in ("LICENSE", "LICENSES", "NOTICE", "NOTICE.txt"):
            p = folder / f
            if p.is_file():
                require(p.resolve().is_relative_to(folder), f"external license for {name}")
                result[f"LICENSES/{name}/{f}"] = p.read_bytes()
    return result


def homepage(rows, build, samples):
    template = (HERE / "index.html").read_text(encoding="utf-8")
    values = [view_row(row, sample) for row, sample in zip(rows, samples)]
    data = json.dumps({"build": build, "modules": values}, ensure_ascii=True, separators=(",", ":"))
    return template.replace("/* EXPORT_DATA */null", data.replace("<", "\\u003c")).encode()


def view_row(row, sample):
    return [row["module"], row["package"], int(row["assembly_bytes"]), int(row["object_bytes"]),
            int(row["disassembly_bytes"]), int(row["text_relocations"]), row["initializer"], *sample]


def view_data(raw):
    """Read the embedded JSON without executing any script from the ZIP."""
    data = raw.partition(b"\nconst input = ")[2].partition(b";\nconst el = ")[0]
    require(data and b"<" not in data, "missing or unescaped offline index")
    return json.loads(data)


def code_index(mod, asm, listing, initializer):
    """Join public assembly labels to disassembled code, not data or externs."""
    names = set(GLOBAL.findall(asm))
    labels = {m[1]: m.start() for m in IN_CODE.finditer(asm) if m[1] in names}
    found = {m[1]: (labels[m[1]], m.start()) for m in IN_DUMP.finditer(listing) if m[1] in labels}
    require(initializer.encode() in found, f"no public initializer in {mod}")
    prefix = mod.encode() + b"\t"
    index = b"".join(prefix + name + b"\t%d\t%d\n" % (a, b) for name, (a, b) in found.items())
    return index, found


def example(files, symbols, init):
    # Prefer a short, non-boxed computation when one exists.
    choices = [s for s in symbols if not s.startswith((b"initialize_", b"meta_initialize_",
                                                        b"runtime_initialize_"))]
    key = min(choices, key=lambda s: (b"___" in s, len(s), s)) if choices else init.encode()
    a, b = symbols[key]
    def snippet(data, offset, stops):
        lines = []
        for line in data[offset:offset+2200].decode(errors="replace").splitlines():
            if line.strip().startswith(stops) or len(lines) >= 14:
                break
            lines.append(line.rstrip())
        return "\n".join(lines)
    return (snippet(files[".s"], a, (".Lfunc_end", ".size", "# -- End function", ".seh_endproc")),
            snippet(files[".disasm.txt"], b, ("Disassembly of section",)),
            key.decode(), "\n".join(s.decode() for s in symbols))


def encode_index(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def validate_files(key, files, platform, init, direct):
    header = files[".c"].split(b"\n", 2)
    require(len(header) == 3 and header[0].strip() == b"// Lean compiler output" and
            header[1].strip() == b"// Module: " + key.replace("/", ".").encode(),
            f"incorrect C module: {key}")
    require(INIT.findall(files[".c"]) == [init.encode()], f"initializer in C: {key}")
    require(b".intel_syntax" in files[".s"] and b"\n" + init.encode() + b":" in files[".s"]
            and b"<" + init.encode() + b">:" in files[".disasm.txt"], f"initializer: {key}")
    obj = files[".o"]
    require(normalize(obj, platform) == obj and digest(obj) == direct, f"different objects: {key}")
    listing = files[".disasm.txt"]
    fmt = b"coff-x86-64" if platform == "windows" else b"elf64-x86-64"
    require(b"file format " + fmt in listing[:160], f"listing format: {key}")
    return listing.count(b"IMAGE_REL_AMD64_") + listing.count(b"R_X86_64_")


def write_bundle(builder, target):
    rows, samples = [], []
    functions = io.BytesIO()
    functions.write(SYMBOL_HEADER)
    counts = Counter()
    with zipfile.ZipFile(target, "w", allowZip64=True) as z:
        for key in builder.keys:
            source, expected = builder.inputs(key)
            meta, files = builder.read_cache(key, expected)
            package, root = builder.catalog[key]
            files[".c"] = source
            files[".lean"] = (root / (key + ".lean")).read_bytes()
            require(digest(files[".lean"]) == meta["lean_sha256"], f"source changed: {key}")
            n = validate_files(key, files, builder.platform, meta["init"], meta["direct_sha256"])
            require(n == meta["relocations"], f"relocation count: {key}")
            table, symbols = code_index(meta["module"], files[".s"], files[".disasm.txt"], meta["init"])
            functions.write(table)
            row = dict(module=meta["module"], package=package, initializer=meta["init"],
                       public_functions=len(symbols), text_relocations=n, direct_sha256=meta["direct_sha256"])
            for ext, name in FILES.items():
                data = files[ext]
                row[name+"_bytes"] = len(data)
                row[name+"_sha256"] = digest(data)
                entry(z, key + ext, data)
            counts[package] += 1
            rows.append(row)
            samples.append(example(files, symbols, meta["init"]))
            if len(rows) % 500 == 0:
                print("packed", len(rows), "/", len(builder.keys), flush=True)
        index = encode_index(rows)
        build = dict(configuration=builder.config, kind=builder.kind, platform=builder.platform,
                     counts=dict(sorted(counts.items())), index_sha256=digest(index),
                     public_functions=sum(r["public_functions"] for r in rows),
                     total_bytes={name: sum(r[name+"_bytes"] for r in rows) for name in FILES.values()})
        extra = licenses(builder)
        extra["README.zh-CN.txt"] = readme(builder.config, counts).encode("utf-8-sig")
        extra["INDEX.tsv"] = index
        extra["SYMBOLS.tsv"] = functions.getvalue()
        extra["index.html"] = homepage(rows, build, samples)
        for path, data in extra.items():
            entry(z, path, data)
        build["extra"] = {path: digest(data) for path, data in extra.items()}
        entry(z, "BUILD.json", canonical(build))
    return build


def verify(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == len({p.casefold() for p in names}),
                "duplicate archive members")
        build = json.loads(z.read("BUILD.json"))
        platform = build["platform"]
        require(TRIPLE[platform] == build["configuration"]["target"], "target mismatch")
        require(build["kind"] in NAME, "unknown collection")
        extra = build["extra"]
        require({"INDEX.tsv", "SYMBOLS.tsv", "index.html", "README.zh-CN.txt", "LICENSES/lean4/LICENSE"} <= extra.keys(),
                "missing index, notes or license")
        for f, expected in extra.items():
            require(f in {"INDEX.tsv", "SYMBOLS.tsv", "index.html", "README.zh-CN.txt"} or
                    re.fullmatch(r"LICENSES/[\w-]+/(?:LICENSES?|NOTICE(?:\.txt)?)", f), f"bad member: {f}")
            require(digest(z.read(f)) == expected, f"digest mismatch: {f}")
        require(extra["INDEX.tsv"] == build["index_sha256"], "index mismatch")
        view = view_data(z.read("index.html"))
        require(view["build"] == {k: v for k, v in build.items() if k != "extra"},
                "offline index: different build")
        table = csv.DictReader(io.StringIO(z.read("INDEX.tsv").decode()), delimiter="\t")
        require(table.fieldnames == COLUMNS, "invalid header")
        expected_names = {"BUILD.json", *extra}
        packages, sizes = Counter(), Counter()
        symbols = io.BytesIO(z.read("SYMBOLS.tsv"))
        require(symbols.readline() == SYMBOL_HEADER, "symbol index header")
        count = 0
        seen = set()
        for row in table:
            key = row["module"].replace(".", "/")
            package = row["package"]
            require(re.fullmatch(r"[\w']+(?:/[\w']+)*", key) and key not in seen,
                    f"invalid or repeated module: {key}")
            require(f"LICENSES/{package}/LICENSE" in extra, f"missing license: {package}")
            seen.add(key)
            files = {}
            for ext, name in FILES.items():
                f = key + ext
                expected_names.add(f)
                data = z.read(f)
                require(len(data) == int(row[name+"_bytes"]) and digest(data) == row[name+"_sha256"],
                        f"digest mismatch: {f}")
                sizes[name] += len(data)
                files[ext] = data
            n = validate_files(key, files, platform, row["initializer"], row["direct_sha256"])
            require(n == int(row["text_relocations"]), f"relocation count: {key}")
            data, found = code_index(row["module"], files[".s"], files[".disasm.txt"], row["initializer"])
            require(symbols.read(len(data)) == data and int(row["public_functions"]) == len(found),
                    f"symbol index: {key}")
            sample = example(files, found, row["initializer"])
            require(view["modules"][len(seen) - 1] == view_row(row, sample), f"offline preview: {key}")
            count += len(found)
            packages[package] += 1
        require(not symbols.read(1) and count == build["public_functions"], "incorrect symbol totals")
        require(len(view["modules"]) == len(seen), "incorrect offline index totals")
        require(seen and dict(packages) == build["counts"] and dict(sizes) == build["total_bytes"],
                "incorrect totals")
        require(set(names) == expected_names, "archive inventory mismatch")
        print("verified", path.name, len(seen), "modules", len(names), "members", dict(sizes), flush=True)
        return build


def bundle(builder, archive):
    dest = archive.resolve()
    require(dest.suffix.lower() == ".zip" and not dest.exists(), "choose a new .zip path")
    for src in (builder.root, builder.sdk, builder.cc.parent):
        require(not dest.is_relative_to(src), "keep the ZIP outside all input trees")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix="bundle-") as tmp:
        target = Path(tmp) / dest.name
        build = write_bundle(builder, target)
        require(build == verify(target), "metadata mismatch")
        # Never publish a partial archive. Use an exclusive destination name.
        import os
        os.link(target, dest)
    return build


def main():
    ap = arguments()
    ap.description = __doc__
    ap.add_argument("--archive", type=Path, required=True, help="new ZIP file outside input directories")
    args = ap.parse_args()
    bundle(Builder(args), args.archive)


if __name__ == "__main__":
    main()
