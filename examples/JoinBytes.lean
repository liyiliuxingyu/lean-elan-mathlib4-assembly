def joinBytes (hi lo : UInt64) : UInt64 :=
  let upper : UInt64 := hi &&& 0xFF
  (upper <<< (0b0000_1000 : UInt64)) ||| (lo &&& 0o377)
