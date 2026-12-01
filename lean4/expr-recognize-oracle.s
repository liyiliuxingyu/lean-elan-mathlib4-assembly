# SPDX-License-Identifier: Apache-2.0
# Link this driver once to Lean v4.19.0 alone and once with expr-recognize.o.
# Constructors, memory management and initialization come from the official DSO.
.intel_syntax noprefix
.equ N_LEVELS, 6
.equ N_EXPRS, 12
.equ NAME_SLOT, N_LEVELS + N_EXPRS
.equ EQUAL_SLOT, NAME_SLOT + 1
.equ DIFFERENT_SLOT, NAME_SLOT + 2
.section .rodata
.Lrow: .asciz "%u %lu %lu %d %d %d\n"            # ordinal, value, heartbeats, refcount
.Lstring: .asciz "Lean \316\273"
.Lname_text: .asciz "识别 λ"
.section .data.rel.ro
.p2align 3
.Lexpr_ops:
    .quad l_Lean_Expr_isConstOf, 0
    .quad l_Lean_Expr_isConstOf___boxed, 1
    .quad l_Lean_Expr_isFVarOf, 0
    .quad l_Lean_Expr_isFVarOf___boxed, 1
    .quad l_Lean_Expr_isAppOf, 0
    .quad l_Lean_Expr_isAppOf___boxed, 1
    .quad l_Lean_Expr_isAppOfArity, 2
    .quad l_Lean_Expr_isAppOfArity___boxed, 3
    .quad l_Lean_Expr_isAppOfArity_x27, 2
    .quad l_Lean_Expr_isAppOfArity_x27___boxed, 3
.Lexpr_end:
.Llarge: .asciz "9223372036854775808"
.Llarger: .asciz "1208925819614629174718521"
.bss
.balign 8
.Lslots:  .skip (DIFFERENT_SLOT+1)*8
.Lordinal: .skip 4
.text

# All inputs used during construction are single-threaded, persistent or scalar.
# Take an additional owned reference for the constructor.
.macro own source, dest
    mov \dest, [rbx + (\source)*8]
    test \dest, 1
    jnz .Lown_done_\@
    cmp dword ptr [\dest], 0
    je .Lown_done_\@
    inc dword ptr [\dest]
.Lown_done_\@:
.endm
.macro save slot, constructor
    call \constructor@PLT
    mov [rbx + (\slot)*8], rax
.endm
.macro bindinfo
    mov ecx, r12d
    and ecx, 3
.endm

.globl main
.type main, @function
main:
    push rbx
    push r12
    push r13
    push r14
    push r15
    call lean_initialize_runtime_module@PLT
    mov edi, 1
    mov esi, 1
    call initialize_Lean_Expr@PLT
    cmp byte ptr [rax + 7], 0
    jne .Lerror
    mov rdi, rax
    call .Ldrop
    call lean_io_mark_end_initialization@PLT
    lea rbx, [rip + .Lslots]
    xor r12d, r12d
.Lsample:
    lea rdi, [r12*2 + 1]
    save NAME_SLOT, .Lmake_name
    lea rdi, [r12*2 + 1]
    save EQUAL_SLOT, .Lmake_name
    lea rdi, [r12*2 + 3]
    save DIFFERENT_SLOT, .Lmake_name
    mov edi, 1
    save 0, lean_level_mk_zero
    own 0, rdi
    save 1, lean_level_mk_succ
    own NAME_SLOT, rdi
    save 2, lean_level_mk_param
    own NAME_SLOT, rdi
    save 3, lean_level_mk_mvar
    own 1, rdi
    own 2, rsi
    save 4, lean_level_mk_max
    own 4, rdi
    own 3, rsi
    save 5, lean_level_mk_imax

    imul edi, r12d, 104729
    and edi, 0xfffff
    cmp r12d, 31
    jne .Lbvar_ready
    mov edi, 0xffffe                        # largest representable loose index
.Lbvar_ready:
    lea rdi, [rdi*2 + 1]
    save 6, lean_expr_mk_bvar
    own NAME_SLOT, rdi
    save 7, lean_expr_mk_fvar
    own NAME_SLOT, rdi
    save 8, lean_expr_mk_mvar
    mov eax, r12d
    xor edx, edx
    mov ecx, N_LEVELS
    div ecx
    cmp edx, 2
    je .Lsort_succ_succ
    cmp edx, 3
    je .Lsort_succ_param
    own rdx, rdi
    jmp .Lsort_selected
.Lsort_succ_succ:
    own 1, rdi
    call lean_level_mk_succ@PLT
    mov rdi, rax
    jmp .Lsort_selected
.Lsort_succ_param:
    own 2, rdi
    call lean_level_mk_succ@PLT
    mov rdi, rax
.Lsort_selected:
    save 9, lean_expr_mk_sort
    own NAME_SLOT, rdi
    mov esi, 1                              # List.nil
    save 10, lean_expr_mk_const
    own 10, rdi
    own 6, rsi
    save 11, lean_expr_mk_app
    mov r13d, r12d
    and r13d, 7
    test r13d, r13d
    jz .Lspine_ready
.Lextend_spine:
    test r12d, 4
    jz .Lplain_extension
    mov edi, 1
    mov rsi, [rbx + 11*8]
    save 11, lean_expr_mk_mdata
.Lplain_extension:
    mov rdi, [rbx + 11*8]
    own 6, rsi
    save 11, lean_expr_mk_app
    dec r13d
    jnz .Lextend_spine
.Lspine_ready:
    own NAME_SLOT, rdi
    own 9, rsi
    own 11, rdx
    bindinfo
    save 12, lean_expr_mk_lambda
    own NAME_SLOT, rdi
    own 12, rsi
    own 8, rdx
    bindinfo
    save 13, lean_expr_mk_forall
    own NAME_SLOT, rdi
    own 9, rsi
    own 8, rdx
    own 13, rcx
    save 14, lean_expr_mk_let
    test r12d, 1
    jnz .Lstring_lit
    lea rdi, [r12*2 + 1]
    save 15, l_Lean_mkRawNatLit
    jmp .Lmetadata
.Lstring_lit:
    lea rdi, [rip + .Lstring]
    call lean_mk_string@PLT
    mov rdi, rax
    save 15, l_Lean_mkStrLit
.Lmetadata:
    mov edi, 1                              # KVMap.empty = List.nil
    own 11, rsi
    save 16, lean_expr_mk_mdata
    own NAME_SLOT, rdi
    lea rsi, [r12*2 + 1]
    own 16, rdx
    save 17, lean_expr_mk_proj

    # Alternate local/atomic refcounts. One sample exercises persistent values.
    test r12d, 1
    jz .Lqueries
    xor r13d, r13d
.Lmark:
    mov rdi, [rbx + r13*8]
    test dil, 1
    jnz .Lmarked
    cmp r12d, 31
    je .Lmark_persistent
    call lean_mark_mt@PLT
    jmp .Lmarked
.Lmark_persistent:
    call lean_mark_persistent@PLT
.Lmarked:
    inc r13d
    cmp r13d, DIFFERENT_SLOT + 1
    jb .Lmark

.Lqueries:
    mov r13d, NAME_SLOT
.Lnext_object:
    dec r13d
    mov rdi, [rbx + r13*8]
    lea rsi, [rip + .Lexpr_ops]
    lea rdx, [rip + .Lexpr_end]
    call .Lobserve
    cmp r13d, N_LEVELS
    ja .Lnext_object
    mov r13d, N_LEVELS
.Ldrop_levels:
    dec r13d
    mov rdi, [rbx + r13*8]
    call .Ldrop
    test r13d, r13d
    jnz .Ldrop_levels
    mov rdi, [rbx + NAME_SLOT*8]
    call .Ldrop
    mov rdi, [rbx + EQUAL_SLOT*8]
    call .Ldrop
    mov rdi, [rbx + DIFFERENT_SLOT*8]
    call .Ldrop
    inc r12d
    cmp r12d, 32
    jb .Lsample
    xor eax, eax
    jmp .Ldone
.Lerror:
    mov rdi, rax
    call lean_io_result_show_error@PLT
    mov eax, 1
.Ldone:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.size main, . - main

# Consume one root only after running all query names and arity choices.
.Lobserve:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, 64
    mov [rsp], rdi
    xor r13d, r13d                    # target name variant
.Lname_case:
    xor r14d, r14d                    # arity variant
.Larity_case:
    lea r15, [rip + .Lexpr_ops]
.Loperation:
    mov r12, [rsp]
    lea rax, [rip + .Lslots]
    mov rdi, [rax + NAME_SLOT*8]
    test r13d, r13d
    jz .Lquery_selected
    mov rdi, [rax + EQUAL_SLOT*8]
    cmp r13d, 1
    je .Lquery_selected
    mov rdi, [rax + DIFFERENT_SLOT*8]
    cmp r13d, 2
    je .Lquery_selected
    mov edi, 1
.Lquery_selected:
    mov [rsp + 24], rdi
    mov qword ptr [rsp + 32], 1        # root survives until the last boxed call
    test byte ptr [r15 + 8], 1
    jz .Lmake_arity
    call .Linc
    lea rax, [rip + .Lexpr_end - 16]
    cmp r15, rax
    jne .Lretain_root
    cmp r13d, 3
    jne .Lretain_root
    cmp r14d, 6
    jne .Lretain_root
    mov qword ptr [rsp + 32], 0
    jmp .Lmake_arity
.Lretain_root:
    mov rdi, r12
    call .Linc
.Lmake_arity:
    mov eax, 1
    test byte ptr [r15 + 8], 2
    jz .Larity_selected
    mov rdi, r14
    call .Lmake_bound
    mov rdi, rax
    call .Linc
.Larity_selected:
    mov [rsp + 8], rax
    call _ZN4lean18get_num_heartbeatsEv@PLT
    mov rbx, rax
    mov rdi, r12
    mov rsi, [rsp + 24]
    mov rdx, [rsp + 8]
    call [r15]
    test byte ptr [r15 + 8], 1
    jnz .Lresult_ready
    movzx eax, al
.Lresult_ready:
    mov [rsp + 16], rax
    call _ZN4lean18get_num_heartbeatsEv@PLT
    sub rax, rbx
    mov rcx, rax
    xor r8d, r8d
    cmp qword ptr [rsp + 32], 0
    je .Lquery_count
    mov r8d, [r12]
.Lquery_count:
    xor r9d, r9d
    mov rax, [rsp + 24]
    test al, 1
    jnz .Lbound_count
    mov r9d, [rax]
.Lbound_count:
    xor edx, edx
    mov rax, [rsp + 8]
    test al, 1
    jnz .Lcounts_ready
    mov edx, [rax]
.Lcounts_ready:
    mov [rsp + 48], rdx
    mov esi, [rip + .Lordinal]
    inc dword ptr [rip + .Lordinal]
    mov rdx, [rsp + 16]
    lea rdi, [rip + .Lrow]
    mov rax, [rsp + 48]
    sub rsp, 16
    mov [rsp], rax
    xor eax, eax
    call printf@PLT
    add rsp, 16
    mov rdi, [rsp + 8]
    call .Ldrop
    add r15, 16
    lea rax, [rip + .Lexpr_end]
    cmp r15, rax
    jb .Loperation
    inc r14d
    cmp r14d, 7
    jb .Larity_case
    inc r13d
    cmp r13d, 4
    jb .Lname_case
    add rsp, 64
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

.Lmake_name:
    push rbx
    mov rsi, rdi
    mov edi, 1
    call lean_name_mk_numeral@PLT
    mov rbx, rax
    lea rdi, [rip + .Lname_text]
    call lean_mk_string@PLT
    mov rdi, rbx
    mov rsi, rax
    call lean_name_mk_string@PLT
    pop rbx
    ret

.Lmake_bound:
    cmp rdi, 4
    jae .Llarge_bound
    lea rax, [rdi*2 + 1]
    ret
.Llarge_bound:
    mov rax, -1
    cmp rdi, 4
    je .Lbound_ready
    lea rax, [rip + .Llarge]
    cmp rdi, 5
    je .Lparse_bound
    lea rax, [rip + .Llarger]
.Lparse_bound:
    mov rdi, rax
    jmp lean_cstr_to_nat@PLT
.Lbound_ready:
    ret

# Return the same pointer after taking a further owned reference.
.Linc:
    mov rax, rdi
    test dil, 1
    jnz .Linc_done
    cmp dword ptr [rdi], 0
    je .Linc_done
    jl .Linc_atomic
    inc dword ptr [rdi]
.Linc_done:
    ret
.Linc_atomic:
    push rdi
    call lean_inc_ref_cold@PLT
    pop rax
    ret

.Ldrop:
    test dil, 1
    jnz .Ldrop_done
    cmp dword ptr [rdi], 1
    jg .Ldec
    cmp dword ptr [rdi], 0
    jne lean_dec_ref_cold@PLT
.Ldrop_done:
    ret
.Ldec:
    dec dword ptr [rdi]
    ret
.section .note.GNU-stack,"",@progbits
