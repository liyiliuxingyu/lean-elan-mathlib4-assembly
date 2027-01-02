# SPDX-License-Identifier: Apache-2.0
# Test synthetic object graphs, every register/stack argument at each
# external call, and the resulting pointers, reference counts and fields.
.intel_syntax noprefix
.include "Plan.inc"
.data
failure: .ascii "FAIL body 0x"
row_id:  .ascii "00000000"
         .ascii " case 0x"
test_id: .ascii "00000000"
         .ascii " step 0x"
where_id:.ascii "00000000\n"
.equ failure_size,.-failure
.bss
.balign 16
current:     .quad 0
entry_sp:    .quad 0
cursor:      .quad 0
place:       .long 0
transferred: .long 0
.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp,264
.else
.globl _start
_start:
    sub rsp,256
.endif
    cld
    mov [rip+entry_sp],rsp
    lea r12,[rip+table]
.Lrow:
    mov [rip+current],r12
    mov dword ptr [rip+place],1
    mov eax,[r12+24]
    lea r13,[r12+rax*8+32]
    mov ecx,[r13]
    add r13,8
.Lsetup:
    test ecx,ecx
    jz .Largs
    mov r10,[r13]
    mov r11,[r13+16]
    cmp dword ptr [r13+8],4
    je 1f
    mov [r10],r11
    jmp 2f
1:  mov [r10],r11d
2:  add r13,24
    dec ecx
    jmp .Lsetup
.Largs:
    mov [rip+cursor],r13
    mov dword ptr [rip+place],2
    mov eax,[r12+24]
.ifdef WIN64
    mov r10d,4
.else
    mov r10d,6
.endif
.Lwrite_args:
    cmp r10d,eax
    jae .Lload
    mov r11,[r12+32+r10*8]
.ifdef WIN64
    mov [rsp+r10*8],r11
.else
    mov [rsp-48+r10*8],r11
.endif
    inc r10d
    jmp .Lwrite_args
.Lload:
.ifdef WIN64
    mov rcx,[r12+32]
    mov rdx,[r12+40]
    mov r8,[r12+48]
    mov r9,[r12+56]
.else
    mov rdi,[r12+32]
    mov rsi,[r12+40]
    mov rdx,[r12+48]
    mov rcx,[r12+56]
    mov r8,[r12+64]
    mov r9,[r12+72]
.endif
    mov r14d,0x317352
    mov r15d,0x523173
    call qword ptr [r12+16]
    mov dword ptr [rip+place],3
    cmp r12,[rip+current]
    jne .Lbad
    cmp r14d,0x317352
    jne .Lbad
    cmp r15d,0x523173
    jne .Lbad
    cmp rsp,[rip+entry_sp]
    jne .Lbad
    mov r13,[rip+cursor]
    cmp qword ptr [r13],0
    jne .Lbad
    cmp rax,[r13+8]
    jne .Lbad
    mov ecx,[r13+16]
    add r13,24
.Lchecks:
    test ecx,ecx
    jz .Ladvance
    mov dword ptr [rip+place],4
    mov r10,[r13]
    mov r11,[r13+16]
    cmp dword ptr [r13+8],4
    je 1f
    cmp [r10],r11
    jne .Lbad
    jmp 2f
1:  cmp [r10],r11d
    jne .Lbad
2:  add r13,24
    dec ecx
    jmp .Lchecks
.Ladvance:
    mov r12,r13
    lea rdx,[rip+table_end]
    cmp r12,rdx
    jb .Lrow
    jne .Lbad
    lea r12,[rip+success]
    mov r13d,success_bytes
    xor r14d,r14d
    jmp .Lreport

# Both routes must request the true number of bytes. The small
# constructor allocator uses malloc and the general one uses Lean.
# Either route must install the prefix itself when necessary.
.globl malloc
malloc:
    lea r10,[rip+lean_alloc_object]
    jmp .Lcallback
.globl lean_internal_panic_out_of_memory
lean_internal_panic_out_of_memory:
    jmp .Lbad

.macro check_reg reg
    test eax,eax
    jz .Lret_value
    cmp [r11],\reg
    jne .Lbad
    add r11,8
    dec eax
.endm
.Lcallback:
    mov dword ptr [rip+place],5
    mov rax,rsp
    and eax,15
    cmp eax,8
    jne .Lbad
    mov r11,[rip+cursor]
    mov dword ptr [rip+place],6
    cmp r10,[r11]
    jne .Lbad
    mov eax,[r11+8]
    add r11,16
    mov dword ptr [rip+place],7
.ifdef WIN64
    check_reg rcx
    check_reg rdx
    check_reg r8
    check_reg r9
    lea r10,[rsp+40]
.else
    check_reg rdi
    check_reg rsi
    check_reg rdx
    check_reg rcx
    check_reg r8
    check_reg r9
    lea r10,[rsp+8]
.endif
.Lstack_args:
    test eax,eax
    jz .Lret_value
    mov dword ptr [rip+place],8
    push rax
    mov rax,[r10]
    cmp [r11],rax
    jne .Lbad
    pop rax
    add r10,8
    add r11,8
    dec eax
    jmp .Lstack_args
.Lret_value:
    mov rax,[r11]
    mov r10,[rip+cursor]
    add r11,8
    mov [rip+cursor],r11
    lea r11,[rip+lean_obj_once_cold]
    cmp [r10],r11
    jne 1f
.ifdef WIN64
    mov [rcx],rax
    mov dword ptr [rdx],1
.else
    mov [rdi],rax
    mov dword ptr [rsi],1
.endif
1:  xor ecx,ecx
    xor edx,edx
    xor r8d,r8d
    xor r9d,r9d
    xor r10d,r10d
    xor r11d,r11d
.ifndef WIN64
    xor edi,edi
    xor esi,esi
.endif
    ret

.Lbad:
    mov rsp,[rip+entry_sp]
    mov r12,[rip+current]
    mov eax,[r12]
    lea rdi,[rip+row_id]
    call .Lhex
    mov eax,[r12+8]
    lea rdi,[rip+test_id]
    call .Lhex
    mov eax,[rip+place]
    lea rdi,[rip+where_id]
    call .Lhex
    lea r12,[rip+failure]
    mov r13d,failure_size
    mov r14d,1
.Lreport:
.ifdef WIN64
    mov ecx, -11
    call GetStdHandle
    mov rbx, rax
.endif
.Loutput:
.ifdef WIN64
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+transferred]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lio
    mov eax, [rip+transferred]
.else
    mov eax, 1
    mov edi, 1
    mov rsi, r12
    mov edx, r13d
    syscall
    cmp rax, -4
    je .Loutput
.endif
    test rax, rax
    jle .Lio
    add r12, rax
    sub r13d, eax
    ja .Loutput
    je .Lexit
.Lio:
    mov r14d, 2
.Lexit:
.ifdef WIN64
    mov ecx, r14d
    call ExitProcess
.else
    mov edi, r14d
    mov eax, 60
    syscall
.endif
.Lhex:
    mov ecx, 8
1:  rol eax, 4
    mov edx, eax
    and edx, 15
    cmp dl, 10
    jb 2f
    add dl, 39
2:  add dl, 48
    mov [rdi], dl
    inc rdi
    loop 1b
    ret
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
