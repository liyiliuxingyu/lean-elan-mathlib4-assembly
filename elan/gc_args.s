/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Argument handling for Elan's report commands with boolean flags. */
.intel_syntax noprefix
.text
.globl elan_gc_parse
/* rdi = argv after "toolchain gc"; result = 4 | delete (1) | json (2). */
elan_gc_parse:
    mov eax, 4
    jmp .Lparse
.globl elan_dump_args
elan_dump_args:
    mov eax, 8
.Lparse:
    push rbx
    push r12
    push r13
    mov r12, rdi
    mov ebx, eax
.Lnext:
    mov r13, [r12]
    add r12, 8
    test r13, r13
    jz .Ldone
    cmp word ptr [r13], 0x2d2d
    jne .Lshort
    cmp byte ptr [r13+2], 0
    je .Lpositional
    mov rdi, r13
.Llong:
    mov al, [rdi]
    test al, al
    jz .Loption
    cmp al, '='
    je .Lterminate
    inc rdi
    jmp .Llong
.Lterminate:
    mov byte ptr [rdi], 0           /* Clap ignores values on boolean flags */
.Loption:
    test bl, 8
    jz .Lgc_option
    lea rsi, [rip+.Lno_net]
    call .Lmatch
    je .Lfirst_flag
    jmp .Lhelp_option
.Lgc_option:
    lea rsi, [rip+.Ldelete]
    call .Lmatch
    je .Lfirst_flag
    lea rsi, [rip+.Ljson]
    call .Lmatch
    je .Ljson_flag
.Lhelp_option:
    lea rsi, [rip+.Lhelp]
    call .Lmatch
    je .Lprint_help
    jmp .Lunexpected
.Lfirst_flag:                       /* --delete for gc, --no-net for dump-state */
    mov eax, 1
    jmp .Lflag
.Ljson_flag:
    mov eax, 2
.Lflag:
    test ebx, eax
    jnz .Lduplicate
    or ebx, eax
    jmp .Lnext
.Lshort:
    cmp word ptr [r13], 0x682d
    je .Lprint_help
    cmp byte ptr [r13], '-'
    jne .Lunexpected
    cmp byte ptr [r13+1], 0
    je .Lunexpected
    mov byte ptr [r13+2], 0
    jmp .Lunexpected
.Lpositional:
    mov r13, [r12]
    test r13, r13
    jnz .Lunexpected
.Ldone:
    cmp ebx, 8
    je .Lneeds_flag
    mov eax, ebx
    pop r13
    pop r12
    pop rbx
    ret
.Lmatch:
    mov rdi, r13
.Lbyte:
    lodsb
    cmp al, [rdi]
    jne .Lret
    inc rdi
    test al, al
    jne .Lbyte
.Lret:
    ret
.Lprint_help:
    mov edi, 1
    lea rsi, [rip+.Lhelp_text]
    test bl, 8
    jz .Lhelp_output
    lea rsi, [rip+.Ldump_help]
.Lhelp_output:
    call elan_manage_write
    xor edi, edi
    mov eax, 60
    syscall
.Lunexpected:
    lea rsi, [rip+.Lunexpected_prefix]
    lea r12, [rip+.Lunexpected_suffix]
    jmp .Ldiagnostic
.Lduplicate:
    lea rsi, [rip+.Lduplicate_prefix]
    lea r12, [rip+.Lduplicate_suffix]
.Ldiagnostic:
    mov edi, 2
    call elan_manage_write
    mov rsi, r13
    call elan_manage_write
    mov rsi, r12
    call elan_manage_write
    test bl, 8
    jnz .Ldump_usage
    lea rsi, [rip+.Lusage]
    call elan_manage_write
    and ebx, 3
    lea rax, [rip+.Lusages]
    mov rsi, [rax+rbx*8]
    jmp .Lusage_option
.Ldump_usage:
    lea rsi, [rip+.Ldump_usage_text]
    call elan_manage_write
    lea rsi, [rip+.Lgeneric]
    test bl, 1
    jz .Lusage_option
    lea rsi, [rip+.Lno_net]
.Lusage_option:
    call elan_manage_write
    lea rsi, [rip+.Lfooter]
    call elan_manage_write
    jmp elan_manage_fail
.Lneeds_flag:
    mov edi, 2
    lea rsi, [rip+.Loffline]
    call elan_manage_write
    jmp elan_manage_fail
.section .rodata
.Loffline: .asciz "error: online release queries are unavailable; use 'elan dump-state --no-net'\n"
.Lno_net: .asciz "--no-net"
.Ldump_usage_text: .asciz "\n\nUSAGE:\n    elan dump-state "
.Ldump_help:
    .ascii "elan-dump-state \n\nUSAGE:\n    elan dump-state [FLAGS]\n\nFLAGS:\n"
    .ascii "    -h, --help      Prints help information\n"
    .asciz "        --no-net    Make network operations for resolving channels fail immediately\n"
.Ldelete: .asciz "--delete"
.Ljson: .asciz "--json"
.Lhelp: .asciz "--help"
.Lunexpected_prefix: .asciz "error: Found argument '"
.Lunexpected_suffix: .asciz "' which wasn't expected, or isn't valid in this context"
.Lduplicate_prefix: .asciz "error: The argument '"
.Lduplicate_suffix: .asciz "' was provided more than once, but cannot be used multiple times"
.Lusage: .asciz "\n\nUSAGE:\n    elan toolchain gc "
.Lgeneric: .asciz "[FLAGS]"
.Lboth: .asciz "--delete --json"
.Lusages: .quad .Lgeneric,.Ldelete,.Ljson,.Lboth
.Lfooter: .asciz "\n\nFor more information try --help\n"
.Lhelp_text:
    .ascii "elan-toolchain-gc \n"
    .ascii "Garbage-collect toolchains not used by any known project\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan toolchain gc [FLAGS]\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "        --delete    Delete collected toolchains instead of only reporting them\n"
    .ascii "    -h, --help      Prints help information\n"
    .ascii "        --json      Format output as JSON\n"
    .ascii "\n"
    .ascii "DISCUSSION:\n"
    .ascii "    Experimental. A toolchain is classified as 'in use' if\n"
    .ascii "    * it is the default toolchain,\n"
    .ascii "    * it is registered as an override, or\n"
    .ascii "    * there is a directory with a `lean-toolchain` file referencing the\n"
    .ascii "      toolchain and elan has been used in the directory before.\n"
    .ascii "\n"
    .ascii "    For safety reasons, the command currently requires passing `--delete`\n"
    .ascii "    to actually remove toolchains but this may be relaxed in the future\n"
    .ascii "    when the implementation is deemed stable.\n"
    .byte 0
.section .note.GNU-stack,"",@progbits
