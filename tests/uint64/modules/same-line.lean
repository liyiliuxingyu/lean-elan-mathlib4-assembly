def portA' : UInt64 := 7 def portB' (x : UInt64) : UInt64 := portA' * x
def portWithComment (x : UInt64) : UInt64 := portB' /- argument -/ (portB' x + 1)
