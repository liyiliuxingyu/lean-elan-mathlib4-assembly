# SPDX-License-Identifier: Apache-2.0
# Win64 portable COFF listing. Called only from the checked recovery path.
# R12D is the one-based section number, R13 its header. RDI advances on
# output. Offsets here belong to an object file, never to a loaded image.
.section .rdata,"dr"
list_title:
    .ascii "LeanAsm  coff-x86-64   Intel   |   listing only\n"
    .ascii "Offsets and bytes in hex. File offsets include the COFF headers.\n"
    .asciz "Use ordinary lean-object output for reassembly.\n\n"
list_code:   .asciz "Disassembly of section "
list_size:   .asciz "   bytes "
list_column: .asciz "offset    file      machine bytes                                       instruction\n"
list_space:  .asciz "  "
list_refs:   .asciz "Relocations of section "
list_fields: .asciz "offset    file      type                      symbol index and target\n"
list_ptr:    .asciz "IMAGE_REL_AMD64_ADDR64    "
list_rva:    .asciz "IMAGE_REL_AMD64_ADDR32NB  "
list_rel:    .asciz "IMAGE_REL_AMD64_REL32     "

.text
.equ RC_LIST_SIZE,16
.equ RC_LIST_FILE,20
.include "lean4/listing-x64.inc"

# A successful section pass consumed its entire relocation table. Revisit
# that validated span. Each symbol is resolved through the original checker,
# so section aliases and named external symbols print as in Program.s.
.Llist_relocs:
    mov eax,[r13+24]
    add rax,[rip+rc_data]
    cmp rax,[rip+rc_endrel]
    jae .Lrc_ret
    push rbp
    mov rbp,rax
    rcput list_refs
    mov eax,r12d
    call .Lrc_number
    rcput rc_newline
    rcput list_fields
.Llist_entry:
    mov eax,[rbp]
    call .Llist_offsets
    movzx eax,word ptr [rbp+8]
    lea rsi,[rip+list_ptr]
    cmp eax,1
    je 1f
    lea rsi,[rip+list_rva]
    cmp eax,3
    je 1f
    lea rsi,[rip+list_rel]
    cmp eax,4
    jne .Lrc_bad
1:  call .Lrc_text
    mov eax,[rbp+4]
    call .Lrc_number
    rcput list_space
    mov eax,[rbp+4]
    call .Lrc_ref
    rcput rc_newline
    add rbp,10
    cmp rbp,[rip+rc_endrel]
    jb .Llist_entry
    pop rbp
    ret
