-- SPDX-License-Identifier: Apache-2.0
prelude
import DualTests
set_option autoImplicit false
open DualTests
universe u v

class Foreign (A : outParam (Type u)) (B : Type v) where
  mem : B → A → Prop

theorem foreignUse (A : Type u) (B : Type v) (s : Foreign A B) (x : A) (y : B)
    (h : ∀ b a, @Foreign.mem A B s b a) : @Foreign.mem A B s y x := h y x
theorem foreignRec (A : Type u) (B : Type v) (z : Foreign A B) (p : Foreign A B → Prop)
    (h : ∀ a, p (Foreign.mk a)) : p z := Foreign.rec (motive := p) h z
theorem acrossAct (A : Type u) (B : Type v) (r : Act A B) (a : A) (b : B)
    (p : B → Prop) (h : ∀ y, p y) : p (r.act a b) := useAct A B r a b p h
theorem acrossMem (A : Type u) (B : Type v) (s : Member A B) (p : Member A B → Prop)
    (h : p (Member.mk (@Member.mem A B s))) : p s := memEta A B s p h
theorem acrossCast (A : Sort u) (B : Sort v) (r : Cast A B) (a : A)
    (p : B → Prop) (h : ∀ b, p b) : p (@Cast.cast A B r a) := useCast A B r a p h
theorem acrossMap (A : Type u) (B : Type v) (m : Map A B) (n : Map B A) (a : A)
    (p : A → Prop) (h : ∀ x, p x) : p (n.run (m.run a)) := twice A B m n a p h
