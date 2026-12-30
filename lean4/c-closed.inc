# SPDX-License-Identifier: Apache-2.0
# Lower two reviewed closed environments of the Lean 4.39 C backend.
# One is a comparison closure whose two order decisions reuse the
# regular scalar compiler. The other captures a five-byte ASCII slice.
# Check the entire normalized source outside explicitly typed slots.
.equ CL_SIGN, 49320
.equ CL_TEXT, 553212
.section .rodata
.Lcl_order: .asciz "lp_mathlib_SignType_instLinearOrder___lam__2"
.Lcl_char: .asciz "lp_proofwidgets_ProofWidgets_Jsx_jsxText___lam__2"
.Lcl_le: .ascii "lp_mathlib_SignType_instDecidableLE"
.equ CL_LE_N, .-.Lcl_le
.byte 0
.Lcl_sign_offsets: .long 30340,30405,30475,30566,30631
.Lcl_text_offsets: .long 70264,70265,70266,70267,70268,72028,72069
.Lcl_sign_hash:
.byte 0x39,0x16,0xa6,0x09,0x52,0x9d,0xe0,0x7e
.byte 0x80,0x9d,0xf1,0x47,0xff,0x6e,0x0f,0x2c
.byte 0x8a,0x76,0x41,0xa6,0x47,0x3a,0xce,0x7c
.byte 0x2e,0x35,0x35,0xc1,0xed,0x52,0x39,0x60
.Lcl_text_hash:
.byte 0x2d,0x5a,0x36,0x9f,0xe2,0x77,0x96,0x6d
.byte 0x68,0x3d,0xf0,0x8d,0x72,0xb4,0x82,0x23
.byte 0x7c,0x44,0x20,0x85,0xd2,0x98,0x55,0xac
.byte 0x0c,0xa6,0x7b,0xdb,0x4d,0x22,0x00,0xc1
.section .bss
.Lcl_buf: .zero CL_TEXT
.Lcl_digest: .zero 32
.Lcl_values: .zero 8
.text
.Lcl_start:
    lea rsi, [rip+.Lcl_order]
    mov rdi, [rip+.Lcu_name]
    call .Lcu_arg_eq
    mov ebx, CL_SIGN
    je .Lcl_read
    lea rsi, [rip+.Lcl_char]
    mov rdi, [rip+.Lcu_name]
    call .Lcu_arg_eq
    jne fail_scope
    mov ebx, CL_TEXT
.Lcl_read:
    lea rsi, [rip+source]
    mov r13, [rip+source_end]
    mov rax, r13
    sub rax, rsi
    cmp rax, rbx
    jb fail_syntax
    cmp rax, MAX_SOURCE
    ja fail_limit
.ifndef WIN64
    cmp word ptr [rsi], 0xbbef
    jne 1f
    cmp byte ptr [rsi+2], 0xbf
    jne 1f
    add rsi, 3
1:
.endif
    lea rdi, [rip+.Lcl_buf]
    lea r10, [rdi+rbx]
.Lcl_copy:
    cmp rdi, r10
    jae fail_syntax
    lodsb
    test al, al
    jz fail_syntax
    cmp al, 13
    jne 1f
    cmp rsi, r13
    jae fail_syntax
    lodsb
    cmp al, 10
    jne fail_syntax
1:  stosb
    cmp rsi, r13
    jb .Lcl_copy
    cmp rdi, r10
    jne fail_syntax
    lea r8, [rip+.Lcl_buf]
    lea r9, [rip+.Lcl_values]
    lea r10, [rip+.Lcl_sign_offsets]
    mov ecx, 5
    lea r14, [rip+.Lcl_sign_hash]
    cmp ebx, CL_SIGN
    je 1f
    lea r10, [rip+.Lcl_text_offsets]
    mov ecx, 7
    lea r14, [rip+.Lcl_text_hash]
1:  xor edx, edx
2:  mov edi, [r10+rdx*4]
    mov al, [r8+rdi]
    mov byte ptr [r8+rdi], 0
    mov [r9+rdx], al
    inc edx
    cmp edx, ecx
    jb 2b
    mov rdi, r8
    mov esi, ebx
    lea rdx, [rip+.Lcl_digest]
    call mathlib_sha256
    mov rsi, r14
    lea rdi, [rip+.Lcl_digest]
    mov ecx, 32
    repe cmpsb
    jne fail_syntax
    lea r14, [rip+.Lcl_values]
    cmp ebx, CL_SIGN
    jne .Lcl_slice

# Require a Boolean literal in every leaf of the captured <= function.
# Parse and lower that function from its actual C, independently of
# the fingerprint above. It must occupy the first and only callee slot.
    xor ecx, ecx
1:  mov al, [r14+rcx]
    sub al, 48
    cmp al, 1
    ja fail_syntax
    inc ecx
    cmp ecx, 5
    jb 1b
    lea rsi, [rip+.Lcl_le]
    mov edx, CL_LE_N
    call .Lsc_visit
    cmp qword ptr [rip+definition_count], 1
    jne fail_syntax
    lea rax, [rip+.Lsc_records]
    cmp qword ptr [rax+32], 0
    jne fail_syntax
    cmp dword ptr [rax+40], 8
    jne fail_syntax
    cmp dword ptr [rax+44], 2
    jne fail_syntax
    cmp word ptr [rax+48], 0x0808
    jne fail_syntax
    mov edx, 1
    call emit_symbol
    lea rsi, [rip+entry]
    call emit_text
    lea rsi, [rip+save0]
    call emit_text
    lea rsi, [rip+save1]
    call emit_text

# lt := le a b && !le b a. eq := le a b && le b a.
# If le a b then compare is the bit le b a. Otherwise it is 2.
    lea rsi, [rip+arg0]
    call emit_text
    lea rsi, [rip+arg1]
    call emit_text
    call .Lcl_apply
    xor edx, edx
    call .Lsc_constant
    xor edx, edx
    call .Lsc_begin
    mov edx, 2
    call .Lsc_constant
    call .Lsc_else_branch
    lea rsi, [rip+arg1]
    call emit_text
    lea rsi, [rip+arg0]
    call emit_text
    call .Lcl_apply
    call .Lsc_end
    lea rsi, [rip+epilogue]
    call emit_text
    mov qword ptr [rip+definition_count], 2
    ret
.Lcl_apply:
    lea rsi, [rip+pop1]
    call emit_text
    lea rsi, [rip+pop0]
    call emit_text
    lea rsi, [rip+call_prep]
    call emit_text
    xor edx, edx
    call emit_symbol
    lea rsi, [rip+call_end]
    jmp emit_text

# Only ordinary literal bytes are admitted. No C escapes, trigraphs,
# embedded controls, or continuation bytes. Thus byte and character
# indices coincide. The start may equal the end, including 5.
.Lcl_slice:
    xor ecx, ecx
1:  mov al, [r14+rcx]
    cmp al, 32
    jb fail_syntax
    cmp al, 126
    ja fail_syntax
    cmp al, 34
    je fail_syntax
    cmp al, 63
    je fail_syntax
    cmp al, 92
    je fail_syntax
    inc ecx
    cmp ecx, 5
    jb 1b
    movzx r15d, byte ptr [r14+5]
    sub r15d, 48
    movzx r13d, byte ptr [r14+6]
    sub r13d, 48
    cmp r13d, 5
    ja fail_syntax
    cmp r15d, r13d
    ja fail_syntax
    mov qword ptr [rip+parameter_count], 1
    xor edx, edx
    call emit_symbol
    lea rsi, [rip+entry]
    call emit_text
    lea rsi, [rip+save0]
    call emit_text
    call .Lcl_test
    lea rsi, [rip+epilogue]
    call emit_text
    mov qword ptr [rip+definition_count], 1
    ret

# Emit at most five short-circuit tests. The empty suffix accepts.
.Lcl_test:
    cmp r15d, r13d
    jb 1f
    mov edx, 1
    jmp .Lsc_constant
1:  push rbx
    lea rsi, [rip+arg0]
    call emit_text
    mov eax, 32
    call .Lsc_truncate
    movzx edx, byte ptr [r14+r15]
    call .Lsc_constant
    xor edx, edx
    call .Lsc_begin
    xor edx, edx
    call .Lsc_constant
    call .Lsc_else_branch
    inc r15d
    call .Lcl_test
    call .Lsc_end
    pop rbx
    ret
