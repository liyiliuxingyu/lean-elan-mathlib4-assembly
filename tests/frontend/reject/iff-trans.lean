theorem badEquivTrans (p q r : Prop) (h : p ↔ q) (k : p ↔ r) : p ↔ r := h.trans k
