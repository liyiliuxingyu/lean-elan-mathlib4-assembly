def portSmall (x y : UInt64) : UInt64 :=
  if x ≤ y then x else y
def portNestedBranch (x y z : UInt64) : UInt64 :=
  let m := portSmall x y
  if m == z then 123
  else if (let t := x + y; t) < (let p := m + z; p) then
    portSmall (if x ≠ 0 then z / x else 0) (if z ≥ y then z - y else y - z)
  else if m != 0 then (if y > 0 then x % y else y) else m + z
