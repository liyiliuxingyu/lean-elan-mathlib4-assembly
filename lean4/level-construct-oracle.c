// SPDX-License-Identifier: Apache-2.0
// Differential driver only. The same object is linked against both providers.
#include <lean/lean.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

typedef lean_object Obj;
typedef Obj *(*Unary)(Obj *);
typedef Obj *(*Binary)(Obj *, Obj *);
extern void lean_initialize_runtime_module(void);
extern Obj *initialize_Lean_Level(uint8_t, Obj *);
extern uint64_t ticks(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern Obj *lean_level_mk_zero(Obj *);
extern Obj *lean_name_mk_numeral(Obj *, Obj *);
extern Obj *lean_name_mk_string(Obj *, Obj *);

#define CTOR(name, wrapper, fn, ...) \
    extern Obj *lean_level_mk_##name(__VA_ARGS__); \
    extern Obj *l_Lean_mkLevel##wrapper(__VA_ARGS__); \
    extern Obj *l_Lean_Level_##name##___override(__VA_ARGS__); \
    static fn const name[] = {lean_level_mk_##name, l_Lean_mkLevel##wrapper, \
                              l_Lean_Level_##name##___override};
CTOR(param, Param, Unary, Obj *)
CTOR(mvar, MVar, Unary, Obj *)
CTOR(succ, Succ, Unary, Obj *)
CTOR(max, Max, Binary, Obj *, Obj *)
CTOR(imax, IMax, Binary, Obj *, Obj *)
extern Obj *l_Lean_Level_mkData(uint64_t, Obj *, uint8_t, uint8_t);
extern Obj *l_Lean_Level_mkData___boxed(Obj *, Obj *, Obj *, Obj *);
extern Obj *l_Lean_Level_data___override(Obj *);
extern Obj *l_Lean_Level_data___override___boxed(Obj *);
extern uint8_t l_Lean_instBEqData(uint64_t, uint64_t);
extern Obj *l_Lean_instBEqData___boxed(Obj *, Obj *);
#define PROJ(name, type) \
    extern type l_Lean_Level_Data_##name(uint64_t); \
    extern Obj *l_Lean_Level_Data_##name##___boxed(Obj *);
PROJ(hash, uint64_t)
PROJ(depth, uint32_t)
PROJ(hasMVar, uint8_t)
PROJ(hasParam, uint8_t)

static Obj *own(Obj *x) { lean_inc(x); return x; }
static int refs(Obj *x) { return lean_is_scalar(x) ? 0 : x->m_rc; }
static Obj *symbol(const char *name) {
    return lean_name_mk_string(lean_box(0), lean_mk_string(name));
}
static void mark(Obj *x, unsigned mode) {
    if (lean_is_scalar(x)) return;
    if (mode == 1) lean_mark_mt(x);
    if (mode == 2) lean_mark_persistent(x);
}

// Check object layout, pointer identity, heartbeats, reference transfer and release.
static void check(unsigned tag, unsigned abi, Obj *a, Obj *b) {
    unsigned fields = (tag == 2 || tag == 3) ? 2 : 1;
    int ac = refs(a), bc = refs(b);
    own(a);
    if (fields == 2) own(b);
    uint64_t start = ticks();
    Obj *v;
    switch (tag) {
        case 1: v = succ[abi](a); break;
        case 2: v = max[abi](a, b); break;
        case 3: v = imax[abi](a, b); break;
        case 4: v = param[abi](a); break;
        default: v = mvar[abi](a); break;
    }
    uint64_t elapsed = ticks() - start;
    if (lean_is_scalar(v) || lean_ptr_tag(v) != tag || v->m_other != fields ||
        lean_ctor_get(v, 0) != a || (fields == 2 && lean_ctor_get(v, 1) != b))
        abort();
    uint64_t word = lean_ctor_get_uint64(v, 8 * fields);
    printf("%u/%u %u %d %016" PRIx64 " %" PRIu64 " %d %d\n",
           tag, abi, v->m_cs_sz, refs(v), word, elapsed, refs(a), refs(b));
    lean_dec(v);
    if (refs(a) != ac || refs(b) != bc) abort();
}

static void projections(Obj *box, unsigned mode) {
    mark(box, mode);
    int before = refs(box);
    uint64_t x = lean_unbox_uint64(box);
    Obj *other = lean_box_uint64(x ^ (UINT64_C(1) << 48));
    uint64_t start = ticks();
    Obj *h = l_Lean_Level_Data_hash___boxed(own(box));
    unsigned d = lean_unbox(l_Lean_Level_Data_depth___boxed(own(box)));
    unsigned m = lean_unbox(l_Lean_Level_Data_hasMVar___boxed(own(box)));
    unsigned p = lean_unbox(l_Lean_Level_Data_hasParam___boxed(own(box)));
    unsigned eq = lean_unbox(l_Lean_instBEqData___boxed(own(box), own(box)));
    unsigned ne = lean_unbox(l_Lean_instBEqData___boxed(own(box), other));
    printf("proj %016" PRIx64 " %" PRIu64 " %u %u %u %u %u %" PRIu64 " %d\n",
           x, lean_unbox_uint64(h), d, m, p, eq, ne, ticks() - start, refs(box));
    if (refs(box) != before || lean_unbox_uint64(h) != l_Lean_Level_Data_hash(x) ||
        d != l_Lean_Level_Data_depth(x) || m != l_Lean_Level_Data_hasMVar(x) ||
        p != l_Lean_Level_Data_hasParam(x) || eq != l_Lean_instBEqData(x, x) ||
        ne != l_Lean_instBEqData(x, x ^ (UINT64_C(1) << 48))) abort();
    lean_dec(h);
    lean_dec(box);
}

static void sample(unsigned mode) {
    Obj *z = lean_box(0);
    Obj *names[] = {z, symbol("u"), symbol("λ.层"), lean_name_mk_numeral(symbol("p"), lean_box(17)),
        lean_name_mk_numeral(symbol("q"), lean_cstr_to_nat("18446744073709551619"))};
    enum { N = 12 };
    Obj *v[N];
    v[0] = lean_level_mk_zero(z);
    if (v[0] != z) abort();
    v[1] = lean_level_mk_succ(z);
    v[2] = lean_level_mk_param(own(names[1]));
    v[3] = lean_level_mk_mvar(own(names[2]));
    v[4] = lean_level_mk_max(own(v[2]), own(v[3]));
    v[5] = lean_level_mk_imax(own(v[3]), own(v[2]));
    v[6] = lean_level_mk_max(own(v[1]), own(v[1]));
    v[7] = lean_level_mk_imax(z, z);
    v[8] = lean_level_mk_mvar(own(names[4]));
    v[9] = lean_level_mk_succ(own(v[4]));
    v[10] = z;
    for (unsigned i = 0; i < 257; ++i) v[10] = lean_level_mk_succ(v[10]);
    v[11] = lean_level_mk_succ(z);
    // Exercise the upper boundary without allocating almost 2^24 objects.
    lean_ctor_set_uint64(v[11], 8, UINT64_C(0xfffffe01f00dbeef));
    for (unsigned i = 1; i < N; ++i) mark(v[i], mode);
    for (unsigned i = 0; i < 5; ++i) {
        mark(names[i], mode);
        for (unsigned abi = 0; abi < 3; ++abi) {
            check(4, abi, names[i], z);
            check(5, abi, names[i], z);
        }
    }
    for (unsigned i = 0; i < N; ++i) {
        for (unsigned abi = 0; abi < 3; ++abi) {
            check(1, abi, v[i], z);
            for (unsigned j = 0; j < N; ++j) {
                check(2, abi, v[i], v[j]);
                check(3, abi, v[i], v[j]);
            }
        }
        uint64_t start = ticks();
        Obj *a = l_Lean_Level_data___override(v[i]);
        Obj *b = l_Lean_Level_data___override___boxed(own(v[i]));
        printf("data %u %016" PRIx64 " %016" PRIx64 " %" PRIu64 " %d %d %d\n",
               i, lean_unbox_uint64(a), lean_unbox_uint64(b), ticks() - start,
               refs(v[i]), refs(a), refs(b));
        lean_dec(a);
        lean_dec(b);
    }
    for (unsigned i = 0; i < N; ++i) lean_dec(v[i]);
    for (unsigned i = 0; i < 5; ++i) lean_dec(names[i]);
    static const unsigned depths[] = {0, 1, 255, 256, 65536, 0xfffffe, 0xffffff};
    for (unsigned i = 0; i < sizeof depths / sizeof *depths; ++i) {
        Obj *d = lean_box(depths[i]);
        for (unsigned f = 0; f < 4; ++f) {
            uint64_t h = UINT64_C(0xdeadbeef89abcdef) * (i + 1) + f;
            Obj *boxed = lean_box_uint64(h);
            mark(boxed, mode);
            uint64_t start = ticks();
            Obj *a = l_Lean_Level_mkData(h, d, f & 1, f >> 1);
            Obj *b = l_Lean_Level_mkData___boxed(own(boxed), d, lean_box(f & 1), lean_box(f >> 1));
            printf("pack %016" PRIx64 " %016" PRIx64 " %" PRIu64 " %d\n",
                   lean_unbox_uint64(a), lean_unbox_uint64(b), ticks() - start, refs(boxed));
            lean_dec(boxed);
            lean_dec(b);
            projections(a, mode);
        }
    }
}

static void overflow(void) {
    Obj *x = lean_level_mk_succ(lean_box(0));
    lean_ctor_set_uint64(x, 8, UINT64_C(0xffffff0387654321));
    check(1, 0, x, lean_box(0));
    check(2, 1, x, x);
    check(3, 2, lean_box(0), x);
    lean_dec(x);
    Obj *big = lean_cstr_to_nat("9223372036854775808");
    Obj *a = l_Lean_Level_mkData(99, lean_box(0x1000000), 1, 0);
    Obj *b = l_Lean_Level_mkData___boxed(lean_box_uint64(42), own(big), lean_box(0), lean_box(1));
    printf("overflow %" PRIu64 " %" PRIu64 " %d %d %d\n",
           lean_unbox_uint64(a), lean_unbox_uint64(b), refs(a), refs(b), refs(big));
    lean_dec(big);
    lean_dec(a);
    lean_dec(b);
}

int main(void) {
    lean_initialize_runtime_module();
    Obj *result = initialize_Lean_Level(1, lean_box(0));
    if (lean_io_result_is_error(result)) return 1;
    lean_dec(result);
    lean_io_mark_end_initialization();
    for (unsigned mode = 0; mode < 3; ++mode) sample(mode);
    overflow();
    return 0;
}
