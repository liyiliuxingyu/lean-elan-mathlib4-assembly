# SPDX-License-Identifier: Apache-2.0
# Emit native instructions and the GNU Intel source together.
# Win64 reserves 32 bytes of outgoing shadow space. Both ABIs spill
# exactly one incoming byte across calls. All branches stay local.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lintro: .ascii ".intel_syntax noprefix\n.text\n.globl "
.Lintro_end:
.equ INTRO_SIZE, .-.Lintro
.Ldef: .asciz "\n.def "
.Ltype: .asciz "\n.type "
.Lwin_entry: .asciz "; .scl 2; .type 32; .endef\n.seh_proc "
.Lsys_entry: .asciz ", @function\n"
.Lwin_tail: .asciz ".seh_endproc\n.data\n.Lseen:\n    .byte 0\n"
.Lsys_tail: .asciz ".size "
.Lsys_distance: .asciz ", .-"
.Lsys_footer: .asciz "\n.data\n.Lseen:\n    .byte 0\n.section .note.GNU-stack,\"\",@progbits\n"
.Lp_win:
    sub rsp, 40
    mov [rsp+32], cl
.Lp_win_txt:
    .ascii ":\n    sub rsp, 40\n    .seh_stackalloc 40\n    .seh_endprologue\n"
    .asciz "    mov BYTE PTR [rsp+32], cl\n"
.Lp_sys:
    sub rsp, 8
    mov [rsp], dil
.Lp_sys_txt:
    .asciz ":\n    sub rsp, 8\n    mov BYTE PTR [rsp], dil\n"
.Lguard:
    .byte 0x48,0x8d,5
.Lguard_txt:
    .asciz ".Lguard:\n    lea rax, [rip+.Lseen]\n"
.Ltest_seen:
    cmp byte ptr [rax], 0
    .byte 0x0f,0x85
.Ltest_seen_txt:
    .asciz "    cmp BYTE PTR [rax], 0\n    {disp32} jne .Lok\n"
.Lmark_seen:
    mov byte ptr [rax], 1
.Lmark_seen_txt:
    .asciz "    mov BYTE PTR [rax], 1\n"
.Larg_win:
    movzx ecx, byte ptr [rsp+32]
.Larg_win_txt:
    .asciz "    movzx ecx, BYTE PTR [rsp+32]\n"
.Larg_sys:
    movzx edi, byte ptr [rsp]
.Larg_sys_txt:
    .asciz "    movzx edi, BYTE PTR [rsp]\n"
.Linspect:
    cmp byte ptr [rax+7], 1
    .byte 0x0f,0x84
.Linspect_txt:
    .asciz "    cmp BYTE PTR [rax+7], 1\n    {disp32} je .Lreturn\n"

# The Lean 4.39 decrement tests a signed count. Zero is persistent,
# greater than one is a unique-thread fast path, and the cold helper
# handles the remaining cases, including negative shared counts.
.macro drop_block tag, reg
.Ldrop_\tag:
    cmp dword ptr [rax], 1
    jle 1f
    sub dword ptr [rax], 1
    jmp 2f
1:  cmp dword ptr [rax], 0
    je 2f
    mov \reg, rax
    .byte 0xe8
    .long 0
2:
.Ldrop_\tag\()_txt:
    .ascii "    cmp DWORD PTR [rax], 1\n    jle 1f\n    sub DWORD PTR [rax], 1\n    jmp 2f\n"
    .ascii "1:\n    cmp DWORD PTR [rax], 0\n    je 2f\n    mov \reg, rax\n"
    .asciz "    call lean_dec_ref_cold\n2:\n"
.endm
drop_block win, rcx
drop_block sys, rdi

.Lcall_txt: .asciz "    call "
.Lreenter_txt: .asciz "    {disp32} jmp .Lguard\n"
.Lsuccess_txt: .asciz ".Lok:\n"
.Lsize_win:
    mov ecx, 24
.Lsize_win_txt:
    .asciz "    mov ecx, 24\n"
.Lsize_sys:
    mov edi, 24
.Lsize_sys_txt:
    .asciz "    mov edi, 24\n"
.Lmake_ok:
    mov qword ptr [rax], 16
    add rax, 8
    mov dword ptr [rax], 1
    mov dword ptr [rax+4], 65536
    mov qword ptr [rax+8], 1
.Lmake_ok_txt:
    .ascii "    mov QWORD PTR [rax], 16\n    add rax, 8\n    mov DWORD PTR [rax], 1\n"
    .asciz "    mov DWORD PTR [rax+4], 65536\n    mov QWORD PTR [rax+8], 1\n"
.Lpop_win:
    add rsp, 40
    ret
.Lpop_win_txt:
    .asciz ".Lreturn:\n    add rsp, 40\n    ret\n"
.Lpop_sys:
    add rsp, 8
    ret
.Lpop_sys_txt:
    .asciz ".Lreturn:\n    add rsp, 8\n    ret\n"

.text
.macro say name
    lea rsi, [rip+\name]
    call .Lappend
.endm
.macro emit name
    lea rsi, [rip+\name]
    mov ecx, \name\()_txt-\name
    mov rdi, r12
    rep movsb
    mov r12, rdi
    call .Lappend
.endm
.macro both prefix
    cmp dword ptr [rip+target], 0
    jne 981f
    emit \prefix\()_win
    jmp 982f
981:emit \prefix\()_sys
982:
.endm
# R14 advances through the source; R12 through the instruction bytes.
.Lappend:
    mov al, [rsi]
    inc rsi
    test al, al
    jz 1f
    mov [r14], al
    inc r14
    jmp .Lappend
1:  ret
.Lsay_symbol:
    lea rsi, [rip+symbol]
    jmp .Lappend
.Loff:
    lea rdx, [rip+code]
    mov eax, r12d
    sub eax, edx
    ret
.Lrecord:
    mov ecx, [rip+num_relocs]
    inc dword ptr [rip+num_relocs]
    lea rdx, [rip+rels]
    mov [rdx+rcx*8+4], eax
    lea rax, [rip+code]
    mov edi, r12d
    sub edi, eax
    mov [rdx+rcx*8], edi
    mov dword ptr [r12], 0
    add r12, 4
    ret
.Lcall_external:
    mov byte ptr [r12], 0xe8
    inc r12
    lea rdx, [rip+name_offsets]
    mov r8d, [rdx+rax*4]
    call .Lrecord
    say .Lcall_txt
    lea rsi, [rip+pool]
    add rsi, r8
    call .Lappend
    mov byte ptr [r14], 10
    inc r14
    ret

.Lgenerate:
    call .Lprepare_names
    lea r12, [rip+code]
    lea r14, [rip+assembly]
    lea rsi, [rip+.Lintro]
    mov rdi, r14
    mov ecx, INTRO_SIZE
    rep movsb
    mov r14, rdi
    call .Lsay_symbol
    cmp dword ptr [rip+target], 0
    jne 1f
    say .Ldef
    call .Lsay_symbol
    say .Lwin_entry
    call .Lsay_symbol
    mov byte ptr [r14], 10
    inc r14
    jmp 2f
1:  say .Ltype
    call .Lsay_symbol
    say .Lsys_entry
2:  call .Lsay_symbol
    both .Lp
    call .Loff
    mov [rip+guard_label], eax
    emit .Lguard
    mov eax, 1
    call .Lrecord
    emit .Ltest_seen
    call .Loff
    mov [rip+ok_fix], eax
    add r12, 4
    emit .Lmark_seen
    cmp dword ptr [rip+starter], 0
    je 3f
    mov eax, 5
    call .Lcall_external
3:  xor ebp, ebp
    lea rbx, [rip+deps]
.Lemit_dependency:
    cmp ebp, [rip+num_deps]
    jae .Ldependencies_done
    both .Larg
    mov eax, [rbx+12]
    call .Lcall_external
    emit .Linspect
    call .Loff
    lea rdi, [rip+exits]
    mov [rdi+rbp*4], eax
    add r12, 4
    both .Ldrop
    sub r12, 4
    mov eax, [rip+drop_symbol]
    call .Lrecord
    inc ebp
    add rbx, 16
    jmp .Lemit_dependency

.Ldependencies_done:
    mov eax, [rip+category]
    or eax, [rip+starter]
    jnz 1f
    say .Lreenter_txt
    mov byte ptr [r12], 0xe9
    add r12, 5
    call .Loff
    mov edx, [rip+guard_label]
    sub edx, eax
    mov [r12-4], edx
1:  call .Loff
    mov [rip+ok_label], eax
    mov ecx, [rip+ok_fix]
    sub eax, ecx
    sub eax, 4
    lea rdi, [rip+code]
    mov [rdi+rcx], eax
    say .Lsuccess_txt
    mov eax, 3
    call .Lcall_external
    both .Lsize
    mov eax, 4
    call .Lcall_external
    emit .Lmake_ok
    call .Loff
    mov [rip+exit_label], eax
    both .Lpop
    cmp dword ptr [rip+target], 0
    jne 2f
    say .Lwin_tail
    jmp 3f
2:  say .Lsys_tail
    call .Lsay_symbol
    say .Lsys_distance
    call .Lsay_symbol
    say .Lsys_footer
3:  lea rdi, [rip+code]
    lea rsi, [rip+exits]
    mov edx, [rip+exit_label]
    sub edx, 4
4:  test ebp, ebp
    jz 5f
    dec ebp
    mov ecx, [rsi+rbp*4]
    mov eax, edx
    sub eax, ecx
    mov [rdi+rcx], eax
    jmp 4b
5:  call .Loff
    mov [rip+code_size], eax
    lea rdi, [rip+assembly]
    sub r14, rdi
    mov [rip+text_size], r14d
    ret
