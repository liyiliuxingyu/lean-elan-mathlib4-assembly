# SPDX-License-Identifier: Apache-2.0
# Additions for GNU ld's PE32+ file, debug and auxiliary symbol conventions.
# Included only when building the Elan driver. The common code has already
# checked the layout hash and the hashes of all input object files.

.section .rdata,"dr"
.Lgnu_section_names:
    .asciz ".debug_info", ".debug_abbrev", ".debug_line", ".debug_str", ".debug_ranges"
.Lgnu_section_end:

# Concatenated NOPs of lengths 1..10. Offset for n is (n-1)*n/2.
.Lgnu_nops:
    .byte 0x90
    .byte 0x66,0x90
    .byte 0x0f,0x1f,0
    .byte 0x0f,0x1f,0x40,0
    .byte 0x0f,0x1f,0x44,0,0
    .byte 0x66,0x0f,0x1f,0x44,0,0
    .byte 0x0f,0x1f,0x80,0,0,0,0
    .byte 0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x2e,0x0f,0x1f,0x84,0,0,0,0,0

.text
# R13 = current output symbol, R14 = current COFF input symbol (when
# applicable), EBP counts the remaining 18-byte slots including this one.
# R12 advances through layout records. This runs after indexing the primary.
.Lgnu_aux:
    movzx edx,byte ptr [r13+17]
    test edx,edx
    jz .Lgnu_aux_done
    sub ebp,edx
    jbe .Llink_error
    lea rdi,[r13+18]
    cmp byte ptr [r13+16],103             # C_FILE
    je .Lgnu_file
    cmp edx,1
    jne .Llink_error
    lea rsi,[r14+18]
    mov ecx,18
    rep movsb
    add r13,18
    mov eax,[r12]
    add r12,4
    cmp eax,-1
    je .Lgnu_aux_done
    mov [r13+12],eax                    # new function end symbol ordinal
.Lgnu_aux_done:
    ret
.Lgnu_file:
    cmp edx,3
    ja .Llink_error
    imul edx,edx,18
    add r13,rdx
    mov eax,[r12]
    mov ecx,[r12+4]
    lea rsi,[r12+8]
    lea r12,[rsi+rcx+1]
    test eax,eax
    jnz 1f
    cmp ecx,edx
    ja .Llink_error
    jmp 2f
1:  mov [rdi+4],eax
    add rax,[rip+lk_strings]
    mov rdi,rax
    inc ecx
2:  rep movsb
    ret

# Unlike the LLVM profile, import descriptors, lookup tables and thunks
# already come from the input .idata$* and .text sections. The only nonzero
# holes are two CRT list sentinels and deterministic multibyte NOP padding.
.Lmetadata:
    mov r15,[rip+lk_plan]
    mov rdi,[rip+lk_strings]
    add rdi,4
    lea rsi,[rip+.Lgnu_section_names]
    mov ecx,.Lgnu_section_end-.Lgnu_section_names
    rep movsb
    mov eax,[r15+48]
    call .Lgnu_sentinel
    mov eax,[r15+60]
    call .Lgnu_sentinel
    mov r12d,[r15+LK_NUM_JUMP]
    mov ebx,[r15+LK_JUMPS]
    cmp ebx,[r15+LK_METADATA]
    jne .Llink_error
    add rbx,r15
.Lgnu_gap:
    test r12d,r12d
    jz .Lgnu_end
    mov eax,[rbx]
    call .Llocate
    cmp ecx,1
    jne .Llink_error
    mov rdi,rdx
    mov r14d,[rbx+4]
    cmp r14d,64
    ja .Llink_error
    add r10d,r14d
    cmp r10d,[r9+8]
    ja .Llink_error
.Lgnu_pad:
    mov ecx,10
    cmp r14d,ecx
    cmovb ecx,r14d
    sub r14d,ecx
    lea eax,[rcx-1]
    imul eax,ecx
    shr eax,1
    lea rsi,[rip+.Lgnu_nops]
    add rsi,rax
    rep movsb
    test r14d,r14d
    jnz .Lgnu_pad
    add rbx,8
    dec r12d
    jmp .Lgnu_gap
.Lgnu_end:
    sub rbx,r15
    mov eax,[r15+8]
    cmp rbx,rax
    jne .Llink_error
    ret
.Lgnu_sentinel:
    call .Llocate
    cmp ecx,3
    jne .Llink_error
    add r10d,8
    cmp r10d,[r9+8]
    ja .Llink_error
    mov qword ptr [rdx],-1
    ret
