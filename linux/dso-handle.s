# SPDX-License-Identifier: Apache-2.0
# A main executable's private __cxa_atexit handle. The custom link uses
# musl's Scrt1.o and no GCC crtbeginS.o. This is not a shared library.
.section .data.rel.ro,"aw",@progbits
.balign 8
.globl __dso_handle
.hidden __dso_handle
.type __dso_handle,@object
__dso_handle:
    .quad 0
.size __dso_handle,.-__dso_handle
.section .note.GNU-stack,"",@progbits
