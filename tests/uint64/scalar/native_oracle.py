#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a native ABI comparison for exact scalar definitions selected from Lean C."""
import re
from struct import unpack_from


def require(ok, *message):
    if not ok:
        raise ValueError(message)


def types(signature):
    match = re.fullmatch(r"(uint(?:8|16|32|64)_t)\(([^)]*)\)", signature)
    require(match, signature)
    args = match[2].split(",") if match[2] else []
    require(len(args) <= 6 and all(re.fullmatch(r"uint(?:8|16|32|64)_t", x) for x in args), args)
    return match[1], args


def selected(records):
    # Preserve each function body exactly. No calls to unrelated definitions
    # from other modules, constructors, module initializers or C stubs.
    prototypes = []
    bodies = []
    names = set()
    for row in records:
        name = row["name"]
        require(re.fullmatch(r"lp?_[A-Za-z0-9_]+", name) and name not in names, name)
        names.add(name)
        ret, args = types(row["signature"])
        prefix = "LEAN_EXPORT " + ret + " " + name + "("
        require(row["body"].startswith(prefix) and row["body"].endswith("}"), name)
        prototypes.append(prefix + ", ".join(args or ["void"]) + ");")
        bodies.append(row["body"])
    return ("\n".join(["#include <lean/lean.h>", *prototypes, *bodies]) + "\n").encode()


def coff_text(blob):
    require(blob[:2] == b"\x64\x86", "expected Windows AMD64 object")
    n, = unpack_from("<H", blob, 2)
    start, = unpack_from("<H", blob, 16)
    result = []
    for i in range(n):
        k = 20 + start + i * 40
        label, _, _, size, off = unpack_from("<8sIIII", blob, k)
        if label.rstrip(b"\0") == b".text":
            require(0 < size <= len(blob) - off, "missing code")
            result.append(blob[off:off+size])
    require(len(result) == 1, "text section")
    return result[0]


def coverage(args):
    if not args:
        return 1
    if len(args) <= 3 and set(args) == {"uint8_t"}:
        return 256 ** len(args)
    return 65536


def harness(records):
    """Compare native scalar returns. Include high bits on the UInt64 ABI."""
    prelude = r'''#include <stdint.h>
#ifndef BARE
#include <stdio.h>
static void report(uint64_t n) { printf("%llu\n",(unsigned long long)n); }
#else
static void report(uint64_t n) {
    char buf[24];
    char *p = buf+sizeof(buf);
    *--p = '\n';
    do { *--p = (char)('0' + n%10); n/=10; } while(n);
    long result;
    __asm__ volatile ("syscall" : "=a"(result)
                      : "a"(1L),"D"(1L),"S"(p),"d"((long)(buf+sizeof(buf)-p))
                      : "rcx","r11","memory");
    (void)result;
}
#endif
static uint64_t sample(uint64_t i, int j) {
    static const uint64_t edges[16] = {
        0,1,2,7,31,32,63,64,65,127,128,255,256,0x7fffffffU,0xffffffffU,~0ULL};
    if(i<256) return edges[(i>>(4*(j%2)))&15];
    return i * (j%2 ? 0xbb67ae8584caa73bULL : 0x9e3779b97f4a7c15ULL)
         + 0x6a09e667f3bcc909ULL * (uint64_t)(j+1);
}
'''
    body = ["int main(void) {"]
    for i, row in enumerate(records):
        name = row["name"]
        ret, args = types(row["signature"])
        require(re.fullmatch(r"lp?_[A-Za-z0-9_]+", name), name)
        body.append("  {")
        body.append(f"    extern {ret} {name}(" + ", ".join(args or ["void"]) + ");")
        body.append(f"    extern uint64_t asm_{i}(" + ", ".join(["uint64_t"] * len(args) or ["void"]) + ");")
        count = coverage(args)
        body.append(f"    for (uint64_t k=0; k<{count}ULL; ++k) {{")
        for j, kind in enumerate(args):
            expr = (f"((k>>{8*j})&255) | 0xa55a5aa5ffffff00ULL" if count == 256**len(args)
                    and set(args) == {"uint8_t"} else f"sample(k,{j})")
            body.append(f"      uint64_t p{j}={expr};")
        inputs = ", ".join(f"({a})p{j}" for j, a in enumerate(args))
        params = ", ".join(f"p{j}" for j in range(len(args)))
        body.append(f"      uint64_t want = {name}({inputs});")
        body.append(f"      uint64_t got = asm_{i}({params});")
        body.append(f"      if (want != got) {{ report({i}); report(k); report(want); report(got); return 1; }}")
        body += ["    }", "  }"]
    body += [f"  report({len(records)});", f"  report({sum(coverage(types(v['signature'])[1]) for v in records)}ULL);",
             "  return 0;", "}"]
    return (prelude + "\n".join(body) + "\n").encode()


def counts(rows):
    return (str(len(rows))+"\n"+str(sum(coverage(types(v["signature"])[1]) for v in rows))+"\n").encode()


def elf_text(blob):
    require(blob[:6] == b"\x7fELF\x02\x01", "expected an ELF64 object")
    table, = unpack_from("<Q", blob, 40)
    step, n, strings = unpack_from("<HHH", blob, 58)
    require(step == 64 and strings < n and table+n*step <= len(blob), "ELF section table")

    def section(index):
        header = table + step*index
        return unpack_from("<QQ", blob, header+24)

    pos, size = section(strings)
    result = []
    for i in range(n):
        name, = unpack_from("<I", blob, table+step*i)
        require(name < size, "ELF section name")
        if blob[pos+name:pos+name+6] == b".text\0":
            offset, length = section(i)
            require(0 < length <= len(blob) - offset, "missing code")
            result.append(blob[offset:offset+length])
    require(len(result) == 1, "text section")
    return result[0]
