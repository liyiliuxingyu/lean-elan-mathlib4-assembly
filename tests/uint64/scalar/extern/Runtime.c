// SPDX-License-Identifier: Apache-2.0
// A comparison host for the official Windows SDK. Only the ordinary
// filesystem entry is executable on a valid Lean input.
#include <stdint.h>
#include <stdio.h>
extern void lean_initialize_runtime_module(void);
extern uint8_t lp_mathlib_Cache_IO_isMathlibRoot(void);

int main(void) {
    lean_initialize_runtime_module();
    uint8_t b = lp_mathlib_Cache_IO_isMathlibRoot();
    if (b > 1) return 3;
    return putchar('0' + b) < 0 || putchar('\n') < 0;
}
