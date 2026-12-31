# SPDX-License-Identifier: Apache-2.0
# Assemble the project's trusted source-only export in one process. The
# platform frontend provides read, create, mkdir and memory operations.
# The checkout, Python, LLVM and an ar program are not run by this code.
# The private ABI uses System V register preservation on both platforms.
.intel_syntax noprefix
.ifdef RELOC_TEXT
.equ PK_SOURCE,100663296
.else
.equ PK_SOURCE,33554432
.endif
.equ PK_OBJECT,16777216
.equ PK_TABLE,8388608
.equ PK_META,65536
.equ PK_OFFSETS,4194304
.equ PK_PREFIX,67108864
.equ PK_LIMIT,1610612736
.equ PK_PROGRAMS,PK_PREFIX+PK_LIMIT
.equ PK_AREA,PK_PROGRAMS+5*PK_OBJECT
.equ PK_MAX_MODULE,200

.bss
.balign 16
pk_base:            .skip 8
pk_table_size:      .skip 8
pk_meta_size:       .skip 8
pk_meta_end:        .skip 8
pk_next:            .skip 8
pk_end:             .skip 8
pk_expected:        .skip 8
pk_archive:         .skip 8
pk_bytes:           .skip 8
pk_file:            .skip 8
pk_col:             .skip 7*8
pk_length:          .skip 7*4
pk_drivers:         .skip 5*4
pk_check:           .skip 4
pk_symbols:         .skip 4
pk_names:           .skip 4
pk_body:            .skip 4
pk_members:         .skip 4
pk_program:         .skip 4
pk_object_size:     .skip 4
pk_expected_count:  .skip 4
pk_found_init:      .skip 4
pk_driver_mask:     .skip 4
pk_sha:             .skip 32
pk_module:          .skip PK_MAX_MODULE+12
pk_text:            .skip 192
.balign 16
pk_meta:            .skip PK_META
pk_table:           .skip PK_TABLE
pk_source:          .skip PK_SOURCE
pk_object:          .skip PK_OBJECT

.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
pk_table_file:  .asciz "MODULES.tsv"
pk_meta_file:   .asciz "NATIVE.json"
pk_library:     .asciz "libLeanAsm.a"
pk_programs:    .asciz "programs"
pk_header:      .ascii "module\tkind\tpackage\tmember\tinitializer\tobject_sha256\timports\n"
.equ PK_HEADER,.-pk_header
pk_schema:      .asciz "\n  \"schema\": 1,"
pk_arch_key:    .asciz "\n  \"archive_sha256\": \""
pk_table_key:   .asciz "\n  \"modules_sha256\": \""
pk_members_key: .asciz "\n  \"members\": "
.ifdef PACK_FIXED
pk_platform: .asciz "\n  \"platform\": \""
pk_win: .asciz "\n  \"platform\": \"windows\","
pk_elf: .asciz "\n  \"platform\": \"linux\","
pk_win_target: .asciz "\n  \"target\": \"x86_64-w64-windows-gnu\"\n}"
pk_elf_target: .asciz "\n  \"target\": \"x86_64-unknown-linux-gnu\"\n}"
.else
.ifdef LEANASM_COFF
pk_platform:    .asciz "\n  \"platform\": \"windows\","
pk_target:      .asciz "\n  \"target\": \"x86_64-w64-windows-gnu\"\n}"
.else
pk_platform:    .asciz "\n  \"platform\": \"linux\","
pk_target:      .asciz "\n  \"target\": \"x86_64-unknown-linux-gnu\"\n}"
.endif
.endif
pk_paths:
    .asciz "programs/LakeMain.o"
    .asciz "programs/LeanChecker.o"
    .asciz "programs/LeanExport.o"
    .asciz "programs/LeanIR.o"
    .asciz "programs/Leanc.o"
    .byte 0
pk_dirs:
    .asciz "LICENSES"
    .asciz "LICENSES/sdk"
    .asciz "LICENSES/sdk/lean4"
    .asciz "LICENSES/packages"
    .asciz "LICENSES/packages/lean4"
    .asciz "LICENSES/packages/LeanSearchClient"
    .asciz "LICENSES/packages/Qq"
    .asciz "LICENSES/packages/aesop"
    .asciz "LICENSES/packages/batteries"
    .asciz "LICENSES/packages/importGraph"
    .asciz "LICENSES/packages/plausible"
    .asciz "LICENSES/packages/proofwidgets"
    .asciz "LICENSES/mathlib"
    .asciz "LICENSES/mathlib/lean4"
    .asciz "LICENSES/mathlib/mathlib"
    .byte 0
pk_license:
    .asciz "LICENSES/sdk/lean4/LICENSE"
    .asciz "LICENSES/sdk/lean4/LICENSES"
    .asciz "LICENSES/packages/lean4/LICENSE"
    .asciz "LICENSES/packages/lean4/LICENSES"
    .asciz "LICENSES/packages/LeanSearchClient/LICENSE"
    .asciz "LICENSES/packages/Qq/LICENSE"
    .asciz "LICENSES/packages/aesop/LICENSE"
    .asciz "LICENSES/packages/batteries/LICENSE"
    .asciz "LICENSES/packages/importGraph/LICENSE"
    .asciz "LICENSES/packages/plausible/LICENSE"
    .asciz "LICENSES/packages/proofwidgets/LICENSE"
    .asciz "LICENSES/mathlib/lean4/LICENSE"
    .asciz "LICENSES/mathlib/lean4/LICENSES"
    .asciz "LICENSES/mathlib/mathlib/LICENSE"
    .byte 0
pk_digits:      .ascii "0123456789abcdef"
pk_hash_label:  .asciz "SHA256 "
pk_match:       .asciz "MATCH: all objects and the indexed library verified.\n"
pk_progress:    .asciz " members verified\n"
pk_saved:       .asciz "Saved libLeanAsm.a and verified module files.\n"
pk_bad_meta:    .asciz "Missing or incompatible NATIVE.json or MODULES.tsv.\n"
pk_bad_row:     .asciz "Unsupported module row, member order or program name.\n"
pk_bad_code:    .asciz "Assembly failed or the required initializer is missing.\n"
pk_hash_error:  .asciz "Object SHA-256 differs from MODULES.tsv.\n"
pk_ar_error:    .asciz "Archive SHA-256 differs from NATIVE.json.\n"
pk_read_error:  .asciz "Cannot read the complete input file.\n"
pk_write_error: .asciz "Cannot create output. Use a new writable directory. Discard incomplete output.\n"
pk_full_error:  .asciz "Module pack limit exceeded or insufficient memory.\n"
pk_nl:          .asciz "\n"
pk_empty:       .byte 0

.text
# Begin with the canonical metadata. The manifest is a reproducibility
# check, not a signature. Only use a previously authenticated archive.
.Lpk_build:
    cld
    cmp dword ptr [rip+rp_mode],0
    jne .Lrp_start
    lea rdi,[rip+pk_meta_file]
    lea rsi,[rip+pk_meta]
    mov edx,PK_META
    call .Lpk_read
    mov [rip+pk_meta_size],rax
    lea rdi,[rip+pk_meta]
    add rdi,rax
    mov [rip+pk_meta_end],rdi
    lea rsi,[rip+pk_schema]
    call .Lpk_find
    lea rsi,[rip+pk_platform]
    call .Lpk_find
.ifdef PACK_FIXED
    cmp rax,[rip+pk_meta_end]
    jae .Lpk_meta
    cmp byte ptr [rax],'w'
    jne 1f
    lea rsi,[rip+pk_win]
    call .Lpk_find
    mov dword ptr [rip+fx_target],IM_COFF
    lea rsi,[rip+pk_win_target]
    jmp 2f
1:  lea rsi,[rip+pk_elf]
    call .Lpk_find
    mov dword ptr [rip+fx_target],IM_ELF
    lea rsi,[rip+pk_elf_target]
2:  call .Lpk_find
.else
    lea rsi,[rip+pk_target]
    call .Lpk_find
.endif
    lea rsi,[rip+pk_members_key]
    call .Lpk_find
    mov r12,rax
    mov r13,[rip+pk_meta_end]
    call .Lpk_uint
    cmp eax,1000000
    ja .Lpk_meta
    test eax,eax
    jz .Lpk_meta
    mov [rip+pk_expected_count],eax
    cmp r12,r13
    jae .Lpk_meta
    cmp byte ptr [r12],44
    jne .Lpk_meta
    lea rsi,[rip+pk_arch_key]
    call .Lpk_digest_field
    mov [rip+pk_expected],rax
.ifdef PACK_FIXED
    cmp dword ptr [rip+fx_export],0
    jne 2f
.endif
    call .Lpk_inventory
.ifdef PACK_FIXED
2:
.endif
    lea rdi,[rip+pk_table_file]
    lea rsi,[rip+pk_table]
    mov edx,PK_TABLE
    call .Lpk_read
    mov [rip+pk_table_size],rax
    # Explicit immediate for LLVM as well as GNU as. PK_HEADER is a label difference.
    cmp eax,OFFSET PK_HEADER
    jbe .Lpk_meta
    lea rsi,[rip+pk_table_key]
    call .Lpk_digest_field
    mov rdx,rax
    lea rdi,[rip+pk_table]
    mov rsi,[rip+pk_table_size]
    call .Lpk_hash
    jne .Lpk_meta
    lea rsi,[rip+pk_header]
    lea rdi,[rip+pk_table]
    mov ecx,OFFSET PK_HEADER
    repe cmpsb
    jne .Lpk_meta
    mov [rip+pk_next],rdi
    lea rax,[rip+pk_table]
    add rax,[rip+pk_table_size]
    mov [rip+pk_end],rax
    call .Lpk_reserve
    mov [rip+pk_base],rax
.ifdef PACK_FIXED
    cmp dword ptr [rip+fx_export],0
    jne .Lfx_to_text
.endif
    mov rdi,rax
    mov esi,PK_PREFIX
    call .Lpk_commit
.Lpk_loop:
    mov r12,[rip+pk_next]
    mov r13,[rip+pk_end]
    cmp r12,r13
    je .Lpk_finish
    call .Lpk_parse
    lea rdi,[rip+pk_module]
    lea rsi,[rip+pk_source]
    mov edx,PK_SOURCE
    call .Lpk_read
    lea rdi,[rip+pk_source]
    mov rsi,rax
    call .Lpk_auth
    mov rsi,rax
    lea rdi,[rip+pk_source]
    lea rdx,[rip+pk_object]
    mov ecx,PK_OBJECT
.ifdef PACK_FIXED
.ifdef RELOC_TEXT
    call .Lrp_exact
.else
    call lean_asm_image_build
.endif
.else
.ifdef LEANASM_COFF
    call lean_asm_coff_x64
.else
    call lean_asm_elf_x64
.endif
.endif
    cmp rax,-2
    je .Lpk_full
    test rax,rax
    jle .Lpk_bad
    mov [rip+pk_object_size],eax
    lea rdi,[rip+pk_object]
    mov esi,eax
    mov rdx,[rip+pk_col+5*8]
    call .Lpk_hash
    jne .Lpk_mismatch
.ifdef PACK_FIXED
    mov eax,[rip+im_type]
    cmp eax,[rip+fx_target]
    jne .Lpk_bad
    mov dword ptr [rip+pk_found_init],0
    call .Lrp_symbols
    cmp eax,1
    jne .Lpk_bad
.else
    call .Lpk_exports
.endif
    cmp dword ptr [rip+pk_found_init],1
    jne .Lpk_bad
    cmp dword ptr [rip+pk_program],-1
    jne .Lpk_driver
    call .Lpk_append
    mov eax,[rip+pk_members]
    test eax,1023
    jnz .Lpk_loop
    lea rdi,[rip+pk_text]
    call .Lpk_decimal
    mov byte ptr [rdi],0
    lea rsi,[rip+pk_text]
    call .Lpk_say
    lea rsi,[rip+pk_progress]
    call .Lpk_say
    jmp .Lpk_loop
.Lpk_driver:
    mov ebx,[rip+pk_program]
    lea rdi,[rip+pk_drivers]
    mov esi,[rip+pk_object_size]
    mov [rdi+rbx*4],esi
    imul ebx,ebx,PK_OBJECT
    add ebx,PK_PROGRAMS
    add rbx,[rip+pk_base]
    mov rdi,rbx
    call .Lpk_commit
    mov rdi,rbx
    lea rsi,[rip+pk_object]
    mov ecx,[rip+pk_object_size]
    rep movsb
    jmp .Lpk_loop

.Lpk_finish:
    mov qword ptr [rip+pk_file],0
    mov eax,[rip+pk_members]
    cmp eax,[rip+pk_expected_count]
    jne .Lpk_meta
    mov ecx,[rip+pk_driver_mask]
    test ecx,ecx
    jz 1f
    cmp ecx,31
    jne .Lpk_row
    call .Lpk_notices
1:  cmp dword ptr [rip+pk_remaining],0
    jne .Lpk_unmatched
    call .Lpk_index
    mov rdi,[rip+pk_archive]
    mov rsi,[rip+pk_bytes]
    mov rdx,[rip+pk_expected]
    call .Lpk_hash
    jne .Lpk_archive_error
    lea rsi,[rip+pk_hash_label]
    call .Lpk_say
    mov rsi,[rip+pk_expected]
    lea rdi,[rip+pk_text]
    mov ecx,64
    rep movsb
    mov word ptr [rdi],10
    lea rsi,[rip+pk_text]
    call .Lpk_say
    lea rsi,[rip+pk_match]
    call .Lpk_say
    cmp dword ptr [rip+pk_check],0
    jne .Lpk_done
    # No output directory exists until every assembly and hash has matched.
    lea rdi,[rip+pk_empty]
    call .Lpk_mkdir
    lea rdi,[rip+pk_programs]
    call .Lpk_mkdir
    cmp dword ptr [rip+pk_driver_mask],0
    je .Lpk_save
    lea r12,[rip+pk_paths]
    xor ebx,ebx
1:  mov rdi,r12
    imul esi,ebx,PK_OBJECT
    add esi,PK_PROGRAMS
    add rsi,[rip+pk_base]
    lea rdx,[rip+pk_drivers]
    mov edx,[rdx+rbx*4]
    call .Lpk_write
    call .Lpk_advance
    inc ebx
    cmp ebx,5
    jb 1b
.ifdef PACK_FIXED
.Lfx_copy_licenses:
.endif
    lea r12,[rip+pk_dirs]
2:  mov rdi,r12
    call .Lpk_mkdir
    call .Lpk_advance
    jne 2b
    lea r12,[rip+pk_license]
    lea r13,[rip+pk_notices]
    xor ebx,ebx
3:  mov rdi,r12
    mov rsi,r13
    lea rax,[rip+pk_notice_len]
    mov edx,[rax+rbx*4]
    add r13,rdx
    call .Lpk_write
    inc ebx
    call .Lpk_advance
    jne 3b
.Lpk_save:
.ifdef PACK_FIXED
    cmp dword ptr [rip+fx_export],0
    jne .Lfx_publish
.endif
    lea rdi,[rip+pk_library]
    mov rsi,[rip+pk_archive]
    mov rdx,[rip+pk_bytes]
    call .Lpk_write
    lea rdi,[rip+pk_table_file]
    lea rsi,[rip+pk_table]
    mov rdx,[rip+pk_table_size]
    call .Lpk_write
    lea rdi,[rip+pk_meta_file]
    lea rsi,[rip+pk_meta]
    mov rdx,[rip+pk_meta_size]
    call .Lpk_write
    lea rsi,[rip+pk_saved]
    call .Lpk_say
    jmp .Lpk_done

.Lpk_advance:
    cmp byte ptr [r12],0
    lea r12,[r12+1]
    jne .Lpk_advance
    cmp byte ptr [r12],0
    ret

.Lpk_meta:
    lea rsi,[rip+pk_bad_meta]
    jmp .Lpk_stop
.Lpk_row:
    lea rsi,[rip+pk_bad_row]
    jmp .Lpk_stop
.Lpk_bad:
    lea rsi,[rip+pk_bad_code]
    jmp .Lpk_stop
.Lpk_mismatch:
    lea rsi,[rip+pk_hash_error]
    jmp .Lpk_stop
.Lpk_archive_error:
    lea rsi,[rip+pk_ar_error]
    jmp .Lpk_stop
.Lpk_input:
    lea rsi,[rip+pk_read_error]
    jmp .Lpk_stop
.Lpk_output:
    lea rsi,[rip+pk_write_error]
    jmp .Lpk_stop
.Lpk_full:
    lea rsi,[rip+pk_full_error]
    jmp .Lpk_stop

.include "lean4/pack-manifest.inc"
.include "lean4/pack-catalog.inc"
.include "lean4/pack-index.inc"
.include "lean4/pack-images.inc"

.ifdef PACK_FIXED
.include "lean4/pack-fixed.inc"
.endif
