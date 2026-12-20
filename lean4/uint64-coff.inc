# SPDX-License-Identifier: Apache-2.0
# Native PE/COFF output for the Windows UInt64 frontend. The parser still
# validates the entire source and enforces its normal text and fuel limits.
# Consume the emitter's typed fragments, never arbitrary assembly text.
# All code stays in one section. Resolve internal offsets here and leave
# only the three image-relative unwind references for the linker.
.section .bss
.balign 8
.globl win_object_path
win_object_path: .quad 0
.Lcoff_size: .long 0
.Lcoff_wrapper: .long 0
.Lcoff_kind: .long 0
.Lcoff_call: .long 0
.Lcoff_jump: .long 0
.Lcoff_open: .long 0
.Lcoff_defs: .skip MAX_U64_DEFINITIONS * 4
.equ COFF_BRANCHES, 65536
.Lcoff_fixups: .skip COFF_BRANCHES * 8
.balign 16
.Lcoff_buffer: .skip 140
.Lcoff_code: .skip OUTPUT_LIMIT+256

.section .rodata
.Lhdr:
    .short 0x8664,3                 # AMD64, three sections
    .long 0,0,3                     # timestamp, symbols offset (filled), count
    .short 0,0
    .ascii ".text\0\0\0"
    .long 0,0,0,140,0,0
    .short 0,0
    .long 0x60500020                # executable, read, aligned to 16
    .ascii ".xdata\0\0"
    .long 0,0,12,0,0,0
    .short 0,0
    .long 0x40300040
    .ascii ".pdata\0\0"
    .long 0,0,12,0,0,0
    .short 3,0
    .long 0x40300040
.if (.-.Lhdr) != 140
    .error "bad COFF section table"
.endif
.Ltail:
    # Same prologue as the .seh_proc export in uint64-compiler.s:
    # push rdi, push rsi, sub rsp,40. Three two-byte unwind codes.
    .byte 1,6,3,0, 6,0x42, 2,0x60, 1,0x70, 0,0
    .long 0,0,0                    # begin, end, xdata section offset
    .long 0,0
    .short 3                       # IMAGE_REL_AMD64_ADDR32NB
    .long 4,0
    .short 3
    .long 8,1
    .short 3
.Lsymbols:
    .ascii ".text\0\0\0"
    .long 0
    .short 1,0
    .byte 3,0
    .ascii ".xdata\0\0"
    .long 0
    .short 2,0
    .byte 3,0
    .long 0,4
.Leval_offset:
    .long 0
    .short 1,0x20
    .byte 2,0
.Lstrings:
    .long .Ltail_end-.Lstrings
    .asciz "lean_u64_eval"
.Ltail_end:
.Le_output: .ascii "lean: cannot create object (use a new filename or a redirected pipe)\n"
.equ output_msg_len,.-.Le_output

.text
# RSI identifies a *constant* frontend fragment. GAS assembles all fixed
# instruction templates once, at build time. Each lives between 8: and 9:.
.macro coff_fragment key
.Lpart_\key:
    lea rsi, [rip+8f]
    mov ecx, 9f-8f
    jmp .Lcoff_copy
8:
.endm
.Lcoff_text:
    cmp dword ptr [rip+.Lcoff_size], OUTPUT_LIMIT-64
    ja fail_limit
    .irp key,preamble,entry,epilogue,export_last,win_fifth,win_sixth,win_call,finish,symbol_prefix
        lea rax, [rip+\key]
        cmp rsi, rax
        je .Lpart_\key
    .endr
    .irp key,save0,save1,save2,save3,save4,save5,arg0,arg1,arg2,arg3,arg4,arg5,pop0,pop1,pop2,pop3,pop4,pop5
        lea rax, [rip+\key]
        cmp rsi, rax
        je .Lpart_\key
    .endr
    .irp key,call_prep,call_end,local_prefix,local_suffix,close_let,compare_op,false_eq,false_ne,false_lt,false_le,false_gt,false_ge
        lea rax, [rip+\key]
        cmp rsi, rax
        je .Lpart_\key
    .endr
    .irp key,else_prefix,join_prefix,jump,end_label,end_jump,immediate,push_rax,add_op,sub_op,mul_op,neg_op
        lea rax, [rip+\key]
        cmp rsi, rax
        je .Lpart_\key
    .endr
    .irp key,bit_or_op,bit_xor_op,bit_and_op,complement_op,shl_op,shr_op,div_op,mod_op
        lea rax, [rip+\key]
        cmp rsi, rax
        je .Lpart_\key
    .endr
    jmp fail_syntax                # never silently ignore a new operation
.Lcoff_copy:
    mov eax, [rip+.Lcoff_size]
    lea rdi, [rip+.Lcoff_code]
    add rdi, rax
    add [rip+.Lcoff_size], ecx
    rep movsb
.Lpart_preamble:
.Lpart_end_label:
.Lpart_end_jump:
.Lpart_local_suffix:
    ret

coff_fragment entry
    push rbp
    mov rbp, rsp
9:
coff_fragment epilogue
    pop rax
    leave
    ret
9:
.macro coff_register i, name, off
    coff_fragment save\i
    push \name
9:
    coff_fragment arg\i
    push qword ptr [rbp-\off]
9:
    coff_fragment pop\i
    pop \name
9:
.endm
coff_register 0,rdi,8
coff_register 1,rsi,16
coff_register 2,rdx,24
coff_register 3,rcx,32
coff_register 4,r8,40
coff_register 5,r9,48

.Lpart_export_last:
    mov eax, [rip+.Lcoff_size]
    mov [rip+.Lcoff_wrapper], eax
coff_fragment wrapper
    push rdi
    push rsi
    sub rsp, 40
    mov rdi, rcx
    mov rsi, rdx
    mov rdx, r8
    mov rcx, r9
9:
coff_fragment win_fifth
    mov r8, [rsp+96]
9:
coff_fragment win_sixth
    mov r9, [rsp+104]
9:
coff_fragment finish
    add rsp, 40
    pop rsi
    pop rdi
    ret
9:
.Lpart_win_call:
    mov dword ptr [rip+.Lcoff_call], 1
    ret
.Lpart_call_prep:
    mov dword ptr [rip+.Lcoff_call], 1
coff_fragment align_call
    mov r11, rsp
    and rsp, -16
    sub rsp, 16
    mov [rsp], r11
9:
coff_fragment call_end
    mov rsp, [rsp]
    push rax
9:
coff_fragment close_let
    pop rax
    mov [rsp], rax
9:
coff_fragment compare_op
    pop r10
    pop rax
    cmp rax, r10
9:

.macro coff_cond key, opcode
.Lpart_false_\key:
    mov dword ptr [rip+.Lcoff_jump], 1
    coff_fragment branch_\key
    .byte 0x0f,\opcode
9:
.endm
coff_cond eq,0x85
coff_cond ne,0x84
coff_cond lt,0x83
coff_cond le,0x87
coff_cond gt,0x86
coff_cond ge,0x82
.Lpart_jump:
    mov dword ptr [rip+.Lcoff_jump], 1
coff_fragment near_jump
    .byte 0xe9
9:
coff_fragment push_rax
    push rax
9:
.macro coff_math name, insn
    coff_fragment \name
    pop r10
    pop rax
    \insn rax, r10
    push rax
9:
.endm
coff_math add_op,add
coff_math sub_op,sub
coff_math mul_op,imul
coff_fragment neg_op
    pop rax
    neg rax
    push rax
9:
.macro coff_bit name, insn
    coff_fragment \name
    pop rax
    \insn [rsp], rax
9:
.endm
coff_bit bit_and_op,and
coff_bit bit_or_op,or
coff_bit bit_xor_op,xor
coff_fragment complement_op
    not qword ptr [rsp]
9:
coff_fragment shl_op
    pop rcx
    shl qword ptr [rsp], cl
9:
coff_fragment shr_op
    pop rcx
    shr qword ptr [rsp], cl
9:
coff_fragment div_op
    pop r10
    pop rax
    test r10, r10
    jz 1f
    xor edx, edx
    div r10
    jmp 2f
1:  xor eax, eax
2:  push rax
9:
coff_fragment mod_op
    pop r10
    pop rax
    test r10, r10
    jz 1f
    xor edx, edx
    div r10
    mov rax, rdx
1:  push rax
9:

.Lpart_immediate:
    mov dword ptr [rip+.Lcoff_kind], 1
    ret
.Lpart_local_prefix:
    mov dword ptr [rip+.Lcoff_kind], 2
    ret
.Lpart_symbol_prefix:
    mov dword ptr [rip+.Lcoff_kind], 3
    ret
.Lpart_else_prefix:
    mov dword ptr [rip+.Lcoff_kind], 4
    ret
.Lpart_join_prefix:
    mov dword ptr [rip+.Lcoff_kind], 5
    ret

# RDX carries a literal, byte displacement, declaration index, or branch id.
.Lcoff_number:
    mov ecx, [rip+.Lcoff_size]
    cmp ecx, OUTPUT_LIMIT-16
    ja fail_limit
    lea rdi, [rip+.Lcoff_code]
    add rdi, rcx
    mov eax, [rip+.Lcoff_kind]
    mov dword ptr [rip+.Lcoff_kind], 0
    cmp eax, 1
    je .Llit
    cmp eax, 2
    je .Ldisp
    cmp eax, 3
    je .Lsymbol
    sub eax, 4
    cmp eax, 1
    ja fail_syntax
    cmp rdx, COFF_BRANCHES
    jae fail_limit
    lea rax, [rax+rdx*2]
    lea rsi, [rip+.Lcoff_fixups]
    lea rsi, [rsi+rax*4]
    xor eax, eax
    xchg eax, [rip+.Lcoff_jump]
    test eax, eax
    jz .Lresolve
    mov [rsi], ecx
    add dword ptr [rip+.Lcoff_size], 4
    inc dword ptr [rip+.Lcoff_open]
    ret
.Lresolve:
    mov eax, [rsi]
    test eax, eax
    jz fail_syntax
    lea rdi, [rip+.Lcoff_code]
    sub ecx, eax
    sub ecx, 4
    mov [rdi+rax], ecx
    mov dword ptr [rsi], 0
    dec dword ptr [rip+.Lcoff_open]
    ret
.Llit:
    mov word ptr [rdi], 0xb848     # movabs rax, imm64
    mov [rdi+2], rdx
    add dword ptr [rip+.Lcoff_size], 10
    ret
.Ldisp:
    cmp rdx, 0x7fffffff
    ja fail_limit
    neg edx
    cmp edx, -128
    jl .Ldisp32
    mov word ptr [rdi], 0x75ff     # push qword ptr [rbp+disp8]
    mov [rdi+2], dl
    add dword ptr [rip+.Lcoff_size], 3
    ret
.Ldisp32:
    mov word ptr [rdi], 0xb5ff
    mov [rdi+2], edx
    add dword ptr [rip+.Lcoff_size], 6
    ret
.Lsymbol:
    cmp rdx, MAX_U64_DEFINITIONS
    jae fail_limit
    lea rsi, [rip+.Lcoff_defs]
    cmp dword ptr [rip+.Lcoff_call], 0
    je .Lnew_symbol
    mov dword ptr [rip+.Lcoff_call], 0
    mov eax, [rsi+rdx*4]
    sub eax, ecx
    sub eax, 5
    mov byte ptr [rdi], 0xe8
    mov [rdi+1], eax
    add dword ptr [rip+.Lcoff_size], 5
    ret
.Lnew_symbol:
    mov [rsi+rdx*4], ecx
    ret

.Lcoff_publish:
    cmp dword ptr [rip+.Lcoff_open], 0
    jne fail_syntax
    lea rdi, [rip+.Lcoff_buffer]
    lea rsi, [rip+.Lhdr]
    mov ecx, 140
    rep movsb
    mov edx, [rip+.Lcoff_size]
    add rdi, rdx
    lea ecx, [rdx+15]
    and ecx, -16
    mov ebx, ecx
    sub ecx, edx
    mov al, 0x90
    rep stosb
    lea rsi, [rip+.Ltail]
    mov ecx, .Ltail_end-.Ltail
    mov r8, rdi
    rep movsb
    mov eax, [rip+.Lcoff_wrapper]
    mov [r8+12], eax
    mov [r8+16], edx
    mov [r8+(.Leval_offset-.Ltail)], eax
    lea rsi, [rip+.Lcoff_buffer]
    mov [rsi+36], ebx             # size of .text
    add ebx, 140
    mov [rsi+80], ebx             # raw .xdata offset
    add ebx, 12
    mov [rsi+120], ebx            # raw .pdata offset
    add ebx, 12
    mov [rsi+124], ebx            # .pdata relocations
    add ebx, 30
    mov [rsi+8], ebx              # symbol table
    sub rdi, rsi
    mov r14, rdi
    mov rdi, [rip+win_object_path]
    cmp word ptr [rdi], 45        # "-" writes only to a pipe / file
    jne .Lcreate
    mov eax, 0x505
    syscall
    test eax, eax
    jnz .Lcreate_error
    mov ebx, 1
    jmp .Lbegin_output
.Lcreate:
    mov eax, 2
    mov esi, 0x800c1              # O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC
    mov edx, 0666
    syscall
    test rax, rax
    js .Lcreate_error
    mov rbx, rax
.Lbegin_output:
    lea rsi, [rip+.Lcoff_buffer]
.Lwrite_binary:
    mov rdi, rbx
    mov rdx, r14
    mov eax, 1
    syscall
    test rax, rax
    jle .Lcleanup
    add rsi, rax
    sub r14, rax
    jnz .Lwrite_binary
    cmp ebx, 1
    je .Lpublished
    mov rdi, rbx
    mov eax, 3
    syscall
    test rax, rax
    js .write_error
.Lpublished:
    ret
.Lcleanup:
    cmp ebx, 1
    je .write_error
    mov rdi, rbx
    mov eax, 3
    syscall
    mov rdi, [rip+win_object_path]
    mov eax, 87
    syscall
    jmp .write_error
.Lcreate_error:
    mov edi, 2
    lea rsi, [rip+.Le_output]
    mov edx, output_msg_len
    mov eax, 1
    syscall
    mov edi, 2
    mov eax, 60
    syscall
