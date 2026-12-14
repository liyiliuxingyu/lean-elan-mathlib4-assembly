// SPDX-License-Identifier: Apache-2.0
// Verification only. Compare stock and renamed assembly in the same executable.
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <lean/lean.h>

typedef lean_object Obj;
extern void lean_initialize_runtime_module(void);
extern uint64_t ticks(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern Obj *lean_list_to_array(Obj *, Obj *);
extern Obj *lean_array_to_list_impl(Obj *, Obj *);
extern Obj *l_List_toArrayAux___rarg(Obj *, Obj *);

// Use the actual static inline functions in the pinned release header.
static int use_asm;
#define OP(f) (use_asm ? asm_##f : f)
#define DECL(f) extern __typeof__(f) asm_##f
DECL(l_List_toArrayAux___rarg);
DECL(lean_alloc_array);
DECL(lean_array_byte_size);
DECL(lean_array_capacity);
DECL(lean_array_cptr);
DECL(lean_array_data_byte_size);
DECL(lean_array_fget);
DECL(lean_array_fset);
DECL(lean_array_fswap);
DECL(lean_array_get_core);
DECL(lean_array_get_size);
DECL(lean_array_mk);
DECL(lean_array_pop);
DECL(lean_array_push);
DECL(lean_array_set_core);
DECL(lean_array_set_size);
DECL(lean_array_size);
DECL(lean_array_swap);
DECL(lean_array_sz);
DECL(lean_array_to_list);
DECL(lean_array_to_list_impl);
DECL(lean_array_uget);
DECL(lean_array_uset);
DECL(lean_array_uswap);
DECL(lean_copy_array);
DECL(lean_copy_expand_array);
DECL(lean_ensure_exclusive_array);
DECL(lean_list_to_array);
DECL(lean_mk_array);
DECL(lean_mk_empty_array);
DECL(lean_mk_empty_array_with_capacity);

static Obj *own(Obj *p) { lean_inc(p); return p; }
static Obj *item(size_t i, Obj *x) {
    return i % 3 ? lean_box(7*i+11) : own(x);
}
static Obj *list(size_t n, Obj *x) {
    Obj *p = lean_box(0);
    while (n) {
        Obj *c = lean_alloc_ctor(1, 2, 0);
        lean_ctor_set(c, 0, item(--n, x));
        lean_ctor_set(c, 1, p);
        p = c;
    }
    return p;
}
static Obj *array(size_t n, size_t cap, Obj *x) {
    Obj *a = lean_alloc_array(n, cap);
    for (size_t i = 0; i < n; ++i) lean_array_set_core(a, i, item(i, x));
    return a;
}

static void show(Obj *v, Obj *x) {
    if (v == x) printf(" x");
    else if (lean_is_scalar(v)) printf(" %zu", lean_unbox(v));
    else abort();
}
static void dump(Obj *v, Obj *x) {
    if (!lean_is_scalar(v) && lean_is_array(v)) {
        printf(" A %d %u %u %zu %zu", v->m_rc, v->m_cs_sz, v->m_other,
               lean_array_size(v), lean_array_capacity(v));
        for (size_t i = 0; i < lean_array_size(v); ++i)
            show(lean_array_get_core(v, i), x);
    } else {
        printf(" L");
        while (!lean_is_scalar(v)) {
            if (v->m_tag != 1 || v->m_other != 2 || v->m_cs_sz != 24) abort();
            printf(":%d", v->m_rc);
            show(lean_ctor_get(v, 0), x);
            v = lean_ctor_get(v, 1);
        }
        if (v != lean_box(0)) abort();
    }
}

// Modes: ST unique, ST retained, MT last, MT retained, persistent.
static void sample(unsigned op, unsigned mode, size_t n, size_t spare) {
    Obj *x = lean_box_uint64(42);
    Obj *a = NULL, *xs = NULL, *r;
    if (op == 6 || op == 7) a = list(n, x);
    else if (op == 8) { a = array(4, 4+spare, x); xs = list(n, x); }
    else if (op != 0) a = array(n, n+spare, x);
    Obj *root = a ? a : x;
    if (!lean_is_scalar(root)) {
        if (mode == 2 || mode == 3) lean_mark_mt(root);
        if (mode == 4) lean_mark_persistent(root);
    }
    int retained = a && (mode == 1 || mode == 3);
    if (retained) lean_inc(a);
    uintptr_t input = (uintptr_t)a;
    uint64_t t = ticks();
    switch (op) {
    case 0: r = OP(lean_mk_array)(lean_box(n), mode == 0 ? lean_box(42) : own(x)); break;
    case 1: r = OP(lean_copy_expand_array)(a, false); break;
    case 2: r = OP(lean_copy_expand_array)(a, true); break;
    case 3: r = OP(lean_array_push)(a, own(x)); break;
    case 4: r = OP(lean_array_to_list)(a); break;
    case 5: r = OP(lean_array_to_list_impl)(lean_box(0), a); break;
    case 6: r = OP(lean_array_mk)(a); break;
    case 7: r = OP(lean_list_to_array)(lean_box(0), a); break;
    default: r = OP(l_List_toArrayAux___rarg)(xs, a); break;
    }
    t = ticks() - t;
    printf("%u %u %zu %zu %" PRIu64 " %d %d", op, mode, n, spare, t,
           input == (uintptr_t)r, x->m_rc);
    dump(r, x);
    if (retained) { dump(a, x); lean_dec(a); }
    lean_dec(r);
    printf(" end=%d\n", x->m_rc);
    if (x->m_rc != 1 && x->m_rc != -1 && x->m_rc != 0) abort();
    lean_dec(x);
}

// Independent inputs also cover the low-level header operations.  Read and
// release two owned lookups, and check that the borrowed lookup stays live.
static void inline_sample(unsigned op, unsigned mode, size_t size) {
    size_t n = size == 0 && op != 4 && op != 11 ? 1 : size;
    Obj *x = lean_box_uint64(99);
    Obj *a = op % 2 ? OP(lean_alloc_array)(0, n+5)
                    : OP(lean_mk_empty_array_with_capacity)(lean_box(n+5));
    OP(lean_array_set_size)(a, n);
    for (size_t i = 0; i < n; ++i) OP(lean_array_set_core)(a, i, item(i,x));
    if (mode == 2 || mode == 3) lean_mark_mt(a);
    if (mode == 4) lean_mark_persistent(a);
    int retained = mode == 1 || mode == 3;
    if (retained) lean_inc(a);
    printf("inline %u %u %zu %zu %zu %zu %zu %zu %d", op, mode, size,
           OP(lean_array_size)(a), OP(lean_array_capacity)(a),
           OP(lean_array_byte_size)(a), OP(lean_array_data_byte_size)(a),
           lean_unbox(OP(lean_array_get_size)(a)), OP(lean_array_cptr)(a) == lean_array_cptr(a));
    if (n) {
        Obj *v = OP(lean_array_get_core)(a, 0);
        Obj *v1 = OP(lean_array_uget)(a, 0);
        Obj *v2 = OP(lean_array_fget)(a, lean_box(0));
        printf(" reads=%d rc=%d", v == x && v1 == x && v2 == x, x->m_rc);
        lean_dec(v1);
        lean_dec(v2);
    }
    uintptr_t input = (uintptr_t)a;
    uint64_t t = ticks();
    Obj *r;
    switch (op) {
    case 0: r = OP(lean_copy_array)(a); break;
    case 1: r = OP(lean_ensure_exclusive_array)(a); break;
    case 2: r = OP(lean_array_uset)(a, 0, lean_box(999)); break;
    case 3: r = OP(lean_array_fset)(a, lean_box(n-1), own(x)); break;
    case 4: r = OP(lean_array_pop)(a); break;
    case 5: r = OP(lean_array_uswap)(a, 0, n-1); break;
    case 6: r = OP(lean_array_fswap)(a, lean_box(n-1), lean_box(0)); break;
    case 7: r = OP(lean_array_swap)(a, lean_box(0), lean_box(n-1)); break;
    case 8: r = OP(lean_array_swap)(a, lean_box(n), lean_box(0)); break;
    case 9: {
        Obj *huge = lean_uint64_to_nat(UINT64_MAX);
        r = OP(lean_array_swap)(a, lean_box(0), huge);
        lean_dec(huge);
        break;
    }
    case 10: r = OP(lean_array_swap)(a, lean_box(0), lean_box(0)); break;
    default: r = OP(lean_array_sz)(a); break;
    }
    printf(" hb=%" PRIu64 " alias=%d rc=%d", ticks()-t, input == (uintptr_t)r, x->m_rc);
    if (op == 11) printf(" sz=%zu", lean_unbox(r));
    else dump(r,x);
    if (retained) { dump(a,x); lean_dec(a); }
    lean_dec(r);
    printf(" end=%d\n", x->m_rc);
    if (x->m_rc != 1 && x->m_rc != -1 && x->m_rc != 0) abort();
    lean_dec(x);
}

int main(int argc, char **argv) {
    if (argc != 2 || (strcmp(argv[1],"stock") && strcmp(argv[1],"asm"))) return 2;
    use_asm = !strcmp(argv[1],"asm");
    lean_initialize_runtime_module();
    Obj *empty = OP(lean_mk_empty_array)();
    if (lean_array_capacity(empty) || lean_array_size(empty)) abort();
    lean_dec(empty);
    const size_t sizes[] = {0,1,2,3,4,5,6,7,8,9,14,15,16,17,31,32,33,63,64,65,
                            127,128,129,255,256,257,511,512,513,1024};
    for (unsigned i = 0; i < sizeof sizes / sizeof *sizes; ++i)
        for (unsigned mode = 0; mode < 5; ++mode)
            for (unsigned op = 0; op < 21; ++op) {
                if (op >= 9) { inline_sample(op-9, mode, sizes[i]); continue; }
                size_t n = sizes[i], base = op == 8 ? 4 : n;
                sample(op, mode, n, 0);
                if ((1 <= op && op <= 3) || op == 8) {
                    // Both sides of the shared 2*size+1 growth threshold.
                    sample(op, mode, n, base);
                    sample(op, mode, n, base+1);
                    sample(op, mode, n, base+12);
                }
            }
    return 0;
}
