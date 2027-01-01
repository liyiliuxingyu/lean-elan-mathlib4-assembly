# SPDX-License-Identifier: Apache-2.0
# Exercise only the private depth walk. These are native header fixtures,
# never terms accepted by the type checker. Use one child at a time.
.intel_syntax noprefix
.text
.include "lean4/core-depth.inc"
.if FULL_EXPR_DEPTH != 384 || SATURATED_STEPS != 4096
.error "test uses the stock depth and traversal limits"
.endif
.bss
.balign 16
cells: .skip 64*132
exact: .skip 64
small: .skip 64
.text

# R12 = Expr tag, R13 = number of child slots, R14 = selected slot.
# R15 = number of levels. RAX returns the root of the new spine.
.Lspine:
    lea rbx,[rip+cells]
    lea rax,[rip+exact]
    lea rdx,[rip+small]
    mov ecx,r15d
.Lgrow:
    mov [rbx+6],r13b
    mov [rbx+7],r12b
    mov [rbx+8],rdx
    mov [rbx+16],rdx
    mov [rbx+24],rdx
    mov [rbx+32],rdx
    mov [rbx+8*r14],rax
    mov byte ptr [rbx+8*r13+12],255
    mov rax,rbx
    add rbx,64
    dec ecx
    jnz .Lgrow
    ret

.macro probe expected
    inc ebp
    mov rdi,810
    mov rcx,811
    mov rdx,812
    mov r8,813
    mov r9,814
    mov r10,rsp
    mov r11,rax
    call .Ldepth_bound
    cmp rsp,r10
    jne .Lfailed
    cmp eax,\expected
    jne .Lfailed
    cmp rdi,810
    jne .Lfailed
    cmp rcx,811
    jne .Lfailed
    cmp rdx,812
    jne .Lfailed
    cmp r8,813
    jne .Lfailed
    cmp r9,814
    jne .Lfailed
    mov rax,r11
.endm

.macro spines tag,arity,slot
    mov r12d,\tag
    mov r13d,\arity
    mov r14d,\slot
    .irp levels,1,2,129,130,131
        mov r15d,\levels
        call .Lspine
.if \levels == 131
        probe -1
.else
        probe 1
.endif
    .endr
.endm

.ifdef WIN64
.globl win_start
win_start:
    sub rsp,40
.else
.globl _start
_start:
.endif
    xor ebp,ebp
    mov byte ptr [rip+small+6],1
    mov byte ptr [rip+exact+6],2
    mov byte ptr [rip+exact+7],5
    mov byte ptr [rip+exact+28],254
    # Depths 255, 256, 383, 384 and 385 on each real expression edge.
    spines 5,2,1
    spines 5,2,2
    spines 6,3,2
    spines 6,3,3
    spines 7,3,2
    spines 7,3,3
    spines 8,4,2
    spines 8,4,3
    spines 8,4,4
    spines 10,2,2
    spines 11,3,3

    # A shared full binary tree counts each expansion, even when its
    # left and right children refer to the same address. Test 4095,
    # 4096 and 4097 visits, all well below the maximum depth.
    mov r12d,5
    mov r13d,2
    mov r14d,1
    mov r15d,14
    call .Lspine
    lea rbx,[rip+cells]
    mov ecx,12
.Lshare:
    mov rdx,[rbx+8]
    mov [rbx+16],rdx
    add rbx,64
    dec ecx
    jnz .Lshare
    lea rax,[rbx-64]
    probe 1
    mov rax,rbx
    probe 1
    lea rax,[rbx+64]
    probe -1
    # A saturated cycle also consumes the bounded allowance.
    mov [rax+8],rax
    probe -1

    # Wrong arity, invalid tag, no child of depth 254, and invalid
    # child objects must never be treated as bounded.
    mov r15d,1
    call .Lspine
    mov byte ptr [rax+6],3
    probe 0
    mov byte ptr [rax+6],2
    mov byte ptr [rax+7],4
    probe 0
    mov byte ptr [rax+7],5
    mov byte ptr [rip+exact+28],253
    probe 0
    mov byte ptr [rip+exact+28],254
    mov qword ptr [rax+16],0
    probe 0
    mov qword ptr [rax+16],1
    probe 0
    lea rdx,[rip+small]
    mov [rax+16],rdx
    mov byte ptr [rdx+6],0
    probe 0
    mov byte ptr [rip+small+6],5
    probe 0
    mov byte ptr [rip+small+6],1
    probe 1
    cmp ebp,67
    jne .Lfailed
    xor ebp,ebp
.Lfailed:
.ifdef WIN64
    mov ecx,ebp
    call ExitProcess
.else
    mov edi,ebp
    mov eax,60
    syscall
.endif
    ud2
