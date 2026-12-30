# SPDX-License-Identifier: Apache-2.0
# Exercise the private checker on actual native Exprs. No symbolic names or
# serialized object headers are used to arrange a collision.
.Lclosed_cases:
    sub rsp,8
    call .Lcollision_case
    call .Lscope_case
    call .Lupper_case
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    add rsp,8
    ret

# Consume four owned references (body, arg, expected, domain). Check
# (fun (_ : domain) => body) arg : expected. Even though beta reduction
# discards arg, inference must still check it with the right context.
.Lapply_checked:
    sub rsp,40
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    mov rdx,rdi
    mov rsi,rcx
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov rdi,rax
    mov rsi,[rsp+8]
    call lean_expr_mk_app
    mov [rsp],rax
    mov rdi,rax
    mov rsi,[rsp+16]
    xor edx,edx
    xor ecx,ecx
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+24],0
    lea r10,[rsp+24]
    call asm_core_check_numbered
    mov [rsp+32],eax
    mov rdi,[rsp]
    mov rsi,[rsp+16]
    call asm_core_check
    cmp eax,[rsp+32]
    jne .Lfail
    mov rdi,[rsp]
    call lean_dec
    mov rdi,[rsp+16]
    call lean_dec
    mov eax,[rsp+32]
    add rsp,40
    ret

# The first operand is a closed lambda with a Sort domain. Exercise the
# original failure on its own, then repeat it after placing that lambda
# and eight fresh copies in the same set. All nine binders share the body.
# For the open case the domains are equal but are distinct native objects.
# A ninth valid inference must fall back when all eight ways are occupied.
.Lcrowded:
    sub rsp,72
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    mov [rsp+24],rcx
    .irp off,0,8,16,24
        mov rdi,[rsp+\off]
        call lean_inc
    .endr
    mov rdi,[rsp]
    mov rsi,[rsp+8]
    mov rdx,[rsp+16]
    mov rcx,[rsp+24]
    call .Lapply_checked
    test eax,eax
    jnz .Lfail
    mov rax,[rsp]
    mov [rsp+32],rax
    mov dword ptr [rsp+40],8
.Lcrowded_next:
    mov rax,[rsp]
    mov rax,[rax+16]
    mov rdi,[rax+8]
    mov [rsp+48],rdi
    call lean_inc
    mov rdi,[rsp+48]
    call lean_expr_mk_sort
    mov [rsp+48],rax
    mov rax,[rsp]
    mov rdi,[rax+24]
    call lean_inc
    mov rdx,[rsp]
    mov rdx,[rdx+24]
    mov rsi,[rsp+48]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov rdx,[rsp]
    cmp rax,rdx
    je .Lfail
    mov ecx,[rdx+32]
    cmp [rax+32],ecx
    jne .Lfail
    mov [rsp+56],rax
    # (fun _ : domain => body) copy
    mov rdi,[rsp+16]
    call lean_inc
    mov rsi,[rsp+16]
    mov rdx,[rsp+32]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov rdi,rax
    mov rsi,[rsp+56]
    call lean_expr_mk_app
    mov [rsp+32],rax
    dec dword ptr [rsp+40]
    jnz .Lcrowded_next
    # Require the crowded but well-typed prefix to succeed on its own.
    .irp off,32,32,16,16
        mov rdi,[rsp+\off]
        call lean_inc
    .endr
    mov rdi,[rsp+32]
    mov rsi,rdi
    mov rdx,[rsp+16]
    mov rcx,rdx
    call .Lapply_checked
    cmp eax,1
    jne .Lfail
    mov rdi,[rsp+32]
    mov rsi,[rsp+8]
    mov rdx,[rsp+16]
    mov rcx,[rsp+24]
    add rsp,72
    jmp .Lapply_checked

# Make the identity on Sort n, n in EDI.
.Lsort_id:
    sub rsp,24
    mov [rsp],edi
    mov edi,1
.Lsort_id_level:
    cmp dword ptr [rsp],0
    je .Lsort_id_type
    call lean_level_mk_succ
    mov rdi,rax
    dec dword ptr [rsp]
    jmp .Lsort_id_level
.Lsort_id_type:
    call lean_expr_mk_sort
    mov [rsp],rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rdx,rax
    mov rsi,[rsp]
    mov edi,1
    xor ecx,ecx
    add rsp,24
    jmp lean_expr_mk_lambda

# Among 129 differently typed identities there must be two with
# the same seven low hash bits. Find a real pair and keep both alive.
.Lcollision_case:
    sub rsp,1064
    mov rdi,rsp
    xor eax,eax
    mov ecx,128
    rep stosq
    mov dword ptr [rsp+1024],0
.Lcollision_next:
    mov edi,[rsp+1024]
    call .Lsort_id
    movzx ecx,byte ptr [rax+6]
    mov ecx,[rax+rcx*8+8]
    and ecx,127
    mov rdx,[rsp+rcx*8]
    test rdx,rdx
    jnz .Lcollision_found
    mov [rsp+rcx*8],rax
    inc dword ptr [rsp+1024]
    cmp dword ptr [rsp+1024],128
    jbe .Lcollision_next
    jmp .Lfail
.Lcollision_found:
    mov qword ptr [rsp+rcx*8],0
    mov [rsp+1032],rdx
    mov [rsp+1040],rax
    mov dword ptr [rsp+1024],128
.Lcollision_drop:
    dec dword ptr [rsp+1024]
    js .Lcollision_run
    mov eax,[rsp+1024]
    mov rdi,[rsp+rax*8]
    test rdi,rdi
    jz .Lcollision_drop
    call lean_dec
    jmp .Lcollision_drop
.Lcollision_run:
    mov rdi,[rsp+1032]
    call asm_core_infer
    test rax,rax
    jz .Lfail
    mov [rsp+1048],rax
    # First, a valid repeated key. Keep the originals for a second call.
    .irp offset,1032,1032,1048,1048
        mov rdi,[rsp+\offset]
        call lean_inc
    .endr
    mov rdi,[rsp+1032]
    mov rsi,rdi
    mov rdx,[rsp+1048]
    mov rcx,rdx
    call .Lapply_checked
    cmp eax,1
    jne .Lfail
    # An unrelated identity with the same slot has a different type.
    mov rdi,[rsp+1048]
    call lean_inc
    mov rdi,[rsp+1032]
    mov rsi,[rsp+1040]
    mov rdx,[rsp+1048]
    mov rcx,rdx
    call .Lcrowded
    test eax,eax
    jnz .Lfail
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    add rsp,1064
    ret

# Share exactly the same open application (fun x : Prop => x) #0 under
# two different binders. Its type in the first context is closed, but
# the second occurrence is ill-typed because #0 there has type Type.
.Lscope_case:
    sub rsp,40
    xor edi,edi
    call .Lsort_id
    mov [rsp],rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rdi,[rsp]
    mov rsi,rax
    call lean_expr_mk_app
    mov [rsp],rax
    mov rdi,rax
    call lean_inc
    mov edi,1
    call lean_expr_mk_sort
    mov rsi,rax
    mov rdx,[rsp]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov [rsp+8],rax
    mov rdi,rax
    call asm_core_infer
    test rax,rax
    jz .Lfail
    mov [rsp+16],rax
    mov edi,1
    call lean_level_mk_succ
    mov rdi,rax
    call lean_expr_mk_sort
    mov [rsp+24],rax
    mov rdi,rax
    call lean_inc
    mov rsi,[rsp+24]
    mov rdx,[rsp]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov [rsp],rax
    mov edi,1
    call lean_expr_mk_sort
    mov rdx,rax
    mov rsi,[rsp+24]
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_forall
    mov rcx,rax
    mov rdi,[rsp+8]
    mov rsi,[rsp]
    mov rdx,[rsp+16]
    call .Lcrowded
    test eax,eax
    jnz .Lfail
    add rsp,40
    ret


# Force a key in the upper half of a 128-slot table. Releasing only the
# first bitmap word would strand an owned reference to this identity.
.Lupper_case:
    sub rsp,40
    mov dword ptr [rsp],0
.Lupper_search:
    mov edi,[rsp]
    call .Lsort_id
    movzx ecx,byte ptr [rax+6]
    test byte ptr [rax+rcx*8+8],64
    jnz .Lupper_found
    mov rdi,rax
    call lean_dec
    inc dword ptr [rsp]
    cmp dword ptr [rsp],128
    jbe .Lupper_search
    jmp .Lfail
.Lupper_found:
    mov [rsp+8],rax
    mov rdi,rax
    call asm_core_infer
    test rax,rax
    jz .Lfail
    mov [rsp+16],rax
    mov rdi,rax
    call lean_inc
    mov rdi,[rsp+8]
    call lean_inc
    mov rdi,[rsp+8]
    mov rsi,rdi
    mov rdx,[rsp+16]
    mov rcx,rdx
    call .Lapply_checked
    cmp eax,1
    jne .Lfail
    call asm_live_objects
    test rax,rax
    jnz .Lfail
    add rsp,40
    ret
