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

inductive VoidCase : Prop
inductive Only : Prop where
  | point
inductive Second : Prop where
  | point
theorem impossible (p : Prop) (x : VoidCase) : p :=
  VoidCase.rec (motive := fun _ => p) x
theorem point : Only := Only.point
theorem otherPoint : Second := Second.point
theorem sole (p : Only → Prop) (a : p Only.point) (h : Only) : p h :=
  Only.rec (motive := p) a h
noncomputable def byUnit.{v} (p : Only → Sort v) (a : p Only.point) (h : Only) : p h :=
  Only.rec (motive := p) a h
theorem unitBeta.{v} (α : Sort v) (a : α) (q : α → Prop) (ha : q a) (x : Only) :
    q (byUnit (fun _ => α) a x) := ha

inductive Across.{u} {α : Sort u} (x : α) : {β : Sort u} → β → Prop where
  | base : Across x x
theorem acrossSelf.{u} (α : Sort u) (x : α) : Across x x := Across.base
theorem acrossSymm.{u} (α β : Sort u) (x : α) (y : β) (h : Across x y) : Across y x :=
  @Across.rec α x (fun {_} z _ => Across z x) Across.base β y h
theorem acrossTrans.{u} (α β γ : Sort u) (x : α) (y : β) (z : γ)
    (h : Across x y) (k : Across y z) : Across x z :=
  @Across.rec β y (fun {_} w _ => Across x w) h γ z k
noncomputable def moveAcross.{u,v} (α β : Sort u) (x : α) (y : β)
    (p : (δ : Sort u) → δ → Sort v) (a : p α x) (h : Across x y) : p β y :=
  @Across.rec α x (fun {δ} z _ => p δ z) a β y h
theorem acrossBeta.{u,v} (α : Sort u) (x : α) (p : (δ : Sort u) → δ → Sort v)
    (a : p α x) (q : p α x → Prop) (ha : q a) :
    q (moveAcross α α x x p a Across.base) := ha
theorem acrossSame.{u,v} (α : Sort u) (x : α) (p : (δ : Sort u) → δ → Sort v)
    (a : p α x) (q : p α x → Prop) (ha : q a) (h : Across x x) :
    q (moveAcross α α x x p a h) := ha
theorem acrossDifferent.{u,v} (α β : Sort u) (x : α) (y : β) (h : Across x y)
    (γ : Sort v) (b : γ) (q : γ → Prop)
    (hz : q (moveAcross α β x y (fun _ _ => γ) b h)) (_hb : q b) :
    q (moveAcross α β x y (fun _ _ => γ) b h) := hz
-- K must use conversion with the surrounding binder types. The equality
-- proof is neutral in all of these examples.
noncomputable def keep.{u} (α : Sort u) (x : α) : α := x
theorem compound.{u,v} (α : Sort u) (x : α) (f : α → α) (h : Same (f x) (f x))
    (β : Sort v) (b : β) (q : β → Prop) (hb : q b) :
    q (substitute α (f x) (f (keep α x)) (fun _ => β) b h) := hb
theorem proofEnds.{u} (p : Prop) (x y : p) (h : Same x y)
    (α : Sort u) (a : α) (q : α → Prop) (ha : q a) :
    q (substitute p x y (fun _ => α) a h) := ha
theorem acrossCompound.{u,v} (α : Sort u) (x : α) (f : α → α) (h : Across (f x) (f x))
    (β : Sort v) (b : β) (q : β → Prop) (hb : q b) :
    q (moveAcross α (keep (Sort u) α) (f x) (f (keep α x)) (fun _ _ => β) b h) := hb
theorem distinctApps.{u,v} (α : Sort u) (x y : α) (f : α → α) (h : Same (f x) (f y))
    (β : Sort v) (b : β) (q : β → Prop)
    (hz : q (substitute α (f x) (f y) (fun _ => β) b h)) (_hb : q b) :
    q (substitute α (f x) (f y) (fun _ => β) b h) := hz
theorem acrossApps.{u,v} (α : Sort u) (x y : α) (f : α → α) (h : Across (f x) (f y))
    (β : Sort v) (b : β) (q : β → Prop)
    (hz : q (moveAcross α α (f x) (f y) (fun _ _ => β) b h)) (_hb : q b) :
    q (moveAcross α α (f x) (f y) (fun _ _ => β) b h) := hz
end RelationTests
