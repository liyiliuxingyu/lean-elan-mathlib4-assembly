-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false

namespace CacheImportLeaf

theorem keep (p : Prop) (h : p) : p := h

theorem abstractLevel.{u} {α : Sort u} (P : α → Prop) (x : α) (h : P x) : P x := h

end CacheImportLeaf
