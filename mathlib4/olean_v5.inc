# SPDX-License-Identifier: Apache-2.0
# Opt-in metadata reader for the two builds present in the 4.39 nightly
# distribution. Not linked into the theorem checker, decompressor or catalog.
# Only imports, declaration names and ConstantInfo tags are interpreted.
.section .rodata
.Lv5_nightly:
    .asciz "4.39.0-nightly-2026-12-19"
    .zero 33-(.-.Lv5_nightly)
    .ascii "d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
.Lv5_pre:
    .asciz "4.39.0-pre"
    .zero 33-(.-.Lv5_pre)
    .ascii "fed0884904026e1ec30c1dc41ea8f0be88d9ad12"
.text
.globl mathlib_olean_parse_v5_metadata
mathlib_olean_parse_v5_metadata:
    cmp rsi, 184
    jb .Linvalid_image
    cmp dword ptr [rdi], 0x61656c6f
    jne .Linvalid_image
    cmp word ptr [rdi+4], 0x056e
    jne .Linvalid_image
    cmp byte ptr [rdi+6], 0
    jne .Linvalid_image
    lea r8, [rip+.Lv5_nightly]
    lea r9, [rip+.Lv5_pre]
    cmp byte ptr [rdi+14], 'p'
    cmove r8, r9
    xor ecx, ecx
1:  mov al, [r8+rcx]
    cmp al, [rdi+rcx+7]
    jne .Linvalid_image
    inc ecx
    cmp ecx, 73
    jb 1b
    lea rax, [rsi-104]
    cmp [rdi+88], rax
    jne .Linvalid_image
    mov rax, rdi
    add rax, rsi
    jc .Linvalid_image
    mov rax, [rdi+80]
    test rax, rax
    jz .Linvalid_image
    test al, 7
    jnz .Linvalid_image
    mov rcx, rax
    add rcx, rsi
    jc .Linvalid_image
    mov [rdx+VIEW_BASE], rax
    mov [rdx+VIEW_MAPPING], rdi
    mov [rdx+VIEW_SIZE], rsi
    mov rax, [rdi+96]
    mov rdi, rdx
    push r12
    mov r10d, 65
    call .Lpointer
    test rax, rax
    jz .Lbad_view
    cmp dword ptr [rax+4], 0x00070041  # ModuleData, 7 pointers + one Bool
    jne .Lbad_view
    cmp byte ptr [rax+64], 1
    ja .Lbad_view
    jmp .Lread_module_arrays
