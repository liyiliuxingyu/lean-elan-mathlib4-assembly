-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace DecisionTests

inductive Bottom : Prop where
def Opposite (p : Prop) : Prop := p → Bottom
inductive Bit : Type where
  | low
  | high

def Reflect (b : Bit) (p : Prop) : Prop :=
  Bit.rec (motive := fun _ => Prop) (Opposite p) p b

inductive Choice (p : Prop) : Type where
  | no (a : Opposite p) : Choice p
  | yes (a : p) : Choice p

inductive Twin (p : Prop) : Type where
  | no (a : Opposite p) : Twin p
  | yes (a : p) : Twin p

structure Answer (p : Prop) : Type where
  flag : Bit
  valid : Reflect flag p

structure Other (p : Prop) : Type where
  flag : Bit
  valid : Reflect flag p

inductive Extra (p : Prop) : Type where
  | intro (b : Bit) (a : Reflect b p) (c : p) : Extra p

axiom undecided : Prop → Prop
inductive Untrusted (p : Prop) : Type where
  | no (a : undecided p) : Untrusted p
  | yes (a : p) : Untrusted p

theorem fromNo (p : Prop) (a : Opposite p) (q : Choice p → Prop)
    (h : q (Choice.no a)) : q (Choice.no a) := h
theorem fromYes (p : Prop) (a : p) (q : Choice p → Prop)
    (h : q (Choice.yes a)) : q (Choice.yes a) := h
theorem cases (p : Prop) (r : Choice p → Prop)
    (n : ∀ a, r (Choice.no a)) (y : ∀ a, r (Choice.yes a)) (d : Choice p) : r d :=
  Choice.rec (motive := r) n y d
theorem twin (p : Prop) (r : Twin p → Prop)
    (n : ∀ a, r (Twin.no a)) (y : ∀ a, r (Twin.yes a)) (d : Twin p) : r d :=
  Twin.rec (motive := r) n y d
theorem noBeta (p : Prop) (a : Opposite p) (n : Opposite p → Bit) (y : p → Bit)
    (r : Bit → Prop) (h : r (n a)) : r (Choice.rec (motive := fun _ => Bit) n y (Choice.no a)) :=
  h
theorem yesBeta (p : Prop) (a : p) (n : Opposite p → Bit) (y : p → Bit)
    (r : Bit → Prop) (h : r (y a)) : r (Choice.rec (motive := fun _ => Bit) n y (Choice.yes a)) :=
  h

theorem depends (p : Prop) (r : Answer p → Prop)
    (f : ∀ b h, r (Answer.mk b h)) (a : Answer p) : r a :=
  Answer.rec (motive := r) f a
theorem second (p : Prop) (a : Answer p) : Reflect a.flag p := a.valid
theorem other (p : Prop) (a : Other p) : Reflect a.flag p := a.valid
theorem projected (p : Prop) (b : Bit) (a : Reflect b p) (r : Bit → Prop)
    (h : r b) : r (Answer.mk b a).flag := h
theorem computed (p : Prop) (b : Bit) (a : Reflect b p) (g : ∀ b, Reflect b p → Bit)
    (r : Bit → Prop) (h : r (g b a)) :
    r (Answer.rec (motive := fun _ => Bit) g (Answer.mk b a)) := h
theorem positive (p : Prop) (a : p) : Reflect (Answer.mk Bit.high a : Answer p).flag p := a
theorem negative (p : Prop) (a : Opposite p) :
    Reflect (Answer.mk Bit.low a : Answer p).flag p := a
theorem nested (p : Prop) (a : p) (f : Bit → Bit) (r : Bit → Prop)
    (h : r (f Bit.high)) :
    r (Choice.rec (motive := fun _ => Bit) (fun _ => Bit.low)
          (fun _ => f (Answer.mk Bit.high a : Answer p).flag) (Choice.yes a)) := h
theorem extra (p : Prop) (r : Extra p → Prop) (b : Bit) (a : Reflect b p) (hp : p)
    (h : r (Extra.intro b a hp)) : r (Extra.intro b a hp) := h
theorem axiomField (p : Prop) (a : p) (r : Untrusted p → Prop)
    (h : r (Untrusted.yes a)) : r (Untrusted.yes a) := h
end DecisionTests
