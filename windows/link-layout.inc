# SPDX-License-Identifier: Apache-2.0
# Build a stripped Windows x64 PE32+ program. Section bodies come only from
# the validated COFF inputs. The import descriptors and branch stubs are
# generated here, using the reference GNU import-library order.
.bss
.balign 8
next_rva:      .skip 4
section_size:  .skip 4
pe_rdata
.balign 8
pe_defaults:
    .short 0x5a4d,144,3,0,4,0,65535,0,184,0,0,0,64,0
    .zero 32
    .long 128
    # Conventional DOS compatibility message and exit.
    .byte 0x0e,0x1f,0xba,14,0,0xb4,9,0xcd,33,0xb8,1,76,0xcd,33
    .ascii "This program cannot be run in DOS mode.\r\r\n$"
    .zero 128-(.-pe_defaults)
    .long 0x4550
    .short 0x8664,0
    .long 0,0,0
    .short 240,0x22e
    .short 0x20b
    .byte 2,47
    .long 0,0,0,0,4096
    .quad IMAGE_BASE
    .long 4096,512
    .short 6,1,0,0,6,1
    .long 0,0,1024,0
    .short 3,0x140
    .quad 33554432,4194304,1048576,4096
    .long 0,16
    .zero 16*8
.if (.-pe_defaults)!=392
.error "unexpected PE header length"
.endif
# Name, characteristics, first and last input ranks.
output_kinds:
    .ascii ".text\0\0\0"
    .long 0x60000020
    .short 0,0
    .ascii ".data\0\0\0"
    .long 0xc0000040
    .short 1,1
    .ascii ".rdata\0\0"
    .long 0x40000040
    .short 2,10
    .ascii ".pdata\0\0"
    .long 0x40000040
    .short 11,11
    .ascii ".xdata\0\0"
    .long 0x40000040
    .short 12,12
    .ascii ".bss\0\0\0\0"
    .long 0xc0000080
    .short 13,13
    .ascii ".idata\0\0"
    .long 0x40000040
    .short 0,0
    .ascii ".reloc\0\0"
    .long 0x42000040
    .short 0,0
.ifdef GUI_LINK
    .ascii ".rsrc\0\0\0"
    .long 0x40000040
    .short 14,14
# Thunks follow the command-line import library order. The descriptors
# follow lexical DLL order while retaining the original three IDs.
stub_order: .byte 2,6,5,3,4,1
dll_order:  .byte 1,4,5,2,3,6
.set DLL_TOTAL,6
.else
stub_order: .byte 2,3,1
.endif
dll_keys:
    .ascii "bcrypt.dll\0\0"
    .zero 4
    .ascii "KERNEL32.dll\0\0\0\0"
    .ascii "SHELL32.dll\0"
    .zero 4
    .ifdef GUI_LINK
    .asciz "comdlg32.dll"
    .zero 3
    .asciz "GDI32.dll"
    .zero 6
    .asciz "USER32.dll"
    .zero 5
    .endif
.text
.Llayout:
    lea rsi,[rip+pe_defaults]
    lea rdi,[rip+output]
    mov ecx,392
    rep movsb
    .ifdef GUI_LINK
    cmp dword ptr [rip+gui_profile],0
    je .Lconsole_profile
    mov word ptr [rip+output+152+68],2
.Lconsole_profile:
    .endif
    cmp dword ptr [rip+win62],0
    je .Llayout_start
    # Match GNU ld for the modern rebuild tools, including default stack
    # and HIGH_ENTROPY_VA. All regular programs retain the 6.1 profile.
    mov word ptr [rip+output+152+42],2
    mov word ptr [rip+output+152+50],2
    mov word ptr [rip+output+152+70],0x160
    mov dword ptr [rip+output+152+72],2097152
    mov dword ptr [rip+output+152+80],4096
.Llayout_start:
    mov dword ptr [rip+file_bytes],1024
    mov dword ptr [rip+next_rva],4096
    xor r12d,r12d
.Lkind:
    lea rbx,[rip+output_kinds]
    mov eax,r12d
    shl eax,4
    add rbx,rax
    movzx r13d,word ptr [rbx+12]
.Lrank:
    lea r14,[rip+sections]
    mov r15d,[rip+num_sections]
.Lplace:
    cmp [r14+S_RANK],r13d
    jne .Lplaced
    mov eax,[rip+section_size]
    mov edx,[r14+S_ALIGN]
    lea eax,[rax+rdx-1]
    neg edx
    and eax,edx
    mov ecx,[rip+next_rva]
    add ecx,eax
    mov [r14+S_RVA],ecx
    mov ecx,[r14+S_SIZE]
    lea edx,[rax+rcx]
    cmp edx,MAX_IMAGE
    ja .Llimit
    mov [rip+section_size],edx
    cmp r12d,5
    je .Lplaced
    mov esi,[rip+file_bytes]
    add eax,esi
    add edx,esi
    cmp edx,MAX_OUTPUT
    ja .Llimit
    mov [r14+S_OFF],eax
    lea rdi,[rip+output]
    add rdi,rax
    mov rsi,[r14+S_DATA]
    rep movsb
.Lplaced:
    add r14,128
    dec r15d
    jnz .Lplace
    inc r13d
    cmp r13w,[rbx+14]
    jbe .Lrank
    test r12d,r12d
    jnz 1f
    call .Lthunks
1:  cmp r12d,2
    jne 2f
    # Empty constructor and destructor lists.
    # When the input has no .rdata, GNU counts only file-backed
    # input sections in SizeOfInitializedData. The two synthesized
    # lists still occupy a complete file-aligned .rdata section.
    cmp dword ptr [rip+section_size],0
    jne 3f
    sub dword ptr [rip+output+160],512
3:  mov eax,[rip+file_bytes]
    add eax,[rip+section_size]
    cmp eax,MAX_OUTPUT-32
    ja .Llimit
    lea rdx,[rip+output]
    mov qword ptr [rdx+rax],-1
    mov qword ptr [rdx+rax+16],-1
    add dword ptr [rip+section_size],32
2:  call .Lcommit
    .ifdef GUI_LINK
    cmp r12d,8
    je .Lall_placed
    .endif
    inc r12d
    cmp r12d,6
    jb .Lkind
    call .Limports
    .ifdef GUI_LINK
    cmp dword ptr [rip+gui_profile],0
    je .Lall_placed
    mov r12d,8
    jmp .Lkind
.Lall_placed:
    .endif

    # Every input section now has an RVA. Resolve the primary symbols
    # before processing any relocations, including forward references.
    lea r14,[rip+symbols]
    mov ecx,[rip+num_symbols]
1:  mov rdx,[r14+Y_SEC]
    test rdx,rdx
    jz 2f
    mov eax,[rdx+S_RVA]
    add eax,[r14+Y_VALUE]
    mov [r14+Y_RVA],eax
2:  add r14,SYM_BYTES
    dec ecx
    jnz 1b
    mov rax,[rip+entry_symbol]
    mov eax,[rax+Y_RVA]
    mov [rip+output+168],eax
    ret

# r12d is the output kind. Skip empty sections, round raw lengths to
# 512 bytes and RVAs to 4096. BSS has no bytes on disk.
.Lcommit:
    mov ecx,[rip+section_size]
    test ecx,ecx
    jz .Lcommit_done
    movzx eax,word ptr [rip+output+134]
    .ifdef GUI_LINK
    cmp eax,9
    .else
    cmp eax,8
    .endif
    jae .Llimit
    inc word ptr [rip+output+134]
    imul eax,eax,40
    lea rdi,[rip+output+392]
    add rdi,rax
    lea rsi,[rip+output_kinds]
    mov eax,r12d
    shl eax,4
    add rsi,rax
    mov rax,[rsi]
    mov [rdi],rax
    mov eax,[rsi+8]
    mov [rdi+36],eax
    mov [rdi+8],ecx
    mov edx,[rip+next_rva]
    mov [rdi+12],edx
    lea eax,[rcx+rdx+4095]
    and eax,-4096
    cmp eax,MAX_IMAGE
    ja .Llimit
    mov [rip+next_rva],eax
    mov dword ptr [rip+section_size],0
    .ifdef GUI_LINK
    cmp r12d,8
    jne .Lnormal_directory
    mov [rip+output+280],edx
    mov [rip+output+284],ecx
.Lnormal_directory:
    .endif
    cmp r12d,3
    jne 1f
    mov [rip+output+288],edx
    mov [rip+output+292],ecx
1:  cmp r12d,6
    jne 2f
    mov [rip+output+272],edx
    mov [rip+output+276],ecx
2:  cmp r12d,7
    jne 3f
    mov [rip+output+304],edx
    mov [rip+output+308],ecx
3:  add ecx,511
    and ecx,-512
    cmp r12d,5
    jne 4f
    mov [rip+output+164],ecx
    ret
4:  mov [rdi+16],ecx
    mov eax,[rip+file_bytes]
    mov [rdi+20],eax
    add eax,ecx
    cmp eax,MAX_OUTPUT
    ja .Llimit
    mov [rip+file_bytes],eax
    test r12d,r12d
    jnz 5f
    mov [rip+output+156],ecx
    ret
5:  add [rip+output+160],ecx
.Lcommit_done:
    ret

# Place indirect jumps in reverse hint order inside each library. The
# displacements will be filled from the newly constructed IAT.
.Lthunks:
    mov eax,[rip+file_bytes]
    mov edx,[rip+section_size]
    test edx,15
    jnz .Lsect_bad
    add eax,edx
    .ifdef GUI_LINK
    cmp eax,MAX_OUTPUT-(API_COUNT+DLL_TOTAL)*8
    .else
    cmp eax,MAX_OUTPUT-(API_COUNT+3)*8
    .endif
    ja .Llimit
    lea rdi,[rip+output]
    mov ebx,[rip+file_bytes]
    add rdi,rbx
    xor r8d,r8d
    lea r9,[rip+stub_order]
.Lstub_dll:
    movzx r10d,byte ptr [r9+r8]
    lea rsi,[rip+import_end]
    mov ecx,API_COUNT
.Lstub_api:
    sub rsi,SYM_BYTES
    cmp [rsi+I_DLL],r10d
    jne 1f
    cmp dword ptr [rsi+I_USED],0
    je 1f
    lea eax,[rbx+rdx]
    mov [rsi+I_STUB],eax
    lea eax,[rdx+4096]
    mov [rsi+I_RVA],eax
    mov word ptr [rdi+rdx],0x25ff
    mov word ptr [rdi+rdx+6],0x9090
    add edx,8
1:  dec ecx
    jnz .Lstub_api
    test edx,15
    jz 2f
    mov dword ptr [rdi+rdx],0x00841f0f
    add edx,8
2:  inc r8d
    .ifdef GUI_LINK
    cmp r8d,DLL_TOTAL
    .else
    cmp r8d,3
    .endif
    jb .Lstub_dll
    mov [rip+section_size],edx
    ret

# Emit descriptors, ILT, IAT, hint/name strings, and one descriptor
# reference per imported symbol before each DLL name.
.Limports:
    mov eax,[rip+ndll]
    test eax,eax
    jz .Lno_imports
    mov ecx,[rip+file_bytes]
    cmp ecx,MAX_OUTPUT-8192
    ja .Llimit
    lea r12,[rip+output]
    add r12,rcx
    mov r13d,[rip+next_rva]
    imul ebx,eax,20
    add ebx,27
    and ebx,-8
    add eax,[rip+napi]
    shl eax,3
    mov r11d,eax
    mov [rip+output+364],eax
    add eax,ebx
    lea edx,[rax+r13]
    mov [rip+output+360],edx
    lea ebp,[rax+r11]
    xor r10d,r10d
    .ifdef GUI_LINK
    xor r8d,r8d
    .else
    mov r14d,1
    .endif
.Ldescriptor:
    .ifdef GUI_LINK
    lea rsi,[rip+dll_order]
    movzx r14d,byte ptr [rsi+r8]
    .endif
    lea rsi,[rip+dll_count]
    cmp dword ptr [rsi+r14*4],0
    je .Lnext_dll
    lea eax,[rbx+r13]
    mov [r12+r10],eax
    add eax,r11d
    mov [r12+r10+16],eax
    lea r15,[rip+import_table]
.Limport_name:
    cmp [r15+I_DLL],r14d
    jne .Lskip_api
    cmp dword ptr [r15+I_USED],0
    je .Lskip_api
    lea eax,[rbp+r13]
    mov [r12+rbx],eax
    lea edx,[rbx+r11]
    mov [r12+rdx],eax
    # ff 25 disp32 targets this symbol's IAT slot.
    add edx,r13d
    sub edx,[r15+I_RVA]
    sub edx,6
    mov eax,[r15+I_STUB]
    lea rdi,[rip+output]
    mov [rdi+rax+2],edx
    add ebx,8
    mov eax,[r15+I_HINT]
    mov [r12+rbp],ax
    add ebp,2
    mov rsi,r15
1:  lodsb
    mov [r12+rbp],al
    inc ebp
    test al,al
    jnz 1b
    inc ebp
    and ebp,-2
.Lskip_api:
    add r15,SYM_BYTES
    lea rax,[rip+import_end]
    cmp r15,rax
    jb .Limport_name
    add ebx,8
    add r10d,20
.Lnext_dll:
    .ifdef GUI_LINK
    inc r8d
    cmp r8d,DLL_TOTAL
    jb .Ldescriptor
    .else
    inc r14d
    cmp r14d,3
    jbe .Ldescriptor
    .endif
    add ebp,3
    and ebp,-4
    xor r10d,r10d
    .ifdef GUI_LINK
    xor r8d,r8d
    .else
    mov r14d,1
    .endif
.Ldll_name:
    .ifdef GUI_LINK
    lea rsi,[rip+dll_order]
    movzx r14d,byte ptr [rsi+r8]
    .endif
    lea rsi,[rip+dll_count]
    mov ecx,[rsi+r14*4]
    test ecx,ecx
    jz .Lskip_dll
    lea eax,[r13+r10]
1:  mov [r12+rbp],eax
    add ebp,4
    dec ecx
    jnz 1b
    lea eax,[r13+rbp]
    mov [r12+r10+12],eax
    mov esi,r14d
    shl esi,4
    lea rax,[rip+dll_keys-16]
    add rsi,rax
1:  lodsb
    mov [r12+rbp],al
    inc ebp
    test al,al
    jnz 1b
    add ebp,3
    and ebp,-4
    add r10d,20
.Lskip_dll:
    .ifdef GUI_LINK
    inc r8d
    cmp r8d,DLL_TOTAL
    jb .Ldll_name
    .else
    inc r14d
    cmp r14d,3
    jbe .Ldll_name
    .endif
    mov [rip+section_size],ebp
    mov r12d,6
    call .Lcommit
.Lno_imports:
    ret
