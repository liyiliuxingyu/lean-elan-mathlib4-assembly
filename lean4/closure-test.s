# SPDX-License-Identifier: Apache-2.0
# Portable freestanding closure and thunk self-test. No Lean library or CRT.
.intel_syntax noprefix
.section .rodata
.balign 8
.Lwrappers:
.irp n,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
    .quad lean_apply_\n
.endr
# Persistent functions have rc=0 and may be in a read-only section.
.Lagain:
    .quad 0xf500001800000000, .Lnext
    .short 1,0
    .long 0
.Lbad_result:
    .quad 0xf500001800000000, .Lnull
    .short 1,0
    .long 0
.Lwrong_tag: .quad 0x0000000800000000
.bss
.balign 16
.Linput: .skip 65535*8
.Larity: .skip 8
.Lcalls: .skip 8
.Lwanted_rc: .skip 4
.text
.macro require a,b
    cmp \a,\b
    jne .Lfail
.endm
.macro empty
    call asm_live_objects
    require rax,0
.endm
.macro closure code,arity,fixed
    lea rdi,[rip+\code]
    mov esi,\arity
    mov edx,\fixed
    call lean_alloc_closure
.endm
.macro box
    xor edi,edi
    xor esi,esi
    xor edx,edx
    call lean_alloc_ctor
.endm
.macro aligned
    mov rax,rsp
    and eax,15
    require eax,8
.endm

.globl _start
_start:
    cmp qword ptr [rsp],1
    jne .Lnegative
    mov ebp,10
    lea r15,[rip+.Linput]
    xor ecx,ecx
.Lfill:
    lea eax,[rcx*2+3]
    mov [r15+rcx*8],rax
    inc ecx
    cmp ecx,65535
    jb .Lfill

    # Exercise every explicit entry, including stack arguments 6..16.
    sub rsp,96
    mov r12d,1
    lea r13,[rip+.Lwrappers]
.Lwrapper:
    mov [rip+.Larity],r12
    closure .Ldirect,r12d,0
    mov rdi,rax
    xor ebx,ebx
.Lstack_args:
    mov rax,[r15+rbx*8+40]
    mov [rsp+rbx*8],rax
    inc ebx
    cmp ebx,11
    jne .Lstack_args
    mov esi,3
    mov edx,5
    mov ecx,7
    mov r8d,9
    mov r9d,11
    call qword ptr [r13+r12*8-8]
    require eax,117
    empty
    inc r12d
    cmp r12d,16
    jbe .Lwrapper
    add rsp,96

    # 820 exact or two-part calls, crossing the 16-argument boundary in
    # both directions. A partial application must retain the argument order.
    mov ebp,11
    mov r12d,1
.Larity_loop:
    mov [rip+.Larity],r12
    xor r13d,r13d
.Lsplit:
    lea rdi,[rip+.Ldirect]
    lea rax,[rip+.Lvector]
    cmp r12d,16
    cmova rdi,rax
    mov esi,r12d
    xor edx,edx
    call lean_alloc_closure
    test r13d,r13d
    jz .Lcomplete
    mov rdi,rax
    mov esi,r13d
    mov rdx,r15
    call lean_apply_n
    require "byte ptr [rax+7]",245
    require "word ptr [rax+16]",r12w
    require "word ptr [rax+18]",r13w
.Lcomplete:
    mov rdi,rax
    mov esi,r12d
    sub esi,r13d
    lea rdx,[r15+r13*8]
    call lean_apply_n
    require eax,117
    empty
    inc r13d
    cmp r13d,r12d
    jb .Lsplit
    inc r12d
    cmp r12d,40
    jbe .Larity_loop

    # The temporary array is larger than the restricted Linux test stack.
    mov ebp,12
    mov qword ptr [rip+.Larity],65535
    closure .Lvector,65535,0
    mov rdi,rax
    mov esi,65535
    mov rdx,r15
    call lean_apply_m
    require eax,117
    empty

    # A persistent closure returns itself. No growing chain of call frames.
    mov ebp,13
    lea rdi,[rip+.Lagain]
    mov esi,65535
    mov rdx,r15
    call lean_apply_m
    lea rcx,[rip+.Lagain]
    require rax,rcx
    require "qword ptr [rip+.Lcalls]",65535
    empty

    # Over-application, first to a fresh closure, then to an erased proof.
    mov ebp,14
    closure .Lmake_pair,1,0
    mov rdi,rax
    mov esi,3
    mov edx,5
    mov ecx,7
    call lean_apply_3
    require eax,117
    box
    mov r12,rax
    closure .Lidentity,1,0
    mov rdi,rax
    mov esi,93
    mov rdx,r12
    call lean_apply_2
    require eax,93
    empty

    # Both unique and shared captures survive partial application. Check
    # reference counts inside a consuming callback, as well as after return.
    xor ebx,ebx
.Lownership:
    lea ebp,[rbx+15]
    box
    mov r12,rax
    mov rdi,rax
    call lean_inc
    closure .Lcaptured,3,1
    mov [rax+24],r12
    mov r13,rax
    cmp ebx,2
    jne .Lsharing
    mov rdi,r13
    call lean_mark_mt
.Lsharing:
    test ebx,ebx
    jz .Lunique
    mov rdi,r13
    call lean_inc
.Lunique:
    mov rdi,r13
    mov esi,71
    call lean_apply_1
    mov r14,rax
    require "word ptr [rax+18]",2
    require "qword ptr [rax+24]",r12
    require "qword ptr [rax+32]",71
    mov ecx,2
    test ebx,ebx
    jz .Lcounted
    inc ecx
    cmp ebx,2
    jne .Lcounted
    neg ecx
.Lcounted:
    require "dword ptr [r12]",ecx
    mov [rip+.Lwanted_rc],ecx
    mov rdi,r14
    mov esi,13
    call lean_apply_1
    require rax,r12
    mov rdi,rax
    call lean_dec
    test ebx,ebx
    jz .Lremaining
    mov rdi,r13
    call lean_dec
.Lremaining:
    mov eax,1
    cmp ebx,2
    jne .Llast
    neg eax
.Llast:
    require "dword ptr [r12]",eax
    mov rdi,r12
    call lean_dec
    empty
    inc ebx
    cmp ebx,3
    jb .Lownership

    # A shared, saturated call keeps its captures for a later application.
    mov ebp,18
    box
    mov r12,rax
    closure .Lcaptured,3,2
    mov r13,rax
    mov [rax+24],r12
    mov qword ptr [rax+32],71
    mov rdi,r13
    call lean_inc
    mov dword ptr [rip+.Lwanted_rc],2
    mov rdi,r13
    mov esi,13
    call lean_apply_1
    require rax,r12
    mov rdi,rax
    call lean_dec
    mov dword ptr [rip+.Lwanted_rc],1
    mov rdi,r13
    mov esi,13
    call lean_apply_1
    require rax,r12
    mov rdi,rax
    call lean_dec
    empty

    # An unforced thunk drops the suspended closure, a pure thunk does
    # not call it, and a forced thunk returns one shared value thereafter.
    mov ebp,19
    mov qword ptr [rip+.Lcalls],0
    closure .Lforce,1,0
    mov rdi,rax
    call lean_mk_thunk
    mov rdi,rax
    call lean_dec
    empty
    mov edi,45
    call lean_thunk_pure
    mov r13,rax
    mov rdi,rax
    call lean_thunk_get_own
    require rax,45
    mov rdi,r13
    call lean_dec
    require "qword ptr [rip+.Lcalls]",0
    empty

    mov ebp,20
    closure .Lforce,1,0
    mov rdi,rax
    call lean_mk_thunk
    mov r13,rax
    mov rdi,r13
    call lean_thunk_get_core
    mov r12,rax
    require "dword ptr [r12]",-1
    require "qword ptr [r13+8]",r12
    require "qword ptr [r13+16]",0
    mov ebx,1000
.Lreuse:
    mov rdi,r13
    call lean_thunk_get
    require rax,r12
    mov rdi,r13
    call lean_thunk_get_own
    require rax,r12
    require "dword ptr [r12]",-2
    mov rdi,rax
    call lean_dec
    dec ebx
    jnz .Lreuse
    require "qword ptr [rip+.Lcalls]",1
    mov rdi,r13
    call lean_dec
    empty
    jmp .Lstring_test

.Ldirect:
    aligned
    require rdi,3
    cmp qword ptr [rip+.Larity],1
    je .Lok
    require rsi,5
    cmp qword ptr [rip+.Larity],2
    je .Lok
    require rdx,7
    cmp qword ptr [rip+.Larity],3
    je .Lok
    require rcx,9
    cmp qword ptr [rip+.Larity],4
    je .Lok
    require r8,11
    cmp qword ptr [rip+.Larity],5
    je .Lok
    require r9,13
    lea rdi,[rsp+8-48]
    mov ecx,6
    jmp .Lcheck
.Lvector:
    aligned
    xor ecx,ecx
.Lcheck:
    cmp rcx,[rip+.Larity]
    jae .Lok
    lea rax,[rcx*2+3]
    require "qword ptr [rdi+rcx*8]",rax
    inc ecx
    jmp .Lcheck
.Lok:
    mov eax,117
    ret
.Lnext:
    inc qword ptr [rip+.Lcalls]
    lea rax,[rip+.Lagain]
    ret
.Lmake_pair:
    require rdi,3
    push rdi
    closure .Ldirect,3,1
    pop qword ptr [rax+24]
    mov qword ptr [rip+.Larity],3
    ret
.Lidentity:
    mov rax,rdi
    ret
.Lcaptured:
    mov eax,[rip+.Lwanted_rc]
    require "dword ptr [rdi]",eax
    require rsi,71
    require rdx,13
    mov rax,rdi
    ret
.Lforce:
    require rdi,1
    inc qword ptr [rip+.Lcalls]
    xor edi,edi
    xor esi,esi
    xor edx,edx
    jmp lean_alloc_ctor
.Lnull:
    xor eax,eax
    ret

.Lnegative:
    mov ebp,21
    mov rax,[rsp+16]
    cmp byte ptr [rax],'s'
    je .Lstring_test
    cmp byte ptr [rax],'p'
    je .Lbad_position
    cmp byte ptr [rax],'b'
    je .Lbad_size
    cmp byte ptr [rax],'t'
    je .Lwrong_thunk
    cmp byte ptr [rax],'o'
    je .Lwrong_object
    cmp byte ptr [rax],'n'
    je .Lnull_result
    cmp byte ptr [rax],'m'
    je .Lshort
    lea rdi,[rip+.Lagain]
    xor esi,esi
    lea rdx,[rip+.Linput]
    call lean_apply_n
    jmp .Lfail
.Lshort:
    lea rdi,[rip+.Lagain]
    mov esi,16
    lea rdx,[rip+.Linput]
    call lean_apply_m
    jmp .Lfail
.Lnull_result:
    lea rdi,[rip+.Lbad_result]
    mov esi,1
    call lean_apply_1
    jmp .Lfail
.Lwrong_object:
    lea rdi,[rip+.Lwrong_tag]
    mov esi,1
    call lean_apply_1
    jmp .Lfail
.Lwrong_thunk:
    lea rdi,[rip+.Lagain]
    call lean_thunk_get
.Lfail:
    mov edi,ebp
    or edi,64
.Lexit:
    mov eax,60
    syscall
    ud2
.include "lean4/string-selftest.inc"
.section .note.GNU-stack,"",@progbits
