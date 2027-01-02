# SPDX-License-Identifier: Apache-2.0
# The cast alone does not imply an address. Only lower LEA when the
# static const pointer declaration proves the exact backing object.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lkw_static: .asciz "static"
.Lkw_const:  .asciz "const"
.Lkw_once:   .asciz "lean_obj_once"
.Ls_value:   .ascii "_value"
.Ls_once:    .ascii "_once"
.Ls_init:    .ascii "_init_"
.text

# Consume a previously read global name, with an optional fixed suffix.
# Prefixes are checked separately so an extra identifier byte never slips in.
.macro same_global suffix=0
    call .Lskip
    call .Lid
    mov eax, [rip+callee_size]
    add eax, \suffix
    cmp eax, ecx
    jne .Linvalid
    mov rsi, rdx
    lea rdi, [rip+callee]
    mov ecx, [rip+callee_size]
    repe cmpsb
    jne .Linvalid
.endm

.Loptional_static:
    lea rdi, [rip+.Lkw_static]
    call .Lkeyword
    jz 1f
    kw const
    kw obj
    punct 42
    call .Lskip
    call .Lcallee
    punct 61
    punct 40
    kw const
    kw obj
    punct 42
    punct 41
    punct 38
    same_global 6
    lea rdi, [rip+.Ls_value]
    mov ecx, 6
    repe cmpsb
    jne .Linvalid
    punct 59
    mov dword ptr [rip+cell_kind], CELL_VALUE
1:  ret

# No parameter is accessed. The signature still has to contain only
# distinct object pointers. The single local is the only valid return.
.Lonly_local:
    call .Lvariable
    cmp eax, [rip+nargs]
    jne .Linvalid
    ret
.Lbody_items:
    kw obj
    punct 42
    call .Ldeclare
    punct 59
    call .Lonly_local
    punct 61
    call .Lskip
    cmp byte ptr [rsi], 40
    je .Lcast
    cmp dword ptr [rip+cell_kind], CELL_LOAD
    jne .Linvalid
    lea rdi, [rip+.Lkw_once]
    call .Lkeyword
    jnz .Lonce
    call .Lcallee
    jmp .Ldone_value
.Lcast:
    punct 40
    punct 40
    kw obj
    punct 42
    punct 41
    punct 40
    call .Lskip
    cmp dword ptr [rip+cell_kind], CELL_VALUE
    je 1f
    call .Lcallee
    jmp 2f
1:  same_global
2:  punct 41
    punct 41
    jmp .Ldone_value
.Lonce:
    mov dword ptr [rip+cell_kind], CELL_ONCE
    punct 40
    punct 38
    call .Lskip
    call .Lcallee
    punct 44
    punct 38
    same_global 5
    lea rdi, [rip+.Ls_once]
    mov ecx, 5
    repe cmpsb
    jne .Linvalid
    punct 44
    call .Lskip
    call .Lid
    mov eax, [rip+callee_size]
    add eax, 6
    cmp ecx, eax
    jne .Linvalid
    mov rsi, rdx
    lea rdi, [rip+.Ls_init]
    mov ecx, 6
    repe cmpsb
    jne .Linvalid
    lea rdi, [rip+callee]
    mov ecx, [rip+callee_size]
    repe cmpsb
    jne .Linvalid
    punct 41
.Ldone_value:
    punct 59
    kw ret
    call .Lonly_local
    punct 59
    punct 125
    punct 125
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
.Lcheck_names:
    mov ecx, [rip+callee_size]
    cmp ecx, CELL_LIMIT
    ja .Linvalid
    mov eax, [rip+symbol_size]
    cmp eax, ecx
    jb 2f
    sub eax, ecx
    lea rsi, [rip+symbol]
    lea rdi, [rip+callee]
    repe cmpsb
    jne 2f
    test eax, eax
    jz .Linvalid
    cmp dword ptr [rip+cell_kind], CELL_VALUE
    jne 1f
    cmp eax, 6
    jne 2f
    lea rdi, [rip+.Ls_value]
    mov ecx, 6
    jmp 3f
1:  cmp dword ptr [rip+cell_kind], CELL_ONCE
    jne 2f
    cmp eax, 5
    jne 2f
    lea rdi, [rip+.Ls_once]
    mov ecx, 5
3:  repe cmpsb
    je .Linvalid
2:  ret
