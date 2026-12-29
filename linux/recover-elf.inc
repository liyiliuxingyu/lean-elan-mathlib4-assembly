# SPDX-License-Identifier: Apache-2.0
# Standalone reader for the project's LLVM x86-64 ELF relocatable modules.
# Private SysV entry. RDI = object, RSI = bytes, RDX = output, RCX = capacity,
# R8 = scratch with at least RSI bytes. Buffers must be disjoint. Returns the
# byte count, -1 for unsupported input or -2 for insufficient output space.
# Single-threaded. It never maps input executable or invokes an assembler.
.intel_syntax noprefix
.equ RC_PORTABLE,1
.equ RC_CODE_SIZE,32
.equ RC_RELOC_SIZE,24
.equ EF_LIMIT,134217728
.equ EF_MAX_SYMS,262144
.equ EF_MAX_SEC,65280
.equ EF_ADDRSIG,0x6fff4c03
.include "lean4/amd64-decode.inc"
.include "lean4/recover-text.inc"

.bss
.balign 16
ef_stack:       .skip 8
ef_data:        .skip 8
ef_size:        .skip 8
ef_begin:       .skip 8
ef_headers:     .skip 8
ef_strings:     .skip 8
ef_strings_len: .skip 8
ef_syms:        .skip 8
ef_nsec:        .skip 4
ef_nsym:        .skip 4
ef_index:       .skip 4
ef_fun:         .skip 4
ef_pending:     .skip 4
ef_label:       .skip 4
ef_stop:        .skip 4
ef_pool_item:   .skip 4
rc_limit:       .skip 8
rc_marks:       .skip 8
rc_endrel:      .skip 8
rc_insn:        .skip 2048
# Index zero means absent. Section lists are sorted by st_value.
ef_rela:        .skip EF_MAX_SEC*8
ef_head:        .skip EF_MAX_SEC*4
ef_pool_head:   .skip EF_MAX_SEC*4
ef_pool_tail:   .skip EF_MAX_SEC*4
ef_pool_flag:   .skip EF_MAX_SEC
ef_next:        .skip EF_MAX_SYMS*4
ef_pool_next:   .skip EF_MAX_SYMS*4

.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
rc_newline:     .asciz "\n"
rc_colon:       .asciz ":\n"
rc_sec:         .asciz ".Lsec"
rc_branch:      .asciz ".Lbranch"
ef_start:       .asciz "\t.intel_syntax noprefix\n\t.file\t\""
ef_quote:       .asciz "\"\n"
ef_strtab:      .asciz ".strtab"
ef_symtab:      .asciz ".symtab"
ef_text:        .asciz ".text"
ef_addrsig:     .asciz ".llvm_addrsig"
ef_section:     .asciz "\t.section "
ef_align:       .asciz "\t.p2align "
ef_flags:       .asciz ",\""
ef_a:           .asciz "a"
ef_aw:          .asciz "aw"
ef_ax:          .asciz "ax"
ef_am:          .asciz "aM"
ef_ams:         .asciz "aMS"
ef_prog:        .asciz "\",@progbits"
ef_nobits:      .asciz "\",@nobits"
ef_type:        .asciz "\t.type "
ef_global:      .asciz "\t.globl "
ef_object:      .asciz ",@object\n"
ef_function:    .asciz ",@function\n"
ef_sz:          .asciz "\t.size "
ef_quad:        .asciz "\t.quad "
ef_long:        .asciz "\t.long "
ef_minus:       .asciz " - ."
ef_plt:         .asciz "@PLT"
ef_got:         .asciz "@GOTPCREL"
ef_zero:        .asciz "\t.zero "
ef_asciz:       .asciz "\t.asciz \""
ef_byte:        .asciz "\t.byte "
ef_comma:       .asciz ", "
ef_hex:         .asciz "0x"
ef_digits:      .ascii "0123456789abcdef"
ef_sig:         .asciz "\t.addrsig\n"
ef_sig_sym:     .asciz "\t.addrsig_sym "

.text
.macro ef_symbol reg,index
    imul \reg,\index,24
    add \reg,[rip+ef_syms]
.endm
.macro ef_header reg,index
    imul \reg,\index,64
    add \reg,[rip+ef_headers]
.endm
.macro ef_named index,name
    mov eax,\index
    shl eax,6
    add rax,[rip+ef_headers]
    mov eax,[rax]
    call .Lef_lookup
    lea rdx,[rip+\name]
    call .Lef_equal
.endm

.globl lean_elf_recover_x64
lean_elf_recover_x64:
    cld
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp,8
    mov [rip+ef_stack],rsp
    cmp rsi,64
    jb .Lrc_bad
    cmp rsi,EF_LIMIT
    ja .Lrc_bad
    test rdi,rdi
    jz .Lrc_bad
    test rdx,rdx
    jz .Lrc_bad
    test r8,r8
    jz .Lrc_bad
    mov [rip+ef_data],rdi
    mov [rip+ef_size],rsi
    mov [rip+ef_begin],rdx
    add rcx,rdx
    jc .Lrc_full
    mov [rip+rc_limit],rcx
    mov [rip+rc_marks],r8
    call .Lef_init
    call .Lef_symbols
    call .Lef_constants
    mov rdi,[rip+ef_begin]
.ifdef RC_LISTING
    cmp dword ptr [rip+object_listing],0
    je .Lef_start
    rcput list_title
.Lef_start:
.endif
    rcput ef_start
    mov rdx,[rip+ef_syms]
    mov eax,[rdx+24]
    call .Lef_lookup
    call .Lrc_text
    rcput ef_quote
    mov dword ptr [rip+ef_index],3
    mov dword ptr [rip+ef_fun],0
.Lef_sections:
    mov r12d,[rip+ef_index]
    cmp r12d,[rip+ef_nsec]
    jae .Lef_done
    inc dword ptr [rip+ef_index]
    ef_header r13,r12
    call .Lef_section
.ifdef RC_LISTING
    cmp dword ptr [rip+object_listing],0
    je .Lef_sections
    call .Llist_relocs
.endif
    jmp .Lef_sections
.Lef_done:
    cmp dword ptr [rip+ef_pending],0
    jne .Lrc_bad
    mov rax,rdi
    sub rax,[rip+ef_begin]
    jmp .Lef_return
.Lrc_bad:
    mov rax,-1
    jmp .Lef_return
.Lrc_full:
    mov rax,-2
.Lef_return:
    mov rsp,[rip+ef_stack]
    add rsp,8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

rc_text_helpers

# A valid string table ends with NUL, so every in-range offset terminates.
.Lef_lookup:
    cmp rax,[rip+ef_strings_len]
    jae .Lrc_bad
    mov rsi,[rip+ef_strings]
    add rsi,rax
    ret
.Lef_equal:
    mov al,[rsi]
    cmp al,[rdx]
    jne .Lrc_bad
    inc rsi
    inc rdx
    test al,al
    jne .Lef_equal
    ret
.Lef_name:
    call .Lef_lookup
    cmp byte ptr [rsi],0
    je .Lrc_bad
    xor ecx,ecx
1:  movzx eax,byte ptr [rsi+rcx]
    test al,al
    jz .Lrc_ret
    cmp al,46
    je 3f
    cmp al,95
    je 3f
    cmp al,36
    je 3f
    cmp al,45
    je 3f                           # .note.GNU-stack and file names
    cmp al,48
    jb .Lrc_bad
    cmp al,57
    ja 2f
    test ecx,ecx
    jz .Lrc_bad
    jmp 3f
2:  or al,32
    cmp al,97
    jb .Lrc_bad
    cmp al,122
    ja .Lrc_bad
3:  inc ecx
    cmp ecx,65536
    ja .Lrc_bad
    jmp 1b

.Lef_init:
    mov rbx,[rip+ef_data]
    movabs rax,0x00010102464c457f
    cmp [rbx],rax
    jne .Lrc_bad
    cmp qword ptr [rbx+8],0
    jne .Lrc_bad
    movabs rax,0x00000001003e0001
    cmp [rbx+16],rax
    jne .Lrc_bad
    mov rax,[rbx+24]
    or rax,[rbx+32]
    jnz .Lrc_bad
    cmp dword ptr [rbx+48],0
    jne .Lrc_bad
    movabs rax,0x0040000000000040
    cmp [rbx+52],rax
    jne .Lrc_bad
    cmp word ptr [rbx+62],1
    jne .Lrc_bad
    movzx ecx,word ptr [rbx+60]
    cmp ecx,5
    jb .Lrc_bad
    cmp ecx,EF_MAX_SEC
    jae .Lrc_bad
    mov [rip+ef_nsec],ecx
    mov rax,[rbx+40]
    cmp rax,64
    jb .Lrc_bad
    cmp rax,[rip+ef_size]
    jae .Lrc_bad
    lea rdx,[rbx+rax]
    mov [rip+ef_headers],rdx
    shl ecx,6
    add rax,rcx
    cmp rax,[rip+ef_size]
    jne .Lrc_bad
    xor eax,eax
    lea rdi,[rip+ef_rela]
    mov ecx,[rip+ef_nsec]
    rep stosq
    lea rdi,[rip+ef_head]
    mov ecx,[rip+ef_nsec]
    rep stosd
    lea rdi,[rip+ef_pool_head]
    mov ecx,[rip+ef_nsec]
    rep stosd
    lea rdi,[rip+ef_pool_flag]
    mov ecx,[rip+ef_nsec]
    rep stosb

    mov r13,[rip+ef_headers]
    xor r12d,r12d
.Lef_header:
    cmp qword ptr [r13+16],0
    jne .Lrc_bad
    mov rax,[r13+48]
    cmp rax,16
    ja .Lrc_bad
    lea rdx,[rax-1]
    test rax,rdx
    jnz .Lrc_bad
    mov rdx,[r13+32]
    cmp rdx,EF_LIMIT
    ja .Lrc_bad
    mov eax,[r13+4]
    cmp eax,8
    je .Lef_header_next
    add rdx,[r13+24]
    jc .Lrc_bad
    cmp rdx,[rbx+40]
    ja .Lrc_bad
    cmp eax,1
    je .Lef_header_next
    test r12d,r12d
    jnz 1f
    test eax,eax
    jnz .Lrc_bad
    jmp .Lef_header_next
1:  cmp eax,4
    je .Lef_rela_header
    cmp eax,3
    je .Lef_str_header
    mov ecx,[rip+ef_nsec]
    dec ecx
    cmp eax,2
    je .Lef_sym_header
    cmp eax,EF_ADDRSIG
    jne .Lrc_bad
    dec ecx
    cmp r12d,ecx
    jne .Lrc_bad
    jmp .Lef_header_next
.Lef_str_header:
    cmp r12d,1
    jne .Lrc_bad
    mov rax,[r13+32]
    test rax,rax
    jz .Lrc_bad
    mov [rip+ef_strings_len],rax
    mov rdx,[r13+24]
    add rdx,rbx
    mov [rip+ef_strings],rdx
    cmp byte ptr [rdx],0
    jne .Lrc_bad
    cmp byte ptr [rdx+rax-1],0
    jne .Lrc_bad
    jmp .Lef_header_next
.Lef_sym_header:
    cmp r12d,ecx
    jne .Lrc_bad
    cmp dword ptr [r13+40],1
    jne .Lrc_bad
    call .Lef_entries
    cmp eax,2
    jb .Lrc_bad
    cmp eax,EF_MAX_SYMS
    ja .Lrc_bad
    mov [rip+ef_nsym],eax
    mov rax,[r13+24]
    add rax,rbx
    mov [rip+ef_syms],rax
    jmp .Lef_header_next
.Lef_rela_header:
    call .Lef_entries
    mov eax,[r13+40]
    inc rax
    cmp eax,[rip+ef_nsec]
    jne .Lrc_bad
    mov eax,[r13+44]
    cmp eax,3
    jb .Lrc_bad
    cmp eax,[rip+ef_nsec]
    jae .Lrc_bad
    ef_header rdx,rax
    cmp dword ptr [rdx+4],1
    jne .Lrc_bad
    lea rdx,[rip+ef_rela]
    cmp qword ptr [rdx+rax*8],0
    jne .Lrc_bad
    mov [rdx+rax*8],r13
    mov rax,[r13+24]
    add rax,rbx
    mov rdx,[r13+32]
    add rdx,rax
1:  cmp rax,rdx
    jae .Lef_header_next
    cmp dword ptr [rax+4],0
    jne .Lrc_bad
    add rax,24
    jmp 1b
.Lef_header_next:
    add r13,64
    inc r12d
    cmp r12d,[rip+ef_nsec]
    jb .Lef_header
    # Check mandatory headers before any dereference of the indexed tables.
    mov rdx,[rip+ef_headers]
    cmp dword ptr [rdx+4],0
    jne .Lrc_bad
    cmp dword ptr [rdx+68],3
    jne .Lrc_bad
    cmp dword ptr [rdx+132],1
    jne .Lrc_bad
    cmp qword ptr [rdx+160],0
    jne .Lrc_bad
    cmp dword ptr [r13-60],2
    jne .Lrc_bad
    cmp dword ptr [r13-124],EF_ADDRSIG
    jne .Lrc_bad
    ef_named 1,ef_strtab
    ef_named 2,ef_text
    mov ebx,[rip+ef_nsec]
    sub ebx,2
    ef_named ebx,ef_addrsig
    inc ebx
    ef_named ebx,ef_symtab
    ret
.Lef_entries:
    cmp qword ptr [r13+56],24
    jne .Lrc_bad
    mov eax,[r13+32]
    xor edx,edx
    mov ecx,24
    div ecx
    test edx,edx
    jnz .Lrc_bad
    ret

.include "linux/recover-symbols.inc"
.include "linux/recover-sections.inc"

# ELF uses explicit signed addends. The PC-relative base is the relocated
# field, while x86 RIP points at the end of the instruction (after any imm).
.macro rc_check_kind
    cmp dword ptr [rbp+8],2
    je 7f
    cmp dword ptr [rbp+8],4
    je 7f
    cmp dword ptr [rbp+8],42
    jne .Lrc_bad
7:
.endm
.macro rc_expression
    mov ecx,[rbp]
    cmp dword ptr [r14+rcx],0
    jne .Lrc_bad
    mov edx,[rbp+8]
    mov eax,[rbp+12]
    call .Lef_ref
    mov eax,[rip+rc_next]
    sub eax,[rbp]
    add rax,[rbp+16]
    jo .Lrc_bad
    call .Lrc_delta
.endm
.macro rc_jump_number
    jmp .Lef_hex_number
.endm
.Lef_hex_number:
    sub rsp,16
    lea rsi,[rsp+15]
    mov byte ptr [rsi],0
    lea rcx,[rip+ef_digits]
1:  mov edx,eax
    and edx,15
    mov dl,[rcx+rdx]
    dec rsi
    mov [rsi],dl
    shr eax,4
    jnz 1b
    call .Lrc_text
    add rsp,16
    ret

.include "lean4/recover-x64.inc"
