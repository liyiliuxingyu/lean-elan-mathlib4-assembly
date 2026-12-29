def inWindow (x lo hi : UInt64) : UInt64 :=
  if (lo ≤ x ∧ x < hi) ∨ (hi < lo ∧ (x ≥ lo ∨ ¬ hi ≤ x)) then 1 else 0

def main (args : List String) : IO UInt32 := do
  match args with
  | [a, b, c] =>
    let some x := a.toNat? | return 2
    let some lo := b.toNat? | return 2
    let some hi := c.toNat? | return 2
    IO.println (inWindow x.toUInt64 lo.toUInt64 hi.toUInt64)
    return 0
  | _ => return 2
