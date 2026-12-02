/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Extract a POSIX ustar / GNU release archive under a private stage fd. */
.intel_syntax noprefix
.equ PATHBUF, 0
.equ LINKBUF, 4096
.equ ROOTNAME, 8192
.equ ROOTLEN, 8448
.equ LONG_PATH, 8456
.equ LONG_LINK, 8457
.equ ENTRY_TYPE, 8458
.equ PAX_PENDING, 8459
.equ ACTIVE_FD, 8460
.equ NEXT_HEADER, 8464
.equ FILE_MODE, 8472
.equ FRAME, 8480
.equ OPEN_DIR, 0xb0000             /* RDONLY | NOFOLLOW | DIRECTORY | CLOEXEC */

.text
.globl elan_extract_release_tar
.type elan_extract_release_tar,@function
/* (stage fd, bytes, size) -> 0 or -errno. The caller owns the staging
 * directory and discards it on failure. No path in the archive is followed
 * through a symlink. Regular files, directories, safe symbolic links, and
 * hard links to previously extracted regular members of the release are
 * materialized. Every invocation has independent buffers and descriptors. */
elan_extract_release_tar:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp, FRAME
    mov rbp, rsp
    mov r12d, edi
    mov r13, rsi
    mov r14, rsi
    mov dword ptr [rbp+ACTIVE_FD], -1
    mov qword ptr [rbp+ROOTLEN], 0
    mov dword ptr [rbp+LONG_PATH], 0
    add r14, rdx
    jc .Lbad
    test edx, 511
    jnz .Lbad
.Lheader:
    mov rax, r14
    sub rax, r13
    cmp rax, 512
    jb .Lbad
    cmp byte ptr [r13], 0
    je .Lend_blocks
    /* Header checksum treats its eight-byte slot as ASCII spaces. */
    lea rdi, [r13+148]
    mov ecx, 8
    call .Loctal
    js .Lbad
    mov r8d, 8*32
    xor ecx, ecx
.Lchecksum:
    movzx edx, byte ptr [r13+rcx]
    add r8d, edx
    inc ecx
    cmp ecx, 148
    jne .Lsum_next
    mov ecx, 156
.Lsum_next:
    cmp ecx, 512
    jb .Lchecksum
    cmp r8, rax
    jne .Lbad
    cmp dword ptr [r13+257], 0x61747375 /* usta */
    jne .Lbad
    cmp byte ptr [r13+261], 'r'
    jne .Lbad
    mov al, [r13+262]
    test al, al
    jz .Lsize
    cmp al, ' '
    jne .Lbad
.Lsize:
    lea rdi, [r13+124]
    mov ecx, 12
    call .Loctal
    js .Lbad
    mov r15, rax
    add rax, 511
    and rax, -512
    lea rsi, [r13+512]
    mov rdx, r14
    sub rdx, rsi
    cmp rax, rdx
    ja .Lbad
    add rax, rsi
    mov [rbp+NEXT_HEADER], rax
    mov al, [r13+156]
    mov [rbp+ENTRY_TYPE], al
    cmp al, 'L'
    je .Llong_name
    cmp al, 'K'
    je .Llong_target
    cmp al, 'x'
    je .Lpax
    test al, al
    jz .Lregular_mode
    cmp al, '0'
    je .Lregular_mode
    cmp al, '1'
    je .Lempty_payload
    cmp al, '2'
    je .Lempty_payload
    cmp al, '5'
    jne .Lbad
.Lempty_payload:
    test r15, r15
    jnz .Lbad
    jmp .Lmember_name
.Lregular_mode:
    lea rdi, [r13+100]
    mov ecx, 8
    call .Loctal
    js .Lbad
    and eax, 0777                  /* shed set-id and sticky bits */
    mov [rbp+FILE_MODE], eax
.Lmember_name:
    cmp byte ptr [rbp+LONG_PATH], 0
    jne .Lhave_name
    lea rdi, [rbp+PATHBUF]
    cmp byte ptr [r13+262], 0      /* GNU layout has no POSIX prefix */
    jne .Lshort_name
    cmp byte ptr [r13+345], 0
    je .Lshort_name
    lea rsi, [r13+345]
    mov ecx, 155
    call .Lcopy_field
    mov byte ptr [rdi], '/'
    inc rdi
.Lshort_name:
    mov rsi, r13
    mov ecx, 100
    call .Lcopy_field
.Lhave_name:
    cmp byte ptr [rbp+ENTRY_TYPE], '1'
    je .Llink_target
    cmp byte ptr [rbp+ENTRY_TYPE], '2'
    je .Llink_target
    cmp byte ptr [rbp+LONG_LINK], 0
    jne .Lbad
    jmp .Lvalidate_name
.Llink_target:
    cmp byte ptr [rbp+LONG_LINK], 0
    jne .Lcheck_link
    lea rdi, [rbp+LINKBUF]
    lea rsi, [r13+157]
    mov ecx, 100
    call .Lcopy_field
.Lcheck_link:
    cmp byte ptr [rbp+ENTRY_TYPE], '1'
    je .Lvalidate_name              /* hard-link names include the release root */
    lea rsi, [rbp+LINKBUF]
    xor edx, edx                   /* no trailing slash */
    call .Lsafe_path
    jc .Lbad
.Lvalidate_name:
    mov word ptr [rbp+LONG_PATH], 0
    mov byte ptr [rbp+PAX_PENDING], 0
    lea rbx, [rbp+PATHBUF]
.Lleading_dot:
    cmp word ptr [rbx], 0x2f2e     /* tar -cf release.tar ./release */
    jne .Lnormalized
    add rbx, 2
    jmp .Lleading_dot
.Lnormalized:
    mov rsi, rbx
    xor edx, edx
    cmp byte ptr [rbp+ENTRY_TYPE], '5'
    sete dl                        /* allow a final slash only on directories */
    call .Lsafe_path
    jc .Lbad
    mov rsi, rbx
.Lget_root:
    mov al, [rbx]
    test al, al
    jz .Lroot_end
    cmp al, '/'
    je .Lroot_end
    inc rbx
    jmp .Lget_root
.Lroot_end:
    mov rcx, rbx
    sub rcx, rsi
    lea rdi, [rbp+ROOTNAME]
    cmp qword ptr [rbp+ROOTLEN], 0
    jne .Lmatch_root
    mov [rbp+ROOTLEN], rcx
    rep movsb
    jmp .Lroot_ok
.Lmatch_root:
    cmp rcx, [rbp+ROOTLEN]
    jne .Lbad
    repe cmpsb
    jne .Lbad
.Lroot_ok:
    cmp byte ptr [rbx], 0
    jne .Lchildren
    cmp byte ptr [rbp+ENTRY_TYPE], '5'
    jne .Lbad
    jmp .Lnext
.Lchildren:
    inc rbx
    mov edi, r12d
    mov esi, 1030                  /* F_DUPFD_CLOEXEC */
    xor edx, edx
    mov eax, 72
    syscall
    test rax, rax
    js .Lfail
    mov [rbp+ACTIVE_FD], eax
.Lcomponent:
    mov r8, rbx
.Lseparator:
    mov al, [r8]
    test al, al
    jz .Lleaf
    cmp al, '/'
    je .Lparent
    inc r8
    jmp .Lseparator
.Lparent:
    mov byte ptr [r8], 0
    inc r8
    mov rsi, rbx
    mov rbx, r8
    call .Lopen_dir
    test rax, rax
    js .Lfail
    /* Replace the current descriptor; an opened ancestor pins its identity. */
    xchg eax, [rbp+ACTIVE_FD]
    mov edi, eax
    mov eax, 3
    syscall
    jmp .Lcomponent
.Lleaf:
    cmp byte ptr [rbp+ENTRY_TYPE], '1'
    je .Lhardlink
    cmp byte ptr [rbp+ENTRY_TYPE], '2'
    je .Lsymlink
    cmp byte ptr [rbp+ENTRY_TYPE], '5'
    jne .Lfile
    mov rsi, rbx
    call .Lopen_dir
    test rax, rax
    js .Lfail
    mov edi, eax
    mov eax, 3
    syscall
    jmp .Ldone_member
.Lhardlink:
    /* tar hard-link targets use archive-member names, independent of the
     * destination directory. Drop the same root as regular members. Walk
     * existing source directories without creating them or following links. */
    lea rsi, [rbp+LINKBUF]
.Lhard_leading_dot:
    cmp word ptr [rsi], 0x2f2e
    jne .Lhard_validate
    add rsi, 2
    jmp .Lhard_leading_dot
.Lhard_validate:
    mov r9, rsi
    xor edx, edx
    call .Lsafe_path
    jc .Lbad
    mov rsi, r9
    lea rdi, [rbp+ROOTNAME]
    mov rcx, [rbp+ROOTLEN]
    repe cmpsb
    jne .Lbad
    cmp byte ptr [rsi], '/'
    jne .Lbad
    inc rsi
    mov r9d, r12d                   /* borrowed stage fd, all others owned */
.Lhard_component:
    mov r8, rsi
.Lhard_scan:
    mov al, [r8]
    test al, al
    jz .Lhard_leaf
    cmp al, '/'
    je .Lhard_parent
    inc r8
    jmp .Lhard_scan
.Lhard_parent:
    mov byte ptr [r8], 0
    mov edi, r9d
    mov edx, OPEN_DIR
    mov eax, 257                    /* openat */
    syscall
    test rax, rax
    js .Lhard_finish
    mov edx, eax
    cmp r9d, r12d
    je .Lhard_next
    mov edi, r9d
    mov eax, 3
    syscall
.Lhard_next:
    mov r9d, edx
    lea rsi, [r8+1]
    jmp .Lhard_component
.Lhard_leaf:
    sub rsp, 144                    /* struct stat */
    mov edi, r9d
    mov rdx, rsp
    mov r10d, 0x100                 /* AT_SYMLINK_NOFOLLOW */
    mov eax, 262                    /* newfstatat */
    syscall
    mov edx, [rsp+24]
    add rsp, 144
    test rax, rax
    js .Lhard_finish
    and edx, 0xf000
    mov rax, -22
    cmp edx, 0x8000                 /* only an extracted regular file */
    jne .Lhard_finish
    mov edi, r9d
    mov edx, [rbp+ACTIVE_FD]
    mov r10, rbx
    xor r8d, r8d                    /* neither follow nor replace links */
    mov eax, 265                    /* linkat(oldfd, name, newfd, leaf, 0) */
    syscall
.Lhard_finish:
    cmp r9d, r12d
    je .Lhard_result
    mov rdx, rax
    mov edi, r9d
    mov eax, 3
    syscall
    mov rax, rdx
.Lhard_result:
    test rax, rax
    js .Lfail
    jmp .Ldone_member
.Lsymlink:
    lea rdi, [rbp+LINKBUF]
    mov esi, [rbp+ACTIVE_FD]
    mov rdx, rbx
    mov eax, 266                   /* symlinkat */
    syscall
    test rax, rax
    js .Lfail
    jmp .Ldone_member
.Lfile:
    mov edi, [rbp+ACTIVE_FD]
    mov rsi, rbx
    mov edx, 0xa00c1               /* CLOEXEC | NOFOLLOW | EXCL | CREAT | WRONLY */
    mov r10d, 0600
    mov eax, 257
    syscall
    test rax, rax
    js .Lfail
    xchg eax, [rbp+ACTIVE_FD]
    mov edi, eax
    mov eax, 3
    syscall
    mov edi, [rbp+ACTIVE_FD]
    lea rsi, [r13+512]
.Lwrite:
    test r15, r15
    jz .Lmode
    mov rdx, r15
    mov eax, 1
    syscall
    cmp eax, -4
    je .Lwrite
    test rax, rax
    js .Lfail
    jz .Lbad
    sub r15, rax
    add rsi, rax
    jmp .Lwrite
.Lmode:
    mov esi, [rbp+FILE_MODE]
    mov eax, 91                   /* fchmod on open, exclusively-created file */
    syscall
    test rax, rax
    js .Lfail
.Ldone_member:
    mov edi, [rbp+ACTIVE_FD]
    mov dword ptr [rbp+ACTIVE_FD], -1
    mov eax, 3
    syscall
    test rax, rax
    js .Lfail
.Lnext:
    mov r13, [rbp+NEXT_HEADER]
    jmp .Lheader
.Llong_name:
    lea rdi, [rbp+PATHBUF]
    lea r8, [rbp+LONG_PATH]
    jmp .Llong
.Llong_target:
    lea rdi, [rbp+LINKBUF]
    lea r8, [rbp+LONG_LINK]
.Llong:
    cmp byte ptr [r8], 0
    jne .Lbad
    mov byte ptr [r8], 1
    test r15, r15
    jz .Lbad
    cmp r15, 4096
    ja .Lbad
    mov rcx, r15
    dec rcx
.Llong_copy:
    lodsb
    stosb
    test al, al
    jz .Llong_end
    test rcx, rcx
    jz .Lbad
    dec rcx
    jmp .Llong_copy
.Llong_end:
    test rcx, rcx
    jnz .Lbad
    jmp .Lnext
.Lpax:
    /* Per-entry PAX records are decimal-length-prefixed, including their
     * final newline. Honor path and linkpath; discard informational fields.
     * Reject other semantic extensions (e.g. GNU sparse files, size). */
    cmp byte ptr [rbp+PAX_PENDING], 0
    jne .Lbad
    test r15, r15
    jz .Lbad
    mov byte ptr [rbp+PAX_PENDING], 1
    lea rbx, [rsi+r15]             /* end of this metadata payload */
.Lpax_record:
    cmp rsi, rbx
    je .Lnext
    mov r9, rsi                    /* start of length prefix */
    xor eax, eax
.Lpax_digit:
    cmp rsi, rbx
    jae .Lbad
    movzx edx, byte ptr [rsi]
    inc rsi
    cmp edx, ' '
    je .Lpax_length
    sub edx, '0'
    cmp edx, 9
    ja .Lbad
    imul rax, rax, 10
    add rax, rdx
    cmp rax, r15                   /* also bounds subsequent decimal shifts */
    ja .Lbad
    jmp .Lpax_digit
.Lpax_length:
    add r9, rax
    cmp r9, rbx
    ja .Lbad
    cmp rsi, r9
    jae .Lbad
    cmp byte ptr [r9-1], 10
    jne .Lbad
    mov rdi, rsi
.Lpax_key:
    cmp rdi, r9
    jae .Lbad
    cmp byte ptr [rdi], '='
    je .Lpax_value
    inc rdi
    jmp .Lpax_key
.Lpax_value:
    mov rcx, rdi
    sub rcx, rsi
    jz .Lbad
    /* Keys include their '=' and are NUL-separated in the allowlist. */
    lea r10, [rip+.Lpax_keys]
.Lpax_match:
    mov r11, rsi
    mov r8, r10
.Lpax_compare:
    mov dl, [r8]
    test dl, dl
    jz .Lpax_matched
    cmp r11, rdi
    ja .Lpax_skip
    cmp dl, [r11]
    jne .Lpax_skip
    inc r11
    inc r8
    jmp .Lpax_compare
.Lpax_skip:
    inc r10
    cmp byte ptr [r10-1], 0
    jne .Lpax_skip
    cmp byte ptr [r10], 0
    jne .Lpax_match
    jmp .Lbad
.Lpax_matched:
    lea rdx, [rip+.Lpax_keys]
    cmp r10, rdx
    je .Lpax_path
    lea rdx, [rip+.Lpax_link]
    cmp r10, rdx
    jne .Lpax_advance
    lea r8, [rbp+LONG_LINK]
    lea rdi, [rbp+LINKBUF]
    jmp .Lpax_copy
.Lpax_path:
    lea r8, [rbp+LONG_PATH]
    lea rdi, [rbp+PATHBUF]
.Lpax_copy:
    cmp byte ptr [r8], 0
    jne .Lbad
    mov byte ptr [r8], 1
    mov rsi, r11
    lea rcx, [r9-1]
    sub rcx, rsi
    cmp rcx, 4095
    ja .Lbad
.Lpax_copy_byte:
    test rcx, rcx
    jz .Lpax_copied
    lodsb
    test al, al
    jz .Lbad
    stosb
    dec rcx
    jmp .Lpax_copy_byte
.Lpax_copied:
    mov byte ptr [rdi], 0
.Lpax_advance:
    mov rsi, r9
    jmp .Lpax_record
.Lend_blocks:
    cmp rax, 1024
    jb .Lbad
    cmp word ptr [rbp+LONG_PATH], 0
    jne .Lbad
    cmp byte ptr [rbp+PAX_PENDING], 0
    jne .Lbad
    cmp qword ptr [rbp+ROOTLEN], 0
    je .Lbad
    mov rcx, rax
    mov rdi, r13
    xor eax, eax
    repe scasb
    jne .Lbad
    jmp .Lreturn
.Lbad:
    mov rax, -22
.Lfail:
    mov edi, [rbp+ACTIVE_FD]
    test edi, edi
    js .Lreturn
    mov rbx, rax
    mov eax, 3
    syscall
    mov rax, rbx
.Lreturn:
    add rsp, FRAME
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret

/* rsi = single directory name under ACTIVE_FD. Return a new directory fd,
 * creating a missing directory. Existing links and non-directories fail. */
.Lopen_dir:
    mov edi, [rbp+ACTIVE_FD]
    mov edx, OPEN_DIR
    mov eax, 257
    syscall
    cmp eax, -2
    jne .Ldir_ret
    mov edx, 0755
    mov eax, 258
    syscall
    test rax, rax
    js .Ldir_ret
    mov edx, OPEN_DIR
    mov eax, 257
    syscall
.Ldir_ret:
    ret

/* Validate a relative component sequence, stripping one directory's trailing
 * separator when edx != 0. PATH_MAX is enforced by header/metadata copying. */
.Lsafe_path:
    mov rdi, rsi
.Lscan_name:
    mov al, [rdi]
    test al, al
    jz .Lend_component
    cmp al, '/'
    je .Lend_component
    inc rdi
    jmp .Lscan_name
.Lend_component:
    mov rcx, rdi
    sub rcx, rsi
    jz .Lunsafe
    cmp rcx, 255
    ja .Lunsafe
    cmp byte ptr [rsi], '.'
    jne .Lcomponent_ok
    cmp ecx, 1
    je .Lunsafe
    cmp ecx, 2
    jne .Lcomponent_ok
    cmp byte ptr [rsi+1], '.'
    je .Lunsafe
.Lcomponent_ok:
    test al, al
    jz .Lsafe
    lea rsi, [rdi+1]
    cmp byte ptr [rsi], 0
    jne .Lmore
    test edx, edx
    jz .Lunsafe
    mov byte ptr [rdi], 0
.Lsafe:
    clc
    ret
.Lmore:
    mov rdi, rsi
    jmp .Lscan_name
.Lunsafe:
    stc
    ret

/* Copy a fixed-width tar field (may legally fill every byte) and append NUL.
 * rdi points to the destination terminator on return. */
.Lcopy_field:
    test ecx, ecx
    jz .Lterminate
    lodsb
    test al, al
    jz .Lterminate
    stosb
    dec ecx
    jmp .Lcopy_field
.Lterminate:
    mov byte ptr [rdi], 0
    ret

/* Bounded traditional tar octal, with optional leading spaces and NUL/space
 * terminators. Return the value or -1, with SF reflecting an invalid field. */
.Loctal:
    xor eax, eax
.Lspaces:
    cmp byte ptr [rdi], ' '
    jne .Lfirst_digit
    inc rdi
    dec ecx
    jnz .Lspaces
    jmp .Lnumber_bad
.Lfirst_digit:
    movzx edx, byte ptr [rdi]
    sub edx, '0'
    cmp edx, 7
    ja .Lnumber_bad
.Ldigits:
    lea rax, [rdx+rax*8]
    inc rdi
    dec ecx
    jz .Lnumber_ok
    movzx edx, byte ptr [rdi]
    sub edx, '0'
    cmp edx, 7
    jbe .Ldigits
.Lpadding:
    mov dl, [rdi]
    test dl, dl
    jz .Lnext_pad
    cmp dl, ' '
    jne .Lnumber_bad
.Lnext_pad:
    inc rdi
    dec ecx
    jnz .Lpadding
.Lnumber_ok:
    test rax, rax
    ret
.Lnumber_bad:
    mov rax, -1
    test rax, rax
    ret
.size elan_extract_release_tar,.-elan_extract_release_tar
.section .rodata
.Lpax_keys: .asciz "path="
.Lpax_link: .asciz "linkpath="
    .asciz "mtime=", "atime=", "ctime=", "uid=", "gid=", "uname=", "gname=", "comment="
    .byte 0
.section .note.GNU-stack,"",@progbits
