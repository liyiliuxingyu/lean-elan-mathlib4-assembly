// SPDX-License-Identifier: Apache-2.0
// The included header names four original definitions and a sparse table.
// Each mask uses one bit per function in source order.
#include <stdint.h>
#include "Values.h"
extern void init_constants(void);
#ifndef OFFICIAL_RUNTIME
extern int counts_ok(void);
#endif

static int compare(uint64_t v, uint32_t m) {
    uint32_t x = (uint32_t)v;
    if (asm_0(v) != (m & 1)) return 1;
    if (asm_1(v) != ((m >> 1) & 1)) return 2;
    if (asm_2(v) != ((m >> 2) & 1)) return 3;
    if (asm_3(v) != (m >> 3)) return 4;
    if (ref0(x) != (m & 1)) return 5;
    if (ref1(x) != ((m >> 1) & 1)) return 6;
    if (ref2(x) != ((m >> 2) & 1)) return 7;
    if (ref3(x) != (m >> 3)) return 8;
    return 0;
}

int main(void) {
#ifdef OFFICIAL_RUNTIME
    extern void lean_initialize_runtime_module(void);
    lean_initialize_runtime_module();
#endif
    init_constants();
    unsigned i = 0, valid = 0, surrogate = 0;
    for (uint32_t x = 0; x < 0x110000; ++x) {
        uint32_t bits = 0;
        if (i < N && rows[i][0] == x) bits = rows[i++][1];
        if (0xd800 <= x && x <= 0xdfff) {
            ++surrogate;
            if (bits) return 9;
        } else {
            ++valid;
        }
        int code = compare(x, bits);
        if (code) return code;
    }
    if (i != N || valid != 1112064 || surrogate != 2048) return 10;
    /* The comparisons below concern C and the standalone ABI only.
       No invalid Char was passed to the Lean interpreter. */
    if (compare(0x110000, 0) || compare(0xffffffff, 0) || compare(~0ULL, 0)) return 11;
    for (i = 0; i < N; ++i) {
        int code = compare(0xffffffff00000000ULL | rows[i][0], rows[i][1]);
        if (code) return code + 12;
    }
#ifndef OFFICIAL_RUNTIME
    if (!counts_ok()) return 22;
#endif
    return 0;
}
