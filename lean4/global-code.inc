# SPDX-License-Identifier: Apache-2.0
# Leaf entries never touch RSP or any nonvolatile register. A cold path
# tail jump passes the original return address and Win64 home area.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lload_code:     .byte 0x48,0x8b,0x05,0,0,0,0,0xc3
.Lvalue_code:    .byte 0x48,0x8d,0x05,0,0,0,0,0xc3
.Lwin_once:
    .byte 0x48,0x8d,0x0d,0,0,0,0
    .byte 0x48,0x8d,0x15,0,0,0,0
    .byte 0x83,0x3a,0x01,0x75,0x04,0x48,0x8b,0x01,0xc3
    .byte 0x4c,0x8d,0x05,0,0,0,0,0xe9,0,0,0,0
.Lsysv_once:
    .byte 0x48,0x8d,0x3d,0,0,0,0
    .byte 0x48,0x8d,0x35,0,0,0,0
    .byte 0x83,0x3e,0x01,0x75,0x04,0x48,0x8b,0x07,0xc3
    .byte 0x48,0x8d,0x15,0,0,0,0,0xe9,0,0,0,0
.equ ONCE_SIZE,.-.Lsysv_once
.if ONCE_SIZE != 35
.error "bad once length"
.endif
.Lsites:     .long 3,10,26,31
.Lprefix:    .ascii "__leanasm_cell_"
.equ PREFIX_LEN,.-.Lprefix
.Lcold:      .ascii "lean_obj_once_cold"
.equ COLD_LEN,.-.Lcold
.Lhead_w:    .asciz "# COFF\n.intel_syntax noprefix\n.text\n.globl "
.Lhead_e:    .asciz "# ELF\n.intel_syntax noprefix\n.text\n.globl "
.Ldef_w:     .asciz "\n.def "
.Ldef_e:     .asciz "\n.type "
.Ltype_w:    .asciz "; .scl 2; .type 32; .endef\n"
.Ltype_e:    .asciz ",@function\n"
.Lcolon:     .asciz ":\n"
.Lload_asm:  .asciz "    mov rax, QWORD PTR [rip+"
.Lvalue_asm: .asciz "    lea rax, [rip+"
.Lloc_w:     .asciz "    lea rcx, [rip+"
.Lloc_e:     .asciz "    lea rdi, [rip+"
.Ltok_w:     .asciz "]\n    lea rdx, [rip+"
.Ltok_e:     .asciz "]\n    lea rsi, [rip+"
.Ltest_w:    .asciz "]\n    cmp DWORD PTR [rdx], 1\n    jne 1f\n    mov rax, QWORD PTR [rcx]\n    ret\n1:\n    lea r8, [rip+"
.Ltest_e:    .asciz "]\n    cmp DWORD PTR [rsi], 1\n    jne 1f\n    mov rax, QWORD PTR [rdi]\n    ret\n1:\n    lea rdx, [rip+"
.Ljump:      .asciz "]\n    jmp lean_obj_once_cold\n"
.Lfinish:    .asciz "]\n    ret\n"
.Lsize_e:    .asciz ".size "
.Ldiff_e:    .asciz ",.-"
.Lend_e:     .asciz "\n.section .note.GNU-stack,\"\",@progbits\n"

.text
# Local dependencies are exported later by an alias in the owning module.
# The compiler never guesses the name of a different defining module.
.macro prefix
    lea rsi, [rip+.Lprefix]
    mov ecx, PREFIX_LEN
    rep movsb
.endm
.macro base_name
    lea rsi, [rip+callee]
    mov ecx, [rip+callee_size]
    rep movsb
.endm
.macro begin_ref n
    lea rdi, [rip+ref_data+\n*STRIDE]
    mov rdx, rdi
.endm
.macro end_ref n
    sub rdi, rdx
    mov [rip+ref_size+4*\n], edi
.endm
.Lmake_refs:
    mov dword ptr [rip+ref_count], 1
    begin_ref 0
    cmp dword ptr [rip+cell_kind], CELL_LOAD
    je 1f
    prefix
1:  base_name
    cmp dword ptr [rip+cell_kind], CELL_VALUE
    jne 2f
    lea rsi, [rip+.Ls_value]
    mov ecx, 6
    rep movsb
2:  end_ref 0
    cmp dword ptr [rip+cell_kind], CELL_ONCE
    jne 3f
    mov dword ptr [rip+ref_count], 4
    begin_ref 1
    prefix
    base_name
    lea rsi, [rip+.Ls_once]
    mov ecx, 5
    rep movsb
    end_ref 1
    begin_ref 2
    prefix
    lea rsi, [rip+.Ls_init]
    mov ecx, 6
    rep movsb
    base_name
    end_ref 2
    begin_ref 3
    lea rsi, [rip+.Lcold]
    mov ecx, COLD_LEN
    rep movsb
    end_ref 3
3:  ret

.Lprint:
    lodsb
    test al, al
    jz 1f
    stosb
    jmp .Lprint
1:  ret
.macro print_cell label
    lea rsi, [rip+\label]
    call .Lprint
.endm
.macro os_string label
    lea rsi, [rip+\label\()_w]
    lea rax, [rip+\label\()_e]
    cmp dword ptr [rip+target], 0
    cmovne rsi, rax
    call .Lprint
.endm

.Lgenerate:
    call .Lmake_refs
    mov ecx, 8
    lea rsi, [rip+.Lload_code]
    cmp dword ptr [rip+cell_kind], CELL_LOAD
    je 1f
    lea rsi, [rip+.Lvalue_code]
    cmp dword ptr [rip+cell_kind], CELL_VALUE
    je 1f
    mov ecx, ONCE_SIZE
    lea rsi, [rip+.Lwin_once]
    lea rax, [rip+.Lsysv_once]
    cmp dword ptr [rip+target], 0
    cmovne rsi, rax
1:  lea rdi, [rip+code]
    mov [rip+code_size], ecx
    rep movsb
    lea rdi, [rip+assembly]
    os_string .Lhead
    print_cell symbol
    os_string .Ldef
    print_cell symbol
    os_string .Ltype
    print_cell symbol
    print_cell .Lcolon
    cmp dword ptr [rip+cell_kind], CELL_ONCE
    je 3f
    lea rsi, [rip+.Lload_asm]
    lea rax, [rip+.Lvalue_asm]
    cmp dword ptr [rip+cell_kind], CELL_VALUE
    cmove rsi, rax
    call .Lprint
    print_cell ref_data
    print_cell .Lfinish
    jmp 4f
3:  os_string .Lloc
    print_cell ref_data
    os_string .Ltok
    print_cell ref_data+STRIDE
    os_string .Ltest
    print_cell ref_data+2*STRIDE
    print_cell .Ljump
4:  cmp dword ptr [rip+target], 0
    je 5f
    print_cell .Lsize_e
    print_cell symbol
    print_cell .Ldiff_e
    print_cell symbol
    print_cell .Lend_e
5:  lea rdx, [rip+assembly]
    sub rdi, rdx
    mov [rip+text_size], edi
    ret

# Decode the spelling and form from the listing. The shared CLI compares
# the complete regenerated listing, so there is no general assembler here.
.Lliteral:
    mov al, [rdi]
    test al, al
    jz 1f
    cmp rsi, r13
    jae .Linvalid
    cmp [rsi], al
    jne .Linvalid
    inc rsi
    inc rdi
    jmp .Lliteral
1:  ret
.macro take_os label
    lea rdi, [rip+\label\()_w]
    lea rax, [rip+\label\()_e]
    cmp dword ptr [rip+target], 0
    cmovne rdi, rax
    call .Lliteral
.endm
.Ldecode_input:
    cmp eax, 4
    je .Lread_object
    cmp byte ptr [rsi+2], 'E'
    sete byte ptr [rip+target]
    take_os .Lhead
    call .Lsymbol
    take_os .Ldef
    mov eax, [rip+symbol_size]
    add rsi, rax
    take_os .Ltype
    mov eax, [rip+symbol_size]
    add rsi, rax
    lea rdi, [rip+.Lcolon]
    call .Lliteral
    # The guarded input has 64 trailing zero bytes.
    cmp byte ptr [rsi+4], 'm'
    jne 1f
    lea rdi, [rip+.Lload_asm]
    call .Lliteral
    jmp .Lread_ref
1:  cmp byte ptr [rsi+9], 'a'
    jne 2f
    mov dword ptr [rip+cell_kind], CELL_VALUE
    lea rdi, [rip+.Lvalue_asm]
    call .Lliteral
    jmp .Lread_ref
2:  mov dword ptr [rip+cell_kind], CELL_ONCE
    take_os .Lloc
.Lread_ref:
    cmp dword ptr [rip+cell_kind], CELL_LOAD
    je 1f
    lea rdi, [rip+.Lprefix]
    mov ecx, PREFIX_LEN
    lea rax, [rsi+rcx]
    cmp rax, r13
    jae .Linvalid
    repe cmpsb
    jne .Linvalid
1:  call .Lcallee
    cmp dword ptr [rip+cell_kind], CELL_VALUE
    jne .Lcheck_names
    mov eax, [rip+callee_size]
    sub eax, 6
    jbe .Linvalid
    lea rdi, [rip+callee]
    add rdi, rax
    lea rsi, [rip+.Ls_value]
    mov ecx, 6
    repe cmpsb
    jne .Linvalid
    mov [rip+callee_size], eax
    # Validate the stripped base separately. A suffix must not turn
    # an otherwise empty l_ or lp_ stem into an accepted identifier.
    mov byte ptr [rdi-6], 0
    lea rsi, [rip+callee]
    call .Lidentifier
    cmp ecx, [rip+callee_size]
    jne .Linvalid
    jmp .Lcheck_names
