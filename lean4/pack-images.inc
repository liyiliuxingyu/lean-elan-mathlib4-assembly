# SPDX-License-Identifier: Apache-2.0
# Assemble fixed-layout x64 images and derive GNU ar indexes only from
# reconstructed object symbols. No input archive or original object is used.
# --archive builds a single member list. --images additionally verifies a
# complete pinned runtime and holds all validated bytes until publication.
.include "lean4/image-build.inc"
.bss
.balign 8
rp_mode:      .skip 4                 # 1 runtime, 2 single library, 3 Windows Elan
rp_target:    .skip 4                 # actual COFF/ELF tag, independent of host
rp_record:    .skip 8
rp_dirs:      .skip 8
rp_folder:    .skip 8
rp_held:      .skip 4
rp_num:       .skip 4
rp_files:     .skip 178*24             # name, pointer, size
rp_seen:      .skip 2000              # u000..u999 and s000..s999
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
.include "lean4/pack-profiles.inc"
rp_lists:     .asciz "MEMBERS.tsv"
rp_core:      .asciz "Core/"
rp_runtime:   .asciz "Runtime/"
rp_solver:    .asciz "Solver/"
rp_programs:  .asciz "Programs/"
rp_metadata:  .asciz "Metadata/"
rp_info:      .asciz "TARGET.txt"
rp_library:   .asciz "libImages.a"
rp_error:     .asciz "Invalid image, member list, object symbol or runtime profile.\n"
rp_checksum:  .asciz "Image or runtime SHA-256 mismatch.\n"
rp_match:     .asciz "MATCH: three indexed libraries, standalone objects and metadata verified.\n"
rp_written:   .asciz "Saved the verified runtime support directory.\n"
rp_single:    .asciz "Saved libImages.a from checked object images.\n"
.text
.Lrp_start:
    call .Lpk_reserve
    mov [rip+pk_base],rax
    mov rdi,rax
    mov esi,PK_PREFIX
    call .Lpk_commit
    cmp dword ptr [rip+rp_mode],2
    je .Lrp_single
    cmp dword ptr [rip+rp_mode],3
    je .Lep_start
    lea rdi,[rip+rp_info]
    lea rsi,[rip+pk_meta]
    mov edx,8
    call .Lpk_read
    cmp eax,8
    je .Lrp_win
    cmp eax,6
    jne .Lrp_invalid
    cmp dword ptr [rip+pk_meta],0x756e696c    # linux LF
    jne .Lrp_invalid
    cmp word ptr [rip+pk_meta+4],0x0a78
    jne .Lrp_invalid
    mov dword ptr [rip+rp_target],IM_ELF
    lea rax,[rip+rp_elf_records]
    lea rdx,[rip+rp_elf_dirs]
    jmp .Lrp_all
.Lrp_win:
    movabs rcx,0x0a73776f646e6977             # windows LF
    cmp [rip+pk_meta],rcx
    jne .Lrp_invalid
    mov dword ptr [rip+rp_target],IM_COFF
    lea rax,[rip+rp_win_records]
    lea rdx,[rip+rp_win_dirs]
.Lrp_all:
    mov [rip+rp_record],rax
    mov [rip+rp_dirs],rdx
    lea rdi,[rip+rp_core]
    call .Lrp_group
    lea rdi,[rip+rp_runtime]
    call .Lrp_group
    lea rdi,[rip+rp_solver]
    call .Lrp_group

    # Programs have fixed names, a checked ordering, and no ar index.
    lea rdi,[rip+rp_programs]
    call .Lrp_list
.Lrp_driver:
    mov rax,[rip+rp_record]
    cmp byte ptr [rax],0
    je .Lrp_driver_end
    mov r12,[rip+pk_next]
    lea rsi,[rax+64]
    xor ebx,ebx
1:  cmp byte ptr [rsi+rbx],0
    je 2f
    inc ebx
    jmp 1b
2:  lea rcx,[r12+rbx+66]
    cmp rcx,[rip+pk_end]
    ja .Lrp_invalid
    mov rdi,r12
    mov ecx,ebx
    repe cmpsb
    jne .Lrp_invalid
    call .Lrp_unit
    lea rdi,[rip+pk_object]
    mov esi,[rip+pk_object_size]
    call .Lrp_keep
    jmp .Lrp_driver
.Lrp_driver_end:
    mov rax,[rip+pk_next]
    cmp rax,[rip+pk_end]
    jne .Lrp_invalid
    inc qword ptr [rip+rp_record]
    lea rax,[rip+rp_metadata]
    mov [rip+rp_folder],rax
.Lrp_metadata:
    mov rsi,[rip+rp_record]
    cmp byte ptr [rsi],0
    je .Lrp_publish
    add rsi,64
    call .Lrp_path
    lea rdi,[rip+pk_module]
    lea rsi,[rip+pk_source]
    mov edx,PK_SOURCE
    call .Lpk_read
    mov rsi,rax
    lea rdi,[rip+pk_source]
    call .Lrp_keep
    jmp .Lrp_metadata

.Lrp_publish:
    mov qword ptr [rip+pk_file],0
    lea rsi,[rip+rp_match]
    cmp dword ptr [rip+rp_mode],3
    jne 3f
    lea rsi,[rip+ep_match]
    cmp dword ptr [rip+ep_count],178
    jne 3f
    lea rsi,[rip+ep_ld_match]
3:  call .Lpk_say
    cmp dword ptr [rip+pk_check],0
    jne .Lpk_done
    lea rdi,[rip+pk_empty]
    call .Lpk_mkdir
    mov r12,[rip+rp_dirs]
1:  mov rdi,r12
    call .Lpk_mkdir
    call .Lpk_advance
    jne 1b
    lea r12,[rip+rp_files]
    mov ebx,[rip+rp_num]
2:  mov rdi,[r12]
    mov rsi,[r12+8]
    mov rdx,[r12+16]
    call .Lpk_write
    add r12,24
    dec ebx
    jnz 2b
    lea rsi,[rip+rp_written]
    cmp dword ptr [rip+rp_mode],3
    jne 3f
    lea rsi,[rip+ep_written]
3:  call .Lpk_say
    jmp .Lpk_done

.Lrp_single:
    lea rdi,[rip+pk_empty]
    call .Lrp_group
    mov qword ptr [rip+pk_file],0
    lea rdi,[rip+pk_empty]
    call .Lpk_mkdir
    lea rdi,[rip+rp_library]
    mov rsi,[rip+pk_archive]
    mov rdx,[rip+pk_bytes]
    call .Lpk_write
    lea rsi,[rip+rp_single]
    call .Lpk_say
    jmp .Lpk_done

# Compare and retain one complete output. Names come from literal profiles
# rather than input text. Reuse the reserved driver region of lean-pack.
.Lrp_keep:
    mov rdx,[rip+rp_record]
    lea rcx,[rdx+64]
    mov rax,rcx
1:  cmp byte ptr [rax],0
    lea rax,[rax+1]
    jne 1b
    mov [rip+rp_record],rax
# RDI data, RSI size, RDX expected SHA-256, RCX pinned destination name.
.Lrp_hold:
    push rbx
    push r12
    push r13
    mov r12,rdi
    mov r13,rsi
    mov rbx,rcx
    call .Lpk_hash
    jne .Lrp_wrong
    mov eax,[rip+rp_num]
    cmp eax,178
    jae .Lpk_full
    inc dword ptr [rip+rp_num]
    imul eax,eax,24
    lea rcx,[rip+rp_files]
    add rax,rcx
    mov [rax],rbx
    mov rbx,rax
    mov eax,[rip+rp_held]
    lea rdx,[rax+r13]
    cmp rdx,PK_AREA-PK_PROGRAMS
    ja .Lpk_full
    mov [rip+rp_held],edx
    add eax,PK_PROGRAMS
    add rax,[rip+pk_base]
    mov [rbx+8],rax
    mov [rbx+16],r13
    mov rdi,rax
    mov rsi,r13
    call .Lpk_commit
    mov rdi,[rbx+8]
    mov rsi,r12
    mov rcx,r13
    rep movsb
    pop r13
    pop r12
    pop rbx
    ret

# RDI constant folder, return with pk_next..pk_end describing its TSV.
.Lrp_list:
    sub rsp,8
    mov [rip+rp_folder],rdi
    lea rsi,[rip+rp_lists]
    call .Lrp_path
    lea rdi,[rip+pk_module]
    lea rsi,[rip+pk_table]
    mov edx,PK_TABLE
    call .Lpk_read
    lea rdi,[rip+pk_table]
    mov [rip+pk_next],rdi
    add rdi,rax
    mov [rip+pk_end],rdi
    add rsp,8
    ret
.Lrp_path:
    lea rdi,[rip+pk_module]
    mov rdx,rsi
    mov rsi,[rip+rp_folder]
1:  lodsb
    test al,al
    jz 2f
    stosb
    jmp 1b
2:  mov rsi,rdx
3:  lodsb
    stosb
    test al,al
    jnz 3b
    ret

# One fixed-order list of uNNN.o or sNNN.o and a lowercase SHA-256 per row.
.Lrp_group:
    sub rsp,8
    call .Lrp_list
    xor eax,eax
    mov [rip+pk_symbols],eax
    mov [rip+pk_names],eax
    mov [rip+pk_body],eax
    mov [rip+pk_members],eax
    lea rdi,[rip+rp_seen]
    mov ecx,250
    rep stosq
.Lrp_member:
    mov r12,[rip+pk_next]
    mov rax,[rip+pk_end]
    sub rax,r12
    jz .Lrp_index
    cmp rax,72
    jb .Lrp_invalid
    cmp word ptr [r12+4],0x6f2e
    jne .Lrp_invalid
    xor edx,edx
    mov ecx,1
1:  movzx eax,byte ptr [r12+rcx]
    sub eax,48
    cmp eax,9
    ja .Lrp_invalid
    imul edx,edx,10
    add edx,eax
    inc ecx
    cmp ecx,4
    jb 1b
    cmp byte ptr [r12],117
    je 2f
    cmp byte ptr [r12],115
    jne .Lrp_invalid
    add edx,1000
2:  lea rax,[rip+rp_seen]
    cmp byte ptr [rax+rdx],0
    jne .Lrp_invalid
    inc byte ptr [rax+rdx]
    mov [rip+pk_col+3*8],r12
    mov dword ptr [rip+pk_length+3*4],6
    mov ebx,6
    call .Lrp_unit
    call .Lrp_symbols
    cmp eax,1
    jne .Lrp_invalid
    call .Lpk_append
    jmp .Lrp_member
.Lrp_index:
    call .Lpk_index
    cmp dword ptr [rip+rp_mode],2
    je 1f
    mov rdi,[rip+pk_archive]
    mov rsi,[rip+pk_bytes]
    call .Lrp_keep
1:  add rsp,8
    ret

# R12 input row, EBX validated member name length. The source filename is
# the same as the member except for the suffix. Manifests are LF-only.
.Lrp_unit:
    sub rsp,8
    cmp byte ptr [r12+rbx],9
    jne .Lrp_invalid
    cmp byte ptr [r12+rbx+65],10
    jne .Lrp_invalid
    lea r13,[r12+rbx+1]
    lea rax,[r13+65]
    mov [rip+pk_next],rax
    lea rsi,[rip+pk_empty]
    call .Lrp_path
    dec rdi
    mov rsi,r12
    mov ecx,ebx
    rep movsb
    mov word ptr [rdi-1],115         # s, NUL
    lea rdi,[rip+pk_module]
    lea rsi,[rip+pk_source]
    mov edx,PK_SOURCE
    call .Lpk_read
    cmp dword ptr [rip+rp_mode],3
    jne 1f
    # The pinned Elan rows carry a source hash before the object name.
    mov r12,rax
    lea rdx,[r13-72]
    mov rsi,rax
    lea rdi,[rip+pk_source]
    call .Lpk_hash
    jne .Lrp_wrong
    mov rax,r12
1:  mov rsi,rax
    lea rdi,[rip+pk_source]
    lea rdx,[rip+pk_object]
    mov ecx,PK_OBJECT
.ifdef RELOC_TEXT
    call .Lrp_exact
.else
    call lean_asm_image_build
.endif
    cmp rax,-2
    je .Lpk_full
    test rax,rax
    jle .Lrp_invalid
    mov [rip+pk_object_size],eax
    lea rdi,[rip+pk_object]
    mov esi,eax
    mov rdx,r13
    call .Lpk_hash
    jne .Lrp_wrong
    mov eax,[rip+im_type]
    cmp dword ptr [rip+rp_target],0
    jne 1f
    mov [rip+rp_target],eax
1:  cmp [rip+rp_target],eax
    jne .Lrp_invalid
    add rsp,8
    ret

# The image layout pass has already checked the symbol and string tables.
# Reuse its bounded name lookup with a fresh error-return frame.
.Lrp_symbols:
    lea rdi,[rip+pk_object]
    mov rdx,rdi
    xor ecx,ecx
    im_enter
    mov r12,[rip+im_sym]
    xor ebx,ebx
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lrp_elf
.Lrp_coff:
    cmp ebx,[rip+im_nsym]
    je .Lrp_complete
    ja .Lim_bad
    movzx r13d,byte ptr [r12+17]    # auxiliary records have no name
    lea eax,[rbx+r13+1]
    cmp eax,[rip+im_nsym]
    ja .Lim_bad
    cmp byte ptr [r12+16],105       # weak externals include alias records
    je .Lrp_weak
    cmp byte ptr [r12+16],2
    jne .Lrp_coff_next
    movsx eax,word ptr [r12+12]
    cmp eax,-1                      # absolute symbol
    je .Lrp_coff_export
    cmp eax,[rip+im_nsec]
    ja .Lim_bad
    test eax,eax
    jnz .Lrp_coff_export
    cmp dword ptr [r12+8],0         # undefined with zero value
    je .Lrp_coff_next
    jmp .Lrp_coff_export
.Lrp_weak:
    cmp r13d,1
    jne .Lim_bad
    cmp dword ptr [r12+22],3        # IMAGE_WEAK_EXTERN_SEARCH_ALIAS
    jne .Lim_bad
    mov eax,[r12+18]
    cmp eax,[rip+im_nsym]
    jae .Lim_bad
.Lrp_coff_export:
    mov eax,ebx
    call .Lim_symbol
    call .Lpk_add_name
.Lrp_coff_next:
    inc r13d
    add ebx,r13d
    imul r13d,r13d,18
    add r12,r13
    jmp .Lrp_coff
.Lrp_elf:
    cmp ebx,[rip+im_nsym]
    jae .Lrp_complete
    movzx eax,byte ptr [r12+4]
    shr eax,4
    cmp eax,1                        # STB_GLOBAL
    je 1f
    cmp eax,2                        # STB_WEAK
    je 1f
    cmp eax,10                       # STB_GNU_UNIQUE
    jne .Lrp_elf_next
1:  cmp dword ptr [r12],0
    je .Lrp_elf_next
    movzx eax,word ptr [r12+6]
    test eax,eax
    jz .Lrp_elf_next                 # SHN_UNDEF
    cmp eax,0xfff1
    je 2f
    cmp eax,0xfff2
    je 2f
    cmp eax,[rip+im_nsec]
    jae .Lim_bad
2:  mov eax,ebx
    call .Lim_symbol
    call .Lpk_add_name
.Lrp_elf_next:
    inc ebx
    add r12,24
    jmp .Lrp_elf
.Lrp_complete:
    mov eax,1
    jmp .Lim_leave
.Lrp_invalid:
    lea rsi,[rip+rp_error]
    jmp .Lpk_stop
.Lrp_wrong:
    lea rsi,[rip+rp_checksum]
    jmp .Lpk_stop

.include "lean4/pack-elan.inc"
