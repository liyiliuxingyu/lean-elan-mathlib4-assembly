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
.Lkw_get:    .asciz "lean_ctor_get"
.Lkw_box:    .asciz "lean_box"
.Lkw_inc:    .asciz "lean_inc"
.Lkw_ref:    .asciz "lean_inc_ref"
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

.Lsymbol:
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
1:  mov [rip+symbol_size], ecx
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
    cmp eax, ARG_MAXIMUM+FIELD_MAXIMUM
    jae .Linvalid
    mov [r8], rdx
    mov [r8+8], ecx
    inc dword ptr [rip+nvars]
    ret

# Canonical decimal uint32. Leading zeroes would change C radix.
.Ldecimal:
    xor edx, edx
    cmp byte ptr [rsi], '0'
    jne 1f
    inc rsi
    xor eax, eax
    ret
1:  movzx eax, byte ptr [rsi]
    sub eax, '0'
    cmp eax, 9
    ja .Linvalid
2:  imul rdx, rdx, 10
    add rdx, rax
    mov eax, 0xffffffff
    cmp rdx, rax
    ja .Linvalid
    inc rsi
    movzx eax, byte ptr [rsi]
    sub eax, '0'
    cmp eax, 9
    jbe 2b
    mov eax, edx
    ret

# The first use chooses one formal parameter. Every later use must be
# the last bound result. No discarded operations or uninitialized slots.
.Luse_value:
    call .Lvariable
    cmp eax, [rip+nvars]
    jae .Linvalid
    mov ecx, [rip+chain]
    cmp dword ptr [rip+immediate], 0
    je 1f
    inc ecx
1:  test ecx, ecx
    jnz 3f
    cmp eax, [rip+nargs]
    jae .Linvalid
    cmp dword ptr [rip+source_arg], -1
    jne 2f
    mov [rip+source_arg], eax
2:  cmp eax, [rip+source_arg]
    jne .Linvalid
    ret
3:  add ecx, [rip+nargs]
    dec ecx
    cmp ecx, eax
    jne .Linvalid
    ret

.Lparse_c:
    kw export
    kw obj
    punct 42                           # *
    call .Lskip
    call .Lsymbol
    punct 40
    call .Lskip
    cmp byte ptr [rsi], 41
    je .Lbody
.Lparam:
    kw obj
    punct 42
    call .Ldeclare
    inc dword ptr [rip+nargs]
    cmp dword ptr [rip+nargs], ARG_MAXIMUM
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
.Llocals:
    lea rdi, [rip+.Lkw_obj]
    call .Lkeyword
    jz .Lassign
    punct 42
    call .Ldeclare
    sub eax, [rip+nargs]
    cmp eax, FIELD_MAXIMUM
    jae .Linvalid
    punct 59
    jmp .Llocals
.Lassign:
    mov ebx, [rip+nargs]
    add ebx, [rip+chain]
    cmp ebx, [rip+nvars]
    je .Lretain
    call .Lvariable
    cmp eax, ebx
    jne .Linvalid
    punct 61
    lea rdi, [rip+.Lkw_box]
    call .Lkeyword
    jz .Lprojection
    cmp dword ptr [rip+chain], 0
    jne .Linvalid
    inc ebx
    cmp ebx, [rip+nvars]
    jne .Linvalid
    punct 40
    call .Lskip
    call .Ldecimal
    test eax, eax
    js .Linvalid
    lea eax, [rax+rax+1]
    mov [rip+immediate], eax
    punct 41
    punct 59
    jmp .Lreturn_c
.Lprojection:
    kw get
    punct 40
    call .Luse_value
    punct 44
    call .Lskip
    call .Ldecimal
    cmp eax, 254
    ja .Linvalid
    lea rdx, [rip+fields]
    mov ecx, [rip+chain]
    mov [rdx+rcx*4], eax
    inc dword ptr [rip+chain]
    punct 41
    punct 59
    jmp .Lassign
.Lretain:
    lea rdi, [rip+.Lkw_inc]
    call .Lkeyword
    mov ebx, 1
    jnz 1f
    lea rdi, [rip+.Lkw_ref]
    call .Lkeyword
    mov ebx, 2
    jnz 1f
    cmp dword ptr [rip+chain], 0
    jne .Linvalid
    jmp .Lreturn_c
1:  mov [rip+incref], ebx
    punct 40
    call .Luse_value
    punct 41
    punct 59
.Lreturn_c:
    kw ret
    call .Luse_value
    punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
    ret
