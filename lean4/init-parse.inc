# SPDX-License-Identifier: Apache-2.0
# Token grammar for the three initialization phases. The dependency list
# may contain the same symbol many times. Do not merge call sites.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lprefix0: .ascii "initialize_"
.equ N0,.-.Lprefix0
.Lprefix1: .ascii "runtime_initialize_"
.equ N1,.-.Lprefix1
.Lprefix2: .ascii "meta_initialize_"
.equ N2,.-.Lprefix2
.Lsignature: .asciz "LEAN_EXPORT lean_object *"
.Lparams: .asciz "( uint8_t builtin ) { lean_object * res ; if ("
.Lflag0: .asciz "_G_initialized"
.Lflag1: .asciz "_G_runtime_initialized"
.Lflag2: .asciz "_G_meta_initialized"
.Lsuccess: .asciz "return lean_io_result_mk_ok ( lean_box ( 0 ) ) ;"
.Lright_paren: .asciz ")"
.Lset: .asciz "= true ;"
.Linvoke1: .asciz "lean_initialize"
.Linvoke2: .asciz "lean_initialize_runtime_module"
.Lempty: .asciz "( ) ;"
.Lassign: .asciz "res ="
.Lafter: .asciz "( builtin ) ; if ( lean_io_result_is_error ( res ) ) return res ; lean_dec_ref ( res ) ;"
.Lret_kw: .asciz "return"
.Lret_args: .asciz "( builtin ) ;"
.Lbrace: .asciz "}"
.Lrelease: .asciz "lean_dec_ref_cold"
.Lbeat: .asciz "lean_inc_heartbeat"
.Lallocate: .asciz "lean_alloc_object"

.macro need pattern
    lea rdi, [rip+\pattern]
    call .Ltokens
    jz .Linvalid
.endm
.text
.Lskip:
    movzx eax, byte ptr [rsi]
    cmp al, 32
    je 1f
    sub al, 9
    cmp al, 4
    ja 2f
1:  inc rsi
    jmp .Lskip
2:  ret

# CF set for a continuation of an ASCII identifier.
.Lident_char:
    cmp al, '_'
    je 1f
    mov ah, al
    sub al, '0'
    cmp al, 10
    jb 1f
    mov al, ah
    or al, 32
    sub al, 'a'
    cmp al, 26
    ret
1:  stc
    ret

# RDI points to tokens separated by a single space. Restore RSI on a
# mismatch. Spaces in the input are optional except between identifiers.
.Ltokens:
    mov rdx, rsi
1:  call .Lskip
2:  mov al, [rdi]
    cmp al, [rsi]
    jne 5f
    inc rsi
    inc rdi
    cmp byte ptr [rdi], 32
    ja 2b
    call .Lident_char
    jnc 3f
    mov al, [rsi]
    call .Lident_char
    jc 5f
3:  cmp byte ptr [rdi], 0
    je 4f
    inc rdi
    jmp 1b
4:  mov eax, 1
    test eax, eax
    ret
5:  mov rsi, rdx
    xor eax, eax
    ret

# Take one complete initializer name, never a prefix. The driver
# supplies a 64-byte zero guard. RDX = address, ECX = length, EAX = kind.
.Lspan:
    mov rdx, rsi
1:  mov al, [rsi]
    call .Lident_char
    jnc 2f
    inc rsi
    jmp 1b
2:  mov r8, rsi
    sub r8, rdx
    cmp r8, INIT_NAME
    ja .Linvalid
    mov ecx, N0
    lea rdi, [rip+.Lprefix0]
    xor eax, eax
    cmp byte ptr [rdx], 'i'
    je 3f
    inc eax
    mov ecx, N1
    lea rdi, [rip+.Lprefix1]
    cmp byte ptr [rdx], 'r'
    je 3f
    inc eax
    mov ecx, N2
    lea rdi, [rip+.Lprefix2]
3:  cmp r8d, ecx
    jbe .Linvalid
    mov rsi, rdx
    repe cmpsb
    jne .Linvalid
    mov ecx, r8d
    lea rsi, [rdx+rcx]
    ret

.Lname:
    call .Lspan
    mov [rip+category], eax
    mov [rip+symbol_size], ecx
    lea rdi, [rip+symbol]
    mov rsi, rdx
    rep movsb
    ret
.Lsame:
    cmp [rip+symbol_size], ecx
    jne 1f
    push rcx
    mov rsi, rdx
    lea rdi, [rip+symbol]
    repe cmpsb
    pop rcx
    lea rsi, [rdx+rcx]
1:  ret
.Ldep:
    call .Lspan
    call .Lsame
    je .Linvalid
    mov eax, [rip+num_deps]
    cmp eax, INIT_MAX
    jae .Linvalid
    inc dword ptr [rip+num_deps]
    shl eax, 4
    lea rdi, [rip+deps]
    mov [rdi+rax], rdx
    mov [rdi+rax+8], ecx
    ret
.Lguard_flag:
    mov eax, [rip+category]
    lea rdi, [rip+.Lflag0]
    test eax, eax
    jz 1f
    lea rdi, [rip+.Lflag1]
    dec eax
    je 1f
    lea rdi, [rip+.Lflag2]
1:  call .Ltokens
    jz .Linvalid
    ret

# Full initializers can be split (tail-enter their own guard) or
# unpartitioned (lean_initialize followed by a direct success return).
.Lcheck_phase:
    mov eax, [rip+starter]
    cmp dword ptr [rip+category], 1
    jb 1f
    je 2f
    test eax, eax
    jnz .Linvalid
    ret
1:  cmp eax, 1
    ja .Linvalid
    ret
2:  test eax, eax
    jz .Linvalid
    ret
.Lboot:
    lea rdi, [rip+.Linvoke1]
    call .Ltokens
    jnz 1f
    lea rdi, [rip+.Linvoke2]
    call .Ltokens
    jz 2f
    inc eax
1:  mov [rip+starter], eax
2:  test eax, eax
    ret

.Lparse_c:
    need .Lsignature
    call .Lskip
    call .Lname
    need .Lparams
    call .Lguard_flag
    need .Lright_paren
    need .Lsuccess
    call .Lguard_flag
    need .Lset
    call .Lboot
    jz .Ldep_loop
    need .Lempty
.Ldep_loop:
    lea rdi, [rip+.Lassign]
    call .Ltokens
    jz .Lfinish
    call .Lskip
    call .Ldep
    need .Lafter
    jmp .Ldep_loop
.Lfinish:
    call .Lcheck_phase
    mov eax, [rip+category]
    or eax, [rip+starter]
    jnz 1f
    need .Lret_kw
    call .Lskip
    call .Lspan
    call .Lsame
    jne .Linvalid
    need .Lret_args
    jmp 2f
1:  need .Lsuccess
2:  need .Lbrace
    call .Lskip
    cmp rsi, r13
    jne .Linvalid
    ret

# Collect operands from canonical assembler text. The driver compares
# every byte after generation, including all branches and unwind data.
.Lnext_invoke:
    cmp rsi, r13
    jae .Linvalid
    cmp byte ptr [rsi], 10
    jne 1f
    cmp dword ptr [rsi+1], 0x20202020
    jne 1f
    cmp dword ptr [rsi+5], 0x6c6c6163
    jne 1f
    cmp byte ptr [rsi+9], 32
    jne 1f
    add rsi, 10
    ret
1:  inc rsi
    jmp .Lnext_invoke
.Ldecode_input:
    cmp eax, 4
    je .Lread_object
    add rsi, .Lintro_end-.Lintro
    cmp rsi, r13
    jae .Linvalid
    call .Lname
    cmp byte ptr [rsi+1], '.'
    jne .Linvalid
    cmp byte ptr [rsi+2], 't'
    sete byte ptr [rip+target]
    call .Lnext_invoke
    call .Lboot
    jz 1f
    call .Lnext_invoke
1:  lea rdi, [rip+.Lbeat]
    call .Ltokens
    jnz .Lcheck_phase
    call .Ldep
    call .Lnext_invoke
    need .Lrelease
    call .Lnext_invoke
    jmp 1b
