import Mathlib

example (a b : ℕ) (h : a.succ = b.succ) : a = b := Nat.succ_injective h
example (x y : ℤ) : (x + y)^2 = x^2 + 2*x*y + y^2 := by ring
def wordDistance (x y : UInt64) : UInt64 := if x < y then y - x else x - y
#eval wordDistance 3 11
