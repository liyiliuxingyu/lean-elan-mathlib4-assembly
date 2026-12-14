// SPDX-License-Identifier: Apache-2.0
// Test driver only. The standalone archive provides all Lean object operations.
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct object O;
struct object {
    int32_t rc;
    uint16_t size;
    uint8_t fields, tag;
    O *field[];
};

extern O *lean_level_mk_succ(O *), *lean_expr_mk_sort(O *), *lean_expr_mk_bvar(O *);
extern O *lean_expr_mk_app(O *,O *), *lean_expr_mk_mdata(O *,O *);
extern O *lean_expr_mk_lambda(O *,O *,O *,uint8_t), *lean_expr_mk_forall(O *,O *,O *,uint8_t);
extern O *lean_expr_mk_let(O *,O *,O *,O *);
extern O *lean_alloc_ctor(unsigned,unsigned,unsigned);
extern uint64_t lean_uint64_mix_hash(uint64_t,uint64_t);
extern void lean_dec(O *);
extern uint64_t asm_live_objects(void);
extern unsigned asm_core_check(O *,O *);
extern O *asm_core_infer(O *);

static O *box(uintptr_t n) { return (O *)(2*n+1); }

static O *name(unsigned i) {
    if (!i) return box(0);
    O *n = lean_alloc_ctor(2, 2, 8);
    n->field[0] = box(0);
    n->field[1] = box(i);
    uint64_t hash = lean_uint64_mix_hash(1723, i);
    memcpy(n->field+2, &hash, 8);
    return n;
}

static O *read_term(char **src) {
    char *p = *src;
    char tag = *p++;
    unsigned n = 0;
    if (strchr("BSLP", tag)) {
        assert(*p >= '0' && *p <= '9');
        n = strtoul(p, &p, 10);
        assert(n < 512);
    }
    assert(!*p || *p == ' ');
    *src = p + (*p != 0);
    if (tag == 'S') {
        O *l = box(0);
        for (unsigned i=0; i<n; i++) l = lean_level_mk_succ(l);
        return lean_expr_mk_sort(l);
    }
    if (tag == 'B') return lean_expr_mk_bvar(box(n));
    O *a = read_term(src);
    if (tag == 'M') return lean_expr_mk_mdata(box(0), a);
    O *b = read_term(src);
    switch (tag) {
        case 'A': return lean_expr_mk_app(a, b);
        case 'P': return lean_expr_mk_forall(name(n), a, b, n);
        case 'L': return lean_expr_mk_lambda(name(n), a, b, n);
        case 'Z': return lean_expr_mk_let(box(0), a, b, read_term(src));
        default: abort();
    }
}

// Send the actual inferred AST to Kernel.isDefEq, without normalizing redexes.
// Binder names are irrelevant for closed de Bruijn terms.
static void write_term(O *e) {
    assert(e && !((uintptr_t)e & 1));
    unsigned start = 0;
    switch (e->tag) {
        case 0:
            assert((uintptr_t)e->field[0] & 1);
            printf("B%zu", (uintptr_t)e->field[0] >> 1);
            return;
        case 3: {
            unsigned n = 0;
            O *level = e->field[0];
            while (level != box(0)) {
                assert(level->tag == 1 && level->fields == 1);
                n++;
                level = level->field[0];
            }
            printf("S%u", n);
            return;
        }
        case 5: putchar('A'); break;
        case 6: case 7:
            printf("%c%u", e->tag == 6 ? 'L' : 'P', *(uint8_t *)(e->field+4));
            start = 1;
            break;
        case 8: putchar('Z'); start = 1; break;
        case 10: putchar('M'); start = 1; break;
        default: abort();
    }
    for (unsigned i=start; i<e->fields; i++) {
        putchar(' ');
        write_term(e->field[i]);
    }
}

int main(int argc, char **argv) {
    int report = argc == 2 && !strcmp(argv[1], "--report");
    if (!report && argc != 1) return 2;
    char *row = NULL;
    size_t cap = 0, count = 0, inferred = 0, accepted = 0;
    while (getline(&row, &cap, stdin) >= 0) {
        row[strcspn(row, "\n")] = 0;
        char *label = strtok(row, "|");
        unsigned inf = atoi(strtok(NULL, "|"));
        unsigned chk = atoi(strtok(NULL, "|"));
        char *a = strtok(NULL, "|");
        char *b = strtok(NULL, "|");
        assert(a && b && !strtok(NULL, "|"));
        O *term = read_term(&a), *expected = read_term(&b);
        assert(!*a && !*b && asm_live_objects() > 0);
        O *ty = asm_core_infer(term);
        unsigned ok = asm_core_check(term, expected);
        if (!report && ((ty != NULL) != inf || ok != chk)) {
            fprintf(stderr, "%s: infer %u / check %u, expected %u / %u\n",
                    label, ty != NULL, ok, inf, chk);
            return 1;
        }
        if (ty && asm_core_check(term, ty) != 1) {
            fprintf(stderr, "%s: inferred type failed self-check\n", label);
            return 1;
        }
        // Round-trip the actual inputs *after* both borrowed calls. The
        // shell driver checks these fields against the original corpus.
        printf("%s|%u|%u|", label, ty != NULL, ok);
        write_term(term);
        putchar('|');
        write_term(expected);
        putchar('|');
        lean_dec(term);
        lean_dec(expected);
        // An owned type must remain a valid AST after releasing both inputs.
        if (ty) {
            write_term(ty);
            lean_dec(ty);
        } else putchar('-');
        putchar('\n');
        if (asm_live_objects()) {
            fprintf(stderr, "%s: %lu live objects after release\n", label, asm_live_objects());
            return 1;
        }
        count++; inferred += ty != NULL; accepted += ok;
    }
    free(row);
    if (!count || ferror(stdin) || fflush(stdout)) return 1;
    fprintf(stderr, "asm_core: %zu cases, %zu inferred, %zu accepted, %zu rejected, no leaks\n",
            count, inferred, accepted, count-accepted);
    return 0;
}
