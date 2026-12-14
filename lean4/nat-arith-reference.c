// SPDX-License-Identifier: Apache-2.0
// Test only. Expose the inline functions in the pinned release's own header.
#include <lean/lean.h>
#define UNARY(name, type) lean_object *reference_##name(type a) { return lean_##name(a); }
#define BINARY(name) lean_object *reference_##name(lean_object *a, lean_object *b) { return lean_##name(a, b); }
UNARY(unsigned_to_nat, unsigned)
UNARY(uint64_to_nat, uint64_t)
UNARY(usize_to_nat, size_t)
UNARY(nat_pred, lean_object *)
UNARY(nat_succ, lean_object *)
BINARY(nat_add)
BINARY(nat_sub)
BINARY(nat_mul)
BINARY(nat_div)
BINARY(nat_mod)
BINARY(nat_land)
BINARY(nat_lor)
BINARY(nat_lxor)
