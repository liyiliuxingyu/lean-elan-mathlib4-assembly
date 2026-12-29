-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Shared
universe u v

def first (A : Sort u) (a _b : A) : A := a
def other (A : Sort u) (_a b : A) : A := b
-- Every level uses the previous checked definition twice. Reduction picks
-- the first argument, but both have to type check.
def step0 (A : Sort u) (a : A) : A := a
def step1 (A : Sort u) (a : A) : A := first A (step0 A a) (step0 A a)
def step2 (A : Sort u) (a : A) : A := first A (step1 A a) (step1 A a)
def step3 (A : Sort u) (a : A) : A := first A (step2 A a) (step2 A a)
def step4 (A : Sort u) (a : A) : A := first A (step3 A a) (step3 A a)
def step5 (A : Sort u) (a : A) : A := first A (step4 A a) (step4 A a)
def step6 (A : Sort u) (a : A) : A := first A (step5 A a) (step5 A a)
def step7 (A : Sort u) (a : A) : A := first A (step6 A a) (step6 A a)
def step8 (A : Sort u) (a : A) : A := first A (step7 A a) (step7 A a)
def step9 (A : Sort u) (a : A) : A := first A (step8 A a) (step8 A a)
def step10 (A : Sort u) (a : A) : A := first A (step9 A a) (step9 A a)

theorem depth2 (A : Sort u) (a : A) : Eq (step2 A a) a := rfl
theorem depth5 (A : Sort u) (a : A) : Eq (step5 A a) a := rfl
theorem depth7 (A : Sort u) (a : A) : Eq (step7 A a) a := rfl
theorem depth8 (A : Sort u) (a : A) : Eq (step8 A a) a := rfl
theorem depth9 (A : Sort u) (a : A) : Eq (step9 A a) a := rfl
theorem depth10 (A : Sort u) (a : A) : Eq (step10 A a) a := rfl

-- The same saved level list in together is decoded once at u,v and
-- again at v,u. Sharing between these calls would give the wrong sort.
def domain (_a : Sort u) (_b : Sort v) : Sort (u+1) := Sort u
def swapped (_a : Sort u) (_b : Sort v) : Sort (v+1) := Sort v
def together (A : Sort u) (B : Sort v) : Sort (u+1) := domain A B

theorem flip (A : Sort u) (B : Sort v) :
    Eq (together A B) (Sort u) → Eq (together A B) (Sort u) →
    Eq (together B A) (Sort v) → Eq (together B A) (Sort v) := fun _ _ h => h

theorem specific (A : Sort u) : Eq (together A A) (Sort u) := rfl
theorem useSame (A : Sort u) : Eq (together A A) (Sort u) := specific A
theorem wrongTarget (A : Sort u) (a b : A) (h : Eq a b) : Eq a b := h
-- These two applications of depth2 need their own global constant keys.
theorem repeated (A : Sort u) (a : A)
    (f : Eq a a → Eq a a → Eq a a) : Eq a a := f (depth2 A a) (depth2 A a)
theorem mixed (A : Sort u) (a : A) (B : Sort v) (b : B)
    (f : Eq a a → Eq b b → Eq a a → Eq b b → Eq a a) :
    Eq a a := f (depth2 A a) (depth2 B b) (depth2 A a) (depth2 B b)
theorem distinct (A : Sort u) (a b : A) : Eq (first A a b) a := rfl
end Shared
