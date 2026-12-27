-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace NullaryTests
universe u v

set_option bootstrap.inductiveCheckResultingUniverse false in
inductive Zero : Sort u where
set_option bootstrap.inductiveCheckResultingUniverse false in
inductive One : Sort u where
  | star
set_option bootstrap.inductiveCheckResultingUniverse false in
inductive Twin : Sort u where
  | point
inductive Void : Type where
inductive Single : Type where
  | tip
inductive Other : Type where
  | top

-- This one has an actual recursive field and cannot use the nullary schema.
inductive Recursive : Type where
  | again : Recursive → Recursive

theorem eliminate (z : Zero.{u}) (p : Zero.{u} → Prop) : p z :=
  Zero.rec (motive := p) z
theorem impossible (z : Zero.{u}) (α : Sort v) (p : α → Prop) (h : ∀ a : α, p a) :
    p (Zero.rec (motive := fun _ => α) z) :=
  h _
theorem derives (z : Zero.{0}) (p : Prop) : p := Zero.rec (motive := fun _ => p) z
theorem dependent (x : One.{u}) (p : One.{u} → Prop) (h : p One.star) : p x :=
  One.rec (motive := p) h x
theorem parallel (x : Twin.{u}) (p : Twin.{u} → Prop) (h : p Twin.point) : p x :=
  Twin.rec (motive := p) h x
theorem atProp : One.{0} := One.star
theorem data (α : Sort v) (a : α) (p : α → Prop) (h : p a) :
    p (One.rec (motive := fun _ => α) a One.star.{u}) := h
theorem nested (α : Sort v) (a : α) (p : α → Prop) (h : p a) :
    p (One.rec (motive := fun _ => α) a
      (Twin.rec (motive := fun _ => One.{u}) One.star Twin.point.{v})) := h
theorem beta (α : Sort v) (a : α) (p : α → Prop) (h : p a) :
    p (One.rec (motive := fun _ => α) a ((fun x => x) One.star.{u})) := h
theorem twoLevels (x : One.{u}) (y : One.{v}) (p : One.{u} → One.{v} → Prop)
    (h : p One.star One.star) : p x y :=
  One.rec (motive := fun a => p a y)
    (One.rec (motive := p One.star) h y) x
theorem monoVoid (x : Void) (p : Void → Prop) : p x :=
  Void.rec (motive := p) x
theorem mono (x : Single) (p : Single → Prop) (h : p Single.tip) : p x :=
  Single.rec (motive := p) h x
theorem alt (x : Other) (p : Other → Prop) (h : p Other.top) : p x :=
  Other.rec (motive := p) h x
theorem concrete (α : Sort u) (a : α) (p : α → Prop) (h : p a) :
    p (Single.rec (motive := fun _ => α) a Single.tip) := h
theorem stuck (α : Sort u) (a : α) (p : α → Prop) (x : Single)
    (h : p (Single.rec (motive := fun _ => α) a x)) :
    p (Single.rec (motive := fun _ => α) a x) := h
-- No eliminators here. Conversion must compare the actual unit types.
theorem unitEta (x : One.{u}) (p : One.{u} → Prop) (h : p One.star) : p x := h
theorem unitReverse (x : One.{u}) (p : One.{u} → Prop) (h : p x) : p One.star := h
theorem bothVars (x y : One.{u}) (p : One.{u} → Prop) (h : p x) : p y := h
theorem monoEta (x : Single) (p : Single → Prop) (h : p x) : p Single.tip := h
theorem etaArrow (α : Sort v) (f : α → One.{u}) (p : (α → One.{u}) → Prop)
    (h : p (fun _ => One.star)) : p f := h
theorem levelsEta (x : One.{u}) (y : One.{v}) (p : One.{u} → One.{v} → Prop)
    (h : p x y) : p One.star One.star := h
theorem emptyVars (x y : Zero.{1}) (p : Zero.{1} → Prop) (hx : p x) (_hy : p y) : p x := hx
theorem emptyOther (x y : Zero.{1}) (p : Zero.{1} → Prop) (_hx : p x) (hy : p y) : p y := hy
theorem voidVars (x y : Void) (p : Void → Prop) (hx : p x) (_hy : p y) : p x := hx
theorem voidOther (x y : Void) (p : Void → Prop) (_hx : p x) (hy : p y) : p y := hy
theorem unsupportedRec (p : Recursive → Prop) (h : ∀ x, p x) (r : Recursive) :
    p (Recursive.again r) := h _

end NullaryTests
