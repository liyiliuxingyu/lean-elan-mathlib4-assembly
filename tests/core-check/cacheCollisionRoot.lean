-- SPDX-License-Identifier: Apache-2.0
prelude
import CacheCollisionA
import CacheCollisionB
set_option autoImplicit false

namespace CollisionRoot
theorem use (p : Prop) (h : p) : p := ClashA.keep p h
end CollisionRoot
