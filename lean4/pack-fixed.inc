# SPDX-License-Identifier: Apache-2.0
# Convert this project's uncompressed, ordinary GNU archives back into
# complete fixed-layout sources. Manifest the bytes just rendered. A fresh
# directory is never reused. ASSEMBLY.json is the last file to be created.
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.ifdef RELOC_TEXT
.ifdef PAYLOAD_TEXT
fx_tag:      .ascii "{\n  \"format\": \"LeanAsm.field64.v1\",\n  \"native\": \""
.else
fx_tag:      .ascii "{\n  \"format\": \"LeanAsm.reloc64.v1\",\n  \"native\": \""
.endif
.else
fx_tag:      .ascii "{\n  \"format\": \"LeanAsm.image64.v1\",\n  \"native\": \""
.endif
.equ FX_TAG_BYTES,.-fx_tag
fx_begin:    .ascii "\",\n  \"files\": {\n"
.equ FX_BEGIN_BYTES,.-fx_begin
fx_end:      .ascii "\n  }\n}\n"
.equ FX_END_BYTES,.-fx_end
fx_src:      .asciz "src"
fx_bad:      .asciz "Invalid indexed archive or unexpected member order.\n"
.ifdef RELOC_TEXT
.ifdef PAYLOAD_TEXT
fx_success:  .asciz "Saved and reassembled all .field64 sources. Use --check to verify the archive index.\n"
.else
fx_success:  .asciz "Saved and reassembled all .reloc64 sources. Use --check to verify the archive index.\n"
.endif
.else
fx_success:  .asciz "Saved and reassembled all .image64 sources. Use --check to verify the archive index.\n"
.endif
fx_progress: .asciz " members disassembled and reassembled\n"
fx_enough:   .asciz "Assembly catalog is full.\n"
.bss
.balign 8
fx_input:    .skip 8
fx_bytes:    .skip 8
.text
.Lfx_invalid:
    lea rsi,[rip+fx_bad]
    jmp .Lpk_stop
.Lfx_catalog_full:
    lea rsi,[rip+fx_enough]
    jmp .Lpk_stop

# RDI at next digest. Return RDI immediately past 64 hex characters.
.Lfx_hex:
    lea rsi,[rip+pk_sha]
    lea r8,[rip+pk_digits]
    mov ecx,32
1:  movzx edx,byte ptr [rsi]
    inc rsi
    mov eax,edx
    shr eax,4
    and edx,15
    mov al,[r8+rax]
    stosb
    mov al,[r8+rdx]
    stosb
    dec ecx
    jnz 1b
    ret

# RDI file data, RSI length, pk_file is the checked path. Return length.
.Lfx_add_hash:
    push rsi
    lea rdx,[rip+pk_sha]
    call mathlib_sha256
    mov rdi,[rip+fx_record]
    lea rax,[rip+pk_catalog+PK_CATALOG-PK_MAX_MODULE-128]
    cmp rdi,rax
    ja .Lfx_catalog_full
    mov eax,0x20202020
    stosd
    mov al,34
    stosb
    mov rsi,[rip+pk_file]
    mov ecx,PK_MAX_MODULE+8
1:  lodsb
    test al,al
    jz 2f
    stosb
    dec ecx
    jnz 1b
    jmp .Lfx_catalog_full
2:  mov eax,0x22203a22
    stosd
    call .Lfx_hex
    mov ax,0x2c22
    stosw
    mov al,10
    stosb
    mov [rip+fx_record],rdi
    pop rax
    ret

# fx_cursor points to a 60-byte archive header. Return RAX body, RDX
# length, RBX header. Bounds and even alignment include the optional LF.
.Lfx_member:
    mov rbx,[rip+fx_cursor]
    mov rcx,[rip+fx_stop]
    sub rcx,rbx
    jc .Lfx_invalid
    cmp rcx,60
    jb .Lfx_invalid
    cmp word ptr [rbx+58],0x0a60
    jne .Lfx_invalid
    lea rsi,[rbx+48]
    xor edx,edx
    mov ecx,10
1:  lodsb
    cmp al,32
    je 2f
    sub al,'0'
    cmp al,9
    ja .Lfx_invalid
    movzx eax,al
    imul rdx,rdx,10
    add rdx,rax
    dec ecx
    jnz 1b
    jmp 4f
2:  dec ecx
    jz 4f
3:  lodsb
    cmp al,32
    jne .Lfx_invalid
    dec ecx
    jnz 3b
4:  test rdx,rdx
    jz .Lfx_invalid
    lea rax,[rbx+60]
    lea rsi,[rax+rdx+1]
    and rsi,-2
    cmp rsi,[rip+fx_stop]
    ja .Lfx_invalid
    test dl,1
    jz 5f
    cmp byte ptr [rsi-1],10
    jne .Lfx_invalid
5:  mov [rip+fx_cursor],rsi
    ret

.Lfx_to_text:
    mov rdi,rax
    mov esi,PK_LIMIT
    call .Lpk_commit
    lea rdi,[rip+pk_library]
    mov rsi,[rip+pk_base]
    mov edx,PK_LIMIT
    call .Lpk_read
    cmp rax,72
    jb .Lfx_invalid
    mov rdi,[rip+pk_base]
    mov rsi,rax
    add rax,rdi
    mov [rip+fx_stop],rax
    mov rax,0x0a3e686372613c21
    cmp [rdi],rax
    jne .Lfx_invalid
    lea rax,[rdi+8]
    mov [rip+fx_cursor],rax
    mov rdx,[rip+pk_expected]
    call .Lpk_hash
    jne .Lpk_archive_error
    call .Lfx_member
    cmp word ptr [rbx],0x202f
    jne .Lfx_invalid
    cmp rdx,4
    jb .Lfx_invalid
    mov ecx,[rax]
    bswap ecx
    cmp ecx,PK_OFFSETS/4
    ja .Lfx_invalid
    lea rcx,[rcx*4+4]
    cmp rcx,rdx
    ja .Lfx_invalid

    # The original has no ASSEMBLY.json. Only the separately supplied
    # executable objects contribute rows to the lookup map on this pass.
    mov ebp,1
    lea r12,[rip+pk_meta]
    mov r13,[rip+pk_meta_end]
    call .Lpk_collect
    lea rdi,[rip+pk_meta]
    mov rsi,[rip+pk_meta_size]
    lea rdx,[rip+pk_sha]
    call mathlib_sha256
    lea rdi,[rip+pk_catalog]
    lea rsi,[rip+fx_tag]
    mov ecx,OFFSET FX_TAG_BYTES
    rep movsb
    call .Lfx_hex
    lea rsi,[rip+fx_begin]
    mov ecx,OFFSET FX_BEGIN_BYTES
    rep movsb
    mov [rip+fx_record],rdi
    lea rdi,[rip+pk_empty]
    call .Lpk_mkdir
    lea rdi,[rip+fx_src]
    call .Lpk_mkdir
.Lfx_loop:
    mov r12,[rip+pk_next]
    mov r13,[rip+pk_end]
    cmp r12,r13
    je .Lfx_end
    call .Lpk_parse
    cmp dword ptr [rip+pk_program],-1
    jne .Lfx_driver
    call .Lfx_member
    cmp rdx,PK_OBJECT
    ja .Lpk_full
    mov rsi,rbx
    mov rdi,[rip+pk_col+3*8]
    mov ecx,9
    repe cmpsb
    jne .Lfx_invalid
    cmp byte ptr [rbx+9],'/'
    jne .Lfx_invalid
    inc dword ptr [rip+pk_members]
    jmp .Lfx_process
.Lfx_driver:
    lea r12,[rip+pk_paths]
    mov ebx,[rip+pk_program]
1:  test ebx,ebx
    jz 2f
    call .Lpk_advance
    dec ebx
    jmp 1b
2:  mov rdi,r12
    lea rsi,[rip+pk_object]
    mov edx,PK_OBJECT
    call .Lpk_read
    mov rdx,rax
    lea rax,[rip+pk_object]
.Lfx_process:
    mov [rip+fx_input],rax
    mov [rip+fx_bytes],rdx
    lea rdi,[rip+pk_module]
    mov [rip+pk_file],rdi
    mov rdi,rax
    mov rsi,rdx
    mov rdx,[rip+pk_col+5*8]
    call .Lpk_hash
    jne .Lpk_mismatch
    mov rdi,[rip+fx_input]
    mov rsi,[rip+fx_bytes]
    lea rdx,[rip+pk_source]
    mov ecx,PK_SOURCE
    call lean_asm_image_dump
    cmp rax,-2
    je .Lpk_full
    test rax,rax
    jle .Lpk_bad
    mov [rip+fx_length],rax
    mov ecx,[rip+im_type]
    cmp ecx,[rip+fx_target]
    jne .Lpk_bad
    # Rebuild right now. A driver can share pk_object with the
    # regenerated bytes: the original was authenticated before the dump.
    lea rdi,[rip+pk_source]
    mov rsi,rax
    lea rdx,[rip+pk_object]
    mov ecx,PK_OBJECT
    call lean_asm_image_build
    cmp rax,[rip+fx_bytes]
    jne .Lpk_bad
    lea rdi,[rip+pk_object]
    mov rsi,rax
    mov rdx,[rip+pk_col+5*8]
    call .Lpk_hash
    jne .Lpk_mismatch
    lea rdi,[rip+pk_source]
    mov rsi,[rip+fx_length]
    call .Lfx_add_hash
    mov rdx,rax
    lea rdi,[rip+pk_module]
    lea rsi,[rip+pk_source]
    call .Lpk_write
    cmp dword ptr [rip+pk_program],-1
    jne .Lfx_loop
    mov eax,[rip+pk_members]
    test eax,1023
    jnz .Lfx_loop
    lea rdi,[rip+pk_text]
    call .Lpk_decimal
    mov byte ptr [rdi],0
    lea rsi,[rip+pk_text]
    call .Lpk_say
    lea rsi,[rip+fx_progress]
    call .Lpk_say
    jmp .Lfx_loop

.Lfx_end:
    mov qword ptr [rip+pk_file],0
    mov eax,[rip+pk_members]
    cmp eax,[rip+pk_expected_count]
    jne .Lpk_meta
    mov rax,[rip+fx_cursor]
    cmp rax,[rip+fx_stop]
    jne .Lfx_invalid
    cmp dword ptr [rip+pk_remaining],0
    jne .Lpk_unmatched
    mov ecx,[rip+pk_driver_mask]
    test ecx,ecx
    jz .Lfx_publish
    cmp ecx,31
    jne .Lpk_row
    call .Lpk_notices
    jmp .Lfx_copy_licenses

.Lfx_publish:
    lea rdi,[rip+pk_table_file]
    lea rsi,[rip+pk_table]
    mov rdx,[rip+pk_table_size]
    call .Lpk_write
    lea rdi,[rip+pk_meta_file]
    lea rsi,[rip+pk_meta]
    mov rdx,[rip+pk_meta_size]
    call .Lpk_write
    mov rdi,[rip+fx_record]
    sub rdi,2
    lea rsi,[rip+fx_end]
    mov ecx,OFFSET FX_END_BYTES
    rep movsb
    mov rdx,rdi
    lea rsi,[rip+pk_catalog]
    sub rdx,rsi
    lea rdi,[rip+pk_catalog_file]
    call .Lpk_write
    lea rsi,[rip+fx_success]
    call .Lpk_say
    jmp .Lpk_done

.ifdef RELOC_TEXT
.include "lean4/reloc-records.inc"
.ifdef PAYLOAD_TEXT
.include "lean4/symbol-records.inc"
.include "lean4/table-records.inc"
.include "lean4/payload-records.inc"
.endif
.include "lean4/pack-recheck.inc"
.endif
