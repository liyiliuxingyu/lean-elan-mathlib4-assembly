-- SPDX-License-Identifier: Apache-2.0
prelude
import OrderTests
set_option autoImplicit false
open OrderTests

-- Local declarations whose domain and successor come from another image.
inductive LocalFrom (n : Count) : Count → Prop where
  | base : LocalFrom n n
  | more (k : Count) (h : LocalFrom n k) : LocalFrom n (Count.next k)

theorem localStart (n : Count) : LocalFrom n n := @LocalFrom.base n
theorem localStep (n m : Count) (h : LocalFrom n m) : LocalFrom n (Count.next m) :=
  @LocalFrom.more n m h
theorem localInduct (n m : Count) (h : LocalFrom n m) : From n m :=
  @LocalFrom.rec n (fun i _ => From n i) (@From.base n) (fun i _ ih => @From.more n i ih) m h
theorem importedInduct (n m : Count) (h : From n m) : LocalFrom n m :=
  @From.rec n (fun i _ => LocalFrom n i) (@LocalFrom.base n) (fun i _ ih => @LocalFrom.more n i ih) m h
theorem importedNext (n m : Count) (h : From n m) : From n (Count.next m) :=
  OrderTests.next n m h
theorem importedTrans (a b c : Count) (ab : From a b) (bc : From b c) :
    From a c := OrderTests.trans a b c ab bc
theorem importedZero (m : Count) : From Count.zero m := fromZero m
