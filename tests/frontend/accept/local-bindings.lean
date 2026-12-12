theorem localChain (p q : Prop) (hp : p) (f : p → q) : q ∧ p :=
  let mq := f hp
  have pair : p ∧ q := And.intro hp mq
  And.intro pair.right pair.left

theorem localAlias (p q : Prop) (h : p ∧ q) : (let r := q ∧ p; r) :=
  let r : Prop := And q p
  let rev : p ∧ q → r := fun pair => And.intro pair.right pair.left
  rev h

theorem localPrevious (p q : Prop) (h : p ∧ q) : q :=
  have : q ∧ p := localAlias p q h
  this.left

theorem localShadow (p q : Prop) (x : p) (f : p → q) : q :=
  let x : q := f x; have x := x; x

theorem localFunc (p : Prop) (h : p) : p :=
  (let f : p → p := fun z => z; f) h

theorem localHigher (p : Prop) (h : p) : p ∧ p :=
  let f := fun x => x
  have := f h
  And.intro this (f this)

theorem localScope (p : Prop) (x : p) : p :=
  let p : Prop := p
  let x : p := x
  (x : p)

theorem localNested (p : Prop) (h : p) : p :=
  let x := (let z := h; z)
  have := x
  this

theorem localUnresolvedRight (p q : Prop) (hp : p) : p ∨ q :=
  let disj := Or.inl hp; disj

theorem localDelayed (p q : Prop) (hp : p) (hq : q) : p :=
  let x := (by assumption); x

theorem localDelayedIntro (p q : Prop) (f : p → q) : p → q :=
  have x := (by intro h; exact f h); x
