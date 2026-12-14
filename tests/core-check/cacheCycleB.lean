-- SPDX-License-Identifier: Apache-2.0
prelude
import CycleX
set_option autoImplicit false

namespace CycleB
theorem step (p : Prop) (h : p) : p := CycleX.keep p h
end CycleB
