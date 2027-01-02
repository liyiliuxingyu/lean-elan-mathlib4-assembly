# SPDX-License-Identifier: Apache-2.0
"""Compare .text, unwind codes, symbol order and every typed relocation."""
from struct import unpack_from as unpack
from cases_body import require
from reference_body import reference

UNWIND = bytes.fromhex("01 07 02 00 07 01 e1 00")


def cstr(data, off):
    return data[off:data.index(b"\0",off)].decode("ascii")


def coff(data, combined=False):
    machine, nsec, _, syms, count, opt, _ = unpack("<HHIIIHH",data)
    require((machine,opt)==(0x8664,0),"COFF")
    sections = {}
    for i in range(nsec):
        name,_,_,size,raw,fix,_,n,_,flags = unpack("<8sIIIIIIHHI",data,20+40*i)
        name = name.rstrip(b"\0").decode()
        require(name not in sections,name)
        sections[name] = (i+1,data[raw:raw+size],fix,n,flags)
    if not combined:
        require(list(sections)==[".text",".xdata",".pdata"],"sections")
        require([sec[4] for sec in sections.values()]==[0x60500020,0x40300040,0x40300040],"flags")
    names,public,external = {},{},[]
    strings=syms+18*count
    i=0
    while i<count:
        name,at,section,kind,cl,aux=unpack("<8sIhHBB",data,syms+18*i)
        if name[:4]==bytes(4):
            name=cstr(data,strings+int.from_bytes(name[4:],"little"))
        else:
            name=name.rstrip(b"\0").decode()
        names[i]=(section,name)
        if cl==2 and section==sections[".text"][0]:
            require(kind==32 and name not in public,name)
            public[name]=at
        if cl==2 and section==0:
            external.append(name)
        i+=aux+1
    def fix(sec,expected):
        _,_,start,n,_=sections[sec]
        result=[]
        for j in range(n):
            at,sym,k=unpack("<IIH",data,start+10*j)
            require(k==expected,(sec,k))
            sn,name=names[sym]
            if sec==".text":
                require(sn==0,(name,sn))
            elif combined:
                require(name in (".text",".xdata") and sn==sections[name][0],(name,sn))
            else:
                require(name in public or name==".xdata",(name,sn))
            result.append((at,name,4))
        return sorted(result)
    text=sections[".text"][1]
    x=sections[".xdata"][1]
    p=sections[".pdata"][1]
    require(x==UNWIND*len(public) and len(p)==12*len(public),("unwind",len(public),x[:32]))
    ranges=[unpack("<III",p,i) for i in range(0,len(p),12)]
    ref=".text" if combined else next(iter(public))
    expected=[(12*i+4*j,field,4) for i in range(len(public)) for j,field in enumerate([ref,ref,".xdata"])]
    require(fix(".pdata",3)==expected, "pdata fixups")
    return public,text,fix(".text",4),external,ranges


def elf64(data,combined=False):
    require(data[:6]==b"\x7fELF\x02\x01" and unpack("<HH",data,16)==(1,62),"ELF")
    off=unpack("<Q",data,40)[0]
    n,ns=unpack("<HH",data,60)
    sec=[unpack("<IIQQQQIIQQ",data,off+64*i) for i in range(n)]
    def payload(x):
        return data[x[4]:x[4]+x[5]]
    sh=payload(sec[ns])
    names={cstr(sh,s[0]):i for i,s in enumerate(sec)}
    text=payload(sec[names[".text"]])
    sym=sec[names[".symtab"]]
    tab=payload(sym)
    strings=payload(sec[sym[6]])
    require(sec[names[".note.GNU-stack"]][2]==0,"stack")
    if not combined:
        require(n==7 and off==64 and sym[4]==512 and sym[9]==24, "layout")
        require(sec[names[".text"]][2]==6 and sec[names[".text"]][8]==16,"flags")
    symbols,public,external,refs=[],{},[],[]
    for i in range(0,len(tab),24):
        index,attr,vis,sn,loc,size=unpack("<IBBHQQ",tab,i)
        name=cstr(strings,index)
        symbols.append((sn,name))
        if sn==0 and attr>>4==1:
            external.append(name)
        if sn==names[".text"] and attr==18:
            require(name not in public and vis==0,name)
            if not combined:
                require(size==len(text),("size",size,len(text)))
            public[name]=loc
    reloc=payload(sec[names[".rela.text"]]) if ".rela.text" in names else b""
    for i in range(0,len(reloc),24):
        at,kind,tag,delta=unpack("<QIIq",reloc,i)
        sn,name=symbols[tag]
        require(sn==0 and delta==-4 and kind in (2,4),(at,name,kind,delta))
        refs.append((at,name,kind))
    return public,text,sorted(refs),external,None


def inspect(row,elf,blob,asm):
    name=row[3]
    expected,plan=reference(row,elf)
    if expected!=asm:
        for i,(a,b) in enumerate(zip(expected.splitlines(),asm.splitlines())):
            require(a==b,(row[0],name,i,a,b))
        raise ValueError((name,len(asm),len(expected)))
    public,code,refs,external,ranges=(elf64 if elf else coff)(blob)
    require(public=={name:0},(row[0],public))
    if not elf:
        require(ranges==[(0,len(code),0)],(name,ranges))
    require(external==list(dict.fromkeys(s for s,_ in plan)),(name,external[:5]))
    require(len(plan)==len(refs) and len(set(p for p,_,_ in refs))==len(refs),name)
    for (at,s,k),(goal,kind) in zip(refs,plan):
        require(0<at<=len(code)-4 and code[at:at+4]==bytes(4),(name,at))
        require(s==goal and k==(kind if elf else 4),(name,at,s,goal,k,kind))
        if kind==4:
            require(code[at-1]==232,(name,at,"e8"))
        else:
            require(code[at-3:at] in (b"\x48\x8d\x05",b"\x48\x8b\x05"),(name,at,"rip"))
    return code,refs


def aggregate(rows):
    chunks=[]
    for row,source,code,refs in rows:
        # Isolate definitions so the independent assembler cannot resolve
        # calls between two samples locally or omit the associated fixups.
        name=row[3].encode()
        label=f"__body_check_{row[0]}".encode()
        lines=source.splitlines(keepends=True)
        chunks.extend(l if l.startswith(b" ") or l.startswith(b"1:") else l.replace(name,label) for l in lines)
    return b"".join(chunks)


def compare(rows,blob,elf):
    symbols,code,actual,external,ranges=(elf64 if elf else coff)(blob,True)
    require(len(symbols)==len(rows),(len(symbols),len(rows)))
    pos=0
    expected=[]
    for i,(row,source,body,refs) in enumerate(rows):
        name=f"__body_check_{row[0]}"
        pos=(pos+15)&-16
        require(symbols[name]==pos,(name,pos,symbols[name]))
        if code[pos:pos+len(body)]!=body:
            j=next((j for j,(a,b) in enumerate(zip(code[pos:],body)) if a!=b),0)
            raise ValueError((name,j,code[pos+j:pos+j+20].hex(),body[j:j+20].hex()))
        if not elf:
            require(ranges[i]==(pos,pos+len(body),8*i),(name,ranges[i]))
        expected.extend((pos+p,n,k) for p,n,k in refs)
        pos+=len(body)
    require(pos<=len(code)<pos+16,(pos,len(code)))
    if expected!=actual:
        for i,(a,b) in enumerate(zip(expected,actual)):
            require(a==b,(i,a,b))
        raise ValueError(("relocations",len(expected),len(actual)))
    return len(actual)
