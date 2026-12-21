# SPDX-License-Identifier: Apache-2.0
# A single indexed family schema. R and its constructor C may have any
# names. The type, constructor, dependent eliminator and only computation
# rule are validated as syntax, never accepted by spelling or cached hashes.
#   R : {A : Sort u} -> A -> A -> Prop
#   C : {A : Sort u} -> (a : A) -> R a a
#   J : (A a) -> (M : (b : A) -> R a b -> Sort v) ->
#       M a (C a) -> (b : A) -> (h : R a b) -> M b h

# Trusted, finite prefix trees. Bytes 0..4 mean de Bruijn variables.
.equ IX_P,8
.equ IX_U,9
.equ IX_V,10
.equ IX_R,11
.equ IX_C,12
.equ IX_APP,13
.equ IX_PI,14
.equ IX_LAM,15
.section .rodata
.Lix_type:
    .byte IX_PI,IX_U, IX_PI,0, IX_PI,1, IX_P
.Lix_ctor:
    .byte IX_PI,IX_U, IX_PI,0, IX_APP,IX_APP,IX_APP,IX_R,1,0,0
.macro ix_motive
    .byte IX_PI,1, IX_PI,IX_APP,IX_APP,IX_APP,IX_R,2,1,0, IX_V
.endm
.macro ix_minor
    .byte IX_APP,IX_APP,0,1, IX_APP,IX_APP,IX_C,2,1
.endm
.Lix_elim:
    .byte IX_PI,IX_U, IX_PI,0, IX_PI
    ix_motive
    .byte IX_PI
    ix_minor
    .byte IX_PI,3, IX_PI,IX_APP,IX_APP,IX_APP,IX_R,4,3,0
    .byte IX_APP,IX_APP,3,1,0
.Lix_rhs:
    .byte IX_LAM,IX_U, IX_LAM,0, IX_LAM
    ix_motive
    .byte IX_LAM
    ix_minor
    .byte 0
.text

# Scratch owned by .Lindexed_symbol. All serialized addresses are local to
# view R14. R12 points at the canonical family instance, R13 at this frame.
.equ XI_REQ,0
.equ XI_VAL,8
.equ XI_CV,16
.equ XI_PARENT,24
.equ XI_IND,32
.equ XI_IND_CV,40
.equ XI_ULABEL,48
.equ XI_VLABEL,56
.equ XI_U,64
.equ XI_V,72
.equ XI_RULE,80
.equ XI_FRAME,96

# Check one non-anonymous level name, returning its serialized pointer.
.Lix_name:
    cmp rsi,1
    je .Lix_null
    push rsi
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    pop rax
    jle .Lix_null
    ret
.Lix_one_param:
    sub rsp,8
    call .Lsingleton_ptr
    add rsp,8
    test rax,rax
    jz .Lix_null
    mov rsi,rax
    jmp .Lix_name
.Lix_null:
    xor eax,eax
    ret

# RSI is serialized, never a dereferenceable host address. Require both
# compact layout and constructor before accessing any constructor field.
.macro ix_node tag,fields,size
    mov rdi,r14
    mov edx,\size
.ifdef CACHE_V5
    .if (\tag==6) || (\tag==7)
        mov edx,41
    .endif
.endif
    call mathlib_olean_object
    test rax,rax
    jz .Lix_expr_fail
.ifdef CACHE_V5
    cmp word ptr [rax+4],dx
.else
    cmp word ptr [rax+4],\size
.endif
    jne .Lix_expr_fail
    cmp word ptr [rax+6],((\tag)<<8)|(\fields)
    jne .Lix_expr_fail
.endm

# Match exactly the next tree at RBX and produce an owned fresh Expr.
# Only recursion through a trusted template is possible. All variable
# indices, argument orders and level parameter uses are part of the match.
.Lix_expr:
    test r15d,r15d
    jz .Lix_null
    dec r15d
    sub rsp,40
    mov qword ptr [rsp+24],1
    movzx eax,byte ptr [rbx]
    inc rbx
    mov [rsp+8],eax
    cmp eax,IX_APP
    je .Lix_app
    cmp eax,IX_PI
    je .Lix_pi
    cmp eax,IX_LAM
    je .Lix_lam
    cmp eax,IX_R
    jae .Lix_const
    cmp eax,IX_P
    jae .Lix_sort
    ix_node 0,1,24
    mov edi,[rsp+8]
    lea edi,[rdi*2+1]
    cmp [rax+8],rdi
    jne .Lix_expr_fail
    call lean_expr_mk_bvar
    jmp .Lix_expr_done
.Lix_sort:
    ix_node 3,1,24
    mov rsi,[rax+8]
    cmp dword ptr [rsp+8],IX_P
    jne .Lix_level
    cmp rsi,1
    jne .Lix_expr_fail
    mov edi,1
    call lean_expr_mk_sort
    jmp .Lix_expr_done
.Lix_const:
    ix_node 4,2,32
    mov rcx,[r12+IX_NAME]
    cmp dword ptr [rsp+8],IX_C
    cmove rcx,[r12+IX_CONAME]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rax+16]
    call .Lsingleton_ptr                     # singleton List Level
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
.Lix_level:
    ix_node 4,1,24                      # Level.param
    mov rcx,[r13+XI_ULABEL]
    mov rdi,[r13+XI_U]
    cmp dword ptr [rsp+8],IX_V
    cmove rcx,[r13+XI_VLABEL]
    cmove rdi,[r13+XI_V]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    cmp dword ptr [rsp+8],IX_R
    jb .Lix_mk_sort
    mov rdi,[r12+IX_TYPE]
    cmp dword ptr [rsp+8],IX_C
    cmove rdi,[r12+IX_CTOR]
    mov [rsp],rdi
    call lean_inc
    mov rax,[rsp]
    jmp .Lix_expr_done
.Lix_mk_sort:
    mov [rsp],rdi
    call lean_inc
    mov rdi,[rsp]
    call lean_expr_mk_sort
    jmp .Lix_expr_done
.Lix_lam:
    ix_node 6,3,48
    jmp .Lix_binder
.Lix_pi:
    ix_node 7,3,48
.Lix_binder:
    cmp byte ptr [rax+40],3
    ja .Lix_expr_fail
    mov rsi,[rax+16]
    mov rcx,[rax+24]
    jmp .Lix_two
.Lix_app:
    ix_node 5,2,32
    mov rsi,[rax+8]
    mov rcx,[rax+16]
.Lix_two:
    mov [rsp+16],rcx
    call .Lix_expr
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rsi,[rsp+16]
    call .Lix_expr
    test rax,rax
    jz .Lix_expr_fail
    mov rdi,[rsp+24]
    mov rsi,rax
    cmp dword ptr [rsp+8],IX_APP
    jne .Lix_mk_binder
    call lean_expr_mk_app
    jmp .Lix_expr_done
.Lix_mk_binder:
    mov rdx,rax
    mov rsi,rdi
    mov edi,1
    xor ecx,ecx
    cmp dword ptr [rsp+8],IX_PI
    je .Lix_mk_pi
    call lean_expr_mk_lambda
    jmp .Lix_expr_done
.Lix_mk_pi:
    call lean_expr_mk_forall
    jmp .Lix_expr_done
.Lix_expr_fail:
    mov rdi,[rsp+24]
    call lean_dec
    xor eax,eax
.Lix_expr_done:
    add rsp,40
    ret

# Input RDI: mapped ConstantInfo. RBP names the request, including caller
# levels reified before switching views. Return a borrowed canonical symbol.
.Lindexed_symbol:
    push rbx
    push r12
    push r13
    sub rsp,XI_FRAME
    mov r13,rsp
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VAL],rax
    mov [r13+XI_CV],rdx
    mov rcx,[rdx+8]
    mov [r13+XI_REQ],rcx
    cmp qword ptr [rbp+NARGS],1
    jb .Lix_bad
    mov rcx,[rbp+ARGS]
    mov [r13+XI_U],rcx
    mov qword ptr [r13+XI_V],1
    mov qword ptr [r13+XI_VLABEL],0
    cmp qword ptr [rbp+RESULT_KIND],7
    je .Lix_rec_request
    cmp qword ptr [rbp+NARGS],1
    jne .Lix_bad
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lix_inductive
    mov rsi,[rax+16]
    jmp .Lix_find_ind
.Lix_rec_request:
    cmp qword ptr [rbp+NARGS],2
    jne .Lix_bad
    mov [r13+XI_V],rcx
    mov rcx,[rbp+ARGS+8]
    mov [r13+XI_U],rcx
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov rsi,rax
.Lix_find_ind:
    mov [r13+XI_PARENT],rsi
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],5
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[rdx+8]
    cmp rcx,[r13+XI_PARENT]
    jne .Lix_bad
.Lix_inductive:
    mov [r13+XI_IND],rax
    mov [r13+XI_IND_CV],rdx
    mov rcx,[rdx+8]
    mov [r13+XI_PARENT],rcx
    lea r12,[rip+.Lfamilies+8]
    mov rbx,[rip+.Lfamilies]
.Lix_find:
    test rbx,rbx
    jz .Lix_new
    cmp [r12+IX_VIEW],r14
    jne .Lix_next
    mov rcx,[r13+XI_PARENT]
    cmp [r12+IX_NAME],rcx
    jne .Lix_next
    mov rdi,[r12+IX_LEVEL]
    mov rsi,[r13+XI_U]
    call asm_core_same_level
    test eax,eax
    jnz .Lix_select
.Lix_next:
    add r12,IX_BYTES
    dec rbx
    jmp .Lix_find
.Lix_new:
    cmp qword ptr [rip+.Lfamilies],IX_LIMIT
    jae .Lix_bad
    mov [r12+IX_VIEW],r14
    mov rcx,[r13+XI_PARENT]
    mov [r12+IX_NAME],rcx
    mov rcx,[r13+XI_U]
    mov [r12+IX_LEVEL],rcx
    mov rbx,[r13+XI_IND]
    cmp qword ptr [rbx+16],5          # 2 parameters
    jne .Lix_bad
    cmp qword ptr [rbx+24],3          # 1 index
    jne .Lix_bad
    cmp qword ptr [rbx+48],1          # no nested inductives
    jne .Lix_bad
    cmp word ptr [rbx+56],0           # non-recursive, safe
    jne .Lix_bad
    cmp byte ptr [rbx+58],0
    jne .Lix_bad
.ifdef CACHE_V5
    cmp dword ptr [rbx+59],0x01000001  # K, no projections or eta, large elimination
    jne .Lix_bad
.endif
    mov rsi,[rbx+32]
    call .Lsingleton_ptr
    cmp rax,[r12+IX_NAME]
    jne .Lix_bad
    mov rsi,[rbx+40]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_CONAME],rax
    mov rbx,[r13+XI_IND_CV]
    mov rsi,[rbx+16]
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rsi,[rbx+24]
    lea rbx,[rip+.Lix_type]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_TYPE],rax

    mov rsi,[r12+IX_CONAME]
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],6
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[r12+IX_NAME]
    cmp [rax+16],rcx
    jne .Lix_bad
    cmp qword ptr [rax+24],1          # constructor 0
    jne .Lix_bad
    cmp qword ptr [rax+32],5          # 2 parameters
    jne .Lix_bad
    cmp qword ptr [rax+40],1          # 0 fields
    jne .Lix_bad
    cmp byte ptr [rax+48],0
    jne .Lix_bad
    mov rcx,[r12+IX_CONAME]
    cmp [rdx+8],rcx
    jne .Lix_bad
    mov rbx,rdx
    mov rsi,[rdx+16]
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rsi,[rbx+24]
    lea rbx,[rip+.Lix_ctor]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_CTOR],rax
    inc qword ptr [rip+.Lfamilies]
.Lix_select:
    cmp qword ptr [rbp+RESULT_KIND],7
    je .Lix_rec
    mov rax,[r12+IX_TYPE]
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lix_done
    mov rcx,[r13+XI_REQ]
    cmp rcx,[r12+IX_CONAME]
    jne .Lix_bad
    mov rax,[r12+IX_CTOR]
    jmp .Lix_done

# The elimination rule is registered separately for each motive universe.
.Lix_rec:
    lea rbx,[rip+.Lrules+8]
    mov rdx,[rip+.Lrules]
    shl rdx,5
    add rdx,rbx
    mov [r13+XI_RULE],rdx
.Lix_j_find:
    cmp rbx,[r13+XI_RULE]
    je .Lix_j_new
    cmp [rbx+J_FAMILY],r12
    jne .Lix_j_next
    mov rcx,[r13+XI_REQ]
    cmp [rbx+J_NAME],rcx
    jne .Lix_j_next
    mov rdi,[rbx+J_LEVEL]
    mov rsi,[r13+XI_V]
    call asm_core_same_level
    test eax,eax
    mov rax,[rbx+J_FN]
    jnz .Lix_done
.Lix_j_next:
    add rbx,J_BYTES
    jmp .Lix_j_find
.Lix_j_new:
    cmp qword ptr [rip+.Lrules],J_LIMIT
    jae .Lix_bad
    mov rbx,[r13+XI_VAL]
    cmp qword ptr [rbx+24],5          # 2 parameters
    jne .Lix_bad
    cmp qword ptr [rbx+32],3          # 1 index
    jne .Lix_bad
    cmp qword ptr [rbx+40],3          # 1 motive
    jne .Lix_bad
    cmp qword ptr [rbx+48],3          # 1 minor
    jne .Lix_bad
    cmp word ptr [rbx+64],1           # K-like recursor, safe
    jne .Lix_bad

    mov rax,[r13+XI_CV]
    mov rsi,[rax+16]
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp word ptr [rax+6],0x0102
    jne .Lix_bad
    mov rbx,[rax+16]
    mov rsi,[rax+8]
    call .Lix_name
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VLABEL],rax
    mov rsi,rbx
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    cmp rax,[r13+XI_VLABEL]
    je .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rax,[r13+XI_VAL]
    mov rsi,[rax+56]
    call .Lsingleton_ptr                     # singleton List RecursorRule
    test rax,rax
    jz .Lix_bad
    mov rsi,rax
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp word ptr [rax+6],3
    jne .Lix_bad
    mov rcx,[r12+IX_CONAME]
    cmp [rax+8],rcx
    jne .Lix_bad
    cmp qword ptr [rax+16],1          # no constructor fields
    jne .Lix_bad
    mov rsi,[rax+24]
    lea rbx,[rip+.Lix_rhs]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lix_elim]
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov rbx,[r13+XI_RULE]
    mov [rbx+J_FN],rax
    mov [rbx+J_FAMILY],r12
    mov rcx,[r13+XI_REQ]
    mov [rbx+J_NAME],rcx
    mov rcx,[r13+XI_V]
    mov [rbx+J_LEVEL],rcx
    inc qword ptr [rip+.Lrules]
    jmp .Lix_done
.Lix_bad:
    xor eax,eax
.Lix_done:
    add rsp,XI_FRAME
    pop r13
    pop r12
    pop rbx
    ret
