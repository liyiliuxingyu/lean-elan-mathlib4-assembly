// SPDX-License-Identifier: Apache-2.0
// Run the same inputs in three processes: upstream, assembly + upstream
// allocator, and the complete freestanding archive + a C reporting driver.
#undef NDEBUG
#include <assert.h>
#include <lean/lean.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
typedef lean_object O;
extern void lean_initialize_runtime_module(void);
extern O *initialize_Lean_Expr(uint8_t,O *);
extern uint64_t ticks(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern uint64_t asm_live_objects(void);
#ifdef STANDALONE
extern uint64_t expr_data_export(O *) __asm__("lean_expr_data");
#endif
extern O *lean_expr_mk_bvar(O *), *lean_expr_mk_fvar(O *), *lean_expr_mk_mvar(O *);
extern O *lean_expr_mk_sort(O *), *lean_expr_mk_const(O *,O *);
extern O *lean_expr_mk_app(O *,O *), *lean_expr_mk_lambda(O *,O *,O *,uint8_t);
extern O *lean_expr_mk_forall(O *,O *,O *,uint8_t), *lean_expr_mk_let(O *,O *,O *,O *);
extern O *l_Lean_mkLet(O *,O *,O *,O *,uint8_t);
extern O *lean_expr_mk_lit(O *), *lean_expr_mk_mdata(O *,O *), *lean_expr_mk_proj(O *,O *,O *);
extern O *lean_level_mk_param(O *), *lean_level_mk_mvar(O *), *lean_level_mk_succ(O *);
extern O *lean_level_mk_max(O *,O *);
static O *nil;
static unsigned rowno;
static uint64_t start;

static O *record(O *e, unsigned tag, unsigned n, unsigned extra, O **fields) {
    uint64_t elapsed = ticks() - start;
    unsigned len = 16 + 8*n;
    int trailing = tag>=6 && tag<=8;
#ifdef STANDALONE
    assert(expr_data_export(e)==lean_expr_data(e));
#endif
    assert(lean_obj_tag(e)==tag && e->m_rc==1 && lean_ctor_num_objs(e)==n);
    assert(e->m_cs_sz == len + 8*trailing);
    if (trailing) assert(((uint64_t *)e)[n+2] == extra);
    printf("%u %u %u %u %016" PRIx64 " %" PRIu64, rowno++, tag, n,
           extra, lean_expr_data(e), elapsed);
    for (unsigned j=0; j<n; ++j) {
        O *a=lean_ctor_get(e,j);
        assert(a==fields[j]);
        printf(" %d",lean_is_scalar(a)?0:a->m_rc);
    }
    putchar('\n');
    return e;
}
#define RECORD(tag,n,extra,result,...) \
    (start=ticks(), record((result),tag,n,extra,(O *[]){__VA_ARGS__}))

// A Name with numeric suffix. Both paths see the same cached
// 64-bit Name hash, independently of the upstream Name builder.
static O *name(unsigned i) {
    if (i%5==0) return nil;
    O *e=lean_alloc_ctor(2,2,8);
    lean_ctor_set(e,0,nil);
    lean_ctor_set(e,1,lean_box(i));
    lean_ctor_set_uint64(e,16,lean_uint64_mix_hash(1723,i));
    return e;
}
static O *cons(O *v,O *l) {
    O *p=lean_alloc_ctor(1,2,0);
    lean_ctor_set(p,0,v);
    lean_ctor_set(p,1,l);
    return p;
}
static O *literal(O *v,unsigned tag) {
    O *p=lean_alloc_ctor(tag,1,0);
    lean_ctor_set(p,0,v);
    return p;
}
static O *textlit(void) {
    static const char bytes[]="λ\0x 数学🙂";
    O *s = lean_alloc_object(32+sizeof(bytes));
    lean_set_st_header(s,LeanString,0);
    lean_to_string(s)->m_size=sizeof(bytes);
    lean_to_string(s)->m_capacity=sizeof(bytes);
    lean_to_string(s)->m_length=7;
    memcpy(lean_to_string(s)->m_data,bytes,sizeof(bytes));
    return literal(s,1);
}
static void trial(unsigned i) {
    O *k=lean_box(i==0?1048574:(i*7919u)%1048575u);
    O *v=RECORD(0,1,0,lean_expr_mk_bvar(k),k);
    O *n=name(i);
    O *f=RECORD(1,1,0,lean_expr_mk_fvar(n),n);
    n=name(i+1);
    O *m=RECORD(2,1,0,lean_expr_mk_mvar(n),n);
    O *u=lean_level_mk_param(name(i+2)), *w=lean_level_mk_mvar(name(i+3));
    O *z=lean_level_mk_succ(nil);
    O *levels=cons(u,cons(w,cons(z,cons(nil,nil))));
    lean_inc(u); lean_inc(w); lean_inc(z);
    O *both=lean_level_mk_max(u,w);
    O *sorts[]={nil,z,u,w,both};
    O *l=sorts[i%5];
    lean_inc(l);
    O *s=RECORD(3,1,0,lean_expr_mk_sort(l),l);
    lean_dec(z); lean_dec(both);
    for (unsigned j=0;j<(i%5);++j) {
        O *next=lean_ctor_get(levels,1);
        lean_inc(next); lean_dec(levels); levels=next;
    }
    n=name(i+4);
    O *c=RECORD(4,2,0,lean_expr_mk_const(n,levels),n,levels);
    O *a=RECORD(5,2,0,lean_expr_mk_app(f,m),f,m);
    unsigned bi=i%4;
    n=name(i+5);
    O *b=RECORD(6,3,bi,lean_expr_mk_lambda(n,s,v,bi),n,s,v);
    n=name(i+6);
    O *q=RECORD(7,3,bi,lean_expr_mk_forall(n,c,b,bi),n,c,b);
    lean_inc(a);
    n=name(i+7);
    O *t=RECORD(8,4,0,lean_expr_mk_let(n,q,a,a),n,q,a,a);
    O *lit=i%3==0?textlit():literal(i%3==1?k:lean_uint64_to_nat(UINT64_MAX-i),0);
    O *e=RECORD(9,1,0,lean_expr_mk_lit(lit),lit);
    O *meta=RECORD(10,2,0,lean_expr_mk_mdata(nil,t),nil,t);
    n=name(i+8);
    O *idx=i%2?k:lean_uint64_to_nat(UINT64_MAX-i);
    O *p=RECORD(11,3,0,lean_expr_mk_proj(n,idx,meta),n,idx,meta);
    O *body=RECORD(0,1,0,lean_expr_mk_bvar(nil),nil);
    O *r=RECORD(8,4,1,l_Lean_mkLet(nil,e,p,body,1),nil,e,p,body);
    lean_dec(r);
}
int main(void) {
#ifndef STANDALONE
    lean_initialize_runtime_module();
    O *init=initialize_Lean_Expr(1,lean_io_mk_world());
    assert(!lean_io_result_is_error(init)); lean_dec(init);
#endif
    nil=lean_box(0);
    for (unsigned i=0;i<1024;++i) trial(i);
    O *e=RECORD(0,1,0,lean_expr_mk_bvar(nil),nil);
    for (unsigned i=0;i<312;++i) {
        lean_inc(e);
        switch (i%6) {
        case 0: e=RECORD(5,2,0,lean_expr_mk_app(e,e),e,e); break;
        case 1: e=RECORD(6,3,0,lean_expr_mk_lambda(nil,e,e,0),nil,e,e); break;
        case 2: e=RECORD(7,3,0,lean_expr_mk_forall(nil,e,e,0),nil,e,e); break;
        case 3: lean_inc(e); e=RECORD(8,4,0,lean_expr_mk_let(nil,e,e,e),nil,e,e,e); break;
        case 4: lean_dec(e); e=RECORD(10,2,0,lean_expr_mk_mdata(nil,e),nil,e); break;
        default: lean_dec(e); e=RECORD(11,3,0,lean_expr_mk_proj(nil,nil,e),nil,nil,e); break;
        }
    }
    lean_dec(e);
#ifdef STANDALONE
    assert(!asm_live_objects());
#endif
    assert(rowno==14649);
}
