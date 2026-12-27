-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace OrderTests

inductive Count : Type where
  | zero
  | next (n : Count)

inductive Twin : Type where
  | first
  | after (n : Twin)

inductive From (n : Count) : Count → Prop where
  | base : From n n
  | more (k : Count) (h : From n k) : From n (Count.next k)

inductive Copy (n : Count) : Count → Prop where
  | base : Copy n n
  | more (k : Count) (h : Copy n k) : Copy n (Count.next k)

inductive Other (n : Twin) : Twin → Prop where
  | base : Other n n
  | more (k : Twin) (h : Other n k) : Other n (Twin.after k)

theorem start (n : Count) : From n n := @From.base n
theorem same (n : Count) : Copy n n := @Copy.base n
theorem next (n k : Count) (h : From n k) : From n (Count.next k) := @From.more n k h
theorem twice (n : Count) : From n (Count.next (Count.next n)) :=
  @From.more n (Count.next n) (@From.more n n (@From.base n))
theorem both (n k : Count) (h : From n k) : From n (Count.next (Count.next k)) :=
  next n (Count.next k) (next n k h)
theorem first (n : Twin) : Other n (Twin.after n) := @Other.more n n (@Other.base n)
theorem dependent (n : Count) (M : ∀ k, From n k → Prop) (b : M n (@From.base n))
    (s : ∀ k h, M k h → M (Count.next k) (@From.more n k h)) (m : Count) (h : From n m) :
    M m h := @From.rec n M b s m h
theorem induct (n : Count) (p : Count → Prop) (b : p n)
    (s : ∀ k, From n k → p k → p (Count.next k)) (m : Count) (h : From n m) :
    p m := @From.rec n (fun i _ => p i) b s m h
theorem trans (a b c : Count) (ab : From a b) (bc : From b c) : From a c :=
  @From.rec b (fun k _ => From a k) ab (fun i _ ih => @From.more a i ih) c bc
theorem lift (n m : Count) (h : From n m) : From (Count.next n) (Count.next m) :=
  @From.rec n (fun k _ => From (Count.next n) (Count.next k))
    (@From.base (Count.next n)) (fun i _ ih => @From.more (Count.next n) (Count.next i) ih) m h
theorem fromZero (m : Count) : From Count.zero m :=
  @Count.rec (fun i => From Count.zero i) (@From.base Count.zero)
    (fun i ih => @From.more Count.zero i ih) m
theorem anyStep (n : Count) (p : Count → Prop) (b : p n)
    (s : ∀ k, p k → p (Count.next k)) : ∀ m, From n m → p m :=
  @From.rec n (fun i _ => p i) b (fun i _ ih => s i ih)
theorem atBase (n : Count) (p : Count → Prop) (b : p n)
    (s : ∀ k, p k → p (Count.next k)) : p n :=
  @From.rec n (fun i _ => p i) b (fun i _ ih => s i ih) n (@From.base n)
theorem atStep (n : Count) (p : Count → Prop) (b : p n)
    (s : ∀ k, p k → p (Count.next k)) : p (Count.next n) :=
  @From.rec n (fun i _ => p i) b (fun i _ ih => s i ih) (Count.next n) (@From.more n n (@From.base n))
theorem toCopy (n m : Count) (h : From n m) : Copy n m :=
  @From.rec n (fun i _ => Copy n i) (@Copy.base n) (fun i _ ih => @Copy.more n i ih) m h
theorem viaCopy (n m : Count) (h : Copy n m) : From n m :=
  @Copy.rec n (fun i _ => From n i) (@From.base n) (fun i _ ih => @From.more n i ih) m h
theorem parallel (n m : Twin) (h : Other n m) : Other n (Twin.after m) :=
  @Other.rec n (fun i _ => Other n (Twin.after i))
    (@Other.more n n (@Other.base n)) (fun i _ ih => @Other.more n (Twin.after i) ih) m h
theorem backward (n m : Count) (h : From n m) (p : Count → Prop)
    (s : ∀ i, p (Count.next i) → p i) (hm : p m) : p n :=
  @From.rec n (fun k _ => p k → p n) (fun hx => hx)
    (fun i _ ih hnext => ih (s i hnext)) m h hm

-- Outside the supported shape even if the theorem only uses the first constructor.
inductive Skip (n : Count) : Count → Prop where
  | base : Skip n n
  | more (k : Count) (h : Skip n k) : Skip n (Count.next (Count.next k))
inductive Fixed (n : Count) : Count → Prop where
  | base : Fixed n Count.zero
  | more (k : Count) (h : Fixed n k) : Fixed n (Count.next k)
inductive NoStep (n : Count) : Count → Prop where
  | base : NoStep n n
  | more (k : Count) (h : NoStep n k) : NoStep n k
inductive One (n : Count) : Count → Prop where
  | base : One n n
inductive Extra (n : Count) : Count → Prop where
  | base : Extra n n
  | more (k : Count) (h : Extra n k) : Extra n (Count.next k)
  | last : Extra n n
noncomputable def aliasNext (n : Count) := Count.next n
inductive Alias (n : Count) : Count → Prop where
  | base : Alias n n
  | more (k : Count) (h : Alias n k) : Alias n (aliasNext k)
theorem skip (n : Count) : Skip n n := @Skip.base n
theorem fixed (n : Count) : Fixed n Count.zero := @Fixed.base n
theorem identity (n : Count) : NoStep n n := @NoStep.base n
theorem one (n : Count) : One n n := @One.base n
theorem extra (n : Count) : Extra n n := @Extra.base n
theorem aliasCtor (n : Count) : Alias n n := @Alias.base n
end OrderTests
