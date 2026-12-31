# SPDX-License-Identifier: Apache-2.0
# Reconstruct x86-64 relocations from textual records, in the original order.
.intel_syntax noprefix
.equ SCALAR_ELF,1
.equ PIE_TEXT_OUTPUT,1
.equ RELOC_TEXT,1
.ifdef ELAN_TEXT
.equ RT_LIMIT,167772160                 # 160 MiB for a Rust metadata listing
.else
.equ RT_LIMIT,100663296                 # 96 MiB of text
.endif
.ifdef WIN64
.equ LEANASM_COFF,1
.section .rdata,"dr"
.else
.section .rodata
.endif
rt_help:
.ifdef PAYLOAD_TEXT
.ifdef RELOC_LIBRARY
    .ascii "Usage: lean-fieldlib archive SIZE8 SHA256 INPUT.s NEW.a\n"
    .ascii "SIZE8 and SHA256 are lowercase hex. Use eight digits for the byte count.\n"
    .ascii "       lean-fieldlib dump INPUT.o NEW.s\n"
    .ascii "       lean-fieldlib build INPUT.s NEW.o\n"
    .ascii "       lean-fieldlib check INPUT.o INPUT.s\n"
    .ascii "       lean-fieldlib dump-all OBJECTS NEW-TEXT\n"
    .ascii "       lean-fieldlib build-all TEXT NEW-OBJECTS\n"
    .asciz "Trusted AMD64 COFF/ELF .field64 including section payloads and padding.\n"
.else
.ifdef FIELD_VIEW
    .ifdef ELAN_TEXT
    .ascii "Elan ELF profile. 64 MiB object, 160 MiB text.\n"
    .ascii "Usage: lean-elan-view list INPUT.o NEW.txt\n"
    .ascii "       lean-elan-view list-all OBJECTS NEW-VIEWS\n"
    .ascii "       lean-elan-view dump INPUT.o NEW.s\n"
    .ascii "       lean-elan-view build INPUT.s NEW.o\n"
    .ascii "       lean-elan-view check INPUT.o INPUT.s\n"
    .ascii "       lean-elan-view dump-all OBJECTS NEW-TEXT\n"
    .ascii "       lean-elan-view build-all TEXT NEW-OBJECTS\n"
    .else
    .ascii "Usage: lean-fieldview list INPUT.o NEW.txt\n"
    .ascii "       lean-fieldview list-all OBJECTS NEW-VIEWS\n"
    .ascii "       lean-fieldview dump INPUT.o NEW.s\n"
    .ascii "       lean-fieldview build INPUT.s NEW.o\n"
    .ascii "       lean-fieldview check INPUT.o INPUT.s\n"
    .ascii "       lean-fieldview dump-all OBJECTS NEW-TEXT\n"
    .ascii "       lean-fieldview build-all TEXT NEW-OBJECTS\n"
    .endif
    .asciz "Trusted AMD64 COFF/ELF .field64 including section payloads and padding.\n"
.else
    .ascii "Usage: lean-fields dump INPUT.o NEW.s\n"
    .ascii "       lean-fields build INPUT.s NEW.o\n"
    .ascii "       lean-fields check INPUT.o INPUT.s\n"
    .ascii "       lean-fields dump-all OBJECTS NEW-TEXT\n"
    .ascii "       lean-fields build-all TEXT NEW-OBJECTS\n"
    .asciz "Trusted AMD64 COFF/ELF .field64 including section payloads and padding.\n"
.endif
.endif
.else
.ifdef TABLE_TEXT
    .ascii "Usage: lean-table dump INPUT.o NEW.s\n"
    .ascii "       lean-table build INPUT.s NEW.o\n"
    .ascii "       lean-table check INPUT.o INPUT.s\n"
    .ascii "       lean-table dump-all OBJECTS NEW-TEXT\n"
    .ascii "       lean-table build-all TEXT NEW-OBJECTS\n"
    .ascii "Trusted AMD64 COFF/ELF. .table64 headers, strings, symbols and relocations.\n"
    .asciz "Batch streams have up to 8192 records and 192 MiB of data. New paths only.\n"
.else
.ifdef SYMBOL_TEXT
    .ascii "Usage: lean-symbol dump INPUT.o NEW.s\n"
    .ascii "       lean-symbol build INPUT.s NEW.o\n"
    .ascii "       lean-symbol check INPUT.o INPUT.s\n"
    .ascii "Trusted x86-64 COFF/ELF to .typed64 symbols, auxiliaries and relocations.\n"
    .asciz "Byte-for-byte validation before creating a new output file.\n"
.else
.ifdef RELOC_LIBRARY
    .ascii "Usage: lean-library archive SIZE8 SHA256 INPUT.s NEW.a\n"
    .ascii "       lean-library dump INPUT.o NEW.s\n"
    .ascii "       lean-library build INPUT.s NEW.o\n"
    .ascii "       lean-library check INPUT.o INPUT.s\n"
    .ascii "SIZE8 and SHA256 are lowercase hex. Use eight digits for the byte count.\n"
    .asciz "Trusted .library, COFF, ELF and .reloc64 profiles. Outputs must be new.\n"
.else
.ifdef RELOC_Z
    .ascii "Usage: lean-reloc-z dump INPUT.o NEW.s\n"
    .ascii "       lean-reloc-z build INPUT.s NEW.o\n"
    .ascii "       lean-reloc-z check INPUT.o INPUT.s\n"
    .ascii "Trusted x86-64 COFF/ELF and zlib debug sections. Typed relocation tables in .reloc64.\n"
    .asciz "dump and build verify both directions before creating a file.\n"
.else
    .ascii "Usage: lean-reloc dump INPUT.o NEW.s\n"
    .ascii "       lean-reloc build INPUT.s NEW.o\n"
    .ascii "       lean-reloc check INPUT.o INPUT.s\n"
    .ascii "Trusted x86-64 COFF/ELF only. Typed relocation tables in .reloc64.\n"
    .asciz "dump and build verify both directions before creating a file.\n"
.endif
.endif
.endif
.endif
.endif
rt_helpopt: .asciz "--help"
rt_dumpopt: .asciz "dump"
rt_buildopt:.asciz "build"
rt_checkopt:.asciz "check"
.ifdef TABLE_TEXT
.ifdef PAYLOAD_TEXT
rt_ok:      .asciz "PASS - verified fields, payloads and all object bytes.\n"
.else
rt_ok:      .asciz "PASS - verified headers, strings, symbols, relocations and all object bytes.\n"
.endif
rt_fault:   .asciz "Invalid stream, section, string, symbol, relocation, instruction or noncanonical source.\n"
.else
.ifdef SYMBOL_TEXT
rt_ok:      .asciz "PASS - verified the complete object, symbols and relocations.\n"
rt_fault:   .asciz "Unsupported object, symbol, auxiliary, relocation or instruction, or noncanonical source.\n"
.else
rt_ok:      .asciz "PASS - verified the complete object and its relocation listing.\n"
rt_fault:   .asciz "Unsupported layout, instruction or relocation, or noncanonical source.\n"
.endif
.endif
rt_diff:    .asciz "Whole-file comparison failed.\n"
.ifdef TABLE_TEXT
.ifdef RELOC_LIBRARY
rt_readerr: .asciz "Cannot read file (32 MiB object, 96 MiB listing, 128 MiB library, 192 MiB batch).\n"
.else
.ifdef ELAN_TEXT
rt_readerr: .asciz "Cannot read file (64 MiB per object, 160 MiB per listing, 192 MiB per batch).\n"
.else
rt_readerr: .asciz "Cannot read file (32 MiB per object, 96 MiB per listing, 192 MiB per batch).\n"
.endif
.endif
.else
.ifdef SYMBOL_TEXT
rt_readerr: .asciz "Cannot read file or size exceeded (32 MiB object, 96 MiB listing).\n"
.else
.ifdef RELOC_LIBRARY
rt_readerr: .asciz "Cannot read file or size exceeded (32 MiB object, 96 MiB listing, 128 MiB library).\n"
.else
rt_readerr: .asciz "Cannot read file or size exceeded (16 MiB object, 96 MiB listing).\n"
.endif
.endif
.endif
rt_large:   .asciz "Unsupported size or insufficient memory.\n"
rt_exists:  .asciz "Cannot write output. Supply a new name.\n"

.bss
.balign 8
rt_argv: .skip 8
rt_data: .skip 8
rt_size: .skip 8
rt_text: .skip 8
rt_len:  .skip 8
rt_check:.skip 4
lean_asm_error_line: .skip 4

.include "lean4/amd64-decode.inc"
.include "lean4/image-dump.inc"
.equ PACK_FIXED,1                       # share the existing layout instance
.include "lean4/image-build.inc"
.include "lean4/reloc-records.inc"
.ifdef SYMBOL_TEXT
.include "lean4/symbol-records.inc"
.ifdef TABLE_TEXT
.include "lean4/table-records.inc"
.include "lean4/table-stream.inc"
.ifdef PAYLOAD_TEXT
.include "lean4/payload-records.inc"
.endif
.endif
.endif
.ifdef FIELD_VIEW
.include "lean4/field-view.inc"
.ifdef ELAN_TEXT
.include "lean4/amd64-elan.inc"
.endif
.endif
.include "linux/pie-io.inc"
.ifdef RELOC_LIBRARY
.include "windows/link-inputs.s"
.include "lean4/library-command.inc"
.endif

.text
.Lrt_equal:
    mov rsi,[rip+rt_argv]
    mov rsi,[rsi+8]
1:
    .ifdef WIN64
    lodsw
    cmp ax,127
    ja .Lpie_usage
    .else
    lodsb
    .endif
    cmp al,[rdi]
    jne 2f
    inc rdi
    test al,al
    jnz 1b
2:  ret

.Lpie_main:
    cld
    mov [rip+rt_argv],rsi
    cmp edi,2
    je .Lrt_help
    .ifdef RELOC_LIBRARY
    cmp edi,6
    je .Lla_main
    .endif
    cmp edi,4
    jne .Lpie_usage
    .ifdef TABLE_TEXT
    .ifdef FIELD_VIEW
    lea rdi,[rip+fv_list]
    call .Lrt_equal
    je .Lfv_list
    lea rdi,[rip+fv_all]
    call .Lrt_equal
    je .Lfv_all
    .endif
    lea rdi,[rip+ta_dump]
    call .Lrt_equal
    je .Lta_dump
    lea rdi,[rip+ta_build]
    call .Lrt_equal
    je .Lta_build
    .endif
    lea rdi,[rip+rt_buildopt]
    call .Lrt_equal
    je .Lrt_build
    lea rdi,[rip+rt_dumpopt]
    call .Lrt_equal
    je .Lrt_dump
    lea rdi,[rip+rt_checkopt]
    call .Lrt_equal
    jne .Lpie_usage
    mov dword ptr [rip+rt_check],1
.Lrt_dump:
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+16]
    mov esi,IM_MAX
    call .Lpie_load
    mov [rip+rt_data],rax
    mov [rip+rt_size],rdx
    mov edi,RT_LIMIT
    call .Lpie_reserve
    mov [rip+rt_text],rax
    mov rdx,rax
    mov ecx,RT_LIMIT
    mov rdi,[rip+rt_data]
    mov rsi,[rip+rt_size]
    call lean_asm_image_dump
    call .Lrt_positive
    mov [rip+rt_len],rax
    mov rdi,[rip+rt_size]
    call .Lpie_reserve
    mov rbx,rax
    mov rdx,rax
    mov rcx,[rip+rt_size]
    mov rdi,[rip+rt_text]
    mov rsi,[rip+rt_len]
    call lean_asm_image_build
    call .Lrt_positive
    cmp rax,[rip+rt_size]
    jne .Lrt_mismatch
    mov rsi,rbx
    mov rdi,[rip+rt_data]
    mov rcx,rax
    repe cmpsb
    jne .Lrt_mismatch
    cmp dword ptr [rip+rt_check],0
    jne .Lrt_check
    .ifdef FIELD_VIEW
    cmp dword ptr [rip+fv_flag],0
    jne .Lfv_single
    .endif
    mov rsi,[rip+rt_text]
    mov rdx,[rip+rt_len]
    jmp .Lrt_write

.Lrt_check:
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+24]
    mov esi,RT_LIMIT
    call .Lpie_load
    cmp rdx,[rip+rt_len]
    jne .Lrt_mismatch
    mov rsi,rax
    jmp .Lrt_compare

.Lrt_build:
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+16]
    mov esi,RT_LIMIT
    call .Lpie_load
    mov [rip+rt_text],rax
    mov [rip+rt_len],rdx
    mov edi,IM_MAX
    call .Lpie_reserve
    mov [rip+rt_data],rax
    mov rdx,rax
    mov ecx,IM_MAX
    mov rdi,[rip+rt_text]
    mov rsi,[rip+rt_len]
    call lean_asm_image_build
    call .Lrt_positive
    mov [rip+rt_size],rax
    # A second pass checks the type, spelling, section, symbol and all comments.
    mov rdi,[rip+rt_len]
    call .Lpie_reserve
    mov rbx,rax
    mov rdx,rax
    mov rcx,[rip+rt_len]
    mov rdi,[rip+rt_data]
    mov rsi,[rip+rt_size]
    call lean_asm_image_dump
    call .Lrt_positive
    cmp rax,[rip+rt_len]
    jne .Lrt_mismatch
    mov rsi,rbx
.Lrt_compare:
    mov rdi,[rip+rt_text]
    mov rcx,[rip+rt_len]
    repe cmpsb
    jne .Lrt_mismatch
    cmp dword ptr [rip+rt_check],0
    jne .Lrt_success
    mov rsi,[rip+rt_data]
    mov rdx,[rip+rt_size]
.Lrt_write:
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+24]
    call .Lpie_write
.Lrt_success:
    xor ebx,ebx
    lea rsi,[rip+rt_ok]
    jmp .Lpie_exit

.Lrt_positive:
    test rax,rax
    jle 1f
    ret
1:  cmp rax,-2
    je .Lpie_mem_bad
.Lrt_invalid:
    lea rsi,[rip+rt_fault]
    jmp .Lrt_error
.Lrt_help:
    lea rdi,[rip+rt_helpopt]
    call .Lrt_equal
    jne .Lpie_usage
    xor ebx,ebx
    lea rsi,[rip+rt_help]
    jmp .Lpie_exit
.Lpie_usage:
    mov ebx,2
    lea rsi,[rip+rt_help]
    jmp .Lpie_exit
.Lrt_mismatch:
    lea rsi,[rip+rt_diff]
    jmp .Lrt_error
.Lpie_open_bad:
    lea rsi,[rip+rt_readerr]
    jmp .Lrt_error
.Lpie_mem_bad:
    lea rsi,[rip+rt_large]
    jmp .Lrt_error
.Lpie_out_bad:
    lea rsi,[rip+rt_exists]
.Lrt_error:
    mov ebx,1
    jmp .Lpie_exit
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
