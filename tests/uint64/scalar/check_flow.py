# SPDX-License-Identifier: Apache-2.0
"""Acyclic jumps produced by Lean's C backend. See check_scalar.py --flow."""
from check_scalar import M, U, source, unit, BASE


def go(i):
    return f"goto v___jp_{i}_;"


def label(i, text):
    return f"v___jp_{i}_: {{ {text} }}\n"


def either(yes, no):
    return "if (v_x_ == 0) {" + yes + "} else {" + no + "}"


def path(n):
    return go(0) + "".join(label(i, go(i+1) if i+1 < n else BASE) for i in reversed(range(n)))


def diamond(tail):
    # Two edges at level 1, four at level 2, ..., 64 at level 6.
    # The tail contributes exactly 'tail' additional expansions.
    text = "".join(label(i, either(go(i+1), go(i+1))) for i in range(6)) + label(6, BASE)
    for i in range(1, tail):
        text += label(i+6, go(i+5) if i > 1 else go(0))
    return go(tail+5 if tail > 1 else 0) + text


def slots(n):
    decl = "".join(f"uint8_t v___y_{i}_;" for i in range(n))
    return (decl + "v___y_0_ = v_x_;" +
            "".join(f"v___y_{i}_ = v___y_{i-1}_;" for i in range(1, n)) +
            go(0) + label(0, f"return v___y_{n-1}_;"))


VAR = "uint8_t v___y_3_;"
SET = "v___y_3_ = v_x_;"
RET = "return v___y_3_;"
JOIN = label(0, RET)


def invalid_joins():
    jump = go(0)
    done = label(0, BASE)
    proper = VAR + SET + jump + JOIN
    for name in ["x", "v___jp__", "v___jp_A_", "v___jp_0", "v___jp_00_", "v___jp_01_", "v___jp_1__"]:
        yield source(unit(proper.replace("v___jp_0_", name)))
    for name in ["v___y__", "v___y_A_", "v___y_3", "v___y_03_", "v___y_3__"]:
        yield source(unit(proper.replace("v___y_3_", name)))
    for b in (jump, jump + label(1, BASE), jump + done + done, jump + done + label(1, BASE),
              jump + label(0, jump), jump + label(0, go(1)) + label(1, jump),
              jump + label(0, either(jump, BASE)), jump + label(0, "goto _start;"),
              jump + "v___jp_0_: return v_x_;", jump + label(0, ""),
              jump + label(0, "return v_no_;"), jump + done + BASE,
              jump + BASE + done, jump[:-1] + done, jump + label(0, label(1, BASE)),
              BASE + done, "goto _start;" + done, "goto *v_x_;" + done,
              VAR + proper, VAR + SET + SET + jump + JOIN, VAR + SET + jump + done,
              VAR + SET + "return v_x_;" + JOIN, VAR + jump + JOIN, VAR + SET + go(1) + JOIN,
              VAR + "v___y_3_ = v___y_3_;" + jump + JOIN,
              VAR + "v___y_3_ = 1;" + jump + JOIN,
              VAR + "v___y_3_ = lean_uint8_neg(v_x_);" + jump + JOIN,
              VAR + either(SET + jump, jump) + JOIN,
              VAR + either(jump, SET + jump) + JOIN,
              VAR + SET + jump + label(0, SET + go(1)) + label(1, RET),
              VAR + SET + jump + label(0, VAR + SET + RET),
              proper.replace("uint8_t", "uint16_t"),
              proper.replace("uint8_t", "lean_object*"),
              "uint8_t v_a_;" + jump + label(0, "v_a_ = 1; return v_a_;"),
              either("uint8_t v_b_; v_b_ = 1;" + jump, BASE) + label(0, "return v_b_;"),
              jump + label(0, "uint8_t v_b_; v_b_ = 1;" + go(1)) + label(1, "return v_b_;"),
              either("uint8_t v_b_; v_b_ = 1;" + jump, BASE) +
              label(0, "uint8_t v_a_; v_a_ = lean_uint8_neg(v_b_); return v_a_;"),
              path(33), slots(17), diamond(3)):
        yield source(unit(b))
    yield source(unit(VAR + SET + jump + JOIN, name="l_fn"),
                 unit(path(1), name="lp_y")).replace(b"goto v___jp_0_;", b"goto lp_y;", 1)


def valid_joins():
    vectors = [((x,), x & 255) for x in (0, 1, 2, 255, 256, M)]
    for b in (path(1), path(32), slots(1), slots(16), diamond(2)):
        yield source(unit(b)), vectors
    for width in U:
        mask = (1 << width)-1
        typ = f"uint{width}_t "
        decl = typ + "v___y_3_;"
        yes = typ + "v_a_; v_a_ = lean_uint" + str(width) + "_neg(v_y_); v___y_3_ = v_a_;"
        no = "v___y_3_ = v_y_;"
        b = decl + either(yes + go(0), no + go(0)) + JOIN
        yield source(unit(b, (8, width), width)), [
            ((x, y), (-y if not x % 256 else y) & mask)
            for x in (0, 1, 256, M) for y in (0, 1, mask, (1 << 48)+11, M)]
    b = (VAR + "uint8_t v___y_5_; uint8_t v_n_; v_n_ = 21; " +
         "switch (v_x_) { case 0: { v___y_3_ = v_y_;" + go(9) + "}"
         "case 2: { v___y_3_ = v_n_;" + go(9) + "} default: {" + SET + go(9) + "} }" +
         label(4, "uint8_t v_b_; v_b_ = lean_uint8_add(v___y_5_, v_n_); return v_b_;") +
         label(9, "uint8_t v_a_; v_a_ = lean_uint8_neg(v___y_3_); v___y_5_ = v_a_;" + go(4)))
    yield source(unit(b, (8, 8))), [
        ((x, y), (21-(y if not x % 256 else 21 if x % 256 == 2 else x)) & 255)
        for x in (0, 1, 2, 255, 256, 258, M) for y in (7, 257, M)]
    body = VAR + SET + go(0) + label(0, "uint8_t v_z_; v_z_ = lp_y(v___y_3_); return v_z_;")
    other = VAR + SET + go(0) + JOIN
    yield source(unit(body), unit(other, name="lp_y")), vectors
    yield source(unit(other)).replace(b"\n", b"\r\n"), vectors
