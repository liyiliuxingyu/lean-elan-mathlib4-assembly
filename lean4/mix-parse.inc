# SPDX-License-Identifier: Apache-2.0
# One call per definition. Types 0..5 are object, u8, u16, u32, u64
# and usize. Scalar parameters follow the integer register convention.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lkw_u8:     .asciz "uint8_t"
.Lkw_u16:    .asciz "uint16_t"
.Lkw_u32:    .asciz "uint32_t"
.Lkw_u64:    .asciz "uint64_t"
.Lkw_usize:  .asciz "size_t"
.Lkw_small:  .asciz "lean_unbox"
.Lkw_wide:   .asciz "lean_unbox_uint32"
.Lkw_long:   .asciz "lean_unbox_uint64"
.Lkw_word:   .asciz "lean_unbox_usize"
.Lkw_box:    .asciz "lean_box"
.Lkw_box32:  .asciz "lean_box_uint32"
.Lkw_dec:    .asciz "lean_dec"
.Lkw_ref:    .asciz "lean_dec_ref"
.text
.macro try name, n
    lea rdi, [rip+.Lkw_\name]
    call .Lkeyword
    jz 990f
    mov eax, \n
    ret
990:
.endm
.Ltype:
    lea rdi, [rip+.Lkw_obj]
    call .Lkeyword
    jz 1f
    punct 42
    xor eax, eax
    ret
1:  try u8, 1
    try u16, 2
    try u32, 3
    try u64, 4
    try usize, 5
    mov eax, -1
    ret
.Ltyped_name:
    mov ebp, eax
    or [rip+typed], eax
    call .Ldeclare
    lea rdx, [rip+types]
    mov [rdx+rax], bpl
    ret
.Lunbox_name:
    try small, 1
    try wide, 3
    try long, 4
    try word, 5
    xor eax, eax
    ret
.Ldrop_name:
    try dec, 5
    try ref, 6
    xor eax, eax
    ret
.Llhs:
    call .Lvariable
    cmp eax, [rip+nargs]
    jb .Linvalid
    cmp eax, [rip+nvars]
    jae .Linvalid
    lea rdx, [rip+bindings]
    cmp byte ptr [rdx+rax], 0
    jne .Linvalid
    mov ebp, eax
    punct 61
    ret
.Loperand:
    punct 40
    call .Lparameter
    lea rdx, [rip+types]
    cmp byte ptr [rdx+rax], 0
    jne .Linvalid
    mov ebp, eax
    punct 41
    punct 59
    mov eax, ebp
    ret

# Operation = 32 * kind + incoming index. 1..4 produce the next
# consecutive scratch slot, 5 and 6 release one still-live argument.
# Both the C parser and the instruction reader use the same guards.
.Lpush_pre:
    mov edx, eax
    and edx, 31
    bt [rip+dropmap], edx
    jc .Linvalid
    mov ecx, [rip+npre]
    cmp ecx, 64
    jae .Linvalid
    cmp eax, 32
    jb .Linvalid
    cmp eax, 160
    jae 1f
    bts [rip+conversions], edx
    jc .Linvalid
    inc dword ptr [rip+nconverted]
    jmp 2f
1:  cmp eax, 224
    jae .Linvalid
    bts [rip+dropmap], edx
    bts [rip+pre_dropmap], edx
    inc dword ptr [rip+ncold]
    inc dword ptr [rip+ndrops]
2:  lea rdx, [rip+previous]
    mov [rdx+rcx], al
    inc dword ptr [rip+npre]
    ret
.Ladd_arg:
    cmp eax, 32
    jae 1f
    bt [rip+pre_dropmap], eax
    jc .Linvalid
    jmp 2f
1:  mov edx, eax
    sub edx, 32
    cmp edx, [rip+nconverted]
    jae .Linvalid
2:  mov ecx, [rip+nout]
    cmp ecx, 32
    jae .Linvalid
    lea rdx, [rip+slots]
    mov [rdx+rcx], al
    inc dword ptr [rip+nout]
    ret
.Ladd_drop:
    cmp eax, 64
    jae .Linvalid
    mov edx, eax
    and edx, 31
    bts [rip+dropmap], edx
    jc .Linvalid
    mov ecx, [rip+npost]
    lea rdx, [rip+drops]
    mov [rdx+rcx], al
    inc dword ptr [rip+npost]
    inc dword ptr [rip+ndrops]
    ret
.Lbody_items:
    call .Ltype
    cmp eax, -1
    je .Lpre_stmt
    call .Ltyped_name
    mov eax, [rip+nvars]
    sub eax, [rip+nargs]
    cmp eax, 34
    ja .Linvalid
    punct 59
    jmp .Lbody_items
.Lpre_stmt:
    call .Ldrop_name
    test eax, eax
    jz .Lassign
    shl eax, 5
    mov ebx, eax
    call .Loperand
    or eax, ebx
    call .Lpush_pre
    jmp .Lpre_stmt
.Lassign:
    call .Llhs
    call .Lunbox_name
    test eax, eax
    jz .Lcall_stmt
    lea rdx, [rip+types]
    movzx ebx, byte ptr [rdx+rbp]
    cmp eax, ebx
    je 1f
    cmp eax, 1
    jne .Linvalid
    cmp ebx, 2
    jne .Linvalid
1:  cmp ebx, 5
    jne 2f
    mov ebx, 4
2:  shl ebx, 5
    mov eax, [rip+nconverted]
    add eax, 33
    lea rdx, [rip+bindings]
    mov [rdx+rbp], al
    call .Loperand
    or eax, ebx
    call .Lpush_pre
    jmp .Lpre_stmt
.Lcall_stmt:
    mov [rip+value_index], ebp
    lea rdx, [rip+bindings]
    mov byte ptr [rdx+rbp], 255
    call .Lcallee
    punct 40
    call .Lskip
    cmp byte ptr [rsi], 41
    je .Lclose_call
.Larg_stmt:
    call .Lvariable
    cmp eax, [rip+nvars]
    jae .Linvalid
    cmp eax, [rip+nargs]
    jb 1f
    lea rdx, [rip+bindings]
    movzx eax, byte ptr [rdx+rax]
    dec eax
    cmp eax, 64
    jae .Linvalid
1:  call .Ladd_arg
    call .Lskip
    cmp byte ptr [rsi], 44
    jne .Lclose_call
    inc rsi
    jmp .Larg_stmt
.Lclose_call:
    punct 41
    punct 59
.Lpost_stmt:
    call .Ldrop_name
    test eax, eax
    jz .Lreturn_stmt
    sub eax, 5
    shl eax, 5
    mov ebx, eax
    call .Loperand
    or eax, ebx
    call .Ladd_drop
    jmp .Lpost_stmt
.Lreturn_stmt:
    lea rdi, [rip+.Lkw_ret]
    call .Lkeyword
    jnz .Lreturn_value
    call .Llhs
    lea rdx, [rip+types]
    cmp byte ptr [rdx+rbp], 0
    jne .Linvalid
    mov ecx, [rip+value_index]
    movzx ebx, byte ptr [rdx+rcx]
    cmp ebx, 3
    je 1f
    cmp ebx, 1
    jb .Linvalid
    cmp ebx, 2
    ja .Linvalid
    kw box
    jmp 2f
1:  kw box32
2:  mov [rip+value_box], ebx
    punct 40
    call .Lvariable
    cmp eax, [rip+value_index]
    jne .Linvalid
    mov [rip+value_index], ebp
    punct 41
    punct 59
    kw ret
.Lreturn_value:
    call .Lvariable
    cmp eax, [rip+value_index]
    jne .Linvalid
    lea rdx, [rip+types]
    movzx eax, byte ptr [rdx+rax]
    cmp eax, [rip+result_type]
    jne .Linvalid
    mov eax, [rip+nconverted]
    add eax, [rip+nargs]
    add eax, 1
    cmp dword ptr [rip+value_box], 1
    sbb eax, -1
    cmp eax, [rip+nvars]
    jne .Linvalid
    cmp dword ptr [rip+typed], 0
    je .Linvalid
    punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
    ret
