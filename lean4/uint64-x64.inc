# SPDX-License-Identifier: Apache-2.0
# Encode the same validated UInt64 fragments as the textual backend.
# Local calls and jumps never leave .text, so the layout is independent
# of the final linker address. Only the container and ABI differ.
.section .bss
.balign 8
.globl native_object_path
native_object_path: .quad 0
.globl native_program_path
native_program_path: .quad 0
.Lobj_size: .long 0
.Lobj_wrapper: .long 0
.Lobj_kind: .long 0
.Lobj_call: .long 0
.Lobj_jump: .long 0
.Lobj_open: .long 0
.Lobj_defs: .skip MAX_U64_DEFINITIONS * 4
.equ OBJ_BRANCHES, 65536
.Lobj_fixups: .skip OBJ_BRANCHES * 8

.section .rodata
.Le_output: .ascii "lean: cannot create object (use a new filename or a redirected pipe)\n"
.equ output_msg_len,.-.Le_output
.Lprogram_message: .ascii "lean: cannot write executable (use a new filename or a redirected pipe)\n"
.equ PROGRAM_ERRLEN,.-.Lprogram_message

.text
# RSI identifies a *constant* frontend fragment. GAS assembles all fixed
# instruction templates once, at build time. Each lives between 8: and 9:.
.macro native_fragment key
.Lpart_\key:
    lea rsi, [rip+8f]
    mov ecx, 9f-8f
    jmp .Lobj_copy
.set .Lwidth_\key,9f-8f
.Lbytes_\key:
8:
.endm

.include "uint64-format.inc"
.section .bss
.balign 16
# Validated object code stays at the same address. Once the native header
# has served its purpose, replace only the space preceding the code.
.equ PROGRAM_PREFIX,4096
.Lprogram: .skip PROGRAM_PREFIX-HEADER_SIZE
.Lobj_buffer: .skip HEADER_SIZE
.Lobj_code: .skip OUTPUT_LIMIT+512
.Lcreated: .long 0
.text
# Keep prefix matches after longer tokens: shifts before pop rcx, labels
# before symbol_prefix, and full suffixes before a single line feed.
.macro u64_fragments action
    .irp k,preamble,export_last,finish,entry,epilogue,call_prep,call_end,local_prefix,local_suffix,close_let
        \action \k
    .endr
    .irp k,compare_op,false_eq,false_ne,false_lt,false_le,false_gt,false_ge,jump,else_prefix,join_prefix,symbol_prefix
        \action \k
    .endr
    .irp k,immediate,push_rax,add_op,sub_op,mul_op,neg_op,bit_or_op,bit_xor_op,bit_and_op,complement_op,shl_op,shr_op,div_op,mod_op
        \action \k
    .endr
    .irp k,save0,save1,save2,save3,save4,save5,arg0,arg1,arg2,arg3,arg4,arg5,pop0,pop1,pop2,pop3,pop4,pop5
        \action \k
    .endr
.ifdef WIN64
    .irp k,win_fifth,win_sixth,win_call
        \action \k
    .endr
.endif
    \action end_label
    \action end_jump
.endm

.macro u64_dispatch key
    lea rax,[rip+\key]
    cmp rsi,rax
    je .Lpart_\key
.endm

.Lobj_limit:
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_bad
    jmp fail_limit
.Lobj_syntax:
    cmp qword ptr [rip+.Lasm_path],0
    jne .Lasm_bad
    jmp fail_syntax
.Lobj_text:
    cmp dword ptr [rip+.Lobj_size],OUTPUT_LIMIT-64
    ja .Lobj_limit
    u64_fragments u64_dispatch
    jmp .Lobj_syntax
.Lobj_copy:
    mov eax, [rip+.Lobj_size]
    lea rdi, [rip+.Lobj_code]
    add rdi, rax
    add [rip+.Lobj_size], ecx
    rep movsb
.Lpart_preamble:
.Lpart_end_label:
.Lpart_end_jump:
.Lpart_local_suffix:
    ret

native_fragment entry
    push rbp
    mov rbp, rsp
9:
native_fragment epilogue
    pop rax
    leave
    ret
9:
.macro native_register i, name, off
    native_fragment save\i
    push \name
9:
    native_fragment arg\i
    push qword ptr [rbp-\off]
9:
    native_fragment pop\i
    pop \name
9:
.endm
native_register 0,rdi,8
native_register 1,rsi,16
native_register 2,rdx,24
native_register 3,rcx,32
native_register 4,r8,40
native_register 5,r9,48

.Lpart_call_prep:
    mov dword ptr [rip+.Lobj_call], 1
native_fragment align_call
    mov r11, rsp
    and rsp, -16
    sub rsp, 16
    mov [rsp], r11
9:
native_fragment call_end
    mov rsp, [rsp]
    push rax
9:
native_fragment close_let
    pop rax
    mov [rsp], rax
9:
native_fragment compare_op
    pop r10
    pop rax
    cmp rax, r10
9:

# These incomplete branch heads are copied to the output buffer and
# receive a displacement there. Keep the template data out of .text
# so a standalone object reader never has to decode a partial branch.
.macro native_branch key, op, cond=0
.Lpart_\key:
    lea rsi,[rip+.Lbytes_\key]
    mov ecx,1+\cond
    jmp .Lobj_copy
    .pushsection .rodata
.Lbytes_\key:
    .if \cond
        .byte 0x0f
    .endif
    .byte \op
    .set .Lwidth_\key,.-.Lbytes_\key
    .popsection
.endm
.macro native_cond key, opcode
.Lpart_false_\key:
    mov dword ptr [rip+.Lobj_jump], 1
    native_branch branch_\key,\opcode,1
.endm
native_cond eq,0x85
native_cond ne,0x84
native_cond lt,0x83
native_cond le,0x87
native_cond gt,0x86
native_cond ge,0x82
.Lpart_jump:
    mov dword ptr [rip+.Lobj_jump], 1
native_branch near_jump,0xe9
native_fragment push_rax
    push rax
9:
.macro native_math name, insn
    native_fragment \name
    pop r10
    pop rax
    \insn rax, r10
    push rax
9:
.endm
native_math add_op,add
native_math sub_op,sub
native_math mul_op,imul
native_fragment neg_op
    pop rax
    neg rax
    push rax
9:
.macro native_bit name, insn
    native_fragment \name
    pop rax
    \insn [rsp], rax
9:
.endm
native_bit bit_and_op,and
native_bit bit_or_op,or
native_bit bit_xor_op,xor
native_fragment complement_op
    not qword ptr [rsp]
9:
native_fragment shl_op
    pop rcx
    shl qword ptr [rsp], cl
9:
native_fragment shr_op
    pop rcx
    shr qword ptr [rsp], cl
9:
native_fragment div_op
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
native_fragment mod_op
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
    mov dword ptr [rip+.Lobj_kind], 1
    ret
.Lpart_local_prefix:
    mov dword ptr [rip+.Lobj_kind], 2
    ret
.Lpart_symbol_prefix:
    mov dword ptr [rip+.Lobj_kind], 3
    ret
.Lpart_else_prefix:
    mov dword ptr [rip+.Lobj_kind], 4
    ret
.Lpart_join_prefix:
    mov dword ptr [rip+.Lobj_kind], 5
    ret

# RDX carries a literal, byte displacement, declaration index, or branch id.
.Lobj_number:
    mov ecx, [rip+.Lobj_size]
    cmp ecx, OUTPUT_LIMIT-16
    ja .Lobj_limit
    lea rdi, [rip+.Lobj_code]
    add rdi, rcx
    mov eax, [rip+.Lobj_kind]
    mov dword ptr [rip+.Lobj_kind], 0
    cmp eax, 1
    je .Llit
    cmp eax, 2
    je .Ldisp
    cmp eax, 3
    je .Lsymbol
    sub eax, 4
    cmp eax, 1
    ja .Lobj_syntax
    cmp rdx, OBJ_BRANCHES
    jae .Lobj_limit
    lea rax, [rax+rdx*2]
    lea rsi, [rip+.Lobj_fixups]
    lea rsi, [rsi+rax*4]
    xor eax, eax
    xchg eax, [rip+.Lobj_jump]
    test eax, eax
    jz .Lresolve
    mov [rsi], ecx
    add dword ptr [rip+.Lobj_size], 4
    inc dword ptr [rip+.Lobj_open]
    ret
.Lresolve:
    mov eax, [rsi]
    test eax, eax
    jz .Lobj_syntax
    lea rdi, [rip+.Lobj_code]
    sub ecx, eax
    sub ecx, 4
    mov [rdi+rax], ecx
    mov dword ptr [rsi], 0
    dec dword ptr [rip+.Lobj_open]
    ret
.Llit:
    mov word ptr [rdi], 0xb848     # movabs rax, imm64
    mov [rdi+2], rdx
    add dword ptr [rip+.Lobj_size], 10
    ret
.Ldisp:
    cmp rdx, 0x7fffffff
    ja .Lobj_limit
    neg edx
    cmp edx, -128
    jl .Ldisp32
    mov word ptr [rdi], 0x75ff     # push qword ptr [rbp+disp8]
    mov [rdi+2], dl
    add dword ptr [rip+.Lobj_size], 3
    ret
.Ldisp32:
    mov word ptr [rdi], 0xb5ff
    mov [rdi+2], edx
    add dword ptr [rip+.Lobj_size], 6
    ret
.Lsymbol:
    cmp rdx, MAX_U64_DEFINITIONS
    jae .Lobj_limit
    lea rsi, [rip+.Lobj_defs]
    cmp dword ptr [rip+.Lobj_call], 0
    je .Lnew_symbol
.ifndef WIN64
    cmp dword ptr [rip+.Lobj_call], 2
    je .Lselect_export
.endif
    mov dword ptr [rip+.Lobj_call], 0
    mov eax, [rsi+rdx*4]
    sub eax, ecx
    sub eax, 5
    mov byte ptr [rdi], 0xe8
    mov [rdi+1], eax
    add dword ptr [rip+.Lobj_size], 5
    ret
.Lnew_symbol:
    mov [rsi+rdx*4], ecx
    ret


.Lobj_publish:
    cmp dword ptr [rip+.Lobj_open], 0
    jne .Lobj_syntax
    cmp dword ptr [rip+.Lobj_call], 0
    jne .Lobj_syntax
    call .Lformat_image
    cmp qword ptr [rip+native_program_path],0
    jne .Lpublish_program
    mov rdi, [rip+native_object_path]
    cmp word ptr [rdi], 45        # "-" writes only to a pipe / file
    jne .Lcreate
.Lbinary_pipe:
    call .Lcheck_stdout
    test eax, eax
    jnz .Lcreate_error
    mov ebx, 1
    jmp .Lbegin_output
.Lpublish_program:
    mov rdi,[rip+native_program_path]
    mov [rip+native_object_path],rdi
    # This path is reached only after validating the source or the entire
    # object envelope, all instructions and the last function's signature.
    call .Lprogram_format
    mov rdi,[rip+native_program_path]
    cmp word ptr [rdi],45
    je .Lbinary_pipe
    mov edx,0755
    jmp .Lopen_output
.Lcreate:
    mov edx,0666
.Lopen_output:
    mov eax, 2
    mov esi, 0x800c1              # O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC
    syscall
    test rax, rax
    js .Lcreate_error
    mov rbx, rax
    mov dword ptr [rip+.Lcreated], 1
.Lbegin_output:
    lea rsi, [rip+.Lobj_buffer]
    cmp qword ptr [rip+native_program_path],0
    je .Lwrite_binary
    lea rsi,[rip+.Lprogram]
.Lwrite_binary:
    mov rdi, rbx
    mov rdx, r14
    mov eax, 1
    syscall
    cmp rax, -4
    je .Lwrite_binary
    test rax, rax
    jle .Lcleanup
    add rsi, rax
    sub r14, rax
    jnz .Lwrite_binary
    cmp dword ptr [rip+.Lcreated], 0
    je .Lpublished
    mov rdi, rbx
    mov eax, 3
    syscall
    test rax, rax
    js .write_error
.Lpublished:
    ret
.Lcleanup:
    cmp dword ptr [rip+.Lcreated], 0
    je .write_error
    mov rdi, rbx
    mov eax, 3
    syscall
    mov rdi, [rip+native_object_path]
    mov eax, 87
    syscall
    jmp .write_error
.Lcreate_error:
    cmp qword ptr [rip+native_program_path],0
    jne .Lprogram_error
    lea rsi,[rip+.Le_output]
    mov edx,output_msg_len
    jmp .Loutput_error
.Lprogram_error:
    lea rsi,[rip+.Lprogram_message]
    mov edx,PROGRAM_ERRLEN
.Loutput_error:
    mov edi,2
    mov eax, 1
    syscall
    mov edi, 2
    mov eax, 60
    syscall
