# SPDX-License-Identifier: Apache-2.0
# Test-only, single-thread support for the original UnicodeLinter constants.
# Five exact-capacity arrays of immediate UInt32s. No shared mutation,
# arbitrary allocation, resizing, reference graphs or recursive initializers.
# The generated predicate programs do not link this fixture.
.intel_syntax noprefix
.section .bss
.balign 16
.Lpad:      .skip 16384
.Lblocks:   .skip 5*16
.Lused:     .quad 0
.Lobjects:  .quad 0
.Ladditions:.quad 0
.Lmarks:    .quad 0
.Lcells:    .quad 0
.text

.macro one_arg
.ifdef WIN64
    mov rax, rcx
.else
    mov rax, rdi
.endif
.endm

# Called by lean_alloc_array, which writes the header and both sizes.
.globl lean_alloc_object
lean_alloc_object:
    one_arg
    cmp rax, 24
    jb .Lbad
    cmp rax, 16384
    ja .Lbad
    test al, 7
    jnz .Lbad
    mov r11, [rip+.Lobjects]
    cmp r11, 5
    jae .Lbad
    shl r11, 4
    lea r10, [rip+.Lblocks]
    add r11, r10
    mov [r11+8], rax
    add rax, 15
    and rax, -16
    mov r10, [rip+.Lused]
    add rax, r10
    cmp rax, 16384
    ja .Lbad
    mov [rip+.Lused], rax
    inc qword ptr [rip+.Lobjects]
    lea rax, [rip+.Lpad]
    add rax, r10
    mov [r11], rax
    ret

.macro check_array
    lea r10, [rip+.Lblocks]
    mov r11, [rip+.Lobjects]
    test r11, r11
    jz .Lbad
2:  cmp [r10], rax
    je 3f
    add r10, 16
    dec r11
    jnz 2b
    jmp .Lbad
3:
    cmp byte ptr [rax+7], 246         # LeanArray
    jne .Lbad
    cmp qword ptr [rax+16], 1256
    ja .Lbad
    mov r9, [rax+16]
    lea r11, [r9*8+24]
    cmp r11, [r10+8]
    jne .Lbad
.endm

.globl lean_array_push
lean_array_push:
    one_arg
    check_array
    cmp dword ptr [rax], 1           # exclusive
    jne .Lbad
    mov r10, [rax+8]
    cmp r10, r9
    jae .Lbad
.ifdef WIN64
    mov r11, rdx
.else
    mov r11, rsi
.endif
    test r11b, 1                      # lean_box_uint32 on x86-64
    jz .Lbad
    cmp r11, 0x21ffff
    ja .Lbad
    mov [rax+24+r10*8], r11
    inc qword ptr [rax+8]
    inc qword ptr [rip+.Ladditions]
    ret

.globl lean_mark_persistent
lean_mark_persistent:
    one_arg
    inc qword ptr [rip+.Lmarks]
    test al, 1
    jnz 1f
    check_array
    cmp [rax+8], r9
    jne .Lbad
    cmp dword ptr [rax], 1
    ja .Lbad
    mov dword ptr [rax], 0
1:  ret

# No aliasing or re-entry is allowed. Each cell is initialized once
# before concurrent access could be possible. Reserve Win64 shadow space.
.globl lean_obj_once_cold
lean_obj_once_cold:
    push rbx
    push r12
    sub rsp, 40
.ifdef WIN64
    mov rbx, rcx
    mov r12, rdx
.else
    mov rbx, rdi
    mov r12, rsi
    mov r8, rdx
.endif
    cmp qword ptr [rbx], 0
    jne .Lbad
    cmp qword ptr [r12], 0
    jne .Lbad
    mov dword ptr [r12+4], 1
    call r8
    check_array
    cmp [rax+8], r9
    jne .Lbad
    cmp dword ptr [rax], 1
    jne .Lbad
    mov dword ptr [rax], 0
    mov [rbx], rax
    mov dword ptr [r12], 1
    mov dword ptr [r12+4], 0
    inc qword ptr [rip+.Lcells]
    add rsp, 40
    pop r12
    pop rbx
    ret

.globl counts_ok
counts_ok:
    xor eax, eax
    cmp qword ptr [rip+.Lobjects], 5
    jne 1f
    cmp qword ptr [rip+.Lcells], 5
    jne 1f
    cmp qword ptr [rip+.Ladditions], 1366
    jne 1f
    cmp qword ptr [rip+.Lmarks], 1369
    jne 1f
    mov eax, 1
1:  ret

# An unsupported use or an assertion in the official header fails the test.
.globl lean_notify_assert
lean_notify_assert:
.Lbad:
.ifdef WIN64
    mov ecx, 91
    and rsp, -16
    sub rsp, 32
    call ExitProcess
.else
    mov edi, 91
    mov eax, 60
    syscall
.endif
    ud2
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
