-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false

namespace CycleX
theorem keep (p : Prop) (h : p) : p := h
end CycleX
