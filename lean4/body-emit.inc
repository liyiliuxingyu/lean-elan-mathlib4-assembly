# SPDX-License-Identifier: Apache-2.0
# Preserve first-use order, including repeated references to one symbol.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lcoff_intro: .ascii "# COFF\n.intel_syntax noprefix\n.text\n.p2align 4\n.globl "
.equ COFF_NAME_AT,.-.Lcoff_intro
    .byte 0
.Lelf_intro:  .ascii "# ELF\n.intel_syntax noprefix\n.text\n.p2align 4\n.globl "
.equ ELF_NAME_AT,.-.Lelf_intro
    .byte 0
.Lcoff_decl:  .asciz "\n.def "
.Lcoff_type:  .asciz "; .scl 2; .type 32; .endef\n.seh_proc "
.Lelf_decl:   .asciz "\n.type "
.Lelf_type:   .asciz ", @function"
.Lline:       .asciz "\n"
.Lbody_start: .asciz ":\n0:\n"
.Lwin_tail:   .asciz "    .seh_endproc\n"
.Lelf_size:   .asciz ".size "
.Lelf_dist:   .asciz ", .-"
.Lelf_note:   .asciz "\n.section .note.GNU-stack,\"\",@progbits\n"
.Lsave_post:  .asciz "], rax\n"
.Lload_post:  .asciz "]\n"
.Lcold_once:  .ascii "lean_obj_once_cold"
.equ N_ONCE, .-.Lcold_once
.Lcold_drop:  .ascii "lean_dec_ref_cold"
.equ N_DROP, .-.Lcold_drop
.Lalloc_mem:  .ascii "lean_alloc_object"
.equ N_ALLOC, .-.Lalloc_mem
.Lheartbeat:  .ascii "lean_inc_heartbeat"
.equ N_HEART, .-.Lheartbeat
.text

# RDX, ECX identify a nonempty ASCII name. Return its zero-based number.
.Lintern:
    test ecx,ecx
    jz .Linvalid
    cmp ecx,NAME_MAX
    ja .Linvalid
    push rsi
    mov r10d,ecx
    lea r8,[rip+ext_list]
    lea r9,[rip+ext_bytes]
    xor eax,eax
1:  cmp eax,[rip+nextern]
    jae 3f
    cmp r10d,[r8+rax*8+4]
    jne 2f
    mov edi,[r8+rax*8]
    add rdi,r9
    mov rsi,rdx
    mov ecx,r10d
    repe cmpsb
    je 4f
2:  inc eax
    jmp 1b
3:  cmp eax,FLOW_EXT
    jae .Lsize
    mov edi,[rip+ext_used]
    lea ecx,[rdi+r10+1]
    cmp ecx,FLOW_SYMBOLS
    ja .Lsize
    mov [rip+ext_used],ecx
    mov [r8+rax*8],edi
    mov [r8+rax*8+4],r10d
    add rdi,r9
    mov rsi,rdx
    mov ecx,r10d
    rep movsb
    inc dword ptr [rip+nextern]
4:  pop rsi
    ret

.macro intern_label name,bytes
    lea rdx,[rip+\name]
    mov ecx,\bytes
    call .Lintern
.endm
# EDX identifies a template, EAX is the operand. Clobbers RCX, R8.
.Lput:
    mov ecx,[rip+nsteps]
    cmp ecx,FLOW_STEPS
    jae .Lsize
    lea r8,[rip+tape]
    mov [r8+rcx*8],edx
    mov [r8+rcx*8+4],eax
    inc dword ptr [rip+nsteps]
    ret
.macro add_op name
    mov edx,\name-.Lflow_ops
    call .Lput
.endm
.macro by_abi win,unix
    mov edx,\win-.Lflow_ops
    mov ecx,\unix-.Lflow_ops
    cmp dword ptr [rip+target],0
    cmovne edx,ecx
    call .Lput
.endm

.Lstring:
    lodsb
    test al,al
    jz 1f
    stosb
    jmp .Lstring
1:  ret
.macro string name
    lea rsi,[rip+\name]
    call .Lstring
.endm
.macro function_name
    lea rsi,[rip+symbol]
    mov ecx,[rip+symbol_size]
    rep movsb
.endm
.Lbanner:
    cmp dword ptr [rip+target],0
    jne 1f
    string .Lcoff_intro
    function_name
    string .Lcoff_decl
    function_name
    string .Lcoff_type
    function_name
    jmp 2f
1:  string .Lelf_intro
    function_name
    string .Lelf_decl
    function_name
    string .Lelf_type
2:  string .Lline
    function_name
    string .Lbody_start
    ret

# EAX to canonical decimal, including a single 0 for zero.
.Lnumber:
    mov r8d,10
    xor ecx,ecx
1:  xor edx,edx
    div r8d
    add dl,'0'
    push rdx
    inc ecx
    test eax,eax
    jnz 1b
2:  pop rax
    stosb
    dec ecx
    jnz 2b
    ret

.Lget_name:
    cmp eax,[rip+nextern]
    jae .Linvalid
    lea rdx,[rip+ext_list]
    lea rsi,[rip+ext_bytes]
    mov ecx,[rdx+rax*8]
    add rsi,rcx
    mov ecx,[rdx+rax*8+4]
    ret
.Lsave_fix:
    mov ecx,[rip+nfix]
    cmp ecx,FLOW_FIX
    jae .Lsize
    cmp eax,[rip+nextern]
    jae .Linvalid
    add eax,2
    lea r8,[rip+links]
    mov [r8+rcx*4],eax
    lea r8,[rip+rel_types]
    mov [r8+rcx],dl
    lea r8,[rip+positions]
    lea rdx,[rip+code+4]
    mov rax,r12
    sub rax,rdx
    mov [r8+rcx*4],eax
    inc dword ptr [rip+nfix]
    ret

# RBX template, R14D operand. R12 and RDI advance together.
.Lplace:
    movzx ecx,word ptr [rbx]
    lea rax,[rip+code+FLOW_CODE-4]
    sub rax,r12
    js .Lsize
    cmp rax,rcx
    jb .Lsize
    movzx edx,word ptr [rbx+2]
    lea rax,[rip+assembly+FLOW_SOURCE-2048-8]
    sub rax,rdi
    js .Lsize
    cmp rax,rdx
    jb .Lsize
    lea rsi,[rbx+8]
    xchg rdi,r12
    rep movsb
    xchg rdi,r12
    mov ecx,edx
    rep movsb
    movzx edx,byte ptr [rbx+4]
    test edx,edx
    jz 9f
    cmp edx,SELF_OP
    jne 2f
    lea rax,[rip+code-4]
    sub rax,r12
    mov [r12],eax
    add r12,4
    ret
2:  mov eax,r14d
    cmp edx,DROP_OP
    jae 7f
    mov dword ptr [r12],0
    add r12,4
    cmp edx,EXTCALL_OP
    jae 4f
    cmp edx,SLOT_OP
    jne 3f
    cmp eax,256
    jb .Linvalid
    cmp eax,2056
    ja .Linvalid
    test al,7
    jnz .Linvalid
    cmp eax,1784
    jbe 3f
    lea rcx,[rip+.Lload_rax]
    cmp rbx,rcx
    jne .Linvalid
    cmp dword ptr [rip+target],0
    jne 1f
    cmp eax,1840
    jb .Linvalid
    jmp 3f
1:  cmp eax,1808
    jb .Linvalid
    cmp eax,2008
    ja .Linvalid
3:  mov [r12-4],eax
    call .Lnumber
    jmp 6f
4:  mov edx,4
    cmp byte ptr [rbx+4],EXTCALL_OP
    je 5f
    mov edx,2
5:  call .Lsave_fix
    mov eax,r14d
    call .Lget_name
    call .Lcheck_target
    rep movsb
6:  cmp byte ptr [rbx+6],0
    je 8f
    cmp byte ptr [rbx+6],1
    jne 1f
    string .Lload_post
    ret
1:  string .Lsave_post
    ret
7:  mov edx,4
    jmp .Lsave_fix
8:  mov al,10
    stosb
9:  ret

.Lgenerate:
    lea rdi,[rip+assembly]
    lea r12,[rip+code]
    call .Lbanner
    lea rbx,[rip+.Lwin_head]
    cmp dword ptr [rip+target],0
    je 1f
    lea rbx,[rip+.Lelf_head]
1:  call .Lplace
    xor ebp,ebp
2:  cmp ebp,[rip+nsteps]
    jae 3f
    lea rsi,[rip+tape]
    mov eax,[rsi+rbp*8]
    mov r14d,[rsi+rbp*8+4]
    lea rbx,[rip+.Lflow_ops]
    add rbx,rax
    call .Lplace
    inc ebp
    jmp 2b
3:  lea rbx,[rip+.Lfinish_op]
    call .Lplace
    lea rax,[rip+assembly+FLOW_SOURCE-2*NAME_MAX-128]
    cmp rdi,rax
    ja .Lsize
    cmp dword ptr [rip+target],0
    jne 4f
    string .Lwin_tail
    jmp 5f
4:  string .Lelf_size
    function_name
    string .Lelf_dist
    function_name
    string .Lelf_note
5:  lea rax,[rip+assembly]
    sub rdi,rax
    mov [rip+text_size],edi
    lea rax,[rip+code]
    sub r12,rax
    mov [rip+code_size],r12d
    ret
