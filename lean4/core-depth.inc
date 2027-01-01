# SPDX-License-Identifier: Apache-2.0
# Exact upper bound for native Expr nodes whose eight-bit depth is 255.
# This helper is private to the numbered checker. All Expr.Data words
# are recomputed by expr-construct.s, never supplied by the image.
# The ordinary unsaturated path and the public borrowing ABI are unchanged.
.ifndef FULL_EXPR_DEPTH
.equ FULL_EXPR_DEPTH,384
.endif
.if (FULL_EXPR_DEPTH < 255) || (FULL_EXPR_DEPTH > 512)
.error "FULL_EXPR_DEPTH out of range"
.endif
.ifndef SATURATED_STEPS
.equ SATURATED_STEPS,4096
.endif
.if (SATURATED_STEPS < 1) || (SATURATED_STEPS > 16384)
.error "SATURATED_STEPS out of range"
.endif

# Input RAX, preserve every other register. Return 1 when bounded,
# -1 for an inconclusive walk, 0 for inconsistent shape or metadata.
# Frames are 32 bytes per saturated level including the return address.
# No heap allocation and no recursive calls below an exact depth of 254.
.Ldepth_bound:
    push rdi
    push rcx
    push rdx
    push r8
    push r9
    mov rdi,rax
    mov ecx,SATURATED_STEPS
    mov edx,FULL_EXPR_DEPTH-254
    call .Ldepth_node
    pop r9
    pop r8
    pop rdx
    pop rcx
    pop rdi
    ret
.Ldepth_node:
    test edx,edx
    jz .Ldepth_unknown
    test ecx,ecx
    jz .Ldepth_unknown
    dec ecx
    # Validate the arity; only recurse through Expr children.
    movzx eax,byte ptr [rdi+7]
    mov r8d,1
    mov r9d,2
    cmp eax,5                          # application
    je .Ldepth_select
    inc r8d
    cmp eax,10                         # metadata
    je .Ldepth_select
    inc r9d
    cmp eax,6                          # lambda
    je .Ldepth_select
    cmp eax,7                          # forall
    je .Ldepth_select
    cmp eax,8                          # let
    je .Ldepth_let
    cmp eax,11                         # projection
    jne .Ldepth_bad
    inc r8d
    jmp .Ldepth_select
.Ldepth_let:
    inc r9d
.Ldepth_select:
    cmp [rdi+6],r9b
    jne .Ldepth_bad
    push rdi
    push r8
    push r9
    # R8 is an index in [1,4]. Bit 8 of the saved end records a child
    # at depth >=254, without counting the binder or projection name.
    dec edx
.Ldepth_child:
    mov rdi,[rsp+16]
    mov r8,[rsp+8]
    mov rdi,[rdi+8*r8]
    test rdi,rdi
    jz .Ldepth_malformed
    test dil,1
    jnz .Ldepth_malformed
    movzx eax,byte ptr [rdi+6]
    dec eax
    cmp eax,3
    ja .Ldepth_malformed
    movzx eax,byte ptr [rdi+8*rax+20]
    cmp eax,254
    jb .Ldepth_next
    mov byte ptr [rsp+1],1
    je .Ldepth_next
    call .Ldepth_node
    test eax,eax
    jle .Ldepth_return
.Ldepth_next:
    inc qword ptr [rsp+8]
    mov eax,[rsp+8]
    cmp al,[rsp]
    jbe .Ldepth_child
    movzx eax,byte ptr [rsp+1]
    jmp .Ldepth_return
.Ldepth_malformed:
    xor eax,eax
.Ldepth_return:
    inc edx
    add rsp,24
    ret
.Ldepth_bad:
    xor eax,eax
    ret
.Ldepth_unknown:
    mov eax,-1
    ret
.Ldepth_blocked:
    mov eax,-1
    ret

# Mode 1 runs before enter_check, mode 2 with a live check frame.
.macro bounded_expr reg,fail,mode
    jne .Ldepth_resume\@
.if \mode == 1
    test r10,r10
    jz .Lno
.else
    cmp qword ptr [rbp+32],0
    je \fail
.endif
    mov rax,\reg
    call .Ldepth_bound
    test eax,eax
    js \fail
    jz .Lno
    movzx eax,byte ptr [\reg+6]
.Ldepth_resume\@:
.endm

# The top-level operands have already passed bounded_expr. Only offer a
# second allowance for a numbered judgement with a saturated operand.
# An explicit reduced budget is a test policy and remains binding.
.macro depth_allowance
.if CACHE_CHECK_VISITS == 100000
    test r10,r10
    jz .Ldepth_small\@
    movzx eax,byte ptr [rdi+6]
    cmp byte ptr [rdi+rax*8+12],255
    je .Ldepth_more\@
    movzx eax,byte ptr [rsi+6]
    cmp byte ptr [rsi+rax*8+12],255
    jne .Ldepth_small\@
.Ldepth_more\@:
    mov r15d,2*CACHE_CHECK_VISITS
.Ldepth_small\@:
.endif
.endm
