# SPDX-License-Identifier: Apache-2.0
# Extra declarations live behind the standalone checker's trust boundary.
# Generic Mathlib queries retain their original theorem-only result ABI.

# RDI = checked ConstantInfo pointer. R14 = current view. On success return
# the mapped value in RAX and its ConstantVal in RDX. Verify that this value
# actually belongs to its declared unique entry in the module's name array.
.Lparts:
    push rbx
    push r12
    push r13
    mov rbx,rdi
    movzx eax,byte ptr [rbx+7]
    mov edx,48
    cmp eax,1
    je .Lparts_map
    mov edx,64
    cmp eax,5
    je .Lparts_map
    mov edx,56
    cmp eax,6
    je .Lparts_map
    mov edx,72
    cmp eax,7
    jne .Lparts_fail
.Lparts_map:
.ifdef CACHE_V5
    # The two v5 pins report exact allocation sizes, without alignment
    # padding. The loader checked all ConstantInfo and nested headers.
    lea rdx,[rip+.Lvp_layouts]
    movzx edx,word ptr [rdx+rax*4]
.endif
    mov rdi,r14
    mov rsi,[rbx+8]
    call mathlib_olean_object
    test rax,rax
    jz .Lparts_fail
    cmp word ptr [rax+4],dx
    jne .Lparts_fail
.ifdef CACHE_V5
    movzx edx,byte ptr [rbx+7]
    lea rcx,[rip+.Lvp_layouts]
    mov edx,[rcx+rdx*4]
    shr edx,16
.else
    shr edx,3
    sub edx,2
.endif
    cmp word ptr [rax+6],dx
    jne .Lparts_fail
    mov r12,rax
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lparts_fail
    cmp word ptr [rax+4],32
    jne .Lparts_fail
    cmp word ptr [rax+6],3
    jne .Lparts_fail
    mov r13,rax
    mov rsi,[rax+8]
    call .Lunique_member
    cmp rax,rbx
    jne .Lparts_fail
    mov rdx,r13
    mov rax,r12
    jmp .Lparts_done
.Lparts_fail:
    xor eax,eax
.Lparts_done:
    pop r13
    pop r12
    pop rbx
    ret

# RSI = serialized name, R14 = current view. RAX = mapped info or null.
# Only compacted identity within this module is used for backlinks.
.Lunique_member:
    sub rsp,40
    mov [rsp+32],rsi
    cmp rsi,1
    je .Lmember_fail
    resolution_probe rsi,.Lmember_search
    cmp [r9+RES_VIEW],r14               # no imported backlinks
    jne .Lmember_fail
    mov rax,[r9+RESULT_RECORD]
    jmp .Lmember_mapped
.Lmember_search:
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lmember_fail
.ifdef CACHE_V5
    cmp qword ptr [rip+.Lcx_heads],0
    je .Lmember_linear
    mov rsi,[rsp+32]
    mov rdx,rsp
    xor ecx,ecx
    call .Lcx_find
    test eax,eax
    jz .Lmember_fail
    jmp .Lmember_save
.Lmember_linear:
.endif
    mov rcx,[r14+VIEW_COUNT]
    charge_scan .Lmember_fail
    mov rdx,[rsp+32]
    mov r8,[r14+VIEW_NAMES]
    mov rsi,-1
.Lmember_scan:
    test rcx,rcx
    jz .Lmember_end
    dec rcx
    cmp [r8+rcx*8],rdx
    jne .Lmember_scan
    cmp rsi,-1
    jne .Lmember_fail
    mov rsi,rcx
    jmp .Lmember_scan
.Lmember_end:
    cmp rsi,-1
    je .Lmember_fail
    mov rdi,r14
    mov rdx,rsp
    call mathlib_olean_record
    cmp eax,1
    jne .Lmember_fail
.Lmember_save:
    lea rcx,[rip+.Lmodules+MODULE_VIEW]
    mov rdx,r14
    sub rdx,rcx
    shr rdx,9
    mov rsi,[rsp+32]
    resolution_store rsi,rdx,r14
    mov rax,[rsp+RESULT_RECORD]
.Lmember_mapped:
    add rax,[r14+VIEW_MAPPING]
    jmp .Lmember_done
.Lmember_fail:
    xor eax,eax
.Lmember_done:
    add rsp,40
    ret

# Decode an ordinary, safe DefinitionVal. Never expose its declared type
# without checking the body. Both roots must be mapped Expr objects.
.Ldefinition:
    sub rsp,8
    mov rdi,[rbp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lparts
    test rax,rax
    jz .Ldef_done
    cmp byte ptr [rax+40],1             # DefinitionSafety.safe
    jne .Ldef_fail
    mov [rsp],rdx
    mov rsi,[rax+16]
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Ldef_done
.ifdef CACHE_V5
    mov rax,rsi
.else
    sub rax,[r14+VIEW_MAPPING]
.endif
    mov [rbp+RESULT_PROOF],rax
    mov rdx,[rsp]
    mov rsi,[rdx+24]
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Ldef_done
.ifdef CACHE_V5
    mov rax,rsi
.else
    sub rax,[r14+VIEW_MAPPING]
.endif
    mov [rbp+RESULT_TYPE],rax
    mov rax,[rsp]
    jmp .Ldef_done
.Ldef_fail:
    xor eax,eax
.Ldef_done:
    add rsp,8
    ret

# Consume an owned, closed, checked type. Publish a fresh canonical constant
# key. Both objects are owned by the environment until top-level cleanup.
# Return a borrowed Expr.const, or null if the bounded environment is full.
.Linsert_global:
    push rbx
    push r12
    push r13
    mov r12,rdi
    mov rbx,[rip+.Lnenv]
    cmp rbx,MAX_ENV
    jae .Linsert_full
    mov edi,2
    mov esi,2
    mov edx,8
    call lean_alloc_ctor
    mov r13,rax
    mov qword ptr [rax+8],1
    lea rsi,[rbx+1]
    lea rcx,[rsi+rsi+1]
    mov [rax+16],rcx
    mov edi,1723
    call lean_uint64_mix_hash
    mov [r13+24],rax
    mov rdi,r13
    mov esi,1
    call lean_expr_mk_const
    lea rdx,[rip+.Lenv]
    shl rbx,4
    mov [rdx+rbx],rax
    mov [rdx+rbx+8],r12
    inc qword ptr [rip+.Lnenv]
    jmp .Linsert_done
.Linsert_full:
    mov rdi,r12
    call lean_dec
    xor eax,eax
.Linsert_done:
    pop r13
    pop r12
    pop rbx
    ret
