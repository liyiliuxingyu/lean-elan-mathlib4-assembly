// SPDX-License-Identifier: Apache-2.0
// Oracle linked only by the optional test target with pinned Mathlib output.
#define _POSIX_C_SOURCE 200809L
#include <lean/lean.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern void lean_initialize_runtime_module(void);
extern lean_object *l_Nat_log(lean_object *, lean_object *);
extern lean_object *l_Nat_clog(lean_object *, lean_object *);

int main(void) {
    char *line = NULL;
    size_t size = 0;
    lean_initialize_runtime_module();
    lean_io_mark_end_initialization();
    while (getline(&line, &size, stdin) >= 0) {
        char *n = strchr(line, ' ');
        if (!n) return 1;
        *n++ = '\0';
        n[strcspn(n, "\n")] = '\0';
        lean_object *base = lean_cstr_to_nat(line);
        lean_object *value = lean_cstr_to_nat(n);
        lean_object *floor = l_Nat_log(base, value);
        lean_object *ceil = l_Nat_clog(base, value);
        // The exponent is at most the bit length of a test input.
        if (!lean_is_scalar(floor) || !lean_is_scalar(ceil)) return 1;
        printf("%zu %zu\n", lean_unbox(floor), lean_unbox(ceil));
        lean_dec(value);
        lean_dec(base);
    }
    free(line);
    return ferror(stdin) || fclose(stdout) != 0;
}
