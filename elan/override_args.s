/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* CLI grammar of Elan v4.2.4's directory-override subcommands. */
.intel_syntax noprefix
.equ PATH_SEEN, 1
.equ NONEXISTENT, 2
.equ END_OPTIONS, 4
.equ EXPECT_PATH, 8
.equ REPEATED_PATH, 16
.equ REPEATED_NONEXISTENT, 32

.text
/* rdi = kernel argv at "override". Return eax = list(1), set(2),
 * unset current(3), explicit path(4), or nonexistent(5). rdx = selected
 * toolchain or explicit path; NULL for all other modes. Help and usage errors
 * terminate the process. As for command_args.s, option spellings are writable. */
.globl elan_parse_override_args
elan_parse_override_args:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    mov rbx, rdi
    xor ebp, ebp                    /* root, then list/set/unset */
    xor r12d, r12d                  /* options already encountered */
    xor r13d, r13d                  /* selected positional or --path value */
.Lnext:
    add rbx, 8
    mov r14, [rbx]
    test r14, r14
    jz .Lfinish
    test r12b, END_OPTIONS
    jnz .Lpositional
    cmp byte ptr [r14], '-'
    jne .Lpositional
    mov al, [r14+1]
    test al, al                     /* a single hyphen is a value */
    jz .Lpositional
    and r12d, ~EXPECT_PATH
    cmp al, '-'
    je .Llong
    cmp al, 'h'
    je .Lhelp
    /* Clap shows only the first short flag, including non-ASCII scalars. */
    lea rdi, [r14+2]
.Lshort_end:
    mov al, [rdi]
    and al, 0xc0
    cmp al, 0x80
    jne .Lclip
    inc rdi
    jmp .Lshort_end
.Lclip:
    mov byte ptr [rdi], 0
    jmp .Lunexpected
.Llong:
    cmp byte ptr [r14+2], 0
    jne .Lsplit
    or r12d, END_OPTIONS
    jmp .Lnext
.Lsplit:
    lea r8, [r14+2]
.Lfind_equals:
    mov al, [r8]
    test al, al
    jz .Lno_equals
    inc r8
    cmp al, '='
    jne .Lfind_equals
    mov byte ptr [r8-1], 0
.Lleading_equals:
    cmp byte ptr [r8], '='
    jne .Loption
    inc r8
    jmp .Lleading_equals
.Lno_equals:
    xor r8d, r8d
.Loption:
    lea rsi, [rip+.Lhelp_option]
    call .Lmatch
    je .Lhelp
    cmp ebp, 3
    jne .Lunexpected
    lea rsi, [rip+.Lpath_option]
    call .Lmatch
    jne .Lother_option
    test r12b, PATH_SEEN
    jz .Lfirst_path
    or r12d, REPEATED_PATH
.Lfirst_path:
    or r12d, PATH_SEEN
    test r8, r8
    jz .Lexpect
    mov r13, r8
    jmp .Lnext
.Lexpect:
    or r12d, EXPECT_PATH
    jmp .Lnext
.Lother_option:
    lea rsi, [rip+.Lnonexistent_option]
    call .Lmatch
    jne .Lunexpected
    test r12b, NONEXISTENT
    jz .Lfirst_nonexistent
    or r12d, REPEATED_NONEXISTENT
.Lfirst_nonexistent:
    or r12d, NONEXISTENT
    jmp .Lnext
.Lpositional:
    test r12b, EXPECT_PATH
    jnz .Lvalue
    test ebp, ebp
    jnz .Lsub_arg
    test r12b, END_OPTIONS
    jnz .Lunexpected
    call .Lsubcommand
    mov ebp, eax
    test eax, eax
    jz .Lunexpected
    cmp eax, 4
    jne .Lnext
    /* "help [subcommand]" recognizes the same aliases as direct use. */
    mov r14, [rbx+8]
    xor ebp, ebp
    test r14, r14
    jz .Lhelp
    call .Lsubcommand
    mov ebp, eax
    test eax, eax
    jz .Lunknown_help
    mov r14, [rbx+16]
    test r14, r14
    jnz .Lunknown_help
    jmp .Lhelp
.Lsub_arg:
    cmp ebp, 2
    jne .Lunexpected
    test r13, r13
    jnz .Lunexpected
.Lvalue:
    mov r13, r14
    and r12d, ~EXPECT_PATH
    jmp .Lnext
.Lfinish:
    test ebp, ebp
    jz .Lmissing_subcommand
    cmp ebp, 2
    je .Ltoolchain
    cmp ebp, 3
    jne .Lready
    test r12b, PATH_SEEN
    jz .Lunset_mode
    test r13, r13
    jz .Lmissing_path
    mov ebp, 4
.Lunset_mode:
    /* Clap validates duplicate flags after the complete argument scan. */
    test r12b, REPEATED_PATH
    jnz .Lduplicate_path
    test r12b, REPEATED_NONEXISTENT
    jnz .Lduplicate_nonexistent
    test r12b, NONEXISTENT
    jz .Lready
    mov ebp, 5
    xor r13d, r13d                  /* --nonexistent takes priority */
    jmp .Lready
.Ltoolchain:
    test r13, r13
    jz .Lmissing_toolchain
.Lready:
    test r13, r13
    jz .Lreturn
    mov rdi, r13
    call elan_strlen
    mov rsi, rax
    mov rdi, r13
    call elan_manage_utf8
    test eax, eax
    jz elan_command_bad_argument
.Lreturn:
    mov eax, ebp
    mov rdx, r13
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

/* r14 points to the token. eax = canonical command index, 0 if unknown. */
.Lsubcommand:
    lea r9, [rip+.Lcommands]
.Lcandidate:
    mov rsi, [r9]
    test rsi, rsi
    jz .Lnone
    call .Lmatch
    je .Lmatched
    add r9, 16
    jmp .Lcandidate
.Lmatched:
    mov eax, [r9+8]
    ret
.Lnone:
    xor eax, eax
    ret
.Lmatch:
    mov rdi, r14
.Lbyte:
    lodsb
    cmp al, [rdi]
    jne .Lend
    inc rdi
    test al, al
    jnz .Lbyte
.Lend:
    ret

.Lhelp:
    lea rax, [rip+.Lhelp_text]
    mov rsi, [rax+rbp*8]
    mov edi, 1
    call elan_manage_write
    xor edi, edi
    mov eax, 60
    syscall
.Lmissing_subcommand:
    lea rsi, [rip+.Lroot_help]
    jmp .Lerror
.Lunknown_help:
    mov edi, 2
    lea rsi, [rip+.Lbad_help]
    call elan_manage_write
    mov rsi, r14
    call elan_manage_write
    lea rsi, [rip+.Lhelp_error_tail]
    jmp .Lerror
.Lmissing_toolchain:
    lea rsi, [rip+.Lrequired]
    jmp .Lusage
.Lmissing_path:
    lea rsi, [rip+.Lmissing]
    jmp .Lusage
.Lduplicate_path:
    lea rsi, [rip+.Lrepeat_path]
    jmp .Lusage
.Lduplicate_nonexistent:
    lea rsi, [rip+.Lrepeat_nonexistent]
    jmp .Lusage
.Lunexpected:
    mov edi, 2
    lea rsi, [rip+.Lfound]
    call elan_manage_write
    mov rsi, r14
    call elan_manage_write
    lea rsi, [rip+.Lbad_arg]
.Lusage:
    mov edi, 2
    call elan_manage_write
    cmp ebp, 3
    jae .Lunset_error
    lea rax, [rip+.Lusages]
    mov rsi, [rax+rbp*8]
    jmp .Lerror
.Lunset_error:
    mov eax, r12d
    and eax, PATH_SEEN | NONEXISTENT
    lea rdi, [rip+.Lunset_usages]
    mov rsi, [rdi+rax*8]
.Lerror:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail

.section .rodata
.Llist: .asciz "list"
.Lset: .asciz "set"
.Ladd: .asciz "add"
.Lunset: .asciz "unset"
.Lremove: .asciz "remove"
.Lhelp_command: .asciz "help"
.Lhelp_option: .asciz "--help"
.Lpath_option: .asciz "--path"
.Lnonexistent_option: .asciz "--nonexistent"
.Lrequired: .asciz "error: The following required arguments were not provided:\n    <toolchain>\n"
.Lmissing: .asciz "error: The argument '--path <path>' requires a value but none was supplied\n"
.Lrepeat_path: .asciz "error: The argument '--path <path>' was provided more than once, but cannot be used multiple times\n"
.Lrepeat_nonexistent: .asciz "error: The argument '--nonexistent' was provided more than once, but cannot be used multiple times\n"
.Lfound: .asciz "error: Found argument '"
.Lbad_arg: .asciz "' which wasn't expected, or isn't valid in this context\n"
.Lbad_help: .asciz "error: The subcommand '"
.Lhelp_error_tail: .asciz "' wasn't recognized\n\nUSAGE:\n\telan override help <subcommands>...\n\nFor more information try --help\n"
.macro USAGE label, suffix
\label: .asciz "\nUSAGE:\n    elan override \suffix\n\nFor more information try --help\n"
.endm
USAGE .Lroot_usage, "<SUBCOMMAND>"
USAGE .Llist_usage, "list"
USAGE .Lset_usage, "set <toolchain>"
USAGE .Lunset_usage, "unset [FLAGS] [OPTIONS]"
USAGE .Lpath_usage, "unset --path <path>"
USAGE .Lnonexistent_usage, "unset --nonexistent"
USAGE .Lboth_usage, "unset --nonexistent --path <path>"
.balign 8
.Lcommands: .quad .Llist, 1, .Lset, 2, .Ladd, 2, .Lunset, 3, .Lremove, 3, .Lhelp_command, 4, 0, 0
.Lhelp_text: .quad .Lroot_help, .Llist_help, .Lset_help, .Lunset_help, .Lhelp_help
.Lusages: .quad .Lroot_usage, .Llist_usage, .Lset_usage, .Lunset_usage
.Lunset_usages: .quad .Lunset_usage, .Lpath_usage, .Lnonexistent_usage, .Lboth_usage
.Lroot_help:
    .ascii "elan-override \n"
    .ascii "Modify directory toolchain overrides\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan override <SUBCOMMAND>\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help    Prints help information\n"
    .ascii "\n"
    .ascii "SUBCOMMANDS:\n"
    .ascii "    list     List directory toolchain overrides\n"
    .ascii "    set      Set the override toolchain for a directory\n"
    .ascii "    unset    Remove the override toolchain for a directory\n"
    .ascii "    help     Prints this message or the help of the given subcommand(s)\n"
    .ascii "\n"
    .ascii "DISCUSSION:\n"
    .ascii "    Overrides configure elan to use a specific toolchain when\n"
    .ascii "    running in a specific directory.\n"
    .ascii "\n"
    .ascii "    elan will automatically select the Lean toolchain specified in\n"
    .ascii "    the `lean-toolchain` file when inside a Lean package, but\n"
    .ascii "    directories can also be assigned their own Lean toolchain manually\n"
    .ascii "    with `elan override`. When a directory has an override then any\n"
    .ascii "    time `lean` or `lake` is run inside that directory, or one of\n"
    .ascii "    its child directories, the override toolchain will be invoked.\n"
    .ascii "\n"
    .ascii "    To pin to a specific nightly:\n"
    .ascii "\n"
    .ascii "        $ elan override set nightly-2023-09-06\n"
    .ascii "\n"
    .ascii "    Or a specific stable release:\n"
    .ascii "\n"
    .ascii "        $ elan override set 4.0.0\n"
    .ascii "\n"
    .ascii "    To see the active toolchain use `elan show`. To remove the\n"
    .ascii "    override and use the default toolchain again, `elan override\n"
    .ascii "    unset`.\n"
    .byte 0
.Llist_help:
    .ascii "elan-override-list \n"
    .ascii "List directory toolchain overrides\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan override list\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help    Prints help information\n"
    .byte 0
.Lset_help:
    .ascii "elan-override-set \n"
    .ascii "Set the override toolchain for a directory\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan override set <toolchain>\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help    Prints help information\n"
    .ascii "\n"
    .ascii "ARGS:\n"
    .ascii "    <toolchain>    Toolchain name, such as 'stable', 'beta', 'nightly', or '4.3.0'. For more information see `elan\n"
    .ascii "                   help toolchain`\n"
    .byte 0
.Lunset_help:
    .ascii "elan-override-unset \n"
    .ascii "Remove the override toolchain for a directory\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan override unset [FLAGS] [OPTIONS]\n"
    .ascii "\n"
    .ascii "FLAGS:\n"
    .ascii "    -h, --help           Prints help information\n"
    .ascii "        --nonexistent    Remove override toolchain for all nonexistent directories\n"
    .ascii "\n"
    .ascii "OPTIONS:\n"
    .ascii "        --path <path>    Path to the directory\n"
    .ascii "\n"
    .ascii "DISCUSSION:\n"
    .ascii "    If `--path` argument is present, removes the override toolchain\n"
    .ascii "    for the specified directory. If `--nonexistent` argument is\n"
    .ascii "    present, removes the override toolchain for all nonexistent\n"
    .ascii "    directories. Otherwise, removes the override toolchain for the\n"
    .ascii "    current directory.\n"
    .byte 0
.Lhelp_help:
    .ascii "elan-override-help \n"
    .ascii "Prints this message or the help of the given subcommand(s)\n"
    .ascii "\n"
    .ascii "USAGE:\n"
    .ascii "    elan override help [subcommand]...\n"
    .ascii "\n"
    .ascii "ARGS:\n"
    .ascii "    <subcommand>...    The subcommand whose help message to display\n"
    .byte 0
.section .note.GNU-stack,"",@progbits
