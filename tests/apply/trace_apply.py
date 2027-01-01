# SPDX-License-Identifier: Apache-2.0
"""Make a little-endian trace of every call, operand, projection and visible count."""
from verify_apply import pack, require

# A positive count, a last reference, a persistent value, shared counts,
# the sticky boundaries, tagged data and a per-position mixture.
COUNTS = (5, 1, 0, 0xffffffef, 0x90000000, 0x90000001, 0xa0000000, 0xa0000001, 7, 2)
TRIALS = len(COUNTS)


def model(plan):
    name, argc, actions = plan
    # Repeated projections of the same field must produce the same pointer.
    slots = {i: i for i in range(argc)}
    edges, literals, heap, program = {}, {}, set(), []
    k = 32
    for op, *args in actions:
        if op == "box":
            literals[k] = 2*args[0]+1
            slots[k] = k
            k += 1
            continue
        first = slots[args[0]]
        if op in ("apply","inc_ref","dec_ref","get"):
            heap.add(first)
        if op == "get":
            slots[k] = edges.setdefault((first,args[1]),k)
            k += 1
        elif op == "apply":
            program.append((op,k,tuple(slots[i] for i in args)))
            slots[k] = k
            k += 1
        else:
            program.append((op,first,()))
    require(heap.isdisjoint(literals) and k <= 64, name)
    return sorted(set(slots.values())), edges, literals, heap, program


def trace(number, plan, phase, graph):
    name, argc, actions = plan
    nodes, edges, literals, heap, program = graph
    codes = dict(literals)
    rc = {}
    for i in nodes:
        if i in codes:
            continue
        if i not in heap and (phase == 8 or (phase == 9 and (number+i)%3 == 1)):
            codes[i] = 2*(256+64*number+i)+1
        else:
            codes[i] = 2048*i
            rc[i] = COUNTS[(number+i)%8] if phase == 9 else COUNTS[phase]
    data = [number, phase, argc]

    def snapshot():
        data.append(len(rc))
        for i, count in rc.items():
            data.extend((codes[i],count))

    snapshot()
    data.append(len(edges))
    for (parent,field),child in edges.items():
        data.extend((codes[parent]+8*(1+field), codes[child]))
    data.extend(codes[i] for i in range(argc))
    invoked = dropped = 0
    for op, i, args in program:
        if op == "apply":
            data.append(len(args)-1)
            data.extend(codes[j] for j in args)
            snapshot()
            data.append(codes[i])
            invoked += 1
        elif op == "return":
            data.extend((255,codes[i]))
            snapshot()
        elif i in rc:
            n = rc[i]
            if op.startswith("inc"):
                if 0 < n <= 0x7fffffff:
                    rc[i] = n+1
                elif n > 0x90000000:
                    rc[i] = n-1
            elif 1 < n <= 0x7fffffff:
                rc[i] = n-1
            elif n:
                # The intercepted cold path leaves an unmistakable marker.
                data.extend((0,codes[i]))
                snapshot()
                rc[i] = 77
                dropped += 1
    return pack(str(len(data))+"I", *data), invoked, dropped


def dispatch(rows):
    lines = [".data",".balign 8","table:"]
    payload = bytearray()
    calls = cold = 0
    for i,plan,_,_,_ in rows:
        lines.append(".quad "+plan[0])
        graph = model(plan)
        for phase in range(TRIALS):
            data, a, d = trace(i,plan,phase,graph)
            calls += a
            cold += d
            payload.extend(data)
    line = f"PASS {len(rows)} functions, {len(rows)*TRIALS} trials, {calls} calls, {cold} cold releases"
    lines.extend([f".equ entries,{len(rows)}",f".equ phases,{TRIALS}","success:",f'.ascii "{line}\\n"',
                  ".equ success_size,.-success",".balign 8","events:",'.incbin "Events.bin"',"limit:",".text"])
    return ("\n".join(lines)+"\n").encode(), bytes(payload), (line+"\n").encode(), calls, cold
