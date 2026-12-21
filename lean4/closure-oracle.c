// SPDX-License-Identifier: Apache-2.0
// Test-only driver. Build once with stock Lean and once with the standalone
// objects. No copy of this C driver is linked into any product executable.
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <pthread.h>

#define CHECK(c) do { if (!(c)) { fprintf(stderr, "closure check failed at line %d: %s\n", __LINE__, #c); exit(1); } } while (0)
#if defined(_WIN32) && defined(ASM_CLOSURE)
#define API __attribute__((sysv_abi))
// windows/system.o also contains the freestanding process entry. This test
// uses the compiler's mainCRTStartup. Its alternate entry must never run.
void _start(void) { abort(); }
#else
#define API
#endif

#ifdef ASM_CLOSURE
typedef struct { int32_t m_rc; uint16_t sz; uint8_t other, tag; } obj;
extern API obj *lean_alloc_ctor(unsigned, unsigned, unsigned);
extern API obj *lean_alloc_closure(void *, unsigned, unsigned);
extern API obj *lean_apply_n(obj *, unsigned, obj **);
extern API obj *lean_apply_m(obj *, unsigned, obj **);
extern API obj *lean_apply_2(obj *, obj *, obj *);
extern API obj *lean_apply_1(obj *, obj *);
extern API obj *lean_mk_thunk(obj *);
extern API obj *lean_thunk_pure(obj *);
extern API obj *lean_thunk_get(obj *);
extern API obj *lean_thunk_get_own(obj *);
extern API void lean_mark_mt(obj *);
extern API void lean_inc(obj *);
extern API void lean_dec(obj *);
extern API size_t asm_live_objects(void);
#define EMPTY() CHECK(asm_live_objects() == 0)
#define lean_box(n) ((obj *)(((uintptr_t)(n)<<1)|1))
#define lean_unbox(o) ((uintptr_t)(o)>>1)
#define lean_is_scalar(o) ((uintptr_t)(o)&1)
#define lean_ctor_set(o,i,v) (((obj **)(o))[(i)+1]=(v))
#define lean_ctor_get(o,i) (((obj **)(o))[(i)+1])
#define lean_closure_set(o,i,v) (((obj **)(o))[(i)+3]=(v))
#define lean_closure_get(o,i) (((obj **)(o))[(i)+3])
#else
#include <lean/lean.h>
typedef lean_object obj;
extern void lean_initialize_runtime_module(void);
extern void lean_initialize_thread(void);
extern void lean_finalize_thread(void);
#define EMPTY() ((void)0)
#endif

static unsigned arity;
static uint64_t sample;
static obj *digest(unsigned n, obj **args) {
    CHECK(n == arity);
    uint64_t hash = 17;
    for (unsigned i=0; i<n; ++i) {
        obj *a = args[i];
        int32_t refs = lean_is_scalar(a) ? 0 : a->m_rc;
        uintptr_t value = lean_unbox(refs ? lean_ctor_get(a, 0) : a);
        CHECK(value == i*43+5);
        hash = hash*131 + value*7 + (uint32_t)refs;
        lean_dec(a);
    }
    sample = hash;
    return lean_box(hash & 0xffffff);
}

#define P1(T) T(1)
#define P2(T) P1(T), T(2)
#define P3(T) P2(T), T(3)
#define P4(T) P3(T), T(4)
#define P5(T) P4(T), T(5)
#define P6(T) P5(T), T(6)
#define P7(T) P6(T), T(7)
#define P8(T) P7(T), T(8)
#define P9(T) P8(T), T(9)
#define P10(T) P9(T), T(10)
#define P11(T) P10(T), T(11)
#define P12(T) P11(T), T(12)
#define P13(T) P12(T), T(13)
#define P14(T) P13(T), T(14)
#define P15(T) P14(T), T(15)
#define P16(T) P15(T), T(16)
#define DECL(i) obj *a##i
#define ARG(i) a##i
#define CALLBACK(n) static API obj *cb##n(P##n(DECL)) { obj *values[]={P##n(ARG)}; return digest(n,values); }
CALLBACK(1)  CALLBACK(2)  CALLBACK(3)  CALLBACK(4)
CALLBACK(5)  CALLBACK(6)  CALLBACK(7)  CALLBACK(8)
CALLBACK(9)  CALLBACK(10) CALLBACK(11) CALLBACK(12)
CALLBACK(13) CALLBACK(14) CALLBACK(15) CALLBACK(16)
#define PTR(n) ((void *)cb##n)
static void *const callbacks[] = {NULL, P16(PTR)};
static API obj *vector(obj **args) { return digest(arity, args); }

static obj *input(unsigned i) {
    obj *v = lean_box(i*43+5);
    if (i%3 == 1) return v;
    obj *x = lean_alloc_ctor(1, 1, 0);
    lean_ctor_set(x, 0, v);
    return x;
}
static void row(unsigned n, unsigned split, unsigned mode) {
    arity = n;
    unsigned fixed = split == 0 ? 0 : (split+1)/2;
    obj *f = lean_alloc_closure(n <= 16 ? callbacks[n] : (void *)vector, n, fixed);
    obj *args[40];
    for (unsigned i=0; i<n; ++i) {
        args[i] = input(i);
        if (i<fixed) lean_closure_set(f, i, args[i]);
    }
    if (mode&2) lean_mark_mt(f);
    obj *held = NULL;
    if (mode&1) { held=f; lean_inc(held); }
    if (split > fixed)
        f = lean_apply_n(f, split-fixed, args+fixed);
    obj *out = n-split>16 && (mode&1) ? lean_apply_m(f, n-split, args+split)
                                     : lean_apply_n(f, n-split, args+split);
    CHECK(lean_is_scalar(out) && lean_unbox(out) == (sample & 0xffffff));
    int32_t refs = 0;
    if (held) {
        refs = held->m_rc;
        for (unsigned i=0; i<fixed; ++i)
            CHECK(lean_closure_get(held, i) == args[i]);
        lean_dec(held);
    }
    EMPTY();
    printf("%u %u %u %u %d %016" PRIx64 "\n", n, fixed, split, mode, refs, sample);
}

static API obj *id(obj *x) { return x; }
static API obj *curry(obj *x) {
    CHECK(lean_unbox(x) == 123);
    return lean_alloc_closure((void *)id, 1, 0);
}
static void extra(void) {
    for (unsigned i=0; i<64; ++i) {
        obj *x = input(i);
        obj *f = lean_alloc_closure((void *)curry,1,0);
        obj *r = lean_apply_2(f, lean_box(123), x);
        CHECK(r == x);
        lean_dec(r);
        obj *a[] = {input(0),input(2)};
        obj *proof = lean_apply_n(lean_box(7),2,a);
        CHECK(proof == lean_box(7));
        obj *t = lean_thunk_pure(input(0));
        obj *owned = lean_thunk_get_own(t);
        CHECK(owned == lean_thunk_get(t) && owned->m_rc == 2);
        lean_dec(t);
        CHECK(owned->m_rc == 1);
        lean_dec(owned);
        EMPTY();
        printf("extra %u ok\n",i);
    }
}

enum { WORKERS=6, ROUNDS=256, READS=16 };
static _Atomic unsigned forced;
static obj *thunk;
static pthread_barrier_t gate;

static API obj *evaluate(obj *arg, obj *unit) {
    CHECK(unit == lean_box(0));
    atomic_fetch_add(&forced,1);
    // Widen the window for competing readers without using a timer.
    for (unsigned i=0; i<2048; ++i) atomic_signal_fence(memory_order_seq_cst);
    obj *result = lean_alloc_ctor(2,1,0);
    lean_ctor_set(result,0,arg);
    return result;
}

static void *reader(void *unused) {
    (void)unused;
#ifndef ASM_CLOSURE
    lean_initialize_thread();
#endif
    for (unsigned i=0; i<ROUNDS; ++i) {
        pthread_barrier_wait(&gate);
        obj *shared = lean_thunk_get(thunk);
        for (unsigned j=0; j<READS; ++j) {
            obj *x = lean_thunk_get_own(thunk);
            CHECK(shared == x && lean_unbox(lean_ctor_get(x,0)) == i);
            lean_dec(x);
        }
        pthread_barrier_wait(&gate);
    }
#ifndef ASM_CLOSURE
    lean_finalize_thread();
#endif
    return NULL;
}

static void concurrent(void) {
    pthread_t workers[WORKERS];
    CHECK(!pthread_barrier_init(&gate,NULL,WORKERS+1));
    for (unsigned i=0; i<WORKERS; ++i)
        CHECK(!pthread_create(&workers[i],NULL,reader,NULL));
    for (unsigned i=0; i<ROUNDS; ++i) {
        obj *f = lean_alloc_closure((void *)evaluate,2,1);
        lean_closure_set(f,0,lean_box(i));
        thunk = lean_mk_thunk(f);
        lean_mark_mt(thunk);
        pthread_barrier_wait(&gate);
        pthread_barrier_wait(&gate);
        obj *ready = lean_thunk_get(thunk);
        CHECK(atomic_load(&forced) == i+1 && ready->m_rc == -1);
        printf("thunk %u %d %" PRIuPTR "\n", i, ready->m_rc, (uintptr_t)lean_unbox(lean_ctor_get(ready,0)));
        lean_dec(thunk);
        EMPTY();
    }
    for (unsigned i=0; i<WORKERS; ++i) CHECK(!pthread_join(workers[i],NULL));
    CHECK(!pthread_barrier_destroy(&gate));
}
int main(void) {
#ifndef ASM_CLOSURE
    lean_initialize_runtime_module();
#endif
    for (unsigned n=1; n<=40; ++n)
        for (unsigned split=0; split<n; ++split)
            for (unsigned m=0; m<4; ++m)
                row(n,split,m);
    extra();
    concurrent();
    return 0;
}
