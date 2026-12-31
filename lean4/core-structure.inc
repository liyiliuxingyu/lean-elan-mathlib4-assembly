# SPDX-License-Identifier: Apache-2.0
# The reader passes an unpublished telescope in RDI. Check every parameter
# and every field as a type in the context formed by its predecessors.
# For each field require max(sort(field), result) = result at every level.
# In particular a structure in Prop can have proof fields only. No recursive
# name has been inserted into the numbered environment at this point.
.text
.globl asm_core_check_structure
.hidden asm_core_check_structure
.type asm_core_check_structure,@function
asm_core_check_structure:
    test r10,r10
    jz .Lno
    cmp qword ptr [rdi+ST_PARAMS],ST_MAX_P
    ja .Lno
    mov rax,[rdi+ST_FIELDS]
    test rax,rax
    jz .Lno
    cmp rax,ST_MAX_F
    ja .Lno
    add rax,[rdi+ST_PARAMS]
    cmp rax,[rdi+ST_NUM]
    jne .Lno
    cmp rax,[rdi+ST_LIVE]
    jne .Lno
    enter_check
    push rbx
    push r12
    push r13
    sub rsp,16*ST_DIM+24
    mov r12,rdi
    mov rdi,[rdi+ST_SORT]
    cmp byte ptr [rdi+7],3
    jne .Lst_invalid
    mov r13,[rdi+8]
    mov rdi,r13
    call .Llevel
    test eax,eax
    js .Lst_invalid
    xor ebx,ebx
    xor esi,esi
.Lst_next_domain:
    mov rax,rbx
    shl rax,4
    mov [rsp+rax+24],rsi
    mov rdi,[r12+ST_DOM+rbx*8]
    mov [rsp+rax+32],rdi
    # An inferred type must also fit in a freshly wrapped Pi chain.
    movzx eax,byte ptr [rdi+6]
    movzx eax,byte ptr [rdi+8*rax+12]
    add rax,[r12+ST_NUM]
    cmp eax,255
    jae .Lst_invalid
    call .Ldomain_level
    test rax,rax
    jz .Lst_invalid
    mov [rsp],rax
    mov rdi,rax
    call .Llevel
    test eax,eax
    js .Lst_bad_level
    cmp rbx,[r12+ST_PARAMS]
    jb .Lst_parameter
    mov rdi,r13
    call lean_inc
    mov rdi,[rsp]
    mov rsi,r13
    call lean_level_mk_max
    mov [rsp],rax
    mov rdi,rax
    mov rsi,r13
    call .Llevel_equiv
    test eax,eax
    jz .Lst_bad_level
.Lst_parameter:
    mov rdi,[rsp]
    call lean_dec
    mov rax,rbx
    shl rax,4
    lea rsi,[rsp+rax+24]
    inc rbx
    cmp rbx,[r12+ST_NUM]
    jb .Lst_next_domain
    mov eax,1
    jmp .Lst_validated
.Lst_bad_level:
    mov rdi,[rsp]
    call lean_dec
.Lst_invalid:
    xor eax,eax
.Lst_validated:
    add rsp,16*ST_DIM+24
    pop r13
    pop r12
    pop rbx
    leave_check
.size asm_core_check_structure,.-asm_core_check_structure

# RDI: actual type or constructor spine. RSI: projection. RCX: selector.
# Match the exact native head, whole spine length, common canonical key
# and checked field ordinal before returning the descriptor and ordinal.
.Lst_instance:
    push rsi
    call .Lst_match
    pop rsi
    test rax,rax
    jz .Lno
    mov r11,[rax+ST_KEY]
    mov r11,[r11+8]
    cmp r11,[rsi+8]
    jne .Lno
    mov rdx,[rsi+16]
    shr rdx,1
    jnc .Lno
    cmp rdx,[rax+ST_FIELDS]
    jae .Lno
    ret

.Lst_match:
    cmp qword ptr [rbp+32],0
    je .Lno
    mov r8,[rbp+16]
    test r8,r8
    jz .Lno
    xor r9d,r9d
.Lst_strip:
    cmp byte ptr [rdi+7],5
    jne .Lst_found_head
    guard .Lno
    inc r9
    cmp r9,ST_DIM
    ja .Lno
    mov rdi,[rdi+8]
    jmp .Lst_strip
.Lst_found_head:
    mov r10,[r8+ST_TABLE]
    lea rax,[r8+ST_TABLE+8]
.Lst_find_head:
    test r10,r10
    jz .Lno
    guard .Lno
    cmp rdi,[rax+rcx]
    je .Lst_validate_head
    add rax,ST_SIZE
    dec r10
    jmp .Lst_find_head
.Lst_validate_head:
    mov r11,[rax+ST_PARAMS]
    cmp ecx,ST_CTOR
    jne 1f
    add r11,[rax+ST_FIELDS]
1:
    cmp r11,r9
    jne .Lno
    ret

# Enter with the projection in [rsp] and the caller's context in RSI.
# Read the original field domain under its preceding binders. Substitute all
# actual parameters and projections together. The reverse API consumes no
# arguments and only borrows the count and window at offsets 8 and 24.
.Lst_project:
    mov rdi,[rsp]
    mov rdi,[rdi+24]
    call .Ltype_head
    test rax,rax
    jz .Lproj_infer_done
    mov [rsp+32],rax
    mov rdi,rax
    mov rsi,[rsp]
    mov ecx,ST_TYPE
    call .Lst_instance
    test rax,rax
    jz .Lst_project_bad
    .equ ST_SPACE,32+8*ST_DIM
    push rbx
    push r12
    sub rsp,ST_SPACE
    mov rbx,rax
    mov r12,[rax+ST_SIGNATURE]
    add rdx,[rax+ST_PARAMS]
    mov [rsp+8],rdx
    mov qword ptr [rsp+16],0
    mov rax,[rsp+ST_SPACE+48]
    mov rcx,[rbx+ST_PARAMS]
.Lst_proj_args:
    test rcx,rcx
    jz .Lst_proj_previous
    dec rcx
    mov rdx,[rax+16]
    mov [rsp+24+rcx*8],rdx
    mov rax,[rax+8]
    mov r12,[r12+24]
    jmp .Lst_proj_args
.Lst_proj_previous:
    mov rcx,[rbx+ST_PARAMS]
    mov rsi,[rsp+16]
    add rcx,rsi
    cmp rcx,[rsp+8]
    je .Lst_proj_substitute
    guard .Lst_proj_abort
    mov rdi,[rsp+ST_SPACE+16]
    mov rdx,[rdi+24]
    mov rdi,[rdi+8]
    call .Lproduct_proj
    mov rcx,[rbx+ST_PARAMS]
    add rcx,[rsp+16]
    mov [rsp+24+rcx*8],rax
    inc qword ptr [rsp+16]
    movzx ecx,byte ptr [rax+6]
    cmp byte ptr [rax+rcx*8+12],255
    je .Lst_proj_deep
    mov r12,[r12+24]
    jmp .Lst_proj_previous
.Lst_proj_substitute:
    mov rdi,[r12+16]
    mov rsi,rsp
    call lean_expr_instantiate_rev
    movzx ecx,byte ptr [rax+6]
    cmp byte ptr [rax+rcx*8+12],255
    jne .Lst_proj_keep
    mov rdi,rax
    call lean_dec
.Lst_proj_deep:
    xor r15d,r15d
.Lst_proj_abort:
    xor eax,eax
.Lst_proj_keep:
    mov r12,rax
.Lst_proj_drop:
    cmp qword ptr [rsp+16],0
    je .Lst_proj_dropped
    dec qword ptr [rsp+16]
    mov rax,[rbx+ST_PARAMS]
    add rax,[rsp+16]
    mov rdi,[rsp+24+rax*8]
    call lean_dec
    jmp .Lst_proj_drop
.Lst_proj_dropped:
    mov rax,r12
    add rsp,ST_SPACE
    pop r12
    pop rbx
.Lst_project_bad:
    mov [rsp+16],rax
    mov rdi,[rsp+32]
    call lean_dec
    mov rax,[rsp+16]
    jmp .Lproj_infer_done

# Iota only for the exact constructor of this family at full arity.
# The type of a neutral projection is checked by .Lst_project.
.Lst_reduce:
    mov rdi,[rsp]
    mov rdi,[rdi+24]
    call .Lwhnf
    test rax,rax
    jz .Lproj_reduce_done
    mov [rsp+24],rax
    mov rdi,rax
    mov rsi,[rsp]
    mov ecx,ST_CTOR
    call .Lst_instance
    test rax,rax
    jz .Lproj_neutral
    mov rcx,[rax+ST_FIELDS]
    neg rdx
    lea rdx,[rdx+rcx-1]
    add rcx,[rax+ST_PARAMS]
    mov rsi,[rax+ST_CTOR]
    mov rdi,[rsp+24]
    call .Lrecord_arg
    test rax,rax
    jz .Lproj_neutral
    jmp .Lproj_field

# Compare a saturated constructor with a neutral term of the same verified
# structure type. Check both instances and the actual parameter arguments
# before any field. Compare dependent fields in declaration order.
.Lst_eta:
    cmp qword ptr [rbp+32],0
    je .Lno
    mov rax,[rbp+16]
    test rax,rax
    jz .Lno
    cmp qword ptr [rax+ST_TABLE],0
    je .Lno
    cmp byte ptr [rdi+7],5
    je .Lst_eta_probe
    cmp byte ptr [rsi+7],5
    jne .Lno
.Lst_eta_probe:
    guard .Lno
    sub rsp,72
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    mov ecx,ST_CTOR
    call .Lst_match
    mov [rsp+24],rax
    mov rdi,[rsp+8]
    mov ecx,ST_CTOR
    call .Lst_match
    cmp qword ptr [rsp+24],0
    jne .Lst_eta_left
    test rax,rax
    jz .Lst_eta_false
    mov [rsp+24],rax
    mov rax,[rsp]
    mov rcx,[rsp+8]
    mov [rsp],rcx
    mov [rsp+8],rax
    jmp .Lst_eta_types
.Lst_eta_left:
    test rax,rax
    jnz .Lst_eta_false
.Lst_eta_types:
    mov rdi,[rsp+8]
    mov rsi,[rsp+16]
    call .Ltype_head
    test rax,rax
    jz .Lst_eta_false
    mov [rsp+32],rax
    mov rdi,rax
    mov ecx,ST_TYPE
    call .Lst_match
    cmp rax,[rsp+24]
    jne .Lst_eta_bad_type
    mov rdi,[rsp]
    mov rsi,[rsp+16]
    call .Ltype_head
    test rax,rax
    jz .Lst_eta_bad_type
    mov [rsp+40],rax
    mov rdi,rax
    mov ecx,ST_TYPE
    call .Lst_match
    cmp rax,[rsp+24]
    jne .Lst_eta_bad_both
    mov rdi,[rsp+40]
    mov rsi,[rsp+32]
    mov rdx,[rsp+16]
    call .Lequal
    mov [rsp+48],eax
    mov rdi,[rsp+40]
    call lean_dec
    mov rdi,[rsp+32]
    call lean_dec
    cmp dword ptr [rsp+48],0
    je .Lst_eta_false
    mov qword ptr [rsp+40],0
.Lst_eta_field:
    mov rdi,[rsp]
    mov rax,[rsp+24]
    mov rsi,[rax+ST_CTOR]
    mov rcx,[rax+ST_FIELDS]
    lea rdx,[rcx-1]
    sub rdx,[rsp+40]
    add rcx,[rax+ST_PARAMS]
    call .Lrecord_arg
    test rax,rax
    jz .Lst_eta_false
    mov [rsp+48],rax
    mov rdi,[rsp+24]
    mov rdi,[rdi+ST_KEY]
    mov rdi,[rdi+8]
    mov rsi,[rsp+40]
    mov rdx,[rsp+8]
    call .Lproduct_proj
    mov [rsp+56],rax
    mov rdi,[rsp+48]
    mov rsi,rax
    mov rdx,[rsp+16]
    call .Lequal
    mov [rsp+64],eax
    mov rdi,[rsp+56]
    call lean_dec
    cmp dword ptr [rsp+64],0
    je .Lst_eta_false
    mov rcx,[rsp+24]
    inc qword ptr [rsp+40]
    mov rax,[rsp+40]
    cmp rax,[rcx+ST_FIELDS]
    jb .Lst_eta_field
    mov eax,1
    add rsp,72
    ret
.Lst_eta_bad_both:
    mov rdi,[rsp+40]
    call lean_dec
.Lst_eta_bad_type:
    mov rdi,[rsp+32]
    call lean_dec
.Lst_eta_false:
    add rsp,72
    jmp .Lno
