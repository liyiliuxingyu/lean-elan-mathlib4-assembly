def portWord6 (a b c d e f : UInt64) : UInt64 := a + b * c + d * e + f
def portLocalFrame (a b c d e f : UInt64) : UInt64 :=
  let sum := a + b
  let t := portWord6 sum (let a := a * b; a - sum) c (if d = e then d else e)
    (let e := d + c; e + sum) (let f := f * f; f + sum)
  sum + (let sum := t + f; sum + (let t := sum - a; t * b)) + sum
