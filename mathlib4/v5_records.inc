# SPDX-License-Identifier: Apache-2.0
# ModuleData.constNames[i] and ConstantInfo.name must identify the same Name.
# Validate constructor layouts and the *roots* of types and theorem values.
# This is a metadata traversal, not a type checker.
.section .rodata
.balign 4
.Lvp_layouts:                         # struct bytes, num_objs, tag
    .long 0x010011,0x040029,0x030020,0x030021
    .long 0x010011,0x06003f,0x050031,0x070042
.Lvp_expr_sizes: .byte 24,24,24,24,32,32,41,41,49,24,32,40
.Lvp_expr_fields: .byte 1,1,1,1,2,2,3,3,4,1,2,3
.Lvp_hex: .ascii "0123456789ABCDEF"
.equ VP_DEPTH,4096
.equ VP_NAME_MAX,1048576
.bss
.balign 8
.Lvp_kind: .quad 0
.Lvp_type: .quad 0
.Lvp_proof: .quad 0
.Lvp_name_size: .quad 0
.Lvp_stack: .skip VP_DEPTH*8
.Lvp_name: .skip VP_NAME_MAX+8
.Lvp_digits: .skip 32
.text

# RAX = unsigned. Returns RSI and RDX. Keeps R8 and R9 intact.
.Lvp_decimal:
    lea rsi,[rip+.Lvp_digits+32]
    mov ecx,10
1:  xor edx,edx
    div rcx
    add dl,'0'
    dec rsi
    mov [rsi],dl
    test rax,rax
    jnz 1b
    lea rdx,[rip+.Lvp_digits+32]
    sub rdx,rsi
    ret

# RBP = zero-based declaration ordinal. Preserves RBP and R12..R15.
.Lvp_record:
    mov rax,[rip+.Lvp_names]
    mov r8,[rax+rbp*8]
    mov rax,[rip+.Lvp_constants]
    mov rax,[rax+rbp*8]
    mov r10d,16
    call .Lvp_pointer
    cmp word ptr [rax+4],16
    jne .Lvp_bad
    cmp byte ptr [rax+6],1
    jne .Lvp_bad
    movzx edx,byte ptr [rax+7]
    cmp edx,7
    ja .Lvp_bad
    mov [rip+.Lvp_kind],rdx
    lea rcx,[rip+.Lvp_layouts]
    mov esi,[rcx+rdx*4]
    movzx r10d,si
    mov rax,[rax+8]
    call .Lvp_pointer
    cmp [rax+4],esi
    jne .Lvp_bad
    mov r9,rax
    mov rax,[rax+8]
    mov r10d,32
    call .Lvp_pointer
    cmp dword ptr [rax+4],0x030020
    jne .Lvp_bad
    cmp [rax+8],r8
    jne .Lvp_bad
    mov rax,[rax+24]
    mov [rip+.Lvp_type],rax
    call .Lvp_expr
    mov qword ptr [rip+.Lvp_proof],0
    cmp edx,2
    jne .Lvp_render
    mov rax,[r9+16]
    mov [rip+.Lvp_proof],rax
    call .Lvp_expr
    jmp .Lvp_render

.Lvp_expr:
    mov r10d,8
    call .Lvp_pointer
    movzx esi,byte ptr [rax+7]
    cmp esi,11
    ja .Lvp_bad
    movzx r10d,word ptr [rax+4]
    cmp r10,rcx
    ja .Lvp_bad
    lea rcx,[rip+.Lvp_expr_sizes]
    movzx ecx,byte ptr [rcx+rsi]
    cmp ecx,r10d
    jne .Lvp_bad
    lea rcx,[rip+.Lvp_expr_fields]
    mov cl,[rcx+rsi]
    cmp cl,[rax+6]
    jne .Lvp_bad
    ret

# Build a reversible UTF-8 spelling of one Name. Do not confuse anonymous
# names, empty components, literal dots, decimal strings and numeric nodes.
# R8 = serialized Name. No host recursion on the serialized prefix chain.
.Lvp_render:
    lea r9,[rip+.Lvp_stack]
    mov rax,r8
.Lvp_ancestors:
    cmp rax,1
    je .Lvp_components
    lea rcx,[rip+.Lvp_stack+VP_DEPTH*8]
    cmp r9,rcx
    jae .Lvp_bad
    mov r10d,32
    call .Lvp_pointer
    cmp byte ptr [rax+6],2
    jne .Lvp_bad
    mov [r9],rax
    add r9,8
    mov rax,[rax+8]
    jmp .Lvp_ancestors
.Lvp_components:
    lea rbx,[rip+.Lvp_stack]
    cmp rbx,r9
    je .Lvp_bad
    lea rdi,[rip+.Lvp_name]
    lea r8,[rip+.Lvp_name+VP_NAME_MAX]
.Lvp_component:
    sub r9,8
    mov rax,[r9]
    movzx edx,byte ptr [rax+7]
    mov rax,[rax+16]
    cmp edx,2
    je .Lvp_number
    cmp edx,1
    jne .Lvp_bad
    mov r10d,32
    call .Lvp_pointer
    cmp byte ptr [rax+7],249
    jne .Lvp_bad
    mov rdx,[rax+8]
    test rdx,rdx
    jz .Lvp_bad
    cmp rdx,[rax+16]
    ja .Lvp_bad
    sub rcx,32
    cmp rdx,rcx
    ja .Lvp_bad
    lea rsi,[rax+32]
    dec rdx
    cmp byte ptr [rsi+rdx],0
    jne .Lvp_bad
    test rdx,rdx
    jnz .Lvp_chars
    mov ax,0x5f25                      # "%_"
    stosw
    jmp .Lvp_next_component
.Lvp_chars:
    # A three-byte escape may temporarily use the two spare bytes.
    cmp rdi,r8
    jae .Lvp_bad
    lodsb
    cmp al,32
    jb .Lvp_escape
    cmp al,127
    je .Lvp_escape
    cmp al,'.'
    je .Lvp_escape
    cmp al,'#'
    je .Lvp_escape
    cmp al,'%'
    jne .Lvp_store
.Lvp_escape:
    mov byte ptr [rdi],'%'
    inc rdi
    movzx ecx,al
    shr ecx,4
    lea r10,[rip+.Lvp_hex]
    mov cl,[r10+rcx]
    mov [rdi],cl
    inc rdi
    and eax,15
    mov al,[r10+rax]
.Lvp_store:
    stosb
    dec rdx
    jnz .Lvp_chars
    jmp .Lvp_next_component
.Lvp_number:
    test al,1
    jz .Lvp_bad
    shr rax,1
    mov byte ptr [rdi],'#'
    inc rdi
    push rdi
    call .Lvp_decimal
    pop rdi
    lea rax,[rdi+rdx]
    cmp rax,r8
    ja .Lvp_bad
    mov rcx,rdx
    rep movsb
.Lvp_next_component:
    cmp rdi,r8
    ja .Lvp_bad
    cmp r9,rbx
    je .Lvp_end_name
    cmp rdi,r8
    jae .Lvp_bad
    mov al,'.'
    stosb
    jmp .Lvp_component
.Lvp_end_name:
    mov byte ptr [rdi],0
    lea rax,[rip+.Lvp_name]
    sub rdi,rax
    mov [rip+.Lvp_name_size],rdi
    ret
