# SPDX-License-Identifier: Apache-2.0
# V5 small Nat literals. Use only a Peano family whose full declarations
# have already passed the branch checker for this theorem. A literal has
# no Name pointer of its own, so prove uniqueness of all three implicit
# names in the caller's import closure, including the caller itself.
.section .rodata
.Llit_nat_name: .asciz "Nat"
.Llit_zero_name: .asciz "Nat.zero"
.Llit_succ_name: .asciz "Nat.succ"
.text

.Lliteral:
    why_set literal
    validate 1,24                      # Expr.lit, one Literal and data
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,16
    call mathlib_olean_object
    test rax,rax
    jz .Lfailure
    cmp dword ptr [rax+4],0x00010010   # Literal.natVal
    jne .Lfailure
    mov rcx,[rax+8]
    test cl,1                          # only compact scalar naturals
    jz .Lfailure
    shr rcx,1
    cmp rcx,64
    ja .Lfailure
    cmp [rsp+8],ecx                    # n more nested applications
    jb .Lliteral_limit
    lea edx,[rcx+rcx]
    sub r15d,edx                       # one succ and one application per step
    jc .Lliteral_limit
    mov [rsp+48],rcx
    call .Llit_family
    test rax,rax
    jz .Lfailure
    mov [rsp+40],rax
    mov rdi,[rax+BR_LEFT]
    mov [rsp+16],rdi
    call lean_inc
.Llit_build:
    cmp qword ptr [rsp+48],0
    je .Llit_done
    dec qword ptr [rsp+48]
    mov rax,[rsp+40]
    mov rdi,[rax+BR_RIGHT]
    call lean_inc
    mov rax,[rsp+40]
    mov rdi,[rax+BR_RIGHT]
    mov rsi,[rsp+16]
    call lean_expr_mk_app
    mov [rsp+16],rax
    jmp .Llit_build
.Llit_done:
    mov rax,[rsp+16]
    jmp .Lreturn
.Lliteral_limit:
    xor r15d,r15d
    why_set terms
    jmp .Lfailure

.Llit_family:
    push rbx
    push r12
    push r13
    # A positive lookup can be reused in this exact view until the next
    # theorem. .Lcb_reset drops these slots along with the descriptors.
    mov rax,r14
    shr rax,9
    and eax,7
    shl eax,4
    lea rbx,[rip+.Llit_cache]
    add rbx,rax
    cmp [rbx],r14
    jne .Llit_uncached
    mov rax,[rbx+8]
    jmp .Llit_family_end
.Llit_uncached:
    lea r12,[rip+.Lbranches+8]
    mov r13,[rip+.Lbranches]
.Llit_family_loop:
    test r13,r13
    jz .Llit_none
    cmp qword ptr [r12+BR_SHAPE],0
    jne .Llit_next
    cmp qword ptr [r12+BR_PARAMS],1
    jne .Llit_next
    cmp qword ptr [r12+BR_RECURSIVE],1
    jne .Llit_next
    mov rsi,[r12+BR_NAME]
    lea rdx,[rip+.Llit_nat_name]
    mov ecx,3
    call .Llit_unique
    test eax,eax
    jz .Llit_next
    mov rsi,[r12+BR_LEFT_NAME]
    lea rdx,[rip+.Llit_zero_name]
    mov ecx,8
    call .Llit_unique
    test eax,eax
    jz .Llit_next
    mov rsi,[r12+BR_RIGHT_NAME]
    lea rdx,[rip+.Llit_succ_name]
    mov ecx,8
    call .Llit_unique
    test eax,eax
    jz .Llit_next
    mov [rbx],r14
    mov [rbx+8],r12
    mov rax,r12
    jmp .Llit_family_end
.Llit_next:
    dec r13
    add r12,BR_BYTES
    jmp .Llit_family_loop
.Llit_none:
    xor eax,eax
.Llit_family_end:
    pop r13
    pop r12
    pop rbx
    ret

# R12 = validated branch descriptor, RSI = serialized name in that view,
# RDX = fixed ASCII spelling, ECX = length. Inspect every matching ordinal.
# With no graph index (e.g. --batch), scan the same set of reachable names.
.Llit_unique:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,64                         # one reader result, saved name and state
    mov [rsp+32],rsi
    mov [rsp+40],rdx
    mov [rsp+48],rcx
    mov r12,[r12+BR_VIEW]
    mov rdi,r12
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    cmp eax,[rsp+48]
    jne .Llit_bad
    mov ecx,eax
    lea rdi,[rip+.Lname_space]
    mov rsi,[rsp+40]
    repe cmpsb
    jne .Llit_bad
    xor r15d,r15d                      # number of exact occurrences
    cmp qword ptr [rip+.Lcx_heads],0
    je .Llit_linear
    lea rdi,[rip+.Lname_space]
    mov esi,eax
    call .Lcx_hash
    mov [rsp+56],eax
    and eax,[rip+.Lcx_mask]
    mov rdx,[rip+.Lcx_heads]
    mov ebx,[rdx+rax*4]
.Llit_chain:
    test ebx,ebx
    jz .Llit_count
    mov ecx,1
    charge_scan .Llit_bad
    dec ebx
    shl rbx,4
    add rbx,[rip+.Lcx_nodes]
    mov rdx,rbx
    mov ebx,[rdx]
    mov ecx,[rdx+12]
    cmp ecx,[rsp+56]
    jne .Llit_chain
    mov r13d,[rdx+4]
    mov r14d,[rdx+8]                  # one-based ordinal
    call .Llit_visible
    test eax,eax
    jz .Llit_chain
    call .Llit_ordinal
    test eax,eax
    jnz .Llit_bad
    jmp .Llit_chain
.Llit_linear:
    xor r13d,r13d
.Llit_module:
    cmp r13,[rip+.Lnmodules]
    jae .Llit_count
    call .Llit_visible
    test eax,eax
    jz .Llit_advance
    mov rax,r13
    shl rax,9
    lea rdx,[rip+.Lmodules+MODULE_VIEW]
    mov rbx,[rdx+rax+VIEW_COUNT]
    mov rcx,rbx
    charge_scan .Llit_bad
    xor r14d,r14d
.Llit_scan:
    cmp r14,rbx
    jae .Llit_advance
    inc r14
    call .Llit_ordinal
    test eax,eax
    jnz .Llit_bad
    jmp .Llit_scan
.Llit_advance:
    inc r13
    jmp .Llit_module
.Llit_count:
    xor eax,eax
    cmp r15d,1
    sete al
    jmp .Llit_end
.Llit_bad:
    xor eax,eax
.Llit_end:
    add rsp,64
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

.Llit_visible:
    mov rdi,[rbp+MODULE]
    mov rsi,r13
    cmp rdi,rsi
    jne .Lreachable
    mov eax,1
    ret
.Llit_ordinal:
    mov rax,r13
    shl rax,9
    lea rdi,[rip+.Lmodules+MODULE_VIEW]
    add rdi,rax
    cmp rdi,r12
    jne .Llit_other
    mov rax,[rdi+VIEW_NAMES]
    mov rax,[rax+r14*8-8]
    cmp rax,[rsp+8+32]
    jne .Llit_other
    inc r15d
    xor eax,eax
    ret
.Llit_other:
    # Any other match or invalid candidate makes the implicit name unsafe.
    mov rcx,r14
    lea rsi,[rip+.Lname_space]
    lea rdx,[rsp+8]
    jmp mathlib_olean_lookup_ordinal
