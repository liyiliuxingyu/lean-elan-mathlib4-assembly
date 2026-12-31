# SPDX-License-Identifier: Apache-2.0
# Payloads of claimed non-code sections. Empty and NOBITS sections are
# represented exclusively by their headers. The executable section loop,
# relocation tables, symbols and strings retain their earlier ownership.
.equ PL_PDATA,1
.equ PL_XDATA,2
.equ PL_SIG,3
.equ PL_GROUP,4
.equ PL_INIT,5
.equ PL_COMP,6
.equ PL_UW,127
.bss
.balign 8
pl_kinds:   .skip IM_NSEC+1
pl_mode:    .skip 4
pl_lo:      .skip 4
pl_limit:   .skip 4
pl_stop:    .skip 4
pl_codes:   .skip 4
pl_last:    .skip 4
pl_pending: .skip 4
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
pl_data: .asciz "\t.payload "
pl_pad:  .asciz "\t.pad "
pl_zero: .asciz "\t.zero "
pl_list: .asciz "\t.quads"
pl_uleb: .asciz "\t.uleb128 "
pl_utf:  .asciz "\t.ascii \""
pl_sig:  .ascii ".llvm_addrsig"
.text

# Use two pre-existing scratch bytes to remember a 15-bit original section
# index, even for a one-byte payload. im_used may also contain a sorted
# copy of relocation tables, which cannot overlap a claimed payload.
.Lpl_mark:
    lea rdx,[rip+rt_map]
    cmp byte ptr [rdx+rax],0
    jne .Lim_bad
    mov ecx,r14d
    shr ecx,8
    or ecx,128
    mov [rdx+rax],cl
    lea rdx,[rip+im_used]
    mov [rdx+rax],r14b
    ret

.Lpl_index:
    mov r12,[rip+im_in]
    lea rdi,[rip+pl_kinds]
    mov ecx,[rip+im_nsec]
    inc ecx
    xor eax,eax
    rep stosb
    lea r15,[rip+pl_kinds]
    mov r14d,1
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lpl_elf_index
    lea r13,[r12+20]
.Lpl_coff_sec:
    test dword ptr [r13+36],32
    jnz .Lpl_coff_next
    cmp dword ptr [r13+16],0
    je .Lpl_coff_next
    mov eax,[r13+20]
    test eax,eax
    jz .Lpl_coff_next
    call .Lpl_mark
    mov rsi,r13
    call .Lim_coff_name
    cmp ecx,6
    jb .Lpl_coff_next
    cmp word ptr [rsi+4],0x6174
    jne 1f
    cmp dword ptr [rsi],0x6164702e          # .pdata
    je .Lpl_is_pdata
    cmp dword ptr [rsi],0x6164782e          # .xdata
    jne 1f
    mov byte ptr [r15+r14],PL_XDATA
    jmp .Lpl_coff_next
1:  cmp ecx,13
    jne .Lpl_coff_next
    lea rdi,[rip+pl_sig]
    repe cmpsb
    jne .Lpl_coff_next
    mov byte ptr [r15+r14],PL_SIG
    jmp .Lpl_coff_next
.Lpl_is_pdata:
    mov byte ptr [r15+r14],PL_PDATA
.Lpl_coff_next:
    add r13,40
    inc r14d
    cmp r14d,[rip+im_nsec]
    jbe .Lpl_coff_sec
    mov r14d,1
    lea r13,[r12+20]
.Lpl_mark_tables:
    cmp byte ptr [r15+r14],PL_PDATA
    jne 1f
    call .Lpl_functions
1:  add r13,40
    inc r14d
    cmp r14d,[rip+im_nsec]
    jbe .Lpl_mark_tables
    ret

# Each 12-byte RUNTIME_FUNCTION has three ADDR32NB fixups in the pinned
# inputs. Its third reference locates the start of an UNWIND_INFO. Payloads
# can share one entry and the two code endpoints can use distinct symbols.
.Lpl_functions:
    mov ebx,[r13+20]
    mov ebp,[r13+16]
    mov eax,ebp
    shr eax,2
    movzx ecx,word ptr [r13+32]
    cmp ecx,eax
    jne .Lim_bad
    test dword ptr [r13+36],0x01000000
    jnz .Lim_bad
    mov r8d,[r13+24]
    add r8,r12
    xor r9d,r9d
    add rbx,r12
.Lpl_fun:
    cmp ebp,12
    jb .Lim_bad
    mov eax,[rbx]
    cmp [rbx+4],eax
    jbe .Lim_bad
    mov ecx,3
1:  cmp [r8],r9d
    jne .Lim_bad
    cmp word ptr [r8+8],3
    jne .Lim_bad
    add r9d,4
    add r8,10
    dec ecx
    jnz 1b
    mov eax,[r8-6]                        # checked primary symbol
    imul eax,eax,18
    add rax,[rip+im_sym]
    movzx edx,word ptr [rax+12]
    cmp edx,[rip+im_nsec]
    ja .Lim_bad
    cmp byte ptr [r15+rdx],PL_XDATA
    jne .Lim_bad
    imul edx,edx,40
    lea rdx,[r12+rdx-20]
    mov eax,[rax+8]
    add eax,[rbx+8]
    jc .Lim_bad
    test al,3
    jnz .Lim_bad
    cmp eax,[rdx+16]
    jae .Lim_bad
    test eax,eax
    jz 2f
    add eax,[rdx+20]
    lea rcx,[rip+rt_map]
    mov byte ptr [rcx+rax],PL_UW
2:  add rbx,12
    sub ebp,12
    jnz .Lpl_fun
    ret

.Lpl_elf_index:
    mov r13,[rip+im_table]
.Lpl_elf_sec:
    cmp r14d,[rip+im_nsec]
    jae .Lpl_indexed
    add r13,64
    cmp qword ptr [r13+32],0
    je .Lpl_elf_next
    test dword ptr [r13+8],4
    jnz .Lpl_elf_next
    mov ecx,[r13+4]
    cmp ecx,8
    je .Lpl_elf_next
    cmp ecx,2
    jb 1f
    cmp ecx,4
    jbe .Lpl_elf_next
1:  mov eax,[r13+24]
    call .Lpl_mark
    mov ecx,[r13+4]
    mov eax,PL_COMP
    test dword ptr [r13+8],0x800
    jnz 2f
    mov eax,PL_SIG
    cmp ecx,0x6fff4c03
    je 2f
    mov eax,PL_GROUP
    cmp ecx,17
    je 2f
    mov eax,PL_INIT
    cmp ecx,14
    jne .Lpl_elf_next
2:  mov [r15+r14],al
.Lpl_elf_next:
    inc r14d
    jmp .Lpl_elf_sec
.Lpl_indexed:
    ret

# Between described regions the pinned files have only zero alignment
# bytes. Refuse a nonzero gap rather than silently discarding its contents.
.Lpl_pad:
    mov ebp,ebx
1:  cmp byte ptr [r12+rbx],0
    jne .Lim_bad
    inc ebx
    inc r10
    cmp ebx,[rip+im_boundary]
    jae 2f
    cmp byte ptr [r10],0
    je 1b
2:  im_put pl_pad
    mov eax,ebx
    sub eax,ebp
    call .Lim_u32
    call .Lim_lf
    jmp .Lim_metadata

.Lpl_payload:
    movzx r13d,byte ptr [r10]
    and r13d,127
    shl r13d,8
    lea rdx,[rip+im_used]
    mov r13b,[rdx+rbx]
    test r13d,r13d
    jz .Lim_bad
    cmp r13d,[rip+im_nsec]
    ja .Lim_bad
    lea rax,[rip+pl_kinds]
    movzx eax,byte ptr [rax+r13]
    mov [rip+pl_mode],eax
    mov [rip+pl_lo],ebx
    im_put pl_data
    mov eax,r13d
    call .Lim_u32
    im_put rt_gap
    cmp dword ptr [rip+im_type],IM_COFF
    jne 1f
    imul r13d,r13d,40
    lea r13,[r12+r13-20]
    cmp ebx,[r13+20]
    jne .Lim_bad
    mov ebp,[r13+16]
    mov eax,ebp
    call .Lim_u32
    im_put im_note
    mov rsi,r13
    call .Lim_coff_name
    jmp 2f
1:  cmp r13d,[rip+im_nsec]
    jae .Lim_bad
    shl r13d,6
    add r13,[rip+im_table]
    cmp ebx,[r13+24]
    jne .Lim_bad
    mov ebp,[r13+32]
    mov eax,ebp
    call .Lim_u32
    im_put im_note
    mov eax,[r13]
    call .Lim_string
2:  test ecx,ecx
    jz .Lim_bad
    call .Lim_span
    add ebp,ebx
    cmp ebp,[rip+im_boundary]
    ja .Lim_bad
    mov [rip+pl_limit],ebp
    mov [rip+pl_stop],ebp
    mov dword ptr [rip+pl_codes],0
    mov dword ptr [rip+pl_pending],0
    cmp dword ptr [rip+pl_mode],PL_XDATA
    jne .Lpl_next
    mov [rip+pl_stop],ebx
    jmp .Lpl_next

# All fields here are packed nibbles or the version and flags byte.
.Lpl_emit_bits:
    cmp r9d,PL_OP
    jne 1f
    and eax,15
    jmp .Lsy_out_token
1:  cmp r9d,PL_HIGH
    jne 2f
    shr eax,4
    jmp .Lsy_out_byte
2:  cmp r9d,PL_LOW
    jne 3f
    and eax,15
    jmp .Lsy_out_byte
3:  cmp r9d,PL_VERSION
    jne 4f
    and eax,7
    jmp .Lsy_out_byte
4:  shr eax,3
    jmp .Lsy_out_byte

.Lpl_read_bits:
    lea rax,[rsi+2]
    cmp rax,rbp
    ja .Lim_bad
    mov ecx,2
    call .Lim_parse_hex
    cmp r9d,PL_FLAGS
    je 2f
    cmp r9d,PL_VERSION
    je 3f
    cmp eax,15
    ja .Lim_bad
    cmp r9d,PL_HIGH
    jne 1f
    shl eax,4
1:  or [r8],al
    jmp .Lsy_read_field
2:  cmp eax,31
    ja .Lim_bad
    shl eax,3
    jmp 1b
3:  cmp eax,7
    ja .Lim_bad
    jmp 1b

.Lpl_end_row:
    movzx eax,byte ptr [rbp+12]
    add ebx,eax
.Lpl_line:
    call .Lim_lf
.Lpl_next:
    cmp ebx,[rip+pl_limit]
    je .Lpl_done
    ja .Lim_bad
    call .Lim_at
    mov eax,[rip+pl_mode]
    cmp eax,PL_XDATA
    je .Lpl_unwind
    cmp eax,PL_PDATA
    je .Lpl_pdata
    cmp eax,PL_SIG
    je .Lpl_uleb
    cmp eax,PL_GROUP
    je .Lpl_group
    cmp eax,PL_INIT
    je .Lpl_init
    cmp eax,PL_COMP
    jne .Lpl_raw
    cmp ebx,[rip+pl_lo]
    jne .Lpl_raw
    lea rbp,[rip+pl_comp_row]
    jmp .Lpl_fixed
.Lpl_done:
    cmp dword ptr [rip+pl_pending],0
    jne .Lim_bad
    jmp .Lim_metadata
.Lpl_pdata:
    lea rbp,[rip+pl_pdata_row]
    jmp .Lpl_fixed
.Lpl_init:
    lea rbp,[rip+pl_init_row]
    jmp .Lpl_fixed
.Lpl_group:
    mov eax,[rip+pl_limit]
    sub eax,ebx
    test al,3
    jnz .Lim_bad
    cmp ebx,[rip+pl_lo]
    jne 1f
    cmp eax,8
    jb .Lim_bad
    cmp dword ptr [r12+rbx],1
    jne .Lim_bad
    lea rbp,[rip+pl_group_row]
    jmp .Lpl_fixed
1:  mov eax,[r12+rbx]
    test eax,eax
    jz .Lim_bad
    cmp eax,[rip+im_nsec]
    jae .Lim_bad
    lea rbp,[rip+pl_member_row]
.Lpl_fixed:
    movzx eax,byte ptr [rbp+12]
    add eax,ebx
    cmp eax,[rip+pl_stop]
    ja .Lim_bad
    jmp .Lsy_print

# Windows version-one unwind information. The span ends at the next
# referenced header, or at the end of this .xdata fragment. Check that
# optional slots, alignment, and handler fields fit inside that span.
.Lpl_unwind:
    cmp ebx,[rip+pl_stop]
    jb .Lpl_inside
    jne .Lim_bad
    lea rdx,[rip+rt_map]
    lea eax,[rbx+1]
1:  cmp eax,[rip+pl_limit]
    jae 2f
    cmp byte ptr [rdx+rax],PL_UW
    je 2f
    inc eax
    jmp 1b
2:  mov [rip+pl_stop],eax
    sub eax,ebx
    cmp eax,4
    jb .Lim_bad
    movzx eax,byte ptr [r12+rbx]
    cmp eax,1
    je 3f
    cmp eax,9
    je 3f
    cmp eax,25
    jne .Lim_bad
3:  movzx eax,byte ptr [r12+rbx+1]
    mov [rip+pl_last],eax
    movzx eax,byte ptr [r12+rbx+2]
    lea eax,[rbx+rax*2+4]
    cmp eax,[rip+pl_stop]
    ja .Lim_bad
    mov [rip+pl_codes],eax
    xor edx,edx
    test byte ptr [r12+rbx+2],1
    jz 4f
    # Some terminal records are stored without a final alignment word.
    cmp eax,[rip+pl_stop]
    je 4f
    mov edx,1
    add eax,2
4:  test byte ptr [r12+rbx],24
    jz 5f
    or edx,2
    add eax,4
5:  cmp eax,[rip+pl_stop]
    ja .Lim_bad
    mov [rip+pl_pending],edx
    lea rbp,[rip+pl_unwind_row]
    jmp .Lpl_fixed
.Lpl_inside:
    cmp ebx,[rip+pl_codes]
    jb .Lpl_code
    test byte ptr [rip+pl_pending],1
    jz 1f
    and byte ptr [rip+pl_pending],-2
    cmp word ptr [r12+rbx],0
    jne .Lim_bad
    lea rbp,[rip+pl_uwpad_row]
    jmp .Lpl_fixed
1:  test byte ptr [rip+pl_pending],2
    jz .Lpl_raw
    mov dword ptr [rip+pl_pending],0
    lea rbp,[rip+pl_handler_row]
    jmp .Lpl_fixed
.Lpl_code:
    movzx eax,byte ptr [r12+rbx]
    cmp eax,[rip+pl_last]
    ja .Lim_bad
    mov [rip+pl_last],eax
    movzx eax,byte ptr [r12+rbx+1]
    mov edx,eax
    and eax,15
    shr edx,4
    lea rbp,[rip+pl_op_row]
    cmp eax,1
    jne 1f
    cmp edx,1
    ja .Lim_bad
    je 2f
    jmp 3f
1:  cmp eax,4
    je 3f
    cmp eax,8
    je 3f
    cmp eax,5
    je 2f
    cmp eax,9
    jne 4f
2:  add rbp,SY_WIDTH
3:  add rbp,SY_WIDTH
4:  movzx eax,byte ptr [rbp+12]
    add eax,ebx
    cmp eax,[rip+pl_codes]
    ja .Lim_bad
    jmp .Lpl_fixed

# Canonical unsigned LEB128 in the LLVM address-significance tables.
# Preserve every original index even if a later tool changed the COFF
# symbol array. A value here is not a relocation against a primary slot.
.Lpl_uleb:
    xor r8d,r8d
    xor ecx,ecx
1:  cmp ebx,[rip+pl_limit]
    jae .Lim_bad
    movzx eax,byte ptr [r12+rbx]
    inc ebx
    cmp ecx,28
    jb 2f
    cmp eax,15
    ja .Lim_bad
2:  mov edx,eax
    and edx,127
    shl edx,cl
    or r8d,edx
    add ecx,7
    test al,128
    jnz 1b
    test al,al
    jnz 3f
    cmp ecx,7
    jne .Lim_bad
3:  im_put pl_uleb
    mov eax,r8d
    call .Lim_u32
    jmp .Lpl_line

# Encode initialized data without an opaque escape. Keep relocation sites
# separate. Printable runs are a display choice, not a recovered C type.
.Lpl_raw:
    mov ebp,[rip+pl_stop]
    sub ebp,ebx
    jbe .Lim_bad
    lea r9,[rip+rt_fields]
    add r9,rbx
    movzx eax,byte ptr [r9]
    test eax,eax
    jz .Lpl_runs
    lea rbp,[rip+pl_fix32_row]
    cmp eax,4
    je .Lpl_fixed
    cmp eax,8
    jne .Lim_bad
    lea rbp,[rip+pl_fix64_row]
    jmp .Lpl_fixed

.Lpl_runs:
    lea r8,[r12+rbx]
    xor r10d,r10d
    cmp byte ptr [r8],0
    jne .Lpl_chars
1:  cmp byte ptr [r9+r10],0
    jne 2f
    cmp byte ptr [r8+r10],0
    jne 2f
    inc r10d
    cmp r10d,ebp
    jb 1b
2:  cmp r10d,ebp
    je 3f
    cmp r10d,16
    jae 3f
    cmp ebp,128
    ja .Lpl_values
    cmp r10d,4
    jb .Lpl_values
3:  im_put pl_zero
    mov eax,r10d
    call .Lim_u32
    add ebx,r10d
    jmp .Lpl_line
.Lpl_chars:
    cmp byte ptr [r9+r10],0
    jne .Lpl_text
    mov al,[r8+r10]
    cmp al,32
    jb .Lpl_text
    cmp al,126
    ja .Lpl_text
    cmp al,34
    je .Lpl_text
    cmp al,35
    je .Lpl_text
    cmp al,92
    je .Lpl_text
    inc r10d
    cmp r10d,ebp
    jae .Lpl_text
    cmp r10d,128
    jb .Lpl_chars
.Lpl_text:
    cmp r10d,12
    jae 1f
    cmp r10d,3
    jb .Lpl_values
    lea eax,[r10+1]
    cmp eax,ebp
    jb .Lpl_values
1:  add ebx,r10d
    cmp r10d,ebp
    je 2f
    cmp byte ptr [r9+r10],0
    jne 2f
    cmp byte ptr [r8+r10],0
    jne 2f
    inc ebx
    im_put im_asciz
    jmp 3f
2:  im_put pl_utf
3:  lea rax,[rdi+r10+1]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    mov ecx,r10d
    mov rsi,r8
    rep movsb
    mov al,34
    stosb
    jmp .Lpl_line

.Lpl_values:
    cmp ebp,128
    jbe 1f
    mov ebp,128
1:  mov eax,1
2:  cmp eax,ebp
    jae 3f
    cmp byte ptr [r9+rax],0
    jne 3f
    inc eax
    jmp 2b
3:  lea rbp,[rip+pl_byte_row]
    cmp eax,2
    jb .Lpl_fixed
    lea rbp,[rip+pl_word_row]
    cmp eax,4
    jb .Lpl_fixed
    lea rbp,[rip+pl_long_row]
    cmp eax,8
    jb .Lpl_fixed
    lea rbp,[rip+pl_quad_row]
    cmp eax,16
    jb .Lpl_fixed
    shr eax,3
    mov r10d,eax
    im_put pl_list
4:  im_put rt_gap
    mov eax,[r12+rbx+4]
    call .Lim_u32
    mov eax,[r12+rbx]
    call .Lim_u32
    add ebx,8
    dec r10d
    jnz 4b
    jmp .Lpl_line

# Variable length directives. The image builder has already checked the
# offset and trimmed the optional comment. An exact re-dump verifies every
# section marker, directive and annotation before any output is written.
.Lpl_parse:
    cmp dword ptr [rbx],0x7961702e         # .pay
    je .Lpl_parse_area
    cmp dword ptr [rbx],0x6461702e         # .pad
    je .Lpl_parse_pad
    cmp dword ptr [rbx],0x72657a2e         # .zer
    je .Lpl_parse_zero
    cmp dword ptr [rbx],0x6373612e         # .asc
    je .Lpl_parse_string
    cmp dword ptr [rbx],0x656c752e         # .ule
    je .Lpl_parse_uleb
    cmp dword ptr [rbx],0x6175712e         # .qua
    jne .Lsy_schema
    cmp esi,7
    jb .Lsy_schema
    cmp word ptr [rbx+4],0x7364
    jne .Lsy_schema
    lea rsi,[rbx+6]
    xor r9d,r9d
.Lpl_parse_list:
    cmp byte ptr [rsi],32
    jne .Lim_bad
    inc rsi
    lea rax,[rsi+16]
    cmp rax,rbp
    ja .Lim_bad
    lea rax,[r14+8]
    cmp rax,[rip+im_limit]
    ja .Lim_full
    call .Lim_parse_u32
    mov [r14+4],eax
    call .Lim_parse_u32
    mov [r14],eax
    add r14,8
    inc r9d
    cmp r9d,16
    ja .Lim_bad
    cmp rsi,rbp
    jb .Lpl_parse_list
    cmp r9d,2
    jb .Lim_bad
    jmp .Lim_row
.Lpl_parse_area:
    cmp esi,26
    jne .Lim_bad
    cmp dword ptr [rbx+4],0x64616f6c       # load
    jne .Lim_bad
    cmp byte ptr [rbx+8],32
    jne .Lim_bad
    cmp byte ptr [rbx+17],32
    jne .Lim_bad
    lea rsi,[rbx+9]
    call .Lim_parse_u32
    test eax,eax
    jz .Lim_bad
    cmp eax,IM_NSEC
    ja .Lim_bad
    inc rsi
    call .Lim_parse_u32
    test eax,eax
    jz .Lim_bad
    add rax,r14
    cmp rax,[rip+im_limit]
    ja .Lim_full
    jmp .Lim_row
.Lpl_parse_pad:
    cmp esi,13
    jne .Lim_bad
    cmp byte ptr [rbx+4],32
    jne .Lim_bad
    lea rsi,[rbx+5]
    jmp .Lpl_fill
.Lpl_parse_zero:
    cmp esi,14
    jne .Lim_bad
    cmp word ptr [rbx+4],0x206f
    jne .Lim_bad
    lea rsi,[rbx+6]
.Lpl_fill:
    call .Lim_parse_u32
    test eax,eax
    jz .Lim_bad
    mov ecx,eax
    mov rdi,r14
    add r14,rax
    cmp r14,[rip+im_limit]
    ja .Lim_full
    xor eax,eax
    rep stosb
    jmp .Lim_row
.Lpl_parse_string:
    cmp esi,10
    jb .Lim_bad
    cmp esi,137
    ja .Lim_bad
    cmp byte ptr [rbx+4],105
    jne .Lim_bad
    cmp word ptr [rbx+6],0x2220
    jne .Lim_bad
    cmp byte ptr [rbp-1],34
    jne .Lim_bad
    xor r8d,r8d
    cmp byte ptr [rbx+5],105
    je 1f
    cmp byte ptr [rbx+5],122
    jne .Lim_bad
    inc r8d
1:  lea ecx,[rsi-9]
    mov rdi,r14
    add r14,rcx
    add r14,r8
    cmp r14,[rip+im_limit]
    ja .Lim_full
    lea rsi,[rbx+8]
    rep movsb
    test r8d,r8d
    jz .Lim_row
    mov byte ptr [rdi],0
    jmp .Lim_row
.Lpl_parse_uleb:
    cmp esi,17
    jne .Lim_bad
    cmp dword ptr [rbx+4],0x38323162       # b128
    jne .Lim_bad
    cmp byte ptr [rbx+8],32
    jne .Lim_bad
    lea rsi,[rbx+9]
    call .Lim_parse_u32
1:  cmp r14,[rip+im_limit]
    jae .Lim_full
    mov edx,eax
    and edx,127
    shr eax,7
    jz 2f
    or dl,128
    mov [r14],dl
    inc r14
    jmp 1b
2:  mov [r14],dl
    inc r14
    jmp .Lim_row
