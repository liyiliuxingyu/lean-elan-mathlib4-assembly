def portBitLargeWord : UInt64 := 18446744073709551618
def portBitSubtractLargeWord (x : UInt64) : UInt64 := x &&& (0 - portBitLargeWord)
