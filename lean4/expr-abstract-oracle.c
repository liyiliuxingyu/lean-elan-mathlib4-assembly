// SPDX-License-Identifier: Apache-2.0
// Compare against the v4.19.0 DSO, with no interposition on its internal calls.
#include <lean/lean.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

typedef lean_object Obj;
extern uint64_t heartbeats(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern Obj *lean_expr_mk_fvar(Obj *);
extern Obj *lean_expr_mk_mvar(Obj *);
extern Obj *lean_name_mk_string(Obj *, Obj *);
extern uint8_t lean_expr_equal(Obj *, Obj *);
#define PAIR(sym, ...) extern Obj *sym(__VA_ARGS__); extern Obj *asm_##sym(__VA_ARGS__)
PAIR(lean_expr_abstract, Obj *, Obj *);
static Obj *name(const char *s) { return lean_name_mk_string(lean_box(0), lean_mk_string(s)); }
static Obj *fv(const char *s) { return lean_expr_mk_fvar(name(s)); }
static Obj *mv(const char *s) { return lean_expr_mk_mvar(name(s)); }

#ifdef EXPR_CORPUS
extern Obj *lean_expr_lift_loose_bvars(Obj *, Obj *, Obj *);
extern Obj *lean_expr_instantiate1(Obj *, Obj *);

// Preserve every loose index above #0 while substituting a fresh local for
// #0. Abstracting the local must reconstruct the original theorem fragment.
unsigned check_abstract_node(Obj *node, size_t index) {
    Obj *lifted = lean_expr_lift_loose_bvars(node, lean_box(1), lean_box(1));
    unsigned changed = 0;
    for (unsigned meta = 0; meta < 2; ++meta) {
        Obj *key = meta ? mv("_asm_fresh") : fv("_asm_fresh");
        Obj *keys = lean_mk_array(lean_box(1), key);
        Obj *opened = lean_expr_instantiate1(lifted, key);
        uint64_t start = heartbeats();
        Obj *stock = lean_expr_abstract(opened, keys);
        uint64_t stamp = heartbeats();
        Obj *repl = asm_lean_expr_abstract(opened, keys);
        uint64_t elapsed = heartbeats() - stamp;
        if (stamp - start != elapsed || (stock == opened) != (repl == opened) ||
            !lean_expr_equal(stock, repl) || !lean_expr_equal(repl, node)) {
            fprintf(stderr, "abstraction failed at node %zu, meta=%u\n", index, meta);
            exit(3);
        }
        changed += repl != opened;
        lean_dec(stock);
        lean_dec(repl);
        lean_dec(opened);
        lean_dec(keys);
    }
    lean_dec(lifted);
    return changed;
}
#else
extern void lean_initialize_runtime_module(void);
extern Obj *initialize_Lean_Expr(uint8_t, Obj *);
extern Obj *lean_name_mk_numeral(Obj *, Obj *);
extern Obj *lean_expr_mk_bvar(Obj *);
extern Obj *lean_expr_mk_sort(Obj *);
extern Obj *lean_expr_mk_lambda(Obj *, Obj *, Obj *, uint8_t);
extern Obj *lean_expr_mk_forall(Obj *, Obj *, Obj *, uint8_t);
extern Obj *l_Lean_mkLet(Obj *, Obj *, Obj *, Obj *, uint8_t);
extern Obj *lean_expr_mk_app(Obj *, Obj *);
extern Obj *lean_expr_mk_mdata(Obj *, Obj *);
extern Obj *lean_expr_mk_proj(Obj *, Obj *, Obj *);
PAIR(lean_expr_abstract_range, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_abstract___boxed, Obj *, Obj *);
PAIR(l_Lean_Expr_abstractRange___boxed, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_replaceFVar, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_replaceFVar___boxed, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_replaceFVarId, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_replaceFVarId___boxed, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_replaceFVars, Obj *, Obj *, Obj *);
PAIR(l_Lean_Expr_replaceFVars___boxed, Obj *, Obj *, Obj *);

static Obj *own(Obj *e) { lean_inc(e); return e; }
static Obj *var(size_t n) { return lean_expr_mk_bvar(lean_box(n)); }
static Obj *sort(void) { return lean_expr_mk_sort(lean_box(0)); }
static Obj *lam(Obj *b) { return lean_expr_mk_lambda(name("x"), sort(), b, 2); }
static Obj *app(Obj *f, Obj *a) { return lean_expr_mk_app(f, a); }
static Obj *numeric(unsigned big) {
    Obj *n = big ? lean_cstr_to_nat("340282366920938463463374607431768211457") : lean_box(17);
    return lean_expr_mk_fvar(lean_name_mk_numeral(lean_box(0), n));
}
static void mark(Obj *e, unsigned mode) {
    if (mode == 1) lean_mark_mt(e);
    if (mode == 2) lean_mark_persistent(e);
}
static Obj *fixture(unsigned k) {
    switch (k) {
    case 0: return sort();
    case 1: return var(0);
    case 2: return var(17);
    case 3: return fv("x");
    case 4: return mv("x");
    case 5: return fv("y");
    case 6: return mv("y");
    case 7: return fv("absent");
    case 8: return lam(app(fv("x"), var(0)));
    case 9: return lean_expr_mk_proj(name("P"), lean_box(1), app(mv("x"), fv("x")));
    case 10: return lean_expr_mk_mdata(lean_box(0), lam(app(fv("λ"), var(3))));
    case 11: return lean_expr_mk_forall(name("x"), fv("x"), lam(app(fv("y"), mv("x"))), 3);
    case 12: return l_Lean_mkLet(name("x"), fv("λ"), mv("x"), app(var(0), fv("x")), 1);
    case 13: return lean_expr_mk_lambda(name("a"), mv("x"), app(var(1), fv("x")), 1);
    case 14: {
        Obj *s = app(mv("x"), fv("x"));
        Obj *nested = app(own(s), lam(own(s)));
        return app(nested, s);
    }
    case 15: {
        Obj *e = fv("x");
        for (unsigned i = 0; i < 256; ++i) e = lam(e);
        return e;
    }
    case 16: {
        Obj *e = sort();
        for (unsigned i = 0; i < 96; ++i) {
            Obj *s = i % 2 ? fv("x") : mv("x");
            e = app(e, app(own(s), s));
        }
        return e;
    }
    case 17: return numeric(0);
    default: return numeric(1);
    }
}
static Obj *array(unsigned n, unsigned keys) {
    Obj *a = lean_alloc_array(n, n);
    const unsigned slots[] = {3, 4, 0, 5, 3, 17, 18};
    for (unsigned i = 0; i < n; ++i) {
        Obj *v = keys ? (i == 7 ? fv("λ") : fixture(slots[i])) :
                 (i == 0 ? app(var(0), var(3)) : i == 2 ? fv("x") : var(i));
        lean_array_set_core(a, i, v);
    }
    return a;
}
#define OP(sym) (native ? asm_##sym : sym)
static Obj *run(unsigned native, unsigned op, Obj *x, Obj *k, Obj *v, Obj *bound) {
    switch (op) {
    case 0: return OP(lean_expr_abstract)(x, k);
    case 1: return OP(l_Lean_Expr_abstract___boxed)(own(x), own(k));
    case 2: return OP(lean_expr_abstract_range)(x, bound, k);
    case 3: return OP(l_Lean_Expr_abstractRange___boxed)(own(x), own(bound), own(k));
    case 4: return OP(l_Lean_Expr_replaceFVar)(x, own(k), v);
    case 5: return OP(l_Lean_Expr_replaceFVar___boxed)(own(x), own(k), own(v));
    case 6: return OP(l_Lean_Expr_replaceFVarId)(x, own(k), v);
    case 7: return OP(l_Lean_Expr_replaceFVarId___boxed)(own(x), own(k), own(v));
    case 8: return OP(l_Lean_Expr_replaceFVars)(x, k, v);
    default: return OP(l_Lean_Expr_replaceFVars___boxed)(own(x), own(k), own(v));
    }
}
static int rc(Obj *e) { return lean_is_scalar(e) ? 0 : e->m_rc; }
static unsigned count;
static void compare(unsigned idx, unsigned op, Obj *x, Obj *k, Obj *v, Obj *bound) {
    int xr = rc(x), kr = rc(k), vr = rc(v), br = rc(bound);
    uint64_t start = heartbeats();
    Obj *stock = run(0, op, x, k, v, bound);
    uint64_t stamp = heartbeats();
    Obj *repl = run(1, op, x, k, v, bound);
    uint64_t elapsed = heartbeats() - stamp;
    int ok = lean_expr_equal(stock, repl) && (stock == x) == (repl == x) &&
             (stock == v) == (repl == v) && stamp - start == elapsed;
    if (op >= 8) {
        for (size_t i = 0; i < lean_array_size(v); ++i) {
            Obj *arg = lean_array_get_core(v, i);
            ok &= (stock == arg) == (repl == arg);
        }
    }
    lean_dec(stock);
    lean_dec(repl);
    if (!ok || xr != rc(x) || kr != rc(k) || vr != rc(v) || br != rc(bound)) {
        fprintf(stderr, "fixture %u op %u trial %u heartbeat %" PRIu64 "/%" PRIu64 "\n",
                idx, op, count, stamp - start, elapsed);
        exit(1);
    }
    ++count;
}
static void last_owner(unsigned native, unsigned op) {
    Obj *v = var(73), *r;
    switch (op) {
    case 0: r = OP(l_Lean_Expr_abstract___boxed)(own(v), array(1, 1)); break;
    case 1: r = OP(l_Lean_Expr_abstractRange___boxed)(own(v), lean_cstr_to_nat("9223372036854775808"), array(1, 1)); break;
    case 2: r = OP(l_Lean_Expr_replaceFVar___boxed)(fv("x"), fv("x"), own(v)); break;
    case 3: r = OP(l_Lean_Expr_replaceFVarId___boxed)(fv("x"), name("x"), own(v)); break;
    default: r = OP(l_Lean_Expr_replaceFVars___boxed)(fv("x"), array(1, 1), lean_mk_array(lean_box(1), own(v))); break;
    }
    if (r != v || rc(v) != 2) exit(2);
    lean_dec(r);
    lean_dec(v);
}
// Independent expected outputs protect against the two implementations
// agreeing after a test driver mistake, notably reversed argument order.
static void controls(unsigned native) {
    Obj *keys = array(5, 1);
    Obj *inputs[] = {mv("x"), fv("y"), var(1), fv("x"), fv("x")};
    unsigned prefixes[] = {1, 3, 5, 0, 3};
    for (unsigned i = 0; i < 5; ++i) {
        Obj *r = OP(lean_expr_abstract_range)(inputs[i], lean_box(prefixes[i]), keys);
        if (i < 4 ? r != inputs[i] : lean_obj_tag(r) != 0 || lean_ctor_get(r, 0) != lean_box(2))
            exit(3);
        lean_dec(r);
        lean_dec(inputs[i]);
    }
    lean_dec(keys);
    // A no-match abstraction still runs instantiate1, lowering a loose index.
    Obj *r = OP(l_Lean_Expr_replaceFVar___boxed)(var(4), fv("absent"), sort());
    if (lean_obj_tag(r) != 0 || lean_ctor_get(r, 0) != lean_box(3)) exit(4);
    lean_dec(r);
    // The pinned Name equality accepts these two naturally colliding numbers.
    r = OP(l_Lean_Expr_abstract___boxed)(numeric(0), lean_mk_array(lean_box(1), numeric(1)));
    if (lean_obj_tag(r) != 0 || lean_ctor_get(r, 0) != lean_box(0)) exit(5);
    lean_dec(r);
}
int main(void) {
    lean_initialize_runtime_module();
    Obj *init = initialize_Lean_Expr(1, lean_box(0));
    if (lean_io_result_is_error(init)) return 1;
    lean_dec(init);
    lean_io_mark_end_initialization();
    controls(0);
    controls(1);
    for (unsigned op = 0; op < 5; ++op) {
        last_owner(0, op);
        last_owner(1, op);
    }
    for (unsigned mode = 0; mode < 3; ++mode) {
        Obj *big = lean_cstr_to_nat("9223372036854775808");
        mark(big, mode);
        for (unsigned idx = 0; idx < 19; ++idx) {
            Obj *x = fixture(idx);
            mark(x, mode);
            for (unsigned n = 0; n <= 8; ++n) {
                Obj *k = array(n, 1);
                mark(k, mode);
                for (unsigned op = 0; op < 2; ++op)
                    compare(idx, op, x, k, lean_box(0), lean_box(0));
                for (unsigned op = 2; op < 4; ++op) {
                    for (unsigned i = 0; i <= n+1; ++i)
                        compare(idx, op, x, k, lean_box(0), lean_box(i));
                    compare(idx, op, x, k, lean_box(0), lean_box(SIZE_MAX >> 1));
                    compare(idx, op, x, k, lean_box(0), big);
                }
                for (unsigned m = 0; m <= 8; ++m) {
                    Obj *v = array(m, 0);
                    mark(v, mode);
                    for (unsigned op = 8; op < 10; ++op)
                        compare(idx, op, x, k, v, lean_box(0));
                    lean_dec(v);
                }
                if (n) {
                    Obj *key = lean_array_get_core(k, n-1);
                    Obj *v = app(var(0), var(2));
                    mark(v, mode);
                    for (unsigned op = 4; op < 6; ++op)
                        compare(idx, op, x, key, v, lean_box(0));
                    if (lean_obj_tag(key) == 1)
                        for (unsigned op = 6; op < 8; ++op)
                            compare(idx, op, x, lean_ctor_get(key, 0), v, lean_box(0));
                    lean_dec(v);
                }
                lean_dec(k);
            }
            lean_dec(x);
        }
        lean_dec(big);
    }
    printf("Lean v4.19.0 abstraction and free-variable replacement: %u comparisons, 7 semantic and 5 ownership controls passed\n", count);
    return 0;
}
#endif
