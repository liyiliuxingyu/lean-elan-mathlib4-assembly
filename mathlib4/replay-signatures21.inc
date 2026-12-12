# SPDX-License-Identifier: Apache-2.0
# Extra Init signatures pinned to Lean 4.19.0. Pattern leaves count backwards
# from the last actual argument. Each head descriptor gives name, arity,
# universe expression and whether an Exists predicate must be a lambda.
.equ SORT_FIRST21, 4
.equ DECIDABLE21, 5
.Ldecidable21: .asciz "Decidable"
.equ IF21_ARG4, 25
.equ IF21_B2, 26
.equ IF21_B3, 27
.equ IF21_LITERAL0, 28
.equ IF21_LITERAL1, 29
.equ IF21_HEAD, 30
.equ L21_SAME, 0
.equ L21_NIL, 1
.equ L21_ZERO, 2
.equ L21_ONE, 3
.equ L21_U, 4
.equ L21_V, 5
.equ L21_UU, 6
.equ L21_VV, 7
.equ L21_SU, 8
.equ L21_SV, 9
.equ L21_SUB, 10                  # max 1 u
.equ L21_PROD, 11                 # max (u+1) (v+1)
.equ L21_PROD_REV, 12             # max (v+1) (u+1)
.equ L21_FUN, 13                  # imax u v
.equ L21_UUU, 14
.equ L21_ZERO3, 15
.equ L21_ZERO2, 16
.balign 8
.Lheads21:
.macro head21 key, spelling, arity, levels=L21_SAME, binder=0
    .pushsection .rodata.replay21_names,"a",@progbits
.Lname21_\key: .asciz "\spelling"
    .popsection
    .equ \key, IF21_HEAD + (.-.Lheads21)/8
    .long .Lname21_\key - .Lheads21
    .byte \arity, \levels, \binder, 0
.endm
head21 E21_EQ_U, Eq, 3, L21_U
head21 E21_EQ_V, Eq, 3, L21_V
head21 E21_EQ_SU, Eq, 3, L21_SU
head21 E21_EQ_SV, Eq, 3, L21_SV
head21 E21_EQ_ONE, Eq, 3, L21_ONE
head21 E21_EQ_SUB, Eq, 3, L21_SUB
head21 E21_EQ_PROD, Eq, 3, L21_PROD
head21 E21_EQ_FUN, Eq, 3, L21_FUN
head21 E21_EX_SUB, Exists, 2, L21_SUB, 1
head21 E21_EX_PROD, Exists, 2, L21_PROD_REV, 1
head21 E21_EX_SU, Exists, 2, L21_SU, 1
head21 E21_EX_SV, Exists, 2, L21_SV, 1
head21 E21_EX_ONE, Exists, 2, L21_ONE, 1
head21 E21_EX_RAW, Exists, 2, L21_ZERO
head21 E21_TI, True.intro, 0, L21_NIL
head21 E21_GT, GT.gt, 4
head21 E21_LT, LT.lt, 4
head21 E21_GE, GE.ge, 4
head21 E21_LE, LE.le, 4
head21 E21_ITE, ite, 5
head21 E21_DITE, dite, 5
head21 E21_SUBVAL, Subtype.val, 3
head21 E21_FST, Prod.fst, 3
head21 E21_SND, Prod.snd, 3
head21 E21_SUM, Sum, 2
head21 E21_INL, Sum.inl, 3
head21 E21_INR, Sum.inr, 3
head21 E21_MEM, Membership.mem, 5, L21_UU
head21 E21_MEMV, Membership.mem, 5, L21_VV
head21 E21_LIST, List, 1, L21_U
head21 E21_LISTV, List, 1, L21_V
head21 E21_INST, List.instMembership, 1, L21_U
head21 E21_INSTV, List.instMembership, 1, L21_V
head21 E21_CONS, List.cons, 3
head21 E21_NIL, List.nil, 1
head21 E21_MAP, List.map, 4
head21 E21_NODUP, List.Nodup, 2
head21 E21_REV, List.reverse, 2
head21 E21_OPTION, Option, 1
head21 E21_OPTINST, Option.instMembership, 1
head21 E21_SOME, Option.some, 2
head21 E21_FIN, Fin, 1, L21_NIL
head21 E21_LT_FIN, instLTFin, 1, L21_NIL
head21 E21_VAL, Fin.val, 2, L21_NIL
head21 E21_NAT, Nat, 0, L21_NIL
head21 E21_SUC, Nat.succ, 1, L21_NIL
head21 E21_LT0, LT.lt, 4, L21_ZERO
head21 E21_LE0, LE.le, 4, L21_ZERO
head21 E21_LT_NAT, instLTNat, 0, L21_NIL
head21 E21_LE_NAT, instLENat, 0, L21_NIL
head21 E21_BOOL, Bool, 0, L21_NIL
head21 E21_BF, Bool.false, 0, L21_NIL
head21 E21_BT, Bool.true, 0, L21_NIL
head21 E21_EX_FUN, Exists, 2, L21_FUN, 1
head21 E21_EX_V, Exists, 2, L21_V, 1
head21 E21_NONE, Option.none, 1
head21 E21_NONEMPTY, Nonempty, 1
head21 E21_NONEMPTY0, Nonempty, 1, L21_ZERO
head21 E21_FLAT, List.flatMap, 4
head21 E21_PAIR_U, List.Pairwise, 3, L21_U
head21 E21_PAIR_V, List.Pairwise, 3, L21_V
head21 E21_FILTER, List.filter, 3
head21 E21_LEN, List.length, 2
head21 E21_HAPPEND, HAppend.hAppend, 6, L21_UUU
head21 E21_IAPPEND, instHAppendOfAppend, 2
head21 E21_APPEND, List.instAppend, 1
head21 E21_LIST0, List, 1, L21_ZERO
head21 E21_MEM0, Membership.mem, 5, L21_ZERO2
head21 E21_INST0, List.instMembership, 1, L21_ZERO
head21 E21_RANGE, List.range, 1, L21_NIL
head21 E21_NE_ONE, Ne, 3, L21_ONE
head21 E21_NUM, OfNat.ofNat, 3, L21_ZERO
head21 E21_NUMINST, instOfNatNat, 1, L21_NIL
head21 E21_ADD, HAdd.hAdd, 6, L21_ZERO3
head21 E21_HADD, instHAdd, 2, L21_ZERO
head21 E21_ADDN, instAddNat, 0, L21_NIL
head21 E21_SUB, HSub.hSub, 6, L21_ZERO3
head21 E21_HSUB, instHSub, 2, L21_ZERO
head21 E21_SUBN, instSubNat, 0, L21_NIL
head21 E21_MUL, HMul.hMul, 6, L21_ZERO3
head21 E21_HMUL, instHMul, 2, L21_ZERO
head21 E21_MULN, instMulNat, 0, L21_NIL
.purgem head21

.pushsection .text
.Lif_literal21:
    call .Lexpr
    test rax, rax
    jz .Lif_node_fail
    cmp byte ptr [rax+7], 9
    jne .Lif_node_fail
    mov rdi, r12
    mov rsi, [rax+8]
    mov edx, 16
    call mathlib_olean_object
    test rax, rax
    jz .Lif_node_fail
    cmp dword ptr [rax+4], 0x00010010
    jne .Lif_node_fail
    sub r15d, IF21_LITERAL0
    lea edx, [r15*2+1]
    cmp [rax+8], rdx
    jne .Lif_node_fail
    jmp .Lif_node_ok

# r15d is the descriptor index. The caller's parsed target is on the stack.
.Lif_node21:
    sub r15d, IF21_HEAD
    lea rsi, [rip+.Lheads21]
    lea r15, [rsi+r15*8]
    movsxd rax, dword ptr [r15]
    add rsi, rax
    lea rdi, [rsp+NAME]
    call .Lsame_name
    jne .Lif_node_fail
    movzx eax, byte ptr [r15+4]
    cmp [rsp+ARGC], eax
    jne .Lif_node_fail
    mov rsi, [rsp+UNIV]
    call .Lif_universes21
    test eax, eax
    jz .Lif_node_fail
    cmp byte ptr [r15+6], 0
    jne .Lif_exists_lambda
    movzx r15d, byte ptr [r15+4]
    jmp .Lif_children

# Resolve all universe operands from the validated proof spine. Direct
# matches use pointer identity. The derived cases inspect list lengths,
# levels and constructors explicitly, without relying on cached hashes.
.macro object21 header, size=24
    mov rdi, r12
    mov edx, \size
    call mathlib_olean_object
    test rax, rax
    jz .Luniv_fail21
    cmp dword ptr [rax+4], \header
    jne .Luniv_fail21
.endm
.Lif_universes21:
    push rbp
    sub rsp, 32
    movzx ebp, byte ptr [r15+5]
    cmp ebp, L21_SAME
    je .Luniv_same21
    cmp ebp, L21_NIL
    je .Luniv_nil21
    object21 0x01020018
    mov rdx, [rax+8]
    mov [rsp], rdx                # target's first level
    mov rsi, [rax+16]
    cmp ebp, L21_UUU
    je .Luniv_triple21
    cmp ebp, L21_ZERO3
    je .Luniv_triple21
    cmp ebp, L21_ZERO2
    je .Luniv_double21
    cmp ebp, L21_UU
    je .Luniv_double21
    cmp ebp, L21_VV
    jne .Luniv_single21
    jmp .Luniv_double21
.Luniv_triple21:
    object21 0x01020018
    mov rdx, [rsp]
    cmp [rax+8], rdx
    jne .Luniv_fail21
    mov rsi, [rax+16]
    cmp ebp, L21_ZERO3
    mov ebp, L21_ZERO2
    je .Luniv_double21
    mov ebp, L21_UU
.Luniv_double21:
    object21 0x01020018
    mov rdx, [rsp]
    cmp [rax+8], rdx
    jne .Luniv_fail21
    mov rsi, [rax+16]
    cmp ebp, L21_ZERO2
    jne .Luniv_reduce21
    mov ebp, L21_ZERO
    jmp .Luniv_single21
.Luniv_reduce21:
    sub ebp, L21_UU-L21_U
.Luniv_single21:
    cmp rsi, 1
    jne .Luniv_fail21
    mov rsi, [rsp]
    cmp ebp, L21_ZERO
    je .Luniv_nil21
    cmp ebp, L21_ONE
    je .Luniv_one21
    mov rsi, [rbx+UNIV]
    object21 0x01020018
    mov rdx, [rax+8]
    mov [rsp+8], rdx             # theorem's u
    cmp ebp, L21_U
    je .Luniv_exact21
    cmp ebp, L21_SU
    je .Luniv_succ21
    cmp ebp, L21_SUB
    je .Luniv_sub21
    mov rsi, [rax+16]
    object21 0x01020018
    mov rdx, [rax+8]
    mov [rsp+16], rdx            # theorem's v
    cmp ebp, L21_V
    je .Luniv_exact21
    cmp ebp, L21_SV
    je .Luniv_succ21
    cmp ebp, L21_FUN
    je .Luniv_fun21
    cmp ebp, L21_PROD_REV
    jne .Luniv_prod21
    xchg rdx, [rsp+8]
    mov [rsp+16], rdx
.Luniv_prod21:
    # max (u+1) (u+1) may simplify to u+1.
    mov rsi, [rsp]
    cmp [rsp+8], rdx
    jne .Luniv_pair21
    object21 0x01010018
    mov rdx, [rsp+8]
    jmp .Luniv_child21
.Luniv_pair21:
    object21 0x02020020, 32
    mov rdx, [rax+16]
    mov [rsp+24], rdx
    mov rsi, [rax+8]
    object21 0x01010018
    mov rdx, [rsp+8]
    cmp [rax+8], rdx
    jne .Luniv_fail21
    mov rsi, [rsp+24]
    object21 0x01010018
    mov rdx, [rsp+16]
    jmp .Luniv_child21
.Luniv_sub21:
    # max 1 0 = 1. For a syntactic successor u, max 1 u = u.
    mov rsi, [rsp]
    cmp rdx, 1
    je .Luniv_one21
    cmp rsi, rdx
    jne .Luniv_sub_max21
    object21 0x01010018
    jmp .Luniv_ok21
.Luniv_sub_max21:
    object21 0x02020020, 32
    mov rdx, [rsp+8]
    cmp [rax+16], rdx
    jne .Luniv_fail21
    mov rsi, [rax+8]
.Luniv_one21:
    object21 0x01010018
    mov edx, 1
    jmp .Luniv_child21
.Luniv_fun21:
    # imax u 0 = 0, imax u u = u, imax 0 v = v.
    cmp rdx, 1
    je .Luniv_exact21
    cmp [rsp+8], rdx
    je .Luniv_exact21
    cmp qword ptr [rsp+8], 1
    je .Luniv_exact21
    mov rsi, [rsp]
    object21 0x03020020, 32
    mov rdx, [rsp+8]
    cmp [rax+8], rdx
    jne .Luniv_fail21
    mov rdx, [rsp+16]
    cmp [rax+16], rdx
    jmp .Luniv_return21
.Luniv_exact21:
    cmp [rsp], rdx
    jmp .Luniv_return21
.Luniv_succ21:
    mov rsi, [rsp]
    object21 0x01010018
    mov rdx, [rsp+8]
    cmp ebp, L21_SU
    je .Luniv_child21
    mov rdx, [rsp+16]
.Luniv_child21:
    cmp [rax+8], rdx
    jmp .Luniv_return21
.Luniv_same21:
    cmp rsi, [rbx+UNIV]
    jmp .Luniv_return21
.Luniv_nil21:
    cmp rsi, 1
.Luniv_return21:
    sete al
    movzx eax, al
    jmp .Luniv_done21
.Luniv_ok21:
    mov eax, 1
    jmp .Luniv_done21
.Luniv_fail21:
    xor eax, eax
.Luniv_done21:
    add rsp, 32
    pop rbp
    ret
.purgem object21
.popsection

.macro law21 key, spelling, arity, levels, extra, shape:vararg
    .pushsection .rodata.replay_signatures,"a",@progbits
.Llaw21_\key: .asciz "\spelling"
.Lpattern21_\key: .byte \shape
    .popsection
    iff_init_rule .Llaw21_\key, .Lpattern21_\key, \arity, \levels, \extra
.endm

# Short aliases keep the two prefix trees legible. A3/A4 count explicit
# arguments from the end, B0..B3 refer exclusively to signature binders.
.equ A3_21, IF20_ARG3
.equ A4_21, IF21_ARG4
.equ B0_21, IF20_B0
.equ B1_21, IF20_B1
.equ B2_21, IF21_B2
.equ B3_21, IF21_B3
.equ AP21, IF20_APP
.equ PI21, IF12_ARROW
.equ LM21, IF20_LAMBDA
.equ EQ21, IF11_EQ
.equ AND21, IF11_AND
.equ OR21, IF12_OR
.macro iff21_entries
    law21 gt, gt_iff_lt, 4,1,0, E21_GT,A3_21,2,1,0, E21_LT,A3_21,2,0,1
    law21 ge, ge_iff_le, 4,1,0, E21_GE,A3_21,2,1,0, E21_LE,A3_21,2,0,1
    law21 left, ite_eq_left_iff, 5,1,0, EQ21,A4_21,E21_ITE,A4_21,A3_21,2,1,0,1, PI21,IF12_NOT,A3_21,EQ21,A4_21,0,1
    law21 right, ite_eq_right_iff, 5,1,0, EQ21,A4_21,E21_ITE,A4_21,A3_21,2,1,0,0, PI21,A3_21,EQ21,A4_21,1,0
    law21 dleft, dite_eq_left_iff, 5,1,0, EQ21,A4_21,E21_DITE,A4_21,A3_21,2,LM21,A3_21,1,LM21,IF12_NOT,A3_21,AP21,0,B0_21,1, PI21,IF12_NOT,A3_21,EQ21,A4_21,AP21,0,B0_21,1
    law21 dright, dite_eq_right_iff, 5,1,0, EQ21,A4_21,E21_DITE,A4_21,A3_21,2,LM21,A3_21,AP21,1,B0_21,LM21,IF12_NOT,A3_21,0,0, PI21,A3_21,EQ21,A4_21,AP21,1,B0_21,0

    # The theorem levels of forall_apply_eq_imp_iff are ordered β, α.
    # The Eq node checks β. SORT20 checks the local domain α at the last
    # theorem level. For funext_iff the domain is at the first level.
    law21 funext, funext_iff, 4,2,SORT_FIRST21, E21_EQ_FUN,PI21,A3_21,AP21,2,B0_21,1,0, PI21,A3_21,E21_EQ_V,AP21,2,B0_21,AP21,1,B0_21,AP21,0,B0_21
    law21 apply, forall_apply_eq_imp_iff, 4,2,SORT20, PI21,2,PI21,A3_21,PI21,E21_EQ_U,2,AP21,1,B0_21,B1_21,AP21,0,B2_21, PI21,A3_21,AP21,0,AP21,1,B0_21
    law21 apply2, "«forall_apply_eq_imp_iff₂»", 5,2,SORT20, PI21,A3_21,PI21,A4_21,PI21,AP21,1,B0_21,PI21,E21_EQ_U,A3_21,AP21,2,B1_21,B2_21,AP21,0,B3_21, PI21,A4_21,PI21,AP21,1,B0_21,AP21,0,AP21,2,B1_21
    law21 eqrr, exists_eq_right_right, 4,1,0, IF20_EXISTS,A3_21,AND21,AP21,2,B0_21,AND21,AP21,1,B0_21,EQ21,A3_21,B0_21,0, AND21,AP21,2,0,AP21,1,0
    law21 exleft, exists_true_left, 1,0,0, E21_EX_RAW,IF11_TRUE,0, AP21,0,E21_TI
    law21 extrue, exists_prop_of_true, 3,0,0, IF12_EXISTS_PROP,2,AP21,1,B0_21, AP21,1,0
    law21 eqcomm, Eq.comm, 3,1,0, EQ21,2,1,0, EQ21,2,0,1

    law21 subex, Subtype.exists, 3,1,0, E21_EX_SUB,IF20_SUBTYPE,2,LM21,2,AP21,1,B0_21,AP21,0,B0_21, IF20_EXISTS,2,IF12_EXISTS_PROP,AP21,1,B0_21,AP21,0,IF20_SUBMK,2,LM21,2,AP21,1,B0_21,B1_21,B0_21
    law21 subext, Subtype.ext_iff, 4,1,0, E21_EQ_SUB,IF20_SUBTYPE,A3_21,LM21,A3_21,AP21,2,B0_21,1,0, EQ21,A3_21,E21_SUBVAL,A3_21,LM21,A3_21,AP21,2,B0_21,1,E21_SUBVAL,A3_21,LM21,A3_21,AP21,2,B0_21,0
    law21 prodex, Prod.exists, 3,2,0, E21_EX_PROD,IF20_PROD,2,1,AP21,0,B0_21, E21_EX_SU,2,E21_EX_SV,1,AP21,0,IF20_PRODMK,2,1,B1_21,B0_21
    law21 prodext, Prod.ext_iff, 4,2,0, E21_EQ_PROD,IF20_PROD,A3_21,2,1,0, AND21,E21_EQ_SU,A3_21,E21_FST,A3_21,2,1,E21_FST,A3_21,2,0,E21_EQ_SV,2,E21_SND,A3_21,2,1,E21_SND,A3_21,2,0
    law21 sumall, Sum.forall, 3,2,0, PI21,E21_SUM,2,1,AP21,0,B0_21, AND21,PI21,2,AP21,0,E21_INL,2,1,B0_21,PI21,1,AP21,0,E21_INR,2,1,B0_21
    law21 sumex, Sum.exists, 3,2,0, E21_EX_PROD,E21_SUM,2,1,AP21,0,B0_21, OR21,E21_EX_SU,2,AP21,0,E21_INL,2,1,B0_21,E21_EX_SV,1,AP21,0,E21_INR,2,1,B0_21

    # Membership checks include the actual instance, container and element
    # type. An arbitrary local Membership instance would change the result.
    law21 memcons, List.mem_cons, 4,1,0, E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,E21_CONS,A3_21,2,1,0, OR21,E21_EQ_SU,A3_21,0,2,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,1,0
    law21 memone, List.mem_singleton, 3,1,0, E21_MEM,2,E21_LIST,2,E21_INST,2,E21_CONS,2,0,E21_NIL,2,1, E21_EQ_SU,2,1,0
    law21 memmap, List.mem_map, 5,2,0, E21_MEMV,A3_21,E21_LISTV,A3_21,E21_INSTV,A3_21,E21_MAP,A4_21,A3_21,1,0,2, E21_EX_SU,A4_21,AND21,E21_MEM,A4_21,E21_LIST,A4_21,E21_INST,A4_21,0,B0_21,E21_EQ_SV,A3_21,AP21,1,B0_21,2
    law21 memrev, List.mem_reverse, 3,1,0, E21_MEM,2,E21_LIST,2,E21_INST,2,E21_REV,2,0,1, E21_MEM,2,E21_LIST,2,E21_INST,2,0,1
    law21 nodup, List.nodup_cons, 3,1,0, E21_NODUP,2,E21_CONS,2,1,0, AND21,IF12_NOT,E21_MEM,2,E21_LIST,2,E21_INST,2,0,1,E21_NODUP,2,0
    law21 memall, List.forall_mem_cons, 4,1,0, PI21,A3_21,PI21,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,E21_CONS,A3_21,1,0,B0_21,AP21,2,B1_21, AND21,AP21,2,1,PI21,A3_21,PI21,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,0,B0_21,AP21,2,B1_21
    law21 memopt, Option.mem_def, 3,1,0, E21_MEM,2,E21_OPTION,2,E21_OPTINST,2,0,1, E21_EQ_SU,E21_OPTION,2,0,E21_SOME,2,1
    law21 some, Option.some_inj, 3,1,0, E21_EQ_SU,E21_OPTION,2,E21_SOME,2,1,E21_SOME,2,0, E21_EQ_SU,2,1,0

    law21 finext, Fin.ext_iff, 3,0,0, E21_EQ_ONE,E21_FIN,2,1,0, E21_EQ_ONE,E21_NAT,E21_VAL,2,1,E21_VAL,2,0
    law21 finlt, Fin.lt_iff_val_lt_val, 3,0,0, E21_LT0,E21_FIN,2,E21_LT_FIN,2,1,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_VAL,2,1,E21_VAL,2,0
    law21 ltsuc, Nat.lt_succ_iff, 2,0,0, E21_LT0,E21_NAT,E21_LT_NAT,1,E21_SUC,0, E21_LE0,E21_NAT,E21_LE_NAT,1,0
    law21 ltsuc2, Nat.lt_succ, 2,0,0, E21_LT0,E21_NAT,E21_LT_NAT,1,E21_SUC,0, E21_LE0,E21_NAT,E21_LE_NAT,1,0
    law21 le, Nat.succ_le_succ_iff, 2,0,0, E21_LE0,E21_NAT,E21_LE_NAT,E21_SUC,1,E21_SUC,0, E21_LE0,E21_NAT,E21_LE_NAT,1,0
    law21 lt, Nat.succ_lt_succ_iff, 2,0,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_SUC,1,E21_SUC,0, E21_LT0,E21_NAT,E21_LT_NAT,1,0
    law21 boolall, Bool.forall_bool, 1,0,0, PI21,E21_BOOL,AP21,0,B0_21, AND21,AP21,0,E21_BF,AP21,0,E21_BT
    law21 boolex, Bool.exists_bool, 1,0,0, E21_EX_ONE,E21_BOOL,AP21,0,B0_21, OR21,AP21,0,E21_BF,AP21,0,E21_BT

    law21 skolem, Classical.skolem, 3,2,SORT_FIRST21, PI21,2,E21_EX_V,AP21,1,B0_21,AP21,AP21,0,B1_21,B0_21, E21_EX_FUN,PI21,2,AP21,1,B0_21,PI21,2,AP21,AP21,0,B0_21,AP21,B1_21,B0_21
    law21 alltrue, forall_prop_of_true, 3,0,SORT20, PI21,2,AP21,1,B0_21, AP21,1,0
    law21 dec, Decidable.not_not, 2,0,DECIDABLE21, IF12_NOT,IF12_NOT,1, 1
    law21 orr, or_iff_right_iff_imp, 2,0,0, IF18_IFF,OR21,1,0,0, PI21,1,0
    law21 orl, or_iff_left_iff_imp, 2,0,0, IF18_IFF,OR21,1,0,1, PI21,0,1
    law21 notand, "not_and'", 2,0,0, IF12_NOT,AND21,1,0, PI21,0,IF12_NOT,1
    law21 impnot, imp_not_comm, 2,0,0, PI21,1,IF12_NOT,0, PI21,0,IF12_NOT,1
    law21 andr, and_right_comm, 3,0,0, AND21,AND21,2,1,0, AND21,AND21,2,0,1
    law21 andand, and_and_and_comm, 4,0,0, AND21,AND21,A3_21,2,AND21,1,0, AND21,AND21,A3_21,1,AND21,2,0
    law21 notself, not_and_self_iff, 1,0,0, AND21,IF12_NOT,0,0, IF12_FALSE
    law21 nonempty, nonempty_prop, 1,0,0, E21_NONEMPTY0,0, 0
    law21 selfor, iff_self_or, 2,0,0, IF18_IFF,1,OR21,1,0, PI21,0,1
    law21 iffimp, iff_iff_implies_and_implies, 2,0,0, IF18_IFF,1,0, AND21,PI21,1,0,PI21,0,1
    law21 exprop, "exists_prop'", 2,1,0, IF20_EXISTS,1,0, AND21,E21_NONEMPTY,1,0
    law21 optall, Option.forall, 2,1,0, PI21,E21_OPTION,1,AP21,0,B0_21, AND21,AP21,0,E21_NONE,1,PI21,1,AP21,0,E21_SOME,1,B0_21
    law21 optex, Option.exists, 2,1,0, E21_EX_SU,E21_OPTION,1,AP21,0,B0_21, OR21,AP21,0,E21_NONE,1,E21_EX_SU,1,AP21,0,E21_SOME,1,B0_21

    law21 memflat, List.mem_flatMap, 5,2,0, E21_MEMV,A3_21,E21_LISTV,A3_21,E21_INSTV,A3_21,E21_FLAT,A4_21,A3_21,2,0,1, E21_EX_SU,A4_21,AND21,E21_MEM,A4_21,E21_LIST,A4_21,E21_INST,A4_21,0,B0_21,E21_MEMV,A3_21,E21_LISTV,A3_21,E21_INSTV,A3_21,AP21,2,B0_21,1
    law21 filter, List.mem_filter, 4,1,0, E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,E21_FILTER,A3_21,2,1,0, AND21,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,1,0,E21_EQ_ONE,E21_BOOL,AP21,2,0,E21_BT
    law21 paircons, List.pairwise_cons, 4,1,0, E21_PAIR_U,A3_21,2,E21_CONS,A3_21,1,0, AND21,PI21,A3_21,PI21,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,0,B0_21,AP21,AP21,2,1,B1_21,E21_PAIR_U,A3_21,2,0
    law21 pairmap, List.pairwise_map, 5,2,0, E21_PAIR_V,A3_21,1,E21_MAP,A4_21,A3_21,2,0, E21_PAIR_U,A4_21,LM21,A4_21,LM21,A4_21,AP21,AP21,1,AP21,2,B1_21,AP21,2,B0_21,0
    law21 memne, List.forall_mem_ne, 3,1,0, PI21,2,PI21,E21_MEM,2,E21_LIST,2,E21_INST,2,0,B0_21,IF12_NOT,E21_EQ_SU,2,1,B1_21, IF12_NOT,E21_MEM,2,E21_LIST,2,E21_INST,2,0,1
    law21 memapp, List.mem_append, 4,1,0, E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,E21_HAPPEND,E21_LIST,A3_21,E21_LIST,A3_21,E21_LIST,A3_21,E21_IAPPEND,E21_LIST,A3_21,E21_APPEND,A3_21,1,0,2, OR21,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,1,2,E21_MEM,A3_21,E21_LIST,A3_21,E21_INST,A3_21,0,2
    law21 range, List.mem_range, 2,0,0, E21_MEM0,E21_NAT,E21_LIST0,E21_NAT,E21_INST0,E21_NAT,E21_RANGE,0,1, E21_LT0,E21_NAT,E21_LT_NAT,1,0
    law21 length, List.length_eq_zero_iff, 2,1,0, E21_EQ_ONE,E21_NAT,E21_LEN,1,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0, E21_EQ_SU,E21_LIST,1,0,E21_NIL,1
    law21 finltdef, Fin.lt_def, 3,0,0, E21_LT0,E21_FIN,2,E21_LT_FIN,2,1,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_VAL,2,1,E21_VAL,2,0
    law21 pos, Nat.pos_iff_ne_zero, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0,0, E21_NE_ONE,E21_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0
    law21 lto, Nat.lt_one_iff, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL1,E21_NUMINST,IF21_LITERAL1, E21_EQ_ONE,E21_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0
    law21 lez, Nat.le_zero, 1,0,0, E21_LE0,E21_NAT,E21_LE_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0, E21_EQ_ONE,E21_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0
    law21 sucle, Nat.succ_le, 2,0,0, E21_LE0,E21_NAT,E21_LE_NAT,E21_SUC,1,0, E21_LT0,E21_NAT,E21_LT_NAT,1,0
    law21 sub, Nat.sub_eq_zero_iff_le, 2,0,0, E21_EQ_ONE,E21_NAT,E21_SUB,E21_NAT,E21_NAT,E21_NAT,E21_HSUB,E21_NAT,E21_SUBN,1,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0, E21_LE0,E21_NAT,E21_LE_NAT,1,0
    law21 mul, Nat.mul_eq_zero, 2,0,0, E21_EQ_ONE,E21_NAT,E21_MUL,E21_NAT,E21_NAT,E21_NAT,E21_HMUL,E21_NAT,E21_MULN,0,1,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0, OR21,E21_EQ_ONE,E21_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0,E21_EQ_ONE,E21_NAT,1,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0
    law21 ltadd, Nat.lt_add_one_iff, 2,0,0, E21_LT0,E21_NAT,E21_LT_NAT,1,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,0,E21_NUM,E21_NAT,IF21_LITERAL1,E21_NUMINST,IF21_LITERAL1, E21_LE0,E21_NAT,E21_LE_NAT,1,0
    law21 addle, Nat.add_one_le_iff, 2,0,0, E21_LE0,E21_NAT,E21_LE_NAT,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,1,E21_NUM,E21_NAT,IF21_LITERAL1,E21_NUMINST,IF21_LITERAL1,0, E21_LT0,E21_NAT,E21_LT_NAT,1,0
    law21 addltr, Nat.add_lt_add_iff_right, 3,0,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,1,2,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,0,2, E21_LT0,E21_NAT,E21_LT_NAT,1,0
    law21 addler, Nat.add_le_add_iff_right, 3,0,0, E21_LE0,E21_NAT,E21_LE_NAT,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,2,0,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,1,0, E21_LE0,E21_NAT,E21_LE_NAT,2,1
    law21 addlel, Nat.add_le_add_iff_left, 3,0,0, E21_LE0,E21_NAT,E21_LE_NAT,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,0,2,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,0,1, E21_LE0,E21_NAT,E21_LE_NAT,2,1
.endm
