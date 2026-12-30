# SPDX-License-Identifier: Apache-2.0
# Optional, explicitly conditional validation of proof terms using propext.
# Only this closed axiom is admitted. Check the serialized telescope before
# reification, then match the two independently validated family descriptors.
# The key is borrowed from this root's environment. Never share a permission
# or a success verdict between roots.
.section .rodata
.Lpx_text: .ascii "propext"
.Lpx_iff: .ascii "Iff"
.Lpx_eq: .ascii "Eq"
.bss
.balign 8
.Lpx_symbol: .skip 8
.Lpx_view: .skip 8
.Lpx_decl: .skip 8
.Lpx_busy: .skip 8
.text

.macro px_object size,layout
    mov rdi,r14
    mov edx,\size
    call mathlib_olean_object
    test rax,rax
    jz .Lpx_bad
    cmp word ptr [rax+4],\size
    jne .Lpx_bad
    cmp word ptr [rax+6],\layout
    jne .Lpx_bad
.endm

# A single string component, including exact byte length and anonymous prefix.
.macro px_name label,n
    mov rbx,rsi
    px_object 32,0x0102
    cmp qword ptr [rax+8],1
    jne .Lpx_bad
    mov rdi,r14
    mov rsi,rbx
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    cmp eax,\n
    jne .Lpx_bad
    lea rsi,[rip+.Lname_space]
    lea rdi,[rip+\label]
    mov ecx,\n
    repe cmpsb
    jne .Lpx_bad
.endm

.macro px_pi info
    mov rsi,r12
    px_object 41,0x0703
    cmp byte ptr [rax+40],\info
    jne .Lpx_bad
    mov r12,[rax+24]
    mov rsi,[rax+16]
.endm
.macro px_prop
    px_object 24,0x0301
    cmp qword ptr [rax+8],1
    jne .Lpx_bad
.endm
.macro px_app
    mov rsi,r13
    px_object 32,0x0502
    mov r13,[rax+8]
    mov rsi,[rax+16]
.endm
.macro px_arg n
    px_app
    px_object 24,0x0001
    cmp qword ptr [rax+8],2*\n+1
    jne .Lpx_bad
.endm

# Enter from .Lreference with an ordinary, fully resolved kind-0 declaration.
# An axiom can never stand for data, a projection, a constructor or a root.
.Lpx_request:
    cmp byte ptr [rip+.Lpx_enabled],0
    je .Lref_fail
    cmp r13,1
    jne .Lref_fail
    cmp qword ptr [rsp+NARGS],0
    jne .Lref_fail
    cmp qword ptr [rip+.Lpx_busy],0
    jne .Lref_fail
    mov rbp,rsp
    mov r14,[rbp+CALLEE_VIEW]
    mov rax,[rip+.Lpx_symbol]
    test rax,rax
    jz .Lpx_new
    cmp r14,[rip+.Lpx_view]
    jne .Lref_fail
    mov rcx,[rbp+RESULT_RECORD]
    cmp rcx,[rip+.Lpx_decl]
    jne .Lref_fail
    jmp .Lref_borrowed
.Lpx_new:
    mov qword ptr [rip+.Lpx_busy],1
    call .Lpx_validate
    mov qword ptr [rip+.Lpx_busy],0
    test rax,rax
    jz .Lref_fail
    mov [rip+.Lpx_symbol],rax
    mov [rip+.Lpx_view],r14
    mov rcx,[rbp+RESULT_RECORD]
    mov [rip+.Lpx_decl],rcx
    jmp .Lref_borrowed

.Lpx_validate:
    push rbx
    push r12
    push r13
    sub rsp,16
    mov rax,[rbp+RESULT_RECORD]
    add rax,[r14+VIEW_MAPPING]
    mov [rsp],rax
    cmp word ptr [rax+4],16
    jne .Lpx_bad
    cmp word ptr [rax+6],0x0001
    jne .Lpx_bad
    mov rsi,[rax+8]
    px_object 17,0x0001
    cmp byte ptr [rax+16],0           # AxiomVal.isUnsafe
    jne .Lpx_bad
    mov rsi,[rax+8]
    px_object 32,0x0003
    cmp qword ptr [rax+16],1          # no universe parameters
    jne .Lpx_bad
    mov r12,[rax+24]
    mov [rsp+8],r12
    mov rsi,[rax+8]
    px_name .Lpx_text,7
    mov rsi,rbx
    call .Lunique_member
    cmp rax,[rsp]
    jne .Lpx_bad

    # {a b : Prop} -> Iff a b -> Eq.{1} Prop a b
    px_pi 1
    px_prop
    px_pi 1
    px_prop
    px_pi 0
    mov r13,rsi
    px_arg 0
    px_arg 1
    mov rsi,r13
    px_object 32,0x0402
    cmp qword ptr [rax+16],1
    jne .Lpx_bad
    mov rsi,[rax+8]
    px_name .Lpx_iff,3
    mov r13,r12
    px_arg 1
    px_arg 2
    px_app
    px_prop
    mov rsi,r13
    px_object 32,0x0402
    mov r12,[rax+16]
    mov rsi,[rax+8]
    px_name .Lpx_eq,2
    mov rsi,r12
    px_object 24,0x0102
    cmp qword ptr [rax+16],1
    jne .Lpx_bad
    mov rsi,[rax+8]
    px_object 24,0x0101
    cmp qword ptr [rax+8],1
    jne .Lpx_bad

    # Only now is it safe to traverse the fixed application and binder spines.
    # Ordinary resolution still verifies both inductives and their constructors.
    mov qword ptr [rbp+ARITY],0
    mov rdi,[rsp+8]
    mov esi,16
    call .Lexpression
    test rax,rax
    jz .Lpx_bad
    mov r12,rax
    mov rax,[rax+24]
    mov rax,[rax+24]
    mov rdx,[rax+16]
    mov rdx,[rdx+8]
    mov rdx,[rdx+8]
    mov r8,[rax+24]
    mov r8,[r8+8]
    mov r8,[r8+8]
    mov r8,[r8+8]
    lea rsi,[rip+.Lrecords+8]
    mov rcx,[rip+.Lrecords]
.Lpx_family:
    test rcx,rcx
    jz .Lpx_release
    cmp rdx,[rsi+REC_TYPE]
    je .Lpx_connective
    add rsi,REC_BYTES
    dec rcx
    jmp .Lpx_family
.Lpx_connective:
    cmp qword ptr [rsi+REC_PARAMS],2
    jne .Lpx_release
    cmp qword ptr [rsi+REC_FIELDS],2
    jne .Lpx_release
    cmp qword ptr [rsi+REC_CTOR],0
    je .Lpx_release
    cmp word ptr [rsi+REC_MAP],0x0100
    jne .Lpx_release
    cmp word ptr [rsi+REC_ARROW],0x0102
    jne .Lpx_release
    lea rsi,[rip+.Lfamilies+8]
    mov rcx,[rip+.Lfamilies]
.Lpx_relation:
    test rcx,rcx
    jz .Lpx_release
    cmp r8,[rsi+IX_TYPE]
    je .Lpx_equality
    add rsi,IX_BYTES
    dec rcx
    jmp .Lpx_relation
.Lpx_equality:
    cmp qword ptr [rsi+IX_FORM],0
    jne .Lpx_release
    cmp qword ptr [rsi+IX_PARAMS],5
    jne .Lpx_release
    cmp qword ptr [rsi+IX_INDICES],3
    jne .Lpx_release
    cmp qword ptr [rsi+IX_CTOR],0
    je .Lpx_release
    mov edi,1
    call lean_expr_mk_sort
    mov r13,rax
    mov rdi,r12
    mov rsi,rax
    call .Lcheck
    mov ebx,eax
    mov rdi,r13
    call lean_dec
    cmp ebx,1
    jne .Lpx_release
    mov rdi,r12
    call .Linsert_global
    jmp .Lpx_done
.Lpx_release:
    mov rdi,r12
    call lean_dec
.Lpx_bad:
    xor eax,eax
.Lpx_done:
    add rsp,16
    pop r13
    pop r12
    pop rbx
    ret
