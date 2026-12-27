# SPDX-License-Identifier: Apache-2.0
# Inverse of the direct UInt64 object writer. This never executes input
# code. Only the writer's exact layout and its closed set of fragments are
# recognized. Both the object templates and the GNU as strings are shared
# with the compiler. No source, symbols from disk, or external tools needed.
.section .rodata
.Lrv_error: .ascii "lean: unsupported or malformed native UInt64 object\n"
.equ RV_ERRLEN,.-.Lrv_error
.Lrv_input_error: .ascii "lean: cannot read native UInt64 object\n"
.equ RV_IOLEN,.-.Lrv_input_error
.section .bss
.Lrv_active: .skip 1
.text
.equ RV_MAX, HEADER_SIZE+OUTPUT_LIMIT+256
.macro rv_text key
    lea rsi,[rip+\key]
    call emit_text
.endm

# Consume a whole fixed instruction sequence. A failed comparison does not
# advance the input. Width includes any local short jumps in the fragment.
.macro rv_match key, miss=.Lrv_bad
    lea rax,[r12+.Lwidth_\key]
    cmp rax,r13
    ja \miss
    lea rsi,[rip+.Lbytes_\key]
    mov rdi,r12
    mov ecx,.Lwidth_\key
    repe cmpsb
    jne \miss
    mov r12,rdi
.endm
.macro rv_need n
    lea rax,[r12+\n]
    cmp rax,r13
    ja .Lrv_bad
.endm

# Process entry. RDI is the filename or "-" for redirected stdin.
.globl disassemble_native
.type disassemble_native,@function
disassemble_native:
    cld
    mov byte ptr [rip+.Lrv_active],1
    xor ebx,ebx
    cmp byte ptr [rdi],45
    jne .Lrv_open
    cmp byte ptr [rdi+1],0
    je .Lrv_read
.Lrv_open:
    mov eax,2
    mov esi,0x80000                     # O_RDONLY | O_CLOEXEC
    xor edx,edx
    syscall
    test rax,rax
    js .Lrv_io
    mov rbx,rax
.Lrv_read:
    xor r12d,r12d
.Lrv_more:
    lea rsi,[rip+.Lobj_buffer]
    mov edx,RV_MAX
    cmp qword ptr [rip+.Lasm_path],0
    je .Lrv_buffer
    lea rsi,[rip+generated]
    mov edx,OUTPUT_LIMIT+1
.Lrv_buffer:
    add rsi,r12
    sub rdx,r12
    jz .Lrv_bad
    xor eax,eax
    mov rdi,rbx
    syscall
    cmp rax,-4
    je .Lrv_more
    test rax,rax
    js .Lrv_io
    jz .Lrv_loaded
    add r12,rax
    jmp .Lrv_more
.Lrv_loaded:
    test rbx,rbx
    jz .Lrv_header
    mov rdi,rbx
    mov eax,3
    syscall
    test rax,rax
    js .Lrv_io
.Lrv_header:
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_parse
    # Save all bytes outside the code in the unused assembly output buffer.
    # Regenerate the complete envelope with the writer, then compare it.
    # This covers padding, section offsets, symbols, unwind info and relocs.
    lea rsi,[rip+.Lobj_buffer]
    lea rdi,[rip+generated]
    cmp r12,HEADER_SIZE
    jbe .Lrv_bad
    mov ecx,HEADER_SIZE
    rep movsb
.ifdef WIN64
    .equ RV_TRAILER,.Ltail_end-.Ltail
    mov rdx,r12
    sub rdx,HEADER_SIZE+RV_TRAILER
    jbe .Lrv_bad
    cmp rdx,OUTPUT_LIMIT
    ja .Lrv_bad
    test dl,15
    jnz .Lrv_bad
    lea r8,[rsi+rdx]
    mov eax,[r8+12]                    # export start, unpadded end
    mov ecx,[r8+16]
    cmp ecx,edx
    ja .Lrv_bad
    sub edx,ecx
    cmp edx,15
    ja .Lrv_bad
    mov edx,ecx
    add rsi,rdx
    mov rcx,r12
    sub rcx,HEADER_SIZE
    sub rcx,rdx
    rep movsb
.else
    mov rdx,r12
    sub rdx,HEADER_SIZE
    cmp rdx,OUTPUT_LIMIT
    ja .Lrv_bad
    mov rax,[rip+.Lobj_buffer+(.Lentry_value-.Lhdr)]
.endif
    cmp rax,rdx
    jae .Lrv_bad
    mov [rip+.Lobj_size],edx
    mov [rip+.Lobj_wrapper],eax
    call .Lformat_image
    cmp r14,r12
    jne .Lrv_bad
    lea rsi,[rip+.Lobj_buffer]
    lea rdi,[rip+generated]
    mov ecx,HEADER_SIZE
    repe cmpsb
    jne .Lrv_bad
.ifdef WIN64
    mov eax,[rip+.Lobj_size]
    add rsi,rax
    mov rcx,r12
    sub rcx,HEADER_SIZE
    sub rcx,rax
    repe cmpsb
    jne .Lrv_bad
.endif
.Lrv_decode:
    rv_text preamble
    lea r12,[rip+.Lobj_code]           # cursor
.ifdef WIN64
    mov r13d,[rip+.Lobj_wrapper]       # limit before separate ABI wrapper
.else
    mov r13d,[rip+.Lobj_size]
.endif
    add r13,r12
    lea r15,[rip+.Lobj_fixups]         # now a bounded stack of branch records

.Lrv_func:
    cmp qword ptr [rip+definition_count],MAX_U64_DEFINITIONS
    jae .Lrv_bad
    lea rax,[rip+.Lobj_code]
    mov rdx,r12
    sub rdx,rax
    mov ebx,edx                        # offset of this definition
    rv_match entry
    mov rdx,[rip+definition_count]
    mov rcx,rdx
    shl rcx,4
    lea rdi,[rip+definitions]
    mov [rdi+rcx],rbx
    call emit_symbol
    rv_text entry
    xor ebx,ebx
.irp n,0,1,2,3,4,5
    rv_match save\n,.Lrv_body
    rv_text save\n
    inc ebx
.endr
.Lrv_body:
    mov [rip+parameter_count],rbx
    mov rax,[rip+definition_count]
    shl rax,4
    lea rdi,[rip+definitions]
    mov [rdi+rax+8],rbx
    xor r14d,r14d                      # temporary words above saved arguments
.Lrv_next:
    cmp r12,r13
    jae .Lrv_bad
    mov ebp,r14d                       # words available in this branch
    lea rax,[rip+.Lobj_fixups]
    cmp r15,rax
    je .Lrv_op
    sub ebp,[r15-8]
    jb .Lrv_bad
    cmp r12,[r15-16]
    ja .Lrv_bad
    jb .Lrv_op
    cmp ebp,1
    jne .Lrv_bad
    cmp dword ptr [r15-4],0
    jns .Lrv_bad                       # missing jump from the true arm
    rv_text join_prefix
    mov edx,[r15-4]
    and edx,0x7fffffff
    call emit_hex
    rv_text end_label
    sub r15,16
    jmp .Lrv_next                      # nested joins may share an offset

.Lrv_op:
    cmp byte ptr [r12],0xff
    je .Lrv_load
    cmp byte ptr [r12],0xe9
    je .Lrv_else
    cmp byte ptr [r12],0x48
    jne .Lrv_fixed
    rv_need 2
    cmp byte ptr [r12+1],0xb8
    jne .Lrv_fixed
    rv_need 11
    cmp byte ptr [r12+10],0x50
    jne .Lrv_bad
    rv_text immediate
    mov rdx,[r12+2]
    call emit_hex
    rv_text push_rax
    add r12,11
.Lrv_push:
    inc r14d
    jmp .Lrv_next

.Lrv_load:
    rv_need 3
    cmp byte ptr [r12+1],0x75
    jne .Lrv_wide
    movsx edx,byte ptr [r12+2]
    add r12,3
    jmp .Lrv_slot
.Lrv_wide:
    cmp byte ptr [r12+1],0xb5
    jne .Lrv_bad
    rv_need 6
    mov edx,[r12+2]
    cmp edx,-128
    jge .Lrv_bad
    add r12,6
.Lrv_slot:
    neg edx
    jle .Lrv_bad
    test dl,7
    jnz .Lrv_bad
    mov eax,edx
    shr eax,3
    mov ecx,[rip+parameter_count]
    cmp eax,ecx
    ja .Lrv_local
    lea rsi,[rip+arg_ops]
    movsxd rax,dword ptr [rsi+rax*4-4]
    add rsi,rax
    call emit_text
    jmp .Lrv_push
.Lrv_local:
    add ecx,r14d
    cmp eax,ecx
    ja .Lrv_bad
    mov ebx,edx
    rv_text local_prefix
    mov edx,ebx
    call emit_hex
    rv_text local_suffix
    jmp .Lrv_push

.Lrv_fixed:
    # Fragments with leading pop instructions must precede argument setup.
.irp op,neg_op,complement_op
    rv_match \op,7f
    test ebp,ebp
    jz .Lrv_bad
    rv_text \op
    jmp .Lrv_next
7:
.endr
.irp op,add_op,sub_op,mul_op,div_op,mod_op,bit_or_op,bit_xor_op,bit_and_op,shl_op,shr_op,close_let
    rv_match \op,7f
    cmp ebp,2
    jb .Lrv_bad
    dec r14d
    rv_text \op
    jmp .Lrv_next
7:
.endr
    rv_match epilogue,7f
    cmp r14d,1
    jne .Lrv_bad
    lea rax,[rip+.Lobj_fixups]
    cmp r15,rax
    jne .Lrv_bad
    rv_text epilogue
    inc qword ptr [rip+definition_count]
    cmp r12,r13
    jb .Lrv_func
    jmp .Lrv_export
7:
    rv_match compare_op,.Lrv_call
    cmp ebp,2
    jb .Lrv_bad
    sub r14d,2
    rv_text compare_op
.irp cond,eq,ne,lt,le,gt,ge
    rv_match branch_\cond,7f
    rv_text false_\cond
    jmp .Lrv_if
7:
.endr
    jmp .Lrv_bad

# Records contain the next required target, starting stack depth and branch
# number. The high bit marks the second arm. No recursion on input bytes.
.Lrv_if:
    rv_need 4
    lea rcx,[rip+.Lobj_fixups+OBJ_BRANCHES*8]
    cmp r15,rcx
    jae .Lrv_bad
    movsxd rax,dword ptr [r12]
    cmp rax,5
    jle .Lrv_bad
    add r12,4
    add rax,r12
    cmp rax,r13
    jae .Lrv_bad
    lea rcx,[rip+.Lobj_fixups]
    cmp r15,rcx
    je .Lrv_nest
    cmp rax,[r15-16]
    jae .Lrv_bad
.Lrv_nest:
    mov [r15],rax
    mov [r15+8],r14d
    mov ebx,[rip+branch_count]
    cmp ebx,OBJ_BRANCHES
    jae .Lrv_bad
    inc dword ptr [rip+branch_count]
    mov [r15+12],ebx
    add r15,16
    rv_text else_prefix
    mov edx,ebx
    call emit_hex
    rv_text end_jump
    jmp .Lrv_next

.Lrv_else:
    rv_need 5
    cmp ebp,1
    jne .Lrv_bad
    lea rcx,[rip+.Lobj_fixups]
    cmp r15,rcx
    je .Lrv_bad
    mov ebx,[r15-4]
    test ebx,ebx
    js .Lrv_bad
    movsxd rax,dword ptr [r12+1]
    test rax,rax
    jle .Lrv_bad
    add r12,5
    cmp r12,[r15-16]
    jne .Lrv_bad
    add rax,r12
    cmp rax,r13
    jae .Lrv_bad
    add rcx,16
    cmp r15,rcx
    je .Lrv_join_target
    cmp rax,[r15-32]
    ja .Lrv_bad
.Lrv_join_target:
    mov [r15-16],rax
    bts dword ptr [r15-4],31
    dec r14d
    rv_text jump
    rv_text join_prefix
    mov edx,ebx
    call emit_hex
    rv_text end_jump
    rv_text else_prefix
    mov edx,ebx
    call emit_hex
    rv_text end_label
    jmp .Lrv_next

# Read exactly one decreasing sequence of 0..6 pops and a complete call.
# A relative target must be a fully decoded previous definition of the
# same arity. Binary search the table of strictly increasing entry offsets.
.Lrv_call:
    xor ebx,ebx
.irp n,5,4,3,2,1,0
    rv_match pop\n,7f
    mov ebx,\n+1
    jmp .Lrv_pop\n
7:
.endr
    jmp .Lrv_align
.irp n,5,4,3,2,1,0
.if \n != 5
    rv_match pop\n
.endif
.Lrv_pop\n:
    rv_text pop\n
.endr
.Lrv_align:
    cmp ebp,ebx
    jb .Lrv_bad
    sub r14d,ebx
    rv_match align_call
    rv_text call_prep
    rv_need 5
    cmp byte ptr [r12],0xe8
    jne .Lrv_bad
    movsxd r9,dword ptr [r12+1]
    add r12,5
    add r9,r12
    lea rcx,[rip+.Lobj_code]
    sub r9,rcx
    jb .Lrv_bad
    xor edx,edx
    mov ecx,[rip+definition_count]
    lea rdi,[rip+definitions]
.Lrv_find:
    cmp edx,ecx
    jae .Lrv_bad
    lea eax,[rdx+rcx]
    shr eax,1
    mov esi,eax
    shl esi,4
    cmp r9,[rdi+rsi]
    je .Lrv_ref
    jb .Lrv_lower
    lea edx,[rax+1]
    jmp .Lrv_find
.Lrv_lower:
    mov ecx,eax
    jmp .Lrv_find
.Lrv_ref:
    cmp ebx,[rdi+rsi+8]
    jne .Lrv_bad
    mov edx,eax
    call emit_symbol
    rv_match call_end
    rv_text call_end
    jmp .Lrv_push

.Lrv_export:
    rv_text export_last
    mov rbx,[rip+definition_count]
    dec ebx
    mov eax,ebx
    shl eax,4
    lea rsi,[rip+definitions]
    mov rbp,[rsi+rax]
.ifdef WIN64
    mov r13d,[rip+.Lobj_size]
    lea rax,[rip+.Lobj_code]
    add r13,rax
    add rbp,rax
    rv_match wrapper
    cmp dword ptr [rip+parameter_count],5
    jb .Lrv_wrapper_call
    rv_match win_fifth
    rv_text win_fifth
    cmp dword ptr [rip+parameter_count],6
    jb .Lrv_wrapper_call
    rv_match win_sixth
    rv_text win_sixth
.Lrv_wrapper_call:
    rv_need 5
    cmp byte ptr [r12],0xe8
    jne .Lrv_bad
    movsxd rax,dword ptr [r12+1]
    add r12,5
    add rax,r12
    cmp rax,rbp
    jne .Lrv_bad
    rv_text win_call
    rv_match finish
    cmp r12,r13
    jne .Lrv_bad
.else
    cmp ebp,[rip+.Lobj_wrapper]
    jne .Lrv_bad
.endif
    mov edx,ebx
    call emit_symbol
    rv_text finish
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_publish
    cmp qword ptr [rip+native_program_path],0
    je .Lrv_listing
    call .Lpublish_program
    xor edi,edi
    jmp .Lrv_exit
.Lrv_listing:
    lea rsi,[rip+generated]
    mov rdx,[rip+output_used]
.Lrv_write:
    mov edi,1
    mov eax,1
    syscall
    cmp rax,-4
    je .Lrv_write
    test rax,rax
    jle .write_error
    add rsi,rax
    sub rdx,rax
    jnz .Lrv_write
    xor edi,edi
    jmp .Lrv_exit
.Lrv_bad:
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_bad
    lea rsi,[rip+.Lrv_error]
    mov edx,RV_ERRLEN
    mov ebx,1
    jmp .Lrv_report
.Lrv_io:
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_io
    lea rsi,[rip+.Lrv_input_error]
    mov edx,RV_IOLEN
    mov ebx,2
.Lrv_report:
    mov edi,2
    mov eax,1
    syscall
    mov edi,ebx
.Lrv_exit:
    mov eax,60
    syscall
    ud2
.size disassemble_native,.-disassemble_native
