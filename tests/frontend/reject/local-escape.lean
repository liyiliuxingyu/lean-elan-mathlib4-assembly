theorem stageTwentyInvalid2 (p : Prop) (hp : p) : p ∧ p := And.intro (let z := hp; z) z
