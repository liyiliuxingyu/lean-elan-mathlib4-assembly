# SPDX-License-Identifier: Apache-2.0
"""Graphs exercise the structural reader alone. They need not be well typed."""
import struct


def graphs(Part, run, expect, folder):
    path = folder / "图.olean"
    a = Part(0)
    empty = a.array()
    name = a.name("Demo")

    def node(tag, *fields):
        return a.put(tag, fields, bytes(9 if tag in (6, 7, 8) else 8))

    sort = node(3, 1)
    ref = node(4, a.name("sorryAx"), 1)
    other = node(4, a.name("sorryAx", name), 1)
    lit = node(9, 1)
    proj = node(11, name, 1, lit)
    meta = node(10, 1, proj)
    app = node(5, other, meta)
    b0 = node(0, 1)
    b1 = node(0, 3)
    body = node(5, b0, b1)
    local = node(8, 1, sort, app, body)
    lam = node(6, 1, sort, local)
    ty = node(7, 1, ref, b0)
    pair = node(5, lam, lam)
    fvar, mvar = node(1, name), node(2, name)
    # Closed and open uses of one node in different binding contexts.
    escaped = node(5, lam, body)
    wrong_domain = node(7, 1, b0, sort)
    wrong_value = node(8, 1, sort, b0, b0)
    evidence = node(5, ref, ty)
    info = a.put(0, (name, 1, ty))
    val = a.put(0, (info, pair, 1))
    theorem = a.put(2, (val,))
    module = a.module(a.array(name), a.array(theorem), empty, split=False)
    blob = a.finish(module)
    path.write_bytes(blob)
    # Distinct Expr pointers; neither two uses of lam nor two uses of sort
    # contribute extra nodes. A qualified Demo.sorryAx is not sorryAx.
    line = b"stored-theorem\tDemo\t3\t1\t12\t0\n"
    expect(run("--expr", path), line)
    expect(run("--public", "--expr", path, "Demo"), line)
    expect(run("--expr", path, "none", "Demo", status=1), b"missing\tnone\n"+line)
    expect(run("--batch-expr", data=str(path).encode()+b"\0"),
           line+b"module\t1\t0\t1\t0\t0\t1\t0\t0\t0\t0\t0\n")
    for args in (["--expr"], ["--batch-expr", path], ["--expr", "--list", path]):
        run(*args, status=2)

    def modify(obj, field, value):
        buf = bytearray(blob)
        struct.pack_into("<Q", buf, obj-a.base+field, value)
        path.write_bytes(buf)

    modify(val, 16, evidence)
    expect(run("--expr", path), b"stored-theorem\tDemo\t3\t1\t4\t1\n")
    bad = [(val, 16, target) for target in
           (fvar, mvar, b0, b1, escaped, wrong_domain, wrong_value)]
    bad += [
        (meta, 16, pair), (body, 16, body), (app, 8, meta+3),
        (proj, 24, a.base+8), (proj, 24, a.base+len(blob)), (b0, 8, 0),
        (b1, 8, 5), (b1, 8, 2**64-1), (other, 8, 1), (ref, 8, name+1),
        (local, 16, b1), (local, 24, b1), (ty, 24, b1),
    ]
    for obj, field, value in bad:
        modify(obj, field, value)
        expect(run("--expr", path, status=2), b"")
        expect(run("--list", path), b"stored-theorem\tDemo\n")

    def chain(depth):
        nonlocal a
        a = Part(0)
        empty = a.array()
        name = a.name("Shared")
        term = sort = node(3, 1)
        for _ in range(depth):
            term = node(5, term, term)
        info = a.put(0, (name, 1, sort))
        val = a.put(0, (info, term, 1))
        theorem = a.put(2, (val,))
        path.write_bytes(a.finish(a.module(a.array(name), a.array(theorem), empty, split=False)))

    chain(65536)
    row = b"stored-theorem\tShared\t1\t0\t65537\t0\n"
    expect(run("--expr", path), row)
    chain(65537)
    expect(run("--expr", path, status=2), b"")
    print(f"v5 expressions: shared nodes, 65536 levels, sorryAx and {len(bad)+1} invalid graphs")
