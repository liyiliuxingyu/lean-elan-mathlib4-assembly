/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan v4.2.4 elan_mode::show. Read sorted installed descriptors, resolve
 * the active toolchain and the global default independently, then render. */
.intel_syntax noprefix
.equ CAP, 4096
.text
.globl elan_show
/* rdi=Elan home, rsi=env toolchain, rdx=inherited envp. */
elan_show:
    mov r12, rdi
    mov r13, rsi
    mov [rip+.Lenvp], rdx
    lea rdi, [rip+.Lpath]
    mov esi, CAP
    mov eax, 79                    /* current_dir is obtained before list */
    syscall
    test rax, rax
    js .Lcwd_error
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    mov rsi, r12
    call elan_append_z
    jc .Lfull
    lea rsi, [rip+.Ltoolchains]
    call elan_join_component
    jc .Lfull
    lea rdi, [rip+.Lpath]
    call elan_installed_snapshot
    mov [rip+.Linstalled], rax
    xor edi, edi
    mov rsi, r13
    mov rdx, r12
    call elan_select_cached_for_command
    test rax, rax
    jz .Lsave_error
    mov [rip+.Lkind], edx
    lea rdi, [rip+.Lactive]
    mov rsi, rax
    call .Lcopy
    jmp .Lread_default
.Lsave_error:
    mov [rip+.Lerror], ecx
    cmp ecx, 1
    je .Lfirst_arg
    cmp ecx, 2
    jne .Lread_default
    lea rdi, [rip+.Lerror2]
    mov rsi, r9
    call .Lcopy
.Lfirst_arg:
    lea rdi, [rip+.Lerror1]
    mov rsi, r8
    call .Lcopy
.Lread_default:
    mov rdi, r12
    call elan_load_default
    cmp rax, -1
    je .Lsettings_error
    mov [rip+.Lraw_default], rax
    mov rdi, r12
    lea rsi, [rip+.Lactive]
    xor edx, edx
    cmp dword ptr [rip+.Lkind], 0
    cmove rsi, rdx
    call elan_command_state
    mov rdi, [rip+.Lraw_default]
    test rdi, rdi
    jz .Lheaders
    xor esi, esi
    mov rdx, r12
    call elan_select_cached_for_command
    test rax, rax
    jz elan_command_selection_error
    mov [rip+.Lresolved_default], rax
.Lheaders:
    mov rbx, [rip+.Linstalled]
    test rbx, rbx
    jz .Lactive_section
    cmp qword ptr [rbx], 0
    je .Lactive_section           /* installed section only if count > 1 */
    mov byte ptr [rip+.Lmultiple], 1
    mov rdi, [rip+.Lenvp]
    call elan_show_terminal
    lea rsi, [rip+.Linstalled_header]
    call .Lheader
.Lrow:
    mov r13, [rbx+16]              /* public list node name */
    mov rdi, r13
    call elan_strlen
    mov rsi, rax
    lea rdx, [rip+.Lparsed]
    call elan_parse_resolved
    cmp eax, 2
    je .Lremote
    cmp eax, 3
    je .Lpath_row
    mov ecx, eax
    mov r8, r13
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    mov rsi, r12
    call elan_toolchain_root
    jc .Lfull
    lea rdi, [rip+.Lpath]
    lea rsi, [rip+.Ltarget]
    mov edx, CAP
    mov eax, 89
    syscall
    test rax, rax
    js .Llink_error
    cmp rax, CAP
    jae .Lfull
    mov byte ptr [rsi+rax], 0
    mov rdi, rsi
    call elan_display_path
    mov r14, rax
    jmp .Llinked
.Lpath_row:
    mov r14, r13
.Llinked:
    mov edi, 1
    mov rsi, r13
    call elan_manage_write
    lea rsi, [rip+.Llinked_text]
    call elan_manage_write
    mov rsi, r14
    call elan_manage_write
    lea rsi, [rip+.Lend_reason]
    call elan_manage_write
    jmp .Lnext
.Lremote:
    mov rsi, r13
    call .Llabel
.Lnext:
    mov rbx, [rbx]
    test rbx, rbx
    jnz .Lrow
    mov edi, 1
    lea rsi, [rip+.Lnewline]
    call elan_manage_write
    lea rsi, [rip+.Lactive_header]
    call .Lheader
.Lactive_section:
    cmp dword ptr [rip+.Lkind], 0
    je .Lactive_error
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    mov rsi, r12
    lea r8, [rip+.Lactive]
    mov ecx, [rip+.Lkind]
    call elan_toolchain_root
    jc .Lfull
    cmp byte ptr [rip+elan_selection_reason], 0
    je .Lactive_default
    lea rdi, [rip+.Lpath]
    call elan_toolchain_exists
    test eax, eax
    jz .Loffline                  /* upstream would attempt an installation */
    mov edi, 1
    lea rsi, [rip+.Lactive]
    call elan_manage_write
    movzx eax, byte ptr [rip+elan_selection_reason]
    lea rcx, [rip+.Lreasons]
    mov rsi, [rcx+rax*8]
    call elan_manage_write
    cmp byte ptr [rip+elan_selection_reason], 1
    je .Lversion
    lea rdi, [rip+elan_selection_directory]
    call elan_display_path
    mov edi, 1
    mov rsi, rax
    call elan_manage_write
    movzx eax, byte ptr [rip+elan_selection_reason]
    cmp eax, 3
    jb .Lend_source
    cmp eax, 4
    ja .Lend_source
    /* PathBuf::join at root already has a slash. */
    lea rsi, [rip+.Lproject_file]
    lea rcx, [rip+.Lleanpkg_file]
    cmp eax, 4
    cmove rsi, rcx
    cmp word ptr [rip+elan_selection_directory], '/'
    jne .Lsource_file
    inc rsi
.Lsource_file:
    call elan_manage_write
.Lend_source:
    lea rsi, [rip+.Lquote_end]
    call elan_manage_write
    jmp .Lversion
.Lactive_default:
    lea rsi, [rip+.Lactive]
    call .Llabel
.Lversion:
    lea rdi, [rip+.Lpath]
    mov rsi, [rip+.Lenvp]
    call elan_show_version
    jmp .Lfinish

/* Upstream stores an active-lookup error in the report (status 0), whereas
 * a settings/default-resolution error terminates before printing sections. */
.Lactive_error:
    mov edi, 1
    mov eax, [rip+.Lerror]
    cmp eax, 3
    je .Lnone
    cmp eax, 1
    je .Lbad_name
    cmp eax, 2
    je .Lbad_path
    cmp eax, 7
    je .Lempty_project
    cmp eax, 8
    je .Lread_project
    cmp eax, 6
    je .Lchannel
    lea rsi, [rip+.Lconfig_problem]
    jmp .Lsay
.Lnone:
    lea rsi, [rip+.Lno_active]
    jmp .Lsay
.Lbad_name:
    lea rsi, [rip+.Lname_prefix]
    call elan_manage_write
    lea rsi, [rip+.Lerror1]
    call elan_manage_write
    lea rsi, [rip+.Lquote_end]
    jmp .Lsay
.Lbad_path:
    lea rsi, [rip+.Lpath_prefix]
    call elan_manage_write
    lea rsi, [rip+.Lerror1]
    call elan_manage_write
    lea rsi, [rip+.Lexpected]
    call elan_manage_write
    lea rsi, [rip+.Lerror2]
    call elan_manage_write
    lea rsi, [rip+.Lexist]
    jmp .Lsay
.Lread_project:
    lea rsi, [rip+.Lread_project_text]
    call elan_manage_write
    call .Lproject_path
    lea rsi, [rip+.Lbad_utf8]
    jmp .Lsay
.Lempty_project:
    lea rsi, [rip+.Lempty_project_text]
    call elan_manage_write
    call .Lproject_path
    lea rsi, [rip+.Lquote_end]
    jmp .Lsay
.Loffline:
    mov edi, 1
    lea rsi, [rip+.Lnot_installed]
    call elan_manage_write
    lea rsi, [rip+.Lactive]
    call elan_manage_write
    lea rsi, [rip+.Lremote_needed]
    jmp .Lsay
.Lchannel:
    lea rsi, [rip+.Lchannel_text]
.Lsay:
    call elan_manage_write
.Lfinish:
    cmp byte ptr [rip+.Lmultiple], 0
    je .Lsuccess
    mov edi, 1
    lea rsi, [rip+.Lnewline]
    call elan_manage_write
.Lsuccess:
    xor edi, edi
    mov eax, 60
    syscall
.Lproject_path:
    lea rdi, [rip+elan_selection_directory]
    call elan_display_path
    mov rsi, rax
    mov edi, 1
    call elan_manage_write
    lea rsi, [rip+.Lproject_file]
    cmp word ptr [rip+elan_selection_directory], '/'
    jne .Lproject_write
    inc rsi
.Lproject_write:
    jmp elan_manage_write

/* Print a bare descriptor, an exact default or a resolved shorthand label. */
.Llabel:
    push rbx
    mov rbx, rsi
    mov edi, 1
    call elan_manage_write
    mov rdi, rbx
    mov rsi, [rip+.Lresolved_default]
    test rsi, rsi
    jz .Llabel_newline
    call .Lequal
    jne .Llabel_newline
    mov rdi, rbx
    mov rsi, [rip+.Lraw_default]
    call .Lequal
    je .Ldefault_label
    mov edi, 1
    lea rsi, [rip+.Lresolved_text]
    call elan_manage_write
    mov rsi, [rip+.Lraw_default]
    call elan_manage_write
    lea rsi, [rip+.Lquote_end]
    jmp .Llabel_end
.Ldefault_label:
    lea rsi, [rip+.Ldefault_text]
    jmp .Llabel_end
.Llabel_newline:
    lea rsi, [rip+.Lnewline]
.Llabel_end:
    mov edi, 1
    call elan_manage_write
    pop rbx
    ret
.Lequal:
    lodsb
    cmp al, [rdi]
    jne .Lequal_done
    inc rdi
    test al, al
    jnz .Lequal
.Lequal_done:
    ret
.Lcopy:
    lea rdx, [rdi+CAP]
    call elan_append_z
    jc .Lfull
    ret
.Lheader:
    push rsi
    mov edi, 1
    mov rsi, [rip+elan_show_bold]
    test rsi, rsi
    jz .Lheader_plain
    call elan_manage_write
.Lheader_plain:
    pop rsi
    call elan_manage_write
    mov rsi, [rip+elan_show_reset]
    test rsi, rsi
    jz .Lheader_done
    jmp elan_manage_write
.Lheader_done:
    ret
.Llink_error:
    mov edx, eax
    lea rdi, [rip+.Lreadlink_error]
    lea rsi, [rip+.Lpath]
    jmp elan_manage_io_error
.globl elan_manage_settings_error
/* Report the settings parser's retained diagnostic with the given Elan home. */
elan_manage_settings_error:
    mov r12, rdi
.Lsettings_error:
    mov rsi, [rip+elan_settings_invalid_desc]
    test rsi, rsi
    jz .Lsettings_detail
    lea rdi, [rip+.Linvalid]
    lea rdx, [rip+.Lquote]
    jmp elan_manage_error
.Lsettings_detail:
    cmp byte ptr [rip+elan_settings_utf8_error], 0
    jne .Lutf8_settings
    movzx eax, byte ptr [rip+elan_settings_version_error]
    lea rsi, [rip+.Lmissing_version]
    cmp eax, 1
    je .Lfail
    cmp eax, 2
    jne .Lsettings_general
    lea rdi, [rip+.Lunknown_version]
    mov rsi, [rip+elan_settings_version]
    lea rdx, [rip+.Lquote]
    jmp elan_manage_error
.Lutf8_settings:
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    mov rsi, r12
    call elan_append_z
    jc .Lfull
    lea rsi, [rip+.Lsettings_file]
    call elan_join_component
    jc .Lfull
    lea rdi, [rip+.Lsettings_prefix]
    lea rsi, [rip+.Lpath]
    lea rdx, [rip+.Lutf8_cause]
    jmp elan_manage_error
.Lsettings_general:
    lea rsi, [rip+.Lbad_settings]
    jmp .Lfail
.Lfull:
    lea rsi, [rip+.Ltoo_long]
    jmp .Lfail
.Lcwd_error:
    lea rsi, [rip+.Lcwd_failed]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail

.section .rodata
.Ltoolchains: .asciz "toolchains"
.Linstalled_header: .asciz "installed toolchains\n--------------------\n\n"
.Lactive_header: .asciz "active toolchain\n----------------\n\n"
.Llinked_text: .asciz " (linked to local path "
.Lend_reason: .asciz ")\n"
.Lquote_end: .asciz "')\n"
.Lquote: .asciz "'\n"
.Lnewline: .asciz "\n"
.Ldefault_text: .asciz " (default)\n"
.Lresolved_text: .asciz " (resolved from default '"
.Lenv_text: .asciz " (environment override by ELAN_TOOLCHAIN)\n"
.Ldb_text: .asciz " (directory override for '"
.Lfile_text: .asciz " (overridden by '"
.Linside_text: .asciz " (override because inside toolchain directory '"
.balign 8
.Lreasons: .quad 0,.Lenv_text,.Ldb_text,.Lfile_text,.Lfile_text,.Linside_text
.Lproject_file: .asciz "/lean-toolchain"
.Lleanpkg_file: .asciz "/leanpkg.toml"
.Lno_active: .asciz "no active toolchain\n"
.Lname_prefix: .asciz "(error: invalid toolchain name: '"
.Lpath_prefix: .asciz "(error: no Lean toolchain found at '"
.Lexpected: .asciz "': expected '"
.Lexist: .asciz "' to exist)\n"
.Lconfig_problem: .asciz "(error: invalid, unreadable or unsupported toolchain configuration)\n"
.Lempty_project_text: .asciz "(error: empty toolchain file '"
.Lread_project_text: .asciz "(error: could not read toolchain file file: '"
.Lbad_utf8: .asciz "', stream did not contain valid UTF-8)\n"
.Lnot_installed: .asciz "(error: toolchain '"
.Lremote_needed: .asciz "' is not installed; remote installation is unavailable in this build)\n"
.Lchannel_text: .asciz "(error: floating channel requires release metadata unavailable in this build)\n"
.Lreadlink_error: .asciz "error: could not read symlink at '"
.Linvalid: .asciz "error: invalid toolchain name: '"
.Lsettings_file: .asciz "settings.toml"
.Lsettings_prefix: .asciz "error: could not read settings file: '"
.Lutf8_cause: .asciz "'\ninfo: caused by: stream did not contain valid UTF-8\n"
.Lmissing_version: .asciz "error: missing key: 'version'\n"
.Lunknown_version: .asciz "error: unknown metadata version: '"
.Lbad_settings: .asciz "error: error parsing settings\n"
.Ltoo_long: .asciz "error: toolchain or report path exceeds 4095 bytes\n"
.Lcwd_failed: .asciz "error: could not determine current directory\n"
.section .bss
.balign 8
.Linstalled: .skip 8
.Lenvp: .skip 8
.Lraw_default: .skip 8
.Lresolved_default: .skip 8
.Lkind: .skip 4
.Lerror: .skip 4
.Lmultiple: .skip 1
.Lparsed: .skip 40
.Lactive: .skip CAP
.Lerror1: .skip CAP
.Lerror2: .skip CAP
.Lpath: .skip CAP
.Ltarget: .skip CAP
.section .note.GNU-stack,"",@progbits
