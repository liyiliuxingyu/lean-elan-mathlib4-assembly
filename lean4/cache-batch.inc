# SPDX-License-Identifier: Apache-2.0
# Check each theorem as an independent root, sharing the immutable inputs
# only. In stream mode no implicit or explicit dependency set is used.
.include "v5_stream.inc"
.section .rodata
.Lcb_all: .asciz "--all"
.Lcb_list: .asciz "--batch"
.Lcb_checked: .asciz "checked"
.Lcb_unknown: .asciz "unsupported"
.Lcb_rejected: .asciz "rejected"

.bss
.balign 8
.Lcb_ordinal: .quad 0
.Lcb_counts: .skip 24
.Lcb_mode: .byte 0
.Lcb_any: .byte 0
.Lcb_failed: .byte 0
.text
.Lcb_stream_args:
    mov rsi,[rsp+16]
    lea rdi,[rip+.Lcb_list]
    mov ecx,8
    repe cmpsb
    jne .Lusage
    mov byte ptr [rip+.Lcb_mode],2
.Lcb_read:
    call catalog_input_next
    test rax,rax
    js .Lcb_paths
    jz .Lcb_end
    cmp byte ptr [rax],0
    je .Lcb_paths
    mov rdi,rax
    lea r12,[rip+.Lmodules]
    mov rsi,r12
    call .Lmap_module
    test eax,eax
    jnz .Lbad
    mov qword ptr [rip+.Lnmodules],1
    jmp .Lmodules_ready

.Lcb_group:
    # The last loaded dependency may have replaced the metadata reader's
    # temporary region table. Select the root again for rendering names.
    lea r12,[rip+.Lmodules]
    mov rcx,[r12+V5_COUNT]
    mov [rip+.Lvp_count],rcx
    lea rsi,[r12+V5_REGIONS]
    lea rdi,[rip+.Lvp_regions]
    imul rcx,rcx,VP_WIDTH/8
    rep movsq
    mov [rip+.Lvp_end],rdi
    mov qword ptr [rip+.Lcb_ordinal],0
    lea rdi,[rip+.Lcb_counts]
    mov ecx,3
    xor eax,eax
    rep stosq

.Lcb_reset:
    # The cleanup path released all owned objects and checked the live
    # counter. Retire borrowed descriptors, rule keys, frames and slots,
    # including any partially constructed record from a failed check.
    lea rdi,[rip+.Lrecords]
    mov ecx,(.Lscans-.Lrecords)/8
    xor eax,eax
    rep stosq
.Lcb_next:
    lea r14,[rip+.Lmodules+MODULE_VIEW]
    mov rsi,[rip+.Lcb_ordinal]
    cmp rsi,[r14+VIEW_COUNT]
    jae .Lcb_summary
    mov rdi,r14
    lea rbp,[rip+.Lroot]
    mov rdx,rbp
    call mathlib_olean_record
    cmp eax,1
    jne .Lbad
    cmp qword ptr [rbp+RESULT_KIND],2
    je .Lverify_one
    inc qword ptr [rip+.Lcb_ordinal]
    jmp .Lcb_next

.Lcb_result:
    cmp ebx,2
    ja .Linternal
    lea rdi,[rip+.Lcb_counts]
    inc qword ptr [rdi+rbx*8]
    mov byte ptr [rip+.Lcb_any],1
    lea rsi,[rip+.Lcb_checked]
    test ebx,ebx
    jz .Lcb_label
    mov byte ptr [rip+.Lcb_failed],1
    lea rsi,[rip+.Lcb_unknown]
    lea rdi,[rip+.Lcb_rejected]
    cmp ebx,2
    cmove rsi,rdi
.Lcb_label:
    call .Lvp_text
    vp_emit .Lvp_field
    mov rdi,[rip+.Lmodules+MODULE_VIEW+VIEW_NAMES]
    mov rcx,[rip+.Lcb_ordinal]
    mov r8,[rdi+rcx*8]
    call .Lvp_render
    lea rsi,[rip+.Lvp_name]
    mov rdx,[rip+.Lvp_name_size]
    call .Lvp_append
    vp_emit .Lvp_stop
    inc qword ptr [rip+.Lcb_ordinal]
    jmp .Lcb_reset

.Lcb_summary:
    vp_emit .Lvp_tsv
    vp_emit .Lvp_field
    lea rbx,[rip+.Lcb_counts]
    mov rax,[rbx]
    add rax,[rbx+8]
    add rax,[rbx+16]
    call .Lvp_uint
    xor ebp,ebp
1:  vp_emit .Lvp_field
    mov rax,[rbx+rbp*8]
    call .Lvp_uint
    inc ebp
    cmp ebp,3
    jb 1b
    vp_emit .Lvp_stop
    cmp byte ptr [rip+.Lcb_mode],2
    jne .Lcb_end
    call .Lvp_unmap
    jmp .Lcb_read

.Lcb_end:
    call .Lvp_flush
    mov edi,1
    cmp byte ptr [rip+.Lcb_any],0
    je .Lexit
    movzx edi,byte ptr [rip+.Lcb_failed]
    jmp .Lexit
