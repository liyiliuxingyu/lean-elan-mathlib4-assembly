import Mathlib

theorem restored_gcd : Nat.gcd 84 126 = 42 := by decide

theorem restored_square {R : Type*} [CommRing R] (x y : R) :
    (x + y)^2 = x^2 + 2*x*y + y^2 := by ring

theorem restored_prime : Nat.Prime 97 := by norm_num

#check MeasureTheory.integral_add
