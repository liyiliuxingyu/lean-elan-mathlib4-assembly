# SPDX-License-Identifier: Apache-2.0
# These macros describe a relocatable object with one externally visible
# function and one required runtime entry. All offsets and lengths below
# are relative to the indicated table, never to the compiler's address.
# The host just selects the target layout and supplies the validated path.

.macro ext_source id, name, hook, root, win
.Lsrc\id\win:
    .ascii ".intel_syntax noprefix\n.text\n.globl \name\n"
.if \win
    .ascii ".def \name; .scl 2; .type 32; .endef\n"
.else
    .ascii ".type \name,@function\n"
.endif
    .ascii "\name:\n"
.if \root
.if \win
    .ascii "    lea rcx, [rip+.Lroot]\n"
.else
    .ascii "    lea rdi, [rip+.Lroot]\n"
.endif
.endif
    .ascii "    jmp \hook\n"
.if !\win
    .ascii ".size \name, .-\name\n"
.endif
.if \root
.if \win
    .ascii ".section .rdata,\"dr\"\n"
.else
    .ascii ".section .rodata,\"a\",@progbits\n"
.endif
    .ascii ".balign 8\n.Lroot:\n"
    .ascii "    .quad 0xf900000000000000, 8, 8, 7\n    .asciz \""
.Lliteral\id\win:
    .ascii "Mathlib\"\n"
.endif
.if !\win
    .ascii ".section .note.GNU-stack,\"\",@progbits\n"
.endif
.Lend_src\id\win:
.endm

# The exported Lean ABI accepts the original unboxed parameters in
# platform registers. No local frame is required for either tail call.
.macro ext_code root, win
.if \root
    .byte 0x48,0x8d
.if \win
    .byte 0x0d                      # lea rcx, [rip+disp32]
.else
    .byte 0x3d                      # lea rdi, [rip+disp32]
.endif
    .long 0
.endif
    .byte 0xe9                      # jmp rel32
    .long 0
.endm

# COFF section definition (symbol and its 18-byte auxiliary entry).
.macro ext_section name, idx, size, rels
1:  .ascii "\name"
    .zero 8-(.-1b)
    .long 0
    .short \idx,0
    .byte 3,1
    .long \size
    .short \rels
    .zero 12
.endm

.macro ext_coff id, name, hook, root
.Lcoff\id:
    .short 0x8664,3+\root
    .long 0,.Lsym\id-.Lcoff\id,11+2*\root
    .short 0,4
    .ascii ".text\0\0\0"
    .quad 0
    .long 16,.Ltext\id-.Lcoff\id,.Lfix\id-.Lcoff\id,0
    .short 1+\root,0
    .long 0x60500020
    .ascii ".data\0\0\0"
    .zero 28
    .long 0xc0500040
    .ascii ".bss\0\0\0\0"
    .zero 28
    .long 0xc0500080
.if \root
    .ascii ".rdata\0\0"
    .quad 0
    .long 48,.Ldata\id-.Lcoff\id
    .zero 12
    .long 0x40500040
.endif
.Ltext\id:
    ext_code \root,1
    .fill 16-(.-.Ltext\id),1,0x90
.if \root
.Ldata\id:
    # Permanent Lean string. Header, byte size including NUL, capacity,
    # scalar count, seven ASCII bytes, NUL and section padding.
    .quad 0xf900000000000000,8,8,7
.Lcoff_path\id:
    .asciz "Mathlib"
    .zero 8
.endif
.Lfix\id:
.if \root
    .long 3,10                       # .rdata, IMAGE_REL_AMD64_REL32
    .short 4
.endif
    .long 1+7*\root,10+2*\root       # external runtime call
    .short 4
.Lsym\id:
    .ascii ".file\0\0\0"
    .long 0
    .short -2,0
    .byte 103,1
    .ascii "fake"                   # GNU as anonymous file record
    .zero 14
    .long 0,4,0
    .short 1,32
    .byte 2,1
    .zero 18
    ext_section .text,1,5+7*\root,1+\root
    ext_section .data,2,0,0
    ext_section .bss,3,0,0
.if \root
    ext_section .rdata,4,40,0
.endif
    .long 0,.Lhook\id-.Lstrings\id,0
    .short 0,0
    .byte 2,0
.Lstrings\id:
    .long .Lcoff_end\id-.Lstrings\id
    .asciz "\name"
.Lhook\id:
    .asciz "\hook"
.Lcoff_end\id:
.endm

# One 64-byte section header. Relative file offsets are computed from
# local labels. Use 1 for the alignment of a byte stream.
.macro ext_sh idx, ty, flags, offset, length, link=0, info=0, align=1, stride=0
    .long \idx,\ty
    .quad \flags,0,\offset,\length
    .long \link,\info
    .quad \align,\stride
.endm

.macro ext_elf id, name, hook, root
.balign 8,0
.Lelf\id:
    .ascii "\177ELF"
    .byte 2,1,1
    .zero 9
    .short 1,62
    .long 1
    .quad 0,0,.Lsh\id-.Lelf\id
    .long 0
    .short 64,0,0,64,10+\root,9+\root
.Letext\id:
    ext_code \root,0
.Ledone\id:
.if \root
.balign 8,0
.Lero\id:
    .quad 0xf900000000000000,8,8,7
.Lelf_path\id:
    .asciz "Mathlib"
.endif
.Lestack\id:
.balign 8,0
.Lprop\id:
    # GNU as x86 used-note on the pinned Alpine x86-64 assembler.
    .long 4,32,5
    .asciz "GNU"
    .long 0xc0010002,4,1,0,0xc0010001,4,1,0
.Lesym\id:
    .zero 24
.if \root
    .long 0
    .byte 3,0
    .short 5
    .quad 0,0
.endif
    .long 1
    .byte 18,0
    .short 1
    .quad 0,.Ledone\id-.Letext\id
    .long .Lehook\id-.Lestr\id
    .byte 16,0
    .short 0
    .quad 0,0
.Lestr\id:
    .byte 0
    .asciz "\name"
.Lehook\id:
    .asciz "\hook"
.Leendstr\id:
.balign 8,0
.Lerela\id:
.if \root
    .quad 3,0x100000002,-4           # R_X86_64_PC32 to .rodata
.endif
    .quad 1+7*\root,((2+\root)<<32)+4,-4  # R_X86_64_PLT32
.Leshnames\id:
    .ascii "\0.symtab\0.strtab\0.shstrtab\0.rela.text\0.data\0.bss\0"
.if \root
    .asciz ".rodata"
.endif
    .asciz ".note.GNU-stack"
    .asciz ".note.gnu.property"
.Leendnames\id:
.balign 8,0
.Lsh\id:
    .zero 64
    ext_sh 32,1,6,.Letext\id-.Lelf\id,.Ledone\id-.Letext\id
    ext_sh 27,4,64,.Lerela\id-.Lelf\id,24+24*\root,7+\root,1,8,24
    ext_sh 38,1,3,.Ledone\id-.Lelf\id,0
    ext_sh 44,8,3,.Ledone\id-.Lelf\id,0
.if \root
    ext_sh 49,1,2,.Lero\id-.Lelf\id,40,0,0,8
.endif
    ext_sh 49+8*\root,1,0,.Lestack\id-.Lelf\id,0
    ext_sh 65+8*\root,7,2,.Lprop\id-.Lelf\id,48,0,0,8
    ext_sh 1,2,0,.Lesym\id-.Lelf\id,.Lestr\id-.Lesym\id,8+\root,1+\root,8,24
    ext_sh 9,3,0,.Lestr\id-.Lelf\id,.Leendstr\id-.Lestr\id
    ext_sh 17,3,0,.Leshnames\id-.Lelf\id,.Leendnames\id-.Leshnames\id
.Lelf_end\id:
.endm

# A record stores the exact source size, symbol and hash. Its final
# four triples are (start, total size, optional string slot) in source
# Win64, source SysV, COFF and ELF order. No input can select a jump
# target or an arbitrary output symbol.
.macro ext_triple record, begin, end, path, root
    .long \begin-\record,\end-\begin
.if \root
    .long \path-\begin
.else
    .long 0
.endif
.endm

.macro ext_unit id, name, hook, root, length
.Lrecord\id:
    .long \length,.Lexname\id-.Lrecord\id,.Lexend\id-.Lexname\id
    .long .Ldigest\id-.Lrecord\id
    ext_triple .Lrecord\id,.Lsrc\id\()1,.Lend_src\id\()1,.Lliteral\id\()1,\root
    ext_triple .Lrecord\id,.Lsrc\id\()0,.Lend_src\id\()0,.Lliteral\id\()0,\root
    ext_triple .Lrecord\id,.Lcoff\id,.Lcoff_end\id,.Lcoff_path\id,\root
    ext_triple .Lrecord\id,.Lelf\id,.Lelf_end\id,.Lelf_path\id,\root
.Lexname\id:
    .ascii "\name"
.Lexend\id:
    ext_source \id,\name,\hook,\root,1
    ext_source \id,\name,\hook,\root,0
    ext_coff \id,\name,\hook,\root
    ext_elf \id,\name,\hook,\root
.endm
