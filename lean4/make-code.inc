# SPDX-License-Identifier: Apache-2.0
# Lean 4.39 without mimalloc. Closures start at the allocator base.
# A small constructor has a size_t prefix before its object address.
# Account for one heartbeat, use the runtime's checked malloc, store
# the payload size and return the address that lean_free_object expects.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.Lwin_load: incoming_table r10,4,608
.Lsys_load: incoming_table r10,6,576

.macro field_at displacement
    .short 992f-991f,993f-992f
991:mov [rax+\displacement], r10
992:.ascii "    mov QWORD PTR [rax+\displacement], r10\n"
993:
.endm
.Lstore_fields:
.altmacro
.set field_offset,8
.rept 66
    field_at %field_offset
    .set field_offset,field_offset+8
.endr
.noaltmacro
    .long 0

.macro keep_op heap
    .short 992f-991f,993f-992f
991:
.if !\heap
    test r10b, 1
    jnz 2f
.endif
    mov edx, [r10]
    test edx, edx
    jle 1f
    add DWORD PTR [r10], 1
    jmp 2f
1:  cmp edx, 0x90000000
    jbe 2f
    lock sub DWORD PTR [r10], 1
2:
992:
.if !\heap
    .ascii "    test r10b, 1\n    jnz 2f\n"
.endif
    .ascii "    mov edx, DWORD PTR [r10]\n    test edx, edx\n    jle 1f\n"
    .ascii "    add DWORD PTR [r10], 1\n    jmp 2f\n"
    .ascii "1:  cmp edx, 0x90000000\n    jbe 2f\n"
    .ascii "    lock sub DWORD PTR [r10], 1\n2:\n"
993:
.endm
.Lkeep_ops:
    keep_op 0
    keep_op 1
    .long 0

.Lbeat_op:
    .short 2f-1f,3f-2f
1:  .byte 0xe8
    .long 0
2:  .ascii "    call lean_inc_heartbeat\n"
3:  .long 0
.Lprefix_op:
    .short 2f-1f,3f-2f
1:  .byte 0x48,0xc7,0
2:  .ascii "    mov QWORD PTR [rax], "
3:  .long 0
.Lskip_prefix:
    .short 2f-1f,3f-2f
1:  add rax, 8
2:  .ascii "    add rax, 8\n"
3:  .long 0
.Lalloc_size:
    .short 1,2f-1f
    .byte 0xb9
1:  .ascii "    mov ecx, "
2:  .short 1,2f-1f
    .byte 0xbf
1:  .ascii "    mov edi, "
2:  .long 0
.Lallocate_op:
    .short 2f-1f,3f-2f
1:  .byte 0xe8
    .long 0
2:  .ascii "    call lean_alloc_object\n"
3:  .long 0
.Lheader_op:
    .short 2f-1f,3f-2f
1:  mov DWORD PTR [rax], 1
    .byte 0xc7,0x40,4
2:  .ascii "    mov DWORD PTR [rax], 1\n    mov DWORD PTR [rax+4], "
3:  .long 0
.Laddress_op:
    .short 2f-1f,3f-2f
1:  .byte 0x4c,0x8d,0x15
    .long 0
2:  .ascii "    lea r10, [rip+"
3:  .long 0
.Lclosure_op:
    .short 2f-1f,3f-2f
1:  mov [rax+8],r10
    .byte 0xc7,0x40,16
2:  .ascii "]\n    mov QWORD PTR [rax+8], r10\n    mov DWORD PTR [rax+16], "
3:  .long 0
.Limmediate_op:
    .short 2,2f-1f
    .byte 0x41,0xba
1:  .ascii "    mov r10d, "
2:  .long 0

.text
.Lcapture_ops:
    lea r8, [rip+.Lwin_load]
    cmp dword ptr [rip+target], 0
    je 1f
    lea r8, [rip+.Lsys_load]
1:  ret

# generate() appends the header, obtains the result, then assigns fields.
# 16 retains and 64 fields fit in 4 KiB of code and 64 KiB of text even
# with maximum-length symbols.
.Lemit_body:
    xor ebx, ebx
.Lretain_out:
    cmp ebx, [rip+nkeep]
    jae .Lallocate_out
    call .Lcapture_ops
    lea rdx, [rip+retains]
    movzx ebp, byte ptr [rdx+rbx]
    mov eax, ebp
    and eax, 63
    call .Lemit_op
    lea r8, [rip+.Lkeep_ops]
    mov eax, ebp
    shr eax, 6
    call .Lemit_op
    inc ebx
    jmp .Lretain_out
.Lallocate_out:
    cmp dword ptr [rip+with_target], 0
    jne 1f
    lea r8, [rip+.Lbeat_op]
    call .Lput_first
    call .Lfix_first
1:  lea r8, [rip+.Lalloc_size]
    mov eax, [rip+target]
    call .Lemit_op
    mov eax, [rip+with_target]
    add eax, [rip+field_count]
    lea eax, [rax*8+16]
    call .Limm32
    lea r8, [rip+.Lallocate_op]
    call .Lput_first
    cmp dword ptr [rip+with_target], 0
    je 2f
    call .Lfix_first
    jmp 3f
2:  lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
    mov [rip+fixups+4], edx
    lea r8, [rip+.Lprefix_op]
    call .Lput_first
    mov eax, [rip+field_count]
    lea eax, [rax*8+8]
    call .Limm32
    lea r8, [rip+.Lskip_prefix]
    call .Lput_first
3:  lea r8, [rip+.Lheader_op]
    call .Lput_first
    cmp dword ptr [rip+with_target], 0
    jne .Lcallback_out
    mov eax, [rip+object_tag]
    shl eax, 8
    or eax, [rip+field_count]
    shl eax, 16
    call .Limm32
    xor ebp, ebp
    jmp .Lbegin_fill
.Lcallback_out:
    mov eax, 0xf5000000
    call .Limm32
    lea r8, [rip+.Laddress_op]
    call .Lput_first
    lea rax, [rip+code+4]
    mov rdx, r12
    sub rdx, rax
    mov [rip+fixups+4], edx
    append callee
    lea r8, [rip+.Lclosure_op]
    call .Lput_first
    mov eax, [rip+field_count]
    shl eax, 16
    or eax, [rip+object_tag]
    call .Limm32
    mov ebp, 2
.Lbegin_fill:
    xor ebx, ebx
.Lfill_out:
    cmp ebx, [rip+field_count]
    jae .Lemit_done
    lea rdx, [rip+slots]
    movzx eax, byte ptr [rdx+rbx]
    cmp eax, 64
    je 1f
    call .Lcapture_ops
    call .Lemit_op
    jmp 2f
1:  lea r8, [rip+.Limmediate_op]
    call .Lput_first
    lea rdx, [rip+immediate]
    mov eax, [rdx+rbx*4]
    call .Limm32
2:  lea r8, [rip+.Lstore_fields]
    lea eax, [rbx+rbp]
    call .Lemit_op
    inc ebx
    jmp .Lfill_out
.Lemit_done:
    ret

# Reconstruct directly from opcodes, symbols and immediates. The caller
# regenerates and checks the complete input, including sizes and padding.
.Lread_body:
.Lretain_in:
    call .Lcapture_ops
    call .Lfind_op
    cmp eax, -1
    je .Lallocate_in
    mov ebx, eax
    lea r8, [rip+.Lkeep_ops]
    call .Lfind_op
    cmp eax, 1
    ja .Linvalid
    shl eax, 6
    or eax, ebx
    call .Ladd_keep
    jmp .Lretain_in
.Lallocate_in:
    lea r8, [rip+.Lbeat_op]
    call .Lfind_op
    neg eax                             # 0 constructor, 1 closure
    cmp dword ptr [rip+is_text], 0
    je 1f
    mov [rip+with_target], eax
    push rsi
    call .Lset_runtime
    pop rsi
    jmp 2f
1:  cmp eax, [rip+with_target]
    jne .Linvalid
2:  lea r8, [rip+.Lalloc_size]
    call .Lfind_op
    cmp eax, [rip+target]
    jne .Linvalid
    call .Lget_imm32
    mov ebx, eax
    lea r8, [rip+.Lallocate_op]
    call .Ltake_first
    cmp dword ptr [rip+with_target], 0
    jne 3f
    lea r8, [rip+.Lprefix_op]
    call .Ltake_first
    call .Lget_imm32
    sub ebx, 8
    cmp eax, ebx
    jne .Linvalid
    lea r8, [rip+.Lskip_prefix]
    call .Ltake_first
3:  lea r8, [rip+.Lheader_op]
    call .Ltake_first
    call .Lget_imm32
    cmp eax, 0xf5000000
    je .Lcallback_in
    cmp dword ptr [rip+with_target], 0
    jne .Linvalid
    test ax, ax
    jnz .Linvalid
    shr eax, 16
    movzx edx, al
    mov [rip+field_count], edx
    shr eax, 8
    mov [rip+object_tag], eax
    xor ebp, ebp
    jmp .Lbegin_read
.Lcallback_in:
    cmp dword ptr [rip+with_target], 1
    jne .Linvalid
    lea r8, [rip+.Laddress_op]
    call .Ltake_first
    cmp dword ptr [rip+is_text], 0
    je 1f
    call .Lcallee
1:  lea r8, [rip+.Lclosure_op]
    call .Ltake_first
    call .Lget_imm32
    movzx edx, ax
    mov [rip+object_tag], edx
    shr eax, 16
    mov [rip+field_count], eax
    mov ebp, 2
.Lbegin_read:
    call .Lvalid_shape
    mov eax, [rip+field_count]
    lea eax, [rax+rbp+1]
    shl eax, 3
    cmp eax, ebx
    jne .Linvalid
    xor ebx, ebx
.Lfill_in:
    cmp ebx, [rip+field_count]
    jae .Lread_done
    call .Lcapture_ops
    call .Lfind_op
    cmp eax, -1
    jne 1f
    lea r8, [rip+.Limmediate_op]
    call .Ltake_first
    call .Lget_imm32
    test eax, 1
    jz .Linvalid
    lea rdx, [rip+immediate]
    mov [rdx+rbx*4], eax
    mov eax, 64
1:  lea rdx, [rip+slots]
    mov [rdx+rbx], al
    lea r8, [rip+.Lstore_fields]
    call .Lfind_op
    lea edx, [rbx+rbp]
    cmp eax, edx
    jne .Linvalid
    inc ebx
    jmp .Lfill_in
.Lread_done:
    ret
