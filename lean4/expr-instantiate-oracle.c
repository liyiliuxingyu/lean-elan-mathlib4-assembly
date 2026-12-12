// SPDX-License-Identifier: Apache-2.0
// Invoke the stock DSO and renamed assembly on the same borrowed inputs.
#include <lean/lean.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef lean_object Obj;
extern void lean_initialize_runtime_module(void);
extern Obj *initialize_Lean_Expr(uint8_t, Obj *);
extern uint64_t heartbeats(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern Obj *lean_expr_mk_bvar(Obj *);
extern Obj *lean_expr_mk_sort(Obj *);
extern Obj *lean_expr_mk_lambda(Obj *, Obj *, Obj *, uint8_t);
extern Obj *lean_expr_mk_forall(Obj *, Obj *, Obj *, uint8_t);
extern Obj *l_Lean_mkLet(Obj *, Obj *, Obj *, Obj *, uint8_t);
extern Obj *lean_expr_mk_app(Obj *, Obj *);
extern Obj *lean_expr_mk_mdata(Obj *, Obj *);
extern Obj *lean_expr_mk_proj(Obj *, Obj *, Obj *);
extern uint8_t lean_expr_equal(Obj *, Obj *);

#define PAIR(sym, ...) extern Obj *sym(__VA_ARGS__); extern Obj *asm_##sym(__VA_ARGS__)
PAIR(lean_expr_instantiate1, Obj *, Obj *);
PAIR(lean_expr_instantiate, Obj *, Obj *);
PAIR(lean_expr_instantiate_rev, Obj *, Obj *);
PAIR(lean_expr_instantiate_range, Obj *, Obj *, Obj *, Obj *);
PAIR(lean_expr_instantiate_rev_range, Obj *, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_instantiate1___boxed, Obj *, Obj *);
PAIR(l_Lean_Expr_instantiate___boxed, Obj *, Obj *);
PAIR(l_Lean_Expr_instantiateRev___boxed, Obj *, Obj *);
PAIR(l_Lean_Expr_instantiateRange___boxed, Obj *, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_instantiateRevRange___boxed, Obj *, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_betaRev, Obj *, Obj *, uint8_t, uint8_t);
PAIR(l_Lean_Expr_betaRev___boxed, Obj *, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_beta, Obj *, Obj *);
PAIR(l_Lean_Expr_headBeta, Obj *);
PAIR(l_Array_reverse___rarg, Obj *);

static Obj *own(Obj *e) { lean_inc(e); return e; }
static Obj *var(size_t n) { return lean_expr_mk_bvar(lean_box(n)); }
static Obj *sort(void) { return lean_expr_mk_sort(lean_box(0)); }
static Obj *lam(Obj *b) { return lean_expr_mk_lambda(lean_box(0), sort(), b, 2); }
static Obj *meta(Obj *b) { return lean_expr_mk_mdata(lean_box(0), b); }
static Obj *letE(Obj *v, Obj *b) { return l_Lean_mkLet(lean_box(0), sort(), v, b, 1); }
static Obj *app(Obj *f, Obj *a) { return lean_expr_mk_app(f, a); }
static void mark(Obj *e, unsigned mode) {
    if (mode == 1) lean_mark_mt(e);
    if (mode == 2) lean_mark_persistent(e);
}

static Obj *fixture(unsigned k) {
    switch (k) {
    case 0: return sort();
    case 1: return var(0);
    case 2: return var(1);
    case 3: return var(4);
    case 4: return var(1048574);
    case 5: return app(var(5), var(13));
    case 6: return lam(var(0));
    case 7: return lam(var(1));
    case 8: return lam(lam(app(var(1), var(0))));
    case 9: return meta(lam(letE(var(0), lam(app(var(1), var(2))))));
    case 10: return letE(lam(var(0)), var(0));
    case 11: return app(meta(lam(var(0))), var(5));
    case 12: return app(app(lam(lam(var(1))), var(3)), var(5));
    case 13: return app(lam(lam(app(var(1), var(0)))), var(0));
    case 14: return lean_expr_mk_forall(lean_box(0), var(0), letE(var(1), var(2)), 3);
    case 15: return lean_expr_mk_proj(lean_box(0), lean_box(1), app(var(1), var(0)));
    case 16: {
        Obj *shared = app(var(1), var(2));
        Obj *result = app(own(shared), lam(own(shared)));
        return app(result, shared);
    }
    case 17: {
        Obj *body = var(256);
        for (unsigned i = 0; i < 256; ++i) body = lam(body);
        return body;
    }
    case 18: {
        Obj *e = sort();
        for (unsigned i = 0; i < 90; ++i) {
            Obj *arg = var(i % 8);
            e = app(e, app(own(arg), arg));
        }
        return e;
    }
    case 19: return app(lam(var(0)), app(lam(var(0)), var(4)));
    case 20: return lam(meta(lam(letE(var(2), app(var(0), var(3))))));
    default: return letE(var(2), letE(var(0), meta(lam(app(var(1), var(2))))));
    }
}

static Obj *arguments(unsigned n) {
    Obj *arr = lean_alloc_array(n, n);
    for (unsigned i = 0; i < n; ++i) {
        Obj *e;
        switch (i) {
        case 0: e = app(var(0), var(2)); break;
        case 1: e = lam(var(0)); break;
        case 2: e = var(1048000); break;
        case 3: e = meta(var(7)); break;
        default: e = var(i); break;
        }
        lean_array_set_core(arr, i, e);
    }
    return arr;
}

typedef struct {
    unsigned id, low, high, flags;
} Trial;
static Obj *run(unsigned native, Trial t, Obj *x, Obj *a) {
#define OP(name) (native ? asm_##name : name)
    Obj *lo = lean_box(t.low), *hi = lean_box(t.high);
    switch (t.id) {
    case 0: return OP(lean_expr_instantiate1)(x, lean_array_get_core(a, t.low));
    case 1: return OP(l_Lean_Expr_instantiate1___boxed)(own(x), own(lean_array_get_core(a, t.low)));
    case 2: return OP(lean_expr_instantiate)(x, a);
    case 3: return OP(l_Lean_Expr_instantiate___boxed)(own(x), own(a));
    case 4: return OP(lean_expr_instantiate_rev)(x, a);
    case 5: return OP(l_Lean_Expr_instantiateRev___boxed)(own(x), own(a));
    case 6: return OP(lean_expr_instantiate_range)(x, lo, hi, a);
    case 7: return OP(l_Lean_Expr_instantiateRange___boxed)(own(x), lo, hi, own(a));
    case 8: return OP(lean_expr_instantiate_rev_range)(x, lo, hi, a);
    case 9: return OP(l_Lean_Expr_instantiateRevRange___boxed)(own(x), lo, hi, own(a));
    case 10: return OP(l_Lean_Expr_betaRev)(own(x), a, t.flags & 1, t.flags >> 1);
    case 11: return OP(l_Lean_Expr_betaRev___boxed)(own(x), own(a), lean_box(t.flags & 1), lean_box(t.flags >> 1));
    case 12: return OP(l_Lean_Expr_beta)(own(x), own(a));
    default: return OP(l_Lean_Expr_headBeta)(own(x));
    }
}

static unsigned comparisons;
static void compare(Trial t, unsigned mode, unsigned index, Obj *x, Obj *a) {
    int xrc = x->m_rc, arc = a->m_rc;
    uint64_t start = heartbeats();
    Obj *stock = run(0, t, x, a);
    uint64_t stamp = heartbeats();
    Obj *repl = run(1, t, x, a);
    uint64_t elapsed = heartbeats() - stamp;
    int ok = lean_expr_equal(stock, repl) && ((stock == x) == (repl == x)) && stamp - start == elapsed;
    for (size_t i = 0; i < lean_array_size(a); ++i) {
        Obj *arg = lean_array_get_core(a, i);
        ok &= ((stock == arg) == (repl == arg));
    }
    lean_dec(stock);
    lean_dec(repl);
    if (!ok || x->m_rc != xrc || a->m_rc != arc) {
        fprintf(stderr, "Expr mismatch mode %u fixture %u op %u range %u..%u flags %u n %zu heartbeat %" PRIu64 "/%" PRIu64 "\n",
                mode, index, t.id, t.low, t.high, t.flags, lean_array_size(a), stamp - start, elapsed);
        exit(1);
    }
    ++comparisons;
}

// Test a final reference, including destruction of the original parent and
// array. Hold one independent reference only to the expected result.
static void check_last_owner(unsigned native, unsigned op) {
    Obj *value = var(19);
    Obj *args = lean_alloc_array(1, 1);
    lean_array_set_core(args, 0, own(value));
    Obj *result;
    switch (op) {
    case 0: result = OP(l_Lean_Expr_instantiate___boxed)(var(0), args); break;
    case 1: result = OP(l_Lean_Expr_beta)(lam(var(0)), args); break;
    case 2: result = OP(l_Lean_Expr_betaRev___boxed)(letE(lam(var(0)), var(0)), args,
                                                  lean_box(1), lean_box(0)); break;
    default:
        lean_dec(args);
        result = OP(l_Lean_Expr_headBeta)(app(meta(lam(var(0))), own(value)));
    }
    if (result != value || value->m_rc != 2) exit(3);
    lean_dec(result);
    if (value->m_rc != 1) exit(3);
    lean_dec(value);
}

static uint64_t check_reverse(unsigned native, unsigned mode, unsigned n) {
    Obj *arr = lean_alloc_array(n, n+3);
    for (unsigned i = 0; i < n; ++i) lean_array_set_core(arr, i, lean_box(i));
    if (mode == 2) lean_mark_mt(arr);
    if (mode == 3) lean_mark_persistent(arr);
    if (mode != 0) lean_inc(arr);
    uint64_t start = heartbeats();
    Obj *result = OP(l_Array_reverse___rarg)(arr);
    uint64_t cost = heartbeats() - start;
    if (lean_array_size(result) != n || ((result == arr) != (mode == 0 || n < 2))) exit(4);
    for (unsigned i = 0; i < n; ++i) {
        if (lean_unbox(lean_array_get_core(result, i)) != n-i-1) exit(4);
        if (mode != 0 && lean_unbox(lean_array_get_core(arr, i)) != i) exit(4);
    }
    if (mode != 0) lean_dec(arr);
    lean_dec(result);
    return cost;
}

int main(int argc, char **argv) {
    lean_initialize_runtime_module();
    Obj *init = initialize_Lean_Expr(1, lean_box(0));
    if (lean_io_result_is_error(init)) return 1;
    lean_dec(init);
    lean_io_mark_end_initialization();
    if (argc == 3) {
        unsigned option = atoi(argv[2]);
        Obj *bad = option % 3 == 2 ? lean_cstr_to_nat("9223372036854775808") : lean_box(2);
        Obj *lo = option % 3 == 1 ? lean_box(0) : bad;
        Obj *hi = option % 3 == 1 ? bad : lean_box(0);
        unsigned native = strcmp(argv[1], "asm") == 0;
        if (option < 3) OP(lean_expr_instantiate_range)(sort(), lo, hi, arguments(1));
        else OP(lean_expr_instantiate_rev_range)(sort(), lo, hi, arguments(1));
        return 2;
    }
    for (unsigned op = 0; op < 4; ++op) {
        check_last_owner(0, op);
        check_last_owner(1, op);
    }
    for (unsigned mode = 0; mode < 4; ++mode) {
        for (unsigned n = 0; n < 65; ++n) {
            if (check_reverse(0, mode, n) != check_reverse(1, mode, n)) return 4;
        }
    }
    for (unsigned mode = 0; mode < 3; ++mode) {
        for (unsigned idx = 0; idx < 22; ++idx) {
            Obj *x = fixture(idx);
            mark(x, mode);
            for (unsigned n = 0; n <= 5; ++n) {
                Obj *a = arguments(n);
                mark(a, mode);
                for (unsigned op = 0; op < 14; ++op) {
                    if (op <= 1) {
                        for (unsigned i = 0; i < n; ++i)
                            compare((Trial){op, i, 0, 0}, mode, idx, x, a);
                    } else if (op >= 6 && op <= 9) {
                        for (unsigned i = 0; i <= n; ++i)
                            for (unsigned j = i; j <= n; ++j)
                                compare((Trial){op, i, j, 0}, mode, idx, x, a);
                    } else {
                        unsigned count = (op == 10 || op == 11) ? 4 : 1;
                        for (unsigned flags = 0; flags < count; ++flags)
                            compare((Trial){op, 0, n, flags}, mode, idx, x, a);
                    }
                }
                lean_dec(a);
            }
            lean_dec(x);
        }
    }
    printf("Lean v4.19.0 substitution and beta: %u comparisons, 4 last-owner and 260 array controls passed\n", comparisons);
    return 0;
}
