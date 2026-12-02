# SPDX-License-Identifier: Apache-2.0
# Identical official-constructor driver for stock and assembly-linked programs.
.intel_syntax noprefix
.equ OWN, 1
.equ ACC, 2
.equ BOOL, 4
.equ NAT, 8
.equ OPTION, 16
.equ OCCURS, 32
.equ COUNT, 12
.section .data.rel.ro
.balign 8
.Lops:
    .quad l_Lean_Level_isNeverZero, BOOL
    .quad l_Lean_Level_isNeverZero___boxed, BOOL + OWN
    .quad l_Lean_Level_occurs, BOOL + OCCURS
    .quad l_Lean_Level_occurs___boxed, BOOL + OCCURS + OWN
    .quad l_Lean_Level_getOffsetAux, NAT + ACC
    .quad l_Lean_Level_getOffsetAux___boxed, NAT + ACC + OWN
    .quad l_Lean_Level_getOffset, NAT
    .quad l_Lean_Level_getOffset___boxed, NAT + OWN
    .quad l_Lean_Level_getLevelOffset, 0
    .quad l_Lean_Level_getLevelOffset___boxed, OWN
    .quad l_Lean_Level_toNat, OPTION
    .quad l_Lean_Level_toNat___boxed, OPTION + OWN
.Lops_end:
.section .rodata
.Lrow: .asciz "%u hb=%lu root=%d needle=%d"
.Lbool: .asciz " bool=%lu"
.Lhead: .asciz " head=%u rc=%d"
.Lnat: .asciz " nat=%s rc=%d"
.Lnone: .asciz " none"
.Lsome: .asciz " some=%lu rc=%d"
.Lnl: .asciz "\n"
.Lboundary: .asciz "9223372036854775808"
.Llarge: .asciz "1208925819614629174718521"
.bss
.balign 8
.Lslots: .skip COUNT*8
.Lname: .skip 8
.Lordinal: .skip 4

.text
.macro own slot, dest
    mov rdi, [rbx + (\slot)*8]
    call .Linc
    mov \dest, rax
.endm
.macro save slot, fn
    call \fn@PLT
    mov [rbx + (\slot)*8], rax
.endm
.globl main
.type main,@function
main:
    push rbx
    push r12
    push r13
    push r14
    push r15
    call lean_initialize_runtime_module@PLT
    mov edi, 1
    mov esi, 1
    call initialize_Lean_Level@PLT
    cmp byte ptr [rax + 7], 0
    jne .Linit_error
    mov rdi, rax
    call .Ldrop
    call lean_io_mark_end_initialization@PLT
    lea rbx, [rip + .Lslots]
    xor r12d, r12d
.Lsample:
    mov edi, 1
    lea rsi, [r12*2 + 1]
    call lean_name_mk_numeral@PLT
    mov [rip + .Lname], rax
    mov qword ptr [rbx], 1
    mov edi, 1
    save 1, lean_level_mk_succ
    mov rdi, [rip + .Lname]
    call .Linc
    mov rdi, rax
    save 2, lean_level_mk_param
    mov rdi, [rip + .Lname]
    call .Linc
    mov rdi, rax
    save 3, lean_level_mk_mvar
    own 1, rax
    mov r14, rax
    own 2, rax
    mov rsi, rax
    mov rdi, r14
    save 4, lean_level_mk_max
    own 4, rax
    mov r14, rax
    own 3, rax
    mov rsi, rax
    mov rdi, r14
    save 5, lean_level_mk_imax
    own 2, rax
    mov r14, rax
    mov r13d, r12d
    and r13d, 15
    inc r13d
.Lparam_succ:
    mov rdi, r14
    call lean_level_mk_succ@PLT
    mov r14, rax
    dec r13d
    jnz .Lparam_succ
    mov [rbx + 6*8], r14
    mov r14d, 1
    mov r13d, r12d
    and r13d, 15
    inc r13d
.Lzero_succ:
    mov rdi, r14
    call lean_level_mk_succ@PLT
    mov r14, rax
    dec r13d
    jnz .Lzero_succ
    mov [rbx + 7*8], r14
    own 1, rdi
    mov esi, 1
    save 8, lean_level_mk_imax
    own 2, rax
    mov r14, rax
    own 1, rax
    mov rsi, rax
    mov rdi, r14
    save 9, lean_level_mk_imax
    own 3, rax
    mov r14, rax
    own 2, rax
    mov rsi, rax
    mov rdi, r14
    save 10, lean_level_mk_max
    own 8, rax
    mov r14, rax
    own 9, rax
    mov rsi, rax
    mov rdi, r14
    save 11, lean_level_mk_max

    test r12d, 1
    jz .Lobserve_all
    xor r13d, r13d
.Lmark:
    mov rdi, [rbx + r13*8]
    test dil, 1
    jnz .Lmarked
    cmp r12d, 31
    je .Lpersistent
    call lean_mark_mt@PLT
    jmp .Lmarked
.Lpersistent:
    call lean_mark_persistent@PLT
.Lmarked:
    inc r13d
    cmp r13d, COUNT
    jb .Lmark
.Lobserve_all:
    mov r13d, COUNT
.Lobject:
    dec r13d
    mov rdi, [rbx + r13*8]
    mov rsi, r12
    call .Lobserve
    test r13d, r13d
    jnz .Lobject
    mov rdi, [rip + .Lname]
    call .Ldrop
    inc r12d
    cmp r12d, 32
    jb .Lsample
    xor eax, eax
    jmp .Lmain_done
.Linit_error:
    mov rdi, rax
    call lean_io_result_show_error@PLT
    mov eax, 1
.Lmain_done:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.size main,.-main

# Keep the root until the last boxed query consumes the observer's reference.
.Lobserve:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, 32
    mov r12, rdi
    mov r14, rsi                       # seed
    mov eax, r14d
    and eax, 3
    mov qword ptr [rsp + 16], 0        # needle is borrowed unless freshly built
    mov r15d, 1
    test eax, eax
    jz .Lneedle_ready
    cmp eax, 3
    jne .Lfresh_needle
    mov r15, r12
    jmp .Lneedle_ready
.Lfresh_needle:
    mov edi, 1
    lea rsi, [r14*2 + 1]
    cmp eax, 2
    jne .Lneedle_name
    add rsi, 200
.Lneedle_name:
    call lean_name_mk_numeral@PLT
    mov rdi, rax
    call lean_level_mk_param@PLT
    mov r15, rax
    mov qword ptr [rsp + 16], 1
.Lneedle_ready:
    lea r13, [rip + .Lops]
.Lop:
    test byte ptr [r13 + 8], OWN
    jz .Lother_args
    lea rax, [rip + .Lops_end - 16]
    cmp r13, rax
    je .Lother_args
    mov rdi, r12
    call .Linc
.Lother_args:
    test byte ptr [r13 + 8], OCCURS
    jz .Laccumulator
    test byte ptr [r13 + 8], OWN
    jz .Lbegin
    mov rdi, r15
    call .Linc
    jmp .Lbegin
.Laccumulator:
    test byte ptr [r13 + 8], ACC
    jz .Lbegin
    mov rdi, r14
    shr rdi, 2
    and edi, 7
    call .Lmake_acc
    mov [rsp + 24], rax
.Lbegin:
    call _ZN4lean18get_num_heartbeatsEv@PLT
    mov rbx, rax
    mov rdi, r12
    mov rsi, [rsp + 24]
    test byte ptr [r13 + 8], OCCURS
    jz .Linvoke
    mov rdi, r15
    mov rsi, r12
.Linvoke:
    call [r13]
    test byte ptr [r13 + 8], BOOL
    jz .Lvalue
    test byte ptr [r13 + 8], OWN
    jnz .Lvalue
    movzx eax, al
.Lvalue:
    mov [rsp], rax
    call _ZN4lean18get_num_heartbeatsEv@PLT
    sub rax, rbx
    mov rdx, rax
    mov ecx, 0x7fffffff
    mov r8d, 0x7fffffff
    lea rax, [rip + .Lops_end - 16]
    cmp r13, rax
    je .Lrow_ready
    mov rdi, r12
    call .Lrc
    mov ecx, eax
    mov rdi, r15
    call .Lrc
    mov r8d, eax
.Lrow_ready:
    mov esi, [rip + .Lordinal]
    inc dword ptr [rip + .Lordinal]
    lea rdi, [rip + .Lrow]
    xor eax, eax
    call printf@PLT
    mov rax, [rsp]
    test byte ptr [r13 + 8], BOOL
    jnz .Lshow_bool
    test byte ptr [r13 + 8], NAT
    jnz .Lshow_nat
    test byte ptr [r13 + 8], OPTION
    jnz .Lshow_option
    lea rcx, [rip + .Lslots]
    xor esi, esi
.Lfind_level:
    cmp esi, COUNT
    jae .Lbad
    cmp rax, [rcx + rsi*8]
    je .Llevel_found
    inc esi
    jmp .Lfind_level
.Llevel_found:
    mov rdi, rax
    call .Lrc
    mov edx, eax
    lea rdi, [rip + .Lhead]
    jmp .Lprint
.Lshow_bool:
    mov rsi, rax
    lea rdi, [rip + .Lbool]
    jmp .Lprint
.Lshow_option:
    cmp rax, 1
    je .Lshow_none
    cmp word ptr [rax + 6], 0x0101
    jne .Lbad
    mov rsi, [rax + 8]
    shr rsi, 1
    mov edx, [rax]
    lea rdi, [rip + .Lsome]
    jmp .Lprint
.Lshow_none:
    lea rdi, [rip + .Lnone]
    jmp .Lprint
.Lshow_nat:
    mov rdi, rax
    call .Linc
    mov rdi, rax
    call l_instToStringNat@PLT
    mov rbx, rax
    lea rsi, [rax + 32]
    mov rdi, [rsp]
    call .Lrc
    mov edx, eax
    lea rdi, [rip + .Lnat]
    xor eax, eax
    call printf@PLT
    mov rdi, rbx
    call .Ldrop
    jmp .Lrelease
.Lprint:
    xor eax, eax
    call printf@PLT
.Lrelease:
    test byte ptr [r13 + 8], BOOL
    jz .Ldrop_result
    test byte ptr [r13 + 8], OWN
    jz .Lline_end
.Ldrop_result:
    mov rdi, [rsp]
    call .Ldrop
.Lline_end:
    lea rdi, [rip + .Lnl]
    xor eax, eax
    call printf@PLT
    add r13, 16
    lea rax, [rip + .Lops_end]
    cmp r13, rax
    jb .Lop
    cmp qword ptr [rsp + 16], 0
    je .Lobserved
    mov rdi, r15
    call .Ldrop
.Lobserved:
    add rsp, 32
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.Lbad:
    ud2

.Lmake_acc:
    cmp edi, 4
    jae .Lwide_acc
    lea rax, [rdi*2 + 1]
    ret
.Lwide_acc:
    cmp edi, 4
    jne .Lheap_acc
    mov rax, -1
    ret
.Lheap_acc:
    cmp edi, 5
    lea rdi, [rip + .Lboundary]
    je lean_cstr_to_nat@PLT
    lea rdi, [rip + .Llarge]
    jmp lean_cstr_to_nat@PLT
.Lrc:
    xor eax, eax
    test dil, 1
    jnz .Lrc_done
    mov eax, [rdi]
.Lrc_done:
    ret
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
    jg .Ldrop_shared
    cmp dword ptr [rdi], 0
    jne lean_dec_ref_cold@PLT
.Ldrop_done:
    ret
.Ldrop_shared:
    dec dword ptr [rdi]
    ret
.section .note.GNU-stack,"",@progbits
