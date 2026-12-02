// SPDX-License-Identifier: Apache-2.0
// Link once against the fixed Lean DSO and once with expr-data.o first.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <lean/lean.h>

extern lean_object * initialize_Lean_Expr(uint8_t, lean_object *);
extern void lean_initialize_runtime_module(void);
extern uint64_t lean_heartbeat_count(void) __asm__("_ZN4lean18get_num_heartbeatsEv");

extern uint64_t l_Lean_Expr_Data_hash(uint64_t);
extern uint8_t l_Lean_Expr_Data_approxDepth(uint64_t);
extern uint32_t l_Lean_Expr_Data_looseBVarRange(uint64_t);
extern uint8_t l_Lean_Expr_Data_hasFVar(uint64_t);
extern uint8_t l_Lean_Expr_Data_hasExprMVar(uint64_t);
extern uint8_t l_Lean_Expr_Data_hasLevelMVar(uint64_t);
extern uint8_t l_Lean_Expr_Data_hasLevelParam(uint64_t);
extern uint8_t l_Lean_instBEqData__1(uint64_t, uint64_t);
extern lean_object * l_Lean_Expr_Data_hash___boxed(lean_object *);
extern lean_object * l_Lean_Expr_Data_approxDepth___boxed(lean_object *);
extern lean_object * l_Lean_Expr_Data_looseBVarRange___boxed(lean_object *);
extern lean_object * l_Lean_Expr_Data_hasFVar___boxed(lean_object *);
extern lean_object * l_Lean_Expr_Data_hasExprMVar___boxed(lean_object *);
extern lean_object * l_Lean_Expr_Data_hasLevelMVar___boxed(lean_object *);
extern lean_object * l_Lean_Expr_Data_hasLevelParam___boxed(lean_object *);
extern lean_object * l_Lean_instBEqData__1___boxed(lean_object *, lean_object *);
extern lean_object * l_Lean_Expr_mkAppData(uint64_t, uint64_t);
extern lean_object * l_Lean_Expr_mkAppData___boxed(lean_object *, lean_object *);
extern lean_object * lean_expr_mk_bvar(lean_object *);
extern lean_object * lean_expr_mk_app(lean_object *, lean_object *);

typedef lean_object *(*boxed_unary)(lean_object *);
static boxed_unary const boxed_ops[] = {
    l_Lean_Expr_Data_hash___boxed,
    l_Lean_Expr_Data_approxDepth___boxed,
    l_Lean_Expr_Data_looseBVarRange___boxed,
    l_Lean_Expr_Data_hasFVar___boxed,
    l_Lean_Expr_Data_hasExprMVar___boxed,
    l_Lean_Expr_Data_hasLevelMVar___boxed,
    l_Lean_Expr_Data_hasLevelParam___boxed,
};

static uint64_t project(unsigned op, uint64_t word) {
    switch (op) {
    case 0: return l_Lean_Expr_Data_hash(word);
    case 1: return l_Lean_Expr_Data_approxDepth(word);
    case 2: return l_Lean_Expr_Data_looseBVarRange(word);
    case 3: return l_Lean_Expr_Data_hasFVar(word);
    case 4: return l_Lean_Expr_Data_hasExprMVar(word);
    case 5: return l_Lean_Expr_Data_hasLevelMVar(word);
    default: return l_Lean_Expr_Data_hasLevelParam(word);
    }
}

static lean_object * input(uint64_t word, unsigned mode) {
    lean_object * value = lean_box_uint64(word);
    if (mode == 1) {
        lean_inc(value);
    } else if (mode == 2) {
        lean_mark_mt(value);
        lean_inc(value);
    } else if (mode == 3) {
        lean_mark_persistent(value);
    }
    return value;
}

static int32_t remaining(lean_object * value, unsigned mode) {
    if (mode == 0)
        return INT32_MAX;
    int32_t rc = value->m_rc;
    if (mode == 1 || mode == 2)
        lean_dec(value);
    return rc;
}

static uint64_t unbox_result(unsigned op, lean_object * result) {
    if (op == 0) {
        uint64_t value = lean_unbox_uint64(result);
        lean_dec(result);
        return value;
    }
    return lean_unbox(result);
}

static void row(unsigned ordinal, unsigned operation, unsigned mode,
                uint64_t value, uint64_t heartbeats, int32_t rc1, int32_t rc2) {
    printf("%u %u %u %016" PRIx64 " %" PRIu64 " %d %d\n",
           ordinal, operation, mode, value, heartbeats, rc1, rc2);
}

int main(void) {
    lean_initialize_runtime_module();
    lean_object * initialized = initialize_Lean_Expr(1, lean_io_mk_world());
    if (lean_io_result_is_error(initialized)) {
        lean_io_result_show_error(initialized);
        return 2;
    }
    lean_dec(initialized);
    lean_io_mark_end_initialization();

    static uint64_t const edges[] = {
        0, 1, UINT64_MAX, UINT64_C(0xffffffff), UINT64_C(0x100000000),
        UINT64_C(0xff00000000), UINT64_C(0x10000000000),
        UINT64_C(0xf0000000000), UINT64_C(0x100000000000),
        UINT64_C(0xfffff00000000000), UINT64_C(0x12345678ff000001),
        UINT64_C(0xfedcba9802000010),
    };
    uint64_t state = UINT64_C(0x6a09e667f3bcc909);
    unsigned ordinal = 0;
    for (unsigned sample = 0; sample < 1036; ++sample) {
        uint64_t a;
        if (sample < sizeof edges / sizeof edges[0]) {
            a = edges[sample];
        } else {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            a = state;
        }
        state = state * UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
        uint64_t b = state;

        for (unsigned op = 0; op < 7; ++op)
            row(ordinal++, op, 4, project(op, a), 0, INT32_MAX, INT32_MAX);

        for (unsigned mode = 0; mode < 4; ++mode) {
            for (unsigned op = 0; op < 7; ++op) {
                lean_object * argument = input(a, mode);
                uint64_t before = lean_heartbeat_count();
                lean_object * result = boxed_ops[op](argument);
                uint64_t after = lean_heartbeat_count();
                uint64_t value = unbox_result(op, result);
                int32_t rc = remaining(argument, mode);
                row(ordinal++, op, mode, value, after - before, rc, INT32_MAX);
            }
        }

        row(ordinal++, 7, 4, l_Lean_instBEqData__1(a, b), 0, INT32_MAX, INT32_MAX);
        for (unsigned mode = 0; mode < 4; ++mode) {
            lean_object * left = input(a, mode);
            lean_object * right = input(b, mode);
            uint64_t before = lean_heartbeat_count();
            uint64_t value = lean_unbox(l_Lean_instBEqData__1___boxed(left, right));
            uint64_t after = lean_heartbeat_count();
            int32_t left_rc = remaining(left, mode);
            int32_t right_rc = remaining(right, mode);
            row(ordinal++, 7, mode, value, after - before, left_rc, right_rc);
        }

        uint64_t before = lean_heartbeat_count();
        lean_object * combined = l_Lean_Expr_mkAppData(a, b);
        uint64_t after = lean_heartbeat_count();
        uint64_t value = lean_unbox_uint64(combined);
        lean_dec(combined);
        row(ordinal++, 8, 4, value, after - before, INT32_MAX, INT32_MAX);
        for (unsigned mode = 0; mode < 4; ++mode) {
            lean_object * left = input(a, mode);
            lean_object * right = input(b, mode);
            before = lean_heartbeat_count();
            combined = l_Lean_Expr_mkAppData___boxed(left, right);
            after = lean_heartbeat_count();
            value = lean_unbox_uint64(combined);
            lean_dec(combined);
            int32_t left_rc = remaining(left, mode);
            int32_t right_rc = remaining(right, mode);
            row(ordinal++, 8, mode, value, after - before, left_rc, right_rc);
        }

        // Confirm that the same composition is stored in a genuine Expr.app.
        lean_object * function = lean_expr_mk_bvar(lean_box(a & 0xffffe));
        lean_object * argument = lean_expr_mk_bvar(lean_box(b & 0xffffe));
        uint64_t function_data = lean_expr_data(function);
        uint64_t argument_data = lean_expr_data(argument);
        lean_object * application = lean_expr_mk_app(function, argument);
        uint64_t stored_data = lean_expr_data(application);
        before = lean_heartbeat_count();
        combined = l_Lean_Expr_mkAppData(function_data, argument_data);
        after = lean_heartbeat_count();
        value = lean_unbox_uint64(combined);
        lean_dec(combined);
        lean_dec(application);
        row(ordinal++, 9, 4, value, after - before,
            value == stored_data, INT32_MAX);
    }
    return 0;
}
