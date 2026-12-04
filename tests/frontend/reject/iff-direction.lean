theorem badEquivDirection (p q : Prop) (h : p ↔ q) (hq : q) : p := Iff.mp h hq
