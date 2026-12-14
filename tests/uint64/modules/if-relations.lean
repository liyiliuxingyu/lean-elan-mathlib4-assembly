def portRelations (x y : UInt64) : UInt64 :=
  (if x = y then 1 else 0) + (if x == y then 2 else 0) +
  (if x ≠ y then 4 else 0) + (if x != y then 8 else 0) +
  (if x < y then 16 else 0) + (if x <= y then 32 else 0) +
  (if x ≤ y then 64 else 0) + (if x > y then 128 else 0) +
  (if x >= y then 256 else 0) + (if x ≥ y then 512 else 0)
