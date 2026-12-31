# SPDX-License-Identifier: Apache-2.0
# Linux adapter for the project's PE linker. Keep the original byte paths.
# Widen one byte at a time for the shared ASCII option and digest checks.
# The qword immediately before each widened string holds the original pointer.
.equ PE_ARGS,72
.equ PE_ARG_BYTES,131072
.bss
.balign 16
pe_vector: .skip PE_ARGS*8
pe_buffer: .skip PE_ARG_BYTES*2+PE_ARGS*8
.text
.include "linux/pie-io.inc"
.Lpie_main:
    cld
    cmp edi,PE_ARGS
    ja .Llimit
    mov ebp,edi
    mov r8,rsi
    lea r15,[rip+pe_vector]
    lea rdi,[rip+pe_buffer]
    mov ecx,PE_ARG_BYTES
    xor r9d,r9d
.Lpe_arg:
    cmp r9d,ebp
    jae .Lpe_main
    mov rsi,[r8+r9*8]
    mov [rdi],rsi
    add rdi,8
    mov [r15+r9*8],rdi
.Lpe_char:
    test ecx,ecx
    jz .Llimit
    dec ecx
    movzx eax,byte ptr [rsi]
    inc rsi
    stosw
    test eax,eax
    jnz .Lpe_char
    inc r9d
    jmp .Lpe_arg
.Lpie_usage:
    jmp .Lusage
.Lpie_mem_bad:
    jmp .Llimit
.Lpie_open_bad:
    jmp .Lread_bad
.Lpie_out_bad:
    jmp .Lcreate_bad

# Return the mapped input and size in R12:R13. The page mapping stays
# alive through symbol resolution and patching just as the input buffer does.
.Lpe_load:
    mov rdi,[r15]
    mov rdi,[rdi-8]
    mov esi,MAX_INPUT
    sub esi,[rip+used_input]
    jbe .Llimit
    call .Lpie_load
    cmp rdx,60
    jb .Lcoff_bad
    mov r12,rax
    mov r13,rdx
    add [rip+used_input],edx
    ret
.Lpe_write:
    mov rdi,[rip+target]
    mov rdi,[rdi-8]
    lea rsi,[rip+output]
    mov edx,[rip+file_bytes]
    jmp .Lpie_write
