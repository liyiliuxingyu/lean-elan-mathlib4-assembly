def portBranchArith (x y z : UInt64) : UInt64 :=
  let mask : UInt64 := 127
  let p := if x % 2 = 0 then y &&& mask else z ^^^ mask
  let n := if (x >>> y) < (z <<< x) then y else x
  if (if n ≤ p then x else y) >= (if z = 0 then y else z) then
    p >>> n
  else
    p <<< n
