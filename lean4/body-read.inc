# SPDX-License-Identifier: Apache-2.0
# Extract names through the relocation and symbol tables, bounded by the
# original item. The driver compares the entire canonical image afterwards.
.text
.Ldecode_input:
    cmp dword ptr [rip+item_size],64
    jb .Linvalid
    mov eax,[rip+mode]
    and eax,7
    cmp eax,5
    jne .Lbinary
    mov dword ptr [rip+is_text],1
    cmp byte ptr [rsi+2],'E'
    je 1f
    add rsi,COFF_NAME_AT
    jmp 2f
1:  mov dword ptr [rip+target],1
    add rsi,ELF_NAME_AT
2:  call .Lsymbol
    lea rdi,[rip+assembly]
    call .Lbanner
    lea rsi,[rip+assembly]
    sub rdi,rsi
    lea rsi,[rip+item]
    add rsi,rdi
    mov [rip+raw_end],r13
    jmp .Lframe_in

.Lbinary:
    mov rbx,rsi
    cmp dword ptr [rip+item_size],220
    jb .Linvalid
    cmp word ptr [rbx],0x8664
    jne .Lelf_binary
    mov eax,[rbx+8]
    lea rsi,[rbx+rax]
    mov [rip+raw_symbols],rsi
    mov ecx,[rbx+12]
    call .Lsym_count
    imul ecx,ecx,18
    lea rax,[rsi+rcx]
    cmp rax,r13
    jae .Linvalid
    mov [rip+raw_strings],rax
    mov eax,[rbx+44]
    lea rax,[rbx+rax]
    mov [rip+raw_fixes],rax
    movzx ecx,word ptr [rbx+52]
    mov [rip+raw_nfix],ecx
    imul ecx,ecx,10
    add rax,rcx
    cmp rax,r13
    ja .Linvalid
    xor eax,eax
    call .Lraw_name
    call .Lsymbol
    lea rsi,[rbx+140]
    mov ecx,[rbx+36]
    jmp .Lmachine_range
.Lelf_binary:
    cmp dword ptr [rip+item_size],624
    jb .Linvalid
    cmp dword ptr [rbx],0x464c457f
    jne .Linvalid
    mov dword ptr [rip+target],1
    lea rax,[rbx+512]
    mov [rip+raw_symbols],rax
    mov eax,[rbx+288]
    lea rcx,[rbx+rax+512]
    cmp rcx,r13
    ja .Linvalid
    xor edx,edx
    mov ecx,24
    div ecx
    mov ecx,eax
    call .Lsym_count
    mov eax,[rbx+344]
    lea rax,[rbx+rax]
    cmp rax,r13
    jae .Linvalid
    mov [rip+raw_strings],rax
    mov eax,[rbx+216]
    lea rcx,[rbx+rax]
    mov [rip+raw_fixes],rcx
    mov eax,[rbx+224]
    add rcx,rax
    cmp rcx,r13
    ja .Linvalid
    xor edx,edx
    mov ecx,24
    div ecx
    mov [rip+raw_nfix],eax
    mov eax,1
    call .Lraw_name
    call .Lsymbol
    mov eax,[rbx+152]
    lea rsi,[rbx+rax]
    mov ecx,[rbx+160]
.Lmachine_range:
    cmp ecx,FLOW_CODE
    ja .Linvalid
    lea rax,[rsi+rcx]
    cmp rax,r13
    ja .Linvalid
    mov [rip+raw_end],rax
.Lframe_in:
    lea rbx,[rip+.Lwin_head]
    cmp dword ptr [rip+target],0
    je 1f
    lea rbx,[rip+.Lelf_head]
1:  mov eax,[rip+is_text]
    movzx ecx,word ptr [rbx+rax*2]
    add rsi,rcx
    jmp .Lread_ops
.Lsym_count:
    cmp ecx,2
    jb .Linvalid
    cmp ecx,FLOW_EXT+2
    ja .Linvalid
    mov [rip+raw_nsym],ecx
    ret

.Lraw_name:
    cmp eax,[rip+raw_nsym]
    jae .Linvalid
    mov rsi,[rip+raw_symbols]
    cmp dword ptr [rip+target],0
    jne 1f
    imul eax,eax,18
    add rsi,rax
    cmp dword ptr [rsi],0
    jne 3f
    mov eax,[rsi+4]
    jmp 2f
1:  imul eax,eax,24
    mov eax,[rsi+rax]
2:  mov rsi,[rip+raw_strings]
    add rsi,rax
    cmp rsi,r13
    jae .Linvalid
3:  ret

.Lraw_ext:
    mov eax,[rip+raw_index]
    cmp eax,[rip+raw_nfix]
    jae .Linvalid
    inc dword ptr [rip+raw_index]
    mov rdi,[rip+raw_fixes]
    cmp dword ptr [rip+target],0
    je 1f
    imul eax,eax,24
    mov eax,[rdi+rax+12]
    jmp 2f
1:  imul eax,eax,10
    mov eax,[rdi+rax+4]
2:  cmp eax,2
    jb .Linvalid
    call .Lraw_name
.Lread_external:
    call .Lid
    test ecx,ecx
    jz .Linvalid
    movzx eax,byte ptr [rdx]
    sub al,'0'
    cmp al,10
    jb .Linvalid
    jmp .Lintern

# Match one whole template, bounded by the end of section (or listing).
# Do not use untrusted lengths or displacements to advance outside item.
.Lmatch:
    mov rax,[rip+raw_end]
    cmp rsi,rax
    jae .Linvalid
    sub rax,rsi
    lea rdi,[rbx+8]
    movzx ecx,word ptr [rbx]
    cmp dword ptr [rip+is_text],0
    je 1f
    add rdi,rcx
    movzx ecx,word ptr [rbx+2]
1:  cmp rax,rcx
    jb 2f
    mov rdx,rsi
    repe cmpsb
    je 3f
    mov rsi,rdx
2:  xor eax,eax
    ret
3:  mov eax,1
    ret
.Lread_ops:
    lea rbx,[rip+.Lfinish_op]
    call .Lmatch
    test eax,eax
    jnz .Ldecoded
    lea rbx,[rip+.Lflow_ops]
.Ltry_op:
    lea rax,[rip+.Lops_end]
    cmp rbx,rax
    jae .Linvalid
    mov ecx,[rip+target]
    mov al,1
    shl al,cl
    test [rbx+5],al
    jz .Lskip_op
    call .Lmatch
    test eax,eax
    jnz .Lread_arg
.Lskip_op:
    movzx ecx,word ptr [rbx]
    movzx edx,word ptr [rbx+2]
    lea rbx,[rbx+rcx+8]
    add rbx,rdx
    jmp .Ltry_op
.Lread_arg:
    movzx ecx,byte ptr [rbx+4]
    xor eax,eax
    test ecx,ecx
    jz .Lread_done
    cmp ecx,SELF_OP
    jne 2f
    cmp dword ptr [rip+is_text],0
    jne .Lread_done
    add rsi,4
    jmp .Lread_done
2:  cmp dword ptr [rip+is_text],0
    jne .Lread_text_arg
    cmp ecx,DROP_OP
    jae 1f
    lea rax,[rsi+4]
    cmp rax,[rip+raw_end]
    ja .Linvalid
    lodsd
    cmp ecx,EXTCALL_OP
    jb .Lread_done
1:  push rsi
    call .Lraw_ext
    pop rsi
    cmp byte ptr [rbx+4],DROP_OP
    jb .Lread_done
    # The fixed branch templates encode the cold helper in the listing.
    # Its relocation must actually name that helper, even on first use.
    mov ebp,eax
    je 2f
    intern_label .Lcold_once,N_ONCE
    jmp 3f
2:  intern_label .Lcold_drop,N_DROP
3:  cmp eax,ebp
    jne .Linvalid
    jmp .Lread_done
.Lread_text_arg:
    cmp ecx,DROP_OP
    je .Lread_drop
    cmp ecx,ONCE_OP
    je .Lread_once_ref
    cmp ecx,EXTCALL_OP
    jae 2f
    # "mov eax, " is also the start of the reference drop sequence.
    movzx eax,byte ptr [rsi]
    sub eax,'0'
    cmp eax,9
    jbe 1f
    mov rsi,rdx
    jmp .Lskip_op
1:  call .Ldecimal
    jmp 3f
2:  call .Lread_external
3:  inc rsi
    cmp byte ptr [rbx+6],0
    je .Lread_done
    inc rsi
    cmp byte ptr [rbx+6],1
    je .Lread_done
    add rsi,5
    jmp .Lread_done
.Lread_drop:
    intern_label .Lcold_drop,N_DROP
    jmp .Lread_done
.Lread_once_ref:
    intern_label .Lcold_once,N_ONCE
.Lread_done:
    lea rdx,[rip+.Lflow_ops]
    neg rdx
    add rdx,rbx
    call .Lput
    jmp .Lread_ops
.Ldecoded:
    mov eax,[rip+nsteps]
    test eax,eax
    jz .Linvalid
    lea rdx,[rip+tape-8]
    cmp dword ptr [rdx+rax*8],.Lload_rax-.Lflow_ops
    jne .Linvalid
    ret
