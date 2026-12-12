# SPDX-License-Identifier: Apache-2.0
# The outer eq_true/eq_false application has already supplied a well-typed
# proposition and the identical explicit operand. Check the actual proof h
# by matching the instantiated type P (or Not P) and the terminal constant.
.Ltruth21:
    law21 x_exists_eq, exists_eq, 2,1,0, IF20_EXISTS,1,IF11_EQ,1,B0_21,0, IF11_TRUE
    law21 x_fin, Fin.is_lt, 2,0,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_VAL,1,0,1, IF11_TRUE
    law21 x_pos, Nat.zero_lt_succ, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0,E21_SUC,0, IF11_TRUE
    law21 x_add, Nat.le_add_right, 2,0,0, E21_LE0,E21_NAT,E21_LE_NAT,1,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,1,0, IF11_TRUE
    law21 x_em, Classical.em, 1,0,0, OR21,0,IF12_NOT,0, IF11_TRUE
    # exists_apply_eq_apply.{u₁,u₂} (α : Sort u₂) (β : Sort u₁) (f : α → β) a
    law21 x_apply, exists_apply_eq_apply, 4,2,0, E21_EX_V,A3_21,E21_EQ_U,2,AP21,1,B0_21,AP21,1,0, IF11_TRUE
    law21 x_zero, Nat.zero_le, 1,0,0, E21_LE0,E21_NAT,E21_LE_NAT,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0,0, IF11_TRUE
    law21 x_refl, Nat.le_refl, 1,0,0, E21_LE0,E21_NAT,E21_LE_NAT,0,0, IF11_TRUE
    law21 x_le, Nat.le_succ, 1,0,0, E21_LE0,E21_NAT,E21_LE_NAT,0,E21_SUC,0, IF11_TRUE
    law21 x_lt, Nat.lt_succ_self, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,0,E21_SUC,0, IF11_TRUE
    law21 x_ltadd, Nat.lt_add_one, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,0,E21_ADD,E21_NAT,E21_NAT,E21_NAT,E21_HADD,E21_NAT,E21_ADDN,0,E21_NUM,E21_NAT,IF21_LITERAL1,E21_NUMINST,IF21_LITERAL1, IF11_TRUE
.Ltruth_end21:
.Lfalsity21:
    law21 x_a, and_not_self, 1,0,0, AND21,0,IF12_NOT,0, IF12_FALSE
    law21 x_b, not_and_self, 1,0,0, AND21,IF12_NOT,0,0, IF12_FALSE
    law21 x_ex, exists_false, 1,1,0, IF20_EXISTS,0,IF12_FALSE, IF12_FALSE
    law21 x_nil, List.not_mem_nil, 2,1,0, E21_MEM,1,E21_LIST,1,E21_INST,1,E21_NIL,1,0, IF12_FALSE
    law21 x_lt0, Nat.not_lt_zero, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,0,E21_NUM,E21_NAT,IF21_LITERAL0,E21_NUMINST,IF21_LITERAL0, IF12_FALSE
    law21 x_irr, Nat.lt_irrefl, 1,0,0, E21_LT0,E21_NAT,E21_LT_NAT,0,0, IF12_FALSE
.Lfalsity_end21:

.pushsection .text
# rdi = goal spine followed by proof spine, esi = 1 for eq_true.
# Preserve both spines, including on failure, for the general fallback.
.Lcheck_truth21:
    push rbx
    push rbp
    push r15
    sub rsp, (SPINE+15)&-16
    mov rbx, rdi
    mov ebp, esi
    mov rsi, [rbx+SPINE]
    mov rdi, rsp
    call .Lspine
    test eax, eax
    jz .Ltruth_return21
    mov rdi, [rbx+8]
    mov rsi, [rbx]
    mov rdx, rsp
    lea rcx, [rip+.Ltruth21]
    lea r8, [rip+.Ltruth_end21]
    test ebp, ebp
    jnz .Lrun_truth21
    lea rcx, [rip+.Lfalsity21]
    lea r8, [rip+.Lfalsity_end21]
.Lrun_truth21:
    call .Linit_signature
.Ltruth_return21:
    add rsp, (SPINE+15)&-16
    pop r15
    pop rbp
    pop rbx
    ret
.popsection
