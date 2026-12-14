# SPDX-License-Identifier: Apache-2.0
"""Compare each scoped proof script against the pinned compiler's diagnostics."""
from bisect import bisect_right
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def cases():
    # All contexts have independent p, q, both proofs, and one implication.
    goals = ("True", "False", "p", "p ∧ q", "q ∧ p", "p ↔ q", "p ∨ q",
             "q ∨ p", "(p → p) ∧ q", "p ∧ q ∧ p", "True ∧ p", "p → q")
    scripts = (
        "constructor", "constructor; assumption", "left; exact hp", "right; exact hq",
        "left; exact hq", "right; exact hp", "constructor; exact hp", "constructor; exact hq",
        "constructor\n  . exact hp\n  . exact hq", "constructor\n  . exact hq\n  . exact hp",
        "constructor\n  constructor\n  exact hp", "constructor\n  assumption\n  assumption",
        "constructor; exact hp; constructor; exact hq; exact hp",
        "constructor; exact f; intro; exact hp", "constructor; intro; assumption; exact hq",
        "constructor; intro x; assumption; intro y; assumption",
        "constructor; { exact hp; exact hq }", "constructor\n  { exact hp }\n  { exact hq }",
        "constructor\n  intro x\n  exact x\n  exact x", "constructor; · exact hp; · exact hq",
    )
    yield from product(goals, scripts)
    # Vary the second subproof independently. 't' and 'x' must not escape
    # their own branch when the first uses have or intro.
    first = ("exact hp", "exact hq", "assumption", "have t := hp; exact t",
             "intro x; exact x", "left; exact hp", "constructor")
    second = ("exact hp", "exact hq", "assumption", "exact t", "exact x",
              "intro x; exact hp", "right; exact hp", "constructor")
    pairs = ("p ∧ q", "p ↔ q", "(p → p) ∧ q", "(p ∨ q) ∧ (q ∨ p)", "True ∧ True")
    for target, a, b in product(pairs, first, second):
        yield target, f"constructor; {a}; {b}"
        yield target, f"constructor; {{ {a} }}; {{ {b} }}"
        yield target, f"constructor\n  · {a}\n  · {b}"

    # Ordered goal lists with non-closing combinators. In particular,
    # all_goals must visit each original goal exactly once, and <;> must
    # keep the previously pending tail out of the right-hand tactic.
    targets = goals + (
        "p ↔ p", "(p → p) ∧ (q → q)", "(p → q) ∧ (q → p)",
        "(p ∧ q) ∧ (q ∧ p)", "(p ∨ q) ∧ (q ∨ p)", "(p ∧ q) ∧ p",
        "True ∧ True", "(q ∧ p) ∧ True", "True ∧ (p ∧ q)", "(p → q) ∧ (p → p)",
    )
    maps = (
        "constructor <;> assumption", "constructor <;> intro h <;> exact h",
        "constructor <;> (intro x; assumption)", "constructor <;> intro x; exact x; exact x",
        "constructor <;> constructor <;> assumption", "constructor <;> right <;> assumption",
        "constructor; all_goals assumption", "constructor; all_goals exact hp",
        "constructor; all_goals (constructor; assumption)",
        "constructor; all_goals constructor; all_goals assumption",
        "constructor; all_goals intro x; exact x", "constructor; all_goals { assumption }; done",
        "constructor\n  all_goals intro x\n  all_goals have h := x\n  all_goals exact h",
        "constructor\n  all_goals constructor\n  all_goals assumption",
        "constructor; (all_goals constructor); exact hp; exact hq; exact hq; exact hp",
        "constructor; (all_goals intro x); exact x; exact x",
        "constructor; (all_goals intro x); exact x; exact hp",
        "constructor; (all_goals intro x); rotate_left; exact x; exact x",
        "constructor; (all_goals skip); assumption; assumption; done",
        "constructor; (assumption; assumption)", "constructor; (focus assumption); assumption",
        "constructor; focus { exact hp }; exact hq", "constructor; focus assumption; assumption",
        "constructor; constructor <;> assumption; exact hp",
        "constructor; constructor <;> assumption; constructor",
        "constructor; constructor <;> constructor; assumption",
        "constructor; exact hp <;> assumption; exact hq",
        "constructor; (focus intro x); rotate_right; exact x; exact x",
        "constructor; (focus intro x); rotate_right; exact hq; exact x",
        "constructor; rotate_left; exact hq; exact hp",
        "constructor; rotate_right 2; exact hp; exact hq",
        "constructor; constructor; rotate_left; exact hq; exact hp; exact hp",
        "constructor; constructor; rotate_right; exact hp; exact hp; exact hq",
        "constructor; constructor; rotate_left 18446744073709551616; exact hq; exact hp; exact hp",
        "constructor; skip; done", "constructor; all_goals done", "assumption; all_goals assumption",
        "assumption; skip; rotate_right; done", "assumption; focus skip",
        "constructor <;> (have t := hp; exact t)",
        "constructor <;> (let T : Prop := p; have h : T := hp; exact h)",
        "constructor <;> (intro x; have t := x; exact t)",
        "constructor <;> (intro x; have t := x); rotate_left; exact t; exact t",
        "constructor; (all_goals intro x); (all_goals have t := x); exact t; exact t",
        "constructor; (all_goals intro h); (focus have t := h); exact t; exact t",
    )
    yield from product(targets, maps)

    # A rule may close the goal, expose several proof obligations, or
    # consume only a prefix of its arguments when the target is a function.
    rules = (
        "apply hp", "apply f", "apply f; exact hp", "apply f; exact hq",
        "apply f hp", "apply f hq", "apply f <;> assumption",
        "apply And.intro <;> assumption", "apply And.intro; exact hp; exact hq",
        "apply And.intro hp; exact hq", "apply Or.inl; exact hp", "apply Or.inr; exact hq",
        "apply Or.inl <;> assumption", "apply Or.inr <;> assumption",
        "apply True.intro", "apply Iff.intro <;> assumption",
        "apply Iff.intro <;> intro x <;> assumption", "apply Iff.refl p",
        "apply (fun (x : p) => x); exact hp", "apply (fun (x : p) => f x); exact hp",
        "apply (And.intro hp hq)", "apply And.intro; apply f; apply hp; apply hp",
        "constructor; apply f; apply hp; exact hp",
        "apply And.intro <;> (apply f; assumption)", "apply False.elim; exact hp",
    )
    yield from product(targets + ("p → p", "p → q → p ∧ q", "p → p ∨ q", "q ∧ q"), rules)


def compare(native, lean, folder):
    accepted = 0
    rejected = 0
    pairs = list(cases())
    if len(set(pairs)) != len(pairs):
        raise ValueError("duplicate goal/script pairs")
    declarations = [
        f"theorem branches{i} (p q : Prop) (hp : p) (hq : q) (f : p → q) : {goal} := by\n  {script}\n"
        for i, (goal, script) in enumerate(pairs)
    ]
    path = folder / "Branches.lean"
    # Bound per-file elaboration cost. Use each declaration's first line to
    # attribute all errors in nested bullet blocks to that declaration.
    for start in range(0, len(declarations), 80):
        group = declarations[start:start + 80]
        starts = []
        line = 1
        for text in group:
            starts.append(line)
            line += text.count("\n")
        path.write_text("".join(group), encoding="utf-8")
        run = subprocess.run([lean, "-j1", "-Dlinter.unusedVariables=false", path],
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        errors = set()
        for match in re.finditer(rf"^{re.escape(str(path))}:(\d+):\d+: error:", run.stdout, re.M):
            location = int(match[1])
            if not 1 <= location < line:
                raise ValueError(f"diagnostic outside the declarations: {match[0]}")
            errors.add(bisect_right(starts, location) - 1)
        if run.returncode != int(bool(errors)):
            raise ValueError(f"unexpected Lean return code {run.returncode}: {run.stdout[:500]}")
        for i, declaration in enumerate(group):
            result = subprocess.run([native], input=declaration, text=True, capture_output=True)
            if (result.returncode != int(i in errors) or result.stdout
                    or bool(result.stderr) != (i in errors)):
                raise ValueError(f"Lean rejected={i in errors}, native status={result.returncode}\n"
                                 f"{declaration}{result.stderr}")
        rejected += len(errors)
        accepted += len(group) - len(errors)
    if (accepted, rejected) != (176, 2544):
        raise ValueError(f"unexpected oracle totals: {accepted} accepted, {rejected} rejected")
    print(f"Matched Lean 4.19.0 on {len(declarations):,} goal scripts "
          f"({accepted} accepted, {rejected:,} rejected).")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        compare(sys.argv[1], sys.argv[2], Path(work).resolve())
