# SPDX-License-Identifier: Apache-2.0
# Reconstruct the pinned Elan link inputs, including Rust's two archive
# layouts and GNU long member names. Both hosts produce Windows COFF here.
# The whole plan is authenticated against a build-time reference before
# its names may be used. No command or response file is ever executed.
.ifdef LEANASM_COFF
.section .rdata,"dr"
.else
.section .rodata
.endif
ep_plan:       .asciz "ELAN.tsv"
.ifdef RELOC_TEXT
.ifdef PAYLOAD_TEXT
ep_standalone: .ascii "bbe1473162eae04252cff1abc8488e665bb595a0152dc4513f8d85b50d1bd5ba"
.else
ep_standalone: .ascii "d0e99ca28c1a64d8f4cfd2877bf1d34d4236a6e8d14f75f61cdc3924c448e6a3"
.endif
.else
ep_full:       .ascii "334d23be1357d5f7bdf9e6ddbd2f611a79c6f555f92b5263a2a1db1bdae336a9"
ep_standalone: .ascii "66ec5d40582091c03d4452db02e727be210d341194d30bd1f898bbd163c52cb5"
ep_example:    .ascii "6538d3937862058f90001e39af1200b57905a7c5c1ad5890fe8fe3c7ff3f4bbf"
.endif
ep_images:     .asciz "Images/"
ep_extra_dirs: .asciz "lib"           # also create 00-imports below
ep_dirs:       .asciz "00-imports"
               .byte 0
ep_match:      .asciz "MATCH: Elan plan, sources, COFF objects, library indexes and link.rsp verified.\n"
ep_ld_match:   .asciz "MATCH: 785 sources, 169 libraries, eight objects and ld.rsp verified.\n"
ep_written:    .asciz "Saved the verified Elan link inputs. No external program was run.\n"
.ifdef RELOC_TEXT
.ifdef PAYLOAD_TEXT
ep_error:      .asciz "Expected the pinned .field64 Elan 4.2.4 build plan.\n"
.else
ep_error:      .asciz "Expected the pinned .reloc64 Elan 4.2.4 build plan.\n"
.endif
.else
ep_error:      .asciz "Expected the complete Elan 4.2.4 plan or the bundled archive example.\n"
.endif

.equ EP_PROJECT,71                     # G GNU, short names
.equ EP_STD,67                         # C COFF, two directories
.equ EP_IMPORT,73                      # I GNU, long names
.equ EP_MEMBERS,512
.equ EP_LONG,32768
.bss
.balign 8
ep_file:       .skip 8
ep_digest:     .skip 8
ep_kind:       .skip 4
ep_long_size:  .skip 4
ep_count:      .skip 4
ep_label:      .skip 16
ep_positions:  .skip EP_MEMBERS*4
ep_long:       .skip EP_LONG

.text
.Lep_start:
    lea rdi,[rip+ep_plan]
    lea rsi,[rip+pk_table]
    mov edx,PK_TABLE
    call .Lpk_read
    mov r12,rax
    lea rdi,[rip+pk_table]
    mov rsi,r12
.ifdef RELOC_TEXT
    lea rdx,[rip+ep_standalone]
    call .Lpk_hash
    jne .Lep_bad
    mov dword ptr [rip+ep_count],178
.else
    lea rdx,[rip+ep_full]
    call .Lpk_hash
    mov dword ptr [rip+ep_count],167
    je 1f
    lea rdi,[rip+pk_table]
    mov rsi,r12
    lea rdx,[rip+ep_standalone]
    call .Lpk_hash
    mov dword ptr [rip+ep_count],178
    je 1f
    lea rdi,[rip+pk_table]
    mov rsi,r12
    lea rdx,[rip+ep_example]
    call .Lpk_hash
    jne .Lep_bad
    mov dword ptr [rip+ep_count],6
.endif
1:  lea rdi,[rip+pk_table]
    mov [rip+pk_next],rdi
    add rdi,r12
    mov [rip+pk_end],rdi
    lea rax,[rip+ep_dirs]
    cmp dword ptr [rip+ep_count],178
    jne 2f
    lea rax,[rip+ep_extra_dirs]
2:  mov [rip+rp_dirs],rax
    lea rax,[rip+ep_images]
    mov [rip+rp_folder],rax
    mov dword ptr [rip+rp_target],IM_COFF
.Lep_file:
    call .Lep_label
    mov [rip+ep_file],rsi
    mov [rip+ep_kind],eax
    cmp eax,79                         # O: independent startup object
    je .Lep_object
    mov [rip+ep_digest],r12
    cmp byte ptr [r12+64],10
    jne .Lep_bad
    add r12,65
    mov [rip+pk_next],r12
    cmp eax,82                         # R: final response file
    je .Lep_options
    cmp eax,EP_STD
    je 1f
    cmp eax,EP_PROJECT
    je 1f
    cmp eax,EP_IMPORT
    jne .Lep_bad
1:  xor eax,eax
    mov [rip+pk_symbols],eax
    mov [rip+pk_names],eax
    mov [rip+pk_body],eax
    mov [rip+pk_members],eax
    mov [rip+ep_long_size],eax
.Lep_member:
    mov rax,[rip+pk_next]
    cmp rax,[rip+pk_end]
    jae .Lep_bad
    cmp byte ptr [rax],77              # M: a member of the active library
    jne .Lep_archive
    call .Lep_label
    mov [rip+pk_col+24],rsi
    mov [rip+pk_length+12],ecx
    call .Lep_unit
    call .Lrp_symbols
    cmp eax,1
    jne .Lrp_invalid
    mov eax,[rip+pk_members]
    cmp eax,EP_MEMBERS
    jae .Lpk_full
    lea rdx,[rip+ep_positions]
    mov ecx,[rip+pk_body]
    mov [rdx+rax*4],ecx
    cmp dword ptr [rip+ep_kind],EP_IMPORT
    je .Lep_long
    call .Lpk_append
    jmp .Lep_member

# Every import object, even with a short name, has a /decimal reference
# into the // member. GNU terminates individual names in it with "/\n".
.Lep_long:
    mov eax,[rip+ep_long_size]
    mov ecx,[rip+pk_length+12]
    lea edx,[rax+rcx+2]
    cmp edx,EP_LONG
    ja .Lpk_full
    mov [rip+ep_long_size],edx
    lea rdi,[rip+ep_long]
    add rdi,rax
    mov rsi,[rip+pk_col+24]
    rep movsb
    mov word ptr [rdi],0x0a2f
    lea rdi,[rip+ep_label]
    mov [rip+pk_col+24],rdi
    mov byte ptr [rdi],47
    inc rdi
    call .Lpk_decimal
    sub rdi,[rip+pk_col+24]
    mov [rip+pk_length+12],edi
    call .Lpk_append
    # .Lpk_append uses a trailing slash for short names. A /decimal field
    # is followed by spaces. R12 points at the new 60-byte member header.
    mov eax,[rip+pk_length+12]
    mov byte ptr [r12+rax],32
    jmp .Lep_member

.Lep_archive:
    call .Lep_index
    mov rdi,[rip+pk_archive]
    mov rsi,[rip+pk_bytes]
    mov rdx,[rip+ep_digest]
    mov rcx,[rip+ep_file]
    mov [rip+pk_file],rcx
    call .Lrp_hold
    jmp .Lep_file

.Lep_object:
    lea rax,[r12+72]
    mov [rip+ep_digest],rax
    call .Lep_unit
    lea rdi,[rip+pk_object]
    mov esi,[rip+pk_object_size]
    mov rdx,[rip+ep_digest]
    mov rcx,[rip+ep_file]
    call .Lrp_hold
    jmp .Lep_file

.Lep_options:
    cmp r12,[rip+pk_end]
    jne .Lep_bad
    mov rdi,[rip+ep_file]
    lea rsi,[rip+pk_meta]
    mov edx,PK_META
    call .Lpk_read
    lea rdi,[rip+pk_meta]
    mov rsi,rax
    mov rdx,[rip+ep_digest]
    mov rcx,[rip+ep_file]
    call .Lrp_hold
    mov eax,[rip+ep_count]
    cmp [rip+rp_num],eax
    jne .Lep_bad
    jmp .Lrp_publish

# Pinned LF-only plan format. Return EAX tag, RSI NUL-terminated name,
# ECX name length and R12 at a digest. Bound both fields before use.
.Lep_label:
    mov r12,[rip+pk_next]
    mov rdx,[rip+pk_end]
    sub rdx,r12
    jbe .Lep_bad
    cmp rdx,69
    jb .Lep_bad
    movzx eax,byte ptr [r12]
    cmp byte ptr [r12+1],9
    jne .Lep_bad
    lea rsi,[r12+2]
    xor ecx,ecx
1:  inc ecx
    cmp ecx,96
    ja .Lep_bad
    lea r12,[rsi+rcx+66]
    cmp r12,[rip+pk_end]
    ja .Lep_bad
    cmp byte ptr [rsi+rcx],9
    jne 1b
    mov byte ptr [rsi+rcx],0
    lea r12,[rsi+rcx+1]
    ret

# source SHA-256, TAB, eNNN.o, TAB, object SHA-256, LF. Reuse the
# runtime image assembly path, including its target and digest checks.
.Lep_unit:
    lea rax,[r12+137]
    cmp rax,[rip+pk_end]
    ja .Lep_bad
    cmp byte ptr [r12+64],9
    jne .Lep_bad
    add r12,65
    mov ebx,6
    jmp .Lrp_unit
.Lep_bad:
    lea rsi,[rip+ep_error]
    jmp .Lpk_stop

.include "lean4/pack-coff-index.inc"
