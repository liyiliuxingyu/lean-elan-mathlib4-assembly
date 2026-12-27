# SPDX-License-Identifier: Apache-2.0
# Static position-independent ELF64 program. No interpreter or writable code.
.section .rodata
.balign 16
.Lprogram_template:
    .byte 0x7f,69,76,70,2,1,1,0
    .quad 0
    .short 3,62                       # ET_DYN, EM_X86_64
    .long 1
    .quad .Lux_start-.Lprogram_template
    .quad 64,0
    .long 0
    .short 64,56,2,0,0,0
    .long 1,5                         # PT_LOAD, read and execute
    .quad 0,0,0
.Lux_file_bytes:
    .quad 0,0,4096
    .long 0x6474e551,6                # PT_GNU_STACK, read and write
    .quad 0,0,0,0,0,16
.Lux_start:
    mov r11,[rsp]
    dec r11
    lea r10,[rsp+16]
    sub rsp,176
    ux_arguments 1
    mov rdi,[rsp+48]
    mov rsi,[rsp+56]
    mov rdx,[rsp+64]
    mov rcx,[rsp+72]
    mov r8,[rsp+80]
    mov r9,[rsp+88]
    .byte 0xe8
.Lux_displacement:
    .long 0
    ux_decimal
    mov edi,1
    xor r8d,r8d
    jmp .Lux_send
.Lux_bad:
    lea r9,[rip+.Lux_error]
    mov r10d,OFFSET FLAT:UX_ERROR_SIZE
    mov edi,2
    mov r8d,2
.Lux_send:
    mov rsi,r9
    mov edx,r10d
.Lux_write:
    mov eax,1
    syscall
    cmp rax,-4
    je .Lux_write
    test rax,rax
    jle .Lux_io
    add rsi,rax
    sub rdx,rax
    jnz .Lux_write
    mov edi,r8d
    jmp .Lux_exit
.Lux_io:
    mov edi,1
.Lux_exit:
    mov eax,60
    syscall
    ud2
    ux_diagnostic
    .zero PROGRAM_PREFIX-(.-.Lprogram_template)
.text
.Lprogram_finish:
    lea r14,[rdx+PROGRAM_PREFIX]
    mov [rsi+(.Lux_file_bytes-.Lprogram_template)],r14
    mov [rsi+(.Lux_file_bytes-.Lprogram_template)+8],r14
    add eax,PROGRAM_PREFIX-(.Lux_displacement+4-.Lprogram_template)
    mov [rsi+(.Lux_displacement-.Lprogram_template)],eax
    ret
