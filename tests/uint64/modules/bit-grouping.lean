def portBitGrouping (a b c d e f : UInt64) : UInt64 :=
  (((a ||| b) ^^^ c) &&& (d + e)) * (f >>> a)
