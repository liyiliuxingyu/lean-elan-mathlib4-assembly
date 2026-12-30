# SPDX-License-Identifier: Apache-2.0
# Relocatable ELF64 for the native x86-64 System V ABI. The entry point
# aliases the last function itself. Code is entirely position independent.
.section .rodata
.balign 16
.Lhdr:
    .byte 0x7f, 'E','L','F', 2,1,1,0
    .zero 8
    .short 1,62                        # ET_REL, EM_X86_64
    .long 1
    .quad 0,0,64                       # no program headers
    .long 0
    .short 64,0,0,64,6,4
    .zero 64                           # SHN_UNDEF
    .long .Ltext_name-.Lsection_names,1
    .quad 6,0,.Lelf_end-.Lhdr          # SHF_ALLOC | SHF_EXECINSTR
.Ltext_bytes:
    .quad 0
    .long 0,0
    .quad 16,0
    .long .Lsym_name-.Lsection_names,2
    .quad 0,0,.Lsymbols-.Lhdr,48
    .long 3,1                          # string table and first global
    .quad 8,24
    .long .Lstr_name-.Lsection_names,3
    .quad 0,0,.Lstrings-.Lhdr,.Lsection_names-.Lstrings
    .long 0,0
    .quad 1,0
    .long .Lshstr_name-.Lsection_names,3
    .quad 0,0,.Lsection_names-.Lhdr,.Lnames_end-.Lsection_names
    .long 0,0
    .quad 1,0
    .long .Lstack_name-.Lsection_names,1
    .quad 0,0,.Lelf_end-.Lhdr,0        # no executable-stack requirement
    .long 0,0
    .quad 1,0
.Lsymbols:
    .zero 24
    .long 1
    .byte 0x12,0                       # STB_GLOBAL, STT_FUNC
    .short 1
.Lentry_value:
    .quad 0,0
.Lstrings: .asciz "\0lean_u64_eval"
.Lsection_names: .byte 0
.Ltext_name: .asciz ".text"
.Lsym_name: .asciz ".symtab"
.Lstr_name: .asciz ".strtab"
.Lshstr_name: .asciz ".shstrtab"
.Lstack_name: .asciz ".note.GNU-stack"
.Lnames_end:
.if (.-.Lhdr) & 15
    .zero 16-((.-.Lhdr) & 15)
.endif
.Lelf_end:
.equ HEADER_SIZE,.Lelf_end-.Lhdr

.ifndef SCALAR_LINK
.text
.Lpart_export_last:
    mov dword ptr [rip+.Lobj_call],2
    ret
.Lselect_export:
    mov eax,[rsi+rdx*4]
    mov [rip+.Lobj_wrapper],eax
    mov dword ptr [rip+.Lobj_call],0
.Lpart_finish:
    ret

.Lformat_image:
    lea rdi,[rip+.Lobj_buffer]
    lea rsi,[rip+.Lhdr]
    mov ecx,HEADER_SIZE
    rep movsb
    lea rsi,[rip+.Lobj_buffer]
    mov edx,[rip+.Lobj_size]
    mov eax,[rip+.Lobj_wrapper]
    cmp eax,edx
    jae fail_syntax
    mov [rsi+(.Ltext_bytes-.Lhdr)],rdx
    mov [rsi+(.Lentry_value-.Lhdr)],rax
    lea r14,[rdx+HEADER_SIZE]
    sub rdx,rax
    mov [rsi+(.Lentry_value-.Lhdr)+8],rdx
    ret

# Refuse binary output to a terminal. ENOTTY is expected for files/pipes.
.Lcheck_stdout:
    sub rsp,64
    mov eax,16
    mov edi,1
    mov esi,0x5401
    mov rdx,rsp
    syscall
    cmp rax,-25
    setne al
    movzx eax,al
    add rsp,64
    ret
.endif
