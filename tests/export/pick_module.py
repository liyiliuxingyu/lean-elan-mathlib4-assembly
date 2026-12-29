#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract one module from a verified Windows/Linux pair without unpacking all 72,766 files."""
from contextlib import ExitStack
from hashlib import sha256
import argparse
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import time
import zipfile

# Only the index digests are pinned. A different deflate implementation may change the ZIP bytes.
INDEX = {
    "Windows": "639b73427e316a57ee6f4dd80b9af489251fabb57e453248fbc0dd1b7bbf87ac",
    "Linux": "5153454f63a6c8d5e61c5654e825e302f4aa5df722c2fca3226b845be13506d0",
}
FILES = ((".s", "Code.s"), (".o", "Module.o"), (".txt", "Listing.txt"))


def require(ok, *info):
    if not ok:
        raise ValueError(info)


def digest(data):
    return sha256(data).hexdigest()


def physical(path, folder=True):
    if folder:
        require(path.is_dir(), "目录不存在", path)
    else:
        require(path.is_file(), "文件不存在", path)
    for item in [path, *path.parents]:
        st = item.lstat()
        require(not stat.S_ISLNK(st.st_mode) and not (getattr(st, "st_file_attributes", 0) & 1024),
                "路径含有链接", item)


def fresh(path, data):
    with path.open("xb") as fp:
        require(fp.write(data) == len(data), "写入未完成", path)
    physical(path, False)
    require(path.read_bytes() == data, "文件回读校验未通过", path)


class Pair:
    def __init__(self, directory, stack):
        physical(directory)
        self.items = {}
        self.rows = {}
        self.names = {}
        for system, pin in INDEX.items():
            folder = "LeanAsm-Modules-" + system + "-x64"
            src = directory / (folder + ".zip")
            physical(src, False)
            z = stack.enter_context(zipfile.ZipFile(src))
            require(len(z.infolist()) == len(set(z.namelist())) == 36383, system, "文件数异常")
            index = folder + "/INDEX.tsv"
            require(z.getinfo(index).file_size < 16 << 20, index)
            raw = z.read(index)
            require(digest(raw) == pin, system, "模块索引校验未通过")
            rows = {}
            for line in raw.decode("utf-8").splitlines()[1:]:
                fields = line.split("\t")
                name = fields[0]
                require(len(fields) == 12 and name not in rows, system, name)
                rows[name] = fields
            require(len(rows) == 12120, system, len(rows))
            self.rows[system] = rows
            self.items[system] = (z, folder + "/")
        a, b = self.rows["Windows"], self.rows["Linux"]
        require(a.keys() == b.keys(), "平台之间的模块名不匹配")
        for key, row in a.items():
            require(row[:3] == b[key][:3] and row[-1] == b[key][-1], key)
            self.names[key] = row[-1].split("/")[-1]

    def search(self, query):
        q = query.strip().casefold()
        require(q, "请输入模块名或编号")
        exact, partial = [], []
        for name, code in self.names.items():
            labels = (name.casefold(), code.casefold())
            if q in labels:
                exact.append(name)
            elif q in labels[0] or q in labels[1]:
                partial.append(name)
        return exact + partial

    def output(self, key):
        require(key in self.names, "找不到该模块", key)
        payload = {}
        notes = ["LeanAsm  /  " + key, "",
                 "Code.s 是可重组的汇编文本，Module.o 是目标文件，Listing.txt 是带字节及重定位的清单。",
                 "修改前请先复制一份 Code.s。查看清单时，可按函数名或偏移查找。", ""]
        for system, rows in self.rows.items():
            row = rows[key]
            z, root = self.items[system]
            fmt = "COFF" if system == "Windows" else "ELF"
            notes.append(f"{system} x64  /  {fmt}  /  {row[9]} 条指令  /  {row[10]} 条重定位记录")
            for i, (suffix, label) in enumerate(FILES):
                name = root + row[-1] + suffix
                size = int(row[3+i])
                require(z.getinfo(name).file_size == size and 0 < size <= 536870912, name)
                raw = z.read(name)
                require(len(raw) == size and digest(raw) == row[6+i], "文件校验未通过", name)
                payload[system + "/" + label] = raw
        notes += ["", "在 Windows 命令提示符中，将工具加入当前会话的搜索路径后，可在本目录复验。",
                  r"    lean-assemble.exe --check Windows\Code.s Windows\Module.o",
                  r"    lean-elf.exe --check Linux\Code.s Linux\Module.o", "",
                  "两种格式使用各自的平台调用约定。文件校验反映本次提取的内容。", ""]
        payload["README.txt"] = "\r\n".join(notes).encode("utf-8-sig")
        payload["SHA256SUMS.txt"] = "".join(f"{digest(v)}  {k}\n" for k, v in payload.items()).encode()
        return payload

    def extract(self, key, new):
        data = self.output(key)
        physical(new.parent)
        new.mkdir()
        physical(new)
        for k in self.rows:
            (new / k).mkdir()
            physical(new / k)
        for suffix, body in data.items():
            fresh(new / suffix, body)
        return new


def choose(pair, parent, show):
    print("Windows 和 Linux 各有 12,120 个模块。每次提取同名模块的两套汇编、目标文件和清单。")
    print("可输入 Mathlib.Data.UInt、Init 或 m007978。直接按回车退出。")
    while True:
        query = input("\n查找 > ").strip()
        if not query:
            return
        matches = pair.search(query)
        if not matches:
            print("没有找到相关模块。")
            continue
        print("匹配", len(matches), "个模块。")
        for off in range(0, len(matches), 15):
            group = matches[off:off+15]
            for i, k in enumerate(group, 1):
                print(f"{i:>2}  {pair.names[k]:<12}  {k}")
            s = input("选择序号提取，N 翻页，回车重新查找 > ").strip()
            if s.casefold() == "n":
                continue
            if not s.isdecimal() or len(s) > 2 or not 1 <= int(s) <= len(group):
                break
            name = group[int(s)-1]
            if not parent.exists():
                physical(parent.parent)
                parent.mkdir()
            physical(parent)
            title = time.strftime("%Y%m%d-%H%M%S-") + pair.names[name] + "-" + secrets.token_hex(3)
            dest = pair.extract(name, parent / title)
            print("两个平台共 6 个文件已通过 SHA-256 校验。")
            print(dest)
            if show and os.name == "nt":
                os.startfile(dest)
            break


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, help="directory containing both reviewed module ZIPs")
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--find")
    actions.add_argument("--extract", help="exact Lean module name")
    p.add_argument("--out", type=Path, help="a fresh output directory, or interactive parent")
    p.add_argument("--show", action="store_true", help="open the new folder after interactive extraction on Windows")
    a = p.parse_args()
    with ExitStack() as stack:
        pair = Pair(a.directory.absolute(), stack)
        if a.find is not None:
            for name in pair.search(a.find):
                print(pair.names[name], name)
        elif a.extract is not None:
            if a.out is None:
                p.error("--extract requires --out")
            print(pair.extract(a.extract, a.out.absolute()))
        else:
            choose(pair, (a.out or Path("LeanAsm-Extracted")).absolute(), a.show)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n已退出。")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print("操作未完成。", str(exc)[:360], file=sys.stderr)
        sys.exit(1)
