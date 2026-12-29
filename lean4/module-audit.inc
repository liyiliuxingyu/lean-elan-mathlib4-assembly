# SPDX-License-Identifier: Apache-2.0
# Read-only verification of every member in a reviewed Stage 102 module ZIP.
# A release's SHA256SUMS.txt covers each other member exactly once, including
# INDEX.tsv, licenses and documentation. Its own digest is compiled in here.
# The four-entry example has no checksum file. Embed its small manifest.
.intel_syntax noprefix
.section .rodata
ma_sums:    .asciz "SHA256SUMS.txt"
ma_w_sums:  .ascii "24d61da7b6097e8afae988cd31a44c67b844f04619518171b6d984af6df1ade8"
ma_l_sums:  .ascii "694a62fa7f2cc62c579614ab08c69a79525b9e5bf01583e2f868bb991c9bf32e"
ma_demo_sums:
    .ascii "72b5b72fd6b313adca0ac8ea6dad370d6df17baf422245690a684ea512faf6eb  INDEX.tsv\n"
    .ascii "8aeda5d79cec9d69b749888d86157dec877905cfd7345be3ea56c23e3b821adc  modules/m0000/m000000.o\n"
    .ascii "4d436cd2061efadef3eb58be4d9d2552960d93f25804ddccc76ea710ec21ebcd  modules/m0000/m000000.s\n"
    .ascii "0e377acb8479da964e8257c5e1c14a93ec6e478df5e88c4b64a8b06ca1ac1a50  modules/m0000/m000000.txt\n"
.equ MA_DEMO_SUMS_N,.-ma_demo_sums
ma_demo_ok: .ascii "MATCH - all 4 files verified (SHA-256).\n"
.equ MA_DEMO_OK_N,.-ma_demo_ok
ma_bulk_ok: .ascii "MATCH - all 36383 files verified (SHA-256).\n"
.equ MA_BULK_OK_N,.-ma_bulk_ok

.text
# RAX is the archive prefix selected by .Lma_open. Return writable manifest
# storage in RAX and length in ECX. No archive paths become host paths.
.Lma_manifest:
    cmp dword ptr [rip+ma_count],4
    je .Lma_demo_sums
    lea rdi,[rip+ma_sums]
    lea rsi,[rip+ma_w_sums]
    lea rdx,[rip+ma_windows]
    cmp rax,rdx
    je .Lma_get
    lea rsi,[rip+ma_l_sums]
    jmp .Lma_get
.Lma_demo_sums:
    sub rsp,8
    mov edi,OFFSET MA_DEMO_SUMS_N
    call ma_alloc
    add rsp,8
    mov rdi,rax
    lea rsi,[rip+ma_demo_sums]
    mov ecx,OFFSET MA_DEMO_SUMS_N
    rep movsb
    mov ecx,OFFSET MA_DEMO_SUMS_N
    ret

# Every manifest line is checked only after the manifest itself passes.
# ma_area is a single bounded buffer shared by successive .Lma_get calls.
# Do not print a success message until the last byte has passed.
.Lma_audit:
    mov r12,rax
    lea r13,[rax+rcx]
    mov r14d,[rip+ma_count]
    cmp r14d,4
    je 1f
    dec r14d                       # SHA256SUMS.txt already checked
1:  mov edi,MA_MAX
    call ma_alloc
    mov [rip+ma_area],rax
.Lma_line:
    lea rdi,[r12+66]
    cmp rdi,r13
    jae ma_fail
    cmp word ptr [r12+64],0x2020
    jne ma_fail
    mov rdx,rdi
1:  cmp rdx,r13
    jae ma_fail
    cmp byte ptr [rdx],0
    je ma_fail
    cmp byte ptr [rdx],10
    je 2f
    inc rdx
    jmp 1b
2:  cmp rdi,rdx
    je ma_fail
    mov byte ptr [rdx],0
    mov rsi,r12
    lea r12,[rdx+1]
    call .Lma_get
    dec r14d
    jnz .Lma_line
    cmp r12,r13
    jne ma_fail
    lea rdi,[rip+ma_bulk_ok]
    mov esi,OFFSET MA_BULK_OK_N
    cmp dword ptr [rip+ma_count],4
    jne 1f
    lea rdi,[rip+ma_demo_ok]
    mov esi,OFFSET MA_DEMO_OK_N
1:  call ma_print
    jmp ma_ok
