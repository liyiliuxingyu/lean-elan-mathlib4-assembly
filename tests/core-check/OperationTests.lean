-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace OperationTests
universe u v

structure Default (A : Sort u) : Sort (max 1 u) where
  get : A
structure Point (A : Type u) where
  get : A
structure Unary (A : Type u) where
  run : A → A
structure Binary (A : Type u) where
  run : A → A → A
structure Pred (A : Type u) where
  test : A → Prop
structure Rel (A : Type u) where
  test : A → A → Prop
structure Twin (A : Type u) where
  test : A → A → Prop

inductive Flag where
  | off
  | on
inductive Bit where
  | low
  | high
inductive Counter where
  | start
  | tick (n : Counter)
inductive Maybe (A : Type u) where
  | empty
  | full (value : A)
inductive Seq (A : Type u) where
  | stop
  | step (head : A) (tail : Seq A)
structure Measure (A : Type u) where
  run : A → Counter
structure Compare (A : Type u) where
  run : A → A → Flag
structure Wrap (A : Type u) where
  items : Seq A
structure First (A : Type u) where
  item : Maybe A

-- These have the same number of parameters but different telescopes.
structure Ternary (A : Type u) where
  run : A → A → A → A
structure Extra (A : Type u) where
  f : A → A
  g : A → A
structure Poly (A : Type u) where
  run : (A → A) → A
structure High (A : Type u) : Type (u+1) where
  get : A

theorem defaultAt (p : Prop) (d : Default p) : p := d.get
theorem get (A : Type u) (d : Point A) (p : A → Prop) (h : ∀ x, p x) : p d.get := h d.get
theorem useUnary (A : Type u) (m : Unary A) (x : A) (p : A → Prop) (h : ∀ y, p y) :
    p (m.run x) := h (m.run x)
theorem useBinary (A : Type u) (m : Binary A) (x y : A) (p : A → Prop) (h : ∀ z, p z) :
    p (m.run x y) := h (m.run x y)
theorem usePred (A : Type u) (p : Pred A) (x : A) (h : ∀ y, p.test y) : p.test x := h x
theorem useRel (A : Type u) (r : Rel A) (x y : A) (h : ∀ a b, r.test a b) :
    r.test x y := h x y
theorem twin (A : Type u) (r : Twin A) (x : A) (h : ∀ a, r.test a a) : r.test x x := h x
theorem nested (A : Type u) (p : Pred (Point A)) (x : Point A) (h : p.test x) :
    p.test (Point.mk x.get) := h
theorem levels (A : Type u) (B : Type v) (r : Rel A) (s : Rel B) (x : A) (y : B)
    (h : r.test x x → s.test y y) (a : r.test x x) : s.test y y := h a
theorem beta (A : Type u) (p : A → Prop) (x : A) (h : p x) :
    (Pred.mk p).test x := h
theorem betaRel (A : Type u) (p : A → A → Prop) (x y : A) (h : p x y) :
    (Rel.mk p).test x y := h
theorem betaBinary (A : Type u) (x y : A) (p : A → Prop) (h : p y) :
    p ((Binary.mk (fun _ b => b)).run x y) := h
theorem eta (A : Type u) (b : Binary A) (p : Binary A → Prop) (h : p b) :
    p (Binary.mk b.run) := h
theorem etaRel (A : Type u) (r : Rel A) (p : Rel A → Prop) (h : p (Rel.mk r.test)) :
    p r := h
theorem recPoint (A : Type u) (z : Point A) (p : Point A → Prop)
    (h : ∀ a, p (Point.mk a)) : p z := Point.rec (motive := p) h z
theorem recDefault (A : Sort u) (z : Default A) (p : Default A → Prop)
    (h : ∀ a, p (Default.mk a)) : p z := Default.rec (motive := p) h z
theorem recUnary (A : Type u) (z : Unary A) (p : Unary A → Prop)
    (h : ∀ a, p (Unary.mk a)) : p z := Unary.rec (motive := p) h z
theorem recBinary (A : Type u) (z : Binary A) (p : Binary A → Prop)
    (h : ∀ a, p (Binary.mk a)) : p z := Binary.rec (motive := p) h z
theorem recPred (A : Type u) (z : Pred A) (p : Pred A → Prop)
    (h : ∀ a, p (Pred.mk a)) : p z := Pred.rec (motive := p) h z
theorem recRel (A : Type u) (z : Rel A) (p : Rel A → Prop)
    (h : ∀ a, p (Rel.mk a)) : p z := Rel.rec (motive := p) h z
theorem computed (A : Type u) (z : Rel A) (x y : A) (h : z.test x y) :
    Rel.rec (motive := fun _ => Prop) (fun f => f x y) z := h
theorem neutral (A : Type u) (z : Binary A) (x y : A) (p : A → Prop) (h : p (z.run x y)) :
    p (Binary.rec (motive := fun _ => A) (fun f => f x y) z) := h
theorem two (A : Type u) (op : Binary A) (p : Pred A) (x y : A) (h : ∀ a, p.test a) :
    p.test (op.run x y) := h (op.run x y)

theorem measured (A : Type u) (m : Measure A) (a : A) (p : Counter → Prop) (h : ∀ x, p x) :
    p (m.run a) := h (m.run a)
theorem compared (A : Type u) (c : Compare A) (x y : A) (p : Flag → Prop) (h : ∀ z, p z) :
    p (c.run x y) := h (c.run x y)
theorem items (A : Type u) (w : Wrap A) (p : Seq A → Prop) (h : ∀ z, p z) :
    p w.items := h w.items
theorem maybe (A : Type u) (w : First A) (p : Maybe A → Prop) (h : ∀ z, p z) :
    p w.item := h w.item
theorem recMeasure (A : Type u) (z : Measure A) (p : Measure A → Prop)
    (h : ∀ a, p (Measure.mk a)) : p z := Measure.rec (motive := p) h z
theorem recCompare (A : Type u) (z : Compare A) (p : Compare A → Prop)
    (h : ∀ a, p (Compare.mk a)) : p z := Compare.rec (motive := p) h z
theorem recWrap (A : Type u) (z : Wrap A) (p : Wrap A → Prop)
    (h : ∀ a, p (Wrap.mk a)) : p z := Wrap.rec (motive := p) h z
theorem recFirst (A : Type u) (z : First A) (p : First A → Prop)
    (h : ∀ a, p (First.mk a)) : p z := First.rec (motive := p) h z
theorem wrapEta (A : Type u) (z : Wrap A) (p : Wrap A → Prop) (h : p z) :
    p (Wrap.mk z.items) := h
theorem wrapBeta (A : Type u) (s : Seq A) (p : Seq A → Prop) (h : p s) :
    p (Wrap.mk s).items := h
theorem compareBeta (A : Type u) (x y : A) (p : Flag → Prop) (h : p Flag.on) :
    p ((Compare.mk (fun _ _ => Flag.on)).run x y) := h
theorem measureBeta (A : Type u) (x : A) (p : Counter → Prop) (h : p Counter.start) :
    p ((Measure.mk (fun _ => Counter.start)).run x) := h
theorem wrapLevels (A : Type u) (B : Type v) (x : Wrap A) (y : Wrap B)
    (p : Seq A → Seq B → Prop) (h : ∀ a b, p a b) : p x.items y.items := h x.items y.items
theorem wrapNeutral (A : Type u) (z : Wrap A) (p : Seq A → Prop) (h : p z.items) :
    p (Wrap.rec (motive := fun _ => Seq A) (fun xs => xs) z) := h
theorem compareNeutral (A : Type u) (z : Compare A) (x y : A) (p : Flag → Prop)
    (h : p (z.run x y)) : p (Compare.rec (motive := fun _ => Flag) (fun f => f x y) z) := h

theorem third (A : Type u) (_z : Ternary A) (p : Prop) (h : p) : p := h
theorem extra (A : Type u) (_z : Extra A) (p : Prop) (h : p) : p := h
theorem higher (A : Type u) (_z : Poly A) (p : Prop) (h : p) : p := h
theorem high (A : Type u) (_z : High A) (p : Prop) (h : p) : p := h

end OperationTests
