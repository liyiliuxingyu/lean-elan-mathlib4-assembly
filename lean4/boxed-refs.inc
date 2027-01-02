# SPDX-License-Identifier: Apache-2.0
# Lean 4.39 boxed subset. Memory is owned by this library only.
# Header: int32 refcount, uint16 size/reserved, uint8 other, uint8 tag.
# Captured objects start at +24. Constructor objects start at +8.
box_enter lean_alloc_ctor,32,rbx,r12,r13
    first rbx
    second r12d
    third r13
    cmp ebx,243
    ja .Lbad_ctor
    cmp r12d,255
    ja .Lbad_ctor
    cmp r13d,1023
    ja .Lbad_ctor
    mov r13d,r13d
    lea r10,[r13+r12*8+8]
    arg1 r10
    call asm_box_alloc
    mov qword ptr [rax],1
    mov [rax+6],r12b
    mov [rax+7],bl
    # Default every as-yet unassigned object to lean_box(0).
    test r12d,r12d
    jz .Lnew_ctor
.Linit_fields:
    mov qword ptr [rax+r12*8],1
    dec r12d
    jnz .Linit_fields
    jmp .Lnew_ctor
.Lbad_ctor:
    arg1 83
    call asm_box_fault
.Lnew_ctor:
box_leave lean_alloc_ctor,32,r13,r12,rbx

box_enter lean_alloc_closure,32,rbx,r12,r13
    first rbx
    second r12d
    third r13
    test rbx,rbx
    jz .Lbad_closure
    cmp r12d,65535
    ja .Lbad_closure
    cmp r13d,r12d
    jae .Lbad_closure
    mov r13d,r13d
    lea r10,[r13*8+24]
    arg1 r10
    call asm_box_alloc
    mov qword ptr [rax],1
    mov byte ptr [rax+7],245
    mov [rax+8],rbx
    mov qword ptr [rax+16],0
    mov [rax+16],r12w
    mov [rax+18],r13w
    test r13d,r13d
    jz .Lnew_closure
.Linit_captures:
    mov qword ptr [rax+r13*8+16],1
    dec r13d
    jnz .Linit_captures
    jmp .Lnew_closure
.Lbad_closure:
    arg1 84
    call asm_box_fault
.Lnew_closure:
box_leave lean_alloc_closure,32,r13,r12,rbx

box_enter lean_inc_ref
    jmp lean_inc
box_end lean_inc_ref
box_enter lean_inc
    first r10
    test r10b,1
    jnz .Linc_done
    mov eax,[r10]
    test eax,eax
    jle .Linc_other
    add dword ptr [r10],1
    jmp .Linc_done
.Linc_other:
    cmp eax,0x90000000
    jbe .Linc_done
    lock sub dword ptr [r10],1
.Linc_done:
box_leave lean_inc

# Decrement one owned reference. Return nonzero only to the last owner.
# Positive counts are single-threaded. Negative counts use the same
# sticky boundaries as LEAN_RC_STICKY and LEAN_RC_STICKY_DROP.
box_enter asm_box_last
    first r10
    xor eax,eax
    test r10b,1
    jnz .Llast_done
    mov r11d,[r10]
    test r11d,r11d
    jle .Llast_other
    sub dword ptr [r10],1
    sete al
    jmp .Llast_done
.Llast_other:
    cmp r11d,0xa0000000
    jbe .Llast_done
    lock add dword ptr [r10],1
    sete al
.Llast_done:
box_leave asm_box_last

box_enter lean_dec_ref
    jmp lean_dec
box_end lean_dec_ref
box_enter lean_dec_ref_cold
    jmp lean_dec
box_end lean_dec_ref_cold

# Iterative release. A last-owner slot becomes its own pending-list node
# until all its outgoing edges have been accounted for. Prefix links are
# private to this heap, not overlapping any Lean payload or header.
box_enter lean_dec,32,rbx,r12,r13,r14,r15
    first rbx
    call asm_box_last
    test eax,eax
    jz .Ldec_done
    xor r12d,r12d
.Ldestroy:
    movzx eax,byte ptr [rbx+7]
    cmp eax,245
    je .Lclosure_fields
    cmp eax,243
    ja .Lbad_tag
    movzx r13d,byte ptr [rbx+6]
    lea r14,[rbx+8]
    jmp .Lchildren
.Lclosure_fields:
    movzx r13d,word ptr [rbx+18]
    lea r14,[rbx+24]
.Lchildren:
    test r13d,r13d
    jz .Lno_children
    dec r13d
    mov r15,[r14+r13*8]
    arg1 r15
    call asm_box_last
    test eax,eax
    jz .Lchildren
    mov [r15-8],r12
    mov r12,r15
    jmp .Lchildren
.Lno_children:
    arg1 rbx
    call asm_box_free
    test r12,r12
    jz .Ldec_done
    mov rbx,r12
    mov r12,[r12-8]
    jmp .Ldestroy
.Lbad_tag:
    arg1 85
    call asm_box_fault
.Ldec_done:
box_leave lean_dec,32,r15,r14,r13,r12,rbx

# Convert a graph to shared counts before publishing it. Only the
# publishing thread can see its ST nodes during this traversal. Already
# shared and persistent nodes are neither traversed nor relinked. Mark
# each node before pushing it so repeated edges and cycles are harmless.
.macro enqueue obj, head
    test \obj,1
    jnz 9f
    mov eax,[\obj]
    test eax,eax
    jle 7f
    neg eax
    jmp 8f
7:  cmp eax,0x80000000
    jb 9f
    cmp eax,0x80010000
    ja 9f
    mov eax,0x90000000
8:  mov [\obj],eax
    mov [\obj-8],\head
    mov \head,\obj
9:
.endm

box_enter lean_mark_mt,40,rbx,r12
    first r10
    xor r12d,r12d
    enqueue r10,r12
.Lmark_next:
    test r12,r12
    jz .Lmarked
    mov rbx,r12
    mov r12,[rbx-8]
    mov qword ptr [rbx-8],0
    movzx eax,byte ptr [rbx+7]
    cmp eax,245
    je .Lmark_caps
    cmp eax,243
    ja .Lmark_tag
    movzx ecx,byte ptr [rbx+6]
    add rbx,8
    jmp .Lmark_children
.Lmark_caps:
    movzx ecx,word ptr [rbx+18]
    add rbx,24
.Lmark_children:
    test ecx,ecx
    jz .Lmark_next
    dec ecx
    mov r10,[rbx+rcx*8]
    enqueue r10,r12
    jmp .Lmark_children
.Lmark_tag:
    arg1 85
    call asm_box_fault
.Lmarked:
box_leave lean_mark_mt,40,r12,rbx
