-- SPDX-License-Identifier: Apache-2.0
prelude
import CacheImportMiddle
set_option autoImplicit false

namespace CacheImportRoot

theorem direct (p : Prop) (h : p) : p := CacheImportMiddle.throughMiddle p h

theorem transitive (p : Prop) (h : p) : p := CacheImportLeaf.keep p h

theorem transitiveLevel.{u} {α : Sort u} (P : α → Prop) (x : α) (h : P x) : P x :=
  CacheImportMiddle.throughLevel.{u} P x h

end CacheImportRoot
