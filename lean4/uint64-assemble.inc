# SPDX-License-Identifier: Apache-2.0
# Assemble the compiler's canonical GNU text without invoking GNU as.
# The fragment pass only constructs a candidate. The existing object reader
# must decode it back to the complete input before any file can be created.
.section .bss
.balign 8
.Lasm_path: .quad 0
.Lasm_length: .quad 0

.section .rodata
.Lasm_error: .ascii "lean: expected canonical native UInt64 assembly\n"
.equ ASM_ERRLEN,.-.Lasm_error
.Lasm_read_error: .ascii "lean: cannot read native UInt64 assembly\n"
.equ ASM_IOLEN,.-.Lasm_read_error

# Text and native encoder addresses are drawn from the same set of fragments
# used by the direct compiler. Offsets are relative to a read-only table.
.macro u64_pattern name
    .long \name-.Lasm_table
.endm
.balign 4
.Lasm_table:
    u64_fragments u64_pattern
.Lasm_table_end:

.text
.globl assemble_native
.type assemble_native,@function
assemble_native:
    mov [rip+.Lasm_path],rsi
    jmp disassemble_native

# R12 = input size. Strip at most one UTF-8 BOM, then fold CRLF in place.
# A bare CR, a zero byte, unknown whitespace or a trailing directive fails.
.Lasm_parse:
    lea rsi,[rip+generated]
    lea r13,[rsi+r12]
    mov rdi,rsi
    cmp r12,OUTPUT_LIMIT
    ja .Lasm_bad
    cmp r12,3
    jb .Lasm_bad
    cmp word ptr [rsi],0xbbef
    jne .Lasm_normalize
    cmp byte ptr [rsi+2],0xbf
    jne .Lasm_bad
    add rsi,3
.Lasm_normalize:
    cmp rsi,r13
    je .Lasm_ready
    lodsb
    cmp al,13
    jne .Lasm_store
    cmp rsi,r13
    je .Lasm_bad
    lodsb
    cmp al,10
    jne .Lasm_bad
.Lasm_store:
    stosb
    jmp .Lasm_normalize
.Lasm_ready:
    lea r12,[rip+generated]
    mov r13,rdi
    sub rdi,r12
    mov [rip+.Lasm_length],rdi
    lea r15,[rip+.Lasm_table]
.Lasm_next:
    cmp r12,r13
    je .Lasm_finish
    mov r14,r15
.Lasm_try:
    lea rax,[rip+.Lasm_table_end]
    cmp r14,rax
    jae .Lasm_bad
    movsxd rsi,dword ptr [r14]
    add rsi,r15
    add r14,4
    xor ecx,ecx
.Lasm_match:
    mov al,[rsi+rcx]
    test al,al
    jz .Lasm_matched
    lea rdx,[r12+rcx]
    cmp rdx,r13
    jae .Lasm_try
    cmp al,[rdx]
    jne .Lasm_try
    inc ecx
    jmp .Lasm_match
.Lasm_matched:
    add r12,rcx
    call .Lobj_text
    cmp dword ptr [rip+.Lobj_kind],0
    je .Lasm_next
    # Literal, stack displacement, symbol and branch IDs all have 16 digits.
    lea rax,[r12+16]
    cmp rax,r13
    ja .Lasm_bad
    mov ecx,16
    xor edx,edx
.Lasm_digit:
    movzx eax,byte ptr [r12]
    inc r12
    sub eax,48
    cmp eax,9
    jbe .Lasm_nibble
    sub eax,49
    cmp eax,5
    ja .Lasm_bad
    add eax,10
.Lasm_nibble:
    shl rdx,4
    or rdx,rax
    dec ecx
    jnz .Lasm_digit
    call .Lobj_number
    jmp .Lasm_next

.Lasm_finish:
    cmp dword ptr [rip+.Lobj_call],0
    jne .Lasm_bad
    cmp dword ptr [rip+.Lobj_jump],0
    jne .Lasm_bad
    cmp dword ptr [rip+.Lobj_open],0
    jne .Lasm_bad
    mov eax,[rip+.Lobj_wrapper]
    cmp eax,[rip+.Lobj_size]
    jae .Lasm_bad
    # native_object_path still equals zero. Text emission now compares the
    # recovered fragments with the normalized input instead of overwriting it.
    jmp .Lrv_decode
.Lasm_compare:
    cmp rax,[rip+.Lasm_length]
    ja .Lasm_bad
    repe cmpsb
    jne .Lasm_bad
    ret
.Lasm_publish:
    mov rax,[rip+output_used]
    cmp rax,[rip+.Lasm_length]
    jne .Lasm_bad
    mov rax,[rip+.Lasm_path]
    mov [rip+native_object_path],rax
    call .Lobj_publish
    xor edi,edi
    jmp .Lrv_exit
.Lasm_bad:
    lea rsi,[rip+.Lasm_error]
    mov edx,ASM_ERRLEN
    mov ebx,1
    jmp .Lrv_report
.Lasm_io:
    lea rsi,[rip+.Lasm_read_error]
    mov edx,ASM_IOLEN
    mov ebx,2
    jmp .Lrv_report
.size assemble_native,.-assemble_native
