// SPDX-License-Identifier: Apache-2.0
// Build identical drivers against the stock Lean DSO and the replacement objects.
#include <lean/lean.h>
#include <inttypes.h>
#include <stdio.h>

typedef lean_object Obj;
extern void lean_initialize_runtime_module(void);
extern Obj *initialize_Lean_Level(uint8_t, Obj *);
extern uint64_t heartbeats(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern Obj *lean_level_mk_param(Obj *);
extern Obj *lean_level_mk_mvar(Obj *);
extern Obj *lean_level_mk_succ(Obj *);
extern Obj *lean_level_mk_max(Obj *, Obj *);
extern Obj *lean_level_mk_imax(Obj *, Obj *);
extern Obj *lean_name_mk_numeral(Obj *, Obj *);
extern Obj *lean_name_mk_string(Obj *, Obj *);
extern uint8_t lean_level_eq(Obj *, Obj *);
extern Obj *l_Lean_Level_beq___boxed(Obj *, Obj *);
extern Obj *l_Lean_Level_ctorToNat(Obj *);
extern Obj *l_Lean_Level_ctorToNat___boxed(Obj *);

#define PREDICATES(X) X(isZero) X(isSucc) X(isMax) X(isIMax) X(isMaxIMax) X(isParam) X(isMVar) X(isExplicit)
#define DECLARE(name) extern uint8_t l_Lean_Level_##name(Obj *); extern Obj *l_Lean_Level_##name##___boxed(Obj *);
PREDICATES(DECLARE)
#define RAW(name) l_Lean_Level_##name,
#define BOXED(name) l_Lean_Level_##name##___boxed,
static uint8_t (*const predicates[])(Obj *) = { PREDICATES(RAW) };
static Obj *(*const boxed[])(Obj *) = { PREDICATES(BOXED) };

static Obj *own(Obj *obj) { lean_inc(obj); return obj; }
static Obj *chain(Obj *base, unsigned length) {
    while (length--) base = lean_level_mk_succ(base);
    return base;
}
static int refs(Obj *obj) { return lean_is_scalar(obj) ? 0 : obj->m_rc; }
static Obj *symbol(const char *s) {
    return lean_name_mk_string(lean_box(0), lean_mk_string(s));
}

enum { COUNT = 24 };
static void build(Obj **v) {
    v[0] = lean_box(0);
    v[1] = chain(v[0], 1);
    v[2] = lean_level_mk_param(symbol("x"));
    v[3] = lean_level_mk_mvar(symbol("x"));
    v[4] = lean_level_mk_param(symbol("x"));
    v[5] = lean_level_mk_param(symbol("y"));
    v[6] = lean_level_mk_max(own(v[2]), own(v[3]));
    v[7] = lean_level_mk_max(own(v[4]), lean_level_mk_mvar(symbol("x")));
    v[8] = lean_level_mk_max(own(v[3]), own(v[2]));
    v[9] = lean_level_mk_imax(own(v[2]), own(v[3]));
    v[10] = lean_level_mk_imax(own(v[4]), lean_level_mk_mvar(symbol("x")));
    v[11] = chain(v[0], 256);
    v[12] = chain(v[0], 256);
    v[13] = chain(own(v[2]), 4);
    v[14] = chain(own(v[3]), 4);
    v[15] = chain(lean_level_mk_max(v[0], v[0]), 4);
    // Official constructors produce equal cached name hashes for these numbers.
    v[16] = lean_level_mk_param(lean_name_mk_numeral(v[0], lean_box(17)));
    v[17] = lean_level_mk_param(lean_name_mk_numeral(v[0],
            lean_cstr_to_nat("340282366920938463463374607431768211457")));
    // Force just the root hash to match, retaining real child objects and depths.
    v[18] = lean_level_mk_max(own(v[2]), own(v[5]));
    v[19] = lean_level_mk_max(own(v[5]), own(v[3]));
    v[20] = lean_level_mk_max(own(v[2]), own(v[13]));
    for (int i = 18; i <= 20; ++i) {
        unsigned off = 2 * sizeof(Obj *);
        lean_ctor_set_uint32(v[i], off, lean_ctor_get_uint32(v[6], off));
    }
    v[21] = lean_level_mk_mvar(symbol("x"));
    v[22] = lean_level_mk_imax(own(v[6]), own(v[9]));
    v[23] = lean_level_mk_imax(own(v[7]), own(v[10]));
}

static void sample(unsigned mode) {
    Obj *v[COUNT];
    build(v);
    for (int i = 1; i < COUNT; ++i) {
        if (mode == 1) lean_mark_mt(v[i]);
        if (mode == 2) lean_mark_persistent(v[i]);
    }
    for (unsigned i = 0; i < COUNT; ++i) {
        for (unsigned op = 0; op <= sizeof predicates / sizeof *predicates; ++op) {
            for (unsigned consume = 0; consume < 2; ++consume) {
                Obj *a = consume ? own(v[i]) : v[i];
                uint64_t start = heartbeats();
                unsigned answer;
                if (op == sizeof predicates / sizeof *predicates)
                    answer = lean_unbox(consume ? l_Lean_Level_ctorToNat___boxed(a) : l_Lean_Level_ctorToNat(a));
                else
                    answer = consume ? lean_unbox(boxed[op](a)) : predicates[op](a);
                printf("%u %u unary %u %u %u %" PRIu64 " %d\n",
                       mode, i, op, consume, answer, heartbeats() - start, refs(v[i]));
            }
        }
        for (unsigned j = 0; j < COUNT; ++j) {
            for (unsigned consume = 0; consume < 2; ++consume) {
                Obj *a = consume ? own(v[i]) : v[i];
                Obj *b = consume ? own(v[j]) : v[j];
                uint64_t start = heartbeats();
                unsigned answer = consume ? lean_unbox(l_Lean_Level_beq___boxed(a, b)) : lean_level_eq(a, b);
                printf("%u %u eq %u %u %u %" PRIu64 " %d %d\n",
                       mode, i, j, consume, answer, heartbeats() - start, refs(v[i]), refs(v[j]));
            }
        }
    }
    // The boxed comparator takes the last references to both roots.
    Obj *left = lean_level_mk_succ(own(v[2]));
    Obj *right = lean_level_mk_succ(own(v[2]));
    if (mode == 1) { lean_mark_mt(left); lean_mark_mt(right); }
    uint64_t start = heartbeats();
    unsigned answer = lean_unbox(l_Lean_Level_beq___boxed(left, right));
    printf("%u last %u %" PRIu64 " %d\n", mode, answer, heartbeats() - start, refs(v[2]));
    for (unsigned i = 0; i < COUNT; ++i) lean_dec(v[i]);
}

int main(void) {
    lean_initialize_runtime_module();
    Obj *result = initialize_Lean_Level(1, lean_box(0));
    if (lean_io_result_is_error(result)) return 1;
    lean_dec(result);
    lean_io_mark_end_initialization();
    for (unsigned mode = 0; mode < 3; ++mode) sample(mode);
    return 0;
}
