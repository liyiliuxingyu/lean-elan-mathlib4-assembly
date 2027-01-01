// SPDX-License-Identifier: Apache-2.0
// Drive the original functions against Lean's real runtime. All input
// pointers, closure results and constructor fields come from a typed plan.
#include <lean/lean.h>
extern void lean_initialize_runtime_module(void);
extern int printf(const char *, ...);
typedef lean_object Obj;
extern void (*probes[])(void);
extern const unsigned specs[], end_specs[];
static Obj *v[64];
static const unsigned *next_call;
static unsigned remaining, invoked, allocated, fault;

static Obj *accept(Obj *tag, unsigned arity, Obj **args) {
    if (!remaining || next_call[0] != arity || lean_unbox(tag) != next_call[1]) {
        fault = 1;
        return lean_box(0);
    }
    Obj *result = v[next_call[2]];
    for (unsigned j = 0; j < arity; ++j) {
        if (args[j] != v[next_call[j+3]]) fault = 2;
        lean_dec(args[j]);
    }
    next_call += 3 + arity;
    --remaining;
    ++invoked;
    return result;
}
#include "Arity.inc"

static unsigned trial(unsigned i, unsigned shared, const unsigned **pos) {
    const unsigned *p = *pos;
    if (*p++ != i) return 3;
    unsigned argc = *p++, nodes = *p++, edges = *p++;
    remaining = *p++;
    unsigned returned = *p++, leftovers = *p++;
    const unsigned *start = p;
    for (unsigned j = 0; j < nodes; ++j) {
        unsigned idx = *p++, kind = *p++, n = *p++;
        Obj *obj;
        if (kind == 2) {
            obj = lean_box(n);
        } else if (kind == 1) {
            obj = lean_alloc_closure(callbacks[n], n+1, 1);
            lean_closure_set(obj, 0, lean_box(idx));
        } else {
            obj = lean_alloc_ctor(0, n, 0);
            for (unsigned k = 0; k < n; ++k) lean_ctor_set(obj, k, lean_box(0));
        }
        v[idx] = obj;
        if (kind != 2) {
            ++allocated;
            if (shared) lean_inc_ref(obj);
        }
    }
    for (unsigned j = 0; j < edges; ++j) {
        unsigned parent = *p++, slot = *p++, child = *p++;
        lean_ctor_set(v[parent], slot, v[child]);
    }
    next_call = p;
    Obj *out = invoke(i, argc);
    if (fault) return fault;
    if (remaining) return 4;
    if (out != v[returned]) return 5;
    lean_dec(out);
    p = next_call;
    for (unsigned j = 0; j < leftovers; ++j) lean_dec(v[*p++]);
    // Release parents before children. Each retained object must have
    // exactly one reference remaining when it reaches the front.
    if (shared) {
        for (unsigned j = 0; j < nodes; ++j, start += 3) {
            if (start[1] != 2) {
                Obj *obj = v[start[0]];
                if (lean_internal_get_rc(obj) != 1) return 6;
                lean_dec_ref(obj);
            }
        }
    }
    *pos = p;
    return 0;
}

int main(void) {
    lean_initialize_runtime_module();
    const unsigned *p = specs;
    unsigned i = 0;
    while ((uintptr_t)p < (uintptr_t)end_specs) {
        const unsigned *begin = p;
        for (unsigned shared = 0; shared <= 1; ++shared) {
            p = begin;
            unsigned code = trial(i,shared,&p);
            if (code) {
                printf("FAIL row %u shared %u code %u\n",i,shared,code);
                return 1;
            }
        }
        ++i;
    }
    if ((uintptr_t)p != (uintptr_t)end_specs) return 2;
    printf("PASS %u functions, %u trials, %u callbacks, %u objects\n",i,2*i,invoked,allocated);
    return 0;
}
