# SPDX-License-Identifier: Apache-2.0
# Common state for a single CLI call. SysV ABI on both platforms.
# RDI input, RSI size, RDX output, RCX capacity. RAX bytes or -1/-2.
.intel_syntax noprefix
.include "lean4/image-layout.inc"
.include "lean4/image-inline.inc"
.bss
.balign 8
im_dest:    .skip 8
im_limit:   .skip 8
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.ifdef PAYLOAD_TEXT
im_coff_tag: .asciz ".field64 COFF\n"
im_elf_tag:  .asciz ".field64 ELF\n"
.else
.ifdef TABLE_TEXT
im_coff_tag: .asciz ".table64 COFF\n"
im_elf_tag:  .asciz ".table64 ELF\n"
.else
.ifdef SYMBOL_TEXT
im_coff_tag: .asciz ".typed64 COFF\n"
im_elf_tag:  .asciz ".typed64 ELF\n"
.else
.ifdef RELOC_TEXT
im_coff_tag: .asciz ".reloc64 COFF\n"
im_elf_tag:  .asciz ".reloc64 ELF\n"
.else
im_coff_tag: .asciz ".image64 COFF\n"
im_elf_tag:  .asciz ".image64 ELF\n"
.endif
.endif
.endif
.endif
im_data:     .asciz "\t.hex "
im_code:     .asciz "\t.code "
im_endcode:  .asciz "\t.endcode"
im_end:      .asciz "\t.end"
.text
.macro im_enter
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,8
    mov [rip+im_saved],rsp
    test rdi,rdi
    jz .Lim_bad
    test rdx,rdx
    jz .Lim_bad
    mov [rip+im_dest],rdx
    add rdx,rcx
    jc .Lim_bad
    mov [rip+im_limit],rdx
.endm
.Lim_bad:
    mov rax,-1
    jmp .Lim_leave
.Lim_full:
    mov rax,-2
.Lim_leave:
    mov rsp,[rip+im_saved]
    add rsp,8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
