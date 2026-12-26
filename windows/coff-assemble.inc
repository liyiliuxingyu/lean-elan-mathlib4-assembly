# SPDX-License-Identifier: Apache-2.0
# AMD64 COFF object writer for the canonical sources from lean-object.
# Private SysV ABI: RDI source, RSI length, RDX disjoint output, RCX capacity.
# A positive value is the object length. -1 means an unsupported source,
# -2 means capacity exceeded. No input code, includes or directives execute.
# One module at a time. Object headers always have a zero timestamp.
.intel_syntax noprefix
.equ LEANASM_COFF,1
.include "lean4/amd64-encode.inc"
.equ CA_MAX_SECTIONS,32767
.equ CA_MAX_NAMES,262144
.equ CA_MAX_REFS,262144
.equ CA_MAX_RAW,16777216
.equ CA_MAX_SIG,131072
.equ CA_MAX_INPUT,134217728

# Interned names never point outside the input or the three default names.
.equ CN_PTR,0
.equ CN_LEN,8
.equ CN_STR,12                     # 0 inline, -1 queued, else string table offset
.equ CN_SYM,16                     # COFF symbol index plus one
.equ CN_ROLE,20                    # 1 referenced, 2 definition, 3 branch, 4 section
.equ CN_SECTION,24
.equ CN_VALUE,28
.equ CS_NAME,0
.equ CS_KEY,8
.equ CS_PARENT,16
.equ CS_RAW,24
.equ CS_SIZE,28
.equ CS_FIRST,32
.equ CS_REFS,36
.equ CS_FLAGS,40
.equ CS_SELECT,44
.equ CS_STORAGE,45
.equ CS_TYPE,46
.equ CS_ID,48
.equ CS_SYM,52
.equ CS_RELOCS,56
.equ CS_READY,60
.equ CS_GLOBAL,61
.equ CF_NAME,0
.equ CF_OFFSET,8
.equ CF_KIND,12                    # 0 local jump, 1 ADDR64, 3 ADDR32NB, 4 REL32
.equ CF_WIDTH,14
.equ CF_ADD,16

.bss
.balign 16
ca_stack:           .skip 8
ca_dest:            .skip 8
ca_capacity:        .skip 8
ca_end:             .skip 8
ca_next:            .skip 8
ca_file:            .skip 8
ca_def:             .skip 8
ca_strings:         .skip 8
ca_table:           .skip 8
ca_sections:        .skip 4
ca_names:           .skip 4
ca_symbols:         .skip 4
ca_long:            .skip 4
ca_undef:           .skip 4
ca_nrel:            .skip 4
ca_raw_used:        .skip 4
ca_nsig:            .skip 4
ca_file_len:        .skip 4
ca_def_class:       .skip 4
ca_signature:       .skip 4
ca_next_id:         .skip 4
ca_feature:         .skip 4
ca_symbols_at:      .skip 4
ca_crc_ready:       .skip 4
.globl lean_asm_error_line
lean_asm_error_line:.skip 4
ca_machine:         .skip 16
ca_fixup:           .skip 32
ca_crc:             .skip 256*4
ca_sec:             .skip CA_MAX_SECTIONS*64
ca_name:            .skip CA_MAX_NAMES*32
ca_hash:            .skip CA_MAX_NAMES*2*4
ca_order:           .skip CA_MAX_NAMES*8
ca_merge:           .skip CA_MAX_NAMES*8
ca_external:        .skip CA_MAX_NAMES*8
ca_used:            .skip 32768
ca_sig:             .skip CA_MAX_SIG*8
ca_refs:            .skip CA_MAX_REFS*24
ca_raw:             .skip CA_MAX_RAW

.section .rdata,"dr"
ca_top:
    .ascii "\t.def\t@feat.00;\n\t.scl\t3;\n\t.type\t0;\n\t.endef\n"
    .ascii "\t.globl\t@feat.00\n@feat.00 = 0\n\t.intel_syntax noprefix\n"
    .asciz "\t.file\t\""
ca_text:       .asciz ".text"
ca_data:       .asciz ".data"
ca_bss:        .asciz ".bss"
ca_addr:       .asciz ".llvm_addrsig"
ca_def_s:      .asciz ".def "
ca_class_s:    .asciz "; .scl "
ca_type_s:     .asciz "; .type 32; .endef"
ca_sec_s:      .asciz ".section "
ca_xr:         .asciz ",\"xr\""
ca_dr:         .asciz ",\"dr\""
ca_dw:         .asciz ",\"dw\""
ca_bw:         .asciz ",\"bw\""
ca_one:        .asciz ",one_only,"
ca_any:        .asciz ",discard,"
ca_assoc:      .asciz ",associative,"
ca_once:       .asciz ".linkonce discard"
ca_glob:       .asciz ".globl "
ca_align:      .asciz ".p2align "
ca_sec_alias:  .asciz ".Lsec"
ca_local:      .asciz ".Lbranch"
ca_byte:       .asciz ".byte "
ca_zero:       .asciz ".zero "
ca_long_s:     .asciz ".long "
ca_quad:       .asciz ".quad "
ca_rva:        .asciz ".rva "
ca_minus:      .asciz " - ."
ca_addrsig:    .asciz ".addrsig"
ca_sig_sym:    .asciz ".addrsig_sym "
ca_nops:       .asciz ".nops "
ca_hex:        .asciz "0x"
ca_comma:      .asciz ", "

.text
.macro ca_match name,fail
    lea rsi,[rip+\name]
    call .Lca_prefix
    jne \fail
.endm
.macro ca_need name
    ca_match \name,.Lca_bad
.endm
.macro ca_finished
    cmp r12,r13
    jne .Lca_bad
.endm
.macro ca_default name,len,flags
    call .Lca_new_section
    lea rsi,[rip+\name]
    mov edx,\len
    call .Lca_intern
    mov [r14+CS_NAME],rax
    mov dword ptr [r14+CS_FLAGS],\flags
    mov eax,[rip+ca_sections]
    mov [r14+CS_ID],eax
    lea rdx,[rip+ca_used]
    mov byte ptr [rdx+rax],1
    mov byte ptr [r14+CS_READY],1
.endm

.globl lean_asm_coff_x64
lean_asm_coff_x64:
    cld
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,8
    mov [rip+ca_stack],rsp
    mov dword ptr [rip+lean_asm_error_line],1
    cmp rsi,CA_MAX_INPUT
    ja .Lca_full
    test rsi,rsi
    jz .Lca_bad
    test rdi,rdi
    jz .Lca_bad
    test rdx,rdx
    jz .Lca_bad
    mov [rip+ca_dest],rdx
    mov [rip+ca_capacity],rcx
    mov r12,rdi
    lea r13,[rdi+rsi]
    mov [rip+ca_end],r13
    xor eax,eax
    lea rdi,[rip+ca_hash]
    mov ecx,CA_MAX_NAMES
    rep stosq
    lea rdi,[rip+ca_used]
    mov ecx,4096
    rep stosq
    .irp v,ca_sections,ca_names,ca_symbols,ca_long,ca_undef,ca_nrel,ca_raw_used,ca_nsig,ca_def_class,ca_signature
        mov [rip+\v],eax
    .endr
    mov [rip+ca_def],rax
    ca_default ca_text,5,0x60300020
    ca_default ca_data,5,0xc0300040
    ca_default ca_bss,4,0xc0300080
    mov dword ptr [rip+ca_next_id],4
    ca_need ca_top
    mov [rip+ca_file],r12
1:  cmp r12,r13
    jae .Lca_bad
    mov al,[r12]
    inc r12
    cmp al,34
    je 2f
    cmp al,32
    jb .Lca_bad
    cmp al,126
    ja .Lca_bad
    cmp al,92
    je .Lca_bad
    jmp 1b
2:  mov rax,r12
    sub rax,[rip+ca_file]
    dec rax
    jz .Lca_bad
    cmp rax,18
    ja .Lca_bad
    mov [rip+ca_file_len],eax
    cmp r12,r13
    jae .Lca_bad
    cmp byte ptr [r12],10
    jne .Lca_bad
    inc r12
    mov [rip+ca_next],r12
    mov dword ptr [rip+lean_asm_error_line],8
.Lca_loop:
    mov r12,[rip+ca_next]
    mov rcx,[rip+ca_end]
    sub rcx,r12
    jz .Lca_finish
    inc dword ptr [rip+lean_asm_error_line]
    mov rdi,r12
    mov al,10
    repne scasb
    mov [rip+ca_next],rdi
    mov r13,rdi
    jne 1f
    dec r13
1:  cmp r13,r12
    je .Lca_loop
    cmp byte ptr [r12],9
    jne .Lca_label
    inc r12
    cmp r12,r13
    je .Lca_bad
    cmp byte ptr [r12],46
    jne .Lca_instruction
    jmp .Lca_directive
.Lca_instruction:
    test dword ptr [r14+CS_FLAGS],0x20
    jz .Lca_bad
    cmp byte ptr [r14+CS_READY],2
    jne .Lca_bad
    mov rdi,r12
    mov rsi,r13
    sub rsi,r12
    lea rdx,[rip+ca_machine]
    lea rcx,[rip+ca_fixup]
    call lean_asm_encode_x64
    test eax,eax
    jz .Lca_bad
    mov ebx,eax
    mov edi,[rip+ca_raw_used]
    lea ecx,[rdi+rax]
    cmp ecx,CA_MAX_RAW
    ja .Lca_full
    lea rax,[rip+ca_raw]
    add rdi,rax
    lea rsi,[rip+ca_machine]
    mov ecx,ebx
    rep movsb
    mov edx,[rip+ca_fixup+8]
    test edx,edx
    jz .Lca_add_instruction
    mov rsi,[rip+ca_fixup+16]
    call .Lca_intern
    call .Lca_reference
    mov rcx,[rip+ca_fixup+24]
    mov edx,[rip+ca_fixup]
    movzx esi,byte ptr [rip+ca_fixup+4]
    mov r8d,4
    cmp dword ptr [rip+ca_fixup+12],1
    jne 1f
    cmp dword ptr [rax+CN_LEN],8
    jb 1f
    mov rdi,[rax+CN_PTR]
    movabs r9,0x68636e6172624c2e
    cmp [rdi],r9
    jne 1f
    xor r8d,r8d
    jmp 2f
1:  cmp esi,4
    jne .Lca_bad
    # COFF REL32 is relative to the end of the field; compensate for an
    # immediate following a RIP displacement in the same instruction.
    lea rdi,[rdx+4]
    sub rdi,rbx
    add rcx,rdi
    jo .Lca_bad
2:  add edx,[r14+CS_SIZE]
    call .Lca_fixup
.Lca_add_instruction:
    add [r14+CS_SIZE],ebx
    add [rip+ca_raw_used],ebx
    jmp .Lca_loop
.Lca_finish:
    cmp dword ptr [rip+ca_signature],1
    jne .Lca_bad
    cmp qword ptr [rip+ca_def],0
    jne .Lca_bad
    call .Lca_finalize
    jmp .Lca_return
.Lca_bad:
    mov rax,-1
    jmp .Lca_return
.Lca_full:
    mov rax,-2
.Lca_return:
    mov rsp,[rip+ca_stack]
    add rsp,8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

.include "windows/coff-names.inc"
.include "windows/coff-directives.inc"
.include "windows/coff-layout.inc"
