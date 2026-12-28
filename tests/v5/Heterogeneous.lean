-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Heterogeneous
universe u v w x

structure Binary.{r,s,t} (A : Type r) (B : Type s) (C : Type t) where
  run : A → B → C
class Action.{r,s,t} (A : Type r) (B : Type s) (C : outParam (Type t)) where
  act : A → B → C

structure Flip.{r,s,t} (A : Type r) (B : Type s) (C : Type t) where
  run : B → A → C
structure Other.{r,s,t} (A : Type r) (B : Type s) (C : Type t) where
  run : A → B → B
structure Two.{r,s,t} (A : Type r) (B : Type s) (C : Type t) where
  run : A → B → C
  tag : A

theorem apply (A : Type u) (B : Type v) (C : Type w) (f : A → B → C) (a : A) (b : B) :
    Eq (Binary.run (Binary.mk f) a b) (f a b) := rfl
theorem projection (A : Type u) (B : Type v) (C : Type w) (s : Binary A B C) (a : A) (b : B)
    (p : C → Prop) (h : ∀ c : C, p c) : p (s.run a b) := h (s.run a b)
theorem eta (A : Type u) (B : Type v) (C : Type w) (s : Binary A B C) :
    Eq (Binary.mk s.run) s := rfl
theorem cases (A : Type u) (B : Type v) (C : Type w) (s : Binary A B C)
    (P : Binary A B C → Prop) (f : ∀ g, P (Binary.mk g)) : P s :=
  Binary.rec (motive := P) f s
theorem beta (A : Type u) (B : Type v) (C : Type w) (g : A → B → C) :
    Eq (Binary.rec (motive := fun _ => A → B → C) (fun f => f) (Binary.mk g)) g := rfl
theorem same (A : Type u) (s : Binary A A A) :
    Eq (Binary.mk s.run) s := rfl
theorem levels (A : Type u) (B : Type v) (C : Type w) (D : Type x)
    (s : Binary A B C) (t : Binary A B D) (a : A) (b : B) :
    Eq (s.run a b) (s.run a b) → Eq (t.run a b) (t.run a b) := fun _ => rfl

theorem act (A : Type u) (B : Type v) (C : Type w) (f : A → B → C) (a : A) (b : B) :
    Eq (@Action.act A B C (Action.mk f) a b) (f a b) := rfl
theorem recAct (A : Type u) (B : Type v) (C : Type w) (s : Action A B C)
    (P : Action A B C → Prop) (f : ∀ g, P (Action.mk g)) : P s :=
  Action.rec (motive := P) f s
theorem etaAct (A : Type u) (B : Type v) (C : Type w) (s : Action A B C) :
    Eq (Action.mk (@Action.act A B C s)) s := rfl

theorem add (A : Type u) (B : Type v) (C : Type w) (f : A → B → C) (a : A) (b : B) :
    Eq (@HAdd.hAdd A B C (HAdd.mk f) a b) (f a b) := rfl
theorem mul (A : Type u) (B : Type v) (C : Type w) (s : HMul A B C) :
    Eq (HMul.mk (@HMul.hMul A B C s)) s := rfl
theorem power (A : Type u) (B : Type v) (C : Type w) (s : HPow A B C)
    (P : HPow A B C → Prop) (f : ∀ g, P (HPow.mk g)) : P s :=
  HPow.rec (motive := P) f s

theorem flipped (A : Type u) (B : Type v) (C : Type w) (s : Flip A B C) : Eq s s := rfl
theorem wrongCodomain (A : Type u) (B : Type v) (C : Type w) (s : Other A B C) : Eq s s := rfl
theorem extra (A : Type u) (B : Type v) (C : Type w) (s : Two A B C) : Eq s s := rfl

end Heterogeneous
