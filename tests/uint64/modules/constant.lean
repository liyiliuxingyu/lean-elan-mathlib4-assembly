def portTop : UInt64 := 18446744073709551615
def portZero : UInt64 := portTop + 1
def portModPair (x y : UInt64) : UInt64 := x / y + x % y
def portConstantCall (x : UInt64) : UInt64 :=
  portModPair (x + portTop) portZero + portZero
