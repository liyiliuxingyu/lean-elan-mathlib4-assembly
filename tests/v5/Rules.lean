-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Telescope
@[expose] public section
set_option autoImplicit false
namespace Rules
open Telescope
universe u v

theorem simple (p : Prop) (x : p) : p := x

theorem first {A : Type u} (x : Choice A) :
    Eq (Choice.rec (motive := fun _ => A) (fun a _ _ => a) x) x.first :=
  Eq.refl x.first

theorem fixed {A : Type u} (x : Choice A) :
    Eq (x.next x.first) x.first :=
  Choice.rec (motive := fun s => Eq (s.next s.first) s.first) (fun _ _ h => h) x

theorem packed (x : Pack) : x.F x.point :=
  Pack.rec (motive := fun s => s.F s.point) (fun _ _ _ h => h) x

theorem family {A : Type u} {B : A → Type v} (x : Family A B) :
    x.test x.b :=
  Family.rec (motive := fun s => s.test s.b) (fun _ _ _ h => h) x

theorem plain (x : Plain) : x.pred :=
  Plain.rec (motive := fun s => s.pred) (fun _ p => p) x

theorem guarded {A : Type u} (x : A) (p : A → Prop) (w : Guard A x p) : p x :=
  Guard.rec (motive := fun _ => p x) (fun h _ => h) w

theorem nested {A : Type u} (s : Outer A) :
    Eq (s.inner.next s.inner.first) s.inner.first :=
  Outer.rec (motive := fun a => Eq (a.inner.next a.inner.first) a.inner.first)
    (fun a _ => Choice.rec (motive := fun t => Eq (t.next t.first) t.first)
        (fun _ _ h => h) a) s

theorem last {A : Type u} (t : Wide A) :
    Eq (Wide.rec (motive := fun _ => A) (fun _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ y => y) t) t.f15 :=
  Eq.refl t.f15

theorem pair {A : Type u} {B : Type v} (a : Choice A) (b : Choice B) :
    And (Eq (a.next a.first) a.first) (Eq (b.next b.first) b.first) :=
  And.intro (fixed a) (fixed b)

theorem known {A : Type u} (x y : A) :
    Eq (Twin.rec (motive := fun _ => A) (fun _ b => b) (Twin.mk x y)) y :=
  Eq.refl y

theorem swapped {A : Type u} (s : Twin A) :
    Eq (Twin.rec (motive := fun _ => A) (fun a _ => a) s) s.x := Eq.refl s.x

theorem twice {A : Type u} (x y : Choice A) :
    And (Eq (x.next x.first) x.first) (Eq (y.next y.first) y.first) :=
  And.intro
    (Choice.rec (motive := fun s => Eq (s.next s.first) s.first) (fun _ _ h => h) x)
    (Choice.rec (motive := fun s => Eq (s.next s.first) s.first) (fun _ _ h => h) y)

theorem proofArg {p q : Prop} (s : And p q) : p :=
  And.rec (motive := fun _ => p) (fun a _ => a) s

theorem dependent {p q : Prop} (s : And p q) :
    Eq (And.intro s.left s.right) s :=
  And.rec (motive := fun t => Eq (And.intro t.left t.right) t) (fun a b => Eq.refl (And.intro a b)) s

theorem fin {n : Nat} (z : Fin n) :
    Eq (Fin.rec (motive := fun _ => Nat) (fun a _ => a) z) z.val :=
  Eq.refl z.val

theorem bits {n : Nat} (x : BitVec n) :
    Eq (BitVec.rec (motive := fun _ => Fin (HPow.hPow 2 n)) (fun a => a) x) x.toFin :=
  Eq.refl x.toFin

theorem direct {A : Type u} (s : Twin A) :
    Eq (Twin.casesOn (motive := fun _ => A) s (fun _ b => b)) s.y :=
  Eq.refl s.y

theorem sortCase (x : Choice Prop) :
    Eq (Choice.rec (motive := fun _ => Prop) (fun a _ _ => a) x) x.first :=
  Eq.refl x.first

theorem concrete {A : Type u} (p : Twin A) :
    Eq (Twin.rec (motive := fun _ => A) (fun _ b => b) p) p.y :=
  Eq.refl p.y

theorem product {A : Type u} {B : Type v} (z : Prod A B) :
    Eq (Prod.rec (motive := fun _ => A) (fun a _ => a) z) z.fst :=
  Eq.refl z.fst

theorem sub {A : Type u} {p : A → Prop} (z : Subtype p) : p z.val :=
  Subtype.rec (motive := fun s => p s.val) (fun _ h => h) z

theorem primitive {A : Sort u} {B : Sort v} (z : PProd A B) :
    Eq (PProd.rec (motive := fun _ => B) (fun _ b => b) z) z.snd :=
  Eq.refl z.snd

end Rules
#print axioms Rules.bits
#print axioms Rules.concrete
#print axioms Rules.dependent
#print axioms Rules.direct
#print axioms Rules.family
#print axioms Rules.fin
#print axioms Rules.first
#print axioms Rules.fixed
#print axioms Rules.guarded
#print axioms Rules.known
#print axioms Rules.last
#print axioms Rules.nested
#print axioms Rules.packed
#print axioms Rules.pair
#print axioms Rules.plain
#print axioms Rules.primitive
#print axioms Rules.product
#print axioms Rules.proofArg
#print axioms Rules.simple
#print axioms Rules.sortCase
#print axioms Rules.sub
#print axioms Rules.swapped
#print axioms Rules.twice
