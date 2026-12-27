# SPDX-License-Identifier: Apache-2.0
# Fixed-layout AMD64 COFF linker for the nine Lean images and Elan.
# Only reachable from the reviewed driver. No user-supplied file names or
# layouts. The input hashes include every layout byte and every archive byte.
# Parser and relocation helpers use private register conventions.
.ifdef ELAN_COFF
.equ LK_FILES,       177
.equ LK_MEMBERS,    1024
.equ LK_SYMS,      65536
.equ LK_RECORDS,   32768
.equ LK_MASK,      32767
.equ LK_PEH,         128
.equ LK_SECT,        392
.equ LK_SECTIONS,     14
.equ LK_PDATA_INDEX,   3
.equ LK_MAGIC,0x303954554f59414c           # LAYOUT90
.else
.equ LK_FILES,        48
.equ LK_MEMBERS,   32768
.equ LK_SYMS,     524288
.equ LK_RECORDS,  524288
.equ LK_MASK,    1048575
.equ LK_PEH,         120
.equ LK_SECT,        384
.equ LK_SECTIONS,      9
.equ LK_PDATA_INDEX,   4
.equ LK_MAGIC,0x373854554f59414c           # LAYOUT87
.endif
.equ LK_BASE, 0x140000000
.equ LK_IMAGE_SIZE,   12
.equ LK_STR_SIZE,     20
.equ LK_NUM_OBJS,     24
.equ LK_SYMBOLS,      28
.equ LK_NUM_META,     32
.equ LK_METADATA,     36
.equ LK_NUM_JUMP,     40
.equ LK_JUMPS,        44
.equ LK_TLS_FLAGS,    48
.equ LK_NUM_BASE,     52
.equ LK_PDATA,        56
.section .rdata,"dr"
lk_start:   .asciz "Invalid COFF layout or input size.\r\n"
lk_memory:  .asciz "Out of memory for the new image.\r\n"
lk_members: .asciz "Unsupported archive member or section table.\r\n"
lk_symbols: .asciz "Unexpected symbol or string table.\r\n"
lk_names:   .asciz "Cannot resolve a required symbol.\r\n"
lk_fixups:  .asciz "Unexpected COFF relocation.\r\n"
lk_tables:  .asciz "Could not generate PE tables.\r\n"
lk_check:   .asciz "Image mismatch in memory. No executable written.\r\n"
lk_write:   .asciz "Cannot write the verified executable.\r\n"
lk_base:    .asciz "__ImageBase"

.bss
.balign 16
link_keep:     .skip 1
.balign 8
lk_program:    .skip 8
lk_error:      .skip 8
lk_plan:       .skip 8
lk_image:      .skip 8
lk_coff:       .skip 8
lk_strings:    .skip 8
lk_file:       .skip 16*LK_FILES
lk_obj:        .skip 32*LK_MEMBERS
lk_hash:       .skip 8*(LK_MASK+1)
lk_cache:      .skip 8*LK_SYMS
lk_bases:      .skip 12*LK_RECORDS
lk_work:       .skip 12*LK_RECORDS
lk_buckets:    .skip 256*4
lk_base_count: .skip 4
.balign 8
lk_length:     .skip 4

.macro phase name
    lea rax,[rip+\name]
    mov [rip+lk_error],rax
.endm
.text

# Keep the very same read-only views whose digests were checked. Open handles
# forbid writable sharing until ExitProcess, including between two links.
.Lmap_all:
    sub rsp,40
    phase lk_start
    mov byte ptr [rip+link_keep],1
    lea r12,[rip+link_inputs]
    lea rbp,[rip+lk_file]
.ifdef LEAN_SOURCES
    # The first 32 are verified read-only assembly results, already held.
    add r12,32*40
    add rbp,32*16
.endif
1:  call .Lverify_file
    test r15,r15
    jz .Llink_error
    mov [rbp],r15
    mov rax,[rip+size]
    mov [rbp+8],rax
    add rbp,16
    add r12,40
    lea rax,[rip+lk_file+16*LK_FILES]
    cmp rbp,rax
    jb 1b
    cmp qword ptr [r12],0
    jne .Llink_error
    mov byte ptr [rip+link_keep],0
    add rsp,40
    ret

# R12 points at the output name, digest and corresponding layout descriptor.
# The driver uses RBX and R12 across calls. All other registers are scratch.
.Lcoff_link:
    push rbx
    push r12
    sub rsp,72
    mov [rip+lk_program],r12
    phase lk_start
    mov r12,[r12+40]
    mov byte ptr [rip+link_keep],1
    call .Lverify_file
    mov byte ptr [rip+link_keep],0
    mov [rip+lk_plan],r15
    cmp qword ptr [rip+size],1088
    jb .Llink_error
    mov rax,LK_MAGIC
    cmp [r15],rax
    jne .Llink_error
    mov eax,[rip+size]
    cmp [r15+8],eax
    jne .Llink_error
    cmp dword ptr [r15+16],1024
    jne .Llink_error
    cmp dword ptr [r15+LK_NUM_OBJS],LK_MEMBERS
    ja .Llink_error
    mov edx,[r15+LK_IMAGE_SIZE]
    cmp edx,1024
    jb .Llink_error
    cmp edx,0x40000000
    ja .Llink_error
    phase lk_memory
    xor ecx,ecx
    mov r8d,0x3000
    mov r9d,4
    call VirtualAlloc
    test rax,rax
    jz .Llink_error
    mov [rip+lk_image],rax
    mov rdi,rax
    lea rsi,[r15+64]
    mov ecx,128
    rep movsq
    phase lk_start
    mov rdx,[rip+lk_image]
    cmp dword ptr [rdx+60],LK_PEH
    jne .Llink_error
    cmp dword ptr [rdx+LK_PEH],0x4550
    jne .Llink_error
    cmp dword ptr [rdx+LK_PEH+4],(LK_SECTIONS<<16)+0x8664
    jne .Llink_error
    mov rax,LK_BASE
    cmp [rdx+LK_PEH+48],rax
    jne .Llink_error
    mov eax,[rdx+LK_PEH+12]
    add rax,rdx
    mov [rip+lk_coff],rax
    mov ecx,[rdx+LK_PEH+16]
    imul rcx,rcx,18
    add rax,rcx
    mov [rip+lk_strings],rax
    mov ecx,[r15+LK_STR_SIZE]
    mov [rax],ecx
    add rax,rcx
    sub rax,rdx
    mov ecx,[r15+LK_IMAGE_SIZE]
    cmp rax,rcx
    ja .Llink_error
.ifndef ELAN_COFF
    mov edi,[rdx+LK_SECT+20]
    add rdi,rdx
    mov ecx,[rdx+LK_SECT+16]
    mov al,0xcc
    rep stosb
.endif
    xor eax,eax
    mov [rip+lk_base_count],eax
    lea rdi,[rip+lk_hash]
    mov ecx,LK_MASK+1
    rep stosq
    phase lk_members
    call .Lobjects
    phase lk_symbols
    call .Lsymbols
    phase lk_fixups
    call .Lcontributions
    phase lk_tables
    call .Lmetadata
    call .Ltables
    phase lk_check
    mov rbx,[rip+lk_plan]
    mov rdi,[rip+lk_image]
    mov esi,[rbx+LK_IMAGE_SIZE]
    lea rdx,[rip+hash]
    call mathlib_sha256
    mov r12,[rip+lk_program]
    lea rsi,[rip+hash]
    lea rdi,[r12+8]
    mov ecx,4
    repe cmpsq
    jne .Llink_error

    phase lk_write
    mov rsi,[r12]
    lea rdi,[rip+path]
    call .Lwide
    lea rcx,[rip+path]
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1               # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Llink_error
    mov r13,rax
    mov rcx,rax
    mov rdx,[rip+lk_image]
    mov r8d,[rbx+LK_IMAGE_SIZE]
    lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Llink_error
    mov eax,[rip+written]
    cmp eax,[rbx+LK_IMAGE_SIZE]
    jne .Llink_error
    mov rcx,r13
    call CloseHandle
    test eax,eax
    jz .Llink_error
    mov rcx,[rip+lk_image]
    xor edx,edx
    mov r8d,0x8000
    call VirtualFree
    test eax,eax
    jz .Llink_error
    add rsp,72
    pop r12
    pop rbx
    ret

.Llink_error:
    and rsp,-16
    sub rsp,48
    mov rsi,[rip+lk_error]
    jmp .Lerror

# Convert the selected archive members into a private array of pointers:
# COFF header, per-section RVAs, symbol table, string table.
.Lobjects:
    mov r15,[rip+lk_plan]
    lea rsi,[r15+1088]
    lea rdi,[rip+lk_obj]
    mov ebp,[r15+LK_NUM_OBJS]
    test ebp,ebp
    jz .Llink_error
1:  mov eax,[rsi]
    cmp eax,LK_FILES
    jae .Llink_error
    shl eax,4
    lea rcx,[rip+lk_file]
    add rcx,rax
    mov eax,[rsi+4]
    lea rdx,[rax+20]
    cmp rdx,[rcx+8]
    ja .Llink_error
    add rax,[rcx]
    cmp word ptr [rax],0x8664
    jne .Llink_error
    cmp word ptr [rax+16],0
    jne .Llink_error
    movzx ecx,word ptr [rax+2]
    cmp ecx,[rsi+8]
    jne .Llink_error
    mov [rdi],rax
    add rsi,12
    mov [rdi+8],rsi
    lea rsi,[rsi+rcx*4]
    mov edx,[rax+8]
    add rdx,rax
    mov [rdi+16],rdx
    mov ecx,[rax+12]
    cmp ecx,LK_SYMS
    ja .Llink_error
    imul rcx,rcx,18
    add rcx,rdx
    mov [rdi+24],rcx
    add rdi,32
    dec ebp
    jnz 1b
    sub rsi,r15
    mov eax,[r15+LK_SYMBOLS]
    cmp rsi,rax
    jne .Llink_error
    ret

# EAX = RVA; returns ECX = one-based PE section, R8D = section RVA,
# R9 = PE section header, RDX = raw pointer (not dereferenced for BSS).
.Llocate:
    mov rdx,[rip+lk_image]
    lea r9,[rdx+LK_SECT]
    mov ecx,1
1:  mov r8d,[r9+12]
    mov r10d,eax
    sub r10d,r8d
    cmp r10d,[r9+8]
    jb 2f
    add r9,40
    inc ecx
    cmp ecx,LK_SECTIONS
    jbe 1b
    jmp .Llink_error
2:  mov r11d,[r9+20]
    add rdx,r11
    add rdx,r10
    ret

# Recreate the COFF symbol entries in recorded order. The layout assigns
# string offsets (including suffix sharing), not the name bytes of input
# symbols. Names, values, types and storage classes come from the COFF input.
.Lsymbols:
    mov rdx,[rip+lk_image]
    mov ebp,[rdx+LK_PEH+16]
    mov r13,[rip+lk_coff]
    mov r12,[rip+lk_plan]
    mov eax,[r12+LK_SYMBOLS]
    add r12,rax
.Lsym_next:
    mov eax,[r12]
    cmp eax,-1
    je .Lsynthetic
    mov rdx,[rip+lk_plan]
    cmp eax,[rdx+LK_NUM_OBJS]
    jae .Llink_error
    shl eax,5
    lea rbx,[rip+lk_obj]
    add rbx,rax
    mov eax,[r12+4]
    mov rdx,[rbx]
    cmp eax,[rdx+12]
    jae .Llink_error
    imul rax,rax,18
    add rax,[rbx+16]
    mov r14,rax
    movzx eax,word ptr [r14+12]
    dec eax
    movzx ecx,word ptr [rdx+2]
    cmp eax,ecx
    jae .Llink_error
    mov rdx,[rbx+8]
    mov eax,[rdx+rax*4]
    call .Llocate
    sub eax,r8d
    add eax,[r14+8]
    mov [r13+8],eax
    mov [r13+12],cx
    mov eax,[r14+14]
    mov [r13+14],eax
    cmp dword ptr [r14],0
    je .Lsym_long
    mov rax,[r14]
    mov [r13],rax
    add r12,12
    jmp .Lindex_symbol
.Lsym_long:
    mov esi,[r14+4]
    add rsi,[rbx+24]
    mov edi,[r12+8]
    mov [r13+4],edi
    add rdi,[rip+lk_strings]
    add r12,12
1:  lodsb
    stosb
    test al,al
    jnz 1b
    jmp .Lindex_symbol
.Lsynthetic:
    # Import thunks, common symbols, linker-defined constants and aliases.
    mov rax,[r12+12]
    mov [r13+8],rax
    mov ax,[r12+20]
    mov [r13+16],ax
    lea rsi,[r12+22]
    mov ecx,[r12+4]
    lea rdi,[r13]
    mov eax,[r12+8]
    lea r12,[rsi+rcx+1]
    test eax,eax
    jnz 1f
    cmp ecx,8
    ja .Llink_error
    jmp 2f
1:  mov [r13+4],eax
    mov rdi,[rip+lk_strings]
    add rdi,rax
    inc ecx
2:  rep movsb
.Lindex_symbol:
    cmp byte ptr [r13+16],2
    jne 2f
    mov rdi,r13
    mov rcx,[rip+lk_strings]
    call .Lhash_name
    lea rdx,[rip+lk_hash]
1:  and eax,LK_MASK
    cmp qword ptr [rdx+rax*8],0
    je 3f
    inc eax
    jmp 1b
3:  mov [rdx+rax*8],r13
2:
.ifdef ELAN_COFF
    call .Lgnu_aux
.endif
    add r13,18
    dec ebp
    jnz .Lsym_next
    mov rdx,[rip+lk_plan]
    sub r12,rdx
    mov eax,[rdx+LK_METADATA]
    cmp r12,rax
    jne .Llink_error
    ret

# Hash the entire name. A hash collision is resolved by comparing bytes.
# Input RDI = COFF symbol, RCX = string table. Returns RSI, ECX, EAX.
.Lhash_name:
    mov rsi,rdi
    mov eax,2166136261
    mov edx,8
    cmp dword ptr [rdi],0
    jne 1f
    mov esi,[rdi+4]
    add rsi,rcx
    mov edx,-1
1:  xor ecx,ecx
2:  movzx r8d,byte ptr [rsi+rcx]
    test r8d,r8d
    jz 3f
    xor eax,r8d
    imul eax,eax,16777619
    inc ecx
    cmp ecx,edx
    jb 2b
3:  ret

# Resolve one nonlocal symbol against the table just created.
# RDI points to a symbol in the source object; RBP = directory entry.
# Returns EAX value and EDX tag (1 RVA, 2 absolute). Clobbers RSI, RDI.
.Lexternal:
    mov rcx,[rbp+24]
    call .Lhash_name
    mov r8d,eax
    mov r9,rsi
    mov r10d,ecx
    lea r11,[rip+lk_hash]
.Lprobe:
    and r8d,LK_MASK
    mov rdx,[r11+r8*8]
    test rdx,rdx
    jz .Lmissing
    mov rdi,rdx
    cmp dword ptr [rdx],0
    je 1f
    cmp r10d,8
    ja .Lprobe_next
    je 2f
    cmp byte ptr [rdi+r10],0
    jne .Lprobe_next
    jmp 2f
1:  mov edi,[rdx+4]
    add rdi,[rip+lk_strings]
    cmp r10d,8
    jbe .Lprobe_next
    # A longer candidate may end before the requested name. Compare in
    # order and inspect the terminator only once all preceding bytes agree.
2:  mov rsi,r9
    mov ecx,r10d
    repe cmpsb
    jne .Lprobe_next
    cmp r10d,8
    jbe .Lbound
    cmp byte ptr [rdi],0
    je .Lbound
.Lprobe_next:
    inc r8d
    jmp .Lprobe
.Lbound:
    mov eax,[rdx+8]
    movsx ecx,word ptr [rdx+12]
    cmp ecx,-1
    je .Labsolute
    dec ecx
    cmp ecx,LK_SECTIONS
    jae .Llink_error
    imul ecx,ecx,40
    add rcx,[rip+lk_image]
    add eax,[rcx+LK_SECT+12]
    mov edx,1
    ret
.Labsolute:
    mov edx,2
    ret
.Lmissing:
    cmp r10d,11
    jne .Lname_error
    lea rdi,[rip+lk_base]
    mov rsi,r9
    mov ecx,11
    repe cmpsb
    jne .Lname_error
    xor eax,eax
    mov edx,1
    ret
.Lname_error:
    phase lk_names
    jmp .Llink_error

# Walk real COFF section headers. A zero layout RVA discards that section.
# No relocation values are present in the layout.
.Lcontributions:
    lea rbp,[rip+lk_obj]
    mov rdx,[rip+lk_plan]
    mov r12d,[rdx+LK_NUM_OBJS]
    shl r12d,5
    add r12,rbp
.Lmember:
    mov r13,[rbp]
    mov r14,[rbp+8]
    movzx r15d,word ptr [r13+2]
    lea rdi,[rip+lk_cache]
    mov ecx,[r13+12]
    xor eax,eax
    rep stosq
    add r13,20
.Linput_section:
    mov eax,[r14]
    test eax,eax
    jz .Lskip
    test dword ptr [r13+36],128            # uninitialized data
    jnz .Lskip
    cmp dword ptr [r13+20],0
    je .Lskip
    call .Llocate
    mov ecx,[r13+16]
    add r10d,ecx
    jc .Llink_error
    cmp r10d,[r9+16]
    ja .Llink_error
    mov esi,[r13+20]
    add rsi,[rbp]
    mov rdi,rdx
    rep movsb
    cmp word ptr [r13+32],0
    je .Lskip
    call .Lrelocate
.Lskip:
    add r13,40
    add r14,4
    dec r15d
    jnz .Linput_section
    add rbp,32
    cmp rbp,r12
    jb .Lmember
    ret

# RBP member, RDX destination, R13 section header, R14 layout slot.
# Cache the resolved (value, address kind) pair by input symbol ordinal.
.Lrelocate:
    push r12
    push r13
    push r14
    push r15
    mov r15d,[r14]
    mov ebx,[r13+24]
    add rbx,[rbp]
    mov eax,[r13+16]
    mov [rip+lk_length],eax
    movzx r12d,word ptr [r13+32]
    test dword ptr [r13+36],0x1000000
    jz 1f
    cmp r12d,65535
    jne .Llink_error
    mov r12d,[rbx]
    dec r12d
    add rbx,10
1:  mov r13,rdx
    imul r12,r12,10
    add r12,rbx
.Lreloc_next:
    mov eax,[rbx+4]
    mov rcx,[rbp]
    cmp eax,[rcx+12]
    jae .Llink_error
    lea r14,[rip+lk_cache]
    lea r14,[r14+rax*8]
    mov edx,[r14+4]
    test edx,edx
    jnz .Lcached
    imul rdi,rax,18
    add rdi,[rbp+16]
    cmp byte ptr [rdi+16],2
    je .Lex_ref
    cmp byte ptr [rdi+16],105              # named weak external
    je .Lex_ref
    movsx edx,word ptr [rdi+12]
    mov eax,[rdi+8]
    cmp edx,-1
    je .Labs_ref
    dec edx
    movzx ecx,word ptr [rcx+2]
    cmp edx,ecx
    jae .Llink_error
    mov rcx,[rbp+8]
    mov ecx,[rcx+rdx*4]
    test ecx,ecx
    jz .Llink_error
    add eax,ecx
    mov edx,1
    jmp .Lremember
.Labs_ref:
    mov edx,2
    jmp .Lremember
.Lex_ref:
    call .Lexternal
.Lremember:
    mov [r14],eax
    mov [r14+4],edx
.Lcached:
    mov eax,[r14]
    mov edi,[rbx]
    movzx esi,word ptr [rbx+8]
    mov ecx,[rip+lk_length]
    cmp ecx,4
    jb .Llink_error
    sub ecx,4
    cmp edi,ecx
    ja .Llink_error
    cmp esi,4
    je .Lrel32
    cmp esi,3
    je .Ladd32
    cmp esi,1
    je .Laddr64
    cmp esi,11
    je .Lsecrel
    cmp esi,2
    jne .Llink_error
    # ADDR32 is only representable here for an absolute constant.
    cmp edx,2
    jne .Llink_error
    jmp .Ladd32
.Lrel32:
    sub eax,r15d
    sub eax,edi
    sub eax,4
.Ladd32:
    add [r13+rdi],eax
.Ladvance:
    add rbx,10
    cmp rbx,r12
    jb .Lreloc_next
    pop r15
    pop r14
    pop r13
    pop r12
    ret
.Lsecrel:
    call .Llocate
    sub eax,r8d
    jmp .Ladd32
.Laddr64:
    sub ecx,edi
    cmp ecx,4
    jb .Llink_error
    cmp edx,1
    jne 1f
    mov rcx,LK_BASE
    add rax,rcx
.ifdef ELAN_COFF
    # DWARF holds absolute addresses too. These debug sections do not
    # receive loader adjustments and are outside the PE base table.
    mov rcx,[rip+lk_image]
    cmp r15d,[rcx+LK_SECT+40*9+12]
    jae 1f
.endif
    mov ecx,[rip+lk_base_count]
    cmp ecx,LK_RECORDS
    jae .Llink_error
    inc dword ptr [rip+lk_base_count]
    imul ecx,ecx,12
    lea rdx,[rip+lk_bases]
    lea esi,[rdi+r15]
    mov [rdx+rcx],esi
1:  add [r13+rdi],rax
    jmp .Ladvance

.ifdef ELAN_COFF
.include "gnu-coff.inc"
.else
# Synthetic non-code metadata is constrained at layout generation to .rdata
# (imports, exports and CRT sentinels) and .buildid (CodeView identity).
# The import thunks in .text are encoded from the IAT targets here.
.Lmetadata:
    mov r15,[rip+lk_plan]
    mov r12d,[r15+LK_NUM_META]
    mov esi,[r15+LK_METADATA]
    add rsi,r15
1:  test r12d,r12d
    jz 2f
    mov eax,[rsi]
    call .Llocate
    sub ecx,2
    cmp ecx,1
    ja .Llink_error
    mov rdi,rdx
    mov ecx,[rsi+4]
    add r10d,ecx
    jc .Llink_error
    cmp r10d,[r9+16]
    ja .Llink_error
    add rsi,8
    rep movsb
    dec r12d
    jmp 1b
2:  mov eax,[r15+LK_JUMPS]
    add rax,r15
    cmp rsi,rax
    jne .Llink_error
    mov r12d,[r15+LK_NUM_JUMP]
3:  test r12d,r12d
    jz 4f
    mov eax,[rsi]
    call .Llocate
    cmp ecx,1
    jne .Llink_error
    mov ecx,[rsi+4]
    sub ecx,eax
    sub ecx,6
    mov word ptr [rdx],0x25ff
    mov [rdx+2],ecx
    add rsi,8
    dec r12d
    jmp 3b
4:  sub rsi,r15
    mov eax,[r15+8]
    cmp rsi,rax
    jne .Llink_error
    mov rax,[rip+lk_image]
    mov eax,[rax+LK_PEH+136+9*8]
    call .Llocate
    mov eax,[r15+LK_TLS_FLAGS]
    mov [rdx+36],eax
    ret
.endif

.Ltables:
    mov rdx,[rip+lk_plan]
    mov rdi,[rip+lk_image]
    mov eax,[rdi+LK_SECT+40*LK_PDATA_INDEX+8]
    cmp eax,[rdx+LK_PDATA]
    jne .Llink_error
    mov r14d,[rdi+LK_SECT+40*LK_PDATA_INDEX+20]
    add r14,rdi
    xor edx,edx
    mov ecx,12
    div ecx
    test edx,edx
    jnz .Llink_error
    mov r12d,eax
    call .Lradix
    mov rdx,[rip+lk_plan]
    mov r12d,[rip+lk_base_count]
    cmp r12d,[rdx+LK_NUM_BASE]
    jne .Llink_error
    lea r14,[rip+lk_bases]
    call .Lradix
    mov rdx,[rip+lk_image]
    mov edi,[rdx+LK_SECT+40*8+20]
    add rdi,rdx
    mov r15d,[rdx+LK_SECT+40*8+8]
    add r15,rdi
    mov rsi,r14

    # One IMAGE_BASE_RELOCATION per occupied 4 KiB page. The adjustment
    # slots are DIR64 entries, followed by an ABSOLUTE pad if needed.
.Lpage:
    mov r8d,[rsi]
    and r8d,-4096
    mov rbx,rdi
    mov [rdi],r8d
    add rdi,8
.Lentry:
    mov eax,[rsi]
    sub eax,r8d
    cmp eax,4096
    jae .Lfinish_page
    or eax,0xa000
    stosw
    add rsi,12
    dec r12d
    jnz .Lentry
.Lfinish_page:
    test edi,2
    jz 1f
    xor eax,eax
    stosw
1:  mov rax,rdi
    sub rax,rbx
    mov [rbx+4],eax
    cmp rdi,r15
    ja .Llink_error
    test r12d,r12d
    jnz .Lpage
    cmp rdi,r15
    jne .Llink_error
    ret

# Stable four-pass LSD sort by the first DWORD of each 12-byte tuple.
# Used for both RUNTIME_FUNCTION rows and the sites for base relocation.
# R14 = base, R12D = count. Four swaps restore the original buffer.
.Lradix:
    test r12d,r12d
    jz .Llink_error
    cmp r12d,LK_RECORDS
    ja .Llink_error
    lea r15,[rip+lk_work]
    lea rbx,[rip+lk_buckets]
    xor ebp,ebp
.Ldigit:
    mov rdi,rbx
    mov ecx,128
    xor eax,eax
    rep stosq
    mov ecx,r12d
    mov rsi,r14
1:  movzx eax,byte ptr [rsi+rbp]
    inc dword ptr [rbx+rax*4]
    add rsi,12
    dec ecx
    jnz 1b
    xor ecx,ecx
    xor edx,edx
2:  imul eax,[rbx+rcx*4],12
    mov [rbx+rcx*4],edx
    add edx,eax
    inc ecx
    cmp ecx,256
    jb 2b
    mov ecx,r12d
    mov rsi,r14
3:  movzx eax,byte ptr [rsi+rbp]
    mov edx,[rbx+rax*4]
    add dword ptr [rbx+rax*4],12
    mov r8,[rsi]
    mov r9d,[rsi+8]
    mov [r15+rdx],r8
    mov [r15+rdx+8],r9d
    add rsi,12
    dec ecx
    jnz 3b
    xchg r14,r15
    inc ebp
    cmp ebp,4
    jb .Ldigit
    ret
