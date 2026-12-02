# SPDX-License-Identifier: Apache-2.0
# Link this driver with either the stock exports alone or the assembly exports.
# Construct all 1 + 6 + 36 + 216 + 1296 expression shapes of depth at most four.
.intel_syntax noprefix
.section .rodata
.Lrow: .asciz "%u %lu %lu %d %d %d\n"

.text
.globl main
.type main,@function
main:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, 48
    call lean_initialize_runtime_module@PLT
    mov edi, 1
    mov esi, 1
    call initialize_Lean_Expr@PLT
    cmp byte ptr [rax+7], 0
    jne .Linit_failure
    mov rdi, rax
    call .Ldrop
    call lean_io_mark_end_initialization@PLT

    mov dword ptr [rsp+40], 0           # row number
    xor r12d, r12d                     # shape
.Lshape:
    xor r13d, r13d                     # ownership mode
.Lmode:
    xor r14d, r14d                     # zeta
.Lzeta:
    xor r15d, r15d                     # function, function boxed, target, target boxed
.Loperation:
    mov edi, 5
    call lean_expr_mk_bvar@PLT
    mov rbx, rax                       # separately retained anchor for ignored fields
    mov edi, r12d
    mov rsi, rbx
    call .Lbuild
    mov [rsp+8], rax                   # fresh root
    mov rdi, rax
    cmp r13d, 2
    jb .Lprepare
    cmp r13d, 4
    je .Lpersistent
    call lean_mark_mt@PLT
    jmp .Lprepare
.Lpersistent:
    call lean_mark_persistent@PLT
.Lprepare:
    mov dword ptr [rsp+32], 1          # may read/drop root after call
    test r13d, 1                       # both borrowed and owned calls see a shared root
    jnz .Lretain
    test r15d, 1
    jz .Lbenchmark
    cmp r13d, 4                        # persistent
    je .Lretain
    mov dword ptr [rsp+32], 0          # transfer last owned root
    jmp .Lbenchmark
.Lretain:
    mov rdi, [rsp+8]
    call .Linc
.Lbenchmark:
    call _ZN4lean18get_num_heartbeatsEv@PLT
    mov [rsp+16], rax
    mov rdi, [rsp+8]
    mov esi, r14d
    test r15d, 1
    jz .Largument_order
    lea esi, [rsi*2+1]
.Largument_order:
    test r15d, 2
    jnz .Ltarget
    xchg rdi, rsi                      # Fn takes the flag first
    test r15d, 1
    jnz .Lfn_boxed
    call l_Lean_Expr_isHeadBetaTargetFn@PLT
    jmp .Lraw
.Lfn_boxed:
    call l_Lean_Expr_isHeadBetaTargetFn___boxed@PLT
    jmp .Lobserved
.Ltarget:
    test r15d, 1
    jnz .Ltarget_boxed
    call l_Lean_Expr_isHeadBetaTarget@PLT
.Lraw:
    movzx eax, al
    jmp .Lobserved
.Ltarget_boxed:
    call l_Lean_Expr_isHeadBetaTarget___boxed@PLT
.Lobserved:
    mov [rsp+24], rax
    call _ZN4lean18get_num_heartbeatsEv@PLT
    sub rax, [rsp+16]
    mov [rsp+16], rax
    mov eax, [rbx]
    mov [rsp+36], eax                  # anchor RC before dropping a retained root
    mov r8d, 0x7fffffff                # never inspect an already consumed root
    cmp dword ptr [rsp+32], 0
    je .Lreport
    mov rdi, [rsp+8]
    mov r8d, [rdi]
    mov [rsp+32], r8d
    call .Ldrop
    test r13d, 1                       # borrowed/shared kept both references
    jz .Ldropped
    test r15d, 1
    jnz .Ldropped
    mov rdi, [rsp+8]
    call .Ldrop
.Ldropped:
    mov r8d, [rsp+32]
.Lreport:
    mov eax, [rbx]
    mov [rsp], rax                     # printf's sixth integer conversion
    mov r9d, [rsp+36]
    mov rcx, [rsp+16]
    mov rdx, [rsp+24]
    mov esi, [rsp+40]
    lea rdi, [rip+.Lrow]
    xor eax, eax
    call printf@PLT
    mov rdi, rbx
    call .Ldrop
    inc dword ptr [rsp+40]
    inc r15d
    cmp r15d, 4
    jb .Loperation
    inc r14d
    cmp r14d, 2
    jb .Lzeta
    inc r13d
    cmp r13d, 5
    jb .Lmode
    inc r12d
    cmp r12d, 1555
    jb .Lshape
    xor eax, eax
    jmp .Lreturn
.Linit_failure:
    mov rdi, rax
    call lean_io_result_show_error@PLT
    mov eax, 1
.Lreturn:
    add rsp, 48
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.size main,.-main

# Enumerate words over six wrappers. For n>0 the next digit is (n-1) % 6.
# The composed expression can be the function or the ignored argument of an app.
.Lbuild:
    push r12
    push r13
    push r14
    mov r12d, edi
    mov r13, rsi
    mov edi, 1
    call lean_expr_mk_bvar@PLT
    mov r14, rax
.Lnext:
    test r12d, r12d
    jz .Lbuilt
    lea eax, [r12-1]
    xor edx, edx
    mov ecx, 6
    div ecx
    mov r12d, eax
    cmp edx, 0
    je .Lmdata
    cmp edx, 1
    je .Llet
    cmp edx, 2
    je .Llambda
    cmp edx, 3
    je .Lapp_fun
    cmp edx, 4
    je .Lapp_arg
    add dword ptr [r13], 1
    mov edi, 1                         # anonymous binder name
    mov rsi, r13
    mov rdx, r14
    xor ecx, ecx
    call lean_expr_mk_forall@PLT
    jmp .Lwrapped
.Lmdata:
    mov edi, 1                         # empty metadata map
    mov rsi, r14
    call lean_expr_mk_mdata@PLT
    jmp .Lwrapped
.Llet:
    add dword ptr [r13], 2             # type and value each consume a reference
    mov edi, 1
    mov rsi, r13
    mov rdx, r13
    mov rcx, r14
    call lean_expr_mk_let@PLT
    jmp .Lwrapped
.Llambda:
    add dword ptr [r13], 1
    mov edi, 1
    mov rsi, r13
    mov rdx, r14
    xor ecx, ecx
    call lean_expr_mk_lambda@PLT
    jmp .Lwrapped
.Lapp_fun:
    add dword ptr [r13], 1
    mov rdi, r14
    mov rsi, r13
    jmp .Lapp
.Lapp_arg:
    add dword ptr [r13], 1
    mov rdi, r13
    mov rsi, r14
.Lapp:
    call lean_expr_mk_app@PLT
.Lwrapped:
    mov r14, rax
    jmp .Lnext
.Lbuilt:
    mov rax, r14
    pop r14
    pop r13
    pop r12
    ret

# All references here are heap Exprs. RC=0 denotes a persistent object.
.Linc:
    cmp dword ptr [rdi], 0
    je .Ldone
    jl lean_inc_ref_cold@PLT
    inc dword ptr [rdi]
    ret
.Ldrop:
    cmp dword ptr [rdi], 1
    jg .Ldec
    cmp dword ptr [rdi], 0
    jne lean_dec_ref_cold@PLT
.Ldone:
    ret
.Ldec:
    dec dword ptr [rdi]
    ret
.section .note.GNU-stack,"",@progbits
