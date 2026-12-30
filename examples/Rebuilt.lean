-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Rebuilt

def twice (n : Nat) : Nat := Nat.add n n

theorem identity (n : Nat) : Eq (twice n) (Nat.add n n) := Eq.refl _

theorem order (n m k : Nat) (a : Nat.LE n m) (b : Nat.LE m k) : Nat.LE n k :=
  Nat.le_trans a b

end Rebuilt
