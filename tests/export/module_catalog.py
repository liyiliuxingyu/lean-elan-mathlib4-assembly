#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Produce an offline index, native objects, editable assembly and annotated listings.

Inputs are trusted LeanAsm module exports. Run this in the source checkout.
A module directory inside a larger ZIP may be selected with --prefix.
The output archive contains ordinary files only. No module is loaded or executed.
"""
from collections import Counter
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile


HERE = Path(__file__).resolve().parent
TARGETS = {"x86_64-w64-windows-gnu": ("Windows", "COFF"),
           "x86_64-unknown-linux-gnu": ("Linux", "ELF")}
COLUMNS = ("module\tkind\tpackage\tsource_bytes\tobject_bytes\tlisting_bytes\t"
           "source_sha256\tobject_sha256\tlisting_sha256\tinstructions\trelocations")
KEYS = ("sources", "objects", "listings", "instructions", "relocations")


def need(ok, *info):
    if not ok:
        raise ValueError(info)


def digest(blob):
    return sha256(blob).hexdigest()


def safe_path(key):
    need(re.fullmatch(r"[a-zA-Z0-9._/-]+", key) and
         all(part not in ("", ".", "..") and not part.endswith(".") for part in key.split("/")), key)
    return key


def relative(stem):
    if re.fullmatch("m[0-9]{6}", stem):
        return "modules/" + stem[:-2] + "/" + stem
    need(stem in ("LakeMain", "LeanChecker", "LeanExport", "LeanIR", "Leanc"), stem)
    return "programs/" + stem


def catalog_line(values):
    return "\t".join(map(str, values))


def render(template, system, fmt, numbers, table):
    summary = (f"{len(table):,} 个模块　·　{numbers['instructions']:,} 条指令　·　"
               f"{numbers['relocations']:,} 条重定位记录")
    page = template.replace("@@SYSTEM@@", system).replace("@@FORMAT@@", fmt).replace("@@SUMMARY@@", summary)
    data = json.dumps(table, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    need(page.count("@@TABLE@@") == 1, "HTML placeholder")
    return page.replace("@@TABLE@@", data).encode("utf-8")


def guide(system, fmt, stats, example):
    obj = example + ".o"
    src = example + ".s"
    if fmt == "COFF":
        lines = [f'lean-object.exe "{obj}" Copy.s',
                 f'lean-assemble.exe --check Copy.s "{obj}"',
                 f'lean-object.exe --listing "{obj}" Copy.txt',
                 'lean-assemble.exe Copy.s Changed.o']
    else:
        lines = [f'lean-elf.exe --recover "{obj}" Copy.s',
                 f'lean-elf.exe --check Copy.s "{obj}"',
                 f'lean-elf.exe --listing "{obj}" Copy.txt',
                 'lean-elf.exe Copy.s Changed.o', '',
                 'Linux 终端也可以使用下列命令。', '',
                 f'lean-object "{obj}" Linux.s',
                 f'lean-assemble --check Linux.s "{obj}"',
                 f'lean-object --listing "{obj}" Linux.txt',
                 'lean-assemble Linux.s Linux.o']
    lines = ["LeanAsm  /  %s x86-64  /  %s" % (system, fmt), "",
             "先解压整个文件夹，再打开 index.html。搜索名字或编号，例如 Mathlib.Data.UInt。",
             "不运行网页脚本也能在 INDEX.tsv 搜索同一模块。每行最后一列是文件路径前缀。",
             "三个文件使用同一个名字，.s 用于编辑和重组，.o 是目标文件，.txt 用于逐行查看。",
             "目标文件通常还需链接依赖才能运行。清单中的偏移和机器码使用十六进制。",
             "这些汇编来自 Lean 的原生编译流程。证明项通常会被擦除，核验定理仍需 Lean 文件。",
             "请只处理已知来源的文件，并保留 LICENSES 中的许可文件。", "",
             "本包保留模块原始编号以及 5 个独立程序名。ASSEMBLY.json 保存导出前的源码路径。",
             "MODULES.tsv 包含依赖关系和原始目标文件的 SHA-256。SHA256SUMS.txt 覆盖其余文件。",
             f"共 {stats['instructions']:,} 条指令和 {stats['relocations']:,} 条重定位记录。", "",
             f"下面用 {src} 对应的目标文件演示。请将配套命令加入当前终端的搜索路径。",
             "在解压目录下逐行运行，先做一致性检查，再修改新建的 .s 副本并执行最后一条命令。",
             "需要再次运行时，请换用新的输出文件名。", ""] + lines
    return ("\r\n".join(lines) + "\r\n").encode("utf-8-sig")


class Stream:
    """Let ZipFile write once, with no backward seeks between entries."""
    def __init__(self, output):
        self.output = output

    def write(self, data):
        return self.output.write(data)

    def flush(self):
        self.output.flush()


class Contents:
    def __init__(self, read):
        self.read = read
        self.table = read("MODULES.tsv")
        self.descriptor = read("ASSEMBLY.json")
        self.native = read("NATIVE.json")
        self.meta = json.loads(self.descriptor)
        spec = json.loads(self.native)
        self.target = spec["target"]
        self.system, self.fmt = TARGETS[self.target]
        need(digest(self.native) == self.meta["native"], "native digest")
        need(digest(self.table) == spec["modules_sha256"], "module table")
        lines = self.table.decode().splitlines()
        need(lines[0] == "module\tkind\tpackage\tmember\tinitializer\tobject_sha256\timports", lines[0])
        self.rows = [line.split("\t") for line in lines[1:]]
        size = len(self.rows)
        need(size == len({row[0] for row in self.rows}) == len(self.meta["sources"])
             == self.meta["recovery"]["objects"] == spec["members"] + 5, "module count")
        seen = set()
        for row in self.rows:
            need(len(row) == 7 and row[1] in ("mathlib", "packages", "sdk"), row[:4])
            key = row[3]
            need(key.endswith(".o") and key not in seen, "duplicate", key)
            seen.add(key)
            stem = key.rsplit("/", 1)[-1][:-2]
            full = relative(stem) + ".o"
            if key.startswith("programs/"):
                need(key == full and stem == row[0] and spec["programs"][key] == row[5], key)
            else:
                need(key == stem + ".o" and stem.startswith("m") and int(stem[1:]) < spec["members"], key)
            need(re.fullmatch(r"[0-9a-f]{64}", row[5]), key)
        need(len(seen) == size and len(spec["programs"]) == 5, "program count")

    def inputs(self):
        for row in self.rows:
            module, kind, package, member, _, expected, _ = row
            name = "src/" + module.replace(".", "/") + ".s"
            source = self.read(name)
            h = digest(source)
            need(h == self.meta["sources"][name], "source digest", module)
            yield module, kind, package, member.rsplit("/", 1)[-1][:-2], source, h, expected

    def metadata(self):
        yield "NATIVE.json", self.native
        yield "ASSEMBLY.json", self.descriptor
        yield "MODULES.tsv", self.table
        for path, expected in sorted(self.meta["licenses"].items()):
            need(safe_path(path).startswith("LICENSES/"), path)
            file = self.read(path)
            need(digest(file) == expected, path)
            yield path, file


def build(contents, run, inspector, output, template, license_file, progress=print):
    table = []
    sums = {}
    total = Counter()
    system, fmt = contents.system, contents.fmt
    root = "LeanAsm-Modules-" + system + "-x64/"
    with zipfile.ZipFile(Stream(output), "w", allowZip64=True) as z:
        def add(name, data):
            need(safe_path(name) not in sums, name)
            info = zipfile.ZipInfo(root + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=3)
            sums[name] = digest(data)

        for name, data in contents.metadata():
            add(name, data)
        add("LICENSES/LeanAsm/LICENSE", license_file)
        for i, (module, kind, pkg, stem, source, h, expected) in enumerate(contents.inputs(), 1):
            obj, recovered, listing = run(source)
            need(digest(obj) == expected and source == recovered, "round trip", module)
            values = [module, kind, pkg, len(source), len(obj), len(listing), h, expected, digest(listing)]
            ni, nr = inspector(i, values, obj, source, listing)
            need(ni >= 0 and nr >= 0, module)
            table.append([*values, ni, nr, stem])
            for key, v in zip(KEYS, [*values[3:6], ni, nr]):
                total[key] += v
            name = relative(stem)
            add(name + ".s", source)
            add(name + ".o", obj)
            add(name + ".txt", listing)
            if not i % 1000:
                progress(system, i, dict(total))
        need(total["sources"] == contents.meta["recovery"]["assembly_bytes"], total)
        index = [COLUMNS + "\tpath"]
        for row in table:
            index.append(catalog_line(row[:-1] + [relative(row[-1])]))
        add("INDEX.tsv", ("\n".join(index) + "\n").encode())
        add("index.html", render(template, system, fmt, total, table))
        example = next((r[-1] for r in table if r[0] == "Mathlib.Data.UInt"), table[0][-1])
        add("README.txt", guide(system, fmt, total, relative(example)))
        report = dict(target=contents.target, files=len(sums)+2, modules=len(table), totals=dict(total),
                      index_sha256=sums["INDEX.tsv"], input_sha256=digest(contents.descriptor))
        add("VERIFIED.json", (json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
        hashes = "".join(f"{sums[k]}  {k}\n" for k in sorted(sums))
        add("SHA256SUMS.txt", hashes.encode("ascii"))
    return report, sums


def verify(file, expected=None):
    with zipfile.ZipFile(file) as z:
        items = z.infolist()
        first = items[0].filename.split("/")[0]
        need(first in ("LeanAsm-Modules-Linux-x64", "LeanAsm-Modules-Windows-x64"), first)
        root = first + "/"
        hashes = {}
        for item in items:
            need(item.filename == item.orig_filename and item.filename.startswith(root), item.filename)
            need(item.external_attr >> 16 == 0o100644, item.filename)
            name = safe_path(item.filename[len(root):])
            need(name not in hashes, name)
            hashes[name] = digest(z.read(item))
        need(len(hashes) == len(set(k.casefold() for k in hashes)), "name collision")
        if expected is not None:
            need(expected == hashes, "read back")
        sums = "".join(f"{hashes[k]}  {k}\n" for k in sorted(hashes) if k != "SHA256SUMS.txt")
        need(sums.encode() == z.read(root+"SHA256SUMS.txt"), "checksums")
        report = json.loads(z.read(root+"VERIFIED.json"))
        system, fmt = TARGETS[report["target"]]
        need(first == "LeanAsm-Modules-" + system + "-x64", "wrong system")
        need(report["files"] == len(hashes) and report["index_sha256"] == hashes["INDEX.tsv"], "report")
        index = z.read(root+"INDEX.tsv").decode().splitlines()
        need(index[0] == COLUMNS + "\tpath" and len(index)-1 == report["modules"], "index")
        stat = Counter()
        assigned = set()
        for line in index[1:]:
            parts = line.split("\t")
            need(len(parts) == 12, "index columns")
            stem = parts[-1]
            need(stem == relative(stem.rsplit("/", 1)[-1]) and stem not in assigned, stem)
            assigned.add(stem)
            for ext, num, h in zip((".s", ".o", ".txt"), parts[3:6], parts[6:9]):
                key = stem + ext
                need(hashes[key] == h and z.getinfo(root+key).file_size == int(num), key)
            stat.update(dict(zip(KEYS, map(int, parts[3:6]+parts[9:11]))))
        need(dict(stat) == report["totals"], stat)
        return report


def tools(reader, writer, scratch=None):
    """CLI reference path. Verify every module and listing independently."""
    reader, writer = [p.resolve(strict=True) for p in (reader, writer)]
    def run(source):
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            path = Path(d)
            src, obj, recovered, listing = [path/k for k in ("code.s", "code.o", "out.s", "out.txt")]
            src.write_bytes(source)
            args = ["--recover"] if reader == writer else []
            for cmd in ([writer, src, obj], [reader, *args, obj, recovered], [reader, "--listing", obj, listing]):
                p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
                need(not p.returncode and not p.stderr, cmd, p.stderr[:200])
            return obj.read_bytes(), recovered.read_bytes(), listing.read_bytes()
    return run


def inspect(fmt):
    if fmt == "ELF":
        from elf_listing_check import inspect_listing
        return lambda i, row, obj, src, text: inspect_listing(obj, src, text)
    from native_listing_check import check_listing
    def coff(i, row, obj, src, text):
        stats = check_listing(obj, src, text)
        return stats["instructions"], stats["relocations"]
    return coff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    check = subs.add_parser("check")
    check.add_argument("zipfile", type=Path)
    pack = subs.add_parser("build")
    pack.add_argument("input_zip", type=Path)
    pack.add_argument("output", type=Path)
    pack.add_argument("reader", type=Path)
    pack.add_argument("writer", type=Path, nargs="?", help="omit for lean-elf.exe")
    pack.add_argument("--prefix", default="", help="example: LeanAsm/Lean-Rebuild/Modules/")
    pack.add_argument("--scratch", type=Path)
    a = parser.parse_args()
    if a.mode == "check":
        print(verify(a.zipfile))
        return
    template = (HERE/"module_index.html").read_text(encoding="utf-8")
    license_file = (HERE.parent.parent/"LICENSE").read_bytes()
    with zipfile.ZipFile(a.input_zip) as z:
        contents = Contents(lambda k: z.read(a.prefix+k))
        run = tools(a.reader, a.writer or a.reader, a.scratch)
        with a.output.open("xb", buffering=8<<20) as fp:
            report, checks = build(contents, run, inspect(contents.fmt), fp, template, license_file)
    need(verify(a.output, checks) == report, "archive")
    print(report)


if __name__ == "__main__":
    main()
