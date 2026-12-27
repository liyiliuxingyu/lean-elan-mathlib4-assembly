-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace AlternativeTests
universe u

inductive Axis : Type where
  | west
  | center
  | east
inductive Shade : Type where
  | red
  | green
  | blue
inductive Bit : Type where
  | low
  | high
inductive Count : Type where
  | zero
  | next (n : Count)
inductive Signed : Type where
  | pos (n : Count)
  | neg (n : Count)
inductive Other : Type where
  | pos (n : Count)
  | neg (n : Count)
inductive Either : Type where
  | left (v : Axis)
  | right (v : Axis)
structure Compare (A : Type u) where
  cmp : A → A → Axis

inductive Four : Type where
  | a
  | b
  | c
  | d
inductive Odd : Type where
  | a
  | b
  | c (v : Bit)
inductive Mixed : Type where
  | a (n : Count)
  | b (v : Bit)
inductive Missing : Type where
  | a (n : Count)
  | b
inductive Repeated : Type where
  | a (i j : Count)
  | b (i : Count)
inductive Recursive : Type where
  | a (v : Bit)
  | b (t : Recursive)
axiom Hidden : Type
inductive Unknown : Type where
  | a (n : Hidden)
  | b (n : Hidden)

noncomputable def choose (A : Sort u) (a b c : A) (s : Axis) : A :=
  Axis.rec (motive := fun _ => A) a b c s
noncomputable def visit (A : Sort u) (f g : Count → A) (s : Signed) : A :=
  Signed.rec (motive := fun _ => A) f g s

theorem axis (p : Axis → Prop) (x : Axis) (a : p Axis.west) (b : p Axis.center)
    (c : p Axis.east) : p x := Axis.rec (motive := p) a b c x
theorem shade (p : Shade → Prop) (x : Shade) (a : p Shade.red) (b : p Shade.green)
    (c : p Shade.blue) : p x := Shade.rec (motive := p) a b c x
theorem west (A : Sort u) (a b c : A) (p : A → Prop) (ha : p a) (_hb : p b) (_hc : p c) :
    p (choose A a b c Axis.west) := ha
theorem center (A : Sort u) (a b c : A) (p : A → Prop) (_ha : p a) (hb : p b) (_hc : p c) :
    p (choose A a b c Axis.center) := hb
theorem east (A : Sort u) (a b c : A) (p : A → Prop) (_ha : p a) (_hb : p b) (hc : p c) :
    p (choose A a b c Axis.east) := hc
theorem neutral (A : Sort u) (a b c : A) (x : Axis) (p : A → Prop)
    (h : p (choose A a b c x)) (_ha : p a) (_hb : p b) (_hc : p c) : p (choose A a b c x) := h
theorem nested (A : Sort u) (a b c : A) (p : A → Prop) (h : p b) :
    p (choose A a b c (choose Axis Axis.east Axis.west Axis.center Axis.east)) := h
theorem decide (p q r : Prop) (h : q) : choose Prop p q r Axis.center := h
theorem compose (p : Axis → Prop) (h : p Axis.east) :
    p (Shade.rec (motive := fun _ => Axis) Axis.center Axis.east Axis.west Shade.green) := h
theorem useCmp (A : Type u) (s : Compare A) (x y : A) (p : Axis → Prop) (h : ∀ z, p z) :
    p (s.cmp x y) := h (s.cmp x y)
theorem cmpBeta (A : Type u) (x y : A) (p : Axis → Prop) (h : p Axis.center) :
    p ((Compare.mk (fun _ _ => Axis.center)).cmp x y) := h
theorem cmpRec (A : Type u) (s : Compare A) (p : Compare A → Prop)
    (h : ∀ f, p (Compare.mk f)) : p s := Compare.rec (motive := p) h s

theorem signed (p : Signed → Prop) (s : Signed) (f : ∀ n, p (Signed.pos n))
    (g : ∀ n, p (Signed.neg n)) : p s := Signed.rec (motive := p) f g s
theorem other (p : Other → Prop) (s : Other) (f : ∀ n, p (Other.pos n))
    (g : ∀ n, p (Other.neg n)) : p s := Other.rec (motive := p) f g s
theorem either (p : Either → Prop) (s : Either) (f : ∀ v, p (Either.left v))
    (g : ∀ v, p (Either.right v)) : p s := Either.rec (motive := p) f g s
theorem pos (A : Sort u) (f g : Count → A) (n : Count) (p : A → Prop)
    (a : p (f n)) (_b : p (g n)) : p (visit A f g (Signed.pos n)) := a
theorem neg (A : Sort u) (f g : Count → A) (n : Count) (p : A → Prop)
    (_a : p (f n)) (b : p (g n)) : p (visit A f g (Signed.neg n)) := b
theorem neutralSigned (A : Sort u) (f g : Count → A) (s : Signed) (n : Count) (p : A → Prop)
    (h : p (visit A f g s)) (_ha : p (f n)) (_hb : p (g n)) : p (visit A f g s) := h
theorem carry (p : Count → Prop) (n : Count) (h : p (Count.next n)) :
    p (visit Count (fun x => x) Count.next (Signed.neg n)) := h
theorem countZero (p : Count → Prop) (h : p Count.zero) :
    p (visit Count (fun x => x) Count.next (Signed.pos Count.zero)) := h
theorem useBoth (p : Count → Prop) (n : Count) (h : p (Count.next n)) :
    p (visit Count Count.next (fun x => x)
      (choose Signed (Signed.neg n) (Signed.pos n) (Signed.neg n) Axis.center)) := h
theorem usePayload (p : Axis → Prop) (h : p Axis.east) :
    p (Either.rec (motive := fun _ => Axis) (fun _ => Axis.west)
      (fun x => x) (Either.right Axis.east)) := h
theorem underBinder (p : Count → Prop) (n : Count) (h : p n) :
    p (visit (Count → Count) (fun a _ => a) (fun _ b => b) (Signed.pos n) Count.zero) := h
theorem functional (p : Count → Prop) (n : Count) (h : p (Count.next n)) :
    p (choose (Count → Count) (fun x => x) (fun _ => Count.zero) Count.next Axis.east n) := h
theorem rejectFour (x : Four) (p : Four → Prop) (h : p x) : p x := h
theorem rejectOdd (x : Odd) (p : Odd → Prop) (h : p x) : p x := h
theorem rejectMixed (x : Mixed) (p : Mixed → Prop) (h : p x) : p x := h
theorem rejectMissing (x : Missing) (p : Missing → Prop) (h : p x) : p x := h
theorem rejectRepeated (x : Repeated) (p : Repeated → Prop) (h : p x) : p x := h
theorem rejectRecursive (x : Recursive) (p : Recursive → Prop) (h : p x) : p x := h
theorem rejectUnknown (x : Unknown) (p : Unknown → Prop) (h : p x) : p x := h
end AlternativeTests
