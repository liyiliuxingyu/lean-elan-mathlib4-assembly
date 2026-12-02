def portBitWeights (a b c d e f : UInt64) : UInt64 :=
  a + 3 * b + 5 * c + 7 * d + 11 * e + 13 * f
def portBitBoundaries (x : UInt64) : UInt64 :=
  portBitWeights (x >>> 0) (x <<< 63) (x >>> 64) (x <<< 65)
    (x >>> 127) (x <<< 128) + (x >>> 18446744073709551615)
