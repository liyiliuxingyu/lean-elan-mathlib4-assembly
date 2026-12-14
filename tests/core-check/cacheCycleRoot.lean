-- SPDX-License-Identifier: Apache-2.0
prelude
import CycleA
set_option autoImplicit false

namespace CycleRoot
theorem use (p : Prop) (h : p) : p := CycleA.step p h
end CycleRoot
