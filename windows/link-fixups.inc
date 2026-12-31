# SPDX-License-Identifier: Apache-2.0
# Apply each relocation to a distinct field. Marking the first byte of
# ADDR64 fields lets the PE base relocation pass visit them in RVA order,
# even when an input object's COFF relocation records are not sorted.
.text
.Lpatch_all:
    lea r14,[rip+sections]
    mov r15d,[rip+num_sections]
.Lpatch_section:
    mov r13d,[r14+S_COUNT]
    test r13d,r13d
    jz .Lnext_input
    mov r12,[r14+S_FIX]
.Lpatch:
    mov edx,[r12+4]
    cmp edx,[r14+S_NSYM]
    jae .Lrel_bad
    shl edx,SYM_SHIFT
    add rdx,[r14+S_SYMS]
    mov eax,[rdx+Y_CLASS]
    cmp eax,2
    je 1f
    cmp eax,3
    jne .Lrel_bad
1:  mov rax,[rdx+Y_TARGET]
    test rax,rax
    jz .Lrel_bad
    mov r9d,[rax+Y_RVA]
    test r9d,r9d
    jz .Lrel_bad
    mov ebx,[r12]
    mov ecx,[r14+S_SIZE]
    sub ecx,ebx
    jb .Lrel_bad
    cmp ecx,4
    jb .Lrel_bad
    mov ebp,[r14+S_OFF]
    add ebp,ebx
    lea rdi,[rip+output]
    add rdi,rbp
    lea rsi,[rip+patches]
    add rsi,rbp
    movzx edx,word ptr [r12+8]
    cmp edx,1
    je .Laddr64
    cmp dword ptr [rsi],0
    jne .Lrel_bad
    mov dword ptr [rsi],0x01010101
    movsxd rax,dword ptr [rdi]
    add rax,r9
    cmp edx,3
    je .Laddr32nb
    cmp edx,4
    jne .Lrel_bad
    cmp dword ptr [r14+S_RANK],10
    ja .Lrel_bad
    # REL32. The reference address is immediately after the field.
    add ebx,[r14+S_RVA]
    add ebx,4
    sub rax,rbx
    movsxd rdx,eax
    cmp rax,rdx
    jne .Lrel_bad
    jmp .Lpatch32
.Laddr32nb:
    .ifdef GUI_LINK
    cmp dword ptr [r14+S_RANK],14
    je .Lresource_relative
    .endif
    cmp dword ptr [r14+S_RANK],11
    jne .Lrel_bad
    .ifdef GUI_LINK
.Lresource_relative:
    .endif
    cmp rax,MAX_IMAGE
    jae .Lrel_bad
.Lpatch32:
    mov [rdi],eax
    jmp .Lpatch_next
.Laddr64:
    cmp ecx,8
    jb .Lrel_bad
    mov eax,[r14+S_RANK]
    dec eax
    cmp eax,9
    ja .Lrel_bad
    cmp qword ptr [rsi],0
    jne .Lrel_bad
    mov dword ptr [rsi],0x01010102
    mov dword ptr [rsi+4],0x01010101
    add r9,[rdi]
    cmp r9,MAX_IMAGE
    jae .Lrel_bad
    movabs rax,IMAGE_BASE
    add rax,r9
    mov [rdi],rax
.Lpatch_next:
    add r12,10
    dec r13d
    jnz .Lpatch
.Lnext_input:
    add r14,128
    dec r15d
    jnz .Lpatch_section
    ret

.Lreloc_directory:
    lea rdi,[rip+output]
    lea rsi,[rip+patches]
    movzx r15d,word ptr [rip+output+134]
    lea r14,[rip+output+392]
    mov r10d,[rip+file_bytes]
    xor r11d,r11d
    mov r9d,-1
.Lscan_section:
    mov ecx,[r14+16]
    test ecx,ecx
    jz .Lscanned
    mov ebx,[r14+20]
    mov r13d,[r14+12]
    sub r13d,ebx
.Lscan_next:
    cmp byte ptr [rsi+rbx],2
    jne .Lscan_skip
    lea r8d,[r13+rbx]
    mov edx,r8d
    and edx,-4096
    cmp edx,r9d
    je .Lpage_open
    call .Lclose_page
    cmp r10d,MAX_OUTPUT-8
    ja .Llimit
    mov r9d,edx
    mov [rdi+r10],edx
    mov r11d,r10d
    add r10d,8
.Lpage_open:
    cmp r10d,MAX_OUTPUT-2
    ja .Llimit
    and r8d,4095
    or r8d,0xa000                  # IMAGE_REL_BASED_DIR64
    mov [rdi+r10],r8w
    add r10d,2
.Lscan_skip:
    inc ebx
    dec ecx
    jnz .Lscan_next
.Lscanned:
    add r14,40
    dec r15d
    jnz .Lscan_section
    call .Lclose_page
    sub r10d,[rip+file_bytes]
    mov [rip+section_size],r10d
    mov r12d,7
    jmp .Lcommit
.Lclose_page:
    test r11d,r11d
    jz 1f
    add r10d,3
    and r10d,-4
    mov eax,r10d
    sub eax,r11d
    mov [rdi+r11+4],eax
1:  ret

.Lfinish:
    mov eax,[rip+next_rva]
    mov [rip+output+208],eax
    # The checksum field is still zero. Fold the little-endian 16-bit
    # words with end-around carry, then add the complete file length.
    mov ecx,[rip+file_bytes]
    shr ecx,1
    lea rsi,[rip+output]
    xor eax,eax
1:  movzx edx,word ptr [rsi]
    add rax,rdx
    add rsi,2
    dec ecx
    jnz 1b
2:  movzx edx,ax
    shr rax,16
    add rax,rdx
    cmp rax,65535
    ja 2b
    add eax,[rip+file_bytes]
    mov [rip+output+216],eax
    ret
