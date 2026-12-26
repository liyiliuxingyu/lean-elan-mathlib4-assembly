# SPDX-License-Identifier: Apache-2.0
# Read symbols once. ELF local string labels need not be in address order.
# The next index belongs to exactly one section and is assigned on insertion.
.Lef_symbols:
    mov r13,[rip+ef_syms]
    mov rax,[r13]
    or rax,[r13+8]
    or rax,[r13+16]
    jnz .Lrc_bad
    cmp dword ptr [r13+28],0xfff10004
    jne .Lrc_bad
    mov eax,[r13+24]
    call .Lef_name
    mov ebx,2
    add r13,48
.Lef_one_sym:
    cmp ebx,[rip+ef_nsym]
    jae .Lrc_ret
    cmp byte ptr [r13+5],0
    jne .Lrc_bad
    movzx r12d,word ptr [r13+6]
    cmp r12d,[rip+ef_nsec]
    jae .Lrc_bad
    cmp byte ptr [r13+4],3
    je .Lef_section_symbol
    mov eax,[r13]
    call .Lef_name
    test r12d,r12d
    jz .Lef_external
    movzx eax,byte ptr [r13+4]
    cmp eax,2
    jbe 1f
    cmp eax,17
    je 1f
    cmp eax,18
    jne .Lrc_bad
1:  ef_header r14,r12
    cmp dword ptr [r14+4],1
    je 2f
    cmp dword ptr [r14+4],8
    jne .Lrc_bad
2:  mov r15,[r13+8]
    mov rax,r15
    add rax,[r13+16]
    jc .Lrc_bad
    cmp rax,[r14+32]
    ja .Lrc_bad
    lea rdx,[rip+ef_head]
    lea rdx,[rdx+r12*4]
    lea r8,[rip+ef_next]
.Lef_find_slot:
    mov eax,[rdx]
    test eax,eax
    jz .Lef_insert
    ef_symbol rcx,rax
    cmp r15,[rcx+8]
    je .Lrc_bad
    jb .Lef_insert
    lea rdx,[r8+rax*4]
    jmp .Lef_find_slot
.Lef_insert:
    mov [r8+rbx*4],eax
    mov [rdx],ebx
    jmp .Lef_next_sym
.Lef_section_symbol:
    test r12d,r12d
    jz .Lrc_bad
    cmp dword ptr [r13],0
    jne .Lrc_bad
    jmp 1f
.Lef_external:
    cmp byte ptr [r13+4],16
    jne .Lrc_bad
1:  mov rax,[r13+8]
    or rax,[r13+16]
    jnz .Lrc_bad
.Lef_next_sym:
    add r13,24
    inc ebx
    jmp .Lef_one_sym

# EAX = symbol, EDX = 0, R_X86_64_PLT32 or R_X86_64_REX_GOTPCRELX.
# Local data and functions may name a section. For global definitions use
# the section-local alias to preserve the section relocation on reassembly.
.Lef_ref:
    cmp eax,2
    jb .Lrc_bad
    cmp eax,[rip+ef_nsym]
    jae .Lrc_bad
    ef_symbol r8,rax
    cmp byte ptr [r8+4],3
    jne .Lef_ref_name
    xor edx,edx
    movzx r9d,word ptr [r8+6]
    lea rax,[rip+ef_head]
    mov eax,[rax+r9*4]
    test eax,eax
    jz .Lef_ref_alias
    ef_symbol r8,rax
    cmp qword ptr [r8+8],0
    jne .Lef_ref_alias
    cmp byte ptr [r8+4],16
    jb .Lef_ref_name
.Lef_ref_alias:
    rcput rc_sec
    mov eax,r9d
    jmp .Lrc_number
.Lef_ref_name:
    mov eax,[r8]
    call .Lef_lookup
    call .Lrc_text
    cmp edx,4
    je 1f
    cmp edx,42
    jne .Lrc_ret
    rcput ef_got
    ret
1:  rcput ef_plt
    ret

# Reopen merged .rodata.cst* sections at their owning functions. Group
# .LCPI<function>_<item> by function while retaining section and offset order.
.Lef_constants:
    mov dword ptr [rip+ef_pending],0
    mov r12d,3
.Lef_scan_pool:
    cmp r12d,[rip+ef_nsec]
    jae .Lrc_ret
    lea rax,[rip+ef_head]
    mov ebx,[rax+r12*4]
    test ebx,ebx
    jz .Lef_scan_next
    ef_symbol r14,rbx
    cmp byte ptr [r14+4],0
    jne .Lef_scan_next
    cmp qword ptr [r14+8],0
    jne .Lrc_bad
    ef_header r13,r12
    cmp qword ptr [r13+8],0x12
    jne .Lrc_bad
    lea rax,[rip+ef_rela]
    cmp qword ptr [rax+r12*8],0
    jne .Lrc_bad
    lea rax,[rip+ef_pool_flag]
    mov byte ptr [rax+r12],1
.Lef_pool_add:
    ef_symbol r14,rbx
    cmp byte ptr [r14+4],0
    jne .Lrc_bad
    mov eax,[r14]
    call .Lef_lookup
    # Check the prefix one byte at a time at the end of the string table.
    cmp byte ptr [rsi],46
    jne .Lrc_bad
    cmp byte ptr [rsi+1],76
    jne .Lrc_bad
    cmp byte ptr [rsi+2],67
    jne .Lrc_bad
    cmp byte ptr [rsi+3],80
    jne .Lrc_bad
    cmp byte ptr [rsi+4],73
    jne .Lrc_bad
    add rsi,5
    xor ecx,ecx
1:  movzx eax,byte ptr [rsi]
    inc rsi
    sub eax,48
    cmp eax,9
    ja .Lrc_bad
    imul ecx,ecx,10
    add ecx,eax
    cmp ecx,[rip+ef_nsec]
    jae .Lrc_bad
    cmp byte ptr [rsi],95
    jne 1b
2:  inc rsi
    movzx eax,byte ptr [rsi]
    sub eax,48
    cmp eax,9
    ja .Lrc_bad
    cmp byte ptr [rsi+1],0
    jne 2b
    lea rax,[rip+ef_pool_head]
    lea rdx,[rip+ef_pool_tail]
    lea r8,[rip+ef_pool_next]
    cmp dword ptr [rax+rcx*4],0
    jne 3f
    mov [rax+rcx*4],ebx
    jmp 4f
3:  mov eax,[rdx+rcx*4]
    mov [r8+rax*4],ebx
4:  mov [rdx+rcx*4],ebx
    mov dword ptr [r8+rbx*4],0
    inc dword ptr [rip+ef_pending]
    lea rax,[rip+ef_next]
    mov ebx,[rax+rbx*4]
    test ebx,ebx
    jnz .Lef_pool_add
.Lef_scan_next:
    inc r12d
    jmp .Lef_scan_pool

# Print a symbol definition; R10D is the previously validated symbol index.
.Lef_label:
    ef_symbol r11,r10
    cmp byte ptr [r11+4],16
    jb 1f
    rcput ef_global
    call .Lef_label_name
    rcput rc_newline
1:  movzx eax,byte ptr [r11+4]
    test eax,eax
    jz .Lef_label_raw
    and al,15
    cmp al,2
    je 2f
    cmp qword ptr [r11+8],0
    je .Lef_label_raw
    call .Lef_object_type
    jmp .Lef_label_raw
2:  rcput ef_type
    call .Lef_label_name
    rcput ef_function
.Lef_label_raw:
    call .Lef_label_name
    rcput rc_colon
    cmp byte ptr [r11+4],0
    je .Lrc_ret
    rcput ef_sz
    call .Lef_label_name
    rcchar 44
    mov rax,[r11+16]
    call .Lrc_number
    rcput rc_newline
    ret
.Lef_object_type:
    rcput ef_type
    call .Lef_label_name
    rcput ef_object
    ret
.Lef_label_name:
    mov eax,[r11]
    call .Lef_lookup
    jmp .Lrc_text
