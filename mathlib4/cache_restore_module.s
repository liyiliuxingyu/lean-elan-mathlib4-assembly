# SPDX-License-Identifier: Apache-2.0
# Restore or replay the union of the import closures of pinned Mathlib v4.19.0 modules.
.intel_syntax noprefix
.include "olean_layout.inc"
.equ MODULE_COUNT, 6641
.section .rodata
.Lunknown:    .asciz "mathlib-ltar: unknown pinned cache module: "
.Lio:         .asciz "mathlib-ltar: cannot read pinned archive: "
.Ldigest:     .asciz "mathlib-ltar: SHA-256 mismatch in pinned archive: "
.Limports:    .asciz "mathlib-ltar: invalid compiled imports in archive: "
.Lcore:       .asciz "mathlib-ltar: missing or incompatible toolchain module: "
.Linvalid:    .asciz "mathlib-ltar: cannot replay pinned module: "
.Ldirectory:  .asciz "mathlib-ltar: cannot open archive or Lean library directory\n"
.section .bss
.balign 8
.Larchive_fd: .skip 8
.Lcore_fd:    .skip 8
.Lcount:      .skip 8
.Lcurrent:    .skip 8
.Lvisit_error:.skip 8
.Lqueue:      .skip 8 * (MODULE_COUNT + 1)
.Lrows:       .skip 24 * MODULE_COUNT   # row id -> (filename, digest, module name)
.Lemit:       .skip 8
.Lunverified: .skip 4
.Lmessage:    .skip 4352

.text
.globl mathlib_cache_restore_modules
.hidden mathlib_cache_restore_modules
.type mathlib_cache_restore_modules,@function
# Single-use CLI entry: destination, archive directory, lib/lean, terminated roots.
# Returns a NUL-terminated diagnostic, or NULL after publication.
mathlib_cache_restore_modules:
    jmp .Lmodules
.size mathlib_cache_restore_modules,.-mathlib_cache_restore_modules

.globl mathlib_cache_replay_modules
.hidden mathlib_cache_replay_modules
.type mathlib_cache_replay_modules,@function
# Single-use CLI: archive dir, lib/lean, roots, emit. Returns diagnostic or
# NULL in rax and, on success, whether any proof was unverified in edx.
mathlib_cache_replay_modules:
    mov [rip+.Lemit], rcx
    mov rcx, rdx
    mov rdx, rsi
    mov rsi, rdi
    xor edi, edi
.Lmodules:
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r12, rdi
    mov r13, rcx
    mov r14, rsi
    mov r15, rdx
.Lroot:
    mov rdi, [r13]
    test rdi, rdi
    jz .Ldirectories
    xor esi, esi
.Lroot_len:
    cmp byte ptr [rdi+rsi], 0
    je .Lfind_root
    inc rsi
    jmp .Lroot_len
.Lfind_root:
    mov rbx, rsi
    call mathlib_cache_manifest_lookup_utf8
    test rax, rax
    jz .Lbad_root
    call .Lenqueue
    add r13, 8
    jmp .Lroot
.Lbad_root:
    lea rdi, [rip+.Lunknown]
    mov rsi, [r13]
    mov rdx, rbx
    call .Ldescribe
    jmp .Lreturn
.Ldirectories:
    mov rsi, r14
    call .Lopen_dir
    test rax, rax
    js .Lbad_dir
    mov [rip+.Larchive_fd], rax
    mov rsi, r15
    call .Lopen_dir
    test rax, rax
    js .Lbad_core_dir
    mov [rip+.Lcore_fd], rax
    test r12, r12
    jnz .Lrestore
    call .Lreplay_closure
    jmp .Lclose_core
.Lrestore:
    mov rdi, r12
    lea rsi, [rip+.Lqueue]
    mov edx, 1
    lea rcx, [rip+.Lload]
    lea r8, [rip+.Lscan_image]
    call mathlib_ltar_restore_custom
.Lclose_core:
    mov rbx, rax
    mov rdi, [rip+.Lcore_fd]
    mov eax, 3
    syscall
.Lclose_archives:
    mov rdi, [rip+.Larchive_fd]
    mov eax, 3
    syscall
    mov rax, rbx
.Lreturn:
    mov edx, [rip+.Lunverified]
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.Lbad_core_dir:
    lea rbx, [rip+.Ldirectory]
    jmp .Lclose_archives
.Lbad_dir:
    lea rax, [rip+.Ldirectory]
    jmp .Lreturn
.Lopen_dir:
    mov eax, 257                       # openat(AT_FDCWD, path, O_DIRECTORY|O_CLOEXEC)
    mov edi, -100
    mov edx, 0x90000
    syscall
    cmp rax, -4
    je .Lopen_dir
    ret

# Both manifest lookups return a unique bounded row id, filename, digest and key.
# Mark a row when enqueuing it. Diamonds, duplicate imports and repeated roots
# retain exactly one work item. The slots after the tail are initially NULL.
.Lenqueue:
    mov r10, r8
    lea r8, [rip+.Lrows]
    imul rcx, rcx, 24
    add r8, rcx
    cmp qword ptr [r8], 0
    jne .Lqueued
    mov [r8], rax
    mov [r8+8], rdx
    mov [r8+16], r10
    mov rcx, [rip+.Lcount]
    lea r9, [rip+.Lqueue]
    mov [r9+rcx*8], r8
    inc qword ptr [rip+.Lcount]
.Lqueued:
    xor eax, eax
    ret

# The caller owns each verified private snapshot from this loader.
.Lload:
    push rbx
    mov rbx, rdi
    mov [rip+.Lcurrent], rbx
    mov rcx, rsi                       # output mmap
    mov r8, rdx                        # output length
    mov rdi, [rip+.Larchive_fd]
    mov rsi, [rbx]
    mov rdx, [rbx+8]
    call mathlib_cache_snapshot
    test eax, eax
    jz .Lload_return
    lea rdi, [rip+.Lio]
    cmp eax, -2
    jne .Larchive_error
    lea rdi, [rip+.Ldigest]
.Larchive_error:
    mov rsi, [rbx]
    mov edx, 21
    call .Ldescribe
    mov rdx, rax
    mov eax, -1
.Lload_return:
    pop rbx
    ret

# Replay breadth-first from authenticated memory. No member is written to disk.
# The queue grows in .Ldependency. Each selected row has one queue slot.
.Lreplay_closure:
    push rbx
    push r12
    push r13
    sub rsp, VIEW_BYTES+16
    lea r12, [rip+.Lqueue]
.Lreplay_next:
    mov r13, [r12]
    test r13, r13
    jz .Lcomplete
    mov rdi, r13
    lea rsi, [rsp+VIEW_BYTES]
    lea rdx, [rsp+VIEW_BYTES+8]
    call .Lload
    test eax, eax
    jnz .Lread_error
    mov rdi, [rsp+VIEW_BYTES]
    mov rsi, [rsp+VIEW_BYTES+8]
    mov rdx, rsp
    call mathlib_ltar_open_view
    mov ebx, eax
    mov rdi, [rsp+VIEW_BYTES]
    mov rsi, [rsp+VIEW_BYTES+8]
    mov eax, 11
    syscall
    test ebx, ebx
    jnz .Lbad_module
    mov rdi, rsp
    lea rsi, [rip+.Ldependency]
    xor edx, edx
    call mathlib_olean_visit_imports
    test eax, eax
    jnz .Lrelease
    mov rdi, rsp
    lea rsi, [rip+.Lprefix_module]
    call mathlib_replay_module
.Lrelease:
    mov ebx, eax
    mov rdi, [rsp+VIEW_MAPPING]
    mov rsi, [rsp+VIEW_SIZE]
    mov eax, 11
    syscall
    test ebx, ebx
    js .Lbad_module
    or [rip+.Lunverified], ebx
    add r12, 8
    jmp .Lreplay_next
.Lread_error:
    mov rax, rdx
    jmp .Lend_replay
.Lbad_module:
    mov rax, [rip+.Lvisit_error]
    test rax, rax
    jnz .Lend_replay
    lea rdi, [rip+.Linvalid]
    mov rsi, [r13+16]
    mov rdx, [r13]
    sub rdx, rsi
    dec rdx
    call .Ldescribe
    jmp .Lend_replay
.Lcomplete:
    xor eax, eax
.Lend_replay:
    add rsp, VIEW_BYTES+16
    pop r13
    pop r12
    pop rbx
    ret

# Extend emit_row's four arguments with the module name and the separator tab.
.Lprefix_module:
    mov rax, [rip+.Lcurrent]
    mov r8, [rax+16]
    mov r9, [rax]
    sub r9, r8
    jmp [rip+.Lemit]

# Discover children in the same decoded .olean image the restorer will write.
.Lscan_image:
    sub rsp, 8
    lea rdx, [rip+.Ldependency]
    xor ecx, ecx
    call mathlib_cache_visit_imports
    test eax, eax
    jz .Lscan_return
    mov rax, [rip+.Lvisit_error]
    test rax, rax
    jnz .Lscan_return
    lea rdi, [rip+.Limports]
    mov rsi, [rip+.Lcurrent]
    mov rsi, [rsi]
    mov edx, 21
    call .Ldescribe
.Lscan_return:
    add rsp, 8
    ret

# Import visitor receives the original canonical path, with a trailing NUL.
.Ldependency:
    push rbx
    push r12
    sub rsp, 8
    mov rbx, rsi
    mov r12, rdx
    mov rdi, rsi
    mov rsi, rdx
    call mathlib_cache_manifest_lookup_path
    test rax, rax
    jz .Lcheck_core
    call .Lenqueue
    jmp .Ldep_return
.Lcheck_core:
    mov rdi, [rip+.Lcore_fd]
    mov rsi, rbx
    call mathlib_cache_check_core
    test eax, eax
    jz .Ldep_return
    lea rdi, [rip+.Lcore]
    mov rsi, rbx
    mov rdx, r12
    call .Ldescribe
    mov [rip+.Lvisit_error], rax
    mov eax, -1
.Ldep_return:
    add rsp, 8
    pop r12
    pop rbx
    ret

# Format bounded diagnostics from a literal prefix and a borrowed name span.
.Ldescribe:
    lea r8, [rip+.Lmessage]
    mov r9, r8
.Lprefix:
    mov al, [rdi]
    test al, al
    jz .Ldetail
    inc rdi
    mov [r9], al
    inc r9
    jmp .Lprefix
.Ldetail:
    mov ecx, 4096
    cmp rdx, rcx
    cmovb rcx, rdx
    mov rdi, r9
    rep movsb
    mov word ptr [rdi], 10
    mov rax, r8
    ret
.size mathlib_cache_replay_modules,.-mathlib_cache_replay_modules
.section .note.GNU-stack,"",@progbits
