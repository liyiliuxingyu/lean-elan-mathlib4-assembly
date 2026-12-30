-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace History

-- An unrelated zero/successor domain and two distinct orders over it.
-- A valid constructor from one order is still wrong for the other.
inductive Count where
  | start
  | next (n : Count)

inductive Walk (a : Count) : Count → Prop where
  | stop : Walk a a
  | more {b} : Walk a b → Walk a b.next

inductive Other (a : Count) : Count → Prop where
  | stay : Other a a
  | further {b} : Other a b → Other a b.next

inductive Climb (a : Nat) : Nat → Prop where
  | done : Climb a a
  | rise {b} : Climb a b → Climb a b.succ

theorem base {a : Count} {P : (b : Count) → Walk a b → Prop} :
    @Walk.below a P a (Walk.stop) :=
  Walk.below.stop

theorem advance {a b : Count} {P : (i : Count) → Walk a i → Prop}
    (h : Walk a b) (u : @Walk.below a P b h) (v : P b h) :
    @Walk.below a P b.next (Walk.more h) :=
  Walk.below.more h u v

theorem identity {a b : Count} {P : (i : Count) → Walk a i → Prop}
    (h : Walk a b) (u : @Walk.below a P b h) : @Walk.below a P b h := u

-- Exercise the erased recursor including the ninth de Bruijn variable.
theorem eliminate {a b : Count} {P : (i : Count) → Walk a i → Prop}
    (h : Walk a b) (u : @Walk.below a P b h) : Walk a b :=
  @Walk.below.rec a P (fun {i} _ _ => Walk a i)
    Walk.stop (fun {_} _ _ _ ih => Walk.more ih) b h u

theorem lift {a b : Count} (h : Walk a b) : Walk a b :=
  @Walk.brecOn a (fun i _ => Walk a i) b h (fun _ hi _ => hi)

theorem alternate {a b : Count} (h : Walk a b) : Walk a b := h

theorem second {a b : Count} (h : Other a b) : Other a b :=
  @Other.brecOn a (fun i _ => Other a i) b h (fun _ hi _ => hi)

theorem natBase (a : Nat) {P : (i : Nat) → Climb a i → Prop} :
    @Climb.below a P a (Climb.done) := Climb.below.done

theorem natWalk {a b : Nat} (h : Climb a b) : Climb a b :=
  @Climb.brecOn a (fun i _ => Climb a i) b h (fun _ hi _ => hi)

theorem order (n m k : Nat) (a : Nat.LE n m) (b : Nat.LE m k) : Nat.LE n k :=
  Nat.le_trans a b

theorem control (p : Prop) (v : p) : p := v

end History
