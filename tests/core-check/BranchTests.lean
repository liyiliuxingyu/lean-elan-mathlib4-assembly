-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace BranchTests

inductive Signal : Type where
  | low
  | high

inductive Color : Type where
  | red
  | blue

inductive Three : Type where
  | a
  | b
  | c

inductive Choice (p q : Prop) : Prop where
  | first (hp : p) : Choice p q
  | second (hq : q) : Choice p q

inductive Alt (p q : Prop) : Prop where
  | first (hp : p) : Alt p q
  | second (hq : q) : Alt p q

inductive BadShape (p q : Prop) : Prop where
  | first (hp : p) : BadShape p q
  | second (hp : p) : BadShape p q

theorem inFirst (p q : Prop) (hp : p) : Choice p q := Choice.first hp
theorem inSecond (p q : Prop) (hq : q) : Choice p q := Choice.second hq
theorem parallel (p q : Prop) (hp : p) : Alt p q := Alt.first hp
theorem wrongShape (p q : Prop) (hp : p) : BadShape p q := BadShape.first hp
theorem cases (p q r : Prop) (f : p → r) (g : q → r) (h : Choice p q) : r :=
  Choice.rec (motive := fun _ => r) f g h
theorem swap (p q : Prop) (h : Choice p q) : Choice q p :=
  Choice.rec (motive := fun _ => Choice q p) Choice.second Choice.first h
theorem dependent (p q : Prop) (r : Choice p q → Prop)
    (f : ∀ a : p, r (Choice.first a)) (g : ∀ b : q, r (Choice.second b)) (h : Choice p q) : r h :=
  Choice.rec (motive := r) f g h

theorem signal (p : Signal → Prop) (x : Signal) (a : p Signal.low) (b : p Signal.high) : p x :=
  Signal.rec (motive := p) a b x
theorem color (p : Color → Prop) (x : Color) (a : p Color.red) (b : p Color.blue) : p x :=
  Color.rec (motive := p) a b x
theorem third (p : Three → Prop) (x : Three) (a : p Three.a) (b : p Three.b) (c : p Three.c) : p x :=
  Three.rec (motive := p) a b c x
noncomputable def select.{u} (α : Sort u) (a b : α) (x : Signal) : α :=
  Signal.rec (motive := fun _ => α) a b x
theorem lowBeta.{u} (α : Sort u) (a b : α) (p : α → Prop) (ha : p a) (_hb : p b) :
    p (select α a b Signal.low) := ha
theorem highBeta.{u} (α : Sort u) (a b : α) (p : α → Prop) (_ha : p a) (hb : p b) :
    p (select α a b Signal.high) := hb
theorem nested.{u} (α : Sort u) (a b : α) (p : α → Prop) (hb : p b) :
    p (select α a b (select Signal Signal.high Signal.low Signal.low)) := hb
theorem stuck.{u} (α : Sort u) (a b : α) (x : Signal) (p : α → Prop)
    (h : p (select α a b x)) (_ha : p a) (_hb : p b) : p (select α a b x) := h

end BranchTests
