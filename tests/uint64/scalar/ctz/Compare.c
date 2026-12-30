// SPDX-License-Identifier: Apache-2.0
// ref64 and ref32 are aliases for the two pinned, unmodified C definitions.
// Build this file separately from both C functions and both generated objects.
#include <stdint.h>
extern uint8_t ref64(uint64_t, uint8_t);
extern uint8_t ref32(uint32_t, uint8_t);
extern uint64_t asm_0(uint64_t, uint64_t);
extern uint64_t asm_1(uint64_t, uint64_t);

static uint64_t comparisons;
static uint64_t guarded;

/* Check the narrowed input BEFORE invoking either original partial function. */
static int compare64(uint64_t value, uint64_t counter) {
    if (value == 0) {
        ++guarded;
        return asm_0(value, counter) != 256;
    }
    ++comparisons;
    return asm_0(value, counter) != ref64(value, (uint8_t)counter);
}
static int compare32(uint64_t value, uint64_t counter) {
    uint32_t x = (uint32_t)value;
    if (x == 0) {
        ++guarded;
        return asm_1(value, counter) != 256;
    }
    ++comparisons;
    return asm_1(value, counter) != ref32(x, (uint8_t)counter);
}

int main(void) {
    for (uint64_t c = 0; c < 256; ++c) {
        uint64_t k = c | 0xfedcba9876543200ULL;
        if (compare64(0, k) || compare32(0, c) || compare32(1ULL << 32, k)) return 1;
        /* Every nonzero 16-bit value with every possible starting byte. */
        for (uint64_t x = 1; x < 65536; ++x) {
            if (compare64(x, k) || compare32(0xfadebad000000000ULL | x, c)) return 2;
        }
        /* Place the first set bit at every position. Include singletons,
           full high tails and nontrivial tails. All shifts use unsigned
           words and are strictly smaller than the width of the operand. */
        for (uint64_t i = 0; i < 64; ++i) {
            uint64_t tail = i == 0 ? 1 : i == 1 ? ~0ULL :
                (0xc814b542ab731669ULL * (i + c * 257) | 1);
            for (unsigned n = 0; n < 64; ++n) {
                if (compare64(tail << n, c)) return 3;
                if (n < 32 && compare32(tail << n, k)) return 4;
            }
        }
    }
    return comparisons == 35126784 && guarded == 768 ? 0 : 5;
}
