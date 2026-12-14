# SPDX-License-Identifier: Apache-2.0
"""Emit independent Python integer vectors for both native and stock drivers."""
from math import gcd
from random import Random

MAX = (1 << 63) - 1
U64 = (1 << 64) - 1
objects = {}
rows = []


def nat(n):
    assert n >= 0
    if n <= MAX:
        return hex(2 * n + 1)
    return objects.setdefault(n, ".Ln" + str(len(objects)))


def record(name, a, b, result, mode=0):
    # Modes 0/1 borrow/consume Nats. Mode 2 passes raw unsigned operands.
    x, y = (hex(a), hex(b)) if mode == 2 else (nat(a), nat(b))
    if "mod" in name and a > MAX and b == 0:
        mode += 3  # MPZ % 0 retains its input instead of constructing an MPZ.
    rows.append(f".quad {name},{x},{y},{nat(result)},{mode}")


def pair(a, b):
    if max(a, b).bit_length() <= 512 or min(a, b).bit_length() <= 64 or a == b:
        record("lean_nat_gcd", a, b, gcd(a, b))
        record("l_Nat_gcd___boxed", a, b, gcd(a, b), 1)
    for name, value in (
        ("add", a + b), ("sub", max(a - b, 0)), ("mul", a * b),
        ("div", a // b if b else 0), ("mod", a % b if b else a),
        ("land", a & b), ("lor", a | b), ("xor", a ^ b),
    ):
        inline = "lxor" if name == "xor" else name
        record("lean_nat_" + inline, a, b, value)
        record("l_Nat_" + name + "___boxed", a, b, value, 1)
        if max(a, b) > MAX:
            record("lean_nat_big_" + name, a, b, value)
    if max(a, b) <= U64:
        record("lean_nat_overflow_mul", a, b, a * b, 2)


def unary(a):
    for exponent in (0, 1, 2, 3, 7, 17, 31, (1 << 32) - 1):
        if a <= 1 or exponent * a.bit_length() <= 4096:
            record("lean_nat_pow", a, exponent, a ** exponent)
            record("l_Nat_pow___boxed", a, exponent, a ** exponent, 1)
    logarithm = max(a.bit_length() - 1, 0)
    record("lean_nat_log2", a, 0, logarithm)
    record("l_Nat_log2___boxed", a, 0, logarithm, 1)
    for shift in (0, 1, 7, 62, 63, 64, 65, 127, 128, 511, 1 << 32, 1 << 63):
        if a == 0 or shift < 1 << 32:
            n = (a << shift) if a else 0
            record("lean_nat_shiftl", a, shift, n)
            record("l_Nat_shiftLeft___boxed", a, shift, n, 1)
        record("lean_nat_shiftr", a, shift, a >> shift)
        record("l_Nat_shiftRight___boxed", a, shift, a >> shift, 1)
    record("lean_nat_succ", a, 0, a + 1)
    record("lean_nat_pred", a, 0, max(a - 1, 0))
    record("l_Nat_pred___boxed", a, 0, max(a - 1, 0), 1)
    if a > MAX:
        record("lean_nat_big_succ", a, 0, a + 1)
    if a <= U64:
        for kind in ("usize", "uint64"):
            record(f"lean_big_{kind}_to_nat", a, 0, a, 2)
            record(f"lean_{kind}_to_nat", a, 0, a, 2)
    if a < 1 << 32:
        record("lean_unsigned_to_nat", a, 0, a, 2)


edges = [0, 1, 2, 3, (1 << 32) - 1, 1 << 32, MAX - 1, MAX, MAX + 1,
         MAX + 2, U64 - 1, U64, U64 + 1, U64 + 2, (1 << 64) + MAX,
         (1 << 127) - 1, 1 << 127, (1 << 128) - 1, 1 << 128, 1 << 192,
         (1 << 256) - 1, (1 << 512) + 1, (1 << 4096) - 1, 1 << 4096]
for x in edges:
    unary(x)
    for y in edges:
        pair(x, y)
# Fixed-seed combinations of dense limbs, long cancellation and borrow chains.
rng = Random(0x419)
for _ in range(128):
    x = rng.getrandbits(rng.choice([31, 63, 64, 65, 128, 192, 385, 1024, 8193]))
    y = rng.getrandbits(rng.choice([63, 64, 65, 127, 128, 257, 512, 1024]))
    unary(x)
    pair(x, y)
    pair(y, x)
    pair(x + y, x)
    pair(x * y, x)
# Force the direct-map allocator path and a carry across over 512 limbs.
pair((1 << 33024) - 1, 1)
pair(1 << 33024, (1 << 33024) - 1)

print(".data\n.balign 8\n.Lrows:")
print("\n".join(rows))
print(".Lendrows:")
for n, label in objects.items():
    size = (n.bit_length() + 63) // 64
    print(f"{label}: .quad 0xfa00001800000003\n.long {size},{size}\n.quad {label}+24")
    digits = [hex((n >> (i * 64)) & U64) for i in range(size)]
    for i in range(0, size, 8):
        print(".quad " + ",".join(digits[i:i+8]))
print(f"# {len(rows)} vectors")
