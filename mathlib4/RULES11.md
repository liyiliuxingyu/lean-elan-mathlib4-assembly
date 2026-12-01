# Proof replay against Lean 4.19.0 Init

The assembly checker compares the serialized theorem value with its statement. The relative result assumes the statement is well-formed in its original environment and uses the declarations in Lean commit `6caaee842e9495688c1567e78c0e68dbb96942aa`. The closed result additionally checks the statement with the bounded declaration-aware type checker. Both results rely on the same Init signatures below.

| Proof form | Condition checked on the serialized term |
| --- | --- |
| Local application `f a` | The type of `f` is a dependent function type with an unused formal argument. The type of the local argument or conjunction projection matches the domain after lifting. The lifted codomain matches the goal. |
| `And.left A B h`, `And.right A B h`, kernel projection | The scrutinee is a local hypothesis or a recursively checked projection. Its type has head `And` and exactly two operands. A named projection supplies both matching operands. A kernel projection names `And` and selects field 0 or 1. The selected type matches the goal after lifting. |
| `Iff.intro A B f g` | The checker verifies `f : A → B` and `g : B → A` in their respective binder contexts. The supported witnesses are lambdas, local functions and local projections with matching types. |
| `id.{0} P h` | `P` matches the proposition goal and the checker recursively verifies `h : P`. |
| `Eq.symm.{u} α a b h` | The goal is `Eq.{u} α b a`. The checker verifies `h : Eq.{u} α a b`. |
| `Eq.trans.{u} α a b c h k` | The goal is `Eq.{u} α a c`. The checker verifies both `h : Eq.{u} α a b` and `k : Eq.{u} α b c`, including the shared midpoint and universe. Nested equality proofs can use bound equality hypotheses, reflexivity, symmetry or transitivity. |
| `propext A B h` | The goal must be `Eq.{1} (Sort 0) A B`. The checker verifies the witness against `A ↔ B`. This rule assumes Lean's propositional extensionality axiom, declared in `Init/Core.lean`. |

For biconditional goals and for the argument of `propext`, the checker also matches these four pinned theorem signatures. It checks both result operands, the full argument list, each constructor head and the universe list. Each theorem has an empty axiom dependency list in the pinned Init. Replay uses its declared signature. The command does not traverse the body of that imported theorem.

| Pinned declaration | Fully applied result |
| --- | --- |
| `and_comm A B` | `(A ∧ B) ↔ (B ∧ A)` |
| `and_assoc A B C` | `((A ∧ B) ∧ C) ↔ (A ∧ (B ∧ C))` |
| `eq_comm.{u} α a b` | `Eq.{u} α a b ↔ Eq.{u} α b a` |
| `eq_self_iff_true.{u} α a` | `Eq.{u} α a a ↔ True` |

`And`, `id`, `Eq.symm` and `Eq.trans` are defined in `Init/Prelude.lean`. `Iff`, `propext`, `and_comm`, `eq_comm` and `eq_self_iff_true` are defined in `Init/Core.lean`. `and_assoc` is defined in `Init/SimpLemmas.lean`. The logical heads are monomorphic except where a universe argument is shown.

`make test-replay` exercises positive, malformed and mismatched serialized terms offline. `make test-replay-rules11-oracle LEAN=/path/to/lean` also compares the assembly result with the pinned kernel on the same terms. A term outside the checked rules yields `unverified`.

## Coverage on the pinned cache

On 6,306 archives containing 319,670 theorem declarations, disabling the four signatures in the second table leaves 3,443 verified proofs. Enabling them verifies 4,253. The additional 810 proofs occur in 529 archives. Instrumenting the matched declarations attributes 178 to `and_comm`, 144 to `and_assoc`, 265 to `eq_comm` and 223 to `eq_self_iff_true`. Each additional proof uses one of the four declaration kinds.
