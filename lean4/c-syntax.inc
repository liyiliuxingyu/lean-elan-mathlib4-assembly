# SPDX-License-Identifier: Apache-2.0
# A small grammar for isolated generated functions, not a preprocessor.
# RSI advances inside [item,R13). Each item has a 64 byte zero guard.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lkw_export: .asciz "LEAN_EXPORT"
.Lkw_obj:    .asciz "lean_object"
.Lkw_start:  .asciz "_start"
.Lkw_ret:    .asciz "return"

# ASCII identifiers. For C input, whitespace separates adjacent tokens.
.macro kw name
    lea rdi, [rip+.Lkw_\name]
    call .Lkeyword
    jz .Linvalid
.endm
.macro punct n
    call .Lskip
    cmp byte ptr [rsi], \n
    jne .Linvalid
    inc rsi
.endm
.text
.Lskip:
    movzx eax, byte ptr [rsi]
    cmp al, 32
    je 1f
    sub al, 9
    cmp al, 4
    ja 2f
1:  inc rsi
    jmp .Lskip
2:  ret

# AL in, CF=1 if [0-9A-Za-z_], AL destroyed.
.Lidbyte:
    cmp al, '_'
    je 1f
    mov ah, al
    sub al, '0'
    cmp al, 10
    jb 1f
    mov al, ah
    or al, 32
    sub al, 'a'
    cmp al, 26
    ret
1:  stc
    ret

.Lkeyword:
    call .Lskip
    xor ecx, ecx
1:  mov al, [rdi+rcx]
    test al, al
    jz 2f
    cmp al, [rsi+rcx]
    jne 3f
    inc ecx
    jmp 1b
2:  mov al, [rsi+rcx]
    call .Lidbyte
    jc 3f
    add rsi, rcx
    mov eax, 1
    test eax, eax
    ret
3:  xor eax, eax
    ret

# Store an exact source span, with no truncation of long generated names.
.Lid:
    mov rdx, rsi
1:  mov al, [rsi]
    call .Lidbyte
    jnc 2f
    inc rsi
    jmp 1b
2:  mov rcx, rsi
    sub rcx, rdx
    ret

.Lidentifier:
    call .Lid
    cmp ecx, 3
    jb .Linvalid
    cmp ecx, NAME_MAX
    ja .Linvalid
    cmp word ptr [rdx], 0x5f6c        # l_
    je 1f
    cmp word ptr [rdx], 0x706c        # lp_
    jne .Linvalid
    cmp byte ptr [rdx+2], '_'
    jne .Linvalid
    cmp ecx, 4
    jb .Linvalid
1:  mov rsi, rdx
    ret

.Lcallee:
    call .Lidentifier
    mov [rip+callee_size], ecx
    cmp [rip+symbol_size], ecx
    jne 1f
    lea rdi, [rip+symbol]
    repe cmpsb
    je .Linvalid
    mov rsi, rdx
    mov ecx, [rip+callee_size]
1:  lea rdi, [rip+callee]
    rep movsb
    ret

.Lsymbol:
    call .Lidentifier
    mov [rip+symbol_size], ecx
    mov rsi, rdx
    lea rdi, [rip+symbol]
    rep movsb
    ret

# EAX indexes a name in this definition. New declarations are unique.
.Lvariable:
    call .Lskip
    call .Lid
    cmp ecx, 3
    jb .Linvalid
    cmp ecx, 768
    ja .Linvalid
    cmp word ptr [rdx], 0x5f76
    jne .Linvalid
    lea r8, [rip+names]
    xor eax, eax
1:  cmp eax, [rip+nvars]
    jae 3f
    cmp ecx, [r8+8]
    jne 2f
    push rsi
    push rcx
    mov rsi, rdx
    mov rdi, [r8]
    repe cmpsb
    pop rcx
    pop rsi
    je 3f
2:  add r8, 16
    inc eax
    jmp 1b
3:  ret

.Ldeclare:
    call .Lvariable
    cmp eax, [rip+nvars]
    jne .Linvalid
.ifdef FLOW_ENTRY
    cmp eax, NAME_SLOTS
.else
    cmp eax, ARG_MAXIMUM+32
.endif
    jae .Linvalid
    mov [r8], rdx
    mov [r8+8], ecx
    inc dword ptr [rip+nvars]
    ret

.Lparse_c:
.ifdef FLOW_ENTRY
    call .Lstatic_values
.endif
.ifdef GLOBAL_CELL
    call .Loptional_static
.endif
    kw export
.ifdef MIXED_CALL
    call .Ltype
    cmp eax, 5
    ja .Linvalid
    mov [rip+result_type], eax
.else
    kw obj
    punct 42                           # *
.endif
    call .Lskip
    call .Lsymbol
    punct 40
    call .Lskip
    cmp byte ptr [rsi], 41
    je .Lbody
.Lparam:
.ifdef MIXED_CALL
    call .Ltype
    cmp eax, 5
    ja .Linvalid
    call .Ltyped_name
    inc dword ptr [rip+nargs]
    cmp dword ptr [rip+nargs], 32
.else
    kw obj
    punct 42
    call .Ldeclare
    inc dword ptr [rip+nargs]
    cmp dword ptr [rip+nargs], ARG_MAXIMUM
.endif
    ja .Linvalid
    call .Lskip
    cmp byte ptr [rsi], 44
    jne .Lbody
    inc rsi
    jmp .Lparam
.Lbody:
    punct 41
    punct 123
    kw start
    punct 58
    punct 123
    jmp .Lbody_items
.Lparameter:
    call .Lvariable
    cmp eax, [rip+nargs]
    jae .Linvalid
    ret

# Read a canonical unsigned decimal literal into EAX with overflow checks.
# Whitespace is handled only by the C parser.
.Ldecimal:
    cmp byte ptr [rsi], '0'
    jne 1f
    inc rsi
    xor eax, eax
    ret
1:  xor eax, eax
    movzx ecx, byte ptr [rsi]
    sub ecx, '1'
    cmp ecx, 8
    ja .Linvalid
2:  movzx ecx, byte ptr [rsi]
    sub ecx, '0'
    cmp ecx, 9
    ja 3f
    imul rax, rax, 10
    add rax, rcx
    mov edx, eax
    cmp rdx, rax
    jne .Linvalid
    inc rsi
    jmp 2b
3:  ret
