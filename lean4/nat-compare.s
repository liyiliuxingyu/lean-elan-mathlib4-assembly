# SPDX-License-Identifier: Apache-2.0
# Lean v4.19.0 Linux x86-64 canonical Nat comparisons, GMP 64-bit limbs.
# Comparisons borrow both inputs and allocate nothing. Boxed adapters consume.
.intel_syntax noprefix
.text

# Callable counterparts of the header-inline entry points. Immediates are
# ordered as unsigned encoded pointers, including the largest small Nat.
.macro full name, cond
.globl lean_nat_\name
.type lean_nat_\name,@function
lean_nat_\name:
    .cfi_startproc
    mov eax,edi
    and eax,esi
    test al,1
    jz lean_nat_big_\name
    cmp rdi,rsi
    set\cond al
    movzx eax,al
    ret
    .cfi_endproc
.size lean_nat_\name,.-lean_nat_\name
.endm
full eq,e
full le,be
full lt,b

# Each big entry requires at least one heap Nat, as in lean.h. The scalar
# branches also retain the pinned release's behavior outside that precondition.
.macro big name,cond,small
.globl lean_nat_big_\name
.type lean_nat_big_\name,@function
lean_nat_big_\name:
    .cfi_startproc
    test dil,1
    jnz .Lsmall_\@
    test sil,1
    jnz .Lfalse
    mov ecx,[rdi+12]                   # normalized positive GMP limb count
    cmp ecx,[rsi+12]
    jne .Lresult_\@
    mov r8,[rdi+16]
    mov r9,[rsi+16]
.Llimb_\@:
    test ecx,ecx
    jz .Lequal_\@
    dec ecx
    mov rax,[r8+rcx*8]
    cmp rax,[r9+rcx*8]                 # most significant differing limb wins
    jne .Lresult_\@
    jmp .Llimb_\@
.Lequal_\@:
.ifc \cond,b
    xor eax,eax
.else
    mov eax,1
.endif
    ret
.Lresult_\@:
    set\cond al
    movzx eax,al
    ret
.Lsmall_\@:
    mov eax,\small
    ret
    .cfi_endproc
.size lean_nat_big_\name,.-lean_nat_big_\name
.endm
big eq,e,0
big le,be,1
big lt,b,1
.Lfalse:
    xor eax,eax
    ret

.globl lean_nat_ne
.type lean_nat_ne,@function
lean_nat_ne:
    .cfi_startproc
    sub rsp,8
    .cfi_adjust_cfa_offset 8
    call lean_nat_eq
    xor eax,1
    add rsp,8
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size lean_nat_ne,.-lean_nat_ne

.macro alias name,target
.globl \name
.type \name,@function
\name:
    .cfi_startproc
    jmp \target
    .cfi_endproc
.size \name,.-\name
.endm
alias lean_nat_dec_eq,lean_nat_eq
alias lean_nat_dec_le,lean_nat_le
alias lean_nat_dec_lt,lean_nat_lt
alias l_instDecidableEqNat,lean_nat_eq

.macro boxed name,target
.globl \name
.type \name,@function
\name:
    .cfi_startproc
    sub rsp,40
    .cfi_adjust_cfa_offset 40
    mov [rsp],rdi
    mov [rsp+8],rsi
    call \target
    movzx eax,al
    lea rax,[rax*2+1]
    mov [rsp+16],rax
    mov rdi,[rsp+8]                    # pinned adapters drop second first
    call .Ldrop
    mov rdi,[rsp]
    call .Ldrop
    mov rax,[rsp+16]
    add rsp,40
    .cfi_adjust_cfa_offset -40
    ret
    .cfi_endproc
.size \name,.-\name
.endm
boxed l_Nat_beq___boxed,lean_nat_eq
boxed l_Nat_decEq___boxed,lean_nat_eq
boxed l_Nat_ble___boxed,lean_nat_le
boxed l_Nat_decLe___boxed,lean_nat_le
boxed l_Nat_decLt___boxed,lean_nat_lt
boxed l_instDecidableEqNat___boxed,lean_nat_eq

.Ldrop:
    .cfi_startproc
    test dil,1
    jnz .Ldrop_done
    mov eax,[rdi]
    cmp eax,1
    jg .Lshared
    test eax,eax
    jne lean_dec_ref_cold@PLT
.Ldrop_done:
    ret
.Lshared:
    dec dword ptr [rdi]
    ret
    .cfi_endproc
.section .note.GNU-stack,"",@progbits
