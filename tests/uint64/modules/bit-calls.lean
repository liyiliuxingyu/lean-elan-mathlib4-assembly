def portBitMerge (x y n : UInt64) : UInt64 := x <<< n ||| y >>> n
def portBitCalls (a b c d e f : UInt64) : UInt64 :=
  portBitMerge (~~~a) (b ^^^ e) c &&&
    ~~~(portBitMerge d (portBitMerge e f a) b ^^^ (c % (d + e)))
