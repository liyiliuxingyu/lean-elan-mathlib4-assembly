#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise both native backends and both transcription directions."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def count(blob):
    i=n=0
    while i<len(blob):
        size,=struct.unpack_from("<I",blob,i)
        i+=4
        require(0<size<=len(blob)-i,"truncated batch")
        i+=size
        n+=1
    return n


def run(tool,inputs,out):
    tool=tool.resolve(strict=True)
    inputs=inputs.resolve(strict=True)
    out=out.resolve()
    out.mkdir(parents=True)
    stats,pins={},{}
    for i in range(70):
        source=inputs/f"C{i:03d}.bin"
        n=512 if i<69 else 28
        require(count(source.read_bytes())==n,source)
        for fmt in ("coff","elf"):
            base=out/f"{fmt}{i:03d}"
            obj,listing,rebuilt,direct=[base.with_suffix("."+s) for s in ("obj","asm","back","direct")]
            for mode,src,dest in ((fmt,source,obj),("recover",obj,listing),
                                  ("assemble",listing,rebuilt),("asm-"+fmt,source,direct)):
                p=subprocess.run([tool,"--batch-"+mode,src,dest],cwd=out,
                                 stdin=subprocess.DEVNULL,capture_output=True,timeout=1900)
                require(p.returncode==0 and not p.stderr and not p.stdout,(mode,src,p.returncode,p.stderr[:120]))
                blob=dest.read_bytes()
                require(count(blob)==n,dest)
                pins[dest.name]=digest(blob)
                key=fmt+" "+dest.suffix[1:]
                stats[key]=stats.get(key,0)+len(blob)
            require(obj.read_bytes()==rebuilt.read_bytes() and listing.read_bytes()==direct.read_bytes(),base)
        print("PASS",i,stats["coff obj"],stats["elf obj"],flush=True)
    report=(json.dumps(dict(hashes=pins,bytes=stats),sort_keys=True,indent=2)+"\n").encode()
    with (out/"Results.json").open("xb") as f:
        f.write(report)
    print("PASS 70712 objects",len(pins),digest(report))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tool","inputs","out"):
        p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))
