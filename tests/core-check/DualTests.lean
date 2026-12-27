-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
universe u v
@[reducible] def outParam (A : Sort u) : Sort u := A
@[reducible] def semiOutParam (A : Sort u) : Sort u := A

namespace DualTests

structure Has.{r,s} (A : Type r) (B : Type s) where
  test : B → A → Prop
structure Rel.{r,s} (A : Type r) (B : Type s) where
  test : A → B → Prop
structure Act.{r,s} (A : Type r) (B : Type s) where
  act : A → B → B
structure Pow.{r,s} (A : Type r) (B : Type s) where
  pow : A → B → A
structure Map.{r,s} (A : Type r) (B : Type s) where
  run : A → B
class Member.{r,s} (A : outParam (Type r)) (B : Type s) where
  mem : B → A → Prop
class Cast.{r,s} (A : semiOutParam (Sort r)) (B : Sort s) : Sort (max (max 1 r) s) where
  cast : A → B
class Out.{r,s} (A : Sort r) (B : outParam (Sort s)) : Sort (max 1 r s) where
  cast : A → B
structure Fn.{r,s} (A : Sort r) (B : Sort s) : Sort (max 1 r s) where
  run : A → B

structure Twin.{r,s} (A : Type r) (B : Type s) where
  run : A → B
structure Pair.{r,s} (A : Type r) (B : Type s) where
  a : A
  b : B
structure High.{r,s} (A : Type r) (B : Type s) : Type (max r s + 1) where
  op : A → B
structure Extra.{r,s} (A : Type r) (B : Type s) where
  op : A → B
  b : B
structure Reverse.{r,s} (A : Type r) (B : Type s) where
  op : B → A
structure Higher.{r,s} (A : Type r) (B : Type s) where
  op : (A → B) → B

theorem useHas (A : Type u) (B : Type v) (s : Has A B) (a : A) (b : B)
    (h : ∀ y x, s.test y x) : s.test b a := h b a
theorem useRel (A : Type u) (B : Type v) (r : Rel A B) (a : A) (b : B)
    (h : ∀ x y, r.test x y) : r.test a b := h a b
theorem useAct (A : Type u) (B : Type v) (r : Act A B) (a : A) (b : B)
    (p : B → Prop) (h : ∀ y, p y) : p (r.act a b) := h (r.act a b)
theorem usePow (A : Type u) (B : Type v) (r : Pow A B) (a : A) (b : B)
    (p : A → Prop) (h : ∀ x, p x) : p (r.pow a b) := h (r.pow a b)
theorem useMap (A : Type u) (B : Type v) (r : Map A B) (a : A)
    (p : B → Prop) (h : ∀ b, p b) : p (r.run a) := h (r.run a)
theorem useMember (A : Type u) (B : Type v) (r : Member A B) (a : A) (b : B)
    (h : ∀ y x, @Member.mem A B r y x) : @Member.mem A B r b a := h b a
theorem useCast (A : Sort u) (B : Sort v) (r : Cast A B) (a : A)
    (p : B → Prop) (h : ∀ b, p b) : p (@Cast.cast A B r a) := h (@Cast.cast A B r a)
theorem useOut (A : Sort u) (B : Sort v) (r : Out A B) (a : A)
    (p : B → Prop) (h : ∀ b, p b) : p (@Out.cast A B r a) := h (@Out.cast A B r a)
theorem useFn (A : Sort u) (B : Sort v) (r : Fn A B) (a : A)
    (p : B → Prop) (h : ∀ b, p b) : p (r.run a) := h (r.run a)
theorem propCast (p q : Prop) (r : Cast p q) (h : p) : q := @Cast.cast p q r h
theorem propOut (p q : Prop) (r : Out p q) (h : p) : q := @Out.cast p q r h
theorem propFn (p q : Prop) (r : Fn p q) (h : p) : q := r.run h
theorem actBeta (A : Type u) (B : Type v) (x : A) (y : B) (p : B → Prop) (h : p y) :
    p ((Act.mk (fun _ b => b)).act x y) := h
theorem powBeta (A : Type u) (B : Type v) (x : A) (y : B) (p : A → Prop) (h : p x) :
    p ((Pow.mk (fun a _ => a)).pow x y) := h
theorem memBeta (A : Type u) (B : Type v) (x : A) (y : B) (p : A → B → Prop) (h : p x y) :
    @Member.mem A B (Member.mk (fun b a => p a b)) y x := h
theorem mapEta (A : Type u) (B : Type v) (m : Map A B) (p : Map A B → Prop) (h : p m) :
    p (Map.mk m.run) := h
theorem distinctMaps (A : Type u) (B : Type v) (m n : Map A B) (p : Map A B → Map A B → Prop)
    (h : p (Map.mk m.run) n) : p m n := h
theorem memEta (A : Type u) (B : Type v) (s : Member A B) (p : Member A B → Prop)
    (h : p (Member.mk (@Member.mem A B s))) : p s := h
theorem twice (A : Type u) (B : Type v) (m : Map A B) (n : Map B A) (a : A)
    (p : A → Prop) (h : ∀ x, p x) : p (n.run (m.run a)) := h (n.run (m.run a))
theorem sameLevel (A B : Type u) (m : Map A B) (n : Map B A) (a : A)
    (p : A → Prop) (h : ∀ x, p x) : p (n.run (m.run a)) := h (n.run (m.run a))
theorem underBinder (A : Type u) (B : Type v) (r : Act A (A → B)) (x : A) (f : A → B)
    (p : B → Prop) (h : ∀ b, p b) : p (r.act x f x) := h (r.act x f x)
theorem distinct (A : Type u) (B : Type v) (m : Map A B) (n : Twin A B) (a : A)
    (p : B → B → Prop) (h : ∀ x y, p x y) : p (m.run a) (n.run a) := h (m.run a) (n.run a)
theorem product (A : Type u) (B : Type v) (z : Pair A B) (p : A → B → Prop)
    (h : ∀ x y, p x y) : p z.a z.b := h z.a z.b
theorem recHas (A : Type u) (B : Type v) (z : Has A B) (p : Has A B → Prop)
    (h : ∀ a, p (Has.mk a)) : p z := Has.rec (motive := p) h z
theorem recRel (A : Type u) (B : Type v) (z : Rel A B) (p : Rel A B → Prop)
    (h : ∀ a, p (Rel.mk a)) : p z := Rel.rec (motive := p) h z
theorem recAct (A : Type u) (B : Type v) (z : Act A B) (p : Act A B → Prop)
    (h : ∀ a, p (Act.mk a)) : p z := Act.rec (motive := p) h z
theorem recPow (A : Type u) (B : Type v) (z : Pow A B) (p : Pow A B → Prop)
    (h : ∀ a, p (Pow.mk a)) : p z := Pow.rec (motive := p) h z
theorem recMap (A : Type u) (B : Type v) (z : Map A B) (p : Map A B → Prop)
    (h : ∀ a, p (Map.mk a)) : p z := Map.rec (motive := p) h z
theorem recMember (A : Type u) (B : Type v) (z : Member A B) (p : Member A B → Prop)
    (h : ∀ a, p (Member.mk a)) : p z := Member.rec (motive := p) h z
theorem recCast (A : Sort u) (B : Sort v) (z : Cast A B) (p : Cast A B → Prop)
    (h : ∀ a, p (Cast.mk a)) : p z := Cast.rec (motive := p) h z
theorem recOut (A : Sort u) (B : Sort v) (z : Out A B) (p : Out A B → Prop)
    (h : ∀ a, p (Out.mk a)) : p z := Out.rec (motive := p) h z
theorem recFn (A : Sort u) (B : Sort v) (z : Fn A B) (p : Fn A B → Prop)
    (h : ∀ a, p (Fn.mk a)) : p z := Fn.rec (motive := p) h z
theorem neutral (A : Type u) (B : Type v) (s : Member A B) (p : (B → A → Prop) → Prop)
    (h : p (@Member.mem A B s)) :
    p (Member.rec (motive := fun _ => B → A → Prop) (fun f => f) s) := h
theorem computed (A : Type u) (B : Type v) (f : A → B → A) (p : (A → B → A) → Prop)
    (h : p f) : p (Pow.rec (motive := fun _ => A → B → A) (fun g => g) (Pow.mk f)) := h
theorem high (A : Type u) (B : Type v) (z : High A B) (p : High A B → Prop) (h : p z) : p z := h
theorem extra (A : Type u) (B : Type v) (z : Extra A B) (p : Extra A B → Prop) (h : p z) : p z := h
theorem reverse (A : Type u) (B : Type v) (z : Reverse A B) (p : Reverse A B → Prop) (h : p z) : p z := h
theorem higher (A : Type u) (B : Type v) (z : Higher A B) (p : Higher A B → Prop) (h : p z) : p z := h
end DualTests
