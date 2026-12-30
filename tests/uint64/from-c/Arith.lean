-- SPDX-License-Identifier: Apache-2.0

def mix (x y : UInt64) : UInt64 := (x - y) * 3 + x
def same (a : UInt64) : UInt64 := a
def both (a b : UInt64) : UInt64 := let t := a + b; t * t + a
def six (a b c d e f : UInt64) : UInt64 := (a + b) * (c - d) + e * f
def bitPath (a b : UInt64) : UInt64 := ((~~~a &&& b) ||| (a ^^^ b)) + 0xFFFFFFFFFFFFFFFF
def shifts (a b : UInt64) : UInt64 := (a <<< b) + (a >>> b)
def quotient (a b : UInt64) : UInt64 := a / b + a % b
def negative (a : UInt64) : UInt64 := -a
def literal (a : UInt64) : UInt64 := a + 18446744073709551615
def unsigned (a : UInt64) : UInt64 := a * 10 + 5
def triad (a b c : UInt64) : UInt64 := (a + b) ^^^ c
def fourArgs (a b c d : UInt64) : UInt64 := (a - b) * c + d
def fiveArgs (a b c d e : UInt64) : UInt64 := (a ||| b) + (c &&& d) - e
def nested (a b : UInt64) : UInt64 := mix a b + 1
def guarded (a b : UInt64) : UInt64 := if a < b then b else 0
def const64 : UInt64 := 11
