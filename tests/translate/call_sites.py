# SPDX-License-Identifier: Apache-2.0
"""Recover external calls inside a named caller from its original COFF or ELF object."""
from struct import iter_unpack,unpack_from


def require(ok,info):
    if not ok:
        raise ValueError(info)


def cstring(data,pos):
    return data[pos:data.index(b"\0",pos)]


def coff(data,caller,target):
    machine,count,_,tab,n,opt,_=unpack_from("<HHIIIHH",data)
    require(machine==0x8664 and opt==0,"expected x64 COFF")
    st=tab+18*n
    require(st+unpack_from("<I",data,st)[0]==len(data),"COFF string table")
    names={}
    entry=None
    i=0
    while i<n:
        key,v,s,ty,cl,aux=unpack_from("<8sIhHBB",data,tab+18*i)
        name=cstring(data,st+unpack_from("<I",key,4)[0]) if key[:4]==bytes(4) else key.rstrip(b"\0")
        if cl==2:
            if name==caller:
                require(entry is None and 0<s<=count,"ambiguous caller")
                entry=(s,v)
            if name==target:
                require(s==0,"caller must import the target")
                names[i]=name
        i+=1+aux
    require(i==n and entry and len(names)==1,"COFF symbols")
    sec,start=entry
    p=20+40*(sec-1)
    size,raw,rel,_,nr=unpack_from("<IIIIH",data,p+16)
    flags=unpack_from("<I",data,p+36)[0]
    require(flags&0x20000000 and start<size and nr<65535,"COFF code")
    for pos,index,kind in iter_unpack("<IIH",data[rel:rel+nr*10]):
        if index in names and pos>start:
            require(kind==4 and pos+4<=size,"COFF REL32")
            yield pos-start-1,data[raw+pos-1:raw+pos+4]


def elf64(data,caller,target):
    require(data[:6]==b"\x7fELF\x02\x01" and unpack_from("<HH",data,16)==(1,62),"ELF relocatable")
    sh=unpack_from("<Q",data,40)[0]
    step,n=unpack_from("<HH",data,58)
    require(step==64 and n,"ELF sections")
    sec=[unpack_from("<IIQQQQIIQQ",data,sh+i*64) for i in range(n)]
    [table]=[i for i,s in enumerate(sec) if s[1]==2]
    sy=sec[table]
    names=sec[sy[6]]
    require(sy[9]==24 and names[1]==3,"ELF symbols")
    entry=None
    external=None
    for i,(key,ty,vis,s,v,length) in enumerate(iter_unpack("<IBBHQQ",data[sy[4]:sy[4]+sy[5]])):
        nm=cstring(data,names[4]+key)
        if nm==caller:
            require(entry is None and 0<s<n,"ELF caller")
            entry=(s,v,length)
        if nm==target:
            require(external is None and s==0,"ELF target")
            external=i
    require(entry and external is not None,"ELF symbol resolution")
    part,base,size=entry
    raw=sec[part][4]
    require(sec[part][2]&4 and size>0 and base+size<=sec[part][5],"ELF executable section")
    for s in sec:
        if s[1]!=4 or s[7]!=part:
            continue
        require(s[6]==table and s[9]==24,"ELF RELA")
        for pos,kind,index,addend in iter_unpack("<QIIq",data[s[4]:s[4]+s[5]]):
            if index==external and base<pos<base+size:
                require(kind in (2,4) and addend==-4 and pos+4<=base+size,"ELF call relocation")
                yield pos-base-1,data[raw+pos-1:raw+pos+4]


def validate_calls(obj,elf,caller,target,loc,get,count):
    found=[]
    for offset,before in (elf64 if elf else coff)(obj,caller,target):
        require(before==b"\xe8\0\0\0\0",("unlinked call",offset))
        pc=loc[caller]+offset
        after=get(pc,5,1)
        address=pc+5+unpack_from("<i",after,1)[0]
        require(after[0]==0xe8 and address==loc[target],("linked call",hex(pc),hex(address)))
        found.append(dict(offset=offset,pc=hex(pc),machine=after.hex(),destination=hex(address)))
    require(len(found)==len(set(t["pc"] for t in found))==count,("caller references",found,count))
    return found
