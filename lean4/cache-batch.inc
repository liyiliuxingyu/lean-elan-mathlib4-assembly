# SPDX-License-Identifier: Apache-2.0
# Check each theorem as an independent root, sharing the immutable inputs
# only. In stream mode no implicit or explicit dependency set is used.
.include "v5_stream.inc"
.section .rodata
.Lcb_all: .asciz "--all"
.Lcb_list: .asciz "--batch"
.Lcb_closure: .asciz "--closure"
.Lcb_library: .asciz "--library"
.Lcb_unit: .asciz "unit"
.Lcb_root: .asciz "-"
.Lcb_checked: .asciz "checked"
.Lpx_label: .asciz "conditional-propext"
.Lcb_unknown: .asciz "unsupported"
.Lcb_rejected: .asciz "rejected"

.bss
.balign 8
.Lcb_current: .quad 0
.Lcb_view: .quad 0
.Lcb_requested: .quad 0
.Lcb_ordinal: .quad 0
.Lcb_counts: .skip 32
.Lcb_mode: .byte 0
.Lcb_any: .byte 0
.Lcb_failed: .byte 0
.Lcb_status: .byte 0
.text
# Read NUL-ended *module names*, never paths or declarations. Validate the
# complete input and graph before writing any results. Additional imports
# may be mapped but only the requested modules are reported, in order.
.Lcb_library_args:
    mov rsi,[rsp+24]
    lea rdi,[rip+.Lpath_flag]
    mov ecx,12
    repe cmpsb
    jne .Lusage
    lea rdi,[rsp+40]                  # envp follows three arguments
    add rdi,[rip+.Lwhy_offset]
    call .Lget_path
    mov byte ptr [rip+.Lcb_mode],4
.Lcb_library_read:
    call catalog_input_next
    test rax,rax
    js .Lcb_modules
    jz .Lcb_library_done
    mov rcx,[rip+.Lnmodules]
    cmp rcx,MAX_MODULES
    jae .Lcb_modules
    shl rcx,9
    lea r12,[rip+.Lmodules]
    add r12,rcx
    mov rdi,rax
    mov rsi,r12
    call .Lmodule_spec
    test rax,rax
    jz .Lcb_modules
    mov rsi,rax
    mov rdi,[rip+.Lauto_path]
    lea rdx,[rip+.Lauto_file]
    xor ecx,ecx
    call mathlib_olean_resolve
    cmp eax,1
    jne .Lbad
    lea rdi,[rip+.Lauto_file]
    mov rsi,r12
    call .Lmap_module
    test eax,eax
    jnz .Lbad
    inc qword ptr [rip+.Lnmodules]
    jmp .Lcb_library_read
.Lcb_library_done:
    mov rax,[rip+.Lnmodules]
    test rax,rax
    jz .Lcb_modules
    mov [rip+.Lcb_requested],rax
    jmp .Lmodules_ready
.Lcb_stream_args:
    mov rsi,[rsp+16]
    lea rdi,[rip+.Lpacked_flag]
    mov ecx,17
    repe cmpsb
    je .Lpack_read_graph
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
    mov rax,[rip+.Lcb_current]
    shl rax,9
    lea r12,[rip+.Lmodules]
    add r12,rax
    lea rax,[r12+MODULE_VIEW]
    mov [rip+.Lcb_view],rax
    cmp byte ptr [rip+.Lcb_mode],3
    jb .Lcb_regions
    vp_emit .Lcb_unit
    vp_emit .Lvp_field
    mov rax,[rip+.Lcb_current]
    call .Lvp_uint
    vp_emit .Lvp_field
    lea rsi,[r12+MODULE_PATH]
    cmp qword ptr [r12+MODULE_PATH_LEN],0
    jne .Lcb_path_ready
    lea rsi,[rip+.Lcb_root]
.Lcb_path_ready:
    call .Lvp_text
    vp_emit .Lvp_stop
.Lcb_regions:
    mov rcx,[r12+V5_COUNT]
    mov [rip+.Lvp_count],rcx
    lea rsi,[r12+V5_REGIONS]
    lea rdi,[rip+.Lvp_regions]
    imul rcx,rcx,VP_WIDTH/8
    rep movsq
    mov [rip+.Lvp_end],rdi
    mov qword ptr [rip+.Lcb_ordinal],0
    lea rdi,[rip+.Lcb_counts]
    mov ecx,4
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
    mov r14,[rip+.Lcb_view]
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
    mov [rip+.Lcb_status],bl           # the name renderer uses RBX
    lea rdi,[rip+.Lcb_counts]
    test ebx,ebx
    jnz .Lpx_ordinary
    cmp qword ptr [rip+.Lpx_symbol],0
    je .Lpx_ordinary
    inc qword ptr [rdi+24]
    mov byte ptr [rip+.Lcb_any],1
    mov byte ptr [rip+.Lcb_failed],1
    lea rsi,[rip+.Lpx_label]
    jmp .Lcb_label
.Lpx_ordinary:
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
    mov rdi,[rip+.Lcb_view]
    mov rdi,[rdi+VIEW_NAMES]
    mov rcx,[rip+.Lcb_ordinal]
    mov r8,[rdi+rcx*8]
    call .Lvp_render
    lea rsi,[rip+.Lvp_name]
    mov rdx,[rip+.Lvp_name_size]
    call .Lvp_append
    cmp qword ptr [rip+.Lwhy_offset],0
    je .Lcb_no_issue
    cmp byte ptr [rip+.Lcb_status],0
    je .Lcb_no_issue
    call .Lwhy_columns
.Lcb_no_issue:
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
    add rax,[rbx+24]
    call .Lvp_uint
    xor ebp,ebp
1:  vp_emit .Lvp_field
    mov rax,[rbx+rbp*8]
    call .Lvp_uint
    inc ebp
    cmp ebp,3
    jb 1b
    cmp byte ptr [rip+.Lpx_enabled],0
    je .Lpx_normal_end
    vp_emit .Lvp_field
    mov rax,[rbx+24]
    call .Lvp_uint
.Lpx_normal_end:
    vp_emit .Lvp_stop
    cmp byte ptr [rip+.Lcb_mode],3
    jb .Lcb_next_file
    call .Lvp_flush
    inc qword ptr [rip+.Lcb_current]
    mov rax,[rip+.Lcb_current]
    cmp rax,[rip+.Lcb_requested]
    jb .Lcb_group
    jmp .Lcb_end
.Lcb_next_file:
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

# Preserve the named query's original exit and stderr behavior.
.Lwhy_single:
    push rbx
    vp_emit .Lwhy_issue
    call .Lwhy_columns
    vp_emit .Lvp_stop
    call .Lvp_flush
    pop rbx
    ret

# Render only after the verdict and the live object check. Never pass a
# serialized address to the output helper or retain it beyond this root.
.Lwhy_columns:
    sub rsp,8
    vp_emit .Lvp_field
    mov rsi,[rip+.Lwhy_phase]
    call .Lvp_text
    vp_emit .Lvp_field
    mov rsi,[rip+.Lroot+WHY_REASON]
    call .Lvp_text
    vp_emit .Lvp_field
    mov rsi,[rip+.Lroot+WHY_NAME]
    cmp rsi,1
    jbe .Lwhy_dash
    mov rdi,[rip+.Lroot+WHY_VIEW]
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lwhy_dash
    mov edx,eax
    lea rsi,[rip+.Lname_space]
    call .Lvp_append
    add rsp,8
    ret
.Lwhy_dash:
    vp_emit .Lcb_root
    add rsp,8
    ret
