-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Indexed

inductive Event : Type where
  | enter (n : Nat)
  | leave (n : Nat)
inductive Entered : Event → Prop where
  | mk (n : Nat) : Entered (.enter n)
inductive Left : Event → Prop where
  | mk (n : Nat) : Left (.leave n)
inductive Pair : Event → Prop where
  | x (n : Nat) : Pair (.enter n)
  | y (n : Nat) : Pair (.leave n)
def put (n : Nat) : Event := .enter n
inductive Alias : Event → Prop where
  | mk (n : Nat) : Alias (put n)
inductive Advance : Event → Prop where
  | mk (n : Nat) : Advance (.enter n.succ)
inductive Different : Event → Prop where
  | mk (n : Nat) : Different (.enter n) → Different (.leave n)

theorem enter (x : Nat) : Entered (.enter x) := .mk x
theorem enterVia (x : Nat) : Entered (.enter x) := enter x
theorem leave (x : Nat) : Left (.leave x) := .mk x
theorem leaveVia (x : Nat) : Left (.leave x) := leave x
theorem hold (e : Event) (h : Entered e) : Entered e := h
theorem retain (e : Event) (h : Left e) : Left e := h
theorem enterCases (e : Event) (h : Entered e)
    (P : ∀ y, Entered y → Prop) (k : ∀ n, P (.enter n) (.mk n)) : P e h :=
  Entered.rec (motive := P) k h
theorem leaveCases (e : Event) (h : Left e)
    (P : ∀ y, Left y → Prop) (k : ∀ n, P (.leave n) (.mk n)) : P e h :=
  Left.rec (motive := P) k h
theorem enterElim (e : Event) (h : Entered e)
    (P : Prop) (k : Nat → P) : P :=
  Entered.rec (motive := fun _ _ => P) k h
theorem leaveElim (e : Event) (h : Left e)
    (P : Prop) (k : Nat → P) : P :=
  Left.rec (motive := fun _ _ => P) k h
theorem useBoth (x y : Nat) (k : Entered (.enter x) → Left (.leave y)) :
    Left (.leave y) := k (.mk x)
theorem multi (e : Event) (h : Pair e) : Pair e := h
theorem aliasTag (e : Event) (h : Alias e) : Alias e := h
theorem shifted (e : Event) (h : Advance e) : Advance e := h
theorem recursive (e : Event) (h : Different e) : Different e := h

end Indexed
