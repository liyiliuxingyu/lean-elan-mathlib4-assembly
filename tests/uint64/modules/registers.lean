def portWeighted (a b c d e f : UInt64) : UInt64 :=
  a + 2*b + 3*c + 5*d + 7*e + 11*f
def portFlip (a b c d e f : UInt64) : UInt64 :=
  portWeighted f e d c b a
def portRegisters (a b c d e f : UInt64) : UInt64 :=
  (portWeighted a b c d e f - portFlip a b c d e f) * c +
    portWeighted (portFlip f a d c e b) e d c b a + f
