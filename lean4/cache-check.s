# SPDX-License-Identifier: Apache-2.0
# Verify a single closed proof and its local theorem dependencies directly from Lean 4.19's
# compacted representation. No cached pointer or Expr.Data is trusted by
# the native kernel: reify every supported constructor into owned objects.
.intel_syntax noprefix
.include "olean_layout.inc"
.bss
.balign 8
.Limage: .skip 16
.Lview: .skip VIEW_BYTES
# rbp points to the current declaration. Its first 32 bytes are an
# olean reader result. The level arguments are owned by the caller frame
# during the reference check. Parameter IDs are serialized Name pointers.
.equ PARENT,RESULT_BYTES
.equ ARITY,40
.equ SPECIALIZE,48
.equ NARGS,56
.equ PARAMS,64
.equ ARGS,PARAMS+64*8
.equ FRAME_SIZE,ARGS+64*8
.equ MAX_ENV,512
.Lroot: .skip FRAME_SIZE
.Lnenv: .skip 8
.Lenv: .skip MAX_ENV*16
.Lscans: .skip 8
.Lname_space: .skip 4096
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
    lea rbp,[rip+.Lroot]
    mov rdx,rbp
    call mathlib_olean_lookup
    test eax,eax
    js .Lbad
    jz .Lmissing
    mov r15d,65536                  # shared by root, dependencies and levels
    mov qword ptr [rip+.Lscans],16777216
    call .Lverify
    mov ebx,edx
    test rax,rax
    jz .Lcleanup
    mov rdi,rax
    call lean_dec
.Lcleanup:
    lea r12,[rip+.Lenv]
.Lpop:
    mov rax,[rip+.Lnenv]
    test rax,rax
    jz .Lclean
    dec rax
    mov [rip+.Lnenv],rax
    shl rax,4
    lea r13,[r12+rax]
    mov rdi,[r13]
    call lean_dec
    mov rdi,[r13+8]
    call lean_dec
    jmp .Lpop
.Lclean:
    call asm_live_objects
    test rax,rax
    jnz .Linternal
    cmp ebx,1
    je .Lunknown
    cmp ebx,2
    je .Lrejected
    xor edi,edi
    jmp .Lexit

# All published entries own both objects until process cleanup. A reference
# can become visible only after checking its closed type and proof.
.Lcheck:
    lea rdx,[rip+.Lenv]
    mov rcx,[rip+.Lnenv]
    jmp asm_core_check_env

# Check a declaration under rbp, returning an owned type or null.
# EDX = 0 success, 1 unsupported, 2 rejected. Caller saves rbx/r12/r13.
.Lverify:
    sub rsp,8
    cmp qword ptr [rbp+RESULT_KIND],2
    jne .Lunsupported
    # Resolve the declared universe parameter list. Compacted pointer
    # identity names a rigid parameter within this one module only.
    mov rax,[rbp+RESULT_RECORD]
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
    lea r12,[rbp+PARAMS]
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
    mov [rbp+ARITY],rbx
    cmp qword ptr [rbp+PARENT],0
    je .Lpair
    cmp [rbp+NARGS],rbx
    jne .Lunsupported
.Lpair:
    mov rdi,[rbp+RESULT_TYPE]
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
    call .Lcheck
    mov ebx,eax
    mov rdi,r13
    call lean_dec
    test ebx,ebx
    jz .Lreject_type
    mov rdi,[rbp+RESULT_PROOF]
    add rdi,[r14+VIEW_BASE]
    jc .Lbad
    mov esi,256
    call .Lexpression
    test rax,rax
    jz .Lunsupported_proof
    mov r13,rax
    mov rdi,rax
    mov rsi,r12
    call .Lcheck
    mov ebx,eax
    mov rdi,r13
    call lean_dec
    test ebx,ebx
    jz .Lreject_type
    mov rax,r12
    xor edx,edx
    add rsp,8
    ret
.Lreject_type:
    mov rdi,r12
    call lean_dec
    xor eax,eax
    mov edx,2
    add rsp,8
    ret
.Lunsupported_proof:
    mov rdi,r12
    call lean_dec
.Lunsupported:
    xor eax,eax
    mov edx,1
    add rsp,8
    ret

# Resolve a constant in this module by its compacted Name pointer. A
# ModuleData array is hash-ordered, so check the active path for cycles
# instead of comparing ordinals. Reject duplicate matches and imports.
# RDI = checked const node, ESI = remaining depth for the argument levels.
.Lreference:
    push rbx
    push r12
    push r13
    push rbp
    sub rsp,FRAME_SIZE+8
    mov [rsp+PARENT],rbp
    mov qword ptr [rsp+NARGS],0
    mov qword ptr [rsp+SPECIALIZE],0
    mov r13,[rdi+16]
    mov r12d,esi
    # Check the entire compacted Name chain, including prefix and string
    # bounds. Pointer equality alone cannot validate a forged common name.
    mov rbx,[rdi+8]
    cmp rbx,1
    je .Lref_fail
    mov rdi,r14
    mov rsi,rbx
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lref_fail
    mov rdx,rbx
    mov r8,[r14+VIEW_NAMES]
    mov rcx,[r14+VIEW_COUNT]
    sub [rip+.Lscans],rcx
    jc .Lref_fail
    mov rsi,-1
.Lscan:
    test rcx,rcx
    jz .Lscanned
    dec rcx
    cmp [r8+rcx*8],rdx
    jne .Lscan
    cmp rsi,-1
    jne .Lref_fail
    mov rsi,rcx
    jmp .Lscan
.Lscanned:
    cmp rsi,-1
    je .Lref_fail
    mov rdi,r14
    mov rdx,rsp
    call mathlib_olean_record
    cmp eax,1
    jne .Lref_fail
    cmp qword ptr [rsp+RESULT_KIND],2
    jne .Lref_fail
    mov rax,[rsp+RESULT_RECORD]
    mov rdx,rbp
    mov ecx,32
.Lancestor:
    dec ecx
    jz .Lref_fail
    cmp rax,[rdx+RESULT_RECORD]
    je .Lref_fail
    mov rdx,[rdx+PARENT]
    test rdx,rdx
    jnz .Lancestor

    # Arguments belong to the caller. Keep rbp on the parent while
    # decoding even when caller and callee use identical parameter names.
.Larg:
    cmp r13,1
    je .Largs_done
    cmp qword ptr [rsp+NARGS],64
    jae .Lref_fail
    mov rdi,r14
    mov rsi,r13
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lref_fail
    cmp word ptr [rax+6],0x0102
    jne .Lref_fail
    mov r13,[rax+16]
    mov rdi,[rax+8]
    mov esi,r12d
    call .Llevel
    test rax,rax
    jz .Lref_fail
    mov rcx,[rsp+NARGS]
    mov [rsp+ARGS+rcx*8],rax
    inc qword ptr [rsp+NARGS]
    jmp .Larg

.Largs_done:
    mov rbp,rsp
    call .Lverify                     # rigid parameters, no specialization
    test rax,rax
    jz .Lref_fail
    cmp qword ptr [rbp+NARGS],0
    je .Lpublish
    mov rdi,rax
    call lean_dec
    mov qword ptr [rbp+SPECIALIZE],1
    call .Lverify                     # recheck at the precise caller levels
    test rax,rax
    jz .Lref_fail
.Lpublish:
    mov r12,rax
    mov rbx,[rip+.Lnenv]
    cmp rbx,MAX_ENV
    jae .Lfull
    # Fresh internal Name.num identity for this already-specialized proof.
    # The kernel requires exact object identity, never a hash or name match.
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
    mov r13,rax
    mov rdi,rax
    call lean_inc
    jmp .Lref_cleanup
.Lfull:
    mov rdi,r12
    call lean_dec
.Lref_fail:
    xor r13d,r13d
.Lref_cleanup:
    mov rbx,[rsp+NARGS]
.Lunarg:
    test rbx,rbx
    jz .Lref_done
    dec rbx
    mov rdi,[rsp+ARGS+rbx*8]
    call lean_dec
    jmp .Lunarg
.Lref_done:
    mov rax,r13
    add rsp,FRAME_SIZE+8
    pop rbp
    pop r13
    pop r12
    pop rbx
    ret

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
    lea rsi,[rbp+PARAMS]
    xor ecx,ecx
.Lsearch:
    cmp rcx,[rbp+ARITY]
    jae .Lfailure
    cmp rdx,[rsi+rcx*8]
    je .Lfound_param
    inc ecx
    jmp .Lsearch
.Lfound_param:
    cmp qword ptr [rbp+SPECIALIZE],0
    je .Lrigid
    mov rdi,[rbp+ARGS+rcx*8]
    mov [rsp+48],rdi
    call lean_inc
    mov rax,[rsp+48]
    jmp .Lreturn
.Lrigid:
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
    cmp ecx,4
    je .Lconst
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
.Lconst:
    validate 2,32
    mov rdi,rax
    mov esi,[rsp+8]
    call .Lreference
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
