# SPDX-License-Identifier: Apache-2.0
# Reassemble trusted canonical Intel text into an ELF64 relocatable file.
# Private SysV ABI: RDI source, RSI size, RDX disjoint output, RCX capacity.
# Result is byte count, -1 unsupported input, or -2 resource limit. The
# scratch space is private to a single assembly operation at a time.
.intel_syntax noprefix
.equ CA_ELF,1
.include "lean4/amd64-encode.inc"
.equ CA_MAX_INPUT,134217728
.equ CA_MAX_NAMES,262144
.equ CA_MAX_REFS,262144
.equ CA_MAX_SIG,131072
.equ CA_MAX_RAW,16777216
.equ EA_MAX_SEC,0xfeff
.equ EA_MAX_POOL,1048576
.equ EA_MAX_RELA_NAMES,8388608
.equ EA_ADDSIG,0x6fff4c03
.equ CN_PTR,0
.equ CN_LEN,8
.equ CN_STR,12                     # 0 absent, -1 queued, else string table offset
.equ CN_SYM,16                     # ELF symbol index, 0 until assigned
.equ CN_ROLE,20                    # ELF info byte and private flags
.equ CN_SECTION,24
.equ CN_VALUE,28
# CN_ROLE uses the low byte for st_info.
.equ EA_SEEN,0x100
.equ EA_DEF,0x200
.equ EA_JUMP,0x400
.equ EA_SECTION,0x800
.equ EA_NEEDED,0x1000
.equ EA_SIZED,0x2000
.equ EA_TYPED,0x4000
.equ EA_REF,0x8000
# The section array is indexed by the final ELF section number. A
# relocation section, when present, immediately follows its owner here.
.equ ES_NAME,0
.equ ES_KIND,8
.equ ES_FLAGS,12
.equ ES_ALIGN,16
.equ ES_ENT,20
.equ ES_SIZE,24
.equ ES_RAW,28
.equ ES_FIRST,32
.equ ES_FIXES,36
.equ ES_COUNT,40
.equ ES_ID,44
.equ ES_START,48
.equ ES_READY,56
.equ ES_POOL,57
.equ ES_ALIGNED,58
.equ ES_OFFS,60
.equ CF_NAME,0
.equ CF_OFFSET,8
.equ CF_KIND,12                    # 0 local jump, 1 ADDR64, 2 PC32, 4 PLT32, 42 GOTPCRELX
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
ca_strings:         .skip 8
ca_table:           .skip 8
ea_headers:         .skip 8
ea_result:          .skip 8
ea_seen:            .skip 4
ea_locals:          .skip 4
ea_pools:           .skip 4
ea_rela_used:       .skip 4
ca_sections:        .skip 4
ca_names:           .skip 4
ca_symbols:         .skip 4
ca_long:            .skip 4
ca_nrel:            .skip 4
ca_raw_used:        .skip 4
ca_nsig:            .skip 4
ca_signature:       .skip 4
.globl lean_asm_error_line
lean_asm_error_line:.skip 4
ca_machine:         .skip 16
ca_fixup:           .skip 32
ea_pool:            .skip 4*8
ca_sec:             .skip EA_MAX_SEC*64
ca_name:            .skip CA_MAX_NAMES*32
ca_hash:            .skip CA_MAX_NAMES*2*4
ca_order:           .skip CA_MAX_NAMES*8
ca_merge:           .skip CA_MAX_NAMES*8
ea_symbols:         .skip CA_MAX_NAMES*8
ea_sizes:           .skip CA_MAX_NAMES*4
ca_sig:             .skip CA_MAX_SIG*8
ca_refs:            .skip CA_MAX_REFS*24
ea_rela_names:      .skip EA_MAX_RELA_NAMES
ca_raw:             .skip CA_MAX_RAW+4*EA_MAX_POOL

.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
ea_top:         .asciz "\t.intel_syntax noprefix\n\t.file\t\""
ea_text:        .asciz ".text"
ea_strtab:      .asciz ".strtab"
ea_symtab:      .asciz ".symtab"
ea_sig:         .asciz ".llvm_addrsig"
ea_stack:       .asciz ".note.GNU-stack"
ea_sect:        .asciz ".section "
ea_attr:        .asciz ",\""
ea_ax:          .asciz "ax"
ea_aw:          .asciz "aw"
ea_ams:         .asciz "aMS"
ea_am:          .asciz "aM"
ea_a:           .asciz "a"
ea_prog:        .asciz "\",@progbits"
ea_bss:         .asciz "\",@nobits"
ea_type:        .asciz ".type "
ea_glob:        .asciz ".globl "
ea_object:      .asciz ",@object"
ea_func:        .asciz ",@function"
ea_size:        .asciz ".size "
ea_align:       .asciz ".p2align "
ea_sec:         .asciz ".Lsec"
ea_jump:        .asciz ".Lbranch"
ea_cpi:         .asciz ".LCPI"
ea_byte:        .asciz ".byte "
ea_zero:        .asciz ".zero "
ea_asciz:       .asciz ".asciz \""
ea_long:        .asciz ".long "
ea_quad:        .asciz ".quad "
ea_minus:       .asciz " - ."
ea_addrsig:     .asciz ".addrsig"
ea_sig_sym:     .asciz ".addrsig_sym "
ea_nops:        .asciz ".nops "
ea_hex:         .asciz "0x"
ea_comma:       .asciz ", "
ea_ident:       .ascii "\177ELF\002\001\001\000"
ea_got:         .ascii "@GOTPCREL"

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
.macro ea_by_id reg,index
    mov \reg,\index
    shl \reg,6
    lea r11,[rip+ca_sec]
    add \reg,r11
.endm

.globl lean_asm_elf_x64
lean_asm_elf_x64:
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
    .irp v,ca_sections,ca_names,ca_symbols,ca_long,ca_nrel,ca_raw_used,ca_nsig,ca_signature,ea_seen,ea_locals,ea_pools,ea_rela_used
        mov [rip+\v],eax
    .endr
    ca_need ea_top
    mov rsi,r12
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
2:  cmp r12,r13
    jae .Lca_bad
    cmp byte ptr [r12],10
    jne .Lca_bad
    lea rdx,[r12-1]
    sub rdx,rsi
    call .Lca_intern
    mov [rip+ca_file],rax
    call .Lea_string
    inc r12
    mov [rip+ca_next],r12
    mov dword ptr [rip+lean_asm_error_line],2
    # Index zero is the null header. LLVM always creates an empty .text.
    mov dword ptr [rip+ca_sections],1
    lea rsi,[rip+ea_strtab]
    mov edx,7
    call .Lca_intern
    call .Lea_new
    mov dword ptr [r14+ES_KIND],3
    lea rsi,[rip+ea_text]
    mov edx,5
    call .Lca_intern
    call .Lea_new
    mov dword ptr [r14+ES_FLAGS],6
    mov dword ptr [r14+ES_ALIGN],4
    mov byte ptr [r14+ES_READY],1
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
    cmp dword ptr [rip+ca_signature],0
    jne .Lca_bad
    cmp dword ptr [r14+ES_ID],2
    jbe .Lca_bad
    cmp dword ptr [r14+ES_FLAGS],6
    jne .Lca_bad
    cmp byte ptr [r14+ES_READY],1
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
    call .Lea_alloc
    lea rsi,[rip+ca_machine]
    mov ecx,ebx
    rep movsb
    mov edx,[rip+ca_fixup+8]
    test edx,edx
    jz .Lca_loop
    mov rsi,[rip+ca_fixup+16]
    mov r15d,2                         # RIP-relative PC32
    cmp dword ptr [rip+ca_fixup+12],1
    je .Lea_direct
    cmp edx,9
    jbe .Lea_no_suffix
    lea rdi,[rsi+rdx-9]
    mov rax,[rip+ea_got]
    cmp [rdi],rax
    jne .Lea_no_suffix
    cmp byte ptr [rdi+8],76
    jne .Lea_no_suffix
    sub edx,9
    mov r15d,42                        # REX_GOTPCRELX
    jmp .Lea_no_suffix
.Lea_direct:
    mov r15d,4                         # PLT32 unless section-local
    cmp edx,8
    jb 1f
    movabs rax,0x68636e6172624c2e
    cmp [rsi],rax
    jne 1f
    xor r15d,r15d
    jmp .Lea_no_suffix
1:  cmp edx,4
    jbe .Lea_no_suffix
    cmp dword ptr [rsi+rdx-4],0x544c5040
    jne .Lea_no_suffix
    sub edx,4
.Lea_no_suffix:
    mov rdi,rsi
    mov ecx,edx
    mov al,64
    repne scasb
    je .Lca_bad
    call .Lca_intern
    mov edx,[r14+ES_SIZE]
    sub edx,ebx
    add edx,[rip+ca_fixup]
    mov esi,[rip+ca_fixup+4]
    mov rcx,[rip+ca_fixup+24]
    test r15d,r15d
    jz 1f
    cmp esi,4
    jne .Lca_bad
    mov edi,[rip+ca_fixup]
    sub rdi,rbx
    add rcx,rdi
    jo .Lca_bad
1:  mov r8d,r15d
    call .Lea_fix
    jmp .Lca_loop
.Lca_finish:
    cmp dword ptr [rip+ca_signature],1
    jne .Lca_bad
    call .Lea_finalize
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

.include "lean4/asm-names.inc"
.include "lean4/asm-strings.inc"
.include "linux/elf-directives.inc"
.include "linux/elf-fixups.inc"
.include "linux/elf-layout.inc"
