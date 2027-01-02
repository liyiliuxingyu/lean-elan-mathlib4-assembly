// SPDX-License-Identifier: Apache-2.0
// Differential *test only*. Compile the same translation unit with the
// frozen Lean 4.39 SDK, and with BOXED against just the assembly object.
#include <stdint.h>
extern int printf(const char *, ...);
extern void exit(int);
#define CHECK(c) do { if (!(c)) { printf("FAIL at %d\n", __LINE__); exit(1); } } while (0)

#ifdef BOXED
typedef struct { int32_t m_rc; uint16_t size; uint8_t other, tag; } Obj;
extern Obj *lean_alloc_ctor(unsigned,unsigned,unsigned);
extern Obj *lean_alloc_closure(void *,unsigned,unsigned);
extern Obj *lean_apply_n(Obj *,unsigned,Obj **);
extern Obj *lean_apply_m(Obj *,unsigned,Obj **);
extern Obj *lean_apply_2(Obj *,Obj *,Obj *);
extern void lean_mark_mt(Obj *);
extern void lean_inc(Obj *);
extern void lean_dec(Obj *);
extern uint64_t asm_box_status[5];
#define EMPTY() CHECK(!asm_box_status[0] && !asm_box_status[1] && asm_box_status[2] == asm_box_status[3])
#define lean_box(x) ((Obj *)(((uintptr_t)(x)<<1)|1))
#define lean_unbox(p) ((uintptr_t)(p)>>1)
#define lean_is_scalar(p) ((uintptr_t)(p)&1)
#define lean_ctor_get(p,i) (((Obj **)(p))[(i)+1])
#define lean_ctor_set(p,i,v) (lean_ctor_get(p,i)=(v))
#define lean_closure_get(p,i) (((Obj **)(p))[(i)+3])
#define lean_closure_set(p,i,v) (lean_closure_get(p,i)=(v))
#else
#include <lean/lean.h>
typedef lean_object Obj;
extern void lean_initialize_runtime_module(void);
#define EMPTY() ((void)0)
#endif

static unsigned arity, called;
static uint64_t trace;

static Obj *input(unsigned i) {
    Obj *v = lean_box(i*43+5);
    if (i%3 == 1) return v;
    Obj *obj = lean_alloc_ctor(1,1,0);
    lean_ctor_set(obj,0,v);
    return obj;
}

static Obj *accept(unsigned n, Obj **args) {
    CHECK(n == arity);
    trace = 17;
    ++called;
    for (unsigned i=0;i<n;++i) {
        Obj *a = args[i];
        int32_t refs = lean_is_scalar(a) ? 0 : a->m_rc;
        uintptr_t v = lean_unbox(refs ? lean_ctor_get(a,0) : a);
        CHECK(v == i*43+5);
        trace = trace*131 + v*7 + (uint32_t)refs;
        lean_dec(a);
    }
    return lean_box(trace & 0xffffff);
}

#define P1(F) F(1)
#define P2(F) P1(F), F(2)
#define P3(F) P2(F), F(3)
#define P4(F) P3(F), F(4)
#define P5(F) P4(F), F(5)
#define P6(F) P5(F), F(6)
#define P7(F) P6(F), F(7)
#define P8(F) P7(F), F(8)
#define P9(F) P8(F), F(9)
#define P10(F) P9(F), F(10)
#define P11(F) P10(F), F(11)
#define P12(F) P11(F), F(12)
#define P13(F) P12(F), F(13)
#define P14(F) P13(F), F(14)
#define P15(F) P14(F), F(15)
#define P16(F) P15(F), F(16)
#define DECL(i) Obj *x##i
#define ARG(i) x##i
#define CB(n) static Obj *cb##n(P##n(DECL)) { Obj *a[]={P##n(ARG)}; return accept(n,a); }
CB(1) CB(2) CB(3) CB(4) CB(5) CB(6) CB(7) CB(8)
CB(9) CB(10) CB(11) CB(12) CB(13) CB(14) CB(15) CB(16)
#define PTR(n) (void *)cb##n
static void *const callbacks[] = {0,P16(PTR)};
static Obj *indirect(Obj **p) { return accept(arity,p); }

static void row(unsigned n, unsigned split, unsigned mode) {
    arity = n;
    called = 0;
    unsigned fixed = (split+1)/2;
    Obj *f = lean_alloc_closure(n<=16 ? callbacks[n] : (void *)indirect,n,fixed);
    Obj *args[40], *original[40];
    for (unsigned i=0;i<n;++i) {
        original[i] = args[i] = input(i);
        if (i<fixed) lean_closure_set(f,i,args[i]);
    }
    if (mode&2) lean_mark_mt(f);
    Obj *held = 0;
    if (mode&1) { held = f; lean_inc(f); }
    if (split>fixed) {
        f = lean_apply_n(f,split-fixed,args+fixed);
        CHECK(!called && f->m_rc==1);
        for (unsigned i=0;i<split;++i) CHECK(lean_closure_get(f,i)==args[i]);
    }
    Obj *out = n-split>16 && (mode&1) ? lean_apply_m(f,n-split,args+split)
                                      : lean_apply_n(f,n-split,args+split);
    CHECK(called==1 && out==lean_box(trace&0xffffff));
    for (unsigned i=0;i<n;++i) CHECK(args[i]==original[i]);
    int32_t refs=0;
    if (held) {
        refs=held->m_rc;
        for (unsigned i=0;i<fixed;++i) CHECK(lean_closure_get(held,i)==args[i]);
        lean_dec(held);
    }
    EMPTY();
    printf("%u %u %u %u %d %08x%08x\n",n,fixed,split,mode,refs,
           (unsigned)(trace>>32),(unsigned)trace);
}

static Obj *id(Obj *x) { return x; }
static Obj *curry(Obj *tag) {
    CHECK(tag==lean_box(123));
    return lean_alloc_closure((void *)id,1,0);
}
static void extra(void) {
    for (unsigned i=0;i<64;++i) {
        Obj *x=input(i);
        Obj *f=lean_alloc_closure((void *)curry,1,0);
        Obj *r=lean_apply_2(f,lean_box(123),x);
        CHECK(r==x);
        lean_dec(r);
        Obj *a[]={input(0),input(2)};
        CHECK(lean_apply_n(lean_box(7),2,a)==lean_box(7));
        EMPTY();
        printf("extra %u ok\n",i);
    }
}

int main(void) {
#ifndef BOXED
    lean_initialize_runtime_module();
#endif
    for (unsigned n=1;n<=40;++n)
        for (unsigned split=0;split<n;++split)
            for (unsigned mode=0;mode<4;++mode) row(n,split,mode);
    extra();
    return 0;
}
