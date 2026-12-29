# SPDX-License-Identifier: Apache-2.0
# Both OS frontends use the same archive reader, index scan and digest checks.
# 1 = ASCII substring search, 2 = verify, 3 = extract, 4 = verify all.
# 5 = saved theorem by name, 6 = saved module, 7 = theorem prefix.
# Only the fixed filenames Code.s, Module.o, Listing.txt may be written.
.intel_syntax noprefix
.include "lean4/module-zip.inc"
.include "lean4/module-audit.inc"
.equ MA_OUT,4194304
.section .rodata
ma_intro:
    .ascii "Usage: lean-module --find INPUT.zip TEXT\n"
    .ascii "       lean-module --verify INPUT.zip MODULE\n"
    .ascii "       lean-module --verify-all INPUT.zip\n"
    .ascii "       lean-module --extract INPUT.zip MODULE NEW_FOLDER\n"
    .ascii "Use the reviewed LeanAsm module ZIPs or Example.zip. Exact names or IDs for verify/extract.\n"
    .ascii "Search output: module, ID, instructions, relocations. No input code is executed.\n"
    .ascii "       lean-module --theorem Theorems.tsv NAME\n"
    .ascii "       lean-module --prefix Theorems.tsv PREFIX\n"
    .ascii "       lean-module --proofs Theorems.tsv MODULE_OR_ID\n"
    .ascii "Saved v5 results. Unit columns: ID, module, Win/Linux instructions, Win/Linux relocations.\n"
.equ MA_INTRO_N,.-ma_intro
ma_problem:
    .ascii "Unsupported ZIP, checksum mismatch, invalid arguments, missing module or I/O error.\n"
.equ MA_PROBLEM_N,.-ma_problem
ma_checked:
    .ascii "MATCH - all three SHA-256 digests verified.\n"
.equ MA_CHECK_N,.-ma_checked
ma_done:
    .ascii "Wrote Code.s, Module.o and Listing.txt to a new folder.\n"
.equ MA_DONE_N,.-ma_done
ma_ext_s:   .asciz ".s"
ma_ext_o:   .asciz ".o"
ma_ext_txt: .asciz ".txt"

.bss
.balign 16
ma_query:    .skip 1024
ma_mode:     .skip 4
ma_matches:  .skip 4
ma_fields:   .skip 96
ma_saved:    .skip 96
ma_target:   .skip MA_PATH
ma_data:     .skip 24
ma_bytes:    .skip 12
ma_report:   .skip MA_OUT

.text
# A case-sensitive exact lookup avoids selecting a different module with the
# same case-folded name. --find folds only the ASCII letters A..Z.
.Lma_search:
    cmp dword ptr [rip+ma_mode],1
    je .Lma_substring
    lea rdi,[rip+ma_query]
1:  lodsb
    cmp al,[rdi]
    jne .Lma_no
    inc rdi
    test al,al
    jne 1b
    jmp .Lma_yes
.Lma_substring:
    mov r8,rsi
.Lma_again:
    mov rsi,r8
    lea rdi,[rip+ma_query]
.Lma_compare:
    movzx eax,byte ptr [rdi]
    test al,al
    je .Lma_yes
    movzx edx,byte ptr [rsi]
    test dl,dl
    jz .Lma_no
    lea ecx,[rax-65]
    cmp ecx,25
    ja 1f
    add eax,32
1:  lea ecx,[rdx-65]
    cmp ecx,25
    ja 2f
    add edx,32
2:  inc rsi
    inc rdi
    cmp eax,edx
    je .Lma_compare
    inc r8
    jmp .Lma_again
.Lma_yes:
    mov eax,1
    ret
.Lma_no:
    xor eax,eax
    ret

# Append one field followed by the supplied separator, including a bound on
# the last byte so a zero-length field cannot write one byte too far.
.Lma_emit:
    lea rcx,[rip+ma_report+MA_OUT]
1:  cmp rbx,rcx
    jae ma_fail
    lodsb
    test al,al
    jz 2f
    mov [rbx],al
    inc rbx
    jmp 1b
2:  mov [rbx],dl
    inc rbx
    ret

.macro ma_get_file number, suffix
    mov rsi,[rip+ma_saved+88]
    lea rdi,[rip+ma_target]
    lea rdx,[rdi+MA_PATH]
    call .Lma_copy
    lea rsi,[rip+\suffix]
    call .Lma_copy
    mov byte ptr [rdi],0
    lea rdi,[rip+ma_target]
    mov rsi,[rip+ma_saved+48+8*\number]
    call .Lma_get
    mov [rip+ma_data+8*\number],rax
    mov [rip+ma_bytes+4*\number],ecx
.endm

# Host jumps here with a 16-byte aligned stack. The full index has already
# passed its independent SHA-256 check before any field becomes a file name.
ma_process:
    cmp dword ptr [rip+ma_mode],5
    jae .Lmp_main
    cmp dword ptr [rip+ma_mode],4
    je 1f
    cmp byte ptr [rip+ma_query],0
    je ma_fail
1:  call .Lma_open
    cmp dword ptr [rip+ma_mode],4
    je .Lma_audit
    mov r12,rax
    lea r13,[rax+rcx]
    lea rbx,[rip+ma_report]
    lea rbp,[rip+ma_fields]
    xor r14d,r14d
.Lma_row:
    mov [rbp],r12
    mov ecx,1
.Lma_field:
    cmp r12,r13
    jae ma_fail
    mov al,[r12]
    inc r12
    cmp al,10
    je .Lma_row_done
    cmp al,9
    jne .Lma_field
    cmp ecx,12
    jae ma_fail
    mov byte ptr [r12-1],0
    mov [rbp+rcx*8],r12
    inc ecx
    jmp .Lma_field
.Lma_row_done:
    cmp ecx,12
    jne ma_fail
    mov byte ptr [r12-1],0
    inc r14d
    cmp r14d,1
    je .Lma_row_next
    mov r15,[rbp+88]
    mov rdx,r15
1:  cmp byte ptr [rdx],0
    je 2f
    cmp byte ptr [rdx],47
    jne 3f
    lea r15,[rdx+1]
3:  inc rdx
    jmp 1b
2:  mov rsi,[rbp]
    call .Lma_search
    test eax,eax
    jnz .Lma_found
    mov rsi,r15
    call .Lma_search
    test eax,eax
    jz .Lma_row_next
.Lma_found:
    inc dword ptr [rip+ma_matches]
    mov rsi,rbp
    lea rdi,[rip+ma_saved]
    mov ecx,12
    rep movsq
    mov edx,9
    mov rsi,[rbp]
    call .Lma_emit
    mov rsi,r15
    call .Lma_emit
    mov rsi,[rbp+72]
    call .Lma_emit
    mov edx,10
    mov rsi,[rbp+80]
    call .Lma_emit
.Lma_row_next:
    cmp r12,r13
    jb .Lma_row
    dec r14d
    cmp r14d,[rip+ma_rows]
    jne ma_fail
    cmp dword ptr [rip+ma_matches],0
    je ma_fail
    cmp dword ptr [rip+ma_mode],1
    je .Lma_display
    cmp dword ptr [rip+ma_matches],1
    jne ma_fail
    ma_get_file 0,ma_ext_s
    ma_get_file 1,ma_ext_o
    ma_get_file 2,ma_ext_txt
    cmp dword ptr [rip+ma_mode],3
    jne .Lma_display
    call ma_save
.Lma_display:
    lea rdi,[rip+ma_report]
    mov rsi,rbx
    sub rsi,rdi
    call ma_print
    cmp dword ptr [rip+ma_mode],1
    je ma_ok
    lea rdi,[rip+ma_checked]
    mov esi,OFFSET MA_CHECK_N
    call ma_print
    cmp dword ptr [rip+ma_mode],3
    jne ma_ok
    lea rdi,[rip+ma_done]
    mov esi,OFFSET MA_DONE_N
    call ma_print
    jmp ma_ok

.include "lean4/module-proofs.inc"
