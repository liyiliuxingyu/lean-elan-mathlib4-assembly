-- Closed universes and an impredicative proposition.
example : Type := Prop
example : Type 1 := Type
example : Sort 16 := Sort 15
example : Prop := ∀ (A : Type 2) (p : A → Prop) (x : A), p x → p x

-- Typed lambda binders, a dependent arrow, and an implicit anonymous
-- binder introduced by each unlabelled arrow.
example : ∀ (A : Type), A → A := fun (B : Type) (x : B) => x
example : forall p : Prop, p -> p := fun p : Prop => fun h : p => h
example : (A : Type) → (B : A → Type) → (x : A) → B x → B x :=
  λ (T : Type) (F : T → Type) (a : T) (v : F a) ↦ v

-- Declaration telescopes and dependent application under a binder.
example (A : Type) (F : A → Type) (x : A) (v : F x) : F x :=
  (fun (y : A) (z : F y) => z) x v

example (A : Type) (P : A → Prop) (h : ∀ (x : A), P x) (u : A) : P u := h u

-- Earlier names are visible on the right side of a nonrecursive let.
example (p : Prop) (h : p) : p :=
  let Alias : Prop := p; let h : Alias := h; (fun (x : Alias) => x) h

example (A : Type) (x : A) : (fun (T : Type) => T) A := x

def nativeClosedSelector (A : Type) (B : Type) (x : A) (_ : B) : A := x

-- Transparent same-file definitions in a type, a proof and an application.
def nativeBase : Type := Prop
def nativeCopy : Type := nativeBase
def nativePropId (p : nativeCopy) (hp : p) : p := hp
example (p : Prop) (hp : p) : p := nativePropId p hp
def nativeIdentity (A : Type) (x : A) : A := x
def nativeTwice (A : Type) (x : A) : A := nativeIdentity A (nativeIdentity A x)
example (A : Type) (x : A) : A := nativeTwice A x
example (p : Prop) (nativeBase : p) : p := nativeBase
example (p : Prop) (h : p) : p := let nativeBase : p := h; nativeBase
example (p : Type) (q : Type) (hp : p) (hq : q) : p :=
  nativeClosedSelector p q hp hq
