# SPDX-License-Identifier: Apache-2.0
# Standalone Name structure/ownership tests, without libc or the Lean runtime.
.intel_syntax noprefix
.macro str label, value:vararg
.balign 8
\label:
    .quad 0
    .quad 4,4,3
    .byte \value
.endm
.macro name label, tag, prefix, value, hash=73
.balign 8
\label:
    .long 0
    .word 0
    .byte 2,\tag
    .quad \prefix,\value,\hash
.endm
.data
str .Lstr_a, 97,0,98,0
str .Lstr_a2, 97,0,98,0
str .Lstr_b, 97,0,99,0
name .La,1,1,.Lstr_a
name .La2,1,1,.Lstr_a2
name .Lb,1,1,.Lstr_b
name .Lnum,2,1,85
name .Lnum2,2,1,85
name .Lnumdiff,2,1,87
name .Lnumhash,2,1,85,74
name .Lbig,2,1,.Lnat
name .Lbig2,2,1,.Lnat2
name .Lbigdiff,2,1,.Lnatdiff
name .Lbigsize,2,1,.Lnatsize
name .Lsuffix,1,.Lnum,.Lstr_a
name .Lsuffixdiff,1,.Lnumdiff,.Lstr_a2
name .Lowner,1,.La,.Lstr_a
name .Lhashwide,1,1,.Lstr_a,0xfedcba9876543249
.balign 8
.Lnat: .long 0,0,2,2; .quad .Llimbs
.Lnat2: .long 0,0,2,2; .quad .Llimbs2
.Lnatdiff: .long 0,0,2,2; .quad .Llimbsdiff
.Lnatsize: .long 0,0,3,3; .quad .Llimbssize
.Llimbs: .quad -1,1
.Llimbs2: .quad -1,1
.Llimbsdiff: .quad -2,1
.Llimbssize: .quad -1,1,1
.section .data.rel.ro
.balign 8
# first, second, structural result, official result; hashes deliberately coincide unless stated.
.Lpairs:
.quad 1,1,1,1
.quad 1,.La,0,0
.quad .La,1,0,0
.quad .La,.La,1,1
.quad .La,.La2,1,1
.quad .La,.Lb,0,0
.quad .La,.Lnum,0,0
.quad .Lnum,.Lnum2,1,1
.quad .Lnum,.Lnumdiff,0,1
.quad .Lnum,.Lnumhash,0,0
.quad .Lbig,.Lbig2,1,1
.quad .Lbig,.Lbigdiff,0,1
.quad .Lbig,.Lbigsize,0,1
.quad .Lbig,.Lnum,0,1
.quad .Lsuffix,.Lsuffixdiff,0,1
.Lpairs_end:
.Lmodes: .long 12,0,1,-2
.bss
.balign 8
.Lcold_count: .skip 8
.Linc_count: .skip 8
.Lcold_order: .skip 16
.Lchain: .skip 4096*32
.Lchain2: .skip 4096*32
.text
.globl _start
.type _start,@function
_start:
    lea r12,[rip+.Lpairs]
.Lpair:
    mov rdi,[r12]
    mov rsi,[r12+8]
    call lean_asm_name_eq_structural
    movzx eax,al
    cmp rax,[r12+16]
    jne .Lfail
    mov rdi,[r12]
    mov rsi,[r12+8]
    call lean_name_eq
    movzx eax,al
    cmp rax,[r12+24]
    jne .Lfail
    add r12,32
    lea rax,[rip+.Lpairs_end]
    cmp r12,rax
    jb .Lpair
    # All helper entry points, including encoded Boolean/Nat and scalar cases.
    mov edi,1
    call l_Lean_Name_hash___override
    cmp rax,1723
    jne .Lfail
    lea rdi,[rip+.Lnum]
    call l_Lean_Name_hash___override
    cmp rax,73
    jne .Lfail
    lea rdi,[rip+.Lhashwide]
    mov dword ptr [rdi],1
    mov qword ptr [rip+.Lcold_count],0
    call lean_name_hash_exported
    movabs rdx,0xfedcba9876543249
    cmp rax,rdx
    jne .Lfail
    cmp qword ptr [rip+.Lcold_count],1
    jne .Lfail
    mov edi,1
    call l_Lean_Name_getPrefix___boxed
    cmp rax,1
    jne .Lfail
    mov edi,1
    call l_Lean_Name_getNumParts___boxed
    cmp rax,1
    jne .Lfail
    mov edi,1
    call l_Lean_Name_hasNum___boxed
    cmp rax,1
    jne .Lfail
    lea rdi,[rip+.Lsuffix]
    call l_Lean_Name_getNumParts
    cmp rax,5
    jne .Lfail
    lea rdi,[rip+.Lsuffix]
    call l_Lean_Name_hasNum
    cmp al,1
    jne .Lfail
    lea rdi,[rip+.La]
    call l_Lean_Name_hasNum
    test al,al
    jnz .Lfail
    # A shared, persistent, exclusive and MT source tests every cold drop path.
    xor ebp,ebp
.Lmode:
    lea rax,[rip+.Lmodes]
    mov r13d,[rax+rbp*4]
    lea rbx,[rip+.La]
    lea r12,[rip+.La2]
    mov [rbx],r13d
    mov [r12],r13d
    mov qword ptr [rip+.Lcold_count],0
    mov rdi,rbx
    mov rsi,r12
    call l_Lean_Name_beq___boxed
    cmp rax,3
    jne .Lfail
    mov ecx,r13d
    xor edx,edx
    cmp ecx,1
    jg .Lexpect_shared
    test ecx,ecx
    jz .Lexpect
    mov edx,2
    mov rax,[rip+.Lcold_order]
    cmp rax,r12
    jne .Lfail
    mov rax,[rip+.Lcold_order+8]
    cmp rax,rbx
    jne .Lfail
    jmp .Lexpect
.Lexpect_shared:
    dec ecx
.Lexpect:
    cmp [rbx],ecx
    jne .Lfail
    cmp [r12],ecx
    jne .Lfail
    cmp [rip+.Lcold_count],rdx
    jne .Lfail
    # Exported hash preserves its result across a destructive cold helper.
    mov [rbx],r13d
    mov qword ptr [rip+.Lcold_count],0
    mov rdi,rbx
    call lean_name_hash_exported
    cmp rax,73
    jne .Lfail
    mov ecx,r13d
    cmp ecx,1
    jle .Lhash_rc_expected
    dec ecx
.Lhash_rc_expected:
    cmp [rbx],ecx                       # fake cold helpers preserve memory
    jne .Lfail
    # Boxed traversal helpers consume their argument, including cold paths.
    mov [rbx],r13d
    mov qword ptr [rip+.Lcold_count],0
    mov rdi,rbx
    call l_Lean_Name_getNumParts___boxed
    cmp rax,3
    jne .Lfail
    call .Lcheck_consumed
    mov [rbx],r13d
    mov qword ptr [rip+.Lcold_count],0
    mov rdi,rbx
    call l_Lean_Name_hasNum___boxed
    cmp rax,1
    jne .Lfail
    call .Lcheck_consumed
    # Prefix acquisition uses an increment before consuming the owner.
    mov [rbx],r13d
    mov qword ptr [rip+.Linc_count],0
    mov dword ptr [rip+.Lowner],12
    lea rdi,[rip+.Lowner]
    call l_Lean_Name_getPrefix___boxed
    cmp rax,rbx
    jne .Lfail
    cmp dword ptr [rip+.Lowner],11
    jne .Lfail
    mov ecx,r13d
    xor edx,edx
    test ecx,ecx
    jz .Lprefix_expected
    js .Lprefix_cold
    inc ecx
    jmp .Lprefix_expected
.Lprefix_cold:
    mov edx,1
.Lprefix_expected:
    cmp [rbx],ecx
    jne .Lfail
    cmp [rip+.Linc_count],rdx
    jne .Lfail
    inc ebp
    cmp ebp,4
    jb .Lmode
    # A 4096-part chain exercises iterative traversal and scalar termination.
    lea rbx,[rip+.Lchain]
    lea r14,[rip+.Lchain2]
    mov edi,1
    mov esi,1
    mov ecx,4096
.Lbuild:
    mov qword ptr [rbx],0
    mov byte ptr [rbx+7],1
    mov [rbx+8],rdi
    lea rax,[rip+.Lstr_a]
    mov [rbx+16],rax
    mov qword ptr [rbx+24],73
    mov qword ptr [r14],0
    mov byte ptr [r14+7],1
    mov [r14+8],rsi
    mov [r14+16],rax
    mov qword ptr [r14+24],73
    mov rsi,r14
    mov rdi,rbx
    add rbx,32
    add r14,32
    loop .Lbuild
    mov r12,rdi
    mov r15,rsi
    call lean_asm_name_eq_structural
    cmp al,1
    jne .Lfail
    mov rdi,r12
    mov rsi,r15
    call lean_name_eq
    cmp al,1
    jne .Lfail
    # Difference at the deepest string payload cannot be skipped.
    lea rax,[rip+.Lstr_b]
    mov [rip+.Lchain2+16],rax
    mov rdi,r12
    mov rsi,r15
    call lean_asm_name_eq_structural
    test al,al
    jnz .Lfail
    mov rdi,r12
    mov rsi,r15
    call lean_name_eq
    test al,al
    jnz .Lfail
    mov rdi,r12
    call l_Lean_Name_getNumParts
    cmp rax,8193
    jne .Lfail
    mov rdi,r12
    call l_Lean_Name_hasNum
    test al,al
    jnz .Lfail
    mov rdi,r12
    mov rsi,r12
    call lean_name_eq
    cmp al,1
    jne .Lfail
    xor edi,edi
    jmp .Lexit
.Lfail:
    mov edi,1
.Lexit:
    mov eax,60
    syscall
.size _start,.-_start

# r13d holds the original RC. Fake cold helpers do not alter object storage.
.Lcheck_consumed:
    mov ecx,r13d
    xor edx,edx
    cmp ecx,1
    jg .Lconsumed_shared
    test ecx,ecx
    jz .Lconsumed_expect
    mov edx,1
    jmp .Lconsumed_expect
.Lconsumed_shared:
    dec ecx
.Lconsumed_expect:
    cmp [rbx],ecx
    jne .Lfail
    cmp [rip+.Lcold_count],rdx
    jne .Lfail
    ret

.globl lean_inc_ref_cold
.type lean_inc_ref_cold,@function
lean_inc_ref_cold:
    inc qword ptr [rip+.Linc_count]
    mov rax,-1
    ret
.size lean_inc_ref_cold,.-lean_inc_ref_cold
.globl lean_dec_ref_cold
.type lean_dec_ref_cold,@function
lean_dec_ref_cold:
    mov rax,[rip+.Lcold_count]
    lea rdx,[rip+.Lcold_order]
    mov [rdx+rax*8],rdi
    inc qword ptr [rip+.Lcold_count]
    mov rax,-1
    ret
.size lean_dec_ref_cold,.-lean_dec_ref_cold
.section .note.GNU-stack,"",@progbits
