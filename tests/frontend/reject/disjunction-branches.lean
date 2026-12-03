theorem badSumBranches (p q : Prop) (h : p ∨ q) : p :=
  Or.elim h (fun hp => hp) (fun hq => hq)
