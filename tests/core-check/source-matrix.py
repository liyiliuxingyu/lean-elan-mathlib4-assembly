# SPDX-License-Identifier: Apache-2.0
"""Compare independent Lean declarations, attributing one diagnostic per line."""
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def declarations():
    u = ["Prop", "Type", "Type 1", "Sort 3", "Sort 4"]
    for a, b in product(u, repeat=2):
        yield f"example : {a} := {b}"
        yield f"example : {a} → {b} := fun (x : {a}) => x"
        yield f"example (A : {a}) : A → A := fun (x : A) => x"
        yield f"example : ∀ (A : {a}), A → A := fun (B : {b}) (y : B) => y"
        yield f"example (A : {a}) (x : A) : A := (fun (T : {b}) (y : T) => y) A x"
        yield f"example (A : {a}) (x : A) : A := let y : A := x; y"
        yield f"example (A : {a}) (x : A) : A := let y : {b} := x; x"
        yield f"example (A : {a}) (x : A) : A := (fun (z : {b}) => x) x"
        yield f"example (A : {a}) (x : A) : A := let T : {b} := A; (fun (z : T) => z) x"
        yield f"example (A : {a}) (x : A) (y : A) (F : A → {b}) (p : F x) : F y := p"
        yield f"example (A : {a}) (x : A) (y : A) (F : A → {b}) (p : F x) : F x := p"
        yield (f"example (f : {a} → {b}) (B : ({a} → {b}) → Prop) (h : B f)"
               f" : B (fun (x : {a}) => f x) := h")
        yield (f"example (f : {a} → {b}) (g : {a} → {b}) (B : ({a} → {b}) → Prop)"
               f" (h : B f) : B (fun (x : {a}) => g x) := h")
    for a, b, c in product(u, repeat=3):
        yield f"example : {c} := ∀ (A : {a}), {b}"
        yield f"example : {c} := ({a} → {b})"
        yield (f"example (A : {a}) (B : {b}) (C : {c}) (f : A → B) (g : B → C)"
               " : A → C := fun (x : A) => g (f x)")
        yield (f"example (A : {a}) (B : {b}) (C : {c}) (f : A → B) (g : B → C)"
               " : A → C := fun (x : A) => f (g x)")
        yield (f"example (A : {a}) (B : A → {b}) (C : ∀ (x : A), B x → {c})"
               " (f : ∀ (x : A), B x) (g : ∀ (x : A), ∀ (y : B x), C x y)"
               " : ∀ (x : A), C x (f x) := fun (x : A) => g x (f x)")


def main(native, lean, path):
    cases = list(dict.fromkeys(declarations()))
    passed = refused = 0
    for start in range(0, len(cases), 64):
        batch = cases[start:start+64]
        path.write_text("\n".join(batch) + "\n", encoding="utf-8")
        oracle = subprocess.run([lean, "-j1", "-Dlinter.unusedVariables=false", path],
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        failed = {int(n) for n in re.findall(rf"^{re.escape(str(path))}:(\d+):\d+: error:",
                                              oracle.stdout, re.M)}
        if oracle.returncode != int(bool(failed)) or not failed <= set(range(1, len(batch)+1)):
            raise ValueError(oracle.stdout[:1000])
        for i, source in enumerate(batch, 1):
            test = subprocess.run([native], input=source+"\n", text=True, capture_output=True)
            reject = i in failed
            if test.returncode != int(reject) or test.stdout or bool(test.stderr) != reject:
                raise ValueError(f"{source}\nLean rejects: {reject}, native: "
                                 f"{test.returncode} {test.stderr}")
            passed += not reject
            refused += reject
    if (passed, refused) != (371, 539):
        raise AssertionError((passed, refused))
    print(f"Standalone Lean source: {len(cases)} agreed ({passed} accepted, {refused} rejected)")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(sys.argv[1], sys.argv[2], Path(tmp).resolve() / "Core.lean")
