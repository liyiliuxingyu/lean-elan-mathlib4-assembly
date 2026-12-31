# SPDX-License-Identifier: Apache-2.0
# The layout reader bounds all section payloads, symbols and relocations.
# Resolve only explicit sizes. A neighbouring symbol never defines the end.
.text
.Lfn_match:
    mov eax,ebx
    call .Lim_symbol
    cmp ecx,[rip+fn_n]
    jne 1f
    lea rdi,[rip+fn_name]
    repe cmpsb
1:  ret

# EAX section number, EDX byte offset. Record exactly one definition.
.Lfn_select:
    cmp qword ptr [rip+fn_range],0
    jne .Lim_bad
    cmp eax,IM_NSEC
    ja .Lim_bad
    lea rdi,[rip+im_map]
    mov rdi,[rdi+rax*8]
    test rdi,rdi
    jz .Lim_bad
    cmp edx,[rdi+IS_SIZE]
    jae .Lim_bad
    mov [rip+fn_range],rdi
    mov [rip+fn_start],edx
    ret

.Lfn_elf:
    xor ebx,ebx
    mov r12,[rip+im_sym]
1:  cmp ebx,[rip+im_nsym]
    jae .Lfn_emit
    movzx eax,byte ptr [r12+4]
    and eax,15
    cmp eax,2                       # STT_FUNC
    jne 2f
    cmp word ptr [r12+6],0
    je 2f
    cmp dword ptr [r12],0
    je 2f
    call .Lfn_match
    jne 2f
    cmp dword ptr [r12+12],0
    jne .Lim_bad
    cmp dword ptr [r12+20],0
    jne .Lim_bad
    movzx eax,word ptr [r12+6]
    mov edx,[r12+8]
    call .Lfn_select
    mov eax,[r12+16]
    mov [rip+fn_length],eax
2:  inc ebx
    add r12,24
    jmp 1b

.Lfn_coff:
    mov r12,[rip+im_sym]
    xor ebx,ebx
    lea rbp,[rip+im_used]
1:  cmp ebx,[rip+im_nsym]
    jae .Lfn_coff_bound
    mov rax,r12
    sub rax,[rip+im_in]
    mov byte ptr [rbp+rax],2         # mark each primary, excluding all auxiliaries
    movzx r13d,byte ptr [r12+17]
    inc r13d
    lea eax,[rbx+r13]
    cmp eax,[rip+im_nsym]
    ja .Lim_bad
    cmp word ptr [r12+14],0x20       # function
    jne 2f
    cmp word ptr [r12+12],0
    jle 2f
    call .Lfn_match
    jne 2f
    movzx eax,word ptr [r12+12]
    mov edx,[r12+8]
    call .Lfn_select
2:  add ebx,r13d
    imul eax,r13d,18
    add r12,rax
    jmp 1b

.Lfn_coff_bound:
    mov r15,[rip+fn_range]
    test r15,r15
    jz .Lim_bad
    mov rsi,[r15+IS_NAME]
    cmp dword ptr [r15+IS_LENGTH],5
    jb .Lim_bad
    cmp dword ptr [rsi],0x7865742e   # .tex
    jne .Lim_bad
    cmp byte ptr [rsi+4],'t'
    jne .Lim_bad
    cmp dword ptr [r15+IS_LENGTH],5
    je .Lfn_pdata
    # Clang COFF: one function in its own .text$SYMBOL COMDAT section.
    cmp byte ptr [rsi+5],'$'
    jne .Lim_bad
    cmp dword ptr [rip+fn_start],0
    jne .Lim_bad
    mov ecx,[rip+fn_n]
    lea eax,[rcx+6]
    cmp eax,[r15+IS_LENGTH]
    jne .Lim_bad
    add rsi,6
    lea rdi,[rip+fn_name]
    repe cmpsb
    jne .Lim_bad
    imul eax,[r15+IS_ID],40
    add rax,[rip+im_in]
    test dword ptr [rax+16],0x1000   # header at 20 + (section-1)*40
    jz .Lim_bad
    mov eax,[r15+IS_SIZE]
    mov [rip+fn_length],eax
    jmp .Lfn_emit

# GNU COFF: check a single pair of .pdata/.xdata sections. The three
# IMAGE_REL_AMD64_ADDR32NB entries on each row must reference the actual
# .text, .text and .xdata section symbols, in order, with zero symbol value.
.Lfn_pdata:
    mov r12,[rip+im_in]
    lea r13,[r12+20]
    mov ebx,1
1:  mov rax,[r13]
    mov rdx,0x000061746164702e       # .pdata
    cmp rax,rdx
    jne 2f
    cmp dword ptr [rip+fn_pdata],0
    jne .Lim_bad
    mov [rip+fn_pdata],ebx
2:  mov rdx,0x000061746164782e       # .xdata
    cmp rax,rdx
    jne 3f
    cmp dword ptr [rip+fn_xdata],0
    jne .Lim_bad
    mov [rip+fn_xdata],ebx
3:  add r13,40
    inc ebx
    cmp ebx,[rip+im_nsec]
    jbe 1b
    mov eax,[rip+fn_xdata]
    test eax,eax
    jz .Lim_bad
    imul eax,eax,40
    lea rbp,[r12+rax-20]
    mov eax,[rip+fn_pdata]
    test eax,eax
    jz .Lim_bad
    imul eax,eax,40
    lea rax,[r12+rax-20]
    mov edx,[rax+36]
    or edx,[rbp+36]
    test edx,0x210000a0              # reject overflow, uninitialized or executable
    jnz .Lim_bad
    cmp dword ptr [rbp+20],0
    je .Lim_bad
    mov edx,[rax+20]
    test edx,edx
    jz .Lim_bad
    lea r13,[r12+rdx]
    movzx r14d,word ptr [rax+32]
    test r14d,r14d
    jz .Lim_bad
    shl r14d,2
    cmp r14d,[rax+16]
    jne .Lim_bad
    mov edx,[rax+24]
    add rdx,r12
    xor ebx,ebx
    xor r8d,r8d
.Lfn_pdata_row:
    mov eax,r14d
    sub eax,ebx
    jb .Lim_bad
    jz .Lfn_emit
    cmp eax,12
    jb .Lim_bad
    mov ecx,[r15+IS_ID]
    call .Lfn_section_ref
    call .Lfn_section_ref
    mov ecx,[rip+fn_xdata]
    call .Lfn_section_ref
    mov eax,[r13+rbx-4]
    add eax,4
    jc .Lim_bad
    cmp eax,[rbp+16]
    ja .Lim_bad
    mov eax,[r13+rbx-12]
    cmp eax,r8d
    jb .Lim_bad
    mov r8d,[r13+rbx-8]
    cmp r8d,eax
    jbe .Lim_bad
    cmp r8d,[r15+IS_SIZE]
    ja .Lim_bad
    cmp eax,[rip+fn_start]
    jne .Lfn_pdata_row
    mov eax,r8d
    sub eax,[rip+fn_start]
    mov [rip+fn_length],eax
    jmp .Lfn_pdata_row

.Lfn_section_ref:
    cmp [rdx],ebx
    jne .Lim_bad
    cmp word ptr [rdx+8],3
    jne .Lim_bad
    mov eax,[rdx+4]
    cmp eax,[rip+im_nsym]
    jae .Lim_bad
    imul eax,eax,18
    add rax,[rip+im_sym]
    mov r9,rax
    sub r9,r12
    lea r10,[rip+im_used]
    cmp byte ptr [r10+r9],2
    jne .Lim_bad
    cmp dword ptr [rax+8],0
    jne .Lim_bad
    cmp dword ptr [rax+12],ecx      # section and Type = IMAGE_SYM_TYPE_NULL
    jne .Lim_bad
    cmp byte ptr [rax+16],3         # IMAGE_SYM_CLASS_STATIC
    jne .Lim_bad
    imul r9d,ecx,40
    mov r10,[rax]
    cmp r10,[r12+r9-20]
    jne .Lim_bad
    add ebx,4
    add rdx,10
    ret
