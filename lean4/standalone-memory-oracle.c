// SPDX-License-Identifier: Apache-2.0
// Test-only differential driver. The assembly executable has no Lean DSO.
#include <assert.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <lean/lean.h>

extern uint64_t beats(void) __asm__("_ZN4lean18get_num_heartbeatsEv");
extern void set_beats(uint64_t) __asm__("_ZN4lean14set_heartbeatsEm");
extern void add_beats(uint64_t) __asm__("_ZN4lean14add_heartbeatsEm");

#ifdef ASM_MEMORY
extern size_t asm_live_objects(void);
#define ALLOC(name) asm_##name
#define DECL(name) extern __typeof__(lean_##name) asm_##name __asm__("lean_" #name)
DECL(alloc_ctor);
DECL(alloc_sarray);
DECL(alloc_string);
DECL(alloc_closure);
DECL(alloc_external);
DECL(mk_thunk);
DECL(thunk_pure);
#else
extern void lean_initialize_runtime_module(void);
extern void lean_initialize_thread(void);
extern void lean_finalize_thread(void);
#define ALLOC(name) lean_##name
#endif

#define CHECK(e) do { if (!(e)) { fprintf(stderr, "failed line %d: %s\n", __LINE__, #e); exit(1); } } while (0)

static void row(unsigned i) {
    // Keep the reference release's mi_malloc_small request within 1024 bytes.
    unsigned nfields = i % 64, bytes = i * 251 % 512;
    unsigned size = i % 32, cap = size + (i % 101) + (i % 11 ? 0 : 4400);
    unsigned width = 1u << (i % 4);
    set_beats(i);
    lean_object *leaf = ALLOC(alloc_ctor)(i % 244, nfields, bytes);
    for (unsigned j = 0; j < nfields; j++)
        lean_ctor_set(leaf, j, lean_box(j));
    if (bytes % 8) {
        uint64_t last;
        __builtin_memcpy(&last, (char *)leaf + lean_object_byte_size(leaf) - 8, 8);
        CHECK(last == 0);
    }
    lean_object *array = lean_alloc_array(size, cap);
    lean_object *scalar = ALLOC(alloc_sarray)(width, size, cap);
    lean_object *str = ALLOC(alloc_string)(size + 1, cap + 1, size);
    lean_string_object *text = (lean_string_object *)str;
    __builtin_memset(text->m_data, 'a', size);
    text->m_data[size] = 0;
    lean_inc_n(leaf, size);
    for (unsigned j = 0; j < size; j++)
        lean_array_set_core(array, j, leaf);
    CHECK(lean_string_len(str) == size && lean_sarray_elem_size(scalar) == width);
    unsigned fixed = i % 12;
    lean_object *closure = ALLOC(alloc_closure)((void *)row, fixed + 1, fixed);
    CHECK(lean_closure_fun(closure) == (void *)row);
    CHECK(lean_closure_num_fixed(closure) == fixed && lean_closure_arity(closure) == fixed + 1);
    lean_inc_n(leaf, fixed + 1);
    for (unsigned j = 0; j < fixed; j++)
        lean_closure_set(closure, j, leaf);
    lean_object *suspended = ALLOC(mk_thunk)(closure);
    lean_object *pure = ALLOC(thunk_pure)(leaf);
    CHECK(!lean_to_thunk(suspended)->m_value && lean_to_thunk(suspended)->m_closure == closure);
    CHECK(lean_to_thunk(pure)->m_value == leaf && !lean_to_thunk(pure)->m_closure);
    lean_object *root = ALLOC(alloc_ctor)(1, 5, 0);
    lean_ctor_set(root, 0, array);
    lean_ctor_set(root, 1, scalar);
    lean_ctor_set(root, 2, str);
    lean_ctor_set(root, 3, suspended);
    lean_ctor_set(root, 4, pure);
    if (i & 1) {
        lean_mark_mt(root);
        lean_mark_mt(root);
    }
    printf("%u %u %u %u %zu %zu %zu %zu %zu %zu %zu %zu %d %d %d %d %d ",
           i, leaf->m_tag, leaf->m_other, leaf->m_cs_sz,
           lean_object_byte_size(leaf), lean_object_data_byte_size(leaf),
           lean_object_byte_size(array), lean_object_data_byte_size(array),
           lean_object_byte_size(scalar), lean_object_data_byte_size(scalar),
           lean_object_byte_size(str), lean_object_data_byte_size(str),
           root->m_rc, leaf->m_rc, array->m_rc, scalar->m_rc, str->m_rc);
    printf("%d %d %d %zu %zu ", closure->m_rc, suspended->m_rc, pure->m_rc,
           lean_object_byte_size(closure), lean_object_byte_size(pure));
    lean_dec(root);
    printf("%d %" PRIu64 "\n", leaf->m_rc, beats());
    lean_dec(leaf);
#ifdef ASM_MEMORY
    CHECK(asm_live_objects() == 0);
#endif
}

enum { WORKERS = 6, ROUNDS = 12000 };
static pthread_barrier_t gate;
static _Atomic unsigned finalized;
static lean_object *shared;
static uint64_t results[WORKERS];
static void finalize(void *data) {
    CHECK(data == &finalized);
    atomic_fetch_add(&finalized, 1);
}
static void visit(void *data, lean_object *fn) {
    CHECK(data == &finalized);
    CHECK(lean_is_closure(fn));
    CHECK(lean_closure_arity(fn) == 1);
    CHECK(lean_closure_num_fixed(fn) == 0);
}

static void *worker(void *arg) {
#ifndef ASM_MEMORY
    lean_initialize_thread();
#endif
    unsigned id = (uintptr_t)arg;
    set_beats(100 * id);
    pthread_barrier_wait(&gate);
    for (unsigned i = 0; i < ROUNDS; i++) {
        lean_inc_ref_n_cold(shared, 3);
        lean_object *outer = ALLOC(alloc_ctor)(2, 3, (i + id) % 63);
        for (unsigned j = 0; j < 3; j++)
            lean_ctor_set(outer, j, shared);
        lean_dec(outer);
    }
    add_beats(7);
    results[id] = beats();
    pthread_barrier_wait(&gate);
    lean_dec_ref_cold(shared); // exactly one worker must finalize the object
#ifndef ASM_MEMORY
    lean_finalize_thread();
#endif
    return NULL;
}

int main(void) {
#ifndef ASM_MEMORY
    lean_initialize_runtime_module();
#endif
    for (unsigned i = 0; i < 1024; ++i)
        row(i);
    lean_object *child = ALLOC(alloc_ctor)(0, 0, 0);
    lean_object *parent = ALLOC(alloc_ctor)(1, 1, 0);
    lean_ctor_set(parent, 0, child);
    lean_mark_mt(parent);
    lean_mark_persistent(parent);
    lean_inc(child);
    lean_dec(parent);
    CHECK(parent->m_rc == 0 && child->m_rc == 0);
    lean_free_object(parent);
    lean_free_object(child);

    lean_external_class cls = { finalize, visit };
    shared = ALLOC(alloc_external)(&cls, &finalized);
    lean_mark_mt(shared);
    lean_inc_ref_n_cold(shared, WORKERS - 1);
    CHECK(shared->m_rc == -WORKERS);
    set_beats(42);
    pthread_t threads[WORKERS];
    CHECK(!pthread_barrier_init(&gate, NULL, WORKERS));
    for (unsigned i = 0; i < WORKERS; ++i)
        CHECK(!pthread_create(&threads[i], NULL, worker, (void *)(uintptr_t)i));
    for (unsigned i = 0; i < WORKERS; ++i) {
        CHECK(!pthread_join(threads[i], NULL));
        CHECK(results[i] == 100 * i + ROUNDS + 7);
        printf("worker %u %" PRIu64 "\n", i, results[i]);
    }
    CHECK(!pthread_barrier_destroy(&gate));
    CHECK(beats() == 42 && atomic_load(&finalized) == 1);
#ifdef ASM_MEMORY
    CHECK(asm_live_objects() == 0);
#endif
    return 0;
}
