// SPDX-License-Identifier: Apache-2.0
#include <stdint.h>

struct Order {
    uint8_t (*reference)(uint8_t, uint8_t);
    uint64_t (*generated)(uint64_t, uint64_t);
    uint8_t bits[5];
};
struct Slice {
    uint8_t (*reference)(uint32_t);
    uint64_t (*generated)(uint64_t);
    uint8_t data[7];
};
#include "Values.h"
#define LENGTH(a) (sizeof(a)/sizeof((a)[0]))

static int le(const uint8_t *bits, uint8_t a, uint8_t b) {
    if (a == 0) return bits[b == 1 ? 0 : 1];
    if (a == 1) return bits[2];
    return bits[b == 2 ? 3 : 4];
}

static int order(const struct Order *t, uint64_t a, uint64_t b) {
    int ab = le(t->bits, a, b);
    int ba = le(t->bits, b, a);
    uint64_t comparison = (ab && !ba) ? 0 : (ab && ba) ? 1 : 2;
    return t->reference(a,b) != comparison || t->generated(a,b) != comparison;
}

static int slice(const struct Slice *t, uint64_t c) {
    uint64_t expected = 1;
    for (unsigned j = t->data[5]; j < t->data[6]; j++)
        if (t->data[j] == (uint32_t)c) expected = 0;
    return t->reference(c) != expected || t->generated(c) != expected;
}

int main(void) {
#ifdef OFFICIAL_RUNTIME
    extern void lean_initialize_runtime_module(void);
    lean_initialize_runtime_module();
#endif
    if (LENGTH(orders) != 32 || LENGTH(slices) != 22) return 2;
    for (unsigned t = 0; t < LENGTH(orders); t++)
        for (unsigned i = 0; i < 65536; i++)
            if (order(orders+t,i >> 8,i & 255)) return 3;
    for (unsigned t = 0; t < LENGTH(slices); t++)
        for (unsigned c = 0; c < 0x110000; c++)
            if (slice(slices+t,c)) return 4;
    const uint64_t extra[] = {
        256, 257, 258, 0x100000024ULL, 0x10000007bULL, 0xffffffffffffffffULL
    };
    for (unsigned j = 0; j < LENGTH(extra); j++) {
        if (order(orders,extra[j],extra[LENGTH(extra)-j-1])) return 5;
        if (slice(slices,extra[j])) return 6;
    }
#ifndef OFFICIAL_RUNTIME
    extern int counts_ok(void);
    if (!counts_ok()) return 7;
#endif
    return 0;
}
