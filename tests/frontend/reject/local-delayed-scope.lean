theorem badDelayedScope (p q : Prop) (hp : p) (f : p → q) : q :=
  let x := (by assumption)
  have hq := f hp
  x
