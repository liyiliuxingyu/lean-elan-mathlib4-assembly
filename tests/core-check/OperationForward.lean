-- SPDX-License-Identifier: Apache-2.0
prelude
import OperationTests
set_option autoImplicit false
open OperationTests
universe u

structure ImportedCompare (A : Type u) where
  run : A → A → Flag
structure ImportedWrap (A : Type u) where
  items : Seq A

theorem acrossCompare (A : Type u) (c : ImportedCompare A) (x y : A)
    (p : Flag → Prop) (h : ∀ z, p z) : p (c.run x y) := h (c.run x y)
theorem acrossWrap (A : Type u) (z : ImportedWrap A) (p : ImportedWrap A → Prop)
    (h : ∀ a, p (ImportedWrap.mk a)) : p z := ImportedWrap.rec (motive := p) h z
theorem acrossItems (A : Type u) (z : Wrap A) (p : Seq A → Prop) (h : p z.items) :
    p (Wrap.rec (motive := fun _ => Seq A) (fun xs => xs) z) :=
  OperationTests.wrapNeutral A z p h

theorem acrossPoint (A : Type u) (z : Point A) (p : A → Prop) (h : ∀ x, p x) :
    p z.get := OperationTests.get A z p h
theorem acrossUnary (A : Type u) (m : Unary A) (x : A) (p : A → Prop) (h : ∀ y, p y) :
    p (m.run x) := h (m.run x)
theorem acrossBinary (A : Type u) (z : Binary A) (x y : A) (p : A → Prop) (h : p (z.run x y)) :
    p (Binary.rec (motive := fun _ => A) (fun f => f x y) z) :=
  OperationTests.neutral A z x y p h
theorem acrossPred (A : Type u) (z : Pred A) (x : A) (h : ∀ a, z.test a) :
    z.test x := OperationTests.usePred A z x h
theorem acrossRel (A : Type u) (z : Rel A) (x y : A) (h : z.test x y) :
    Rel.rec (motive := fun _ => Prop) (fun f => f x y) z := h
theorem acrossDefault (p : Prop) (z : Default p) : p := z.get
