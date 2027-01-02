# SPDX-License-Identifier: Apache-2.0
# Scan the file layout of an AMD64 COFF or little-endian x86-64 ELF object.
# No OS calls. Private single-threaded state shared by the two image modes.
# Executable spans are derived from the actual section headers on both paths.
# This is a reader for the pinned compiler outputs, not a general linker.
.intel_syntax noprefix
.ifdef ELAN_TEXT
.equ IM_MAX,67108864                 # Rust core lib.rmeta is over 56 MiB
.else
.ifdef SYMBOL_TEXT
.equ IM_MAX,33554432
.else
.ifdef RELOC_LIBRARY
.equ IM_MAX,33554432                 # includes the ICU data member
.else
.equ IM_MAX,16777216
.endif
.endif
.endif
.equ IM_NSEC,32767
.equ IM_COFF,1
.equ IM_ELF,2
.equ IS_START,0
.equ IS_SIZE,4
.equ IS_ID,8
.equ IS_NREL,12
.equ IS_REL,16
.equ IS_NAME,24
.equ IS_LENGTH,32
.equ IS_POOL,36
.equ IS_BYTES,40
.bss
.balign 16
im_saved:   .skip 8
im_in:      .skip 8
im_size:    .skip 8
im_sym:     .skip 8
im_str:     .skip 8
im_strend:  .skip 8
.ifdef SCALAR_ELF
im_names:   .skip 8
im_namend:  .skip 8
.endif
im_table:   .skip 8
im_nsym:    .skip 4
im_nsec:    .skip 4
im_type:    .skip 4
im_count:   .skip 4
im_sections:.skip IM_NSEC*IS_BYTES
im_map:     .skip (IM_NSEC+1)*8
im_used:    .skip IM_MAX
.text

# RDI base, RSI object length. Reject overlapping section or table payloads.
.Lim_layout:
    cmp rsi,20
    jb .Lim_bad
    cmp rsi,IM_MAX
    ja .Lim_full
    mov [rip+im_in],rdi
    mov [rip+im_size],rsi
    mov r12,rdi
    mov dword ptr [rip+im_count],0
    xor eax,eax
    mov ecx,esi
    lea rdi,[rip+im_used]
    rep stosb
    mov ecx,IM_NSEC+1
    lea rdi,[rip+im_map]
    rep stosq
    cmp word ptr [r12],0x8664
    je .Lim_coff
    cmp dword ptr [r12],0x464c457f
    je .Lim_elf
    jmp .Lim_bad

# RAX file offset, RDX size. Require an unclaimed, bounded span.
.Lim_claim:
    mov rcx,[rip+im_size]
    sub rcx,rax
    jb .Lim_bad
    cmp rcx,rdx
    jb .Lim_bad
    test edx,edx
    jz 1f
    lea rdi,[rip+im_used]
    add rdi,rax
    mov rsi,rdi
    mov ecx,edx
    xor eax,eax
    repe scasb
    jne .Lim_bad
    mov rdi,rsi
    mov ecx,edx
    inc eax
    rep stosb
1:  ret

# Record one nonempty executable section. Input: EAX start, EDX size,
# R14D section index. R15 returns the new slot. Code must be in file order.
.Lim_add:
    mov ecx,[rip+im_count]
    cmp ecx,IM_NSEC
    jae .Lim_bad
    imul esi,ecx,IS_BYTES
    lea r15,[rip+im_sections]
    add r15,rsi
    test ecx,ecx
    jz 1f
    mov esi,[r15-IS_BYTES+IS_START]
    add esi,[r15-IS_BYTES+IS_SIZE]
    cmp eax,esi
    jb .Lim_bad
1:  inc dword ptr [rip+im_count]
    lea rsi,[rip+im_map]
    mov [rsi+r14*8],r15
    mov [r15+IS_START],eax
    mov [r15+IS_SIZE],edx
    mov [r15+IS_ID],r14d
    mov dword ptr [r15+IS_NREL],0
    mov dword ptr [r15+IS_POOL],0
    mov qword ptr [r15+IS_REL],0
    ret

.Lim_coff:
    mov dword ptr [rip+im_type],IM_COFF
    # Clang objects use zero flags. MinGW import objects can indicate
    # stripped line numbers (4) and, for empty descriptors, no relocations (5).
    mov eax,[r12+16]
    test eax,eax
    jz 1f
    cmp eax,0x00040000
    je 1f
    cmp eax,0x00050000
    jne .Lim_bad
1:
    movzx eax,word ptr [r12+2]
    test eax,eax
    jz .Lim_bad
    cmp eax,IM_NSEC
    ja .Lim_bad
    mov [rip+im_nsec],eax
    imul edx,eax,40
    add edx,20
    xor eax,eax
    call .Lim_claim
    mov eax,[r12+8]
    mov ecx,[r12+12]
    mov [rip+im_nsym],ecx
    imul rdx,rcx,18
    lea rsi,[rax+rdx+4]
    cmp rsi,[rip+im_size]
    ja .Lim_bad
    lea rcx,[r12+rax]
    mov [rip+im_sym],rcx
    add rcx,rdx
    mov [rip+im_str],rcx
    mov ecx,[rcx]
    cmp ecx,4
    jb .Lim_bad
    add rdx,rcx
    lea rsi,[rax+rdx]
    cmp rsi,[rip+im_size]
    jne .Lim_bad
    add rsi,r12
    mov [rip+im_strend],rsi
    call .Lim_claim
    lea r13,[r12+20]
    mov r14d,1
.Lim_coff_loop:
    cmp qword ptr [r13+8],0
    jne .Lim_bad
    cmp dword ptr [r13+28],0
    jne .Lim_bad
    cmp word ptr [r13+34],0
    jne .Lim_bad
    mov ebx,[r13+36]
    mov eax,ebx
    and eax,0x20000020
    jz 1f
    cmp eax,0x20000020              # executable code must carry both flags
    jne .Lim_bad
1:  mov edx,[r13+16]
    test edx,edx
    jz .Lim_coff_rel
    mov eax,[r13+20]
    test eax,eax
    jnz 2f
    test ebx,0x20000020
    jnz .Lim_bad
    test ebx,0x80                   # uninitialized data
    jz .Lim_bad
    jmp .Lim_coff_rel
2:  call .Lim_claim
    test ebx,0x20
    jz .Lim_coff_rel
    mov eax,[r13+20]
    call .Lim_add
    mov rsi,r13
    call .Lim_coff_name
    mov [r15+IS_NAME],rsi
    mov [r15+IS_LENGTH],ecx
    call .Lim_coff_pool
.Lim_coff_rel:
    test ebx,0x01000000             # extended relocation count
    jnz .Lim_coff_extdata
    movzx edx,word ptr [r13+32]
    test edx,edx
    jz .Lim_coff_next
    test byte ptr [r12+18],1
    jnz .Lim_bad
    imul edx,edx,10
    mov eax,[r13+24]
    call .Lim_claim
    test ebx,0x20
    jz .Lim_coff_next
    cmp dword ptr [r13+16],0
    je .Lim_bad
    movzx eax,word ptr [r13+32]
    mov [r15+IS_NREL],eax
    mov eax,[r13+24]
    add rax,r12
    mov [r15+IS_REL],rax
.Lim_coff_next:
    add r13,40
    inc r14d
    cmp r14d,[rip+im_nsec]
    jbe .Lim_coff_loop
    jmp .Lim_validate_rels

# GNU as stores the extended count, including its marker, in the
# first relocation. Only initialized non-executable data with ordered
# ADDR64 fields is admitted here. Code remains on the normal path.
.Lim_coff_extdata:
    cmp word ptr [r13+32],0xffff
    jne .Lim_bad
    test byte ptr [r12+18],1
    jnz .Lim_bad
    mov eax,ebx
    and eax,0x200000e0
    cmp eax,0x40
    jne .Lim_bad
    cmp dword ptr [r13+20],0
    je .Lim_bad
    mov eax,[r13+24]
    lea rcx,[rax+10]
    cmp rcx,[rip+im_size]
    ja .Lim_bad
    lea r8,[r12+rax]
    cmp dword ptr [r8+4],0
    jne .Lim_bad
    cmp word ptr [r8+8],0
    jne .Lim_bad
    mov r9d,[r8]
    cmp r9d,65536
    jb .Lim_bad
    imul rdx,r9,10
    call .Lim_claim
    # Mark real primary records inside the already claimed COFF symbol
    # table. An auxiliary record is never a valid relocation target.
    mov rdx,[rip+im_sym]
    mov r10,rdx
    sub r10,r12
    lea rax,[rip+im_used]
    add r10,rax
    # A second overflow section can reuse the primary-symbol bitmap.
    # The first symbol is always a primary. Reject an empty table here.
    cmp dword ptr [rip+im_nsym],0
    je .Lim_bad
    cmp byte ptr [r10],2
    je 2f
    xor ecx,ecx
1:  cmp ecx,[rip+im_nsym]
    je 2f
    ja .Lim_bad
    imul eax,ecx,18
    mov byte ptr [r10+rax],2
    movzx eax,byte ptr [rdx+rax+17]
    lea ecx,[rcx+rax+1]
    jmp 1b
2:  xor ecx,ecx
3:  add r8,10
    cmp word ptr [r8+8],1             # IMAGE_REL_AMD64_ADDR64
    jne .Lim_bad
    mov eax,[r8+4]
    cmp eax,[rip+im_nsym]
    jae .Lim_bad
    imul eax,eax,18
    cmp byte ptr [r10+rax],2
    jne .Lim_bad
    mov eax,[r8]
    cmp eax,ecx
    jb .Lim_bad
    add eax,8
    jc .Lim_bad
    cmp eax,[r13+16]
    ja .Lim_bad
    mov ecx,eax
    dec r9d
    cmp r9d,1
    ja 3b
    jmp .Lim_coff_next

# Some MinGW x87 objects begin their first .text section with a pool
# of binary64 constants. Recognize this narrow layout by COFF labels at
# consecutive 8-byte offsets followed by the external function, and a
# RIP-relative FLD of the first slot at that function's entry. An offset
# alone or a decoding failure must never turn instructions into data.
.Lim_coff_pool:
    cmp r14d,1
    jne .Lim_no_pool
    cmp word ptr [r13+32],0
    jne .Lim_no_pool
    mov ecx,[rip+im_nsym]
    cmp ecx,3
    jb .Lim_no_pool
    mov rsi,[rip+im_sym]
    cmp byte ptr [rsi+16],103        # IMAGE_SYM_CLASS_FILE
    jne .Lim_no_pool
    movzx eax,byte ptr [rsi+17]
    inc eax
    sub ecx,eax
    jbe .Lim_no_pool
    imul eax,eax,18
    add rsi,rax
    xor edx,edx
1:  cmp word ptr [rsi+12],1
    jne .Lim_no_pool
    cmp dword ptr [rsi+8],edx
    jne .Lim_no_pool
    cmp byte ptr [rsi+16],6         # IMAGE_SYM_CLASS_LABEL
    jne 2f
    cmp byte ptr [rsi+17],0
    jne .Lim_no_pool
    cmp word ptr [rsi+14],0
    jne .Lim_no_pool
    add edx,8
    cmp edx,64
    ja .Lim_no_pool
    add rsi,18
    dec ecx
    jnz 1b
    ret
2:  test edx,edx
    jz .Lim_no_pool
    cmp word ptr [rsi+14],0x20      # IMAGE_SYM_DTYPE_FUNCTION
    jne .Lim_no_pool
    cmp byte ptr [rsi+16],2
    jne .Lim_no_pool
    movzx eax,byte ptr [rsi+17]
    cmp eax,ecx
    jae .Lim_no_pool
    lea eax,[rdx+6]
    cmp eax,[r15+IS_SIZE]
    ja .Lim_no_pool
    mov esi,[r15+IS_START]
    add rsi,r12
    cmp word ptr [rsi+rdx],0x05dd   # fld qword ptr [rip - (pool+6)]
    jne .Lim_no_pool
    neg eax
    cmp dword ptr [rsi+rdx+2],eax
    jne .Lim_no_pool
    mov [r15+IS_POOL],edx
.Lim_no_pool:
    ret

# COFF section names can contain a slash and a string table offset.
.Lim_coff_name:
    cmp byte ptr [rsi],47
    jne .Lim_inline
    mov ecx,1
    xor eax,eax
1:  movzx edx,byte ptr [rsi+rcx]
    test edx,edx
    jz 2f
    sub edx,48
    cmp edx,9
    ja .Lim_bad
    imul eax,eax,10
    add eax,edx
    inc ecx
    cmp ecx,8
    jb 1b
2:  cmp eax,4
    jb .Lim_bad
    jmp .Lim_string
.Lim_inline:
    lea rdx,[rsi+8]
    mov r8d,1
    jmp .Lim_name
.Lim_string:
    xor r8d,r8d
    mov rsi,[rip+im_str]
    add rsi,rax
    mov rdx,[rip+im_strend]
    cmp rsi,rdx
    jae .Lim_bad
.Lim_name:
    xor ecx,ecx
1:  lea rax,[rsi+rcx]
    cmp rax,rdx
    jae 2f
    movzx eax,byte ptr [rax]
    test eax,eax
    jz 3f
    cmp eax,32
    jb .Lim_bad
    cmp eax,126
    ja .Lim_bad
    inc ecx
    cmp ecx,4096
    ja .Lim_bad
    jmp 1b
2:  test r8d,r8d                    # inline names have no required terminator
    jz .Lim_bad
3:  ret

.Lim_elf:
    mov dword ptr [rip+im_type],IM_ELF
    cmp qword ptr [rip+im_size],64
    jb .Lim_bad
    cmp word ptr [r12+4],0x0102
    jne .Lim_bad
    cmp byte ptr [r12+6],1
    jne .Lim_bad
    cmp dword ptr [r12+16],0x003e0001
    jne .Lim_bad
    cmp dword ptr [r12+20],1
    jne .Lim_bad
    cmp qword ptr [r12+24],0
    jne .Lim_bad
    cmp qword ptr [r12+32],0
    jne .Lim_bad
    cmp dword ptr [r12+52],64
    jne .Lim_bad
    cmp dword ptr [r12+56],0x00400000
    jne .Lim_bad
    movzx eax,word ptr [r12+60]
    cmp eax,2
    jb .Lim_bad
    cmp eax,IM_NSEC
    ja .Lim_bad
    mov [rip+im_nsec],eax
    xor eax,eax
    mov edx,64
    call .Lim_claim
    mov rax,[r12+40]
    mov edx,[rip+im_nsec]
    shl edx,6
    call .Lim_claim
    mov rax,[r12+40]
    lea rcx,[rax+rdx]
    cmp rcx,[rip+im_size]
    .ifdef FRONT_ELF
    # The LeanAsm generators also put the section table immediately
    # after the ELF header. .Lim_claim has already bounded that table.
    je 1f
    cmp rax,64
    jne .Lim_bad
1:
    .else
    jne .Lim_bad
    .endif
    add rax,r12
    mov [rip+im_table],rax
    movzx ecx,word ptr [r12+62]
    cmp ecx,[rip+im_nsec]
    jae .Lim_bad
    shl ecx,6
    add rcx,rax
    cmp dword ptr [rcx+4],3
    jne .Lim_bad
    mov rax,[rcx+24]
    mov rdx,[rcx+32]
    mov rcx,[rip+im_size]
    sub rcx,rax
    jb .Lim_bad
    cmp rdx,rcx
    ja .Lim_bad
    add rax,r12
    mov [rip+im_str],rax
    add rax,rdx
    mov [rip+im_strend],rax
    mov qword ptr [rip+im_sym],0
    mov r13,[rip+im_table]
    mov rdi,r13
    mov ecx,8
    xor eax,eax
    repe scasq
    jne .Lim_bad
    add r13,64
    mov r14d,1
.Lim_elf_loop:
    mov ebx,[r13+4]
    test dword ptr [r13+8],4
    jz 1f
    cmp ebx,1                        # executable sections must be PROGBITS
    jne .Lim_bad
1:  cmp ebx,8
    je .Lim_elf_next                 # SHT_NOBITS
    mov rax,[r13+24]
    mov rdx,[r13+32]
    call .Lim_claim
    cmp ebx,2
    je .Lim_symtab
    cmp ebx,4
    je .Lim_rela
    cmp ebx,9                        # REL without explicit addends unsupported
    je .Lim_bad
    test dword ptr [r13+8],4
    jz .Lim_elf_next
    test edx,edx
    jz .Lim_elf_next
    mov rax,[r13+24]
    call .Lim_add
    mov eax,[r13]
    call .Lim_string
    mov [r15+IS_NAME],rsi
    mov [r15+IS_LENGTH],ecx
    jmp .Lim_elf_next
.Lim_symtab:
    .ifdef SYMBOL_TEXT
    mov eax,[r13+44]
    mov [rip+sy_local],eax
    .endif
    cmp qword ptr [rip+im_sym],0
    jne .Lim_bad
    .ifdef SCALAR_ELF
    # GNU as generally uses a separate symbol name table. Its range is
    # checked here even when the STRTAB occurs after the SYMTAB.
    mov eax,[r13+40]
    cmp eax,[rip+im_nsec]
    jae .Lim_bad
    shl eax,6
    add rax,[rip+im_table]
    cmp dword ptr [rax+4],3
    jne .Lim_bad
    mov rdx,[rax+32]
    mov rax,[rax+24]
    mov rcx,[rip+im_size]
    sub rcx,rax
    jb .Lim_bad
    cmp rdx,rcx
    ja .Lim_bad
    add rax,r12
    mov [rip+im_names],rax
    add rax,rdx
    mov [rip+im_namend],rax
    .else
    movzx eax,word ptr [r12+62]      # shared name table in the pinned objects
    cmp eax,[r13+40]
    jne .Lim_bad
    .endif
    mov rax,[r13+24]
    add rax,r12
    mov [rip+im_sym],rax
    call .Lim_rows
    mov [rip+im_nsym],eax
    jmp .Lim_elf_next
.Lim_rela:
    mov eax,[r13+44]
    test eax,eax
    jz .Lim_bad
    cmp eax,r14d                     # a relocation section follows its target
    jae .Lim_bad
    mov ecx,[r13+40]
    cmp ecx,[rip+im_nsec]
    jae .Lim_bad
    shl ecx,6
    add rcx,[rip+im_table]
    cmp dword ptr [rcx+4],2
    jne .Lim_bad
    lea rcx,[rip+im_map]
    mov r15,[rcx+rax*8]
    call .Lim_rows
    test r15,r15
    jz .Lim_elf_next                 # non-executable target
    cmp qword ptr [r15+IS_REL],0
    jne .Lim_bad
    mov [r15+IS_NREL],eax
    mov rax,[r13+24]
    add rax,r12
    mov [r15+IS_REL],rax
.Lim_elf_next:
    add r13,64
    inc r14d
    cmp r14d,[rip+im_nsec]
    jb .Lim_elf_loop
    .ifdef FRONT_ELF
    # Every nonempty file-backed section has now passed .Lim_claim.
    # Reject unowned trailing bytes even when the table precedes data.
    lea rdi,[rip+im_used]
    mov rax,[rip+im_size]
    cmp byte ptr [rdi+rax-1],1
    jne .Lim_bad
    .endif
    cmp qword ptr [rip+im_sym],0
    .ifdef ELAN_TEXT
    jne .Lim_validate_rels
    # Empty libgcc compilation units can have no SHT_SYMTAB. Never
    # carry symbol counts over from a previous object in a batch.
    cmp dword ptr [rip+im_count],0
    jne .Lim_bad
    mov dword ptr [rip+im_nsym],0
    mov dword ptr [rip+sy_local],0
    mov rdi,[rip+im_table]
    mov ecx,[rip+im_nsec]
.Lim_inert:
    mov eax,[rdi+4]
    cmp eax,4                       # RELA
    je .Lim_bad
    cmp eax,17                      # GROUP
    je .Lim_bad
    cmp dword ptr [rdi+40],0
    jne .Lim_bad
    cmp eax,1                       # PROGBITS
    je 1f
    cmp eax,8                       # NOBITS
    jne 2f
1:  test byte ptr [rdi+8],2
    jz 2f
    cmp qword ptr [rdi+32],0
    jne .Lim_bad
2:  add rdi,64
    dec ecx
    jnz .Lim_inert
    .else
    je .Lim_bad
    .endif
    jmp .Lim_validate_rels
.Lim_rows:
    cmp qword ptr [r13+56],24
    jne .Lim_bad
    mov eax,[r13+32]
    xor edx,edx
    mov ecx,24
    div ecx
    test edx,edx
    jnz .Lim_bad
    ret

# GNU as can leave both COFF and ELF RELA records out of address order.
# The source retains the original table bytes. Only the annotation and
# validation cursor uses the sorted copy. After the overlap checks these
# records fit in their own checked range of the im_used scratch buffer.
# The low offset word is sufficient for sorting. Every nonzero high
# word is rejected in .Lim_fixup before the offset is used.
.macro im_sort tag,width
.Lim_order_\tag:
    cmp ebx,2
    jb .Lim_sorted_\tag
    mov rsi,r13
    mov ecx,ebx
    dec ecx
1:  mov eax,[rsi]
    cmp eax,[rsi+\width]
    ja .Lim_copy_rels_\tag
    add rsi,\width
    dec ecx
    jnz 1b
.Lim_sorted_\tag:
    ret
.Lim_copy_rels_\tag:
    mov rsi,r13
    sub r13,[rip+im_in]
    lea rax,[rip+im_used]
    add r13,rax
    mov [r15+IS_REL],r13
    mov rdi,r13
    imul ecx,ebx,\width
    rep movsb
    # Heap sort by VirtualAddress. Equal or overlapping fields are
    # rejected in the common validation pass just like ordered input.
    mov r9d,ebx                     # exclusive end
    mov r8d,ebx
    shr r8d,1                       # first leaf
.Lim_heapify_\tag:
    dec r8d
    mov ecx,r8d
    call .Lim_sift_\tag
    test r8d,r8d
    jnz .Lim_heapify_\tag
.Lim_pop_\tag:
    dec r9d
    imul eax,r9d,\width
    lea rsi,[r13+rax]
    mov rdi,r13
    call .Lim_swap_rel_\tag
    xor ecx,ecx
    call .Lim_sift_\tag
    cmp r9d,1
    ja .Lim_pop_\tag
    ret
.Lim_sift_\tag:
    lea edx,[rcx+rcx+1]
    cmp edx,r9d
    jae .Lim_sorted_\tag
    imul eax,edx,\width
    lea rsi,[r13+rax]
    lea eax,[rdx+1]
    cmp eax,r9d
    jae 1f
    mov eax,[rsi+\width]
    cmp eax,[rsi]
    jbe 1f
    inc edx
    add rsi,\width
1:  imul eax,ecx,\width
    lea rdi,[r13+rax]
    mov eax,[rdi]
    cmp eax,[rsi]
    jae .Lim_sorted_\tag
    call .Lim_swap_rel_\tag
    mov ecx,edx
    jmp .Lim_sift_\tag
.Lim_swap_rel_\tag:
    mov rax,[rdi]
    mov r10,[rsi]
    mov [rdi],r10
    mov [rsi],rax
    .if \width == 24
    mov rax,[rdi+8]
    mov r10,[rsi+8]
    mov [rdi+8],r10
    mov [rsi+8],rax
    mov rax,[rdi+16]
    mov r10,[rsi+16]
    mov [rdi+16],r10
    mov [rsi+16],rax
    .else
    mov ax,[rdi+8]
    mov r10w,[rsi+8]
    mov [rdi+8],r10w
    mov [rsi+8],ax
    .endif
    ret
.endm
im_sort coff,10
.ifdef SCALAR_ELF
im_sort elf,24
.endif

# Validate every relocation that points into an executable span.
.Lim_validate_rels:
    lea r15,[rip+im_sections]
    mov r14d,[rip+im_count]
1:  test r14d,r14d
    jz 4f
    mov r13,[r15+IS_REL]
    mov ebx,[r15+IS_NREL]
    cmp dword ptr [rip+im_type],IM_COFF
    .ifdef SCALAR_ELF
    je 6f
    call .Lim_order_elf
    jmp 5f
6:
    .else
    jne 5f
    .endif
    call .Lim_order_coff
5:  xor ebp,ebp
2:  test ebx,ebx
    jz 3f
    call .Lim_fixup
    cmp eax,ebp
    jb .Lim_bad
    add eax,4                       # only 32-bit fields in these code sections
    jc .Lim_bad
    cmp eax,[r15+IS_SIZE]
    ja .Lim_bad
    mov ebp,eax
    mov eax,edx
    call .Lim_symbol
    add r13,10
    cmp dword ptr [rip+im_type],IM_COFF
    je 5f
    add r13,14
5:  dec ebx
    jmp 2b
3:  add r15,IS_BYTES
    dec r14d
    jmp 1b
4:  ret

# R13 relocation. Output EAX offset, EDX symbol index, ECX type.
.Lim_fixup:
    mov eax,[r13]
    cmp dword ptr [rip+im_type],IM_ELF
    je 1f
    mov edx,[r13+4]
    movzx ecx,word ptr [r13+8]
    cmp ecx,4
    je 2f
    cmp ecx,11
    je 2f
    jmp .Lim_bad
1:  cmp dword ptr [r13+4],0
    jne .Lim_bad
    mov edx,[r13+12]
    mov ecx,[r13+8]
    cmp ecx,2
    je 2f
    cmp ecx,4
    je 2f
    .ifdef SCALAR_ELF
    cmp ecx,11                      # R_X86_64_32S
    je 2f
    cmp ecx,23                      # R_X86_64_TPOFF32
    je 2f
    .endif
    .ifdef ELAN_TEXT
    cmp ecx,9                       # R_X86_64_GOTPCREL
    je 2f
    cmp ecx,22                      # R_X86_64_GOTTPOFF
    je 2f
    cmp ecx,41                      # R_X86_64_GOTPCRELX
    je 2f
    .endif
    cmp ecx,42
    je 2f
    cmp ecx,19
    jb .Lim_bad
    cmp ecx,21
    ja .Lim_bad
2:  ret

# EAX symbol index. Return printable name in RSI, length ECX. Resolve
# unnamed ELF section symbols through sh_name.
.Lim_symbol:
    cmp eax,[rip+im_nsym]
    jae .Lim_bad
    cmp dword ptr [rip+im_type],IM_ELF
    je 1f
    imul esi,eax,18
    add rsi,[rip+im_sym]
    cmp dword ptr [rsi],0
    jne .Lim_inline
    mov eax,[rsi+4]
    cmp eax,4
    jb .Lim_bad
    jmp .Lim_string
1:  imul esi,eax,24
    add rsi,[rip+im_sym]
    mov eax,[rsi]
    test eax,eax
    .ifdef SCALAR_ELF
    jz 2f
    xor r8d,r8d
    mov rsi,[rip+im_names]
    add rsi,rax
    mov rdx,[rip+im_namend]
    cmp rsi,rdx
    jae .Lim_bad
    jmp .Lim_name
2:
    .else
    jnz .Lim_string
    .endif
    movzx eax,word ptr [rsi+6]
    cmp eax,[rip+im_nsec]
    jae .Lim_bad
    shl eax,6
    add rax,[rip+im_table]
    mov eax,[rax]
    jmp .Lim_string
