theorem invalidGoals17 (p : Prop) (hp : p) : (by exact p; constructor) := hp
