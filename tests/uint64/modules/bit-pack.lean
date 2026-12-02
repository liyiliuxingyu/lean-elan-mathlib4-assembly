def portBitPack (lo hi : UInt64) : UInt64 :=
  (lo &&& (255 : UInt64)) ||| ((hi &&& (255 : UInt64)) <<< (8 : UInt64))
