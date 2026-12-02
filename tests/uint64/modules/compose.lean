def portIncrement (x : UInt64) : UInt64 := x + 1
def portSquareWord (x : UInt64) : UInt64 := x * x
def portCompose (x y : UInt64) : UInt64 :=
  portSquareWord (portIncrement x) + portIncrement (portSquareWord y)
