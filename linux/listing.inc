# SPDX-License-Identifier: Apache-2.0
# Linux ELF64 listing. No symbol lookup outside the given relocatable file.
# R12D = section index, R13 = section header, RDI = bounded text cursor.
.section .rodata
list_title:
    .ascii "LeanAsm  elf-x86-64   Intel   |   listing only\n"
    .ascii "Offsets and bytes in hex. RELA addends are signed decimal, before RIP adjustment.\n"
    .asciz "Use ordinary lean-object output for reassembly.\n\n"
list_code:   .asciz "Disassembly of section "
list_size:   .asciz "   bytes "
list_column: .asciz "offset    file      machine bytes                                       instruction\n"
list_space:  .asciz "  "
list_refs:   .asciz "Relocations of section "
list_fields: .asciz "offset    file      type                    symbol index, addend and target\n"
list_ptr:    .asciz "R_X86_64_64             "
list_pcrel:  .asciz "R_X86_64_PC32           "
list_plt:    .asciz "R_X86_64_PLT32          "
list_got:    .asciz "R_X86_64_REX_GOTPCRELX  "

.text
.equ RC_LIST_SIZE,32
.equ RC_LIST_FILE,24
.set rc_chars,ef_digits
.include "lean4/listing-x64.inc"

# A nonempty table belongs to SHT_PROGBITS. A successful section pass
# validated all records, including offsets in data sections. A pool section
# cannot have relocations. Revisit the explicit table, never a prior cursor.
.Llist_relocs:
    lea rax,[rip+ef_rela]
    mov rax,[rax+r12*8]
    test rax,rax
    jz .Lrc_ret
    mov rcx,[rax+32]
    test rcx,rcx
    jz .Lrc_ret
    mov rbp,[rip+ef_data]
    add rbp,[rax+24]
    add rcx,rbp
    cmp rcx,[rip+rc_endrel]
    jne .Lrc_bad
    rcput list_refs
    mov eax,r12d
    call .Lrc_number
    rcput list_space
    mov eax,[r13]
    call .Lef_lookup
    call .Lrc_text
    rcput rc_newline
    rcput list_fields
.Llist_entry:
    mov eax,[rbp]
    call .Llist_offsets
    mov eax,[rbp+8]
    lea rsi,[rip+list_ptr]
    cmp eax,1
    je 1f
    lea rsi,[rip+list_pcrel]
    cmp eax,2
    je 1f
    lea rsi,[rip+list_plt]
    cmp eax,4
    je 1f
    lea rsi,[rip+list_got]
    cmp eax,42
    jne .Lrc_bad
1:  call .Lrc_text
    mov eax,[rbp+12]
    call .Lrc_number
    rcput list_space
    mov rax,[rbp+16]
    test rax,rax
    jns 2f
    rcchar 45
    neg rax                       # unsigned magnitude, including INT64_MIN
2:  call .Lrc_number
    rcput list_space
    mov edx,[rbp+8]
    mov eax,[rbp+12]
    call .Lef_ref
    rcput rc_newline
    add rbp,24
    cmp rbp,[rip+rc_endrel]
    jb .Llist_entry
    ret
