# SPDX-License-Identifier: Apache-2.0
# Import graph for the standalone checker. Unspecified inputs remain absent
# in explicit mode. Opt-in search follows only ordinary import edges and
# treats a missing owner, missing child, malformed file or cycle as an error.
.ifdef CACHE_V5
.equ ROW_SHIFT,11
.else
.equ ROW_SHIFT,7
.endif
.equ ROW_BYTES,1<<ROW_SHIFT
.if ROW_BYTES*8 < MAX_MODULES
.error "import graph row too small"
.endif
.section .bss
.balign 8
.Lgraph: .skip MAX_MODULES*ROW_BYTES
.Lauto_path: .skip 8
.Lauto_file: .skip 4096
.section .rodata
.Lpath_flag: .asciz "--lean-path"
.Lpath_key: .ascii "LEAN_PATH="
.text

# RDI=envp. Only the explicit CLI flag enables the host search path.
.Lget_path:
    mov r8,rdi
.Lpath_next:
    mov rdi,[r8]
    add r8,8
    test rdi,rdi
    jz .Lbad
    lea rsi,[rip+.Lpath_key]
    mov ecx,10
    repe cmpsb
    jne .Lpath_next
    cmp byte ptr [rdi],0
    je .Lbad
    mov [rip+.Lauto_path],rdi
    ret

# Current module and current edge in r12/r15. The loop bound expands
# monotonically, so a diamond loads its shared ancestor exactly once.
.Lvalidate_graph:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,4120
    xor r12d,r12d
.Lgraph_module:
    cmp r12,[rip+.Lnmodules]
    jae .Lgraph_close
    mov rax,r12
    shl rax,9
    lea r13,[rip+.Lmodules]
    add r13,rax
    lea rbp,[r13+MODULE_VIEW]
    xor r15d,r15d
.Lgraph_import:
    cmp r15,[rbp+VIEW_IMPORTS]
    jae .Lgraph_next_root
    mov rdi,rbp
    mov rsi,r15
    mov rdx,rsp
    mov ecx,4096
    call mathlib_olean_import_path
    cmp eax,-3
    je .Lgraph_next_import
    test eax,eax
    js .Lgraph_bad
    mov [rsp+4112],rax
    xor ebx,ebx                        # library mode gives slot zero a logical name
.Lgraph_target:
    cmp rbx,[rip+.Lnmodules]
    jae .Lgraph_absent
    mov rax,rbx
    shl rax,9
    lea r14,[rip+.Lmodules]
    add r14,rax
    mov rcx,[rsp+4112]
    cmp [r14+MODULE_PATH_LEN],rcx
    jne .Lgraph_next_target
    mov rsi,rsp
    lea rdi,[r14+MODULE_PATH]
    repe cmpsb
    jne .Lgraph_next_target
.Lgraph_edge:
    mov rdx,r12
    shl rdx,ROW_SHIFT
    lea rax,[rip+.Lgraph]
    bts qword ptr [rax+rdx],rbx
    jmp .Lgraph_next_import
.Lgraph_next_target:
    inc rbx
    jmp .Lgraph_target

.Lgraph_absent:
.ifdef CACHE_V5
    cmp byte ptr [rip+.Lpack_mode],1
    je .Lgraph_bad                    # no fallback to local files
.endif
    cmp qword ptr [rip+.Lauto_path],0
    je .Lgraph_next_import
    cmp rbx,MAX_MODULES
    jae .Lgraph_bad
    mov rcx,[rsp+4112]
    cmp rcx,MODULE_PATH_LEN-MODULE_PATH
    jae .Lgraph_bad
    # Every component already passed the reader's nonempty, traversal and
    # separator tests. For filesystem lookup also exclude Windows-specific
    # separators, alternate streams and trimmed suffixes on either host.
    xor edx,edx
.Lpath_validate:
    mov al,[rsp+rdx]
    cmp al,92
    je .Lgraph_bad
    cmp al,':'
    je .Lgraph_bad
    cmp al,'/'
    je .Lpath_end
    lea r8,[rcx-6]
    cmp rdx,r8
    jne .Lpath_more
.Lpath_end:
    test rdx,rdx
    jz .Lgraph_bad
    cmp byte ptr [rsp+rdx-1],'.'
    je .Lgraph_bad
    cmp byte ptr [rsp+rdx-1],' '
    je .Lgraph_bad
.Lpath_more:
    inc rdx
    cmp rdx,rcx
    jb .Lpath_validate
    mov rax,rbx
    shl rax,9
    lea r14,[rip+.Lmodules]
    add r14,rax
    mov [r14+MODULE_PATH_LEN],rcx
    mov rsi,rsp
    lea rdi,[r14+MODULE_PATH]
    inc rcx
    rep movsb
    mov rdi,[rip+.Lauto_path]
    lea rsi,[r14+MODULE_PATH]
    lea rdx,[rip+.Lauto_file]
    xor ecx,ecx
    call mathlib_olean_resolve
    cmp eax,1
    jne .Lgraph_bad
    lea rdi,[rip+.Lauto_file]
    mov rsi,r14
    call .Lmap_module
    test eax,eax
    jnz .Lgraph_bad
    inc qword ptr [rip+.Lnmodules]
    jmp .Lgraph_edge
.Lgraph_next_import:
    inc r15
    jmp .Lgraph_import
.Lgraph_next_root:
    inc r12
    jmp .Lgraph_module

.ifdef CACHE_V5
.Lgraph_close:
    jmp .Ldag_close
.include "cache-dag.inc"
.else
# Bitset Warshall closure. Merge only the words in use. BT with a memory
# operand and register index selects the containing word within this row.
.Lgraph_close:
    lea rax,[rip+.Lgraph]
    mov r11,[rip+.Lnmodules]
    lea rbx,[r11+63]
    shr rbx,6
    xor r8d,r8d
    mov r10,rax
.Lgraph_k:
    cmp r8,r11
    jae .Lgraph_cycles
    mov rdi,rax
    xor r9d,r9d
.Lgraph_i:
    bt qword ptr [rdi],r8
    jnc .Lgraph_next_i
    xor ecx,ecx
.Lmerge_word:
    mov rdx,[r10+rcx*8]
    or [rdi+rcx*8],rdx
    inc ecx
    cmp rcx,rbx
    jb .Lmerge_word
.Lgraph_next_i:
    add rdi,ROW_BYTES
    inc r9
    cmp r9,r11
    jb .Lgraph_i
    inc r8
    add r10,ROW_BYTES
    jmp .Lgraph_k
.Lgraph_cycles:
    xor r8d,r8d
.Lgraph_cycle:
    bt qword ptr [rax],r8
    jc .Lgraph_bad
    inc r8
    add rax,ROW_BYTES
    cmp r8,r11
    jb .Lgraph_cycle
    xor eax,eax
    jmp .Lgraph_return
.endif
.Lgraph_bad:
    mov eax,-1
.Lgraph_return:
    add rsp,4120
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

.Lreachable:
    lea rax,[rip+.Lgraph]
    shl rdi,ROW_SHIFT
    bt qword ptr [rax+rdi],rsi
    setc al
    movzx eax,al
    ret
