-- SPDX-License-Identifier: Apache-2.0
module
prelude
public import Init.Prelude
@[expose] public section
set_option autoImplicit false

namespace Rigid
universe u v

def identity (A : Sort u) (a : A) : A := a
def wrap (A : Sort u) (a : A) : A := identity A a
def other (A : Sort u) (a : A) : A := a

def sortA (_A : Sort u) (_B : Sort v) : Sort (u+1) := Sort u
def sortB (_A : Sort u) (_B : Sort v) : Sort (v+1) := Sort v

theorem both (A : Sort u) (a : A) (B : Sort v) (b : B)
    (h : ∀ x : A, ∀ y : B, Eq x a → Eq y b → Prop)
    (p : h a b rfl rfl) : h (wrap A a) (wrap B b) rfl rfl := p

theorem generic (A : Sort u) : Eq (sortA A A) (Sort u) := rfl
theorem order (A : Sort u) (B : Sort v) :
    Eq (sortA A B) (Sort u) → Eq (sortA B A) (Sort v) := fun _ => rfl

theorem same (A : Sort u) (a : A) : Eq (wrap A a) a := rfl
theorem copied (A : Sort u) (a : A) : Eq (wrap A a) a := same A a
theorem copiedAgain (A : Sort u) (a : A) : Eq (wrap A a) a := same A a
theorem wrongTarget (A : Sort u) (a b : A) (h : Eq a b) : Eq a b := h

-- A linear chain in the input graph. Rechecking both passes independently
-- down the entire chain would visit an exponential number of dependencies.
def link0 (A : Sort u) (a : A) : A := a
def link1 (A : Sort u) (a : A) : A := link0 A a
def link2 (A : Sort u) (a : A) : A := link1 A a
def link3 (A : Sort u) (a : A) : A := link2 A a
def link4 (A : Sort u) (a : A) : A := link3 A a
def link5 (A : Sort u) (a : A) : A := link4 A a
def link6 (A : Sort u) (a : A) : A := link5 A a
def link7 (A : Sort u) (a : A) : A := link6 A a
def link8 (A : Sort u) (a : A) : A := link7 A a
def link9 (A : Sort u) (a : A) : A := link8 A a
def link10 (A : Sort u) (a : A) : A := link9 A a
def link11 (A : Sort u) (a : A) : A := link10 A a
def link12 (A : Sort u) (a : A) : A := link11 A a
def link13 (A : Sort u) (a : A) : A := link12 A a
def link14 (A : Sort u) (a : A) : A := link13 A a
def link15 (A : Sort u) (a : A) : A := link14 A a
def link16 (A : Sort u) (a : A) : A := link15 A a
def link17 (A : Sort u) (a : A) : A := link16 A a
def link18 (A : Sort u) (a : A) : A := link17 A a
def link19 (A : Sort u) (a : A) : A := link18 A a
def link20 (A : Sort u) (a : A) : A := link19 A a
def link21 (A : Sort u) (a : A) : A := link20 A a
def link22 (A : Sort u) (a : A) : A := link21 A a
def link23 (A : Sort u) (a : A) : A := link22 A a
def link24 (A : Sort u) (a : A) : A := link23 A a
def link25 (A : Sort u) (a : A) : A := link24 A a
def link26 (A : Sort u) (a : A) : A := link25 A a
def link27 (A : Sort u) (a : A) : A := link26 A a
def link28 (A : Sort u) (a : A) : A := link27 A a
def link29 (A : Sort u) (a : A) : A := link28 A a
def link30 (A : Sort u) (a : A) : A := link29 A a
def link31 (A : Sort u) (a : A) : A := link30 A a

theorem long (A : Sort u) (a : A) : Eq (link14 A a) a := rfl
theorem limitOk (A : Sort u) (a : A) : Eq (link30 A a) a := rfl
theorem over (A : Sort u) (a : A) : Eq (link31 A a) a := rfl
theorem afterShort (A : Sort u) (a : A) :
    Eq (link4 A a) a → Eq (link31 A a) a := fun _ => rfl

end Rigid
