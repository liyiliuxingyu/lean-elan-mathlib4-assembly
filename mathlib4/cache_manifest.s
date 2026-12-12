# SPDX-License-Identifier: Apache-2.0
# Exact lookups in the two pinned, independently sorted cache manifests.
.intel_syntax noprefix
.equ MATHLIB_ROWS, 6306
.equ TOTAL_ROWS, 6641
.section .rodata
.Lraw:
.incbin "catalog-full-corpus.tsv"
.Ldeps:
.incbin "cache-dependencies.tsv"
.Lend:

.bss
.balign 4
.Lindex_state: .skip 4                   # 0 empty, 1 building, 2 ready, 3 invalid
.Loffsets: .skip 4 * (TOTAL_ROWS + 1)

.text
.globl mathlib_cache_manifest_lookup_path
.type mathlib_cache_manifest_lookup_path,@function
# (ptr, len): relative import path with actual slash components and .olean suffix.
mathlib_cache_manifest_lookup_path:
    cmp rsi, 6
    jbe .Lmiss
    cmp word ptr [rdi+rsi-6], 0x6f2e    # .o
    jne .Lmiss
    cmp dword ptr [rdi+rsi-4], 0x6e61656c # lean
    jne .Lmiss
    sub rsi, 6
    mov r9d, 1
    jmp .Llookup
.size mathlib_cache_manifest_lookup_path,.-mathlib_cache_manifest_lookup_path

.globl mathlib_cache_manifest_lookup_utf8
.type mathlib_cache_manifest_lookup_utf8,@function
# (ptr, len): exact UTF-8 dot-separated manifest key. On success rax points
# to 21 filename bytes, rdx points to 64 digest bytes, ecx is the zero-based
# concatenated row ordinal. r8 points to the start of the module name (ending at
# rax-2, before the tab). Spans are not NUL-terminated. Zero rax on miss.
mathlib_cache_manifest_lookup_utf8:
    xor r9d, r9d
.Llookup:
    test rsi, rsi
    jz .Lmiss
    lea r10, [rip+.Lraw]
    lea r11, [rip+.Loffsets]
    cmp dword ptr [rip+.Lindex_state], 2
    je .Lready
    # The CLI is single-threaded. Publish the lazily initialized index safely
    # for other users of these two read-only lookup functions as well.
    xor eax, eax
    mov edx, 1
    lock cmpxchg dword ptr [rip+.Lindex_state], edx
    je .Lbuild
.Lwait:
    mov eax, [rip+.Lindex_state]
    cmp eax, 2
    je .Lready
    cmp eax, 3
    je .Lmiss
    pause
    jmp .Lwait
.Lbuild:
    xor ecx, ecx
    xor edx, edx
.Lrow:
    mov [r11+rcx*4], edx
    cmp ecx, MATHLIB_ROWS
    jne .Lcount
    cmp edx, .Ldeps-.Lraw
    jne .Linvalid
.Lcount:
    cmp ecx, TOTAL_ROWS
    je .Lcomplete
.Lnewline:
    cmp edx, .Lend-.Lraw
    jae .Linvalid
    inc edx
    cmp byte ptr [r10+rdx-1], 10
    jne .Lnewline
    inc ecx
    jmp .Lrow
.Lcomplete:
    cmp edx, .Lend-.Lraw
    jne .Linvalid
    mov dword ptr [rip+.Lindex_state], 2
.Lready:
    push rbx
    push rbp
    push r12
    # Both tables are sorted separately by their first column.
    xor ebx, ebx                        # low inclusive
    mov ebp, MATHLIB_ROWS               # high exclusive
    xor r12d, r12d                      # table number
.Lsearch:
    cmp ebx, ebp
    jae .Lnext_table
    lea ecx, [rbx+rbp]
    shr ecx, 1                          # candidate row ordinal
    mov eax, [r11+rcx*4]
    lea r8, [r10+rax]                   # candidate key
    xor edx, edx
.Lcompare:
    cmp rdx, rsi
    je .Lkey_end
    movzx eax, byte ptr [rdi+rdx]
    test r9d, r9d
    jz .Lkey_byte
    cmp al, '.'                         # literal dots are not component separators
    je .Lnot_found
    cmp al, '/'
    jne .Lkey_byte
    mov al, '.'
.Lkey_byte:
    cmp byte ptr [r8+rdx], 9           # shorter manifest key sorts first
    je .Labove
    cmp al, [r8+rdx]
    jb .Lbelow
    ja .Labove
    inc rdx
    jmp .Lcompare
.Lkey_end:
    cmp byte ptr [r8+rdx], 9
    jne .Lbelow
    lea rax, [r8+rdx+1]
    lea rdx, [rax+22]
    jmp .Lreturn
.Labove:
    lea ebx, [rcx+1]
    jmp .Lsearch
.Lbelow:
    mov ebp, ecx
    jmp .Lsearch
.Lnext_table:
    test r12d, r12d
    jnz .Lnot_found
    inc r12d
    mov ebx, MATHLIB_ROWS
    mov ebp, TOTAL_ROWS
    jmp .Lsearch
.Lnot_found:
    xor eax, eax
.Lreturn:
    pop r12
    pop rbp
    pop rbx
    ret
.Linvalid:
    mov dword ptr [rip+.Lindex_state], 3
.Lmiss:
    xor eax, eax
    ret
.size mathlib_cache_manifest_lookup_utf8,.-mathlib_cache_manifest_lookup_utf8
.section .note.GNU-stack,"",@progbits
