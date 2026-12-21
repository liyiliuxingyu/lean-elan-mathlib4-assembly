// SPDX-License-Identifier: Apache-2.0
// Test-only differential driver for the standalone string ABI.
#include <inttypes.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(c) do { if (!(c)) { fprintf(stderr, "string test line %d: %s\n", __LINE__, #c); exit(1); } } while (0)
#if defined(ASM_STRINGS) && defined(_WIN32)
#define API __attribute__((sysv_abi))
void _start(void) { abort(); }
#else
#define API
#endif
#ifdef ASM_STRINGS
typedef struct { int32_t rc; uint16_t sz; uint8_t other, tag; } obj;
extern API void lean_inc(obj *);
extern API void lean_dec(obj *);
extern API void lean_mark_mt(obj *);
extern API size_t asm_live_objects(void);
extern API obj *lean_mk_string(const char *);
extern API obj *lean_mk_ascii_string_unchecked(const char *);
extern API obj *lean_mk_string_unchecked(const char *, size_t, size_t);
extern API obj *lean_mk_string_from_bytes(const char *, size_t);
extern API obj *lean_mk_string_from_bytes_unchecked(const char *, size_t);
extern API obj *lean_alloc_sarray(unsigned, size_t, size_t);
extern API obj *lean_string_push(obj *, uint32_t);
extern API obj *lean_string_append(obj *, obj *);
extern API obj *lean_string_mk(obj *);
extern API obj *lean_string_data(obj *);
extern API obj *lean_string_of_usize(size_t);
extern API obj *lean_string_utf8_set(obj *, obj *, uint32_t);
extern API obj *lean_string_utf8_next(obj *, obj *);
extern API obj *lean_string_utf8_next_fast_cold(size_t, unsigned char);
extern API obj *lean_string_utf8_prev(obj *, obj *);
extern API obj *lean_string_utf8_extract(obj *, obj *, obj *);
extern API uint32_t lean_string_utf8_get(obj *, obj *);
extern API uint32_t lean_string_utf8_get_fast_cold(const char *, size_t, size_t, unsigned char);
extern API uint64_t lean_string_hash(obj *);
extern API bool lean_string_eq_cold(obj *, obj *);
extern API bool lean_string_lt(obj *, obj *);
extern API obj *lean_usize_to_nat(size_t);
#define EMPTY() CHECK(asm_live_objects() == 0)
#define lean_box(n) ((obj *)(((uintptr_t)(n) << 1) | 1))
#define lean_unbox(o) ((uintptr_t)(o) >> 1)
#define lean_ctor_get(o,i) (((obj **)(o))[(i)+1])
#define lean_string_cstr(o) ((const char *)(o)+32)
#define lean_string_size(o) (((size_t *)(o))[1])
#define lean_string_capacity(o) (((size_t *)(o))[2])
#define lean_string_len(o) (((size_t *)(o))[3])
#define lean_sarray_cptr(o) ((uint8_t *)(o)+24)
#define lean_sarray_size(o) (((size_t *)(o))[1])
#else
#include <lean/lean.h>
typedef lean_object obj;
extern void lean_initialize_runtime_module(void);
#define EMPTY() ((void)0)
#endif
extern API obj *lean_string_utf8_get_opt(obj *, obj *);
extern API uint32_t lean_string_utf8_get_bang(obj *, obj *);
extern API uint8_t lean_string_is_valid_pos(obj *, obj *);
extern API uint8_t lean_string_validate_utf8(obj *);
extern API obj *lean_string_to_utf8(obj *);
extern API obj *lean_string_from_utf8_unchecked(obj *);

static uint64_t state;
static void put(uint64_t n) { state = state * UINT64_C(1099511628211) + n; }
static size_t bytes(obj *s) { return lean_string_size(s)-1; }
static void record(obj *s) {
    size_t n = bytes(s);
    CHECK(n < lean_string_capacity(s) && lean_string_len(s) <= n);
    CHECK(lean_string_cstr(s)[n] == 0);
    put(n);
    put(lean_string_capacity(s));
    put(lean_string_len(s));
    put(lean_string_hash(s));
    for (size_t i=0; i<n; ++i) put((unsigned char)lean_string_cstr(s)[i]);
}
static void same(obj *a, obj *b) {
    CHECK(bytes(a) == bytes(b) && lean_string_len(a) == lean_string_len(b));
    CHECK(!memcmp(lean_string_cstr(a),lean_string_cstr(b),bytes(a)+1));
    CHECK(lean_string_eq_cold(a,b) && !lean_string_lt(a,b) && !lean_string_lt(b,a));
}
static uint32_t prng = 0x8faf2901;
static uint32_t next_word(void) {
    prng ^= prng << 13;
    prng ^= prng >> 17;
    prng ^= prng << 5;
    return prng;
}
static const uint32_t alphabet[] = {
    0,1,33,65,0x7f,0x80,0xe9,0x301,0x7ff,0x800,0x4e2d,0x6587,
    0xd7ff,0xe000,0xfffd,0xffff,0x10000,0x1f600,0x10ffff
};
#define CH(k) alphabet[(k) % (sizeof(alphabet)/sizeof(alphabet[0]))]

static void malformed(const uint8_t *p, size_t n, unsigned index) {
    obj *a = lean_alloc_sarray(1,n,n);
    memcpy(lean_sarray_cptr(a),p,n);
    uint8_t valid = lean_string_validate_utf8(a);
    obj *s = lean_mk_string_from_bytes((const char *)p,n);
    state = 1;
    put(valid);
    record(s);
    CHECK(bytes(s) <= 3*n);
    if (valid) {
        CHECK(bytes(s) == n && !memcmp(p,lean_string_cstr(s),n));
    }
    printf("raw %u %u %zu %zu %016" PRIx64 "\n",index,valid,bytes(s),lean_string_len(s),state);
    lean_dec(a);
    lean_dec(s);
    EMPTY();
}

static void positions(obj *s, unsigned trial) {
    size_t n = bytes(s), valid = 0;
    for (size_t i=0; i<=n+1; ++i) {
        obj *pos = lean_box(i);
        uint8_t ok = lean_string_is_valid_pos(s,pos);
        uint32_t ch = lean_string_utf8_get(s,pos);
        obj *opt = lean_string_utf8_get_opt(s,pos);
        obj *next = lean_string_utf8_next(s,pos);
        obj *prev = lean_string_utf8_prev(s,pos);
        put(ok);
        put(ch);
        put(lean_unbox(next));
        put(lean_unbox(prev));
        if (ok && i<n) {
            ++valid;
            CHECK(opt != lean_box(0) && lean_unbox(lean_ctor_get(opt,0)) == ch);
            CHECK(lean_string_utf8_get_bang(s,pos) == ch);
            unsigned char c = (unsigned char)lean_string_cstr(s)[i];
            if (c >= 128) {
                CHECK(lean_string_utf8_get_fast_cold(lean_string_cstr(s),i,n+1,c)==ch);
                CHECK(lean_string_utf8_next_fast_cold(i,c)==next);
            }
            CHECK(lean_string_utf8_prev(s,next)==pos);
        } else {
            CHECK(ch == 'A' && opt == lean_box(0));
        }
        lean_dec(opt);
        uint32_t other = CH(trial+i);
        lean_inc(s);
        obj *u = lean_string_utf8_set(s,pos,other);
        CHECK(lean_string_utf8_get(s,pos)==ch);
        if (ok && i<n) CHECK(lean_string_utf8_get(u,pos)==other);
        else same(s,u);
        record(u);
        put(lean_string_lt(s,u));
        put(lean_string_lt(u,s));
        if (bytes(s)==bytes(u)) put(lean_string_eq_cold(s,u));
        obj *copy = lean_mk_string_unchecked(lean_string_cstr(s),n,lean_string_len(s));
        copy = lean_string_utf8_set(copy,pos,other);
        same(u,copy);
        lean_dec(copy);
        lean_dec(u);
        for (size_t e=0; e<=n+1; ++e) {
            if (n>15 && e!=0 && e!=n && e!=n+1 && e!=i && e!=(trial+i+1)%(n+1)) continue;
            obj *t = lean_string_utf8_extract(s,pos,lean_box(e));
            record(t);
            lean_dec(t);
        }
    }
    CHECK(valid == lean_string_len(s));
}

static void unicode(unsigned trial) {
    state = 1;
    const size_t len = trial % 16;
    obj *s = lean_mk_string("");
    for (size_t i=0; i<len; ++i) {
        uint32_t c = CH(next_word());
        s = lean_string_push(s,c);
        record(s);
        CHECK(lean_string_len(s)==i+1);
    }
    positions(s,trial);
    obj *a = lean_string_to_utf8(s);
    CHECK(lean_sarray_size(a)==bytes(s) && lean_string_validate_utf8(a));
    obj *u = lean_string_from_utf8_unchecked(a);
    same(s,u);
    lean_dec(a);
    obj *list = lean_string_data(u);
    obj *cur = list;
    size_t count = 0;
    while (cur != lean_box(0)) {
        CHECK(++count <= len);
        put(lean_unbox(lean_ctor_get(cur,0)));
        cur = lean_ctor_get(cur,1);
    }
    CHECK(count==len);
    u = lean_string_mk(list);
    same(s,u);
    record(u);
    lean_dec(u);
    size_t n = bytes(s);
    if (trial % 3 == 1) lean_mark_mt(s);
    lean_inc(s);
    u = lean_string_append(s,s);
    CHECK(bytes(u)==2*n && lean_string_len(u)==2*len && bytes(s)==n);
    record(u);
    lean_inc(s);
    obj *p = lean_string_push(s,0x10ffff);
    CHECK(bytes(p)==n+4 && bytes(s)==n);
    record(p);
    p = lean_string_append(p,u);
    record(p);
    lean_dec(p);
    lean_dec(u);
    lean_dec(s);
    printf("unicode %u %016" PRIx64 "\n",trial,state);
    EMPTY();
}
static void large(void) {
    state = 1;
    size_t numbers[] = {0,1,9,10,99,100,65535,0xffffffff,SIZE_MAX/2,SIZE_MAX};
    for (size_t i=0; i<sizeof(numbers)/sizeof(numbers[0]); ++i) {
        obj *s = lean_string_of_usize(numbers[i]);
        char ref[32];
        snprintf(ref,sizeof(ref),"%zu",numbers[i]);
        CHECK(!strcmp(lean_string_cstr(s),ref));
        obj *t = lean_mk_ascii_string_unchecked(ref);
        same(s,t);
        record(s);
        lean_dec(t);
        lean_dec(s);
    }
    obj *s = lean_mk_string("ok");
    obj *huge = lean_usize_to_nat(SIZE_MAX/2+1);
    obj *prev = lean_string_utf8_prev(s,huge);
    CHECK(prev==lean_box(SIZE_MAX/2));
    CHECK(lean_string_utf8_get(s,huge)=='A' && !lean_string_is_valid_pos(s,huge));
    CHECK(lean_string_utf8_get_opt(s,huge)==lean_box(0));
    obj *next = lean_string_utf8_next(s,huge);
    obj *back = lean_string_utf8_prev(s,next);
    obj *small = lean_string_utf8_prev(s,back);
    CHECK(small==prev);
    lean_dec(back);
    lean_dec(next);
    lean_dec(huge);
    for (unsigned i=0; i<4096; ++i) s = lean_string_push(s,CH(i));
    lean_inc(s);
    obj *list = lean_string_data(s);
    obj *copy = lean_string_mk(list);
    same(s,copy);
    record(s);
    lean_dec(copy);
    lean_dec(s);
    EMPTY();
    printf("large %016" PRIx64 "\n",state);
}
int main(void) {
#ifndef ASM_STRINGS
    lean_initialize_runtime_module();
#endif
    uint8_t buf[32] = {0};
    unsigned index = 0;
    malformed(buf,0,index++);
    for (unsigned i=0; i<256; ++i) {
        buf[0]=(uint8_t)i;
        malformed(buf,1,index++);
        for (unsigned j=0; j<256; ++j) {
            buf[1]=(uint8_t)j;
            malformed(buf,2,index++);
        }
    }
    for (unsigned i=0; i<4096; ++i) {
        size_t n = 3 + i % 30;
        for (size_t j=0; j<n; ++j) buf[j]=(uint8_t)next_word();
        malformed(buf,n,index++);
    }
    for (unsigned i=0; i<512; ++i) unicode(i);
    large();
    return 0;
}
