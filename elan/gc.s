/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan v4.2.4 gc::analyze_toolchains and elan_mode::toolchain_gc. */
.intel_syntax noprefix
.equ LIST_NEXT, 0
.equ LIST_NAME, 16
.equ ROOT_NEXT, 0
.equ ROOT_DESC, 8
.equ ROOT_LABEL, 16

.text
.globl elan_gc
/* (home, environment toolchain, option flags). Exits after one snapshot. */
elan_gc:
    mov r12, rdi
    mov ebp, edx
    call elan_gc_roots
    test rax, rax
    jnz .Lroots_failed
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+4096]
    mov rsi, r12
    call elan_append_z
    jc .Llong
    lea rsi, [rip+.Ltoolchains]
    call elan_join_component
    jc .Llong
    lea rdi, [rip+.Lpath]
    call elan_installed_snapshot
    mov rbx, rax
    lea r14, [rip+.Lunused]
.Lfilter:
    test rbx, rbx
    jz .Lreport
    mov r15, [rbx+LIST_NEXT]
    mov r13, [rbx+LIST_NAME]
    mov rdi, r13
    call elan_strlen
    mov rsi, rax
    lea rdx, [rip+.Ldesc]
    call elan_parse_resolved
    /* A path descriptor can point outside the managed installation tree. */
    cmp eax, 3
    je .Lnext
    mov ecx, eax
    mov r8, r13
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+4096]
    mov rsi, r12
    call elan_toolchain_root
    jc .Llong
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Lstat]
    mov eax, 6                      /* lstat on the round-tripped pathname */
    syscall
    test rax, rax
    js .Lnext
    mov eax, [rsi+24]
    and eax, 0xf000
    cmp eax, 0x4000
    je .Lused
    cmp eax, 0xa000
    jne .Lnext
    cmp dword ptr [rip+.Ldesc], 1   /* linked local names are custom */
    je .Lnext
.Lused:
    mov r8, [rip+.Lroots]
.Lfind:
    test r8, r8
    jz .Lcandidate
    mov rsi, [r8+ROOT_DESC]
    mov rdi, r13
.Lname_byte:
    lodsb
    cmp al, [rdi]
    jne .Lother
    inc rdi
    test al, al
    jne .Lname_byte
    jmp .Lnext
.Lother:
    mov r8, [r8+ROOT_NEXT]
    jmp .Lfind
.Lcandidate:
    mov [r14], rbx
    lea r14, [rbx+LIST_NEXT]
.Lnext:
    mov rbx, r15
    jmp .Lfilter

.Lreport:
    mov qword ptr [r14], 0
    mov rbx, [rip+.Lunused]
    test ebp, 2                     /* JSON has precedence over --delete */
    jnz .Ljson
    test rbx, rbx
    jnz .Lnonempty
    lea rsi, [rip+.Lnone]
    call .Lsay
    jmp .Lprojects
.Lnonempty:
    test ebp, 1
    jnz .Ldelete
    lea rsi, [rip+.Lintro]
    call .Lsay
.Llist:
    lea rsi, [rip+.Lbullet]
    call .Lsay
    mov rsi, [rbx+LIST_NAME]
    call .Lsay
    lea rsi, [rip+.Lnewline]
    call .Lsay
    mov rbx, [rbx+LIST_NEXT]
    test rbx, rbx
    jnz .Llist
.Lprojects:
    test ebp, 1
    jnz .Ldone
    lea rsi, [rip+.Lprojects_header]
    call .Lsay
    mov rbx, [rip+.Lroots]
.Luser:
    test rbx, rbx
    jz .Ldone
    lea rsi, [rip+.Lbullet]
    call .Lsay
    lea rsi, [rbx+ROOT_LABEL]
    call .Lsay
    lea rsi, [rip+.Lcolon]
    call .Lsay
    mov rsi, [rbx+ROOT_DESC]
    call .Lsay
    lea rsi, [rip+.Lnewline]
    call .Lsay
    mov rbx, [rbx+ROOT_NEXT]
    jmp .Luser

.Ldelete:
    mov rdi, [rbx+LIST_NAME]
    call elan_strlen
    mov rsi, rax
    lea rdx, [rip+.Ldesc]
    call elan_parse_resolved
    mov edx, eax
    mov rdi, r12
    mov rsi, [rbx+LIST_NAME]
    call elan_remove_resolved
    mov rbx, [rbx+LIST_NEXT]
    test rbx, rbx
    jnz .Ldelete
    jmp .Ldone

.Ljson:
    lea rsi, [rip+.Ljson_unused]
    call .Lsay
    test rbx, rbx
    jz .Ljson_used
    lea rsi, [rip+.Lindent]
    call .Lsay
.Ljson_name:
    mov rsi, [rbx+LIST_NAME]
    call .Lstring
    mov rbx, [rbx+LIST_NEXT]
    test rbx, rbx
    jz .Lunused_end
    lea rsi, [rip+.Lcomma_indent]
    call .Lsay
    jmp .Ljson_name
.Lunused_end:
    lea rsi, [rip+.Loutdent]
    call .Lsay
.Ljson_used:
    lea rsi, [rip+.Ljson_used_header]
    call .Lsay
    mov rbx, [rip+.Lroots]
    test rbx, rbx
    jz .Ljson_end
    lea rsi, [rip+.Lindent]
    call .Lsay
.Ljson_user:
    lea rsi, [rip+.Ljson_label]
    call .Lsay
    lea rsi, [rbx+ROOT_LABEL]
    call .Lstring
    lea rsi, [rip+.Ljson_toolchain]
    call .Lsay
    mov rsi, [rbx+ROOT_DESC]
    call .Lstring
    lea rsi, [rip+.Ljson_record_end]
    call .Lsay
    mov rbx, [rbx+ROOT_NEXT]
    test rbx, rbx
    jz .Lused_end
    lea rsi, [rip+.Lcomma_indent]
    call .Lsay
    jmp .Ljson_user
.Lused_end:
    lea rsi, [rip+.Loutdent]
    call .Lsay
.Ljson_end:
    lea rsi, [rip+.Ljson_close]
    call .Lsay
.Ldone:
    xor edi, edi
    mov eax, 60
    syscall
.Lsay:
    mov edi, 1
    jmp elan_manage_write
.Lroots_failed:
    lea rsi, [rip+.Lroot_error]
    jmp .Lfail
.Llong:
    lea rsi, [rip+.Lpath_error]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail

/* Append an owned (label, descriptor) pair, preserving duplicates and order.
 * Each record contains both strings. The arena lasts until process exit. */
.globl elan_gc_add
elan_gc_add:
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r12, rdi
    mov r13, rsi
    call elan_strlen
    lea r14, [rax+1]
    mov rdi, r13
    call elan_strlen
    lea r15, [rax+1]
    lea rbx, [r14+r15+ROOT_LABEL+7]
    and rbx, -8
    mov rdi, [rip+.Lcursor]
    mov rax, [rip+.Llimit]
    sub rax, rdi
    cmp rax, rbx
    jae .Lrecord
    mov esi, 65536
    cmp rsi, rbx
    cmovb rsi, rbx
    xor edi, edi
    mov edx, 3
    mov r10d, 0x22
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    test rax, rax
    js .Ladd_return
    mov rdi, rax
    add rax, rsi
    mov [rip+.Llimit], rax
.Lrecord:
    add rbx, rdi
    mov [rip+.Lcursor], rbx
    mov rbx, rdi
    mov qword ptr [rbx+ROOT_NEXT], 0
    lea rdi, [rbx+ROOT_LABEL]
    mov rsi, r12
    mov rcx, r14
    rep movsb
    mov [rbx+ROOT_DESC], rdi
    mov rsi, r13
    mov rcx, r15
    rep movsb
    mov rax, [rip+.Ltail]
    test rax, rax
    jz .Lfirst
    mov [rax+ROOT_NEXT], rbx
    jmp .Ltail_set
.Lfirst:
    mov [rip+.Lroots], rbx
.Ltail_set:
    mov [rip+.Ltail], rbx
    xor eax, eax
.Ladd_return:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

/* Stream a JSON-quoted UTF-8 string. Escape ASCII controls and pass complete
 * non-ASCII byte sequences through unchanged, as serde_json does. */
.globl elan_json_string
elan_json_string:
.Lstring:
    push rbx
    push r12
    sub rsp, 8
    mov rbx, rsi
    mov byte ptr [rsp], '"'
    mov rsi, rsp
    mov edx, 1
    call .Lbytes
.Lspan:
    mov r12, rbx
.Lscan:
    movzx eax, byte ptr [rbx]
    cmp eax, 32
    jb .Lflush
    cmp eax, '"'
    je .Lflush
    cmp eax, 92
    je .Lflush
    inc rbx
    jmp .Lscan
.Lflush:
    mov rsi, r12
    mov rdx, rbx
    sub rdx, rsi
    call .Lbytes
    movzx eax, byte ptr [rbx]
    inc rbx
    test eax, eax
    jz .Lquote_end
    mov byte ptr [rsp], 92
    mov [rsp+1], al
    mov edx, 2
    cmp eax, 32
    jae .Lescape
    lea rsi, [rip+.Lspecial]
    mov cl, [rsi+rax]
    mov [rsp+1], cl
    test cl, cl
    jnz .Lescape
    mov dword ptr [rsp], 0x3030755c
    lea rsi, [rip+.Lhex]
    mov ecx, eax
    shr eax, 4
    and ecx, 15
    mov al, [rsi+rax]
    mov cl, [rsi+rcx]
    mov [rsp+4], al
    mov [rsp+5], cl
    mov edx, 6
.Lescape:
    mov rsi, rsp
    call .Lbytes
    jmp .Lspan
.Lquote_end:
    mov byte ptr [rsp], '"'
    mov rsi, rsp
    mov edx, 1
    call .Lbytes
    add rsp, 8
    pop r12
    pop rbx
    ret
.Lbytes:
    test rdx, rdx
    jz .Lwritten
    mov edi, 1
    mov eax, 1
    syscall
    cmp eax, -4
    je .Lbytes
    test rax, rax
    jle elan_manage_fail
    add rsi, rax
    sub rdx, rax
    jmp .Lbytes
.Lwritten:
    ret

.section .rodata
.Lpath_error: .asciz "error: toolchain path exceeds 4095 bytes\n"
.Lroot_error: .asciz "error: could not determine toolchains in use\n"
.Ltoolchains: .asciz "toolchains"
.Lnone: .asciz "No unused toolchains found\n"
.Lintro: .asciz "The following toolchains are not used by any known project; rerun with `--delete` to delete them:\n"
.Lprojects_header: .asciz "Known projects:\n"
.Lbullet: .asciz "- "
.Lcolon: .asciz ": "
.Lnewline: .asciz "\n"
.Ljson_unused: .asciz "{\n  \"unused_toolchains\": ["
.Ljson_used_header: .asciz "],\n  \"used_toolchains\": ["
.Ljson_label: .asciz "{\n      \"user\": "
.Ljson_toolchain: .asciz ",\n      \"toolchain\": "
.Ljson_record_end: .asciz "\n    }"
.Ljson_close: .asciz "]\n}\n"
.Lindent: .asciz "\n    "
.Lcomma_indent: .asciz ",\n    "
.Loutdent: .asciz "\n  "
.Lspecial: .byte 0,0,0,0,0,0,0,0,'b','t','n',0,'f','r'
    .zero 18
.Lhex: .ascii "0123456789abcdef"
.section .bss
.balign 8
.Lroots: .skip 8
.Ltail: .skip 8
.Lcursor: .skip 8
.Llimit: .skip 8
.Lunused: .skip 8
.Lpath: .skip 4096
.Ldesc: .skip 40
.Lstat: .skip 144
.section .note.GNU-stack,"",@progbits
