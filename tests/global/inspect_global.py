# SPDX-License-Identifier: Apache-2.0
"""Compare GNU as code, symbol positions and typed fixups."""
from struct import unpack_from as unpack
from verify_global import require, recipe


def cstr(data, offset):
    last = data.index(b"\x00", offset)
    return data[offset:last].decode("ascii")


def coff(data):
    machine, nsec, _, syms, count, opt, _ = unpack("<HHIIIHH", data)
    require((machine, opt) == (0x8664, 0), "COFF")
    sections = {}
    for i in range(nsec):
        name, _, _, size, raw, fix, _, n, _, _ = unpack("<8sIIIIIIHHI", data, 20+40*i)
        sections[name.rstrip(b"\0").decode()] = (i+1, data[raw:raw+size], fix, n)
    names, public = {}, {}
    strings = syms+18*count
    i = 0
    while i < count:
        name, at, section, kind, cl, aux = unpack("<8sIhHBB", data, syms+18*i)
        if name[:4] == bytes(4):
            name = cstr(data, strings + int.from_bytes(name[4:], "little"))
        else:
            name = name.rstrip(b"\0").decode()
        names[i] = (section, name)
        if cl == 2 and section == sections[".text"][0]:
            require(name not in public, name)
            public[name] = at
        i += aux+1
    def read_reloc(sec, expected):
        _, _, start, n = sections[sec]
        result = []
        for j in range(n):
            at, sym, k = unpack("<IIH", data, start+10*j)
            require(k == expected, (sec, k))
            sn, name = names[sym]
            if sec == ".text":
                require(sn == 0, (name, sn))
            else:
                require(name in (".text", ".xdata") and sn == sections[name][0], (name,sn))
            result.append((at, name))
        return result
    require(".xdata" not in sections and ".pdata" not in sections, "non-leaf sections")
    return public, sections[".text"][1], read_reloc(".text", 4)


def elf(data):
    require(data[:6] == b"\x7fELF\x02\x01" and unpack("<H", data, 18)[0] == 62, "ELF")
    off = unpack("<Q", data, 40)[0]
    n, ns = unpack("<HH", data, 60)
    sections = [unpack("<IIQQQQIIQQ", data, off+64*i) for i in range(n)]
    def payload(sec):
        return data[sec[4]:sec[4]+sec[5]]
    sh = payload(sections[ns])
    names = {cstr(sh, sec[0]): i for i,sec in enumerate(sections)}
    text = payload(sections[names[".text"]])
    sym = sections[names[".symtab"]]
    tab = payload(sym)
    strings = payload(sections[sym[6]])
    public, refs, symbols = {}, [], []
    for i in range(0, len(tab), 24):
        key, attr, _, sec, loc, size = unpack("<IBBHQQ", tab, i)
        name = cstr(strings, key)
        symbols.append((sec,name))
        if sec == names[".text"] and attr == 18:
            require(name not in public, name)
            public[name] = loc
    reloc = payload(sections[names[".rela.text"]])
    for i in range(0, len(reloc), 24):
        at, k, tag, addend = unpack("<QIIq", reloc, i)
        sn, name = symbols[tag]
        require((k,addend,sn) == (4 if name == "lean_obj_once_cold" else 2, -4, 0), (at,k,name,addend))
        refs.append((at, name))
    return public, text, refs


def compare_gnu(rows, blob, linux):
    symbols, text, actual = (elf if linux else coff)(blob)
    require(len(symbols) == len(rows), (len(symbols), len(rows)))
    refs = []
    pos = 0
    for j, (i,plan,source,raw,asm) in enumerate(rows):
        code, fix = recipe(plan,linux)
        require(symbols[plan[0]] == pos, (plan[0], pos, symbols[plan[0]]))
        require(text[pos:pos+len(code)] == code, (plan, pos, text[pos:pos+len(code)].hex(), code.hex()))
        refs.extend((pos+at,s) for at,s in fix)
        pos += len(code)
    require(pos <= len(text) < pos+(1 if linux else 16), "GNU padding")
    # Branch fixups can come after data fixups in GNU as. Every site
    # must be unique and resolve to exactly the specified target.
    require(len({at for at, _ in actual}) == len(actual), "duplicate fixup")
    require(refs == sorted(actual), ("relocations", len(refs), len(actual), refs[:2], sorted(actual)[:2]))
    return len(refs)
