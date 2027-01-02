# SPDX-License-Identifier: Apache-2.0
# Run the exact live_apply.py fixture used by the 4.39 reference host.
# No filesystem inputs, no standard library. Single-threaded test harness.
.include "boxed-abi.inc"
.include "Console.inc"
.equ ROW_COUNT,9663
.include "Row.inc"
.data
.Lpass: .asciz "PASS "
.Lfuncs: .asciz " functions, "
.Ltrials: .asciz " trials, "
.Lcalls: .asciz " callbacks, "
.Lobjects: .asciz " objects\n"
.Lrow: .asciz "PASS row "
.Lone: .asciz ", 2 trials, "
.Lerr: .asciz "FAIL row "
.Lmode: .asciz " shared "
.Lwhy: .asciz " code "
.Lnl: .asciz "\n"
.Lusage: .asciz "Usage: lean-box [0..9662]\n"
.balign 8
.Lcallbacks:
    .quad 0
.macro emit_cb n
    .quad asm_cb\n
.endm
.irp i,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16
    emit_cb \i
.endr
.bss
.balign 8
.Lvars: .zero 64*8
.Lcursor: .zero 8
.Lrow_id: .zero 8
.Lshared: .zero 8
.Lremaining: .zero 8
.Lcalled: .zero 8
.Lallocated: .zero 8

.macro fail code
    arg1 \code
    call asm_test_fail
.endm

console_entry asm_run
box_enter asm_test_fail,32,rbx
    first rbx
    say .Lerr
    number [rip+.Lrow_id]
    say .Lmode
    number [rip+.Lshared]
    say .Lwhy
    number rbx
    say .Lnl
    finish 1
box_end asm_test_fail

# The captured slot tag is argument zero. Write the entire Win64 home
# area to exercise the caller's obligation even for short calls.
.macro callback n
box_enter asm_cb\n,168
    test rsp,15
    jnz .Lcb_stack\n
.ifdef WIN64
    .irp off,176,184,192,200
        mov qword ptr [rsp+\off],-1
    .endr
.endif
    .set pos,1
    .rept \n
        pull r10,pos,168
        mov [rsp+32+(pos-1)*8],r10
        .set pos,pos+1
    .endr
    arg2 \n
    vector3 [rsp+32]
    call asm_accept
    jmp .Lcb_ok\n
.Lcb_stack\n:
    fail 7
.Lcb_ok\n:
box_leave asm_cb\n,168
.endm
.irp i,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
    callback \i
.endr

# 1 captured + 16 supplied = 17, hence the indirect Lean ABI.
box_enter asm_cb16,40
    first r10
    arg1 [r10]
    arg2 16
    vector3 [r10+8]
    call asm_accept
box_leave asm_cb16,40

box_enter asm_accept,32,rbx,r12,r13,r14,r15
    first r10
    second r12d
    third r13
    mov r14,[rip+.Lcursor]
    cmp dword ptr [rip+.Lremaining],0
    je .Lorder
    cmp [r14],r12d
    jne .Lorder
    mov eax,[r14+4]
    lea rax,[rax*2+1]
    cmp rax,r10
    jne .Lorder
    lea r15,[rip+.Lvars]
    xor ebx,ebx
.Largs:
    mov eax,[r14+12+rbx*4]
    mov r10,[r13+rbx*8]
    cmp r10,[r15+rax*8]
    jne .Lvalue
    arg1 r10
    call lean_dec
    inc ebx
    cmp ebx,r12d
    jb .Largs
    mov eax,[r14+8]
    mov rax,[r15+rax*8]
    lea r14,[r14+rbx*4+12]
    mov [rip+.Lcursor],r14
    dec dword ptr [rip+.Lremaining]
    inc qword ptr [rip+.Lcalled]
    jmp .Laccepted
.Lorder:
    fail 1
.Lvalue:
    fail 2
.Laccepted:
box_leave asm_accept,32,r15,r14,r13,r12,rbx

# r12 row start, r13 read cursor, r14 object table. Every row uses
# fresh allocations; verify the number of live mappings after each pass.
box_enter asm_trial,40,rbx,rbp,r12,r13,r14,r15
    first r12
    lea r13,[r12+28]
    lea r14,[rip+.Lvars]
    mov eax,[r12+16]
    mov [rip+.Lremaining],eax
    mov ebp,[r12+8]
    test ebp,ebp
    jz .Ledges
.Lnodes:
    mov ebx,[r13]
    mov eax,[r13+4]
    mov r15d,[r13+8]
    cmp eax,2
    je .Lscalar_node
    test eax,eax
    jz .Lctor_node
    lea r10,[rip+.Lcallbacks]
    arg1 [r10+r15*8]
    inc r15d
    arg2 r15d
    arg3 1
    call lean_alloc_closure
    lea r10,[rbx*2+1]
    mov [rax+24],r10
    jmp .Lheap_node
.Lctor_node:
    arg1 0
    arg2 r15d
    arg3 0
    call lean_alloc_ctor
.Lheap_node:
    inc qword ptr [rip+.Lallocated]
    mov [r14+rbx*8],rax
    cmp byte ptr [rip+.Lshared],0
    je .Lnext_node
    arg1 rax
    call lean_inc_ref
    jmp .Lnext_node
.Lscalar_node:
    lea rax,[r15*2+1]
    mov [r14+rbx*8],rax
.Lnext_node:
    add r13,12
    dec ebp
    jnz .Lnodes
.Ledges:
    mov ebp,[r12+12]
    test ebp,ebp
    jz .Ldispatch
.Ledge:
    mov eax,[r13]
    mov r10d,[r13+4]
    mov r11d,[r13+8]
    mov rax,[r14+rax*8]
    mov r11,[r14+r11*8]
    mov [rax+r10*8+8],r11
    add r13,12
    dec ebp
    jnz .Ledge
.Ldispatch:
    mov [rip+.Lcursor],r13
    lea r10,[rip+probes]
    mov ebx,[r12]
    arg1 [r10+rbx*8]
    arg2 [r12+4]
    arg3 r14
    call asm_box_invoke
    cmp dword ptr [rip+.Lremaining],0
    jne .Lmissed
    mov ebx,[r12+20]
    cmp rax,[r14+rbx*8]
    jne .Lwrong
    arg1 rax
    call lean_dec
    mov r13,[rip+.Lcursor]
    mov ebp,[r12+24]
    test ebp,ebp
    jz .Lretained
.Lleft:
    mov ebx,[r13]
    arg1 [r14+rbx*8]
    call lean_dec
    add r13,4
    dec ebp
    jnz .Lleft
.Lretained:
    cmp byte ptr [rip+.Lshared],0
    je .Lempty
    mov ebp,[r12+8]
    test ebp,ebp
    jz .Lempty
    add r12,28
.Lrelease_node:
    cmp dword ptr [r12+4],2
    je .Lreleased
    mov ebx,[r12]
    mov rax,[r14+rbx*8]
    cmp dword ptr [rax],1
    jne .Lretention
    arg1 rax
    call lean_dec_ref
.Lreleased:
    add r12,12
    dec ebp
    jnz .Lrelease_node
.Lempty:
    mov rax,[rip+asm_box_status]
    or rax,[rip+asm_box_status+8]
    jnz .Lleak
    mov rax,[rip+asm_box_status+16]
    cmp rax,[rip+asm_box_status+24]
    jne .Lleak
    mov rax,r13
    jmp .Ldone
.Lmissed:
    fail 4
.Lwrong:
    fail 5
.Lretention:
    fail 6
.Lleak:
    fail 8
.Ldone:
box_leave asm_trial,40,r15,r14,r13,r12,rbp,rbx

# The fixture is linked in, never supplied by an untrusted stream.
# Determine the end of each record before either live traversal.
box_enter asm_run,32,rbx,r12,r13,r14,r15
    call asm_parse_row
    cmp eax,-2
    je .Lhelp
    mov r15d,eax
    lea r12,[rip+specs]
    lea r14,[rip+end_specs]
    xor ebx,ebx
.Lscan:
    mov [rip+.Lrow_id],rbx
    cmp [r12],ebx
    jne .Lmalformed
    mov eax,[r12+8]
    add eax,[r12+12]
    imul eax,eax,12
    lea r13,[r12+rax+28]
    mov ecx,[r12+16]
    test ecx,ecx
    jz .Lskip_left
.Lskip:
    mov eax,[r13]
    lea r13,[r13+rax*4+12]
    dec ecx
    jnz .Lskip
.Lskip_left:
    mov eax,[r12+24]
    lea r13,[r13+rax*4]
    cmp r13,r14
    ja .Lmalformed
    cmp r15d,-1
    je .Lselected
    cmp ebx,r15d
    jne .Ladvance
.Lselected:
    mov byte ptr [rip+.Lshared],0
.Lpass_loop:
    arg1 r12
    call asm_trial
    cmp rax,r13
    jne .Lmalformed
    xor byte ptr [rip+.Lshared],1
    jnz .Lpass_loop
    cmp r15d,-1
    jne .Lsingle
.Ladvance:
    mov r12,r13
    inc ebx
    cmp ebx,ROW_COUNT
    jb .Lscan
    cmp r12,r14
    jne .Lmalformed
    cmp qword ptr [rip+.Lcalled],24766
    jne .Ltotals
    cmp qword ptr [rip+.Lallocated],109824
    jne .Ltotals
    say .Lpass
    number rbx
    say .Lfuncs
    add ebx,ebx
    number rbx
    say .Ltrials
    jmp .Lsummary
.Lsingle:
    say .Lrow
    number rbx
    say .Lone
.Lsummary:
    number [rip+.Lcalled]
    say .Lcalls
    number [rip+.Lallocated]
    say .Lobjects
    finish 0
.Lmalformed:
    fail 3
.Ltotals:
    fail 9
.Lhelp:
    say .Lusage
    finish 64
box_end asm_run
box_stack_note
