/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Noninteractive offline subset of Elan 4.2.4 setup_mode::main and
 * self_update::install. No changes to shell startup files. */
.intel_syntax noprefix
.equ CAP,4096
.equ OPEN_DIR,0x90000              /* O_DIRECTORY | O_CLOEXEC */
.equ NEW_FILE,0x800c1              /* O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC */
.text

/* argv after program name -> original name or "stable".
 * Parse everything before the manager creates the destination directory. */
.globl elan_setup_args
elan_setup_args:
    push rbx
    push rbp
    push r12
    mov rbx, rdi
    xor ebp, ebp
    xor r12d, r12d
.Larg:
    mov r8, [rbx]
    add rbx, 8
    test r8, r8
    jz .Lend
    cmp byte ptr [r8], '-'
    jne .Lusage
    cmp byte ptr [r8+1], '-'
    jne .Lshort
    lea rsi, [rip+.Lno_modify]
    call .Lequal
    je .Lpath_opt
    lea rsi, [rip+.Lverbose]
    call .Lequal
    je .Lverbose_opt
    lea rsi, [rip+.Lhelp]
    call .Lequal
    je .Lshow_help
    lea rsi, [rip+.Lversion]
    call .Lequal
    je .Lshow_version
    lea rsi, [rip+.Ldefault]
    call .Lequal
    je .Lnext_value
    cmp al, 0
    jne .Lusage
    cmp byte ptr [rdi], '='
    jne .Lusage
    lea r8, [rdi+1]
    jmp .Lvalue
.Lnext_value:
    mov r8, [rbx]
    add rbx, 8
    test r8, r8
    jz .Lusage
    cmp byte ptr [r8], '-'
    je .Lusage
.Lvalue:
    test r12, r12
    jnz .Lusage
    mov r12, r8
    mov rdi, r12
    call elan_strlen
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz elan_command_bad_argument
    jmp .Larg
.Lpath_opt:
    bts ebp, 1
    jc .Lusage
    jmp .Larg
.Lverbose_opt:
    bts ebp, 2
    jc .Lusage
    jmp .Larg
.Lshort:
    inc r8
    cmp byte ptr [r8], 0
    je .Lusage
.Lshort_char:
    mov al, [r8]
    inc r8
    cmp al, 'h'
    je .Lshow_help
    cmp al, 'V'
    je .Lshow_version
    cmp al, 'v'
    je .Lverbose_char
    cmp al, 'y'
    jne .Lusage
    bts ebp, 0
    jmp .Lmore
.Lverbose_char:
    bts ebp, 2
.Lmore:
    jc .Lusage
    cmp byte ptr [r8], 0
    jne .Lshort_char
    jmp .Larg
.Lend:
    and ebp, 3
    cmp ebp, 3
    jne .Lusage
    lea rax, [rip+.Lstable]
    test r12, r12
    cmovnz rax, r12
    pop r12
    pop rbp
    pop rbx
    ret
.Lequal:
    mov rdi, r8
.Lcharacter:
    lodsb
    cmp al, [rdi]
    jne .Lcompared
    inc rdi
    test al, al
    jnz .Lcharacter
.Lcompared:
    ret
.Lshow_version:
    lea rsi, [rip+.Lversion_text]
    jmp .Lprint
.Lshow_help:
    lea rsi, [rip+.Lhelp_text]
.Lprint:
    mov edi, 1
    call elan_manage_write
    jmp .Lsuccess
.Lusage:
    mov edi, 2
    lea rsi, [rip+.Lusage_text]
    call elan_manage_write
    jmp elan_manage_fail

/* rdi=absolute Elan home, rsi=HOME or null, rdx=requested toolchain.
 * Serialize bootstrap processes on bin/ (settings uses its own parent lock).
 * Each published name becomes visible only once its bytes are complete. */
.globl elan_setup
elan_setup:
    mov r12, rdi
    mov r13, rdx
    call .Lformat_env
    mov rdi, r12
    mov esi, OPEN_DIR
    mov eax, 2
    syscall
    test rax, rax
    js .Lio
    mov r14, rax
    mov rdi, r14
    lea rsi, [rip+.Lbin]
    mov edx, 0777
    mov eax, 258                     /* mkdirat */
    syscall
    cmp eax, -17
    je .Lopen_bin
    test rax, rax
    js .Lio
.Lopen_bin:
    mov edx, OPEN_DIR | 0x20000      /* disallow redirecting bin via a symlink */
    mov eax, 257
    syscall
    test rax, rax
    js .Lio
    mov r15, rax
.Llock:
    mov rdi, r15
    mov esi, 2
    mov eax, 73
    syscall
    cmp eax, -4
    je .Llock
    test rax, rax
    js .Lio
    /* Reject a directory or special-file conflict before changing bin/elan. */
    lea rbx, [rip+.Ltools]
.Lpreflight:
    mov rdi, r15
    mov rsi, [rbx]
    test rsi, rsi
    jz .Lenv_check
    call .Lcheck
    add rbx, 8
    jmp .Lpreflight
.Lenv_check:
    mov rdi, r14
    lea rsi, [rip+.Lenv]
    call .Lcheck
    call .Lrandom_name
.ifdef WIN64
    mov eax, 0x500                  /* GetModuleFileNameW */
.else
    lea rdi, [rip+.Lexe]
    mov esi, 0x80000
    mov eax, 2
.endif
    syscall
    test rax, rax
    js .Lio
    mov rbx, rax
    mov rdi, rbx
    lea rsi, [rip+.Lstat]
    mov eax, 5
    syscall
    test rax, rax
    js .Lio
    mov r10d, 0600
    call .Lcreate
    mov rbp, [rip+.Lstat+48]
.Lcopy:
    mov rdi, r9
    mov rsi, rbx
    xor edx, edx
    mov r10, rbp
    mov eax, 40                      /* sendfile from this running executable */
    syscall
    cmp eax, -4
    je .Lcopy
    test rax, rax
    js .Lrollback
    jz .Lshort_write
    sub rbp, rax
    jnz .Lcopy
    mov rdi, rbx
    mov eax, 3
    syscall
    mov rdi, r9
    mov esi, 0755
    mov eax, 91                      /* fchmod, never propagate special bits */
    syscall
    test rax, rax
    js .Lrollback
    call .Lclose
    lea r10, [rip+.Lmanager]
    call .Lpublish
    lea rbx, [rip+.Ltools+8]
.Llink:
    cmp qword ptr [rbx], 0
    je .Lselect
    mov rdi, r15
    lea rsi, [rip+.Lmanager]
    mov rdx, r15
    lea r10, [rip+.Ltemp]
    xor r8d, r8d
    mov eax, 265                     /* linkat */
    syscall
    test rax, rax
    jns .Lpublish_link
    cmp eax, -95                     /* EOPNOTSUPP */
    je .Lsymlink
    cmp eax, -31                     /* EMLINK */
    je .Lsymlink
    cmp eax, -1                      /* EPERM, e.g. hardlinks not allowed */
    jne .Lio
.Lsymlink:
    lea rdi, [rip+.Lmanager]
    mov rsi, r15
    lea rdx, [rip+.Ltemp]
    mov eax, 266                     /* relative symlinkat */
    syscall
    test rax, rax
    js .Lio
.Lpublish_link:
    mov r10, [rbx]
    call .Lpublish
    add rbx, 8
    jmp .Llink

.Lselect:
    /* The settings transaction locks its own parent directory, which could
     * itself be bin/ when settings.toml is a symlink. Release our lock first. */
    mov rdi, r15
    mov eax, 3
    syscall
    mov r8, r13
    lea rsi, [rip+.Lnone]
    call .Lequal
    je .Lwrite_env
    mov rdi, r13
    xor esi, esi
    mov rdx, r12
    call elan_select_cached_for_command
    test rax, rax
    jz elan_command_selection_error
    mov rdi, r12
    mov rsi, r13
    call elan_setup_default
.Lwrite_env:
    mov r15, r14
    mov r10d, 0666
    call .Lcreate
    mov rdi, r9
    lea rsi, [rip+.Lscript]
    mov rdx, [rip+.Llength]
.Lwrite:
    mov eax, 1
    syscall
    cmp eax, -4
    je .Lwrite
    test rax, rax
    js .Lrollback
    jz .Lshort_write
    add rsi, rax
    sub rdx, rax
    jnz .Lwrite
    call .Lclose
    lea r10, [rip+.Lenv]
    call .Lpublish
.Lsuccess:
    xor edi, edi
    mov eax, 60
    syscall

.Lcheck:
    lea rdx, [rip+.Lstat]
    mov r10d, 0x100                  /* AT_SYMLINK_NOFOLLOW */
    mov eax, 262
    syscall
    cmp eax, -2
    je .Lok
    test rax, rax
    js .Lio
    mov ecx, [rdx+24]
    and ecx, 0xf000
    cmp ecx, 0x8000
    je .Lok
    cmp ecx, 0xa000
    je .Lok
    mov eax, -17
    jmp .Lio
.Lcreate:
    mov rdi, r15
    lea rsi, [rip+.Ltemp]
    mov edx, NEW_FILE
    mov eax, 257
    syscall
    test rax, rax
    js .Lio
    mov r9, rax
    ret
.Lclose:
    mov rdi, r9
    mov eax, 3
    syscall
    test rax, rax
    js .Lrollback
    ret
.Lpublish:
    mov rdi, r15
    lea rsi, [rip+.Ltemp]
    mov rdx, r15
    mov eax, 264                     /* renameat over old file/link */
    syscall
    test rax, rax
    js .Lrollback
.Lok:
    ret
.Lshort_write:
    mov eax, -5
.Lrollback:
    mov ebx, eax
    mov rdi, r15
    lea rsi, [rip+.Ltemp]
    xor edx, edx
    mov eax, 263
    syscall
    mov eax, ebx
.Lio:
    mov edx, eax
    lea rdi, [rip+.Lerror]
    mov rsi, r12
    jmp elan_manage_io_error

.Lrandom_name:
    lea rdi, [rip+.Lrandom]
    mov esi, 8
    xor edx, edx
    mov eax, 318
    syscall
    cmp eax, -4
    je .Lrandom_name
    test rax, rax
    js .Lio
    cmp eax, 8
    jne .Lrandom_name
    mov rax, [rdi]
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
    ret

/* Render a shell double-quoted literal. Only the intentional references to
 * HOME and PATH may expand. The buffer fits two bytes per input path byte. */
.Lformat_env:
.ifdef WIN64
    # %~dp0 also works after the installation has been moved.
    mov qword ptr [rip+.Llength], .Lscript_end-.Lscript
    ret
.else
    xor edi, edi
    lea rdx, [rip+.Ldefault_home]
    call elan_home_path
    test eax, eax
    jnz .Lcustom
    mov r8, r12
    lea rsi, [rip+.Ldefault_home]
    call .Lequal
    je .Lstandard
    test al, al
    jnz .Lcustom
.Ltrailing:
    cmp byte ptr [rdi], '/'
    jne .Ltrailing_done
    inc rdi
    jmp .Ltrailing
.Ltrailing_done:
    cmp byte ptr [rdi], 0
    jne .Lcustom
.Lstandard:
    lea rsi, [rip+.Lhome_var]
    lea rdi, [rip+.Lscript_start]
    lea rdx, [rip+.Lscript_end]
    call elan_append_z
    jmp .Lsuffix
.Lcustom:
    lea rdi, [rip+.Lscript_start]
    mov rsi, r12
.Lescape:
    lodsb
    test al, al
    jz .Lsuffix
    cmp al, '"'
    je .Lspecial
    cmp al, '$'
    je .Lspecial
    cmp al, 92
    je .Lspecial
    cmp al, 96
    jne .Lemit
.Lspecial:
    mov byte ptr [rdi], 92
    inc rdi
.Lemit:
    stosb
    jmp .Lescape
.Lsuffix:
    lea rsi, [rip+.Ltail]
    lea rdx, [rip+.Lscript_end]
    call elan_append_z
    sub rdi, OFFSET FLAT:.Lscript
    mov [rip+.Llength], rdi
    ret
.endif

.section .rodata
.Lusage_text: .asciz "usage: elan-init -y --no-modify-path [--default-toolchain TOOLCHAIN]\n"
.Lversion_text: .asciz "elan-init 4.2.4 (227caca13 2026-08-25)\n"
.Lhelp_text:
    .ascii "elan-init 4.2.4 (227caca13 2026-08-25)\nThe installer for elan\n\nUSAGE:\n"
    .ascii "    elan-init [FLAGS] [OPTIONS]\n\nFLAGS:\n"
    .ascii "    -v, --verbose           Enable verbose output\n"
    .ascii "    -y                      Disable confirmation prompt.\n"
    .ascii "        --no-modify-path    Don't configure the PATH environment variable\n"
    .ascii "    -h, --help              Prints help information\n"
    .ascii "    -V, --version           Prints version information\n\nOPTIONS:\n"
    .asciz "        --default-toolchain <default-toolchain>    Choose a default toolchain\n"
.Lno_modify: .asciz "--no-modify-path"
.Lverbose: .asciz "--verbose"
.Lhelp: .asciz "--help"
.Lversion: .asciz "--version"
.Ldefault: .asciz "--default-toolchain"
.Lnone: .asciz "none"
.Lstable: .asciz "stable"
.Lhome_var: .asciz "$HOME/.elan"
.Ltail: .asciz "/bin:$PATH\"\n"
.Lerror: .asciz "error: could not install elan in '"
.Lbin: .asciz "bin"
.ifdef WIN64
.Lenv: .asciz "env.cmd"
.Lmanager: .asciz "elan.exe"
.Llean: .asciz "lean.exe"
.Lleanpkg: .asciz "leanpkg.exe"
.Lleanchecker: .asciz "leanchecker.exe"
.Lleanc: .asciz "leanc.exe"
.Lleanmake: .asciz "leanmake.exe"
.Llake: .asciz "lake.exe"
.else
.Lenv: .asciz "env"
.Lexe: .asciz "/proc/self/exe"
.Lmanager: .asciz "elan"
.Llean: .asciz "lean"
.Lleanpkg: .asciz "leanpkg"
.Lleanchecker: .asciz "leanchecker"
.Lleanc: .asciz "leanc"
.Lleanmake: .asciz "leanmake"
.Llake: .asciz "lake"
.endif
.balign 8
.Ltools: .quad .Lmanager, .Llean, .Lleanpkg, .Lleanchecker, .Lleanc, .Lleanmake, .Llake, 0
.Lhex: .ascii "0123456789abcdef"
.section .data
.Ltemp: .ascii ".elan-init-"
.Ldigits: .asciz "0000000000000000"
.ifdef WIN64
.Lscript: .ascii "@set \"ELAN_HOME=%~dp0.\"\r\n@set \"PATH=%~dp0bin;%PATH%\"\r\n"
.else
.Lscript: .ascii "export PATH=\""
.Lscript_start: .skip 2 * CAP + 32
.endif
.Lscript_end:
.section .bss
.balign 8
.Lstat: .skip 144
.Lrandom: .skip 8
.Llength: .skip 8
.Ldefault_home: .skip CAP
.section .note.GNU-stack,"",@progbits
