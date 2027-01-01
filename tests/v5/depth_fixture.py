#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Emit the exact UTF-8 Depth.lean fixture with a predictable expression shape."""
import sys

GROUPS = {
    "plain": [""],
    "bind": [76,77,78,79,92,114,151,187,206,207,208,209,218],
    "proof": [73,77,79,98,150,203,207,212],
    "arrow": [76,82,130,204,210],
    "share": [1,3,5,6,7,8],
    "wrong": [81,149,202],
}


def source():
    lines = ["""-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false
set_option maxRecDepth 3000
set_option maxHeartbeats 5000000
namespace Depth
universe u

def unit (p : Prop) : Prop := p
def echo {A : Sort u} (x : A) : A := x
def choose (p _q : Prop) : Prop := p
"""]
    names = []

    def theorem(name, body):
        lines.append("theorem " + name + " " + body)
        names.append(name)

    def repeated(token, width, count):
        return "".join(("\n    " if i % width == 0 else "") + token for i in range(count))

    def nest(name, count, end):
        return repeated(name + " (", 12, count) + end + ")" * count

    def arrows(count, end):
        return repeated("p → ", 19, count) + end

    lines.append("def first (p : Prop) : Prop :=" + nest("unit", 172, "p"))
    lines.append("def lift {A : Sort u} (x : A) : A :=" + nest("echo", 172, "x"))
    lines.append("def broad (p : Prop) : Prop :=" + arrows(172, "p"))
    lines.append("\n-- The expanded types of bind77 and bind78 reach depths 254 and 255.")
    theorem("plain", "(p : Prop) (h : p) : p := h")
    for n in GROUPS["bind"]:
        theorem(f"bind{n}", "(p : Prop) (h : p) :" + nest("unit", n, "first p") + " := h")
    lines.append("\n-- The first deep expression in the next cases is in the proof.")
    for n in GROUPS["proof"]:
        theorem(f"proof{n}", "(p q : Prop) (x : p) (_y : q) : p :=" + nest("echo", n, "lift x"))
    lines.append("\n-- The definitions carry long telescopes and shared applications.")
    for n in GROUPS["arrow"]:
        lines.append(f"def B{n} (p : Prop) : Prop :=" + arrows(n, "broad p"))
        theorem(f"arrow{n}", f"(p : Prop) (h : B{n} p) : B{n} p := h")
    lines.append("def branch0 (p : Prop) : Prop :=" + nest("unit", 103, "first p"))
    for n in range(1, 9):
        lines.append(f"def branch{n} (p : Prop) : Prop := choose (branch{n-1} p) (branch{n-1} p)")
        if n in GROUPS["share"]:
            theorem(f"share{n}", f"(p : Prop) (x : p) : branch{n} p := x")
    lines.append("\n-- Mutations replace x by the unrelated _y in a private test copy.")
    for n in GROUPS["wrong"]:
        theorem(f"wrong{n}", "(p q : Prop) (x : p) (_y : q) :" + nest("unit", n, "first p") + " := x")
    lines.append("\nend Depth\n")
    lines.extend("#print axioms Depth." + name for name in sorted(names))
    return ("\n".join(lines) + "\n").encode("utf-8")


if __name__ == "__main__":
    sys.stdout.buffer.write(source())
