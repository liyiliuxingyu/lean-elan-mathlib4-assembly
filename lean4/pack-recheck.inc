# SPDX-License-Identifier: Apache-2.0
# The full-file exporter verifies its original bytes immediately. In the
# other direction, ensure every byte of the source, including all comments
# and section numbers, is what we would export from the rebuilt object.
# The module, --images, --archive and --elan paths all use these buffers.
.bss
.balign 16
rp_compare: .skip PK_SOURCE
.text
.Lrp_exact:
    push rsi                           # source length
    call lean_asm_image_build
    test rax,rax
    jle .Lrp_return
    mov rsi,rax
    push rax                           # object length
    sub rsp,8
    lea rdi,[rip+pk_object]
    lea rdx,[rip+rp_compare]
    mov rcx,[rsp+16]
    call lean_asm_image_dump
    add rsp,8
    pop rdx
    pop rcx
    cmp rax,rcx
    jne .Lrp_noncanonical
    lea rdi,[rip+pk_source]
    lea rsi,[rip+rp_compare]
    repe cmpsb
    jne .Lrp_noncanonical
    mov rax,rdx
    ret
.Lrp_noncanonical:
    mov rax,-1
    ret
.Lrp_return:
    add rsp,8
    ret
