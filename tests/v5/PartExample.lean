-- SPDX-License-Identifier: Apache-2.0
module
public section

namespace AssemblyV5
theorem flipEquality {α : Sort u} {x y : α} (h : x = y) : y = x := h.symm
def twice (n : Nat) := n + n
opaque unitValue : Unit := ()
inductive Choice where
  | left
  | right
def «dot.name» := 7
def «#7» := 8
def «百分%» := 9
private theorem keptOnlyHere (h : True) : True := h
end AssemblyV5
