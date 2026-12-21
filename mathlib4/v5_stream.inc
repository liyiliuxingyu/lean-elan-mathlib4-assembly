# SPDX-License-Identifier: Apache-2.0
# Buffered stdout for per-declaration output. Labels are NUL-terminated,
# generated names use an explicit length. Errors on stderr are not buffered.
.equ VP_CAP,65536
.bss
.balign 8
.Lvp_used: .quad 0
.Lvp_out: .skip VP_CAP

.section .rodata
.Lvp_tsv: .asciz "module"
.Lvp_stop: .asciz "\n"
.Lvp_field: .asciz "\t"
.text
.macro vp_emit lab
    lea rsi,[rip+\lab]
    call .Lvp_text
.endm
.Lvp_text:
    xor edx,edx
1:  cmp byte ptr [rsi+rdx],0
    je .Lvp_append
    inc rdx
    jmp 1b

.Lvp_uint:
    call .Lvp_decimal
.Lvp_append:
    test rdx,rdx
    jz .Lvp_put_done
    mov rcx,VP_CAP
    sub rcx,[rip+.Lvp_used]
    jnz 1f
    push rsi
    push rdx
    call .Lvp_flush
    pop rdx
    pop rsi
    jmp .Lvp_append
1:  cmp rcx,rdx
    cmova rcx,rdx
    lea rdi,[rip+.Lvp_out]
    add rdi,[rip+.Lvp_used]
    add [rip+.Lvp_used],rcx
    sub rdx,rcx
    rep movsb
    jmp .Lvp_append
.Lvp_put_done:
    ret

.Lvp_flush:
    mov rdx,[rip+.Lvp_used]
    test rdx,rdx
    jz .Lvp_put_done
    lea rsi,[rip+.Lvp_out]
1:  mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle .Lvp_write_error
    add rsi,rax
    sub rdx,rax
    jnz 1b
    mov qword ptr [rip+.Lvp_used],0
    ret
