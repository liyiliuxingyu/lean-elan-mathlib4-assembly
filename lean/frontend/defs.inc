# SPDX-License-Identifier: Apache-2.0
# Token, source-expression and type tags belong to distinct enumerations.
.equ T_EOF, 0
.equ T_ID, 1
.equ T_THEOREM, 2
.equ T_FUN, 3
.equ T_PROP, 4
.equ T_LP, 5
.equ T_RP, 6
.equ T_COLON, 7
.equ T_ASSIGN, 8
.equ T_ARROW, 9
.equ T_FAT, 10
.equ T_ANON, 11
.equ T_RESERVED, 12
.equ T_DEF, 13
.equ T_UINT64, 14
.equ T_NUM, 15
.equ T_ADD, 16
.equ T_SUB, 17
.equ T_MUL, 18
.equ T_DIV, 19
.equ T_MOD, 20
.equ T_BIT_OR, 21
.equ T_BIT_XOR, 22
.equ T_BIT_AND, 23
.equ T_SHL, 24
.equ T_SHR, 25
.equ T_COMPLEMENT, 26
.equ T_IF, 27
.equ T_THEN, 28
.equ T_ELSE, 29
# Contiguous indices into UInt64's table of false-branch jumps.
.equ T_U64_EQ, 30
.equ T_U64_NE, 31
.equ T_U64_LT, 32
.equ T_U64_LE, 33
.equ T_U64_GT, 34
.equ T_U64_GE, 35
# Theorem mode and shared let syntax.
.equ T_QUAL, 64
.equ T_AND, 65
.equ T_OR, 66
.equ T_IFF, 67
.equ T_NOT, 68
.equ T_LET, 69
.equ T_HAVE, 70
.equ T_SEMI, 71
.equ T_BY, 72
.equ T_BULLET, 73
.equ T_LBRACE, 74
.equ T_RBRACE, 75
.equ T_ANDTHEN, 76

.equ E_NAME, 1
.equ E_APP, 2
.equ E_ARROW, 3
.equ E_LAM, 4
.equ E_SORT, 5
.equ E_AND, 6
.equ E_OR, 7
.equ E_IFF, 8
.equ E_NOT, 9
.equ E_ASCR, 10
.equ E_LET, 11
.equ E_HAVE, 12
.equ E_ASSUMPTION, 13
.equ E_BY, 14
.equ E_TACTIC_LET, 15
.equ E_TACTIC_HAVE, 16
.equ E_EXACT, 17
.equ E_CONSTRUCTOR, 18
.equ E_LEFT, 19
.equ E_RIGHT, 20
.equ E_FOCUS, 21
.equ E_ALL_GOALS, 22
.equ E_FOCUS_MAIN, 23
.equ E_PAREN, 24
.equ E_SKIP, 25
.equ E_DONE, 26
.equ E_ROTATE_LEFT, 27
.equ E_ROTATE_RIGHT, 28
.equ E_APPLY, 29
.equ Y_VAR, 1
.equ Y_ARROW, 2
.equ Y_FORALL, 3
.equ Y_SORT, 4
.equ Y_AND, 5
.equ Y_META, 6
.equ Y_BINARY_CTOR, 7
.equ Y_OR, 8
.equ Y_IFF, 9
.equ Y_NOT_CTOR, 10
.ifdef C_SCALAR
.equ MAX_SOURCE, 2097152
.else
.equ MAX_SOURCE, 1048576
.endif
.equ MAX_NAMES, 65536
.equ MAX_AST, 131072
.equ MAX_TYPES, 262144
.equ MAX_LOCALS, 8192

# Frames grow down from Linux's initial stack pointer. Refuse deep input
# before parser, substitution, or checker recursion can exhaust the stack.
.macro guard
    cmp rsp, qword ptr [rip + stack_floor]
    jb fail_limit
    sub qword ptr [rip + fuel], 1
    jz fail_limit
.endm

.macro expect tag
    cmp dword ptr [rip + token], \tag
    jne fail_syntax
    call next_token
.endm
