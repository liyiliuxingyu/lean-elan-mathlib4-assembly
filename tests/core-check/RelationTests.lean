-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace RelationTests
inductive Same.{u} {α : Sort u} (x : α) : α → Prop where
  | base : Same x x
inductive Other.{u} {α : Sort u} (x : α) : α → Prop where
  | base : Other x x

theorem self.{u} (α : Sort u) (x : α) : Same x x := Same.base
theorem repeatSelf.{u} (α : Sort u) (x : α) : Same x x := self α x
theorem symm.{u} (α : Sort u) (x y : α) (h : Same x y) : Same y x :=
  Same.rec (motive := fun z _ => Same z x) Same.base h
theorem trans.{u} (α : Sort u) (x y z : α) (h : Same x y) (k : Same y z) : Same x z :=
  Same.rec (motive := fun w _ => Same x w) h k
theorem transport.{u} (α : Sort u) (x y : α) (p : α → Prop) (px : p x) (h : Same x y) : p y :=
  Same.rec (motive := fun z _ => p z) px h
noncomputable def substitute.{u,v} (α : Sort u) (x y : α) (p : α → Sort v) (px : p x) (h : Same x y) : p y :=
  Same.rec (motive := fun z _ => p z) px h
theorem reduce.{u,v} (α : Sort u) (x : α) (p : α → Sort v) (px : p x) (q : p x → Prop) (hq : q px) :
    q (substitute α x x p px Same.base) := hq
theorem zero (p : Prop) (h : p) : Same h h := self p h
theorem one (p : Prop) : Same p p := self Prop p
theorem towers.{u,v} (α : Sort u) (β : Sort v) : Same (α → β) (α → β) :=
  Same.base
theorem distinct.{u} (α : Sort u) (x : α) : Other x x := Other.base
theorem sameEnd.{u,v} (α : Sort u) (x : α) (h : Same x x) (p : α → Sort v)
    (a : p x) (q : p x → Prop) (ha : q a) : q (substitute α x x p a h) := ha
theorem differentEnds.{u,v} (α : Sort u) (x y : α) (h : Same x y) (β : Sort v)
    (b : β) (q : β → Prop) (hz : q (substitute α x y (fun _ => β) b h))
    (_hb : q b) : q (substitute α x y (fun _ => β) b h) := hz
theorem functions.{u} (α : Sort u) (f : α → α) : Same f f := self (α → α) f
theorem mixed.{u} (α : Sort u) (x : α) (h : Same x x) (_k : Other x x) : Same x x := h
axiom unverified.{u} {α : Sort u} (a b : α) : Same a b
theorem viaAxiom.{u} (α : Sort u) (x y : α) : Same x y := unverified x y

inductive AnyPair.{u} {α : Sort u} (a : α) : α → Prop where
  | intro (b : α) : AnyPair a b
theorem notReflexivity.{u} (α : Sort u) (x y : α) : AnyPair x y := AnyPair.intro y

structure Both (p q : Prop) : Prop where
  forward : p → q
  back : q → p

theorem apply (p q : Prop) (h : Both p q) (hp : p) : q := h.forward hp
theorem swap (p q : Prop) (h : Both p q) : Both q p := Both.mk h.back h.forward
theorem beta (p q : Prop) (a : p → q) (b : q → p) (hp : p) : q := (Both.mk a b).forward hp
theorem openTerms.{u} (α : Sort u) (p q : α → Prop) (x : α)
    (c : Both (p x) (q x)) (hp : p x) : q x := c.forward hp

structure Combination (p q s : Prop) : Prop where
  first : p
  second : p → q
  third : q → s
theorem combine (p q s : Prop) (c : Combination p q s) : s := c.third (c.second c.first)
end RelationTests
