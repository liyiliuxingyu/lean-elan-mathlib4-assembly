# SPDX-License-Identifier: Apache-2.0
# Emit explicit natural-deduction terms for the validated Boolean AST.
# r13 is the parse frame. r15 is the depth budget expected by .Leval.
.text
.macro pc_text literal
    .pushsection .rodata
.Lpc_literal\@: .ascii "\literal"
    .equ .Lpc_len\@, .-.Lpc_literal\@
    .popsection
    lea rsi, [rip+.Lpc_literal\@]
    mov ecx, .Lpc_len\@
    call .Lpc_put
.endm

.Lpc_put:
    mov rax, [r13+PC_USED]
    lea rdx, [rax+rcx]
    cmp rdx, PC_CAPACITY
    ja .Lpc_failed
    mov [r13+PC_USED], rdx
    add rax, [r13+PC_BUF]
    mov rdi, rax
    rep movsb
    ret
.Lpc_failed:
    mov dword ptr [r13+PC_FAILED], 1
    ret

.Lpc_certificate:
    push rbx
    xor edi, edi
    mov esi, PC_CAPACITY
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    cmp rax, -4095
    jae .Lpc_system_error
    mov [r13+PC_BUF], rax
    mov qword ptr [r13+PC_USED], 0
    mov dword ptr [r13+PC_FAILED], 0
    mov dword ptr [r13+PD_EVALS], 4000000
    # Nodes are in postorder and bound Prop slots have globally unique IDs.
    # Record free Prop occurrences to avoid expanding a vacuous quantifier
    # into two identical proof branches.
    mov ecx, 1
    lea rdx, [r13+PD_NODES]
.Lpc_mask_node:
    xor eax, eax
    mov edi, [rdx]
    cmp edi, PD_VAR
    jb .Lpc_save_mask
    mov esi, [rdx+8]
    cmp edi, PD_VAR
    je .Lpc_mask_atom
    movzx eax, word ptr [r13+rsi*2+PC_MASKS]
    cmp edi, PD_NOT
    je .Lpc_save_mask
    mov esi, [rdx+16]
    cmp edi, PD_ALL
    je .Lpc_mask_binder
    or ax, [r13+rsi*2+PC_MASKS]
    jmp .Lpc_save_mask
.Lpc_mask_atom:
    bts eax, esi
    jmp .Lpc_save_mask
.Lpc_mask_binder:
    btr eax, esi
.Lpc_save_mask:
    mov [r13+rcx*2+PC_MASKS], ax
    add rdx, PD_NODE_BYTES
    inc ecx
    cmp rcx, [r13+PD_COUNT]
    jbe .Lpc_mask_node
    pc_text "import Init\n\nset_option autoImplicit false\nset_option maxRecDepth 4096\n\ntheorem cacheCertificate : "
    mov edi, [r13+PC_ROOT]
    call .Lpc_formula
    pc_text " :=\n  "
    mov edi, [r13+PC_ROOT]
    call .Lpc_proof
    pc_text "\n"
    xor ebx, ebx
    cmp dword ptr [r13+PC_FAILED], 0
    jne .Lpc_unmap
    mov rsi, [r13+PC_BUF]
    mov rdx, [r13+PC_USED]
.Lpc_write:
    mov edi, 1
    mov eax, 1
    syscall
    cmp rax, -4
    je .Lpc_write
    test rax, rax
    jle .Lpc_io_error
    add rsi, rax
    sub rdx, rax
    jnz .Lpc_write
    mov ebx, 1
    jmp .Lpc_unmap
.Lpc_io_error:
    mov ebx, -1
.Lpc_unmap:
    mov rdi, [r13+PC_BUF]
    mov esi, PC_CAPACITY
    mov eax, 11
    syscall
    mov eax, ebx
    pop rbx
    ret
.Lpc_system_error:
    mov eax, -1
    pop rbx
    ret

# Each variable ID is attached to a distinct quantifier by the parser.
.Lpc_var_name:
    lea rsi, [rip+.Lpc_letters]
    lea rdi, [rdi+rdi*2]
    add rsi, rdi
    mov ecx, 3
    jmp .Lpc_put

# Print with parentheses at each connective. Binder names are generated, so
# untrusted strings from the module cannot enter the generated Lean source.
.Lpc_formula:
    cmp dword ptr [r13+PC_FAILED], 0
    jne .Lpc_skip
    push rbx
    dec edi
    lea rbx, [rdi+rdi*2]
    lea rbx, [r13+rbx*8+PD_NODES]
    mov eax, [rbx]
    cmp eax, PD_TRUE
    je .Lpf_true
    cmp eax, PD_FALSE
    je .Lpf_false
    cmp eax, PD_VAR
    je .Lpf_var
    cmp eax, PD_ALL
    je .Lpf_all
    cmp eax, PD_NOT
    je .Lpf_not
    pc_text "("
    mov edi, [rbx+8]
    call .Lpc_formula
    mov eax, [rbx]
    cmp eax, PD_AND
    je .Lpf_and
    cmp eax, PD_OR
    je .Lpf_or
    cmp eax, PD_IFF
    je .Lpf_iff
    pc_text " → "
    jmp .Lpf_right
.Lpf_and:
    pc_text " ∧ "
    jmp .Lpf_right
.Lpf_or:
    pc_text " ∨ "
    jmp .Lpf_right
.Lpf_iff:
    pc_text " ↔ "
.Lpf_right:
    mov edi, [rbx+16]
    jmp .Lpf_child
.Lpf_all:
    pc_text "(∀ "
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " : Prop, "
    jmp .Lpf_left
.Lpf_not:
    pc_text "(Not "
.Lpf_left:
    mov edi, [rbx+8]
.Lpf_child:
    call .Lpc_formula
    pc_text ")"
    jmp .Lpf_done
.Lpf_true:
    pc_text "True"
    jmp .Lpf_done
.Lpf_false:
    pc_text "False"
    jmp .Lpf_done
.Lpf_var:
    mov edi, [rbx+8]
    call .Lpc_var_name
.Lpf_done:
    pop rbx
.Lpc_skip:
    ret

# Evaluate node ID edi under the current assignment; flag exhausted budget.
.Lpc_value:
    sub rsp, 8
    call .Leval
    add rsp, 8
    test eax, eax
    jns .Lpc_skip
    jmp .Lpc_failed

# Produce a term of A or Not A according to the current assignment. Explicit
# ascriptions allow arbitrary generated lambdas to occur in function position.
.Lpc_proof:
    cmp dword ptr [r13+PC_FAILED], 0
    jne .Lpc_skip
    push rbx
    push rbp
    push r12
    mov ebp, edi
    call .Lpc_value
    mov r12d, eax
    lea edi, [rbp-1]
    lea rbx, [rdi+rdi*2]
    lea rbx, [r13+rbx*8+PD_NODES]
    pc_text "(show "
    test r12d, r12d
    jnz .Lpp_type
    pc_text "Not "
.Lpp_type:
    mov edi, ebp
    call .Lpc_formula
    pc_text " from "
    lea rdx, [rip+.Lpc_rules]
    mov eax, [rbx]
    movsxd rax, dword ptr [rdx+rax*4]
    add rax, rdx
    jmp rax
.Lpp_true:
    pc_text "True.intro"
    jmp .Lpp_close
.Lpp_false:
    pc_text "fun x => x"
    jmp .Lpp_close
.Lpp_var:
    pc_text "_h"
    mov edi, [rbx+8]
    call .Lpc_var_name
    jmp .Lpp_close
.Lpp_not:
    test r12d, r12d
    jnz .Lpp_left_only
    pc_text "fun h => h "
.Lpp_left_only:
    mov edi, [rbx+8]
    call .Lpc_proof
    jmp .Lpp_close
.Lpp_and:
    test r12d, r12d
    jnz .Lpp_and_intro
    mov edi, [rbx+8]
    call .Lpc_value
    test eax, eax
    jnz .Lpp_and_right
    pc_text "fun h => "
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text " h.left"
    jmp .Lpp_close
.Lpp_and_right:
    pc_text "fun h => "
    mov edi, [rbx+16]
    call .Lpc_proof
    pc_text " h.right"
    jmp .Lpp_close
.Lpp_and_intro:
    pc_text "And.intro "
    jmp .Lpp_both
.Lpp_or:
    test r12d, r12d
    jz .Lpp_or_false
    mov edi, [rbx+8]
    call .Lpc_value
    test eax, eax
    jz .Lpp_or_right
    pc_text "Or.inl "
    jmp .Lpp_left_only
.Lpp_or_right:
    pc_text "Or.inr "
    jmp .Lpp_right_only
.Lpp_or_false:
    pc_text "fun h => Or.elim h "
.Lpp_both:
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text " "
.Lpp_right_only:
    mov edi, [rbx+16]
    call .Lpc_proof
    jmp .Lpp_close
.Lpp_imp:
    test r12d, r12d
    jz .Lpp_imp_false
    mov edi, [rbx+16]
    call .Lpc_value
    test eax, eax
    jz .Lpp_imp_absurd
    pc_text "fun _ => "
    jmp .Lpp_right_only
.Lpp_imp_absurd:
    pc_text "fun h => False.elim ("
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text " h)"
    jmp .Lpp_close
.Lpp_imp_false:
    pc_text "fun h => "
    mov edi, [rbx+16]
    call .Lpc_proof
    pc_text " (h "
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text ")"
    jmp .Lpp_close
.Lpp_iff:
    mov edi, [rbx+8]
    call .Lpc_value
    mov ebp, eax
    test r12d, r12d
    jz .Lpp_iff_false
    test ebp, ebp
    jz .Lpp_iff_neither
    pc_text "Iff.intro (fun _ => "
    mov edi, [rbx+16]
    call .Lpc_proof
    pc_text ") (fun _ => "
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text ")"
    jmp .Lpp_close
.Lpp_iff_neither:
    pc_text "Iff.intro (fun h => False.elim ("
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text " h)) (fun h => False.elim ("
    mov edi, [rbx+16]
    call .Lpc_proof
    pc_text " h))"
    jmp .Lpp_close
.Lpp_iff_false:
    pc_text "fun h => "
    test ebp, ebp
    jz .Lpp_iff_backward
    mov edi, [rbx+16]
    call .Lpc_proof
    pc_text " (h.mp "
    mov edi, [rbx+8]
    jmp .Lpp_iff_argument
.Lpp_iff_backward:
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text " (h.mpr "
    mov edi, [rbx+16]
.Lpp_iff_argument:
    call .Lpc_proof
    pc_text ")"
    jmp .Lpp_close
.Lpp_all:
    # Restore the caller's assignment after constructing one or both branches.
    mov rbp, [r13+PD_ASSIGN]
    test r12d, r12d
    jz .Lpp_counterexample
    mov edi, [rbx+8]
    movzx eax, word ptr [r13+rdi*2+PC_MASKS]
    mov ecx, [rbx+16]
    bt eax, ecx
    jc .Lpp_cases
    pc_text "fun _ => "
    jmp .Lpp_left_only
.Lpp_cases:
    pc_text "fun "
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " => Classical.byCases (fun _h"
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " : "
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " => "
    mov ecx, [rbx+16]
    bts qword ptr [r13+PD_ASSIGN], rcx
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text ") (fun _h"
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " => "
    mov ecx, [rbx+16]
    btr qword ptr [r13+PD_ASSIGN], rcx
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text ")"
    jmp .Lpp_restore
.Lpp_counterexample:
    # Refute a universal by specializing it to False or True.
    mov ecx, [rbx+16]
    btr qword ptr [r13+PD_ASSIGN], rcx
    mov edi, [rbx+8]
    call .Lpc_value
    mov r12d, eax
    pc_text "let "
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " : Prop := "
    test r12d, r12d
    jz .Lpp_bind_false
    mov ecx, [rbx+16]
    bts qword ptr [r13+PD_ASSIGN], rcx
    pc_text "True; let _h"
    jmp .Lpp_evidence
.Lpp_bind_false:
    pc_text "False; let _h"
.Lpp_evidence:
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " : "
    test r12d, r12d
    jnz .Lpp_witness_true
    pc_text "Not "
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " := fun t => t; fun hyp => "
    jmp .Lpp_refute_body
.Lpp_witness_true:
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text " := True.intro; fun hyp => "
.Lpp_refute_body:
    mov edi, [rbx+8]
    call .Lpc_proof
    pc_text " (hyp "
    mov edi, [rbx+16]
    call .Lpc_var_name
    pc_text ")"
.Lpp_restore:
    mov [r13+PD_ASSIGN], rbp
.Lpp_close:
    pc_text ")"
    pop r12
    pop rbp
    pop rbx
    ret

.pushsection .rodata
.Lpc_letters: .ascii "_pA_pB_pC_pD_pE_pF_pG_pH_pI_pJ_pK_pL"
.balign 4
.Lpc_rules:
    .long 0
    .long .Lpp_true-.Lpc_rules,.Lpp_false-.Lpc_rules,.Lpp_var-.Lpc_rules
    .long .Lpp_not-.Lpc_rules,.Lpp_and-.Lpc_rules,.Lpp_or-.Lpc_rules
    .long .Lpp_iff-.Lpc_rules,.Lpp_imp-.Lpc_rules,.Lpp_all-.Lpc_rules
.popsection
