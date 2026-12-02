# SPDX-License-Identifier: Apache-2.0
# Pure-assembly official-DSO oracle. An optional argument selects forced collisions.
.intel_syntax noprefix
.equ N,16
.section .rodata
.Lrow: .asciz "%u %lu %lu %d %d %d %d\n"
.Lcollision_row: .asciz "%u %u\n"
.Lalpha: .asciz "alpha"
.Lunicode: .asciz "中 λ"
.Lempty: .asciz ""
.Lnul_a: .byte 97,0,98
.Lnul_b: .byte 97,0,99
.Lsuffix: .asciz "suffix"
.Lbig: .asciz "9223372036854775808"
.Lhuge: .asciz "340282366920938463463374607431768211457"
.section .data.rel.ro
.balign 8
.Lops:
.quad lean_name_eq,l_Lean_Name_beq___boxed
.quad l_Lean_Name_hash___override,lean_name_hash_exported
.quad l_Lean_Name_getPrefix,l_Lean_Name_getPrefix___boxed
.quad l_Lean_Name_getNumParts,l_Lean_Name_getNumParts___boxed
.quad l_Lean_Name_hasNum,l_Lean_Name_hasNum___boxed
.Lcollision_pairs: .quad 7,8,9,11,12,14,9,10,5,6
.bss
.balign 8
.Lslots: .skip N*8
.Lordinal: .skip 4
.Lcollision: .skip 4
.Lequality: .skip 8
.La: .skip 8
.Lb: .skip 8
.Lresult: .skip 8
.Lheart: .skip 8
.Lrc_a: .skip 4
.Lrc_b: .skip 4
.text
.macro save slot, target
    call \target@PLT
    mov [rbx+\slot*8],rax
.endm
.macro textname slot, label
    lea rdi,[rip+\label]
    call lean_mk_string@PLT
    mov rsi,rax
    mov edi,1
    save \slot,lean_name_mk_string
.endm
.macro bigname slot,label
    lea rdi,[rip+\label]
    call lean_cstr_to_nat@PLT
    mov rsi,rax
    mov edi,1
    save \slot,lean_name_mk_numeral
.endm
.macro suffix slot,prefix
    lea rdi,[rip+.Lsuffix]
    call lean_mk_string@PLT
    mov rsi,rax
    mov rdi,[rbx+\prefix*8]
    call .Lown
    save \slot,lean_name_mk_string
.endm
.weak lean_asm_name_eq_structural
.globl main
.type main,@function
main:
    push rbx
    push r12
    push r13
    push r14
    push r15
    cmp edi,1
    setg byte ptr [rip+.Lcollision]
    mov rax,lean_name_eq@GOTPCREL[rip]
    cmp edi,2
    jle .Lequality_ready
    mov rax,lean_asm_name_eq_structural@GOTPCREL[rip]
    test rax,rax
    jz .Lerror
.Lequality_ready:
    mov [rip+.Lequality],rax
    call lean_initialize_runtime_module@PLT
    mov edi,1
    mov esi,1
    call initialize_Lean_Data_Name@PLT
    cmp byte ptr [rax+7],0
    jne .Lerror
    mov rdi,rax
    call .Ldrop
    call lean_io_mark_end_initialization@PLT
    lea rbx,[rip+.Lslots]
    xor r12d,r12d
.Lsample:
    mov qword ptr [rbx],1
    textname 1,.Lalpha
    textname 2,.Lalpha
    textname 3,.Lunicode
    textname 4,.Lempty
    lea rdi,[rip+.Lnul_a]
    mov esi,3
    call lean_mk_string_from_bytes@PLT
    mov rsi,rax
    mov edi,1
    save 5,lean_name_mk_string
    lea rdi,[rip+.Lnul_b]
    mov esi,3
    call lean_mk_string_from_bytes@PLT
    mov rsi,rax
    mov edi,1
    save 6,lean_name_mk_string
    lea rsi,[r12*2+1]                     # includes known natural collision at 17
    cmp byte ptr [rip+.Lcollision],0
    je .Lsmall_ready
    mov esi,35                          # natural collision: 17 versus 2^128+1
.Lsmall_ready:
    mov edi,1
    save 7,lean_name_mk_numeral
    mov rsi,-1                           # immediate Nat 2^63-1
    mov edi,1
    save 8,lean_name_mk_numeral
    bigname 9,.Lbig
    bigname 10,.Lbig
    bigname 11,.Lhuge
    suffix 12,9
    suffix 13,10
    suffix 14,11
    mov r15d,r12d
    inc r15d
    shl r15d,5
    mov edi,1
.Lchain:
    mov esi,85
    call lean_name_mk_numeral@PLT
    mov rdi,rax
    dec r15d
    jnz .Lchain
    mov [rbx+15*8],rax
    cmp byte ptr [rip+.Lcollision],0
    jne .Lcollisions
    # Include ordinary shared objects, actual MT objects and persistent graphs.
    mov eax,r12d
    and eax,3
    cmp eax,2
    jb .Lmode_done
    xor r13d,r13d
.Lmark:
    mov rdi,[rbx+r13*8]
    test dil,1
    jnz .Lmarked
    test r12d,1
    jnz .Lpersistent
    call lean_mark_mt@PLT
    jmp .Lmarked
.Lpersistent:
    call lean_mark_persistent@PLT
.Lmarked:
    inc r13d
    cmp r13d,N
    jb .Lmark
.Lmode_done:
    xor r13d,r13d                       # operation
.Loperation:
    xor r14d,r14d                       # first Name
.Lfirst:
    xor r15d,r15d                       # second Name
.Lsecond:
    mov rdi,[rbx+r14*8]
    mov rsi,[rbx+r15*8]
    mov [rip+.La],rdi
    mov [rip+.Lb],rsi
    call .Lrc
    mov [rip+.Lrc_a],eax
    mov rdi,[rip+.Lb]
    call .Lrc
    mov [rip+.Lrc_b],eax
    # Take owned arguments for consuming exports; unboxed entry points borrow.
    mov rdi,[rip+.La]
    test r13d,1
    jz .Largs_owned
    call .Lown
    cmp r13d,1
    jne .Largs_owned
    mov rdi,[rip+.Lb]
    call .Lown
.Largs_owned:
    call _ZN4lean18get_num_heartbeatsEv@PLT
    mov [rip+.Lheart],rax
    mov rdi,[rip+.La]
    mov rsi,[rip+.Lb]
    lea rax,[rip+.Lops]
    call [rax+r13*8]
    cmp r13d,0
    je .Lbool
    cmp r13d,8
    jne .Lvalue
.Lbool:
    movzx eax,al
.Lvalue:
    mov [rip+.Lresult],rax
    cmp r13d,4
    je .Lprefix
    cmp r13d,5
    jne .Lvalue_ready
.Lprefix:
    mov rdi,[rip+.La]
    mov edx,1
    test dil,1
    jnz .Lprefix_expected
    mov rdx,[rdi+8]
.Lprefix_expected:
    cmp rax,rdx
    sete dl
    movzx edx,dl
    mov [rip+.Lresult],rdx
    mov rdi,rax
    call .Ldrop
.Lvalue_ready:
    call _ZN4lean18get_num_heartbeatsEv@PLT
    sub rax,[rip+.Lheart]
    mov [rip+.Lheart],rax
    mov rdi,[rip+.La]
    call .Lrc
    mov r8d,eax
    sub rsp,16
    mov rdi,[rip+.Lb]
    call .Lrc
    mov [rsp],eax
    mov r9d,[rip+.Lrc_b]
    mov ecx,[rip+.Lrc_a]
    mov rdx,[rip+.Lheart]
    mov rsi,[rip+.Lresult]
    mov eax,[rip+.Lordinal]
    mov edi,eax
    inc dword ptr [rip+.Lordinal]
    # printf needs format, ordinal, result, heartbeat, a-before, a-after,
    # b-before and b-after, with its last two arguments on the stack.
    mov [rsp+8],eax                      # temporarily preserve ordinal
    mov eax,r9d
    mov r9d,r8d
    mov r8d,ecx
    mov rcx,rdx
    mov rdx,rsi
    mov esi,edi
    mov edi,eax
    mov eax,[rsp]
    mov [rsp],edi
    mov [rsp+8],eax
    lea rdi,[rip+.Lrow]
    xor eax,eax
    call printf@PLT
    add rsp,16
    inc r15d
    cmp r13d,2
    jae .Lsecond_done
    cmp r15d,N
    jb .Lsecond
.Lsecond_done:
    inc r14d
    cmp r14d,N
    jb .Lfirst
    inc r13d
    cmp r13d,10
    jb .Loperation
    xor r13d,r13d
.Lcleanup:
    mov rdi,[rbx+r13*8]
    call .Ldrop
    inc r13d
    cmp r13d,N
    jb .Lcleanup
    inc r12d
    cmp r12d,32
    jb .Lsample
    xor eax,eax
    jmp .Lreturn
.Lcollisions:
    mov rdi,[rbx+7*8]
    mov rsi,[rbx+11*8]
    mov rax,[rdi+24]
    cmp rax,[rsi+24]
    jne .Lerror                         # constructors naturally produced collision
    call [rip+.Lequality]
    movzx edx,al
    xor esi,esi
    lea rdi,[rip+.Lcollision_row]
    xor eax,eax
    call printf@PLT
    xor r13d,r13d
.Lcollision_case:
    lea rax,[rip+.Lcollision_pairs]
    mov rcx,[rax+r13*8]
    mov rdx,[rax+r13*8+8]
    mov rdi,[rbx+rcx*8]
    mov rsi,[rbx+rdx*8]
    mov rax,[rdi+24]
    mov [rsi+24],rax                     # controlled root-hash collision
    call [rip+.Lequality]
    movzx edx,al
    mov esi,r13d
    shr esi,1
    inc esi
    lea rdi,[rip+.Lcollision_row]
    xor eax,eax
    call printf@PLT
    add r13d,2
    cmp r13d,10
    jb .Lcollision_case
    xor eax,eax
    jmp .Lreturn
.Lerror:
    mov eax,1
.Lreturn:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.size main,.-main
.Lrc:
    xor eax,eax
    test dil,1
    jnz .Lrc_done
    mov eax,[rdi]
.Lrc_done:
    ret
.Lown:
    test dil,1
    jnz .Lown_done
    cmp dword ptr [rdi],0
    je .Lown_done
    jl lean_inc_ref_cold@PLT
    inc dword ptr [rdi]
.Lown_done:
    ret
.Ldrop:
    test dil,1
    jnz .Ldrop_done
    cmp dword ptr [rdi],1
    jg .Ldrop_shared
    cmp dword ptr [rdi],0
    jne lean_dec_ref_cold@PLT
.Ldrop_done:
    ret
.Ldrop_shared:
    dec dword ptr [rdi]
    ret
.section .note.GNU-stack,"",@progbits
