#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Upgrade the verified stage 171 portable archive with both field viewers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import zipfile

PREFIX = "LeanAsm-Global/"
ORIGINAL = "7e7db5cb69f4887c82a9b0bd5abbb0ac079c48409db66347659502b95cd399d1"
REPORT = "e0f0462aa1787527420e69082e594c32aa87622543a774b31d7067ba6ff432e0"
WIN = "Windows/lean-fieldview.exe"
LIN = "Linux/lean-fieldview"
VIEWERS = {WIN:"af8bd10aa14b1d2be392d496857ffec799cfcf9f4a2e112c55d85d8380718bbe",
           LIN:"0644ee20062a82f41dee338d573f95088f1893dcc1f18aec5dce897f607aeb89"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(b):
    return sha256(b).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, path)
    return data


def crlf(s):
    require(s.isascii() and "\r" not in s, "cmd text")
    return s.replace("\n", "\r\n").encode()


def full_tests(files, results):
    win = ['if not "%expect%"=="30" goto accepted',
           'echo [Full] Verify field reconstruction and annotated instructions']
    lin = []
    for fmt in ("coff", "elf"):
        for row in results[fmt]["batches"]:
            first = row["first"]
            key = fmt+str(first)
            base = '"%out%\\'+key+'.{}"'
            header = f"Fields/Header{first}.bin"
            binary = pack("<8sII", b"LEANOBJS", row["objects"], 0)
            require(files.setdefault(header, binary) == binary, header)
            names = [f"{fmt}{i:03d}.obj" for i in range(first, row["stop"])]
            src = ['"'+header.replace("/", "\\")+'"']+['"%out%\\'+n+'"' for n in names]
            win.append('copy /b '+'+'.join(src)+' '+base.format("objs")+' >nul || goto done')
            base_sh = '"$out/'+key+'.{}"'
            lin.append("cat "+header+" "+" ".join('"$out/'+n+'"' for n in names)+" > "+base_sh.format("objs"))
            for mode, src, dst in [("dump-all","objs","fields"),("build-all","fields","rebuilt"),
                                    ("list-all","objs","view")]:
                win.append(f'"%view%" {mode} {base.format(src)} {base.format(dst)} || goto done')
                lin.append(f'Linux/lean-fieldview {mode} {base_sh.format(src)} {base_sh.format(dst)}')
            win.append('fc.exe /b '+base.format("objs")+' '+base.format("rebuilt")+' >nul || goto done')
            lin.append('cmp '+base_sh.format("objs")+' '+base_sh.format("rebuilt"))
            for suffix, field in (("objs","binary"), ("fields","fields"), ("view","view")):
                pin = row[field]
                win.append(f'call :check {base.format(suffix)} {pin} || goto done')
                lin.append(f'echo "{pin}  $out/{key}.{suffix}" | sha256sum -c - >>"$out/FieldHashes.txt"')
    msg = "PASS - rebuilt 30022 objects from fields and verified 152048 instructions."
    win += [f'echo {msg}>>"%out%\\Report.txt"', ':accepted']
    lin += [f'echo "{msg}" >>"$out/Report.txt"']
    return "\n".join(win)+"\n", "\n".join(lin)+"\n"


def upgrade(original, viewers, report, destination):
    # Check the whole archive before interpreting any paths or templates.
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(pinned(original, ORIGINAL))) as z:
        files = {k[len(PREFIX):]:z.read(k) for k in z.namelist()}
        modes = {k[len(PREFIX):]:z.getinfo(k).external_attr for k in z.namelist()}
    old = digest(files[WIN])
    for k,h in VIEWERS.items():
        files[k] = pinned(viewers/k, h)
    files["Fields/Results.json"] = pinned(report, REPORT)
    win, lin = full_tests(files, json.loads(files["Fields/Results.json"]))
    test = files["Win7-Test.cmd"].decode().replace("\r\n","\n").replace(old, VIEWERS[WIN])
    files["Win7-Test.cmd"] = crlf(test.replace('set "rc=0"\n', win+'set "rc=0"\n'))
    pick = files["Pick.cmd"].decode().replace("\r\n","\n").replace("LeanAsm 171","LeanAsm 172")
    extra = r'''  "Windows\lean-fieldview.exe" dump "%out%\%%T.o" "%out%\%%T.field64" || goto done
  "Windows\lean-fieldview.exe" build "%out%\%%T.field64" "%out%\%%T-fields.o" || goto done
  fc.exe /b "%out%\%%T.o" "%out%\%%T-fields.o" >nul || goto done
  "Windows\lean-fieldview.exe" list "%out%\%%T.o" "%out%\%%T.txt" || goto done
  echo PASS - %%T fields, instructions and object bytes.
'''
    files["Pick.cmd"] = crlf(pick.replace("  echo PASS - %%T object", extra+"  echo PASS - %%T object"))
    files["Linux.sh"] = files["Linux.sh"].replace(b'cat "$out/Report.txt"',lin.encode()+b'cat "$out/Report.txt"')
    note = """第 172 阶段沿用第 171 阶段的查询页、函数编号和编译器。新版字段查看器支持节表位于文件头之后的 ELF。
Pick.cmd 同时导出每种格式的 .field64、指令清单 .txt 和按字段重新生成的 -fields.o。
Win7-Full.cmd 和 Linux.sh 还会校验全部 30,022 个目标文件的字段、机器码和指令清单。
全量结果写入新目录，请预留至少 1 GB 可用空间。Fields/Results.json 保存逐批核对值。
"""
    files["README.txt"] = files["README.txt"].replace(b"LeanAsm 171",b"LeanAsm 172").replace(
        b"\n\n",b"\n\n"+note.encode()+b"\n",1)
    sums = "SHA256SUMS.txt"
    files[sums] = "".join(digest(files[k])+"  "+k+"\n" for k in sorted(files) if k != sums).encode()
    with zipfile.ZipFile(destination, "x") as z:
        for k in sorted(files):
            info = zipfile.ZipInfo(PREFIX+k, (2027,1,2,0,0,0))
            info.create_system = 3
            info.external_attr = modes.get(k, 0o100644 << 16)
            z.writestr(info, files[k], zipfile.ZIP_DEFLATED, compresslevel=6)
    print("PASS", len(files), destination.stat().st_size, digest(destination.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("original", "viewers", "report", "destination"):
        parser.add_argument(key, type=Path)
    upgrade(**vars(parser.parse_args()))
