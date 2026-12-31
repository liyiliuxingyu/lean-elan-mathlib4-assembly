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
.Lkw_dec:    .asciz "lean_dec"
.Lkw_ref:    .asciz "lean_dec_ref"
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
    cmp eax, ARG_MAXIMUM+1
    jae .Linvalid
    mov [r8], rdx
    mov [r8+8], ecx
    inc dword ptr [rip+nvars]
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
    kw obj
    punct 42
    call .Ldeclare
    punct 59
    call .Lresult_var
    punct 61
    call .Lskip
    call .Lcallee
    punct 40
    call .Lskip
    cmp byte ptr [rsi], 41
    je .Lclose_call
.Lslot:
    call .Lparameter
    call .Ladd_arg
    call .Lskip
    cmp byte ptr [rsi], 44
    jne .Lclose_call
    inc rsi
    jmp .Lslot
.Lclose_call:
    punct 41
    punct 59
.Lafter:
    lea rdi, [rip+.Lkw_dec]
    call .Lkeyword
    mov ebx, 0
    jnz 1f
    lea rdi, [rip+.Lkw_ref]
    call .Lkeyword
    mov ebx, 64
    jz 2f
1:  punct 40
    call .Lparameter
    or eax, ebx
    call .Ladd_drop
    punct 41
    punct 59
    jmp .Lafter
2:  kw ret
    call .Lresult_var
    punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
    ret

.Lparameter:
    call .Lvariable
    cmp eax, [rip+nargs]
    jae .Linvalid
    ret
.Lresult_var:
    call .Lvariable
    cmp eax, [rip+nargs]
    jne .Linvalid
    ret
.Ladd_arg:
    cmp eax, ARG_MAXIMUM
    jae .Linvalid
    mov ecx, [rip+nout]
    cmp ecx, ARG_MAXIMUM
    jae .Linvalid
    lea rdx, [rip+slots]
    mov [rdx+rcx], al
    inc dword ptr [rip+nout]
    ret
.Ladd_drop:
    cmp eax, 128
    jae .Linvalid
    mov edx, eax
    and edx, 63
    bts qword ptr [rip+dropmap], rdx
    jc .Linvalid
    mov ecx, [rip+ndrops]
    cmp ecx, ARG_MAXIMUM
    jae .Linvalid
    lea rdx, [rip+drops]
    mov [rdx+rcx], al
    inc dword ptr [rip+ndrops]
    ret
