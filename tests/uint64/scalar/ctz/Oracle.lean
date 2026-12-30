-- SPDX-License-Identifier: Apache-2.0
import Std.Tactic.BVDecide
namespace LeanAsm.Trailing
set_option maxHeartbeats 3200000

abbrev Word := BitVec 64

def bitWeight (h mask weight : Word) : Word :=
  ((-(h &&& mask)) >>> 63) * weight

def index (v : Word) : Word :=
  let h := v &&& -v
  bitWeight h 0xaaaaaaaaaaaaaaaa 1 +
  bitWeight h 0xcccccccccccccccc 2 +
  bitWeight h 0xf0f0f0f0f0f0f0f0 4 +
  bitWeight h 0xff00ff00ff00ff00 8 +
  bitWeight h 0xffff0000ffff0000 16 +
  bitWeight h 0xffffffff00000000 32

theorem hot_zero (v : Word) : v &&& -v = 0 ↔ v = 0 := by
  bv_decide

theorem odd (v : Word) (ho : v &&& 1 ≠ 0) : index v = 0 := by
  unfold index bitWeight
  bv_decide

theorem even (v : Word) (hv : v ≠ 0) (he : v &&& 1 = 0) :
    index v = index (v >>> 1) + 1 := by
  unfold index bitWeight
  bv_decide

theorem progress (v : Word) (hv : v ≠ 0) (he : v &&& 1 = 0) :
    v >>> 1 ≠ 0 ∧ v >>> 1 < v := by
  bv_decide


theorem shorten (v : Word) :
    let h := v &&& -v
    (v < 0x100 → bitWeight h 0xff00ff00ff00ff00 8 = 0) ∧
    (v < 0x10000 → bitWeight h 0xffff0000ffff0000 16 = 0) ∧
    (v < 0x100000000 → bitWeight h 0xffffffff00000000 32 = 0) := by
  unfold bitWeight
  bv_decide

theorem maskAdd (a b : Word) :
    ((a &&& 255) + b) &&& 255 = (a + b) &&& 255 := by
  bv_decide

theorem wrap (c k i : Word) :
    (((c + k) &&& 255) + i * k) &&& 255 = (c + (i + 1) * k) &&& 255 := by
  have unit : (1 : Word) * k = k := BitVec.one_mul k
  rw [maskAdd, BitVec.add_mul, unit, BitVec.add_comm (i * k), ← BitVec.add_assoc]

/-- A terminating word model of the selected loop. Reject zero at the boundary.
    Starting with arbitrary high bits of c gives the same byte as narrowing it first. -/
def loop (v c k : Word) (hv : v ≠ 0) : Word :=
  if he : v &&& 1 = 0 then
    loop (v >>> 1) ((c + k) &&& 255) k (progress v hv he).1
  else
    c &&& 255
termination_by v.toNat
decreasing_by exact (progress v hv (by assumption)).2

theorem equivalent (v c k : Word) (hv : v ≠ 0) :
    loop v c k hv = (c + index v * k) &&& 255 := by
  rw [loop]
  split
  next he =>
    rw [equivalent (v >>> 1) _ k (progress v hv he).1, even v hv he, wrap]
  next ho =>
    simp [odd v ho]
termination_by v.toNat
decreasing_by exact (progress v hv (by assumption)).2

def checked (v c k : Word) : Word :=
  if v &&& -v = 0 then 256 else ((c &&& 255) + index v * k) &&& 255

theorem checked_eq (v c k : Word) :
    checked v c k = if hv : v = 0 then 256 else loop v (c &&& 255) k hv := by
  unfold checked
  by_cases hv : v = 0
  · subst v
    simp
  · rw [ite_eq_right (mt (hot_zero v).mp hv), dite_eq_right hv, equivalent]

end LeanAsm.Trailing

/-- Stable test vectors for the two actual backend specializations. -/
def main : IO Unit := do
  for width in [32, 64] do
    for n in List.range width do
      for c in [0, 1, 128, 254, 255, 256] do
        let word := BitVec.ofNat 64 (2^n)
        let answer := LeanAsm.Trailing.checked word (BitVec.ofNat 64 c) 1
        IO.println s!"{width} {word.toNat} {c} {answer.toNat}"
