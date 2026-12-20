/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Linux x86-64 process entry point for Elan's installed-toolchain management commands. */
.intel_syntax noprefix
.equ CAP, 4096
.equ SYS_stat, 4
.equ SYS_lstat, 6
.equ SYS_mkdir, 83
.equ SYS_symlink, 88
.equ DIRECTORY, 0x4000
.equ REGULAR, 0x8000
.equ SYMLINK, 0xa000
.equ S_IFMT, 0xf000

.text
.globl _start
.type _start,@function
_start:
    mov r12, [rsp]
    lea r13, [rsp+8]
    lea r14, [r13+r12*8+8]
    mov [rip+.Lenvp], r14
    jmp .Lenvironment
.Ldispatch:
    mov rdi, r13
    call elan_parse_proxy_args
    cmp rax, -1
    je .Lsetup
    test rax, rax
    jz .Lmanager_args
    mov byte ptr [rip+elan_invoked_as_proxy], 1
    mov [rip+.Lcommand_args], rax
    mov [rip+.Lexplicit], rdx
    jmp .Lhome_path
.Lsetup:
    lea rdi, [r13+8]
    call elan_setup_args
    mov [rip+.Lsetup_default], rax
    jmp .Lhome_path
.Lmanager_args:
    cmp r12, 2
    jb .Lusage
    mov rdi, [r13+8]
    lea rsi, [rip+.Ldump]
    call .Lmatches
    je .Lparse_dump
    mov rdi, [r13+8]
    lea rsi, [rip+.Linstall]
    call .Lmatches
    je .Linstall_top
    mov rdi, [r13+8]
    lea rsi, [rip+.Luninstall]
    call .Lmatches
    je .Luninstall_top
    mov rdi, [r13+8]
    lea rsi, [rip+.Lshow]
    call .Lmatches
    je .Lparse_show
    mov rdi, [r13+8]
    lea rsi, [rip+.Loverride]
    call .Lmatches
    je .Lparse_override
    mov rdi, [r13+8]
    lea rsi, [rip+.Ldefault]
    call .Lmatches
    je .Lparse_default
    mov rdi, [r13+8]
    lea rsi, [rip+.Lwhich]
    call .Lmatches
    je .Lparse_command
    mov rdi, [r13+8]
    lea rsi, [rip+.Lrun]
    call .Lmatches
    je .Lparse_command
    cmp r12, 3
    jb .Lusage
    mov rdi, [r13+8]
    lea rsi, [rip+.Ltoolchain]
    call .Lmatches
    jne .Lusage
    mov rdi, [r13+16]
    lea rsi, [rip+.Linstall]
    call .Lmatches
    je .Linstall_nested
    mov rdi, [r13+16]
    lea rsi, [rip+.Luninstall]
    call .Lmatches
    je .Luninstall_nested
    mov rdi, [r13+16]
    lea rsi, [rip+.Lremove]
    call .Lmatches
    je .Luninstall_nested
    mov rdi, [r13+16]
    lea rsi, [rip+.Lgc]
    call .Lmatches
    je .Lparse_gc
    mov rdi, [r13+16]
    lea rsi, [rip+.Llist]
    call .Lmatches
    jne .Llink_args
    cmp r12, 3
    jne .Lusage
    jmp .Lhome_path
.Llink_args:
    mov rdi, [r13+16]
    lea rsi, [rip+.Llink]
    call .Lmatches
    jne .Lusage
    cmp r12, 6
    jne .Lpositionals
    mov rdi, [r13+24]
    lea rsi, [rip+.Lend_options]
    call .Lmatches
    jne .Lusage
    add r13, 8
    jmp .Lsave_args
.Lpositionals:
    cmp r12, 5
    jne .Lusage
    mov rdi, [r13+24]
    call .Loption
    jc .Lusage
    mov rdi, [r13+32]
    call .Loption
    jc .Lusage
.Lsave_args:
    mov rbx, [r13+24]
    mov [rip+.Lname_arg], rbx
    mov r15, [r13+32]
    mov [rip+.Lroot_arg], r15
    mov rdi, rbx
    call .Lvalid_arg
    test eax, eax
    jz .Lbad_utf8
    mov rdi, r15
    call .Lvalid_arg
    test eax, eax
    jz .Lbad_utf8
    jmp .Lhome_path
.Linstall_top:
    lea rdi, [r13+8]
    mov esi, 3
    jmp .Linstall_options
.Linstall_nested:
    lea rdi, [r13+16]
    mov esi, 4
.Linstall_options:
    call elan_parse_toolchain_args
    mov [rip+.Linstall_args], rax
    jmp .Lhome_path
.Luninstall_top:
    lea rdi, [r13+8]
    mov esi, 1
    jmp .Luninstall_options
.Luninstall_nested:
    lea rdi, [r13+16]
    mov esi, 2
.Luninstall_options:
    call elan_parse_toolchain_args
    mov [rip+.Luninstall_args], rax
    jmp .Lhome_path
.Lparse_gc:
    lea rdi, [r13+24]
    call elan_gc_parse
    mov [rip+.Lgc_flags], eax
    jmp .Lhome_path
.Lparse_dump:
    lea rdi, [r13+16]
    call elan_dump_args
    mov byte ptr [rip+.Ldump_selected], 1
    jmp .Lhome_path
.Lparse_override:
    lea rdi, [r13+8]
    call elan_parse_override_args
    mov [rip+.Loverride_mode], eax
    mov [rip+.Loverride_arg], rdx
    jmp .Lhome_path
.Lparse_show:
    mov byte ptr [rip+.Lshow_selected], 1
    jmp .Lparse_command
.Lparse_default:
    mov byte ptr [rip+.Lset_default], 1
.Lparse_command:
    lea rdi, [r13+8]                /* argv starting at subcommand */
    call elan_parse_command_args
    mov [rip+.Lcommand_args], rax
    mov [rip+.Lexplicit], rdx
    jmp .Lhome_path
.Lenvironment:
    mov rdi, [r14]
    test rdi, rdi
    jz .Lguard
    add r14, 8
    lea rbx, [rip+.Lvars]
.Lenv_match:
    mov rsi, [rbx]
    mov r8, rdi
    mov rcx, [rbx+8]
    repe cmpsb
    je .Lsave_env
    mov rdi, r8
    add rbx, 24
    cmp qword ptr [rbx], 0
    jne .Lenv_match
    jmp .Lenvironment
.Lsave_env:
    mov rax, [rbx+16]
    mov [rax], rdi
    jmp .Lenvironment
.Lguard:
    mov rsi, [rip+.Lrecursion]
    call elan_read_u32
    cmp eax, 5
    ja .Lrecursive
    jmp .Ldispatch
.Lhome_path:
    mov rdi, [rip+.Lelan_home]
    mov rsi, [rip+.Luser_home]
    lea rdx, [rip+.Lhome]
    call elan_home_path
    test eax, eax
    jnz .Lbad_home
    lea rdi, [rip+.Lhome]
    call .Lmkdir_all
    test eax, eax
    js .Lcannot_home
    mov rdx, [rip+.Lsetup_default]
    test rdx, rdx
    jz .Lnot_setup
    lea rdi, [rip+.Lhome]
    mov rsi, [rip+.Luser_home]
    jmp elan_setup
.Lnot_setup:
    cmp byte ptr [rip+.Lshow_selected], 0
    je .Lother_commands
    lea rdi, [rip+.Lhome]
    mov rsi, [rip+.Ltoolchain_env]
    mov rdx, [rip+.Lenvp]
    jmp elan_show
.Lother_commands:
    cmp byte ptr [rip+.Ldump_selected], 0
    je .Lnot_dump
    lea rdi, [rip+.Lhome]
    mov rsi, [rip+.Ltoolchain_env]
    jmp elan_dump_state
.Lnot_dump:
    mov edx, [rip+.Lgc_flags]
    test edx, edx
    jz .Lnot_gc
    lea rdi, [rip+.Lhome]
    mov rsi, [rip+.Ltoolchain_env]
    jmp elan_gc
.Lnot_gc:
    lea rdi, [rip+.Lhome]
    mov rsi, [rip+.Linstall_args]
    mov rdx, [rip+.Lenvp]
    test rsi, rsi
    jnz elan_install
    mov rsi, [rip+.Luninstall_args]
    test rsi, rsi
    jnz elan_uninstall
    mov edx, [rip+.Loverride_mode]
    test edx, edx
    jnz .Loverride_command
    mov rsi, [rip+.Lcommand_args]
    cmp byte ptr [rip+.Lset_default], 0
    jne .Ldefault_command
    test rsi, rsi
    jz .Lmanagement
    mov rdi, [rip+.Lexplicit]
    mov rdx, [rip+.Lenvp]
    lea rcx, [rip+.Lhome]
    mov r8, [rip+.Ltoolchain_env]
    mov r9, [rip+.Lno_notice]
    jmp elan_command_main
.Loverride_command:
    mov rsi, [rip+.Loverride_arg]
    lea rdi, [rip+.Lhome]
    jmp elan_override_main
.Ldefault_command:
    mov rsi, [rsi]
    lea rdi, [rip+.Lhome]
    jmp elan_set_default
.Lmanagement:
    lea rdi, [rip+.Ldestination]
    lea rsi, [rip+.Lhome]
    lea rdx, [rip+.Ldestination+CAP]
    call elan_append_z
    jc .Ltoo_long
    lea rsi, [rip+.Ltoolchains]
    call elan_join_component
    jc .Ltoo_long
    mov r12, rdi                    /* trailing NUL, after toolchains */
    lea rdi, [rip+.Ldestination]
    cmp qword ptr [rip+.Lname_arg], 0
    jne .Llink_toolchain
    call elan_list_toolchains
    jmp .Lsuccess

.Llink_toolchain:
    call .Lmkdir_all
    test eax, eax
    js .Lcannot_toolchains

    /* Source diagnostics show the original spelling. Record the full
     * absolute symlink target separately, without following or normalizing it. */
    lea rdi, [rip+.Lprobe]
    lea rdx, [rip+.Lprobe+CAP]
    mov rsi, [rip+.Lroot_arg]
    call elan_append_z
    jc .Ltoo_long
    lea rsi, [rip+.Lbin]
.ifdef WIN64
    lea rax, [rip+.Lprobe]
    cmp rdi, rax                   /* PathBuf::from("").push("bin") */
.else
    cmp rdi, OFFSET FLAT:.Lprobe   /* PathBuf::from("").push("bin") */
.endif
    jne .Ljoin_bin
    call elan_append_z
    jmp .Lprobe_bin
.Ljoin_bin:
    call elan_join_component
.Lprobe_bin:
    jc .Ltoo_long
    mov r15, rdi
    lea rdi, [rip+.Lprobe]
    call .Ltype
    cmp eax, DIRECTORY
    jne .Lmissing_bin
    mov rdi, r15
    lea rdx, [rip+.Lprobe+CAP]
    lea rsi, [rip+.Llean]
    call elan_join_component
    jc .Ltoo_long
    lea rdi, [rip+.Lprobe]
    call .Ltype
    cmp eax, REGULAR
    jne .Lmissing_lean
    lea rdi, [rip+.Ltarget]
    lea rdx, [rip+.Ltarget+CAP]
    mov rsi, [rip+.Lroot_arg]
    call elan_absolute
    test eax, eax
    jnz .Ltoo_long
    mov rsi, [rip+.Lroot_arg]
    cmp byte ptr [rsi], 0
    jne .Lbuild_dest
    cmp byte ptr [rdi-1], '/'
    je .Lbuild_dest
    lea rsi, [rip+.Lslash]
    call elan_append_z
    jc .Ltoo_long
.Lbuild_dest:
    mov rdi, r12
    lea rdx, [rip+.Ldestination+CAP]
    lea rsi, [rip+.Lslash]
    call elan_append_z
    jc .Ltoo_long
    mov rsi, [rip+.Lname_arg]
    call elan_append_encoded
    jc .Ltoo_long
    /* symlink(2) fails atomically if a destination exists. Never unlink
     * an existing object, including one installed by a concurrent process. */
    lea rdi, [rip+.Ltarget]
    lea rsi, [rip+.Ldestination]
    mov eax, SYS_symlink
    syscall
    test rax, rax
    jz .Lsuccess
    cmp eax, -17                    /* EEXIST */
    jne .Llink_error
    mov rdi, rsi
    lea rsi, [rip+.Lstat]
    mov eax, SYS_lstat
    syscall
    test rax, rax
    js .Llink_error
    mov eax, [rsi+24]
    and eax, S_IFMT
    cmp eax, SYMLINK
    je .Linstalled
    cmp eax, DIRECTORY
    je .Linstalled
    /* An ordinary file at the destination remains untouched in Elan too. */
    lea rdi, [rip+.Lcollision]
    lea rsi, [rip+.Ldestination]
    mov edx, -20                    /* ENOTDIR */
    jmp elan_manage_io_error
.Lsuccess:
    xor edi, edi
    jmp .Lexit

/* Return only the file type (follows links), or negative errno. */
.Ltype:
    lea rsi, [rip+.Lstat]
    mov eax, SYS_stat
    syscall
    test rax, rax
    js .Ltype_done
    mov eax, [rsi+24]
    and eax, S_IFMT
.Ltype_done:
    ret

/* mkdir -p. Preserve original path spelling on return. On existing dirs,
 * permission to create new siblings is not needed. */
.Lmkdir_all:
    push rbx
    push r12
    mov r12, rdi
    call .Ltype
    cmp eax, DIRECTORY
    je .Lmkdir_ok
    mov rbx, r12
.ifdef WIN64
    cmp byte ptr [rbx], 0
    je .Lmkdir_ok
    cmp byte ptr [rbx+1], ':'
    jne .Lsegment
    add rbx, 2
.endif
.Lsegment:
    cmp byte ptr [rbx], '/'
    jne .Lwalk
    inc rbx
    jmp .Lsegment
.Lwalk:
    cmp byte ptr [rbx], 0
    je .Llast
    cmp byte ptr [rbx], '/'
    je .Lslash_dir
    inc rbx
    jmp .Lwalk
.Lslash_dir:
    mov byte ptr [rbx], 0
    mov rdi, r12
    call .Lmkdir
    mov byte ptr [rbx], '/'
    test eax, eax
    js .Lmkdir_return
    jmp .Lsegment
.Llast:
    mov rdi, r12
    call .Lmkdir
    jmp .Lmkdir_return
.Lmkdir_ok:
    xor eax, eax
.Lmkdir_return:
    pop r12
    pop rbx
    ret
.Lmkdir:
    mov esi, 0777
    mov eax, SYS_mkdir
    syscall
    cmp eax, -17                    /* directory may already exist */
    jne .Lmkdir_done
    call .Ltype
    cmp eax, DIRECTORY
    mov eax, -17
    jne .Lmkdir_done
    xor eax, eax
.Lmkdir_done:
    ret

/* Test NUL strings for equality. ZF reports the result. */
.Lmatches:
    lodsb
    cmp al, [rdi]
    jne .Lmatched
    inc rdi
    test al, al
    jne .Lmatches
.Lmatched:
    ret
.Loption:
    cmp byte ptr [rdi], '-'
    jne .Lpos
    cmp byte ptr [rdi+1], 0
    je .Lpos
    stc
    ret
.Lpos:
    clc
    ret
.Lvalid_arg:
    call elan_strlen
    mov rsi, rax
.globl elan_manage_utf8
elan_manage_utf8:
    sub rsp, 24
    mov qword ptr [rsp], 0
    mov qword ptr [rsp+8], 0
    mov rdx, rsp
    lea rcx, [rsp+8]
    call _ZN4lean13validate_utf8EPKhmRmS2_
    add rsp, 24
    ret

.Lmissing_bin:
    lea rdi, [rip+.Lnot_dir]
    jmp .Lprobe_error
.Lmissing_lean:
    lea rdi, [rip+.Lnot_file]
.Lprobe_error:
    lea rsi, [rip+.Lprobe]
    jmp .Lquoted_error
.Linstalled:
    lea rdi, [rip+.Linstalled_prefix]
    mov rsi, [rip+.Lname_arg]
    lea rdx, [rip+.Linstalled_suffix]
    jmp elan_manage_error
.Lquoted_error:
    lea rdx, [rip+.Lquote_end]
    jmp elan_manage_error
.Lbad_utf8:
    lea rsi, [rip+.Lutf8_error]
    jmp .Lone_error
.Lbad_home:
    lea rsi, [rip+.Lhome_error]
    jmp .Lone_error
.Ltoo_long:
    lea rsi, [rip+.Lpath_error]
    jmp .Lone_error
.Lrecursive:
    lea rsi, [rip+.Lrecursion_error]
    jmp .Lone_error
.Lusage:
    lea rsi, [rip+.Lusage_text]
.Lone_error:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail
.Lcannot_home:
    mov edx, eax
    lea rdi, [rip+.Lcreate_home]
    lea rsi, [rip+.Lhome]
    jmp elan_manage_io_error
.Lcannot_toolchains:
    mov edx, eax
    lea rdi, [rip+.Lcreate_toolchains]
    lea rsi, [rip+.Ldestination]
    jmp elan_manage_io_error
.Llink_error:
    mov ebx, eax
    mov edi, 2
    lea rsi, [rip+.Lcreate_link]
    call elan_manage_write
    mov edi, 2
    lea rsi, [rip+.Ltarget]
    call elan_manage_write
    lea rdi, [rip+.Lto]
    lea rsi, [rip+.Ldestination]
    mov edx, ebx
.globl elan_manage_io_error
elan_manage_io_error:
    mov ebx, edx
    mov r12, rsi
    mov rsi, rdi
    mov edi, 2
    call elan_manage_write
    mov rsi, r12
    call elan_manage_write
    lea rsi, [rip+.Lcause]
    call elan_manage_write
    neg ebx
    lea r12, [rip+.Lerrors]
.Lfind_errno:
    mov rsi, [r12+8]
    cmp dword ptr [r12], 0
    je .Lreason
    cmp ebx, [r12]
    je .Lreason
    add r12, 16
    jmp .Lfind_errno
.Lreason:
    call elan_manage_write
    lea rsi, [rip+.Los_error]
    call elan_manage_write
    lea rsi, [rip+.Lnumber+16]
    mov byte ptr [rsi], 0
    mov eax, ebx
    mov r8d, 10
.Ldecimal:
    xor edx, edx
    div r8d
    add dl, '0'
    dec rsi
    mov [rsi], dl
    test eax, eax
    jne .Ldecimal
    call elan_manage_write
    lea rsi, [rip+.Lclose_paren]
    call elan_manage_write
    jmp elan_manage_fail

/* Prefix, name, suffix (all NUL-terminated). Exit with Elan's error status. */
.globl elan_manage_error
elan_manage_error:
    mov r12, rsi
    mov r13, rdx
    mov rsi, rdi
    mov edi, 2
    call elan_manage_write
    mov rsi, r12
    call elan_manage_write
    mov rsi, r13
    call elan_manage_write
.globl elan_manage_fail
elan_manage_fail:
    mov edi, 1
.Lexit:
    mov eax, 60
    syscall

/* (rdi = fd, rsi = NUL string). Leaves rdi intact. */
.globl elan_manage_write
elan_manage_write:
    xor edx, edx
.Lcount:
    cmp byte ptr [rsi+rdx], 0
    je .Lwrite
    inc rdx
    jmp .Lcount
.Lwrite:
    test rdx, rdx
    jz .Lwritten
    mov eax, 1
    syscall
    cmp rax, -4
    je .Lwrite
    test rax, rax
    jle elan_manage_fail
    add rsi, rax
    sub rdx, rax
    jmp .Lwrite
.Lwritten:
    ret

.section .rodata
.Linstall: .asciz "install"
.Luninstall: .asciz "uninstall"
.Lremove: .asciz "remove"
.Loverride: .asciz "override"
.Lshow: .asciz "show"
.Ldump: .asciz "dump-state"
.Ldefault: .asciz "default"
.Lrun: .asciz "run"
.Lwhich: .asciz "which"
.Ltoolchain: .asciz "toolchain"
.Ltoolchains: .asciz "toolchains"
.Llink: .asciz "link"
.Llist: .asciz "list"
.Lgc: .asciz "gc"
.Lend_options: .asciz "--"
.Lbin: .asciz "bin"
.ifdef WIN64
.Llean: .asciz "lean.exe"
.else
.Llean: .asciz "lean"
.endif
.Lslash: .asciz "/"
.Lelan_var: .ascii "ELAN_HOME="
.Lhome_var: .ascii "HOME="
.Ltoolchain_var: .ascii "ELAN_TOOLCHAIN="
.Lrecursion_var: .ascii "LEAN_RECURSION_COUNT="
.Lnotice_var: .ascii "ELAN_NO_OVERRIDE_NOTICE="
.Larchive_var: .ascii "ELAN_DIST_ARCHIVE_DIR="
.balign 8
.Lvars:
    .quad .Lelan_var, 10, .Lelan_home
    .quad .Lhome_var, 5, .Luser_home
    .quad .Ltoolchain_var, 15, .Ltoolchain_env
    .quad .Lrecursion_var, 21, .Lrecursion
    .quad .Lnotice_var, 24, .Lno_notice
    .quad .Larchive_var, 22, elan_dist_archive_dir
    .quad 0
.Linstalled_prefix: .asciz "error: '"
.Linstalled_suffix: .asciz "' is already installed\n"
.Lquote_end: .asciz "'\n"
.Lnot_dir: .asciz "error: not a directory: '"
.Lnot_file: .asciz "error: not a file: '"
.Lcreate_home: .asciz "error: could not create home directory: '"
.Lcreate_toolchains: .asciz "error: could not create toolchains directory: '"
.Lcreate_link: .asciz "error: could not create link from '"
.Lto: .asciz "' to '"
.Lcollision: .asciz "error: could not remove 'install' directory: '"
.Lcause: .asciz "'\ninfo: caused by: "
.Los_error: .asciz " (os error "
.Lclose_paren: .asciz ")\n"
.Lrecursion_error: .asciz "error: infinite recursion detected\n"
.Lpath_error: .asciz "error: toolchain path exceeds 4095 bytes\n"
.Lhome_error: .asciz "error: could not resolve Elan home directory\n"
.Lutf8_error: .asciz "error: command arguments must be UTF-8\n"
.Lusage_text: .asciz "usage: elan toolchain list | elan toolchain gc [--json] [--delete] | elan toolchain install NAME... | elan toolchain uninstall NAME... | elan toolchain link [--] NAME PATH | elan override list/set/unset | elan show | elan dump-state --no-net | elan default TOOLCHAIN | elan which COMMAND | elan run [--install] TOOLCHAIN COMMAND [ARG ...]\n"
.Lnot_found: .asciz "No such file or directory"
.Lfd_limit: .asciz "No file descriptors available"
.Lpermission: .asciz "Permission denied"
.Linvalid_argument: .asciz "Invalid argument"
.Lexec_format: .asciz "Exec format error"
.Largs_long: .asciz "Argument list too long"
.Ltext_busy: .asciz "Text file busy"
.Lexists: .asciz "File exists"
.Lnot_directory: .asciz "Not a directory"
.Lreadonly: .asciz "Read-only file system"
.Lfull: .asciz "No space left on device"
.Llong: .asciz "Filename too long"
.Lloop: .asciz "Too many levels of symbolic links"
.Lother: .asciz "Filesystem error"
.balign 8
.Lerrors:
    .quad 24,.Lfd_limit, 22,.Linvalid_argument, 8,.Lexec_format, 7,.Largs_long, 26,.Ltext_busy, 2,.Lnot_found, 13,.Lpermission, 17,.Lexists, 20,.Lnot_directory
    .quad 28,.Lfull, 30,.Lreadonly, 36,.Llong, 40,.Lloop, 0,.Lother
.section .bss
.balign 8
.Luninstall_args: .skip 8
.Linstall_args: .skip 8
.globl elan_dist_archive_dir
elan_dist_archive_dir: .skip 8
.Loverride_arg: .skip 8
.Loverride_mode: .skip 4
.Lgc_flags: .skip 4
.Lshow_selected: .skip 1
.Ldump_selected: .skip 1
.globl elan_invoked_as_proxy
elan_invoked_as_proxy: .skip 1
.Lset_default: .skip 1
.balign 8
.Lenvp: .skip 8
.Lcommand_args: .skip 8
.Lexplicit: .skip 8
.Ltoolchain_env: .skip 8
.Lsetup_default: .skip 8
.Lname_arg: .skip 8
.Lroot_arg: .skip 8
.Lelan_home: .skip 8
.Luser_home: .skip 8
.Lrecursion: .skip 8
.Lno_notice: .skip 8
.Lstat: .skip 144
.Lnumber: .skip 17
.Lhome: .skip CAP
.Lprobe: .skip CAP
.Ltarget: .skip CAP
.Ldestination: .skip CAP
.section .note.GNU-stack,"",@progbits
