-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Scoped

-- The same open term occurs twice at each step of the proof. Its leaf
-- variables p and f depend on P. The unused Type arguments below increase
-- the distance to P without changing the proof.
theorem small (P : Prop) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  b6

theorem edge (P : Prop) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  b11

theorem branch (P : Prop) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  let b12 := f b11 b11
  b12

theorem chain (P : Prop) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  let b12 := f b11 b11
  let b13 := f b12 b12
  let b14 := f b13 b13
  b14

-- The variables f, p, _u0 and P fit in a four-domain prefix.
theorem wide (P : Prop) (_u0 : Type) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  let b12 := f b11 b11
  b12

theorem four (P : Prop) (_u0 : Type) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  let b12 := f b11 b11
  let b13 := f b12 b12
  let b14 := f b13 b13
  b14

-- f and p alone are not enough. Reaching P now takes five domains.
theorem plain (P : Prop) (_u0 : Type) (_u1 : Type) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  b6

theorem far (P : Prop) (_u0 : Type) (_u1 : Type) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  let b12 := f b11 b11
  b12

theorem farDeep (P : Prop) (_u0 : Type) (_u1 : Type) (p : P) (f : P → P → P) : P :=
  let b1 := f p p
  let b2 := f b1 b1
  let b3 := f b2 b2
  let b4 := f b3 b3
  let b5 := f b4 b4
  let b6 := f b5 b5
  let b7 := f b6 b6
  let b8 := f b7 b7
  let b9 := f b8 b8
  let b10 := f b9 b9
  let b11 := f b10 b10
  let b12 := f b11 b11
  let b13 := f b12 b12
  let b14 := f b13 b13
  b14
-- Controls for replacing a private body with another checked body.
theorem keep (P : Prop) (p : P) (_f : P → P → P) : P := p
theorem other (_Q R : Prop) (r : R) : R := r

end Scoped
