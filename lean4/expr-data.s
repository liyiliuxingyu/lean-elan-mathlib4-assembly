# SPDX-License-Identifier: Apache-2.0
# Lean.Expr.Data projections, equality and application-data construction.
# Fixed upstream: Lean 4.19.0, Lean/Expr.lean.
.intel_syntax noprefix
.text

.macro data_projection name, shift, mask
.globl l_Lean_Expr_Data_\name
.type l_Lean_Expr_Data_\name,@function
l_Lean_Expr_Data_\name:
    mov rax, rdi
.if \shift
    shr rax, \shift
.endif
.if \mask
    and eax, \mask
.endif
    ret
.size l_Lean_Expr_Data_\name,.-l_Lean_Expr_Data_\name
.endm

data_projection hash,          0, 0xffffffff
data_projection approxDepth,  32, 0xff
data_projection looseBVarRange,44, 0xfffff
data_projection hasFVar,      40, 1
data_projection hasExprMVar,  41, 1
data_projection hasLevelMVar, 42, 1
data_projection hasLevelParam,43, 1

.globl l_Lean_instBEqData__1
.type l_Lean_instBEqData__1,@function
l_Lean_instBEqData__1:
    cmp rdi, rsi
    sete al
    ret
.size l_Lean_instBEqData__1,.-l_Lean_instBEqData__1

# Drop one owned, non-scalar Lean reference. Preserve all callee-saved registers.
.Ldrop:
    mov eax, [rdi]
    cmp eax, 1
    jg .Ldrop_shared
    test eax, eax
    jz .Ldrop_done
    jmp lean_dec_ref_cold@PLT
.Ldrop_shared:
    sub dword ptr [rdi], 1
.Ldrop_done:
    ret

# Allocate the constructor representation of UInt64. Input and result are RAX.
# lean_alloc_object does not charge a heartbeat, so charge the same one as the
# fixed compiler's inline lean_box_uint64 implementation.
.Lbox_uint64:
    push rbx
    mov rbx, rax
    call lean_inc_heartbeat@PLT
    mov edi, 16
    call lean_alloc_object@PLT
    movabs rcx, 0x1000000001
    mov [rax], rcx
    mov [rax+8], rbx
    pop rbx
    ret

.macro boxed_immediate name
.globl l_Lean_Expr_Data_\name\()___boxed
.type l_Lean_Expr_Data_\name\()___boxed,@function
l_Lean_Expr_Data_\name\()___boxed:
    push rbx
    sub rsp, 16
    mov [rsp], rdi
    mov rdi, [rdi+8]
    call l_Lean_Expr_Data_\name
    lea rbx, [rax+rax+1]
    mov rdi, [rsp]
    call .Ldrop
    mov rax, rbx
    add rsp, 16
    pop rbx
    ret
.size l_Lean_Expr_Data_\name\()___boxed,.-l_Lean_Expr_Data_\name\()___boxed
.endm

boxed_immediate approxDepth
boxed_immediate looseBVarRange
boxed_immediate hasFVar
boxed_immediate hasExprMVar
boxed_immediate hasLevelMVar
boxed_immediate hasLevelParam

.globl l_Lean_Expr_Data_hash___boxed
.type l_Lean_Expr_Data_hash___boxed,@function
l_Lean_Expr_Data_hash___boxed:
    push rbx
    sub rsp, 16
    mov [rsp], rdi
    mov edi, [rdi+8]
    call l_Lean_Expr_Data_hash
    mov ebx, eax
    mov rdi, [rsp]
    call .Ldrop
    mov eax, ebx
    add rsp, 16
    pop rbx
    jmp .Lbox_uint64
.size l_Lean_Expr_Data_hash___boxed,.-l_Lean_Expr_Data_hash___boxed

.globl l_Lean_instBEqData__1___boxed
.type l_Lean_instBEqData__1___boxed,@function
l_Lean_instBEqData__1___boxed:
    push rbx
    push r12
    push r13
    mov rbx, rdi
    mov r12, rsi
    mov r13, [rdi+8]
    mov rax, [rsi+8]
    cmp r13, rax
    sete r13b
    mov rdi, rbx
    call .Ldrop
    mov rdi, r12
    call .Ldrop
    movzx eax, r13b
    lea rax, [rax+rax+1]
    pop r13
    pop r12
    pop rbx
    ret
.size l_Lean_instBEqData__1___boxed,.-l_Lean_instBEqData__1___boxed

# (UInt64, UInt64) -> boxed UInt64. The packed fields are:
# hash 0..31, saturated depth 32..39, four flags 40..43, range 44..63.
.globl l_Lean_Expr_mkAppData
.type l_Lean_Expr_mkAppData,@function
l_Lean_Expr_mkAppData:
    push rbx
    push r12
    push r13
    mov rbx, rdi
    mov r12, rsi
    call lean_uint64_mix_hash@PLT
    mov r13d, eax

    mov rax, rbx
    shr rax, 32
    and eax, 255
    mov rcx, r12
    shr rcx, 32
    and ecx, 255
    cmp eax, ecx
    cmovb eax, ecx
    cmp eax, 255
    je .Ldepth_ready
    inc eax
.Ldepth_ready:
    shl rax, 32
    or r13, rax

    mov rax, rbx
    shr rax, 44
    mov rcx, r12
    shr rcx, 44
    cmp rax, rcx
    cmovb rax, rcx
    shl rax, 44
    or r13, rax

    or rbx, r12
    movabs rax, 0x00000f0000000000
    and rbx, rax
    or r13, rbx
    mov rax, r13
    pop r13
    pop r12
    pop rbx
    jmp .Lbox_uint64
.size l_Lean_Expr_mkAppData,.-l_Lean_Expr_mkAppData

.globl l_Lean_Expr_mkAppData___boxed
.type l_Lean_Expr_mkAppData___boxed,@function
l_Lean_Expr_mkAppData___boxed:
    push rbx
    push r12
    push r13
    push r14
    sub rsp, 8
    mov rbx, rdi
    mov r12, rsi
    mov r13, [rdi+8]
    mov r14, [rsi+8]
    call .Ldrop
    mov rdi, r12
    call .Ldrop
    mov rdi, r13
    mov rsi, r14
    add rsp, 8
    pop r14
    pop r13
    pop r12
    pop rbx
    jmp l_Lean_Expr_mkAppData
.size l_Lean_Expr_mkAppData___boxed,.-l_Lean_Expr_mkAppData___boxed

.section .note.GNU-stack,"",@progbits
