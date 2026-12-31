# SPDX-License-Identifier: Apache-2.0
# Built only into lean-v5-check. Reuse the independent v5 loader and retain
# one set of read-only regions per module until process exit. The older
# checker, archive tools and public metadata reader do not see this ABI.
.bss
.balign 8
.Lvp_imports: .quad 0
.Lvp_total: .quad 0
.Lvp_public: .byte 0
.equ V5_LIBRARY_STREAM,1
.include "v5_regions.inc"
.include "v5_records.inc"

.equ V5_COUNT, MODULE_PATH_LEN+8
.equ V5_REGIONS, V5_COUNT+8
.if V5_REGIONS+3*VP_WIDTH > MODULE_BYTES
.error "v5 regions exceed module slot"
.endif

.text
.Lvp_bad:
.Lvp_file_error:
    jmp .Lbad

# RDI = path to the first part. RSI = zero-initialized module entry.
.Lmap_module:
.ifdef STRUCTURE_DEFAULT
    mov qword ptr [rip+.Lap_provider],0
.endif
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    push rsi
    call .Lvp_load
    xor ebp,ebp
1:  cmp rbp,[rip+.Lvp_total]
    jae 2f
    call .Lvp_record
    inc rbp
    jmp 1b
2:  pop rdi
    # RESULT_RECORD holds the already checked mapped object, RESULT_TYPE
    # and RESULT_PROOF retain saved addresses. Both translation bases in
    # the common view stay zero; no offset is a dereferenceable pointer.
    mov rax,[rip+.Lvp_names]
    mov [rdi+MODULE_VIEW+VIEW_NAMES],rax
    mov rax,[rip+.Lvp_constants]
    mov [rdi+MODULE_VIEW+VIEW_CONSTANTS],rax
    mov rax,[rip+.Lvp_total]
    mov [rdi+MODULE_VIEW+VIEW_COUNT],rax
    mov rax,[rip+.Lvp_imports]
    mov [rdi+MODULE_VIEW+VIEW_IMPORTS],rax
    mov rax,[rip+.Lvp_import_data]
    mov [rdi+MODULE_VIEW+VIEW_IMPORT_DATA],rax
    mov rcx,[rip+.Lvp_count]
    mov [rdi+V5_COUNT],rcx
    imul rcx,rcx,VP_WIDTH/8
    add rdi,V5_REGIONS
    lea rsi,[rip+.Lvp_regions]
    rep movsq
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    xor eax,eax
    ret

# RDI = checked module view, RAX = saved address, RCX = minimum length.
# Return RAX = host pointer or zero, RCX = remaining bytes in that part.
# In particular a name cannot run into a later mapping or a padding gap.
.globl mathlib_v5_address
.hidden mathlib_v5_address
.type mathlib_v5_address,@function
mathlib_v5_address:
    push rdx
    push r11
    test al,7
    jnz .Lcv_bad
    mov rdx,[rdi+V5_COUNT-MODULE_VIEW]
    imul rdx,rdx,VP_WIDTH
    lea r11,[rdi+V5_REGIONS-MODULE_VIEW]
.Lcv_previous:
    test rdx,rdx
    jz .Lcv_bad
    sub rdx,VP_WIDTH
    cmp rax,[r11+rdx+VP_BASE]
    jb .Lcv_previous
    add r11,rdx
    sub rax,[r11+VP_BASE]
    cmp rax,VP_HEADER
    jb .Lcv_bad
    mov rdx,[r11+VP_SIZE]
    sub rdx,rax
    jc .Lcv_bad
    cmp rdx,rcx
    jb .Lcv_bad
    mov rcx,rdx
    add rax,[r11+VP_MAP]
    pop r11
    pop rdx
    ret
.Lcv_bad:
    xor eax,eax
    pop r11
    pop rdx
    ret
.size mathlib_v5_address,.-mathlib_v5_address
