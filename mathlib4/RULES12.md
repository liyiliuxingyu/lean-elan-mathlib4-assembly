# Stored-proof replay for propositional Init theorems

Stage 12 adds 1,719 verified proof terms across 828 of the 6,306 pinned Mathlib archives. The total rises from 4,253 to 5,972 of 319,670 theorem declarations. An exact join by module and declaration name preserves every previously verified proof. The figures count checks of the stored proof term, including 1,717 uses of propositional extensionality and two direct biconditional witnesses.

## Pinned signatures

The following declarations come from Lean 4.19.0 Init at commit `6caaee842e9495688c1567e78c0e68dbb96942aa`. The table lists all serialized arguments, including implicit ones. The variables `A`, `B` and `C` have type `Prop`. The last column counts newly verified archive theorems by the witness in their stored proof.

| Init application | Instantiated result | New proofs |
| --- | --- | ---: |
| `@exists_prop B A` | `(∃ _ : A, B) ↔ (A ∧ B)` | 511 |
| `@and_imp A B C` | `((A ∧ B) → C) ↔ (A → B → C)` | 337 |
| `not_false_iff` | `(¬False) ↔ True` | 206 |
| `@not_and A B` | `¬(A ∧ B) ↔ (A → ¬B)` | 184 |
| `@not_or A B` | `¬(A ∨ B) ↔ (¬A ∧ ¬B)` | 119 |
| `@and_self_iff A` | `(A ∧ A) ↔ A` | 87 |
| `not_true` | `(¬True) ↔ False` | 63 |
| `@and_left_comm A B C` | `(A ∧ (B ∧ C)) ↔ (B ∧ (A ∧ C))` | 59 |
| `@or_imp A B C` | `((A ∨ B) → C) ↔ ((A → C) ∧ (B → C))` | 57 |
| `@imp_self A` | `(A → A) ↔ True` | 57 |
| `@or_comm A B` | `(A ∨ B) ↔ (B ∨ A)` | 39 |
| `@Or.elim A B C h f g` | `C`, given `h : A ∨ B`, `f : A → C` and `g : B → C` | 0 |

Every named head in this table has an empty universe argument list. Lean's `#print axioms` reports `propext` for `and_self_iff` and an empty dependency list for the other eleven declarations. The assembly checker uses the pinned signatures. Proofs containing `propext` additionally use that axiom at the application site, as described in [RULES11.md](RULES11.md).

## Scope checks

For the first eleven rules the checker matches both complete result operands and every explicit argument. A function type crosses one binder in its codomain. The checker lifts free de Bruijn indices by that depth and preserves indices captured inside a matched argument's own binders. For `exists_prop` the checker requires the head `Exists.{0}`, the same carrier for the existential and its lambda, and the independently lifted body. These checks read constructor fields directly. A cached expression hash or loose-variable flag cannot establish a match.

For `Or.elim`, the checker obtains the disjunction from a local hypothesis or a projection of one. It checks both disjuncts against the explicit arguments at the current binder depth, matches the claimed result to the goal, and checks each branch as a function from its respective disjunct to that result. The existing relative and closed result labels retain their meanings.

## Independent controls

`make test-replay` runs 14 new assembly cases offline. They cover lifted existential and curried bodies, swapped operands, incorrect carriers and levels, and mutations of each disjunction branch.

`make test-replay-rules12-oracle LEAN=/path/to/lean` compares 76 exact serialized candidates with the pinned Lean kernel. The 37 new cases include one positive and one reversed-result negative for every biconditional rule, seven argument, universe or binder mutations, and eight disjunction eliminators. The shell harness constructs fresh theorem declarations from raw expressions, calls `Environment.addDeclCore` with checking enabled in an Init environment at trust level zero, and runs the assembly reader on the same stored terms.
