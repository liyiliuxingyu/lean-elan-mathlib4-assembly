# SPDX-License-Identifier: Apache-2.0
# Linux x86-64, Lean v4.19.0 (64-bit GMP layout). Borrow canonical Nats.
# Both MPZ objects and their separate limb arrays use standalone-memory.s.
.intel_syntax noprefix
.text

.macro begin name
.globl \name
.type \name,@function
\name:
.endm
.macro end name
.size \name,.-\name
.endm

# Allocate raw storage for EDI limbs. Both GMP size fields are signed ints.
.Ldigits:
    test edi,edi
    jle lean_internal_panic_out_of_memory
    shl rdi,3
    jmp lean_alloc_object

# RDI = owned limb storage, ESI = normalized size, EDX = allocated capacity.
# Only a result too large for an immediate incurs a small-object heartbeat.
.Lheap:
    xor ecx,ecx
.Lconditional_heap:
    push rbx
    push r12
    push r13
    mov rbx,rdi
    mov r12d,esi
    mov r13d,edx
    test ecx,ecx
    jnz .Lscratch
    call lean_inc_heartbeat
.Lscratch:
    mov edi,24
    call lean_alloc_object
    movabs rcx,0xfa00001800000001   # LeanMPZ, other=0, cs_sz=24, rc=1
    mov [rax],rcx
    mov [rax+8],r13d
    mov [rax+12],r12d
    mov [rax+16],rbx
    pop r13
    pop r12
    pop rbx
    ret

begin lean_unsigned_to_nat
    mov edi,edi
    lea rax,[rdi+rdi+1]
    ret
end lean_unsigned_to_nat

# usize and uint64_t are identical on this target. Even the exported big
# conversions accept the entire input range, including small values.
begin lean_big_uint64_to_nat
    mov rax,rdi
    xor edx,edx
    jmp .Lfrom128
end lean_big_uint64_to_nat
.macro alias name,target
.globl \name
.set \name,\target
.endm
alias lean_big_usize_to_nat,lean_big_uint64_to_nat
alias lean_usize_to_nat,lean_big_uint64_to_nat
alias lean_uint64_to_nat,lean_big_uint64_to_nat

begin lean_nat_overflow_mul
    mov rax,rdi
    mul rsi
.Lfrom128:
    test rdx,rdx
    jne .Ltwo
    test rax,rax
    js .Lone
    lea rax,[rax+rax+1]
    ret
.Lone:
    push rax
    mov edi,8
    call lean_alloc_object
    pop rcx
    mov [rax],rcx
    mov esi,1
    jmp .Lwrap
.Ltwo:
    sub rsp,24
    mov [rsp],rax
    mov [rsp+8],rdx
    mov edi,16
    call lean_alloc_object
    movdqu xmm0,[rsp]
    movdqu [rax],xmm0
    add rsp,24
    mov esi,2
.Lwrap:
    mov rdi,rax
    mov edx,esi
    jmp .Lheap
end lean_nat_overflow_mul

begin lean_nat_succ
    mov esi,3
    jmp lean_nat_add
end lean_nat_succ
alias lean_nat_big_succ,lean_nat_succ

begin lean_nat_pred
    mov esi,3
    jmp lean_nat_sub
end lean_nat_pred

# Scalar fast paths correspond to the lean.h inline definitions.
.macro scalar_pair name,bigname
begin lean_nat_\name
    mov eax,edi
    and eax,esi
    test al,1
    jz lean_nat_big_\bigname
.endm

scalar_pair add,add
    shr rdi,1
    shr rsi,1
    add rdi,rsi
    jmp lean_big_usize_to_nat
end lean_nat_add

scalar_pair sub,sub
    mov eax,1
    sub rdi,rsi
    jb .Lsmall_zero
    lea rax,[rdi+1]
.Lsmall_zero:
    ret
end lean_nat_sub

scalar_pair mul,mul
    shr rdi,1
    shr rsi,1
    jmp lean_nat_overflow_mul
end lean_nat_mul

scalar_pair div,div
    shr rsi,1
    jz .Ldiv_zero
    mov rax,rdi
    shr rax,1
    xor edx,edx
    div rsi
    lea rax,[rax+rax+1]
    ret
.Ldiv_zero:
    mov eax,1
    ret
end lean_nat_div

scalar_pair mod,mod
    mov rax,rdi
    shr rsi,1
    jz .Lmod_zero
    shr rax,1
    xor edx,edx
    div rsi
    lea rax,[rdx+rdx+1]
.Lmod_zero:
    ret
end lean_nat_mod

scalar_pair land,land
    mov rax,rdi
    and rax,rsi
    ret
end lean_nat_land

scalar_pair lor,lor
    mov rax,rdi
    or rax,rsi
    ret
end lean_nat_lor

scalar_pair lxor,xor
    mov rax,rdi
    xor rax,rsi
    inc rax
    ret
end lean_nat_lxor

begin lean_nat_log2
    test dil,1
    jz .Llog_mpz
    # The tag bit gives a defined BSR input even for Nat.zero.
    bsr rax,rdi
    cmp rax,1
    adc rax,-1
    lea rax,[rax+rax+1]
    ret
.Llog_mpz:
    mov ecx,[rdi+12]
    dec ecx
    mov rdx,[rdi+16]
    bsr rax,[rdx+rcx*8]
    shl rcx,6
    add rax,rcx
    lea rax,[rax+rax+1]
    ret
end lean_nat_log2

.macro big name,op
begin lean_nat_big_\name
    mov edx,\op
    jmp .Lbinary
end lean_nat_big_\name
.endm
.equ ADD_OP,0
.equ SUB_OP,1
.equ MUL_OP,2
.equ AND_OP,3
.equ OR_OP,4
.equ XOR_OP,5
.equ DIV_OP,6
.equ MOD_OP,7
.equ SHL_OP,8
.equ SHR_OP,9
big add,ADD_OP
big sub,SUB_OP
big mul,MUL_OP
big land,AND_OP
big lor,OR_OP
big xor,XOR_OP

begin lean_nat_big_div
    test dil,1
    jnz .Ldiv_zero
    cmp rsi,1
    je .Ldiv_zero
    mov edx,DIV_OP
    jmp .Lbinary
end lean_nat_big_div

begin lean_nat_big_mod
    mov rax,rdi
    test dil,1
    jnz .Lmod_zero
    cmp rsi,1
    jne .Lnonzero
    # n % 0 returns the very same object with one additional reference.
    push rdi
    call lean_inc
    pop rax
    ret
.Lnonzero:
    mov edx,MOD_OP
    jmp .Lbinary
end lean_nat_big_mod

.section .rodata
.Lshiftl_error: .asciz "Nat.shiftl exponent is too big"
.Lshiftr_error: .asciz "Nat.shiftr exponent is too big"
.Lpow_error: .asciz "Nat.pow exponent is too big"
.text
begin lean_nat_shiftl
    cmp rdi,1
    je .Ldiv_zero
    test sil,1
    jz .Lbad_left
    mov rax,rsi
    shr rax,33
    jnz .Lbad_left
    mov edx,SHL_OP
    jmp .Lbinary
.Lbad_left:
    lea rdi,[rip+.Lshiftl_error]
    jmp lean_internal_panic
end lean_nat_shiftl

begin lean_nat_shiftr
    test sil,1
    jz .Ldiv_zero
    mov rax,rsi
    shr rax,33
    jnz .Llarge_right
    mov edx,SHR_OP
    jmp .Lbinary
.Llarge_right:
    push rsi
    call lean_nat_log2
    pop rsi
    cmp rax,rsi
    jb .Ldiv_zero
    lea rdi,[rip+.Lshiftr_error]
    jmp lean_internal_panic
end lean_nat_shiftr

# Temporary products and remainders are analogous to internal mpz values.
# Only materializing the final heap Nat charges a Lean heartbeat.
.Ltemporary:
    mov ecx,1
    jmp .Lcompute
.Lfinish:
    test dil,1
    jnz .Lno_charge
    push rdi
    call lean_inc_heartbeat
    pop rdi
.Lno_charge:
    mov rax,rdi
    ret

# Left-to-right square and multiply. R12 borrows the base, R13 owns the
# accumulated product. The exponent must fit the fixed runtime's unsigned.
begin lean_nat_pow
    test sil,1
    jz .Lbad_power
    shr rsi,1
    mov eax,esi
    cmp rax,rsi
    jne .Lbad_power
    test esi,esi
    jz .Lone_power
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r12,rdi
    mov r13d,3
    mov ebx,esi
    bsr r14d,ebx
.Lpower_bit:
    mov rdi,r13
    mov rsi,r13
    mov edx,MUL_OP
    call .Ltemporary
    mov r15,rax
    mov rdi,r13
    call .Ldrop
    mov r13,r15
    bt ebx,r14d
    jnc .Lpower_next
    mov rdi,r13
    mov rsi,r12
    mov edx,MUL_OP
    call .Ltemporary
    mov r15,rax
    mov rdi,r13
    call .Ldrop
    mov r13,r15
.Lpower_next:
    dec r14d
    jns .Lpower_bit
    mov rdi,r13
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    jmp .Lfinish
.Lone_power:
    mov eax,3
    ret
.Lbad_power:
    lea rdi,[rip+.Lpow_error]
    jmp lean_internal_panic
end lean_nat_pow

# Euclidean algorithm. Copy input magnitudes once to obtain two owned
# accumulators. The eventual result must not alias either borrowed Nat.
begin lean_nat_gcd
    push rbx
    push r12
    push r13
    mov r13,rsi
    mov esi,3
    mov edx,MUL_OP
    call .Ltemporary
    mov r12,rax
    mov rdi,r13
    mov esi,3
    mov edx,MUL_OP
    call .Ltemporary
    mov r13,rax
.Lgcd_loop:
    cmp r13,1
    je .Lgcd_done
    mov rdi,r12
    mov rsi,r13
    mov edx,MOD_OP
    call .Ltemporary
    mov rbx,rax
    mov rdi,r12
    call .Ldrop
    mov r12,r13
    mov r13,rbx
    jmp .Lgcd_loop
.Lgcd_done:
    mov rdi,r12
    pop r13
    pop r12
    pop rbx
    jmp .Lfinish
end lean_nat_gcd

# A scalar operand becomes a local one-limb view. Heap operands are
# read in place. No temporary storage on the stack grows with the input.
.macro view arg,ptr,len,offset
    test \arg,1
    jz .Lmpz\@
    shr \arg,1
    mov [rsp+\offset],\arg
    lea \ptr,[rsp+\offset]
    mov \len,1
    jmp .Lready\@
.Lmpz\@:
    mov \len,[\arg+12]
    mov \ptr,[\arg+16]
.Lready\@:
.endm
.Lbinary:
    xor ecx,ecx
.Lcompute:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,32
    mov [rsp+16],ecx
    mov ebx,edx
    view rdi,r12,r14d,0
    cmp ebx,SHL_OP
    jae .Lshift
    view rsi,r13,r15d,8
    cmp ebx,DIV_OP
    jae .Ldivide
    cmp r14d,r15d
    jae .Lordered
    cmp ebx,SUB_OP
    je .Lzero
    xchg r12,r13
    xchg r14d,r15d
.Lordered:
    cmp ebx,SUB_OP
    je .Lsubtract
    cmp ebx,MUL_OP
    je .Lmultiply
    cmp ebx,ADD_OP
    jne .Lbits
    lea edi,[r14+1]
    call .Ldigits
    lea edx,[r14+1]
    jmp .Ladd

.Lsubtract:
    # Check equality and negative differences before allocating.
    cmp r14d,r15d
    jne .Lpositive
    mov ecx,r14d
.Lcompare:
    dec ecx
    mov rax,[r12+rcx*8]
    cmp rax,[r13+rcx*8]
    jb .Lzero
    ja .Lpositive
    test ecx,ecx
    jnz .Lcompare
    jmp .Lzero
.Lpositive:
    mov edi,r14d
    call .Ldigits
    mov edx,r14d

# DEC, INC and JRCXZ leave CF intact between consecutive ADC/SBB steps.
# RDI is the new storage, EDX capacity, ESI effective length.
.macro chain insn
    mov rdi,rax
    mov esi,r14d
    xor r8d,r8d
    mov ecx,r15d
    sub r14d,r15d                  # CF=0, remaining high limb count
.Lboth\@:
    mov rax,[r12+r8*8]
    \insn rax,[r13+r8*8]
    mov [rdi+r8*8],rax
    inc r8
    dec ecx
    jnz .Lboth\@
    mov ecx,r14d
    jrcxz .Ldone\@
.Ltail\@:
    mov rax,[r12+r8*8]
    \insn rax,0
    mov [rdi+r8*8],rax
    inc r8
    dec ecx
    jnz .Ltail\@
.Ldone\@:
.endm
    chain sbb
    jmp .Lnormalize
.Ladd:
    chain adc
    jnc .Lwrap_big
    mov qword ptr [rdi+rsi*8],1
    inc esi
    jmp .Lwrap_big

.Lmultiply:
    cmp r14d,1
    jne .Lcheck_second
    cmp qword ptr [r12],0
    je .Lzero
.Lcheck_second:
    cmp r15d,1
    jne .Lproduct
    cmp qword ptr [r13],0
    je .Lzero
.Lproduct:
    lea edi,[r14+r15]
    call .Ldigits
    mov r8,rax
    mov rdi,rax
    lea ecx,[r14+r15]
    xor eax,eax
    rep stosq
    xor r10d,r10d
.Lrow:
    lea rdi,[r8+r10*8]
    mov r11,[r13+r10*8]
    xor r9d,r9d
    xor ecx,ecx
.Lcolumn:
    # One 128-bit product plus one digit and one carry fits in 128 bits.
    mov rax,[r12+rcx*8]
    mul r11
    add rax,r9
    adc rdx,0
    add rax,[rdi+rcx*8]
    adc rdx,0
    mov [rdi+rcx*8],rax
    mov r9,rdx
    inc ecx
    cmp ecx,r14d
    jb .Lcolumn
    mov [rdi+rcx*8],r9
    inc r10d
    cmp r10d,r15d
    jb .Lrow
    mov rdi,r8
    lea esi,[r14+r15]
    mov edx,esi
    jmp .Lnormalize

.Lshift:
    shr rsi,1
    mov r13d,esi
    and r13d,63
    mov r15d,esi
    shr r15d,6
    cmp ebx,SHR_OP
    je .Lshift_right
    lea edi,[r14+r15+1]
    call .Ldigits
    mov rdi,rax
    mov r8,rax
    xor eax,eax
    mov ecx,r15d
    rep stosq
    mov ecx,r13d
    xor r9d,r9d
    xor edx,edx
.Lleft_limb:
    mov rax,[r12+rdx*8]
    mov r10,rax
    shld rax,r9,cl
    mov [rdi+rdx*8],rax
    mov r9,r10
    inc edx
    cmp edx,r14d
    jb .Lleft_limb
    xor eax,eax
    shld rax,r9,cl
    mov [rdi+rdx*8],rax
    mov rdi,r8
    lea esi,[r14+r15+1]
    mov edx,esi
    jmp .Lnormalize
.Lshift_right:
    sub r14d,r15d
    jbe .Lzero
    lea r12,[r12+r15*8]
    mov edi,r14d
    call .Ldigits
    mov rdi,rax
    mov ecx,r13d
    xor r9d,r9d
    mov edx,r14d
.Lright_limb:
    dec edx
    mov rax,[r12+rdx*8]
    mov r10,rax
    shrd rax,r9,cl
    mov [rdi+rdx*8],rax
    mov r9,r10
    test edx,edx
    jnz .Lright_limb
    mov esi,r14d
    mov edx,esi
    jmp .Lnormalize

.Ldivide:
    cmp r14d,r15d
    jae .Lquotient
    cmp ebx,DIV_OP
    je .Lzero
    # When the divisor is longer, a nonzero MPZ remainder is a fresh copy.
    mov edi,r14d
    call .Ldigits
    mov rdi,rax
    mov rsi,r12
    mov ecx,r14d
    rep movsq
    mov rdi,rax
    mov esi,r14d
    mov edx,r14d
    jmp .Lnormalize

.Lquotient:
    sub r14d,r15d
    inc r14d                       # n - m + 1 potential quotient limbs
    xor r8d,r8d
    cmp ebx,MOD_OP
    je .Ldivisor
    mov edi,r14d
    call .Ldigits
    mov r8,rax
    mov rdi,rax
    mov ecx,r14d
    xor eax,eax
    rep stosq
.Ldivisor:
    cmp r15d,1
    jne .Llong_division
    # For a single-limb divisor the previous remainder is the high
    # half of each 128-bit dividend. It is strictly less than the divisor.
    mov ecx,r14d
    xor edx,edx
.Lsingle_div:
    dec ecx
    mov rax,[r12+rcx*8]
    div qword ptr [r13]
    test r8,r8
    jz .Lskip_digit
    mov [r8+rcx*8],rax
.Lskip_digit:
    test ecx,ecx
    jnz .Lsingle_div
    test r8,r8
    jnz .Lhave_quotient
    test rdx,rdx
    js .Lheap_remainder
    lea rax,[rdx+rdx+1]
    jmp .Lreturn
.Lheap_remainder:
    mov rbx,rdx
    mov edi,8
    call lean_alloc_object
    mov [rax],rbx
    mov rdi,rax
    mov esi,1
    mov edx,1
    jmp .Lwrap_big

.Llong_division:
    # Restoring binary division. Start with the m-1 leading limbs, then
    # feed in bits from high to low. Before each step 0 <= rem < divisor,
    # so one subtraction suffices even if the shift generates an extra bit.
    mov rbx,r8
    mov edi,r15d
    call .Ldigits
    mov r11,rax                    # m temporary remainder limbs
    mov rdi,rax
    lea rsi,[r12+r14*8]
    lea ecx,[r15-1]
    rep movsq
    mov qword ptr [rdi],0
    mov r10,r14
    shl r10,6
.Ldiv_bit:
    dec r10
    xor esi,esi
    mov ecx,r15d
    bt [r12],r10
.Lrem_shift:
    rcl qword ptr [r11+rsi*8],1
    inc rsi
    dec ecx
    jnz .Lrem_shift
    jc .Lrem_sub
    mov ecx,r15d
.Lrem_compare:
    dec ecx
    mov rax,[r11+rcx*8]
    cmp rax,[r13+rcx*8]
    jb .Lnext_bit
    ja .Lrem_sub
    test ecx,ecx
    jnz .Lrem_compare
.Lrem_sub:
    mov ecx,r15d
    xor esi,esi
.Lrem_borrow:
    mov rax,[r13+rsi*8]
    sbb [r11+rsi*8],rax
    inc rsi
    dec ecx
    jnz .Lrem_borrow
    test rbx,rbx
    jz .Lnext_bit
    bts [rbx],r10
.Lnext_bit:
    test r10,r10
    jnz .Ldiv_bit
    mov rdi,r11
    mov esi,r15d
    mov edx,r15d
    test rbx,rbx
    jz .Lnormalize
    call asm_free_object
    mov r8,rbx
.Lhave_quotient:
    mov rdi,r8
    mov esi,r14d
    mov edx,r14d
    jmp .Lnormalize

.Lbits:
    cmp ebx,AND_OP
    cmove r14d,r15d                # AND discards all non-overlapping digits
    mov edi,r14d
    call .Ldigits
    mov rdi,rax
    mov esi,r14d
    mov edx,r14d
    xor ecx,ecx
    cmp ebx,AND_OP
    je .Land
    cmp ebx,OR_OP
    je .Lor
.macro bit_loop op
.L\op:
    mov rax,[r12+rcx*8]
    \op rax,[r13+rcx*8]
    mov [rdi+rcx*8],rax
    inc ecx
    cmp ecx,r15d
    jb .L\op
    jmp .Lcopy_tail
.endm
    bit_loop xor
    bit_loop or
    bit_loop and
.Lcopy_tail:
    cmp ecx,r14d
    jae .Lnormalize
    mov rax,[r12+rcx*8]
    mov [rdi+rcx*8],rax
    inc ecx
    jmp .Lcopy_tail

.Lnormalize:
    cmp esi,1
    je .Lsingle
    cmp qword ptr [rdi+rsi*8-8],0
    jne .Lwrap_big
    dec esi
    jmp .Lnormalize
.Lsingle:
    mov rbx,[rdi]
    test rbx,rbx
    js .Lwrap_big
    call asm_free_object
    lea rax,[rbx+rbx+1]
    jmp .Lreturn
.Lwrap_big:
    mov ecx,[rsp+16]
    call .Lconditional_heap
    jmp .Lreturn
.Lzero:
    mov eax,1
.Lreturn:
    add rsp,32
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

# Boxed adapters own their inputs. Release the right one first, including
# when both arguments point at the same object with two owned references.
.Ldrop:
    test dil,1
    jnz .Ldrop_done
    mov eax,[rdi]
    cmp eax,1
    jg .Lshared
    test eax,eax
    jne lean_dec_ref_cold
.Ldrop_done:
    ret
.Lshared:
    dec dword ptr [rdi]
    ret

.macro boxed name,target,arity=2
begin l_Nat_\name\()___boxed
    push rbx
    push r12
    push r13
    mov r12,rdi
    mov r13,rsi
    call lean_nat_\target
    mov rbx,rax
.if \arity == 2
    mov rdi,r13
    call .Ldrop
.endif
    mov rdi,r12
    call .Ldrop
    mov rax,rbx
    pop r13
    pop r12
    pop rbx
    ret
end l_Nat_\name\()___boxed
.endm
boxed add,add
boxed sub,sub
boxed mul,mul
boxed div,div
boxed mod,mod
boxed pred,pred,1
boxed log2,log2,1
boxed gcd,gcd
boxed pow,pow
boxed shiftLeft,shiftl
boxed shiftRight,shiftr
boxed land,land
boxed lor,lor
boxed xor,lxor

.section .note.GNU-stack,"",@progbits
