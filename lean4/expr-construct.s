# SPDX-License-Identifier: Apache-2.0
# Lean 4.19.0, Lean/Expr.lean computed fields and native constructors.
# All constructor arguments are owned. Only the result owns them on return.
.intel_syntax noprefix
.section .rodata
.Lbadidx: .asciz "Expr.bvar: looseBVarRange exceeds 20 bits"
.text

# Fixed frame: four owned fields, header, trailing scalar, computed data,
# temporary word and list cursor. No call spills the caller's stack.
.macro begin_node name, tag, count, extra=0
.globl lean_expr_mk_\name
.type lean_expr_mk_\name,@function
lean_expr_mk_\name:
    sub rsp,72
    mov [rsp],rdi
.if \count >= 2
    mov [rsp+8],rsi
.endif
.if \count >= 3
    mov [rsp+16],rdx
.endif
.if \count >= 4
    mov [rsp+24],rcx
.endif
    movabs rax, ((\tag)<<56) | ((\count)<<48) | ((16+8*(\count+\extra))<<32) | 1
    mov [rsp+32],rax
    mov qword ptr [rsp+48],0
.endm
.macro end_node name
.size lean_expr_mk_\name,.-lean_expr_mk_\name
.endm
.macro name_hash out, obj
    mov \out,1723
    test \obj,1
    jnz .Lanon\@
    mov \out,[\obj+24]
.Lanon\@:
.endm
.macro nat_low out, obj
    mov \out,\obj
    shr \out,1
    jc .Lsmall\@
    mov \out,[\obj+16]
    mov \out,[\out]
.Lsmall\@:
.endm
.macro data dest, obj
    movzx eax,byte ptr [\obj+6]
    mov \dest,[\obj+rax*8+8]
.endm
.globl lean_expr_data
.type lean_expr_data,@function
lean_expr_data:
    data rax,rdi
    ret
.size lean_expr_data,.-lean_expr_data

begin_node bvar,0,1
    test dil,1
    jz .Lrange
    shr rdi,1
    cmp rdi,0xfffff
    jae .Lrange
    lea rax,[rdi+1]
    shl rax,44
    mov [rsp+48],rax
    mov rsi,rdi
    mov edi,7
    jmp .Lmix
.Lrange:
    lea rdi,[rip+.Lbadidx]
    call lean_internal_panic@PLT
    ud2
end_node bvar

.macro mk_id name,tag,seed,flag
begin_node \name,\tag,1
    bts qword ptr [rsp+48],\flag
    name_hash rsi,rdi
    xor edi,edi                         # derived Hashable for the ID wrapper
    call lean_uint64_mix_hash@PLT
    mov rsi,rax
    mov edi,\seed
    jmp .Lmix
end_node \name
.endm
mk_id fvar,1,13,40
mk_id mvar,2,17,41

begin_node sort,3,1
    mov esi,2221
    test dil,1
    jnz .Lsort_mix
    # Hash, hasMVar and hasParam each materialize one Level.Data box
    # upstream. Level.zero reuses its persistent data.
    call lean_inc_heartbeat@PLT
    call lean_inc_heartbeat@PLT
    call lean_inc_heartbeat@PLT
    mov rdi,[rsp]
    data rsi,rdi
    mov rax,rsi
    shr rax,32
    and eax,3
    shl rax,42
    mov [rsp+48],rax
    mov esi,esi
.Lsort_mix:
    mov edi,11
    jmp .Lmix
end_node sort

begin_node const,4,2
    mov [rsp+64],rsi
    mov qword ptr [rsp+56],7           # Hashable List starts at 7
.Llevel:
    mov rdx,[rsp+64]
    test dl,1
    jnz .Lconst_mix
    mov rcx,[rdx+16]
    mov [rsp+64],rcx
    mov rdi,[rdx+8]
    mov esi,2221
    test dil,1
    jnz .Llevel_mix
    # Fuse the hash fold and two short-circuiting List.any passes.
    # Only charge for predicate calls before each predicate's first hit.
    mov [rsp+40],rdi
    call lean_inc_heartbeat@PLT
    test byte ptr [rsp+53],4
    jnz .Lseen_mvar
    call lean_inc_heartbeat@PLT
.Lseen_mvar:
    test byte ptr [rsp+53],8
    jnz .Lseen_param
    call lean_inc_heartbeat@PLT
.Lseen_param:
    mov rdi,[rsp+40]
    data rsi,rdi
    mov rax,rsi
    shr rax,32
    and eax,3
    shl eax,2
    or [rsp+53],al
    mov esi,esi
.Llevel_mix:
    mov rdi,[rsp+56]
    call lean_uint64_mix_hash@PLT
    mov [rsp+56],rax
    jmp .Llevel
.Lconst_mix:
    mov rcx,[rsp]
    name_hash rdi,rcx
    mov rsi,[rsp+56]
    call lean_uint64_mix_hash@PLT
    mov rsi,rax
    mov edi,5
    jmp .Lmix
end_node const

# r8d = maximum child depth, r9 = joined flags, r10d = maximum loose
# variable range. A binder closes a variable only in its body.
.macro first
    xor r8d,r8d
    xor r9d,r9d
    xor r10d,r10d
.endm
.macro child reg,bind=0
    or r9,\reg
    mov rax,\reg
    shr rax,32
    movzx r11d,al
    cmp r8d,r11d
    cmovb r8d,r11d
    shr eax,12
.if \bind
    cmp eax,1
    adc eax,-1
.endif
    cmp r10d,eax
    cmovb r10d,eax
.endm
.macro pack
    inc r8d
    mov [rsp+56],r8d                   # unsaturated depth is the hash seed
    mov eax,255
    cmp r8d,eax
    cmova r8d,eax
    shr r9,40
    and r9d,15
    shl r9,40
    shl r10,44
    shl r8,32
    or r9,r10
    or r9,r8
    mov [rsp+48],r9
.endm

begin_node app,5,2
    data rdi,rdi
    data rsi,rsi
    first
    child rdi
    child rsi
    pack
    # Unlike binders, App hashes the entire pair of packed words directly.
    call lean_uint64_mix_hash@PLT
    mov [rsp+48],eax
    jmp .Lallocate
end_node app

.macro binder name,tag
begin_node \name,\tag,3,1
    movzx eax,cl
    mov [rsp+40],rax
    data rdi,rsi
    data rsi,rdx
    first
    child rdi
    child rsi,1
    pack
    mov edi,edi
    mov esi,esi
    call lean_uint64_mix_hash@PLT
    jmp .Ldepth_mix
end_node \name
.endm
binder lambda,6
binder forall,7

.globl lean_expr_mk_let
.type lean_expr_mk_let,@function
lean_expr_mk_let:
    xor r8d,r8d                        # kernel mkLet always clears nonDep
    jmp l_Lean_mkLet
.size lean_expr_mk_let,.-lean_expr_mk_let
.globl l_Lean_mkLet
.type l_Lean_mkLet,@function
l_Lean_mkLet:
    sub rsp,72
    mov [rsp],rdi
    mov [rsp+8],rsi
    mov [rsp+16],rdx
    mov [rsp+24],rcx
    movabs rax,0x0804003800000001
    mov [rsp+32],rax
    movzx eax,r8b
    mov [rsp+40],rax
    data rdx,rdx
    data rcx,rcx
    data rdi,rsi
    first
    child rdi
    child rdx
    child rcx,1
    pack
    mov [rsp+60],edi
    mov edi,edx
    mov esi,ecx
    call lean_uint64_mix_hash@PLT
    mov edi,[rsp+60]
    mov rsi,rax
    call lean_uint64_mix_hash@PLT
    jmp .Ldepth_mix
.size l_Lean_mkLet,.-l_Lean_mkLet

begin_node lit,9,1
    mov rdx,[rdi+8]
    cmp byte ptr [rdi+7],0
    jne .Lstring
    nat_low rsi,rdx
    jmp .Llit_mix
.Lstring:
    mov rdi,[rdx+8]
    dec rdi                             # omit only the terminating NUL
    lea rsi,[rdx+32]
    mov edx,11
    call _ZN4lean8hash_strEmPKhm@PLT
    mov rsi,rax
.Llit_mix:
    mov edi,3
    jmp .Lmix
end_node lit

begin_node mdata,10,2
    data rdx,rsi
    first
    child rdx
    pack
    mov eax,edx
    jmp .Ldepth_mix
end_node mdata

begin_node proj,11,3
    data rdx,rdx
    first
    child rdx
    pack
    nat_low rdi,rsi
    mov esi,edx
    call lean_uint64_mix_hash@PLT
    mov rcx,[rsp]
    name_hash rdi,rcx
    mov rsi,rax
    call lean_uint64_mix_hash@PLT
    jmp .Ldepth_mix
end_node proj

.Ldepth_mix:
    mov edi,[rsp+56]
    mov rsi,rax
.Lmix:
    call lean_uint64_mix_hash@PLT
    mov [rsp+48],eax
    call lean_inc_heartbeat@PLT         # elided Expr.mkData box
.Lallocate:
    call lean_inc_heartbeat@PLT
    movzx edi,word ptr [rsp+36]
    call lean_alloc_object@PLT
    mov rdx,[rsp+32]
    mov [rax],rdx
    movzx ecx,byte ptr [rsp+38]
    xor edx,edx
.Lcopy:
    mov rsi,[rsp+rdx*8]
    mov [rax+rdx*8+8],rsi
    inc edx
    cmp edx,ecx
    jb .Lcopy
    mov rsi,[rsp+48]
    mov [rax+rcx*8+8],rsi
    movzx edx,byte ptr [rsp+39]
    sub edx,6
    cmp edx,2
    ja .Ldone
    mov rsi,[rsp+40]                    # clear alignment padding as lean.h does
    mov [rax+rcx*8+16],rsi
.Ldone:
    add rsp,72
    ret
.section .note.GNU-stack,"",@progbits
