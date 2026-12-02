/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan 4.2.4: which <command>, run [--install] <toolchain> <command>... */
.intel_syntax noprefix
.text
/* rdi = argv beginning at subcommand. Return argv at child command in rax,
 * toolchain argument or NULL in rdx. For default, rax points to its name slot. Help/errors terminate. */
.globl elan_parse_command_args
elan_parse_command_args:
    xor esi, esi
/* esi=1/2 for top-level/nested uninstall, 3/4 for top-level/nested install. */
.globl elan_parse_toolchain_args
elan_parse_toolchain_args:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    mov rbx, rdi
    test esi, esi
    jz .Lprimary
    mov ebp, 2                     /* one or more toolchain arguments */
    lea rax, [rip+.Lmany_commands]
    mov r15, [rax+rsi*8-8]
    jmp .Linit
.Lprimary:
    mov rax, [rbx]
    cmp byte ptr [rax], 'r'
    sete bpl
    movzx ebp, bpl                 /* only run consumes trailing arguments */
    lea r15, [rip+.Lwhich_text]
    lea rdx, [rip+.Lrun_text]
    test ebp, ebp
    cmovnz r15, rdx
    cmp byte ptr [rax], 'd'
    lea rdx, [rip+.Ldefault_text]
    cmove r15, rdx
    cmp byte ptr [rax], 's'
    lea rdx, [rip+.Lshow_text]
    cmove r15, rdx
.Linit:
    xor r12d, r12d                 /* toolchain argument or variadic write cursor */
    xor r13d, r13d                 /* command argv */
    xor r14d, r14d                 /* bit 0 ends options, bit 1 = --install */
.Lnext:
    add rbx, 8
    mov rdi, [rbx]
    test rdi, rdi
    jz .Ldone
    test r14b, 1
    jnz .Lpositional
    cmp byte ptr [rdi], '-'
    jne .Lpositional
    mov al, [rdi+1]
    test al, al
    jz .Lpositional
    cmp al, '-'
    je .Llong
    cmp al, 'h'
    je .Lhelp
    /* Clap names the first unrecognized short flag. */
    test al, al
    js .Lunexpected
    mov byte ptr [rdi+2], 0
    jmp .Lunexpected
.Llong:
    cmp byte ptr [rdi+2], 0
    jne .Llong_option
    or r14d, 1
    jmp .Lnext
.Llong_option:
    mov rax, rdi
.Loption_end:
    inc rax
    cmp byte ptr [rax], 0
    je .Lmatch_option
    cmp byte ptr [rax], '='
    jne .Loption_end
    mov byte ptr [rax], 0           /* flags take no value, even with =value */
.Lmatch_option:
    lea rsi, [rip+.Lhelp_opt]
    call .Lequal
    je .Lhelp
    cmp ebp, 1
    jne .Lunexpected
    mov rdi, [rbx]
    lea rsi, [rip+.Linstall]
    call .Lequal
    jne .Lunexpected
    test r14b, 2
    jnz .Lduplicate
    or r14d, 2
    jmp .Lnext
.Lpositional:
    cmp ebp, 2
    je .Lmany
    cmp qword ptr [r15+16], 0
    je .Lunexpected
    test ebp, ebp
    jz .Lcommand
    test r12, r12
    jnz .Lcommand
    mov r12, rdi
    jmp .Lnext
.Lcommand:
    test r13, r13
    jnz .Lunexpected
    mov r13, rbx
    test ebp, ebp
    jz .Lnext
    /* TrailingVarArg makes every later token a child argument. */
    jmp .Ldone
.Lmany:
    /* Compact toolchain argv in place to omit the option delimiter. */
    test r13, r13
    cmovz r13, rbx
    cmovz r12, rbx
    mov [r12], rdi
    add r12, 8
    jmp .Lnext
.Ldone:
    cmp qword ptr [r15+16], 0
    je .Lparsed
    test r13, r13
    jz .Lmissing
.Lparsed:
    cmp ebp, 2
    jne .Lresult
    mov qword ptr [r12], 0
.Lresult:
    mov rax, r13
    mov rdx, r12
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
.Lequal:
    lodsb
    cmp al, [rdi]
    jne .Lend
    inc rdi
    test al, al
    jnz .Lequal
.Lend:
    ret
.Lhelp:
    mov rsi, [r15]
    mov edi, 1
    call elan_manage_write
    xor edi, edi
    mov eax, 60
    syscall
.Lmissing:
    mov edi, 2
    lea rsi, [rip+.Lrequired]
    call elan_manage_write
    cmp ebp, 1
    jne .Lwhich_required
    test r12, r12
    jnz .Lrun_required
    lea rsi, [rip+.Ltoolchain_required]
    call elan_manage_write
.Lrun_required:
    lea rsi, [rip+.Lcommands_required]
    jmp .Lusage
.Lwhich_required:
    mov rsi, [r15+16]
    jmp .Lusage
.Lunexpected:
    mov edi, 2
    lea rsi, [rip+.Lfound]
    call elan_manage_write
    mov rsi, [rbx]
    call elan_manage_write
    lea rsi, [rip+.Lnot_expected]
.Lusage:
    call elan_manage_write
    mov rsi, [r15+8]
    call elan_manage_write
    jmp elan_manage_fail
.Lduplicate:
    mov edi, 2
    lea rsi, [rip+.Lduplicated]
    call elan_manage_write
    jmp elan_manage_fail
.section .rodata
.Lhelp_opt: .asciz "--help"
.Linstall: .asciz "--install"
.Lfound: .asciz "error: Found argument '"
.Lnot_expected: .asciz "' which wasn't expected, or isn't valid in this context\n"
.Lrequired: .asciz "error: The following required arguments were not provided:\n"
.Ltoolchain_required: .asciz "    <toolchain>\n"
.Lcommands_required: .asciz "    <command>...\n"
.Lcommand_required: .asciz "    <command>\n"
.Lwhich_usage: .asciz "\nUSAGE:\n    elan which <command>\n\nFor more information try --help\n"
.Lrun_usage: .asciz "\nUSAGE:\n    elan run [FLAGS] <toolchain> <command>...\n\nFor more information try --help\n"
.Lduplicated: .asciz "error: The argument '--install' was provided more than once, but cannot be used multiple times\n\nUSAGE:\n    elan run <toolchain> <command>... --install\n\nFor more information try --help\n"
.Ldefault_usage: .asciz "\nUSAGE:\n    elan default <toolchain>\n\nFor more information try --help\n"
.balign 8
.Lmany_commands: .quad .Luninstall_text, .Ltoolchain_uninstall_text, .Linstall_text, .Ltoolchain_install_text
.Linstall_text: .quad .Linstall_help, .Linstall_usage, .Lmany_required
.Ltoolchain_install_text: .quad .Ltoolchain_install_help, .Ltoolchain_install_usage, .Lmany_required
.Luninstall_text: .quad .Luninstall_help, .Luninstall_usage, .Lmany_required
.Ltoolchain_uninstall_text: .quad .Ltoolchain_uninstall_help, .Ltoolchain_uninstall_usage, .Lmany_required
.Lshow_text: .quad .Lshow_help, .Lshow_usage, 0
.Ldefault_text: .quad .Ldefault_help, .Ldefault_usage, .Ltoolchain_required
.Lwhich_text: .quad .Lwhich_help, .Lwhich_usage, .Lcommand_required
.Lrun_text: .quad .Lrun_help, .Lrun_usage, .Lcommands_required
.Lshow_usage: .asciz "\nUSAGE:\n    elan show\n\nFor more information try --help\n"
.Lmany_required: .asciz "    <toolchain>...\n"
.Luninstall_usage: .asciz "\nUSAGE:\n    elan uninstall <toolchain>...\n\nFor more information try --help\n"
.Ltoolchain_uninstall_usage: .asciz "\nUSAGE:\n    elan toolchain uninstall <toolchain>...\n\nFor more information try --help\n"
.Linstall_usage: .asciz "\nUSAGE:\n    elan install <toolchain>...\n\nFor more information try --help\n"
.Ltoolchain_install_usage: .asciz "\nUSAGE:\n    elan toolchain install <toolchain>...\n\nFor more information try --help\n"
.macro TOOLCHAIN_HELP
    .ascii " <toolchain>...\n\nFLAGS:\n    -h, --help    Prints help information\n\nARGS:\n"
    .ascii "    <toolchain>...    Toolchain name, such as 'stable', 'beta', 'nightly', or '4.3.0'. For more information see\n"
    .ascii "                      `elan help toolchain`\n"
.endm
.Linstall_help:
    .ascii "elan-install \nInstall Lean toolchain\n\nUSAGE:\n    elan install"
    TOOLCHAIN_HELP
    .asciz "\nDISCUSSION:\n    Installs a specific lean toolchain.\n\n    The 'install' command is an alias for 'elan update <toolchain>'.\n"
.Ltoolchain_install_help:
    .ascii "elan-toolchain-install \nInstall a given toolchain\n\nUSAGE:\n    elan toolchain install"
    TOOLCHAIN_HELP
    .byte 0
.Luninstall_help:
    .ascii "elan-uninstall \nUninstall Lean toolchains\n\nUSAGE:\n    elan uninstall"
    TOOLCHAIN_HELP
    .byte 0
.Ltoolchain_uninstall_help:
    .ascii "elan-toolchain-uninstall \nUninstall a toolchain\n\nUSAGE:\n    elan toolchain uninstall"
    TOOLCHAIN_HELP
    .byte 0
.Lshow_help:
    .ascii "elan-show \n"
    .ascii "Show the active and installed toolchains\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan show\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help    Prints help information\n"
    .ascii "\n"
    .ascii "DISCUSSION:\n"
    .ascii "    Shows the name of the active toolchain and the version of `lean`.\n"
    .ascii "\n"
    .ascii "    If there are multiple toolchains installed then all installed\n"
    .ascii "    toolchains are listed as well.\n"
    .byte 0
.Ldefault_help:
    .ascii "elan-default \n"
    .ascii "Set the default toolchain\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan default <toolchain>\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help    Prints help information\n"
    .ascii "\n"
    .ascii "ARGS:\n"
    .ascii "    <toolchain>    Toolchain name, such as 'stable', 'beta', 'nightly', or '4.3.0'. For more information see `elan\n"
    .ascii "                   help toolchain`\n"
    .ascii "\n"
    .ascii "DISCUSSION:\n"
    .ascii "    Sets the default toolchain to the one specified.\n"
    .byte 0
.Lwhich_help:
    .ascii "elan-which \n"
    .ascii "Display which binary will be run for a given command\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan which <command>\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help    Prints help information\n"
    .ascii "\n"
    .ascii "ARGS:\n"
    .ascii "    <command>    \n"
    .byte 0
.Lrun_help:
    .ascii "elan-run \n"
    .ascii "Run a command with an environment configured for a given toolchain\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan run [FLAGS] <toolchain> <command>...\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help       Prints help information\n"
    .ascii "        --install    Install the requested toolchain if needed\n"
    .ascii "\n"
    .ascii "ARGS:\n"
    .ascii "    <toolchain>     Toolchain name, such as 'stable', 'beta', 'nightly', or '4.3.0'. For more information see `elan\n"
    .ascii "                    help toolchain`\n"
    .ascii "    <command>...    \n"
    .ascii "\n"
    .ascii "DISCUSSION:\n"
    .ascii "    Configures an environment to use the given toolchain and then runs\n"
    .ascii "    the specified program. The command may be any program, not just\n"
    .ascii "    lean or lake. This can be used for testing arbitrary toolchains\n"
    .ascii "    without setting an override.\n"
    .ascii "\n"
    .ascii "    Commands explicitly proxied by `elan` (such as `lean` and\n"
    .ascii "    `lake`) also have a shorthand for this available. The toolchain\n"
    .ascii "    can be set by using `+toolchain` as the first argument. These are\n"
    .ascii "    equivalent:\n"
    .ascii "\n"
    .ascii "        $ lake +nightly build\n"
    .ascii "\n"
    .ascii "        $ elan run --install nightly lake build\n"
    .byte 0
.section .note.GNU-stack,"",@progbits
