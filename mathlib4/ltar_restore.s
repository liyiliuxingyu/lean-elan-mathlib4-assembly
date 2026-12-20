# SPDX-License-Identifier: Apache-2.0
# Restore one or more LTARs into a private sibling, then publish it atomically.
.intel_syntax noprefix
.equ DIR_FLAGS, 0xb0000             # O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC
.equ FILE_FLAGS, 0xa00c1            # O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC
.section .rodata
.balign 8
.Lfile_limit_signal: .quad 1 << (25 - 1)          # SIGXFSZ
.Lcwd:      .asciz "."
.Lroot:     .asciz "/"
.Lhex:      .ascii "0123456789abcdef"
.Ldesterr:  .asciz "mathlib-ltar: cannot open destination parent or stage a new directory\n"
.Lexists:   .asciz "mathlib-ltar: restore destination already exists\n"
.Larchive:  .asciz "mathlib-ltar: invalid archive or unreadable restore input\n"
.Lselection: .asciz "mathlib-ltar: expected one LGZ .olean member in each archive\n"
.Lpatherr:  .asciz "mathlib-ltar: invalid, duplicate, or inaccessible archive member path\n"
.Ldecode:   .asciz "mathlib-ltar: cannot decode archive member\n"
.Lwriteerr: .asciz "mathlib-ltar: cannot write restored member\n"
.Lcleanup:  .asciz "mathlib-ltar: failed to remove private restore staging directory\n"
.section .data
.Lstage: .ascii ".mathlib-ltar-"
.Ldigits: .space 16
.byte 0
.section .bss
.balign 8
.Ltarget: .skip 4096
.ifdef WIN64
.Ldrive: .skip 4
.endif
.Lmember: .skip 4096
.Lstage_fd: .skip 8
.Lcheck_image: .skip 8
.Lmember_error: .skip 8

.text
.globl mathlib_ltar_restore
.type mathlib_ltar_restore,@function
# (destination, NULL-terminated array of archive paths, olean_only) -> NULL on success
# or a static diagnostic. This is a single-use command entry point.
mathlib_ltar_restore:
    lea rcx, [rip+.Lmap_file]
    xor r8d, r8d
    jmp mathlib_ltar_restore_custom
.size mathlib_ltar_restore,.-mathlib_ltar_restore

.Lmap_file:
    sub rsp, 8
    call mathlib_ltar_map
    add rsp, 8
    xor edx, edx                    # use the generic input diagnostic
    ret

.globl mathlib_ltar_restore_custom
.hidden mathlib_ltar_restore_custom
.type mathlib_ltar_restore_custom,@function
# (destination, NULL-terminated worklist, olean_only, load, check_image_or_null).
# load(entry, &mmap, &len) may append to the worklist. On success ownership
# transfers to the restorer. On failure rdx may name a more specific diagnostic.
# With olean_only, check_image(image, len) may also append to the worklist and
# returns NULL or a diagnostic before the module bytes are written.
mathlib_ltar_restore_custom:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, 168                    # syscall stat, archive mmap pair, mode, loader
    mov [rsp+144], edx              # survives the 144-byte stat buffer
    mov [rsp+152], rcx
    mov [rip+.Lcheck_image], r8
    mov r12, rsi
    mov rsi, rdi
    lea rdi, [rip+.Ltarget]
    call .Lcopy_path
    test eax, eax
    jz .Lbad_destination
    # Anchor the user-selected parent at / or cwd. Walk every component
    # with O_NOFOLLOW so a link in the requested parent cannot redirect it.
    lea rbx, [rip+.Ltarget]
    lea rsi, [rip+.Lcwd]
.ifdef WIN64
    cmp byte ptr [rbx+1], ':'
    jne .Lno_drive
    cmp byte ptr [rbx+2], '/'
    jne .Lbad_destination
    mov eax, [rbx]
    and eax, 0x00ffffff
    mov [rip+.Ldrive], eax
    lea rsi, [rip+.Ldrive]
    add rbx, 3
    jmp .Lanchor
.Lno_drive:
.endif
    cmp byte ptr [rbx], '/'
    jne .Lanchor
    lea rsi, [rip+.Lroot]
    inc rbx
.Lanchor:
    mov edi, -100
    mov edx, DIR_FLAGS
    mov eax, 257
    syscall
    test rax, rax
    js .Lbad_destination
    mov rdi, rax
    mov rsi, rbx
    xor edx, edx                    # existing parents; user may specify ../
    call .Lparent
    test rax, rax
    js .Lbad_destination
    mov r13, rax
    mov rbp, rdx                    # final basename inside .Ltarget
    mov rdi, r13
    mov rsi, rbp
    mov rdx, rsp
    mov r10d, 0x100                 # AT_SYMLINK_NOFOLLOW, including dangling links
    mov eax, 262
    syscall
    test rax, rax
    jz .Lalready_exists
    cmp eax, -2                     # ENOENT
    jne .Lstage_error
    # A limited output file can otherwise kill the process at write(),
    # bypassing rollback. Leave SIGXFSZ pending until this CLI exits.
    xor edi, edi                    # SIG_BLOCK
    lea rsi, [rip+.Lfile_limit_signal]
    xor edx, edx
    mov r10d, 8
    mov eax, 14                     # rt_sigprocmask
    syscall
    test rax, rax
    js .Lstage_error
    # A restrictive caller umask must not make our private tree unreadable
    # to its owner. This standalone command always exits immediately after.
    mov edi, 0077
    mov eax, 95
    syscall
.Lrandom:
    mov rdi, rsp
    mov esi, 8
    xor edx, edx
    mov eax, 318                    # getrandom
    syscall
    cmp eax, -4
    je .Lrandom
    test rax, rax
    js .Lstage_error
    cmp eax, 8
    jne .Lrandom
    mov rax, [rsp]
    lea rdi, [rip+.Ldigits]
    lea rsi, [rip+.Lhex]
    mov ecx, 16
.Ldigit:
    mov edx, eax
    and edx, 15
    mov dl, [rsi+rdx]
    mov [rdi], dl
    inc rdi
    shr rax, 4
    dec ecx
    jnz .Ldigit
    lea rdi, [rip+.Lstage]
    mov rsi, rbp
    mov ecx, .Ldigits+17-.Lstage
    repe cmpsb
    je .Lrandom                     # never let the staging name equal the destination
    mov rdi, r13
    lea rsi, [rip+.Lstage]
    mov edx, 0700
    mov eax, 258                    # mkdirat; take ownership only on success
    syscall
    cmp eax, -17
    je .Lrandom
    test rax, rax
    js .Lstage_error
    mov edx, DIR_FLAGS
    mov eax, 257
    syscall
    test rax, rax
    js .Lstage_open_failed
    mov r14, rax
    mov [rip+.Lstage_fd], rax
.Lnext_archive:
    mov rdi, [r12]
    add r12, 8
    test rdi, rdi
    jz .Lpublish
    mov rsi, rsp
    lea rdx, [rsp+8]
    call [rsp+152]
    test eax, eax
    jnz .Lload_failure
    mov rdi, [rsp]
    mov rsi, [rsp+8]
    xor ecx, ecx                    # null callback context selects all members
    cmp dword ptr [rsp+144], 0
    je .Lwalk_members
    lea rdx, [rsp+16]
    lea rcx, [rsp+24]
    call mathlib_ltar_find_olean
    cmp eax, -1                     # malformed directory
    je .Lafter_walk
    test eax, eax
    jz .Lselected
    lea rdx, [rip+.Lselection]
    mov [rip+.Lmember_error], rdx
    jmp .Lafter_walk
.Lselected:
    mov rcx, [rsp+16]               # callback matches this borrowed payload
    mov rdi, [rsp]
    mov rsi, [rsp+8]
.Lwalk_members:
    lea rdx, [rip+.Lrestore_member]
    call mathlib_ltar_walk
.Lafter_walk:
    mov ebx, eax
    mov rdi, [rsp]
    mov rsi, [rsp+8]
    mov eax, 11
    syscall
    mov r15, [rip+.Lmember_error]
    test r15, r15
    jnz .Lrollback
    test ebx, ebx
    jz .Lnext_archive
    jmp .Lbad_archive
.Lload_failure:
    mov r15, rdx
    test r15, r15
    jnz .Lrollback
.Lbad_archive:
    lea r15, [rip+.Larchive]
    jmp .Lrollback
.Lpublish:
    mov rdi, r13
    lea rsi, [rip+.Lstage]
    mov rdx, r13
    mov r10, rbp
    mov r8d, 1                      # RENAME_NOREPLACE covers a racing restore
    mov eax, 316
    syscall
    xor r15d, r15d
    test rax, rax
    jns .Lclose_stage
    lea r15, [rip+.Ldesterr]
    cmp eax, -17
    jne .Lrollback
    lea r15, [rip+.Lexists]
.Lrollback:
    # Give rollback the descriptor previously held on the staging root.
    # It reopens the root relative to the pinned destination parent.
    mov rdi, r14
    mov eax, 3
    syscall
    mov rdi, r13
    lea rsi, [rip+.Lstage]
    call elan_uninstall_directory   # descriptor-relative, never follows links
    test rax, rax
    jns .Lclose_parent
    lea r15, [rip+.Lcleanup]
    jmp .Lclose_parent
.Lclose_stage:
    mov rdi, r14
    mov eax, 3
    syscall
    jmp .Lclose_parent
.Lstage_open_failed:
    mov rdi, r13
    lea rsi, [rip+.Lstage]
    mov edx, 0x200                  # AT_REMOVEDIR of our newly made empty directory
    mov eax, 263
    syscall
    test rax, rax
    jns .Lstage_error
    lea r15, [rip+.Lcleanup]
    jmp .Lclose_parent
.Lalready_exists:
    lea r15, [rip+.Lexists]
    jmp .Lclose_parent
.Lstage_error:
    lea r15, [rip+.Ldesterr]
.Lclose_parent:
    mov rdi, r13
    mov eax, 3
    syscall
    mov rax, r15
    jmp .Lreturn
.Lbad_destination:
    lea rax, [rip+.Ldesterr]
.Lreturn:
    add rsp, 168
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret
.size mathlib_ltar_restore_custom,.-mathlib_ltar_restore_custom

# LTAR directory callback. Finish each member and release its decoding mmap
# before taking the next, including zero-byte ordinary compressed streams.
.Lrestore_member:
    cmp esi, 5                      # archive comment
    je .Lskip_member
    test rdi, rdi
    jz .Lwanted
    cmp esi, 1                      # only the selected LGZ module
    jne .Lskip_member
    cmp r8, rdi
    jne .Lskip_member
.Lwanted:
    cmp qword ptr [rip+.Lmember_error], 0
    jne .Lskip_member
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, 80                     # mathlib_ltar_member_bytes result
    mov r12d, esi                   # kind
    mov r13, r8                     # stored payload
    mov r14, r9                     # stored length
    cmp rcx, 4095
    ja .Linvalid_path
    cmp byte ptr [rdx], '/'
    je .Linvalid_path
    lea rdi, [rip+.Lmember]
    mov rsi, rdx
    inc rcx                         # includes NUL
    rep movsb
    mov rdi, [rip+.Lstage_fd]
    mov eax, 32                     # dup: .Lparent takes ownership
    syscall
    test rax, rax
    js .Linvalid_path
    mov rdi, rax
    lea rsi, [rip+.Lmember]
    mov edx, 1                      # make missing dirs; reject every ..
    call .Lparent
    test rax, rax
    js .Linvalid_path
    mov rbx, rax
    mov rdi, rax
    mov rsi, rdx
    mov edx, FILE_FLAGS
    mov r10d, 0600
    mov eax, 257
    syscall
    mov r15, rax
    mov rdi, rbx
    mov eax, 3
    syscall
    test r15, r15
    js .Linvalid_path
    mov edi, r12d
    mov rsi, r13
    mov rdx, r14
    mov rcx, rsp
    call mathlib_ltar_member_bytes
    test eax, eax
    jnz .Linvalid_data
    mov rax, [rip+.Lcheck_image]
    test rax, rax
    jz .Lwrite_member
    mov rdi, [rsp]
    mov rsi, [rsp+8]
    call rax
    test rax, rax
    jz .Lwrite_member
    mov [rip+.Lmember_error], rax
    jmp .Lrelease
.Lwrite_member:
    mov rsi, [rsp]
    mov rdx, [rsp+8]
.Lwrite:
    test rdx, rdx
    jz .Lrelease
    mov rdi, r15
    mov eax, 1
    syscall
    cmp eax, -4
    je .Lwrite
    test rax, rax
    jle .Lio_error
    add rsi, rax
    sub rdx, rax
    jmp .Lwrite
.Lio_error:
    lea rax, [rip+.Lwriteerr]
    mov [rip+.Lmember_error], rax
.Lrelease:
    cmp r12d, 2
    jae .Lclose_file
    mov rdi, [rsp]
    mov rsi, [rsp+8]
    test rsi, rsi
    jnz .Lunmap
    inc esi
.Lunmap:
    mov eax, 11
    syscall
    jmp .Lclose_file
.Linvalid_data:
    lea rax, [rip+.Ldecode]
    mov [rip+.Lmember_error], rax
.Lclose_file:
    mov rdi, r15
    mov eax, 3                      # close may surface a delayed write error
    syscall
    test rax, rax
    jns .Lmember_done
    lea rax, [rip+.Lwriteerr]
    jmp .Lrecord_error
.Linvalid_path:
    lea rax, [rip+.Lpatherr]
.Lrecord_error:
    mov [rip+.Lmember_error], rax
.Lmember_done:
    add rsp, 80
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
.Lskip_member:
    ret

# Copy an argv pathname including NUL to caller's PATH_MAX buffer.
.Lcopy_path:
    xor ecx, ecx
.Lcopy_byte:
    mov al, [rsi+rcx]
.ifdef WIN64
    cmp al, 92
    jne 1f
    mov al, '/'
1:
.endif
    mov [rdi+rcx], al
    inc ecx
    test al, al
    jz .Lcopied
    cmp ecx, 4096
    jb .Lcopy_byte
    xor eax, eax
    ret
.Lcopied:
    cmp ecx, 1
    seta al
    movzx eax, al
    ret

# (owned fd, mutable relative pathname, create_dirs) -> owned parent fd
# and basename in rdx, or -1 with the fd closed. Empty and '.' intermediate
# components are ignored. '..' is allowed only in the user-selected parent.
.Lparent:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    mov rbp, rsp
    mov r12, rdi
    mov r13, rsi
    mov r14d, edx
.Lcomponent:
    mov rbx, r13
.Lseparator:
    mov al, [rbx]
    test al, al
    jz .Llast
    cmp al, '/'
    je .Lsplit
    inc rbx
    jmp .Lseparator
.Lsplit:
    mov byte ptr [rbx], 0
    cmp rbx, r13
    je .Ladvance
    cmp word ptr [r13], '.'
    je .Ladvance
    test r14d, r14d
    jz .Lchild
    cmp word ptr [r13], 0x2e2e
    jne .Lmkdir
    cmp byte ptr [r13+2], 0
    je .Lparent_error
.Lmkdir:
    mov rdi, r12
    mov rsi, r13
    mov edx, 0700
    mov eax, 258
    syscall
    test rax, rax
    jns .Lchild
    cmp eax, -17
    jne .Lparent_error
.Lchild:
    mov rdi, r12
    mov rsi, r13
    mov edx, DIR_FLAGS
    mov eax, 257
    syscall
    test rax, rax
    js .Lparent_error
    mov rsi, rax
    test r14d, r14d
    jz .Lclose_previous
    # Rollback opens one fd per nested directory. Keep the same number
    # here so we cannot construct a tree too deep to remove under NOFILE.
    push r12
    jmp .Lkeep_child
.Lclose_previous:
    mov rdi, r12
    mov eax, 3
    syscall
.Lkeep_child:
    mov r12, rsi
.Ladvance:
    lea r13, [rbx+1]
    jmp .Lcomponent
.Llast:
    cmp rbx, r13
    je .Lparent_error
    cmp word ptr [r13], '.'
    je .Lparent_error
    cmp word ptr [r13], 0x2e2e
    jne .Lparent_ok
    cmp byte ptr [r13+2], 0
    je .Lparent_error
.Lparent_ok:
    mov rax, r12
    mov rdx, r13
    jmp .Lparent_done
.Lparent_error:
    mov rdi, r12
    mov eax, 3
    syscall
    mov rax, -1
.Lparent_done:
    mov r8, rax
.Lrelease_ancestors:
    cmp rsp, rbp
    je .Lparent_return
    pop rdi
    mov eax, 3
    syscall
    jmp .Lrelease_ancestors
.Lparent_return:
    mov rax, r8
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret
.section .note.GNU-stack,"",@progbits
