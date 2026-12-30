-- SPDX-License-Identifier: Apache-2.0
import Mathlib.CategoryTheory.PEmpty
import Mathlib.Algebra.Group.Semigroup
import Batteries.Data.Fin.Coding

namespace LeanAsm.External

open CategoryTheory

theorem noSource (x : Discrete PEmpty.{1}) : False := by
  exact PEmpty.elim x.as

theorem noFactor (a _b : PEmpty.{1}) : False := by
  cases a

theorem noCode (i : Fin 0) : False := by
  exact Nat.not_lt_zero i.val i.isLt

end LeanAsm.External
