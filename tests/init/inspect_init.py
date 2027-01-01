# SPDX-License-Identifier: Apache-2.0
"""Read GNU as output separately: compare symbols, code spans, fixups and Win64 unwind data."""
from struct import unpack_from as unpack
from verify_init import require, recipe, pack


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
                require(sn == 0 or (name==".data" and sn==sections[name][0]), (name, sn))
            else:
                require(name in (".text", ".xdata") and sn == sections[name][0], (name,sn))
            result.append((at, name))
        return result
    flags=sections[".data"][1]
    require(len(flags)>=len(public) and not any(flags), "private flags")
    return public, sections[".text"][1], read_reloc(".text", 4), (
        sections[".xdata"][1], sections[".pdata"][1], read_reloc(".pdata", 3))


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
    guard=0
    require(payload(sections[names[".data"]])==bytes(len(public)),"private flags")
    reloc = payload(sections[names[".rela.text"]])
    for i in range(0, len(reloc), 24):
        at, k, tag, addend = unpack("<QIIq", reloc, i)
        sn, name = symbols[tag]
        if sn==names[".data"]:
            require(k==2 and addend==guard-4,(at,k,guard,addend))
            name=".data"
            guard+=1
        else:
            require((k,addend,sn)==(4,-4,0),(at,k,name,addend))
        refs.append((at, name))
    return public, text, refs, None


def compare_gnu(rows, blob, linux):
    symbols, text, actual, unwind = (elf if linux else coff)(blob)
    require(len(symbols) == len(rows), (len(symbols), len(rows)))
    refs, pdata, prels = [], bytearray(), []
    pos = 0
    for j, (i,plan,source,raw,asm) in enumerate(rows):
        code,fix,externals,_,_=recipe(plan,linux)
        if not linux:
            code[fix[0][0]:fix[0][0]+4]=pack("I",j)
        fix=[(p,".data" if sym==1 else externals[sym-3]) for p,sym in fix]
        require(symbols[plan[0]] == pos, (plan[0], pos, symbols[plan[0]]))
        require(text[pos:pos+len(code)] == code, (i,pos,text[pos:pos+64].hex(),code[:64].hex()))
        refs.extend((pos+at,s) for at,s in fix)
        if not linux:
            pdata.extend(pack("III",pos,pos+len(code),j*8))
            prels.extend((j*12+p,n) for p,n in [(0,".text"),(4,".text"),(8,".xdata")])
        pos += len(code)
    require(refs == actual, ("relocations", len(refs), len(actual), refs[:2], actual[:2]))
    if unwind:
        x, p, r = unwind
        require(x == bytes.fromhex("0104010004420000")*len(rows), ("xdata",x[:32].hex(),len(x)))
        require(p == pdata, ("pdata",len(p),p[:48].hex(),pdata[:48].hex()))
        require(prels == r, ("pdata relocation",r[:4]))
    return len(refs)
