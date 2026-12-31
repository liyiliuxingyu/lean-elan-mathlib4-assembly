#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the same resource and PE tests with the native Windows or Linux tools."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "LeanFieldDesk": "eac197be44d768376a1b477a70a4748e2fd5cee6f61ecbdb2067be6fae40f987",
    "LeanFieldStudio": "17ede1eefdf560ef951ba8d6d3df0762e46ec217f2329260c79c332fa4d9ee17",
}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def source(p):
    return p.read_bytes().replace(b"\r\n", b"\n")


def run_suite(d, rc, link, view, windres):
    def call(tool, *args, status=0):
        r = subprocess.run([tool, *args], cwd=d, capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
        check(r.returncode == status, (tool, args, r.returncode, r.stderr[-256:]))
        return r.stdout

    def create(k, data):
        with (d/k).open("xb") as f:
            f.write(data)
        return k

    check(b"--classic" in call(rc, "--help") and b"--gui61" in call(link, "--help"), "usage")
    call(rc, status=2)
    xml = source(ROOT/"windows/application.manifest")
    create("application.manifest", xml)
    desk = source(ROOT/"windows/object.rc")
    studio = source(ROOT/"windows/studio.rc")
    control = []
    for kind in ["LTEXT", "RTEXT", "EDITTEXT", "PUSHBUTTON", "DEFPUSHBUTTON", "GROUPBOX", "AUTOCHECKBOX"]:
        for style in ["", ", WS_TABSTOP"]:
            title = "" if kind == "EDITTEXT" else '"Hello!", '
            control.append(f"{kind} {title}{len(control)+1}, 1,2,3,4{style}\n")
    header = desk.split(b"BEGIN\n")[0] + b"BEGIN\n"
    one = header + b'LTEXT "A", 1, 2, 3, 4, 5\nEND\n'
    cases = [(desk, 19), (studio, 22), (studio, 22),
             (header+"".join(control).encode()+b"END\n", 14),
             (desk.replace("输入文件".encode(), "汇编 🔬 © 人".encode()), 19),
             (desk.replace(b"474, 296", b"475, 293").replace("输入文件".encode(), "文件甲".encode()), 19),
             (one, 1)]
    results = []
    for i, (script, count) in enumerate(cases):
        name = str(i)
        create(name+".rc", script)
        flag = "--classic" if i == 2 else "--field"
        call(rc, flag, name+".rc", "application.manifest", name+".o")
        raw = (d/(name+".o")).read_bytes()
        results.append(raw)
        size = unpack_from("<I", raw, 36)[0]
        check(len(raw) == size+102 and unpack_from("<HHI", raw) == (0x8664, 1, 0), "COFF")
        check(unpack_from("<I", raw, 44)[0] == size+60, "relocations")
        check(raw[size+60:size+80] == pack("<IIHIIH", 128, 0, 3, 144, 0, 3), "self fixups")
        offset, n, x, y, manifest, m = unpack_from("<6I", raw, 188)
        check(offset == 160 and x == y == 0 and manifest == (160+n+7) & ~7, "alignment")
        check(raw[60+manifest:60+manifest+m] == xml, "manifest")
        check(unpack_from("<I", raw, 220)[0] == 0xFFFF0001 and unpack_from("<H", raw, 236)[0] == count,
              (name, "template", count, unpack_from("<H", raw, 236)[0]))
        if windres:
            flags = ["-DFIELD_DRIVER=1"] if flag == "--field" else []
            call(windres, "--codepage=65001", "--target=pe-x86-64", *flags,
                 "-i", name+".rc", "-O", "coff", "-o", name+".gnu")
            check((d/(name+".gnu")).read_bytes() == raw, "windres "+name)
    for i, word in [(1, "字段汇编与编译"), (2, "离线编译与汇编"), (4, "汇编 🔬 © 人")]:
        check(word.encode("utf-16le") in results[i], "UTF-16 caption")
    create("输入 路径.rc", b"\xef\xbb\xbf"+desk.replace(b"\n", b"\r\n")+b"// end")
    call(rc, "--field", "输入 路径.rc", "application.manifest", "对照.o")
    check((d/"对照.o").read_bytes() == results[0], "BOM, CRLF and paths")
    call(rc, "--classic", "1.rc", "application.manifest", "0.o", status=1)
    check((d/"0.o").read_bytes() == results[0], "existing object")
    call(rc, "--invalid", "1.rc", "application.manifest", "Never.o", status=2)
    controls = b'LTEXT "a", -1, 1, 2, 3, 4\n'
    create("many.rc", header+controls*256+b"END\n")
    call(rc, "--field", "many.rc", "application.manifest", "many.o")
    check(unpack_from("<H", (d/"many.o").read_bytes(), 236)[0] == 256, "control limit")
    create("limit.rc", desk.ljust(65536, b" "))
    call(rc, "--field", "limit.rc", "application.manifest", "limit.o")
    check((d/"limit.o").read_bytes() == results[0], "exact length")
    bad = [b"", desk.ljust(65537, b" "), desk+b"\x00", desk+b"NONEMPTY", desk[:-4],
           desk.replace(b"DS_CENTER", b"DS_CENTER | DS_CENTER"), desk.replace(b"DS_CENTER", b"WS_BAD"),
           desk.replace(b" | DS_SETFONT", b""), desk.replace(b"WS_POPUP", b"SS_NOPREFIX"),
           desk.replace(b"WS_SYSMENU", b"WS_SYSMENU_SUFFIX"), desk.replace(b"windows.h", b"another.h"),
           desk.replace(b" 102,", b" 101,"), desk.replace(b" 102,", b" 0,"), desk.replace(b" 102,", b" -1,"),
           desk.replace(b" 102,", b" 65535,"), desk.replace(b" 102,", b" 003333,"),
           desk.replace(b"474, 296", b"0, 296"), desk.replace(b"474, 296", b"474, 32768"),
           desk.replace(b"474, 296", b"474, 10000000000"), desk.replace(b"0, 0, 474", b"-1, 0, 474"),
           desk.replace(b"FONT 9", b"FONT 0"), desk.replace(b"400, 0, 1", b"1001, 0, 1"),
           desk.replace(b"400, 0, 1", b"400, 2, 1"), desk.replace(b"400, 0, 1", b"400, 0, 256"),
           desk.replace(b"Microsoft YaHei UI", b""), studio.replace(b"#endif", b""),
           studio.replace(b"#else", b"#elif"), one.replace(b"LTEXT", b"ICON"),
           header+b"END\n", header+controls*257+b"END\n"]
    for invalid in [b"\xc0\xaf", b"\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80",
                    b"\xe0\x80\xbd", b"\xf0\x8f\xbf\xbf", b"\xf1", b"\xfe", b"\\", b"\r"]:
        bad.append(one.replace(b'"A"', b'"'+invalid+b'"'))
    for i, script in enumerate(bad):
        check(script not in (desk, studio, one), "mutation "+str(i))
        name = create(f"Bad{i}.rc", script)
        call(rc, "--field", name, "application.manifest", "Never.o", status=1)
        check(not (d/"Never.o").exists(), name)
    for i, invalid in enumerate([b"", xml+b"\0", b"x", xml.ljust(65537, b" ")]):
        name = create(f"Bad{i}.xml", invalid)
        call(rc, "--field", "0.rc", name, "Never.o", status=1)
        check(not (d/"Never.o").exists(), name)

    for key, profile, resource in [("LeanFieldDesk", "--gui61", "0.o"),
                                   ("LeanFieldStudio", "--gui62", "1.o")]:
        create(key+".s", source(ROOT/"examples/gui/Windows"/(key+".s")))
        call(view, "build", key+".s", key+".o")
        call(link, profile, "--expect", PINS[key], "win_start", key+".exe", key+".o", resource)
        exe = (d/(key+".exe")).read_bytes()
        check(sha256(exe).hexdigest() == PINS[key], "PE digest")
        opt = unpack_from("<I", exe, 60)[0]+24
        minor = int(profile[-1])
        check(unpack_from("<6H", exe, opt+40) == (6, minor, 0, 0, 6, minor), "PE version")
        check(unpack_from("<H", exe, opt+68)[0] == 2, "GUI")
        check(xml in exe and b".rsrc\0" in exe, "manifest")
        call(link, profile, "--entry", "win_start", key+".exe", key+".o", resource, status=1)
        check((d/(key+".exe")).read_bytes() == exe, "preserved")
    obj = results[0]
    end = 60+unpack_from("<I", obj, 36)[0]
    changes = [60, 74, 76, 80, 84, 108, 132, 156, 187, 188, 194, 196, 204, 211, 212, 220,
               end-1, end, end+4, end+8, end+10, end+14, end+18, end+28]
    for i in changes:
        altered = bytearray(obj)
        altered[i] ^= 1
        name = create(f"Damage{i}.o", altered)
        call(link, "--gui61", "--entry", "win_start", "Never.exe", "LeanFieldDesk.o", name, status=1)
        check(not (d/"Never.exe").exists(), name)
    for profile, inputs in [("--gui61", []), ("--gui62", ["0.o", "1.o"]), ("--win62", ["0.o"])]:
        call(link, profile, "--entry", "win_start", "Never.exe", "LeanFieldDesk.o", *inputs, status=1)
    call(link, "--gui61", "--expect", "0"*64, "win_start", "Never.exe", "LeanFieldDesk.o", "0.o", status=1)
    check(not (d/"Never.exe").exists(), "no output on error")
    print("PASS GUI resources", len(cases), "templates", len(bad), "bad scripts", len(changes),
          "damaged objects and two PE profiles", "windres" if windres else "portable")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("rc", "link", "view"):
        p.add_argument(name, type=Path)
    p.add_argument("--windres", type=Path)
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as t:
        run_suite(Path(t), a.rc.resolve(), a.link.resolve(), a.view.resolve(),
                  a.windres.resolve() if a.windres else None)
