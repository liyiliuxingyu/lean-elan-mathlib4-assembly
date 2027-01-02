# SPDX-License-Identifier: Apache-2.0
# Included by boxed-apply.s. Private heap. Never pass another runtime's
# allocations to the release path. No CRT, TLS, process heap, or imports
# other than VirtualAlloc, VirtualFree and ExitProcess on Win64.
.equ BOX_PAGE,65536
.equ PAGE_META,48
.equ CLASS_COUNT,8
# Slot sizes include a 16-byte prefix and range from 32 through 4096.
# The prefix stores a page pointer (or odd mapping length for large
# objects) at -16 and a private free/pending list link at -8.
.bss
.balign 64
.globl asm_box_status
asm_box_status:
    .zero 40   # live slots, live mappings, allocations, releases, peak live
.Lheap_lock: .zero 4
.balign 8
.Lheads: .zero 8*CLASS_COUNT
.text

# All error exits originate at call sites in aligned frames.
box_enter asm_box_fault,40
.ifdef WIN64
    call ExitProcess
.else
    mov eax,231
    syscall
.endif
    ud2
box_end asm_box_fault

box_enter asm_box_lock
.Lacquire:
    mov eax,1
    xchg dword ptr [rip+.Lheap_lock],eax
    test eax,eax
    jz .Lacquired
.Lspin:
    pause
    cmp dword ptr [rip+.Lheap_lock],0
    jne .Lspin
    jmp .Lacquire
.Lacquired:
box_leave asm_box_lock

# Map bytes, not slots. Linux mapping failures are small negative results.
box_enter asm_box_map,40
.ifdef WIN64
    mov rdx,rcx
    xor ecx,ecx
    mov r8d,0x3000
    mov r9d,4
    call VirtualAlloc
    test rax,rax
    jz .Loom
.else
    mov rsi,rdi
    xor edi,edi
    mov edx,3
    mov r10d,34
    mov r8,-1
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .Loom
    test rax,rax
    jz .Loom
.endif
    jmp .Lmapped
.Loom:
    arg1 80
    call asm_box_fault
.Lmapped:
box_leave asm_box_map,40

# Doubly-linked lists hold only pages with free slots. Each page stores
# next, link pointing here, first free slot, live count, and class address.
.macro detach page
    mov r10,[\page]
    mov r11,[\page+8]
    mov [r11],r10
    test r10,r10
    jz 1f
    mov [r10+8],r11
1:
.endm
.macro attach page
    mov r10,[\page+32]
    mov r11,[r10]
    mov [\page],r11
    mov [\page+8],r10
    mov [r10],\page
    test r11,r11
    jz 1f
    mov [r11+8],\page
1:
.endm

box_enter asm_box_alloc,32,rbx,r12,r13
    first rbx
    test rbx,rbx
    jz .Lbad_size
    cmp rbx,524312
    ja .Lbad_size
    add rbx,16
    call asm_box_lock
    cmp ebx,4096
    ja .Lhuge
    mov eax,32
    cmp ebx,eax
    cmovb ebx,eax
    dec ebx
    bsr ecx,ebx
    sub ecx,4
    lea r12,[rip+.Lheads]
    lea r12,[r12+rcx*8]
    mov r13,[r12]
    test r13,r13
    jnz .Ltake
    mov ebx,32
    shl ebx,cl
    arg1 BOX_PAGE
    call asm_box_map
    inc qword ptr [rip+asm_box_status+8]
    mov r13,rax
    mov [r13+32],r12
    # Initialize the free chain lazily. +40 stores the stride. Zero
    # next on a virgin tail is distinct from the sentinel -1 on its end.
    mov [r13+40],rbx
    lea rax,[r13+PAGE_META+16]
    mov [r13+16],rax
    attach r13
.Ltake:
    mov rax,[r13+16]
    mov r10,[rax-8]
    test r10,r10
    jnz .Lknown_next
    mov r10,[r13+40]
    lea r11,[rax+r10*2-16]
    sub r11,r13
    cmp r11,BOX_PAGE
    ja .Lfull
    add r10,rax
    jmp .Lavailable
.Lknown_next:
    cmp r10,-1
    je .Lfull
.Lavailable:
    mov [r13+16],r10
    jmp .Lown
.Lfull:
    mov qword ptr [r13+16],0
    detach r13
.Lown:
    inc qword ptr [r13+24]
    mov [rax-16],r13
    jmp .Lnew_slot
.Lhuge:
    arg1 rbx
    call asm_box_map
    inc qword ptr [rip+asm_box_status+8]
    add rax,16
    # Large allocations in this runtime are multiples of eight.
    or rbx,1
    mov [rax-16],rbx
.Lnew_slot:
    mov qword ptr [rax-8],0
    lea r10,[rip+asm_box_status]
    inc qword ptr [r10+16]
    inc qword ptr [r10]
    mov r11,[r10]
    cmp r11,[r10+32]
    jbe .Lgot
    mov [r10+32],r11
.Lgot:
    mov dword ptr [rip+.Lheap_lock],0
    jmp .Lallocated
.Lbad_size:
    arg1 81
    call asm_box_fault
.Lallocated:
box_leave asm_box_alloc,32,r13,r12,rbx

box_enter asm_box_free,40,rbx,r12
    first rbx
    call asm_box_lock
    dec qword ptr [rip+asm_box_status]
    inc qword ptr [rip+asm_box_status+24]
    mov r12,[rbx-16]
    test r12b,1
    jnz .Lhuge_free
    mov rax,[r12+16]
    test rax,rax
    jnz .Lprepend
    attach r12
    mov rax,-1
.Lprepend:
    mov [rbx-8],rax
    mov [r12+16],rbx
    dec qword ptr [r12+24]
    jnz .Lunlock
    detach r12
    mov ebx,BOX_PAGE
    jmp .Lunmap
.Lhuge_free:
    sub rbx,16
    xchg rbx,r12
    and rbx,-2
.Lunmap:
    dec qword ptr [rip+asm_box_status+8]
    mov dword ptr [rip+.Lheap_lock],0
.ifdef WIN64
    mov rcx,r12
    xor edx,edx
    mov r8d,0x8000
    call VirtualFree
    test eax,eax
    jnz .Lfreed
.else
    mov rdi,r12
    mov rsi,rbx
    mov eax,11
    syscall
    test eax,eax
    jz .Lfreed
.endif
    arg1 82
    call asm_box_fault
.Lunlock:
    mov dword ptr [rip+.Lheap_lock],0
.Lfreed:
box_leave asm_box_free,40,r12,rbx
