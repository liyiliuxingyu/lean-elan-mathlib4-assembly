# SPDX-License-Identifier: Apache-2.0
# No Lean runtime, libc, allocation or GMP calls in this regression.
.intel_syntax noprefix
.macro nat label,limbs,count
.balign 8
\label:
.long 0,0,\count,\count
.quad \limbs
.endm
.data
nat .Ln63,.Lb63,1
nat .Ln63copy,.Lb63copy,1
nat .Ln64minus,.Lb64minus,1
nat .Ln64,.Lb64,2
nat .Ln64plus,.Lb64plus,2
nat .Ln128minus,.Lb128minus,2
nat .Ln128,.Lb128,3
nat .Llong,.Llonglimbs,256
nat .Llongcopy,.Llonglimbscopy,256
nat .Llongdiff,.Llonglimbsdiff,256
nat .Llonghigh,.Llonglimbshigh,256
.Lb63: .quad 0x8000000000000000
.Lb63copy: .quad 0x8000000000000000
.Lb64minus: .quad -1
.Lb64: .quad 0,1
.Lb64plus: .quad 1,1
.Lb128minus: .quad -1,-1
.Lb128: .quad 0,0,1
.Llonglimbs: .quad 7; .fill 254,8,0; .quad 1
.Llonglimbscopy: .quad 7; .fill 254,8,0; .quad 1
.Llonglimbsdiff: .quad 8; .fill 254,8,0; .quad 1
.Llonglimbshigh: .quad 0; .fill 254,8,0; .quad 2
.section .data.rel.ro
.balign 8
# Encoded Nat and independently known numeric rank (equal values share rank).
.Lvalues:
.quad 1,0,3,1,-1,2,.Ln63,3,.Ln63copy,3,.Ln64minus,4
.quad .Ln64,5,.Ln64plus,6,.Ln128minus,7,.Ln128,8
.quad .Llong,9,.Llongcopy,9,.Llongdiff,10,.Llonghigh,11
.equ COUNT,14
# Function, relation (eq/le/lt/ne), consumes inputs, big-only contract.
.Lops:
.quad lean_nat_eq,0,0,0
.quad lean_nat_le,1,0,0
.quad lean_nat_lt,2,0,0
.quad lean_nat_ne,3,0,0
.quad lean_nat_dec_eq,0,0,0
.quad lean_nat_dec_le,1,0,0
.quad lean_nat_dec_lt,2,0,0
.quad lean_nat_big_eq,0,0,1
.quad lean_nat_big_le,1,0,1
.quad lean_nat_big_lt,2,0,1
.quad l_instDecidableEqNat,0,0,0
.quad l_Nat_beq___boxed,0,1,0
.quad l_Nat_decEq___boxed,0,1,0
.quad l_Nat_ble___boxed,1,1,0
.quad l_Nat_decLe___boxed,1,1,0
.quad l_Nat_decLt___boxed,2,1,0
.quad l_instDecidableEqNat___boxed,0,1,0
.Lops_end:
.Lmodes: .long 12,0,1,-2
.bss
.balign 8
.La: .skip 8
.Lb: .skip 8
.Lexpected: .skip 8
.Lcold: .skip 8
.Lcount: .skip 8
.Lorder: .skip 16
.text
.globl _start
.type _start,@function
_start:
    lea r12,[rip+.Lops]
.Loperation:
    xor r13d,r13d
.Lfirst:
    xor r14d,r14d
.Lsecond:
    xor r15d,r15d
.Lmode:
    lea rax,[rip+.Lvalues]
    mov ecx,r13d
    shl ecx,4
    mov rdi,[rax+rcx]
    mov rdx,[rax+rcx+8]
    mov ecx,r14d
    shl ecx,4
    mov rsi,[rax+rcx]
    mov rcx,[rax+rcx+8]
    mov [rip+.La],rdi
    mov [rip+.Lb],rsi
    cmp qword ptr [r12+24],0
    je .Ldomain_ok
    mov rax,rdi
    and rax,rsi
    test al,1
    jnz .Lnext_mode                    # big helpers need at least one heap input
.Ldomain_ok:
    lea rax,[rip+.Lmodes]
    mov ebp,[rax+r15*4]
    # An exclusive object cannot represent two owned aliases at once.
    cmp qword ptr [r12+16],0
    je .Lalias_ok
    cmp rdi,rsi
    jne .Lalias_ok
    test dil,1
    jnz .Lalias_ok
    cmp ebp,1
    je .Lnext_mode
.Lalias_ok:
    test dil,1
    jnz .Lset_second
    mov [rdi],ebp
.Lset_second:
    test sil,1
    jnz .Lset_done
    mov [rsi],ebp
.Lset_done:
    cmp rdx,rcx
    mov eax,[r12+8]
    je .Lsame_rank
    jb .Llower_rank
    cmp eax,3
    sete al
    jmp .Lboolean_ready
.Lsame_rank:
    cmp eax,2
    setb al                           # equality and <= are true
    jmp .Lboolean_ready
.Llower_rank:
    test eax,eax
    setne al                          # <=, <, != are true
.Lboolean_ready:
    movzx eax,al
    cmp qword ptr [r12+16],0
    je .Lexpected_ready
    lea rax,[rax*2+1]
.Lexpected_ready:
    mov [rip+.Lexpected],rax
    mov qword ptr [rip+.Lcold],0
    inc qword ptr [rip+.Lcount]
    call [r12]
    cmp qword ptr [r12+16],0
    jne .Lfull_result
    movzx eax,al
.Lfull_result:
    cmp rax,[rip+.Lexpected]
    jne .Lfail
    mov rdi,[rip+.La]
    mov rsi,[rip+.Lb]
    xor ebx,ebx
    mov ecx,ebp
    cmp qword ptr [r12+16],0
    je .Lcheck_first
    cmp ecx,1
    jg .Lshared
    test ecx,ecx
    jz .Lcheck_first
    # Cold calls occur for each heap argument, second then first.
    test sil,1
    jnz .Lcold_first
    lea rax,[rip+.Lorder]
    cmp [rax+rbx*8],rsi
    jne .Lfail
    inc ebx
.Lcold_first:
    test dil,1
    jnz .Lcheck_first
    lea rax,[rip+.Lorder]
    cmp [rax+rbx*8],rdi
    jne .Lfail
    inc ebx
    jmp .Lcheck_first
.Lshared:
    dec ecx
    cmp rdi,rsi
    jne .Lcheck_first
    dec ecx                           # same object has two owned arguments
.Lcheck_first:
    test dil,1
    jnz .Lcheck_second
    cmp [rdi],ecx
    jne .Lfail
.Lcheck_second:
    test sil,1
    jnz .Lcheck_cold
    cmp [rsi],ecx
    jne .Lfail
.Lcheck_cold:
    cmp [rip+.Lcold],rbx
    jne .Lfail
.Lnext_mode:
    inc r15d
    cmp r15d,4
    jb .Lmode
    inc r14d
    cmp r14d,COUNT
    jb .Lsecond
    inc r13d
    cmp r13d,COUNT
    jb .Lfirst
    add r12,32
    lea rax,[rip+.Lops_end]
    cmp r12,rax
    jb .Loperation
    cmp qword ptr [rip+.Lcount],13154
    jne .Lfail
    xor edi,edi
    jmp .Lexit
.Lfail:
    mov edi,1
.Lexit:
    mov eax,60
    syscall
.size _start,.-_start
.globl lean_dec_ref_cold
.type lean_dec_ref_cold,@function
lean_dec_ref_cold:
    mov rax,rsp
    and eax,15
    cmp eax,8
    jne .Lfail
    mov rax,[rip+.Lcold]
    lea rdx,[rip+.Lorder]
    mov [rdx+rax*8],rdi
    inc qword ptr [rip+.Lcold]
    mov rax,-1                         # a cold release can clobber result registers
    mov rcx,-1
    ret
.size lean_dec_ref_cold,.-lean_dec_ref_cold
.section .note.GNU-stack,"",@progbits
