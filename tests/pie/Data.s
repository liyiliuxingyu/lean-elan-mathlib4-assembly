# SPDX-License-Identifier: Apache-2.0
.section .rodata
.balign 4
.globl expected
.type expected,@object
expected: .long 150
.size expected,.-expected
.section .tbss,"awT",@nobits
.balign 4
.globl mask
.type mask,@tls_object
mask: .zero 4
.size mask,.-mask
.section .init,"ax",@progbits
    ret
.section .fini,"ax",@progbits
    ret
.section .note.GNU-stack,"",@progbits
