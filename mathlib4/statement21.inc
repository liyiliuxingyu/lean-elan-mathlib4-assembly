# SPDX-License-Identifier: Apache-2.0
# Check dependent fragments by absolute binder slots. A stored argument
# under another binder must resolve to the same slot, not the same bvar.
# Keys fit the existing interning table. Level 0 means "unavailable":
# products/subtypes would require max, and proofs are not ordinary data
# carriers. None can be used as a carrier by .Lcheck_carrier.

# .Lsimple_type has read ((head a) b). Recognize Prod, Subtype and Exists.
.Lbinary_type:
    mov rbp, [rax+16]
    mov rsi, [rax+8]
    call .Lexpr
    test rax, rax
    jz .Ldone
    cmp byte ptr [rax+7], 4
    jne .Lreject
    push rax
    sub rsp, 8
    call .Lshort_name
    mov ecx, eax
    add rsp, 8
    pop rax
    mov rsi, rbp
    cmp ecx, PRODUCT
    je .Lprod_type
    cmp ecx, SUBTYPE
    je .Lfamily_type
    cmp ecx, EXISTENTIAL
    jne .Lreject
.Lfamily_type:
    mov rcx, [rbx+16]
    call .Lfamily
    jmp .Ldone
.Lprod_type:
    mov rcx, [rbx+16]
    call .Lproduct
    jmp .Ldone

# Partial applications of Prod.mk and Subtype.mk / Exists.intro. The final
# operand(s) still have to pass the regular typed application check.
.Lprod_mk:
    mov [rsp+8], rax
    call .Lshort_name
    cmp eax, PRODUCT_MK
    jne .Lof_bad
    mov rax, [rsp+8]
    mov rsi, rbp
    mov rcx, [rbx+16]
    call .Lproduct
    test eax, eax
    jz .Lof_done
    shl eax, 16
    or eax, ecx                     # A → B → Prod A B
    jmp .Lof_done
.Lfamily_mk:
    mov rax, [rsp+8]
    mov rsi, [rsp]
    mov rcx, rbp
    call .Lfamily
    test eax, eax
    jz .Lof_done
    mov ebp, eax
    mov eax, ecx
    mov rsi, [rbx+16]
    call .Levidence
    test eax, eax
    jz .Lof_done
    shl ebp, 8
    or eax, ebp                     # P x → Subtype P or P x → Exists P
    jmp .Lof_done

# RAX checked constant, RSI and RCX its carrier arguments. Require exactly
# two universes and verify each against the corresponding type separately.
# Return the product key in EAX, its two operand types in ECX.
.Lproduct:
    push rbx
    push rbp
    sub rsp, 8
    mov rbp, rsi
    mov [rsp], rcx
    mov rsi, [rax+16]
    call .Lprod_level
    test eax, eax
    jz .Lproduct_done
    mov rsi, rbp
    call .Lcheck_carrier
    test eax, eax
    jz .Lproduct_done
    mov ebp, eax
    mov rsi, rbx
    call .Lprod_level
    test eax, eax
    jz .Lproduct_done
    cmp rbx, 1
    jne .Lproduct_bad
    mov rsi, [rsp]
    call .Lcheck_carrier
    test eax, eax
    jz .Lproduct_done
    shl eax, 8
    mov ecx, eax
    or ebp, eax
    or ecx, PAIR_TYPE
    movzx eax, bpl
    xor edx, edx
    call .Lintern
    mov ecx, ebp
    jmp .Lproduct_done
.Lproduct_bad:
    xor eax, eax
.Lproduct_done:
    add rsp, 8
    pop rbp
    pop rbx
    ret

# Consume one List.cons level and leave its tail in RBX.
.Lprod_level:
    sub rsp, 8
    mov rdi, r12
    mov edx, 24
    call mathlib_olean_object
    test rax, rax
    jz .Lprod_level_done
    cmp dword ptr [rax+4], 0x01020018
    jne .Lprod_level_bad
    mov rbx, [rax+16]
    mov rsi, [rax+8]
    call .Llevel
    test eax, eax
    jz .Lprod_level_done
    inc eax
    jmp .Lprod_level_done
.Lprod_level_bad:
    xor eax, eax
.Lprod_level_done:
    add rsp, 8
    ret

# RAX checked constant, EDX family tag, RSI domain, RCX predicate.
# Return type key EAX and one-based predicate slot ECX. Accept only a
# local predicate P : A → Prop or its eta expansion (fun x : A => P x).
.Lfamily:
    push rbx
    push rbp
    push r14
    sub rsp, 16
    mov [rsp], edx
    mov rbp, rcx
    call .Lcarrier_at_level
    test eax, eax
    jz .Lfamily_done
    mov [rsp+4], eax
    mov rsi, rbp
    call .Lexpr
    test rax, rax
    jz .Lfamily_done
    cmp byte ptr [rax+7], 0
    je .Lfamily_var
    cmp byte ptr [rax+7], 6
    jne .Lfamily_bad
    mov rbx, rax
    call .Lbinder_name
    test eax, eax
    jz .Lfamily_done
    mov rsi, [rbx+16]
    call .Lsimple_type
    cmp eax, [rsp+4]
    jne .Lfamily_bad
    mov [r13+TYPES+r14*4], eax
    inc r14d
    mov rsi, [rbx+24]
    call .Lexpr
    test rax, rax
    jz .Lfamily_done
    cmp byte ptr [rax+7], 5
    jne .Lfamily_bad
    mov rbx, rax
    mov rsi, [rbx+16]
    call .Lbvar_slot
    cmp eax, r14d                   # argument must be exactly the new binder
    jne .Lfamily_bad
    mov rsi, [rbx+8]
    call .Lbvar_slot
    jmp .Lfamily_slot
.Lfamily_var:
    call .Lslot
.Lfamily_slot:
    test eax, eax
    jz .Lfamily_done
    mov ebp, eax
    mov eax, [rsp+4]
    mov ecx, eax
    or ecx, PROP<<8
    cmp [r13+TYPES+rbp*4-4], ecx
    jne .Lfamily_bad
    mov ecx, ebp
    shl ecx, 8
    or ecx, [rsp]
    xor edx, edx
    call .Lintern
    mov ecx, ebp
    jmp .Lfamily_done
.Lfamily_bad:
    xor eax, eax
.Lfamily_done:
    add rsp, 16
    pop r14
    pop rbp
    pop rbx
    ret

.Lbvar_slot:
    sub rsp, 8
    call .Lexpr
    add rsp, 8
    test rax, rax
    jz .Lreturn
    cmp byte ptr [rax+7], 0
    jne .Lzero
    jmp .Lslot

# P x used as a type. Both arguments must be bound and P must consume
# exactly the type of x. Evidence for Q x or P y has a different key.
.Lpredicate_evidence:
    call .Lslot
    mov rsi, [rbx+16]
    call .Levidence
    jmp .Ldone
.Levidence:
    test eax, eax
    jz .Lreturn
    push rbx
    mov ebx, eax
    call .Lbvar_slot
    test eax, eax
    jz .Levidence_done
    mov ecx, [r13+TYPES+rax*4-4]
    test ecx, ecx
    jz .Levidence_bad
    cmp ecx, 255
    ja .Levidence_bad
    or ecx, PROP<<8
    cmp [r13+TYPES+rbx*4-4], ecx
    jne .Levidence_bad
    mov ecx, ebx
    shl ecx, 8
    or ecx, PRED_PROOF
    xor edx, edx
    call .Lintern
    jmp .Levidence_done
.Levidence_bad:
    xor eax, eax
.Levidence_done:
    pop rbx
    ret
