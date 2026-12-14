-- SPDX-License-Identifier: Apache-2.0
prelude
import CacheImportLeaf
set_option autoImplicit false

namespace CacheImportMiddle

theorem throughMiddle (p : Prop) (h : p) : p := CacheImportLeaf.keep p h

theorem throughLevel.{u} {α : Sort u} (P : α → Prop) (x : α) (h : P x) : P x :=
  CacheImportLeaf.abstractLevel.{u} P x h

end CacheImportMiddle
