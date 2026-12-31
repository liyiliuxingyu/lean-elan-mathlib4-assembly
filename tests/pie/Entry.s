# SPDX-License-Identifier: Apache-2.0
# This entry calls the original 36-byte Mathlib function in Module.o.
# Two different instructions refer to the same object through REX_GOTPCRELX.
.text
.globl _start
.type _start,@function
_start:
    xor %r12d,%r12d
    xor %r13d,%r13d
.Linput:
    mov %r12d,%edi
    shr $2,%edi
    mov %r12d,%esi
    shr $1,%esi
    and $1,%esi
    mov %r12d,%edx
    and $1,%edx
    call lp_mathlib_Bool_xor3@PLT
    movzbl %al,%eax
    cmp $1,%eax
    ja .Lbad
    mov %r12d,%ecx
    shl %cl,%eax
    or %eax,%r13d
    inc %r12d
    cmp $8,%r12d
    jb .Linput
    mov expected@GOTPCREL(%rip),%rax
    xor %ebx,%ebx
    add expected@GOTPCREL(%rip),%rbx
    cmp %rbx,%rax
    jne .Lbad
    cmp %r13d,(%rax)
    jne .Lbad
    cmp expected(%rip),%r13d
    jne .Lbad
    # Reserve the standard TLSGD call slot for linker relaxation.
    data16 leaq mask@tlsgd(%rip),%rdi
    .word 0x6666
    rex64 call __tls_get_addr@PLT
    mov %r13d,(%rax)
    leaq mask@tlsld(%rip),%rdi
    call __tls_get_addr@PLT
    cmp mask@dtpoff(%rax),%r13d
    jne .Lbad
    mov $1,%edi
    lea .Ltext(%rip),%rsi
    mov $24,%edx
    call write@PLT
    cmp $24,%eax
    jne .Lbad
    mov %r13d,%edi
    jmp .Lexit
.Lbad:
    mov $255,%edi
.Lexit:
    mov $60,%eax
    syscall
    ud2
.size _start,.-_start
.section .rodata
.Ltext:
    .ascii "Bool.xor3 8/8 mask=0x96\n"
.section .note.GNU-stack,"",@progbits
