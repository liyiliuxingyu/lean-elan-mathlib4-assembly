# SPDX-License-Identifier: Apache-2.0
# Verify a single closed, constant-free proof directly from Lean 4.19's
# compacted representation. No cached pointer or Expr.Data is trusted by
# the native kernel: reify every supported constructor into owned objects.
.intel_syntax noprefix
.include "olean_layout.inc"
.bss
.balign 8
.Limage: .skip 16
.Lview: .skip VIEW_BYTES
.Lrecord: .skip RESULT_BYTES
.Lparams: .skip 64*8
.Lnparams: .skip 8
.text
.globl _start
_start:
    cmp qword ptr [rsp],3
    jne .Lusage
    mov rdi,[rsp+16]
    lea rsi,[rip+.Limage]
    lea rdx,[rip+.Limage+8]
    call mathlib_ltar_map
    test eax,eax
    jnz .Lbad
    mov rdi,[rip+.Limage]
    mov rsi,[rip+.Limage+8]
    lea r14,[rip+.Lview]
    mov rdx,r14
    cmp dword ptr [rdi],0x61656c6f
    jne .Lcompressed
    call mathlib_olean_parse
    cmp eax,1
    jne .Lbad
    jmp .Llookup
.Lcompressed:
    call mathlib_ltar_open_view
    test eax,eax
    jnz .Lbad
.Llookup:
    mov rdi,r14
    mov rsi,[rsp+24]
    lea rdx,[rip+.Lrecord]
    call mathlib_olean_lookup
    test eax,eax
    js .Lbad
    jz .Lmissing
    cmp qword ptr [rip+.Lrecord+RESULT_KIND],2
    jne .Lunsupported

    # Resolve the declared universe parameter list. Compacted pointer
    # identity names a rigid parameter within this one module only.
    mov rax,[rip+.Lrecord+RESULT_RECORD]
    add rax,[r14+VIEW_MAPPING]
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    mov rsi,[rax+16]
    lea r12,[rip+.Lparams]
    xor ebx,ebx
.Llist:
    cmp rsi,1
    je .Llisted
    cmp ebx,64
    jae .Lunsupported
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    cmp word ptr [rax+6],0x0102
    jne .Lbad
    mov r13,[rax+16]
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    cmp byte ptr [rax+6],2
    jne .Lbad
    movzx ecx,byte ptr [rax+7]
    dec ecx
    cmp ecx,1
    ja .Lbad
    xor ecx,ecx
.Ldup:
    cmp ecx,ebx
    je .Ladd_param
    cmp [r12+rcx*8],rsi
    je .Lbad
    inc ecx
    jmp .Ldup
.Ladd_param:
    mov [r12+rbx*8],rsi
    inc ebx
    mov rsi,r13
    jmp .Llist
.Llisted:
    mov [rip+.Lnparams],rbx
    mov r15d,65536                     # expanded nodes per type/proof pair
    mov rdi,[rip+.Lrecord+RESULT_TYPE]
    add rdi,[r14+VIEW_BASE]
    jc .Lbad
    mov esi,256
    call .Lexpression
    test rax,rax
    jz .Lunsupported
    mov r12,rax
    mov edi,1
    call lean_expr_mk_sort             # the declared type must be in Prop
    mov r13,rax
    mov rdi,r12
    mov rsi,rax
    call asm_core_check
    mov ebx,eax
    mov rdi,r13
    call lean_dec
    test ebx,ebx
    jz .Lreject_type
    mov rdi,[rip+.Lrecord+RESULT_PROOF]
    add rdi,[r14+VIEW_BASE]
    jc .Lbad
    mov esi,256
    call .Lexpression
    test rax,rax
    jz .Lunsupported_proof
    mov r13,rax
    mov rdi,rax
    mov rsi,r12
    call asm_core_check
    mov ebx,eax
    mov rdi,r13
    call lean_dec
.Lreject_type:
    mov rdi,r12
    call lean_dec
    call asm_live_objects
    test rax,rax
    jnz .Linternal
    test ebx,ebx
    jz .Lrejected
    xor edi,edi
    jmp .Lexit
.Lunsupported_proof:
    mov rdi,r12
    call lean_dec
    jmp .Lunsupported

# Serialized pointer in RDI, depth remaining in ESI. Every edge is checked
# against the physical module, including edges that revisit an ancestor.
# Frame: source, depth, tag, three owned children, address and parameter ordinal.
.macro frame
    test esi,esi
    jz .Lnull
    test r15d,r15d
    jz .Lnull
    dec r15d
    sub rsp,56
    mov [rsp],rdi
    dec esi
    mov [rsp+8],esi
    mov qword ptr [rsp+16],1
    mov qword ptr [rsp+24],1
    mov qword ptr [rsp+32],1
    mov rsi,rdi
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lfailure
    movzx ecx,byte ptr [rax+7]
    mov [rsp+12],ecx
.endm
.macro validate fields,bytes
    cmp byte ptr [rax+6],\fields
    jne .Lfailure
    mov rdi,r14
    mov rsi,[rsp]
    mov edx,\bytes
    call mathlib_olean_object
    test rax,rax
    jz .Lfailure
    mov [rsp+40],rax
.endm
.macro decode offset,slot,visit=.Lexpression
    mov rax,[rsp+40]
    mov rdi,[rax+\offset]
    mov esi,[rsp+8]
    call \visit
    test rax,rax
    jz .Lfailure
    mov [rsp+\slot],rax
.endm

.Llevel:
    cmp rdi,1
    jne .Llevel_node
    mov eax,1
    ret
.Llevel_node:
    frame
    cmp ecx,4
    je .Lparam
    cmp ecx,1
    je .Lsucc
    cmp ecx,2
    jb .Lfailure
    cmp ecx,3
    ja .Lfailure
    validate 2,32
    decode 8,16,.Llevel
    decode 16,24,.Llevel
    mov rdi,[rsp+16]
    mov rsi,[rsp+24]
    cmp dword ptr [rsp+12],2
    jne .Limax
    call lean_level_mk_max
    jmp .Lreturn
.Limax:
    call lean_level_mk_imax
    jmp .Lreturn
.Lparam:
    validate 1,24
    mov rdx,[rax+8]
    lea rsi,[rip+.Lparams]
    xor ecx,ecx
.Lsearch:
    cmp rcx,[rip+.Lnparams]
    jae .Lfailure
    cmp rdx,[rsi+rcx*8]
    je .Lfound_param
    inc ecx
    jmp .Lsearch
.Lfound_param:
    # Rename by position, with fresh, owned Name.num objects.
    inc ecx
    mov [rsp+48],rcx
    mov edi,2
    mov esi,2
    mov edx,8
    call lean_alloc_ctor
    mov qword ptr [rax+8],1
    mov rsi,[rsp+48]
    lea rcx,[rsi+rsi+1]
    mov [rax+16],rcx
    mov [rsp+40],rax
    mov edi,1723
    call lean_uint64_mix_hash
    mov rdi,[rsp+40]
    mov [rdi+24],rax
    call lean_level_mk_param
    jmp .Lreturn
.Lsucc:
    validate 1,24
    decode 8,16,.Llevel
    mov rdi,rax
    call lean_level_mk_succ
    jmp .Lreturn

.Lexpression:
    frame
    test ecx,ecx
    jz .Lbvar
    cmp ecx,3
    je .Lsort
    cmp ecx,5
    je .Lapp
    cmp ecx,6
    je .Lbinder
    cmp ecx,7
    je .Lbinder
    cmp ecx,8
    je .Llet
    cmp ecx,10
    jne .Lfailure
    validate 2,32
    cmp qword ptr [rax+8],1            # only empty metadata
    jne .Lfailure
    decode 16,16
    mov rsi,rax
    mov edi,1
    call lean_expr_mk_mdata
    jmp .Lreturn
.Lbvar:
    validate 1,24
    mov rdi,[rax+8]
    test dil,1
    jz .Lfailure
    cmp rdi,0x1fffff
    jae .Lfailure
    call lean_expr_mk_bvar
    jmp .Lreturn
.Lsort:
    validate 1,24
    decode 8,16,.Llevel
    mov rdi,rax
    call lean_expr_mk_sort
    jmp .Lreturn
.Lapp:
    validate 2,32
    decode 8,16
    decode 16,24
    mov rdi,[rsp+16]
    mov rsi,rax
    call lean_expr_mk_app
    jmp .Lreturn
.Lbinder:
    validate 3,48
    decode 16,16
    decode 24,24
    mov rax,[rsp+40]
    movzx ecx,byte ptr [rax+40]
    cmp ecx,3
    ja .Lfailure
    mov edi,1                          # binder names are alpha irrelevant
    mov rsi,[rsp+16]
    mov rdx,[rsp+24]
    cmp dword ptr [rsp+12],6
    jne .Lforall
    call lean_expr_mk_lambda
    jmp .Lreturn
.Lforall:
    call lean_expr_mk_forall
    jmp .Lreturn
.Llet:
    validate 4,56
    decode 16,16
    decode 24,24
    decode 32,32
    mov rax,[rsp+40]
    movzx r8d,byte ptr [rax+48]
    cmp r8d,1
    ja .Lfailure
    mov edi,1
    mov rsi,[rsp+16]
    mov rdx,[rsp+24]
    mov rcx,[rsp+32]
    call l_Lean_mkLet
.Lreturn:
    add rsp,56
    ret
.Lfailure:
    mov rdi,[rsp+16]
    call lean_dec
    mov rdi,[rsp+24]
    call lean_dec
    mov rdi,[rsp+32]
    call lean_dec
    add rsp,56
.Lnull:
    xor eax,eax
    ret

.macro message label,status,content
\label:
    .pushsection .rodata
.Lmessage\@: .ascii "\content\n"
    .set .Lsize\@, .-.Lmessage\@
    .popsection
    mov r8d,\status
    lea rsi,[rip+.Lmessage\@]
    mov edx,.Lsize\@
    jmp .Lreport
.endm
.Lunsupported:
    call asm_live_objects
    test rax,rax
    jnz .Linternal
    jmp .Lunknown
message .Lunknown,1,"lean-cache-check: unsupported or malformed term"
message .Lusage,2,"usage: lean-cache-check FILE.olean|FILE.ltar THEOREM"
message .Lbad,2,"lean-cache-check: bad input or incompatible Lean version"
message .Lmissing,1,"lean-cache-check: declaration not found"
message .Lrejected,1,"lean-cache-check: type or proof rejected by core"
message .Linternal,3,"lean-cache-check: ownership error"
.Lreport:
    mov edi,2
    mov eax,1
    syscall
    mov edi,r8d
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
