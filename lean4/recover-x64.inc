# SPDX-License-Identifier: Apache-2.0
# Rebuild jumps and RIP-relative operands from decoded Intel instructions.
# Caller supplies RC_CODE_SIZE, RC_RELOC_SIZE, rc_check_kind, rc_expression
# and rc_jump_number. R12D = section index, R13 = section header, R14..R15
# = text, RBP = relocation cursor, RDI = output. ELF offsets are checked
# for a zero high word when reading the RELA table.
# No .byte fallback for text, even on a decoding error.
.bss
.balign 8
rc_refs:   .skip 8
rc_tail:   .skip 8
rc_pass:   .skip 4
rc_length: .skip 4
rc_next:   .skip 4
rc_jump:   .skip 4

.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
rc_disp32: .asciz "{disp32} "
rc_rip:    .asciz "[rip + "
rc_nops:   .asciz "\t.nops "

.text
.Lrc_code:
.ifdef RC_LISTING
    cmp dword ptr [rip+object_listing],0
    je .Lrc_no_title
    call .Llist_code
.Lrc_no_title:
.endif
    # Pass 0 marks real instruction boundaries (1) and branch targets (2).
    # Pass 1 only writes labels at the intersection and rejects any target
    # which would have landed in the middle of another instruction.
    mov [rip+rc_refs],rbp
    mov dword ptr [rip+rc_pass],0
    push rdi
    mov rdi,[rip+rc_marks]
    mov ecx,[r13+RC_CODE_SIZE]
    xor eax,eax
    rep stosb
    pop rdi
.Lrc_code_start:
    xor ebx,ebx
    mov rbp,[rip+rc_refs]
.Lrc_insn:
    cmp ebx,[r13+RC_CODE_SIZE]
    jae .Lrc_finish_code
    mov rax,[rip+rc_marks]
    cmp dword ptr [rip+rc_pass],0
    jne 1f
    or byte ptr [rax+rbx],1
    jmp 2f
1:  test byte ptr [rax+rbx],2
    jz 2f
    mov [rip+rc_jump],ebx
    call .Lrc_label
    rcput rc_colon
2:  # .Lrc_code was reached by a tail jump from .Lrc_section.
.ifdef RC_PORTABLE
    push rdi
    lea rdi,[r14+rbx]
    mov rsi,r15
    sub rsi,rdi
    lea rdx,[rip+rc_insn]
    mov ecx,2044
    call lean_asm_decode_x64
    pop rdi
.else
    rc_external_decoder
.endif
    test rax,rax
    jz .Lrc_bad
    cmp rax,15
    ja .Lrc_bad
    mov [rip+rc_length],eax
    add eax,ebx
    cmp eax,[r13+RC_CODE_SIZE]
    ja .Lrc_bad
    mov [rip+rc_next],eax
.ifdef RC_LISTING
    cmp dword ptr [rip+rc_pass],0
    je .Lrc_no_column
    cmp dword ptr [rip+object_listing],0
    je .Lrc_no_column
    call .Llist_instruction
    mov eax,[rip+rc_next]
.Lrc_no_column:
.endif
    cmp rbp,[rip+rc_endrel]
    jae .Lrc_no_reloc
    cmp [rbp],eax
    jae .Lrc_no_reloc
    rc_check_kind
    cmp [rbp],ebx
    jb .Lrc_bad
    sub eax,[rbp]
    cmp eax,4
    jb .Lrc_bad
    cmp dword ptr [rip+rc_pass],0
    je .Lrc_advance_ref

    # Find a [rip +/- displacement] memory operand, or a direct
    # external jump or call. The trailing immediate, if any, stays intact.
    lea rsi,[rip+rc_insn]
1:  cmp byte ptr [rsi],0
    je .Lrc_external_call
    cmp dword ptr [rsi],0x7069725b     # [rip
    je 2f
    inc rsi
    jmp 1b
2:  mov byte ptr [rsi],0
    add rsi,4
3:  cmp byte ptr [rsi],0
    je .Lrc_bad
    cmp byte ptr [rsi],93
    je 4f
    inc rsi
    jmp 3b
4:  mov [rip+rc_tail],rsi
    rcput rc_insn
    rcput rc_rip
    jmp .Lrc_expression
.Lrc_external_call:
    lea rsi,[rip+rc_insn]
    cmp byte ptr [rsi+1],106
    je 1f
    cmp dword ptr [rsi+1],0x6c6c6163   # call
    jne .Lrc_bad
1:  mov qword ptr [rip+rc_tail],0
    rcchar 9
    call .Lrc_mnemonic
.Lrc_expression:
    rc_expression
    mov rsi,[rip+rc_tail]
    test rsi,rsi
    jz 1f
    call .Lrc_text
1:  rcput rc_newline
.Lrc_advance_ref:
    add rbp,RC_RELOC_SIZE
    jmp .Lrc_continue

.Lrc_no_reloc:
    # Only these direct relative encodings occur in the selected x86-64
    # target. An indirect jmp or call is printed as an ordinary operand.
    movzx eax,byte ptr [r14+rbx]
    cmp al,0xeb
    je .Lrc_short
    cmp al,0xe8
    je .Lrc_near5
    cmp al,0xe9
    je .Lrc_near5
    cmp al,0x0f
    je .Lrc_two_bytes
    and al,0xf0
    cmp al,0x70
    jne .Lrc_ordinary
.Lrc_short:
    cmp dword ptr [rip+rc_length],2
    jne .Lrc_bad
    movsx rax,byte ptr [r14+rbx+1]
    jmp .Lrc_target
.Lrc_two_bytes:
    cmp dword ptr [rip+rc_length],2
    jb .Lrc_bad
    mov al,[r14+rbx+1]
    and al,0xf0
    cmp al,0x80
    jne .Lrc_ordinary
    cmp dword ptr [rip+rc_length],6
    jne .Lrc_bad
    movsxd rax,dword ptr [r14+rbx+2]
    jmp .Lrc_target
.Lrc_near5:
    cmp dword ptr [rip+rc_length],5
    jne .Lrc_bad
    movsxd rax,dword ptr [r14+rbx+1]
.Lrc_target:
    mov edx,[rip+rc_next]
    add rax,rdx
    mov edx,[r13+RC_CODE_SIZE]
    cmp rax,rdx
    jae .Lrc_bad
    mov rdx,[rip+rc_marks]
    cmp dword ptr [rip+rc_pass],0
    jne 1f
    or byte ptr [rdx+rax],2
    jmp .Lrc_continue
1:  test byte ptr [rdx+rax],1
    jz .Lrc_bad
    mov [rip+rc_jump],eax
    rcchar 9
    cmp dword ptr [rip+rc_length],5
    jb 2f
    cmp byte ptr [r14+rbx],0xe8
    je 2f
    rcput rc_disp32
2:  call .Lrc_mnemonic
    call .Lrc_label
    jmp .Lrc_endl

.Lrc_ordinary:
    cmp dword ptr [rip+rc_pass],0
    je .Lrc_continue
    lea rsi,[rip+rc_insn]
    cmp dword ptr [rsi],0x706f6e09     # TAB nop
    je .Lrc_nop
    cmp dword ptr [rsi+1],0x61746164   # data16 prefix
    je 1f
    cmp word ptr [rsi+1],0x7363        # cs prefix
    jne .Lrc_verbatim
1:  cmp byte ptr [rsi],0
    je .Lrc_verbatim
    cmp word ptr [rsi],0x6f6e
    jne 2f
    cmp byte ptr [rsi+2],112
    je .Lrc_nop
2:  inc rsi
    jmp 1b
.Lrc_nop:
    rcput rc_nops
    mov eax,[rip+rc_length]
    call .Lrc_number
    jmp .Lrc_endl
.Lrc_verbatim:
    rcput rc_insn
.Lrc_endl:
    rcput rc_newline
.Lrc_continue:
    mov ebx,[rip+rc_next]
    jmp .Lrc_insn
.Lrc_finish_code:
    cmp rbp,[rip+rc_endrel]
    jne .Lrc_bad
    inc dword ptr [rip+rc_pass]
    cmp dword ptr [rip+rc_pass],2
    jb .Lrc_code_start
    ret

.Lrc_label:
    rcput rc_branch
    mov eax,r12d
    call .Lrc_number
    rcchar 95
    mov eax,[rip+rc_jump]
    rc_jump_number
.Lrc_mnemonic:
    lea rsi,[rip+rc_insn+1]
1:  lodsb
    test al,al
    jz .Lrc_bad
    rcchar al
    cmp al,9
    jne 1b
    ret
