def portLetConst : UInt64 :=
  let k : UInt64 := 18446744073709551615
  let k := k + 1
  if 0 = k then (let n := (42 : UInt64); n / k + n % k) else 0
