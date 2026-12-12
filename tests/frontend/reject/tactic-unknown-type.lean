theorem stageTwentyInvalid17 (p : Prop) (h : p) : p := (by exact fun (x : p) => x) h
