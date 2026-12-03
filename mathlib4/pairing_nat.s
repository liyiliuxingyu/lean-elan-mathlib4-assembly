# SPDX-License-Identifier: Apache-2.0
# Nat.pair and Nat.unpair, Mathlib/Data/Nat/Pairing.lean (v4.19.0).
# Big natural: limb count followed by little-endian qwords in radix 10^8.
# Count zero is canonical zero. The caller sizes the workspace from the inputs.
.intel_syntax noprefix
.equ RADIX, 100000000
.equ ROOT_RADIX, 10000
.text

# rdi = dest; rsi = src; rdx = multiplier; rcx = addend (initial carry).
# Multipliers in this module are <= 2*RADIX. dest may alias src.
.type scale_add,@function
scale_add:
    mov r8, [rsi]
    mov r9, rdx
    mov r10d, RADIX
    xor r11d, r11d
.Lscale:
    cmp r11, r8
    je .Lscale_tail
    mov rax, [rsi+r11*8+8]
    imul rax, r9
    add rax, rcx
    xor edx, edx
    div r10
    mov [rdi+r11*8+8], rdx
    mov rcx, rax
    inc r11
    jmp .Lscale
.Lscale_tail:
    test rcx, rcx
    jz .Lscale_done
    mov rax, rcx
    xor edx, edx
    div r10
    mov [rdi+r11*8+8], rdx
    mov rcx, rax
    inc r11
    jmp .Lscale_tail
.Lscale_done:
    mov [rdi], r11
    ret

# Return -1, 0 or 1 for the ordering of rdi and rsi.
.type compare,@function
compare:
    mov rcx, [rdi]
    cmp rcx, [rsi]
    jne .Lordered
.Lcmp:
    test rcx, rcx
    jz .Lequal
    mov rax, [rdi+rcx*8]
    cmp rax, [rsi+rcx*8]
    jne .Lordered
    dec rcx
    jmp .Lcmp
.Lordered:
    sbb eax, eax
    or eax, 1
    ret
.Lequal:
    xor eax, eax
    ret

# Normalize trailing high zero limbs in rdi.
.type trim,@function
trim:
    mov rcx, [rdi]
.Ltrim:
    test rcx, rcx
    jz .Ltrim_done
    cmp qword ptr [rdi+rcx*8], 0
    jne .Ltrim_done
    dec rcx
    jmp .Ltrim
.Ltrim_done:
    mov [rdi], rcx
    ret

# Add rsi to rdi in place.
.type add_nat,@function
add_nat:
    mov r8, [rdi]
    mov r9, [rsi]
    mov r10, r9
    cmp r8, r9
    cmova r10, r8
    xor ecx, ecx
    xor edx, edx
.Ladd:
    cmp rcx, r10
    je .Ladd_tail
    xor eax, eax
    cmp rcx, r8
    jae .Ladd_rhs
    mov rax, [rdi+rcx*8+8]
.Ladd_rhs:
    cmp rcx, r9
    jae .Ladd_carry
    add rax, [rsi+rcx*8+8]
.Ladd_carry:
    add rax, rdx
    xor edx, edx
    cmp rax, RADIX
    jb .Ladd_store
    sub rax, RADIX
    inc edx
.Ladd_store:
    mov [rdi+rcx*8+8], rax
    inc rcx
    jmp .Ladd
.Ladd_tail:
    test rdx, rdx
    jz .Ladd_done
    mov [rdi+rcx*8+8], rdx
    inc rcx
.Ladd_done:
    mov [rdi], rcx
    ret

# Subtract rsi from rdi in place, given rsi <= rdi.
.type sub_nat,@function
sub_nat:
    xor ecx, ecx
    xor edx, edx
.Lsub:
    cmp rcx, [rdi]
    je trim
    mov rax, [rdi+rcx*8+8]
    sub rax, rdx
    cmp rcx, [rsi]
    jae .Lborrow
    sub rax, [rsi+rcx*8+8]
.Lborrow:
    xor edx, edx
    test rax, rax
    jns .Lsub_store
    add rax, RADIX
    inc edx
.Lsub_store:
    mov [rdi+rcx*8+8], rax
    inc rcx
    jmp .Lsub

# Square rsi into disjoint storage rdi.
.type square,@function
square:
    mov rdx, rsi
# Multiply rsi and rdx into disjoint storage rdi (header + sum of limb counts).
.type multiply,@function
multiply:
    push rbx
    push rbp
    push r12
    mov rbx, [rdx]
    mov r11, [rsi]
    lea rax, [rbx+r11]
    mov [rdi], rax
    mov rcx, rax
    mov r12, rdi
    add rdi, 8
    xor eax, eax
    rep stosq
    mov rdi, r12
    mov r8d, RADIX
    mov r12, rdx
    test rbx, rbx
    jz .Lmultiply_done
    xor r9d, r9d
.Lmultiply_row:
    cmp r9, [rsi]
    je .Lmultiply_done
    mov rbp, [rsi+r9*8+8]
    lea rcx, [rdi+r9*8+8]
    xor r10d, r10d
    xor r11d, r11d
.Lproduct:
    mov rax, [r12+r10*8+8]
    imul rax, rbp
    add rax, r11
    add rax, [rcx+r10*8]
    xor edx, edx
    div r8
    mov [rcx+r10*8], rdx
    mov r11, rax
    inc r10
    cmp r10, rbx
    jne .Lproduct
    mov [rcx+r10*8], r11
    inc r9
    jmp .Lmultiply_row
.Lmultiply_done:
    pop r12
    pop rbp
    pop rbx
    jmp trim

# rdi = result (disjoint from inputs); rsi = a; rdx = b.
.globl mathlib_nat_pair
.type mathlib_nat_pair,@function
mathlib_nat_pair:
    push r12
    push r13
    push r14
    mov r12, rdi
    mov r13, rsi
    mov r14, rdx
    mov rdi, rsi
    mov rsi, rdx
    call compare
    test eax, eax
    mov rdi, r12
    js .Lpair_right
    mov rsi, r13
    call square
    mov rdi, r12
    mov rsi, r13
    call add_nat
    mov rsi, r14
    jmp .Lpair_sum
.Lpair_right:
    mov rsi, r14
    call square
    mov rsi, r13
.Lpair_sum:
    mov rdi, r12
    pop r14
    pop r13
    pop r12
    jmp add_nat
.size mathlib_nat_pair,.-mathlib_nat_pair

# rdi = n; rsi,rdx,rcx = disjoint root, remainder and trial buffers.
# A header plus n.count+2 limbs in each work buffer suffices. Return pointers
# to the floor square root and the remainder in rax and rdx.
.globl mathlib_nat_sqrtrem
.type mathlib_nat_sqrtrem,@function
mathlib_nat_sqrtrem:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 24
    mov r12, rdi
    mov r13, rsi
    mov r14, rdx
    mov r15, rcx
    mov qword ptr [r13], 0
    mov qword ptr [r14], 0
    mov rbx, [r12]
.Lroot_group:
    test rbx, rbx
    jz .Lroot_done
    # B = ROOT_RADIX, A = B^2 = RADIX. For a root with k >= 2 limbs,
    # take D=A^(k-2), S=floor(root/D), H=floor(rem/D). After bringing
    # down the next group, the new remainder R < B^2*D*(H+1), and
    # 2*B*D*S*x <= (2*B*root+x)*x <= R. This bounds the next digit x.
    mov r10, [r13]
    cmp r10, 2
    jb .Lsmall_root
    mov r9, [r13+r10*8]
    imul r9, r9, RADIX
    add r9, [r13+r10*8-8]        # S from the top two root limbs
    add r9, r9                    # denominator 2*S
    sub r10, 2
    mov rcx, [r14]
    xor eax, eax
.Lhigh_remainder:
    cmp rcx, r10
    jbe .Lestimate
    imul rax, rax, RADIX
    add rax, [r14+rcx*8]
    dec rcx
    jmp .Lhigh_remainder
.Lestimate:
    inc rax
    mov ecx, ROOT_RADIX
    mul rcx                       # B*(H+1) may need more than 64 bits
    div r9
    mov ebp, ROOT_RADIX-1
    cmp rax, rbp
    cmovb rbp, rax
    jmp .Lbring_down
.Lsmall_root:
    mov rbp, -1                   # exact binary search for the first digits
.Lbring_down:
    # Pull down one base-10^8 group. Find x in [0,10000) maximal with
    # (2*10000*root + x)*x <= remainder. Appending x produces the new root.
    mov rcx, [r12+rbx*8]
    mov rdi, r14
    mov rsi, r14
    mov edx, RADIX
    call scale_add
    test rbp, rbp
    js .Lbinary_digit
.Lcheck_estimate:
    test rbp, rbp
    jz .Lappend
    mov rax, rbp
    call .Ltrial
    mov rdi, r15
    mov rsi, r14
    call compare
    test eax, eax
    jle .Lsubtract_trial
    dec rbp
    jmp .Lcheck_estimate
.Lbinary_digit:
    xor ebp, ebp                  # inclusive lower bound
    mov qword ptr [rsp], ROOT_RADIX  # exclusive upper bound
.Lroot_digit:
    mov rax, [rsp]
    sub rax, rbp
    cmp rax, 1
    je .Lroot_take
    shr rax, 1
    add rax, rbp
    mov [rsp+8], rax
    call .Ltrial
    mov rdi, r15
    mov rsi, r14
    call compare
    test eax, eax
    mov rax, [rsp+8]
    jg .Ltoo_big
    mov rbp, rax
    jmp .Lroot_digit
.Ltoo_big:
    mov [rsp], rax
    jmp .Lroot_digit
.Lroot_take:
    test rbp, rbp
    jz .Lappend
    mov rax, rbp
    call .Ltrial
.Lsubtract_trial:
    mov rdi, r14
    mov rsi, r15
    call sub_nat
.Lappend:
    mov rdi, r13
    mov rsi, r13
    mov edx, ROOT_RADIX
    mov rcx, rbp
    call scale_add
    dec rbx
    jmp .Lroot_group
.Lroot_done:
    mov rax, r13
    mov rdx, r14
    add rsp, 24
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Ltrial:
    mov rdi, r15
    mov rsi, r13
    imul rdx, rax, 2*ROOT_RADIX
    mov rcx, rax
    imul rcx, rax
    jmp scale_add
.size mathlib_nat_sqrtrem,.-mathlib_nat_sqrtrem

# Same input/work buffers as sqrtrem. Return the two unpaired coordinates
# in rax and rdx. sub_nat writes back into the existing remainder buffer.
.globl mathlib_nat_unpair
.type mathlib_nat_unpair,@function
mathlib_nat_unpair:
    push r12
    push r13
    sub rsp, 8
    call mathlib_nat_sqrtrem
    mov r12, rax                  # root
    mov r13, rdx                  # remainder
    mov rdi, r13
    mov rsi, r12
    call compare
    test eax, eax
    js .Lremainder_first
    mov rdi, r13
    mov rsi, r12
    call sub_nat
    mov rax, r12
    mov rdx, r13
    jmp .Lunpair_done
.Lremainder_first:
    mov rax, r13
    mov rdx, r12
.Lunpair_done:
    add rsp, 8
    pop r13
    pop r12
    ret
.size mathlib_nat_unpair,.-mathlib_nat_unpair
.include "fib.inc"
.include "bit_indices.inc"
.include "nat_log.inc"

.section .note.GNU-stack,"",@progbits
