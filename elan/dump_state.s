/* SPDX-License-Identifier: MIT OR Apache-2.0 */
/* Elan 4.2.4 src/elan-cli/json_dump.rs, StateDump::new(cfg, true). */
.intel_syntax noprefix
.equ CAP, 4096
/* A snapshot owns the descriptor spelling. A second selection is allowed
 * to reuse the selector's path buffers before either descriptor is printed. */
.equ KIND, 0
.equ CHANNEL, 8
.equ CACHED, 16
.equ CUSTOM_BETA, 24
.equ NAME, 32
.equ SNAPSHOT, NAME+CAP

.macro say literal
    lea rsi, [rip+\literal]
    call .Lout
.endm

.text
.globl elan_dump_state
/* One-shot manager entry point, rdi=absolute home and rsi=ELAN_TOOLCHAIN. */
elan_dump_state:
    mov r12, rdi
    mov rdx, r12
    xor edi, edi
    call elan_select_unresolved
    test rax, rax
    jz .Lno_selection
    lea rdi, [rip+.Loverride]
    cmp byte ptr [rip+elan_selection_from_default], 0
    je .Lsave
    lea rdi, [rip+.Ldefault]
.Lsave:
    call .Lcapture
    cmp byte ptr [rip+elan_selection_reason], 2
    jb .Lsettings
    lea rdi, [rip+elan_selection_directory]
    call .Lcheck_path
    jmp .Lsettings
.Lno_selection:
    cmp ecx, 3                        /* neither active override nor default */
    je .Lsettings
    cmp ecx, 9
    je .Lsettings_error
    /* Reading a project may have initialized a missing settings file before
     * discovering that its descriptor is invalid. Preserve the diagnostic. */
    push rsi
    push rdx
    push rcx
    push r8
    push r9
    sub rsp, 8
    mov rdi, r12
    xor esi, esi
    call elan_command_state
    add rsp, 8
    pop r9
    pop r8
    pop rcx
    pop rdx
    pop rsi
    jmp elan_command_selection_error
.Lsettings:
    mov rdi, r12
    call elan_load_default
    cmp rax, -1
    je .Lsettings_error
    mov r13, rax
    mov rdi, r12
    lea rsi, [rip+.Loverride+NAME]
    call elan_command_state
    test r13, r13
    jz .Linventory
    cmp dword ptr [rip+.Ldefault+KIND], 0
    jne .Linventory
    mov rdi, r13
    xor esi, esi
    mov rdx, r12
    call elan_select_unresolved
    test rax, rax
    jz elan_command_selection_error
    lea rdi, [rip+.Ldefault]
    call .Lcapture
.Linventory:
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    mov rsi, r12
    call elan_append_z
    jc .Llong
    lea rsi, [rip+.Ltoolchains]
    call elan_join_component
    jc .Llong
    lea rdi, [rip+.Lpath]
    call elan_installed_snapshot
    mov rbx, rax
    test rbx, rbx
    jz .Lresolutions
    mov rdi, r12
    call .Lcheck_path
.Lresolutions:
    lea rdi, [rip+.Ldefault]
    call .Lresolve
    lea rdi, [rip+.Loverride]
    call .Lresolve

    /* The source path must survive calls that use .Lpath for inventory rows. */
    movzx eax, byte ptr [rip+elan_selection_reason]
    cmp eax, 2
    jb .Lemit
    lea rdi, [rip+.Lsource]
    lea rdx, [rip+.Lsource+CAP]
    lea rsi, [rip+elan_selection_directory]
    call elan_append_z
    jc .Llong
    movzx eax, byte ptr [rip+elan_selection_reason]
    lea rsi, [rip+.Lproject]
    cmp eax, 3
    je .Lfile
    cmp eax, 4
    jne .Lemit
    lea rsi, [rip+.Llegacy]
.Lfile:
    call elan_join_component
    jc .Llong
.Lemit:
    say .Lheader
    test rbx, rbx
    jz .Ldefault_section
.Lrow:
    mov r8, [rbx+16]                 /* installation list node name */
    mov ecx, 1
    cmp byte ptr [r8], '/'
    jne .Lrow_path
    mov ecx, 3
.Lrow_path:
    mov rsi, r12
    lea rdi, [rip+.Lpath]
    lea rdx, [rip+.Lpath+CAP]
    call elan_toolchain_root
    jc .Llong
    say .Lrow_start
    mov rsi, [rbx+16]
    call elan_json_string
    say .Lrow_middle
    lea rsi, [rip+.Lpath]
    call elan_json_string
    say .Lrow_end
    mov rbx, [rbx]
    test rbx, rbx
    jz .Lend_list
    say .Lcomma
    jmp .Lrow
.Lend_list:
    say .Llist_indent
.Ldefault_section:
    say .Ldefault_key
    lea rbx, [rip+.Ldefault]
    cmp dword ptr [rbx+KIND], 0
    je .Lno_default
    call .Lunresolved
    say .Lresolved_key
    xor r13d, r13d
    call .Lresolution
    say .Lobject_end
    jmp .Loverride_section
.Lno_default:
    say .Lnull
.Loverride_section:
    say .Loverride_key
    cmp dword ptr [rip+.Loverride+KIND], 0
    je .Lno_override
    lea rbx, [rip+.Loverride]
    call .Lunresolved
    say .Lreason_key
    movzx eax, byte ptr [rip+elan_selection_reason]
    cmp eax, 1
    je .Lenvironment
    lea rsi, [rip+.Lreasons]
    mov rsi, [rsi+rax*8]
    call .Lout
    lea rsi, [rip+.Lsource]
    call elan_json_string
    say .Lreason_end
    jmp .Lreason_done
.Lenvironment:
    say .Lenvironment_reason
.Lreason_done:
    say .Lobject_end
    jmp .Lactive_section
.Lno_override:
    say .Lnull
.Lactive_section:
    say .Lactive_key
    cmp dword ptr [rbx+KIND], 0
    je .Lno_active
    mov r13d, 2                        /* active is one level less indented */
    call .Lresolution
    jmp .Ldone
.Lno_active:
    say .Lnull
.Ldone:
    say .Lfooter
    xor edi, edi
    mov eax, 60
    syscall

/* rdi=destination, rax=selected name, edx=kind */
.Lcapture:
    mov [rdi+KIND], edx
    mov rcx, [rip+elan_selection_channel]
    mov [rdi+CHANNEL], rcx
    mov rsi, rax
    lea rdx, [rdi+SNAPSHOT]
    add rdi, NAME
    sub rsp, 8
    call elan_append_z
    jc .Llong
    add rsp, 8
    ret

/* Linux pathnames may contain non-UTF-8 bytes. Check any directory that
 * becomes part of a JSON string or a known-projects entry before writing. */
.Lcheck_path:
    sub rsp, 8
    call elan_strlen
    mov rsi, rax
    call elan_manage_utf8
    test eax, eax
    jz .Linvalid_path
    add rsp, 8
    ret

/* Compute the offline cache result before producing any JSON. For fixed
 * names it is the descriptor itself, regardless of whether it is installed. */
.Lresolve:
    cmp dword ptr [rdi+KIND], 0
    je .Lreturn
    lea rax, [rdi+NAME]
    mov [rdi+CACHED], rax
    cmp qword ptr [rdi+CHANNEL], 0
    je .Lreturn
    push rdi
    mov rdi, rax
    mov rsi, r12
    call elan_cached_channel
    pop rdi
    cmp rax, -95
    je .Lindirect
    test rax, rax
    js .Llong
    mov [rdi+CACHED], rax
    mov [rdi+CUSTOM_BETA], edx
.Lreturn:
    ret

/* Write the serde representation of the unresolved descriptor in rbx. */
.Lunresolved:
    sub rsp, 8
    say .Lunresolved_key
    cmp dword ptr [rbx+KIND], 2
    je .Lremote
    lea rsi, [rip+.Llocal_key]
    cmp dword ptr [rbx+KIND], 1
    je .Lsimple
    lea rsi, [rip+.Lpath_key]
.Lsimple:
    call .Lout
    lea rsi, [rbx+NAME]
    call elan_json_string
    jmp .Lend_desc
.Lremote:
    say .Lremote_key
    /* A validated remote descriptor always has one colon. Split our own
     * snapshot temporarily to quote both JSON strings independently. */
    lea r14, [rbx+NAME]
.Lfind_colon:
    cmp byte ptr [r14], ':'
    je .Lsplit
    inc r14
    jmp .Lfind_colon
.Lsplit:
    mov byte ptr [r14], 0
    lea rsi, [rbx+NAME]
    call elan_json_string
    mov byte ptr [r14], ':'
    say .Lrelease_key
    lea rsi, [r14+1]
    call elan_json_string
    say .Lchannel_key
    mov rsi, [rbx+CHANNEL]
    call .Lnullable
.Lend_desc:
    say .Ldesc_end
    add rsp, 8
    ret

/* Resolution appears twice at different nesting depths. Skip two leading
 * spaces on each indented line for the outer resolved_active record. */
.macro indented line
    lea rsi, [rip+\line]
    add rsi, r13
    call .Lout
.endm
.Lresolution:
    sub rsp, 8
    say .Lopen
    indented .Llive_key
    cmp qword ptr [rbx+CHANNEL], 0
    jne .Lerror_value
    indented .Lok_key
    lea rsi, [rbx+NAME]
    call elan_json_string
    jmp .Lcached
.Lerror_value:
    indented .Lerr_key
    cmp dword ptr [rbx+CUSTOM_BETA], 0
    jne .Lunsupported
    say .Lno_net
    jmp .Lcached
.Lunsupported:
    /* Origin characters are the restricted ASCII owner/repository grammar. */
    say .Lbeta_prefix
    lea rsi, [rbx+NAME]
    mov r14, rsi
.Lbeta_colon:
    cmp byte ptr [r14], ':'
    je .Lbeta_end
    inc r14
    jmp .Lbeta_colon
.Lbeta_end:
    mov byte ptr [r14], 0
    call .Lout
    mov byte ptr [r14], ':'
    say .Lbeta_suffix
.Lcached:
    say .Lnewline
    indented .Llive_end
    indented .Lcached_key
    mov rsi, [rbx+CACHED]
    call .Lnullable
    say .Lnewline
    indented .Lresolution_end
    add rsp, 8
    ret

.Lnullable:
    test rsi, rsi
    jnz elan_json_string
    lea rsi, [rip+.Lnull]
.Lout:
    mov edi, 1
    jmp elan_manage_write

.Lsettings_error:
    mov rdi, r12
    jmp elan_manage_settings_error
.Llong:
    lea rsi, [rip+.Lpath_error]
    jmp .Lfail
.Lindirect:
    lea rsi, [rip+.Lremote_error]
    jmp .Lfail
.Linvalid_path:
    lea rsi, [rip+.Lutf8_error]
.Lfail:
    mov edi, 2
    call elan_manage_write
    jmp elan_manage_fail

.section .rodata
.Ltoolchains: .asciz "toolchains"
.Lproject: .asciz "lean-toolchain"
.Llegacy: .asciz "leanpkg.toml"
.Lpath_error: .asciz "error: toolchain path exceeds 4095 bytes\n"
.Lremote_error: .asciz "error: resolving a remote lean-toolchain file requires a network request\n"
.Lutf8_error: .asciz "error: path contains invalid UTF-8 characters\n"
.Lheader:
    .ascii "{\n  \"elan_version\": {\n    \"current\": \"4.2.4\",\n    \"newest\": {\n"
    .ascii "      \"Err\": \"Cannot fetch latest release tag under `--no-net`\"\n    }\n  },\n"
    .asciz "  \"toolchains\": {\n    \"installed\": ["
.Lrow_start: .asciz "\n      {\n        \"resolved_name\": "
.Lrow_middle: .asciz ",\n        \"path\": "
.Lrow_end: .asciz "\n      }"
.Lcomma: .asciz ","
.Llist_indent: .asciz "\n    "
.Ldefault_key: .asciz "],\n    \"default\": "
.Loverride_key: .asciz ",\n    \"active_override\": "
.Lactive_key: .asciz ",\n    \"resolved_active\": "
.Lunresolved_key: .asciz "{\n      \"unresolved\": {\n"
.Llocal_key: .asciz "        \"Local\": {\n          \"name\": "
.Lpath_key: .asciz "        \"Path\": {\n          \"path\": "
.Lremote_key: .asciz "        \"Remote\": {\n          \"origin\": "
.Lrelease_key: .asciz ",\n          \"release\": "
.Lchannel_key: .asciz ",\n          \"from_channel\": "
.Ldesc_end: .asciz "\n        }\n      }"
.Lresolved_key: .asciz ",\n      \"resolved\": "
.Lreason_key: .asciz ",\n      \"reason\": "
.Lenvironment_reason: .asciz "\"Environment\""
.Lreasons: .quad 0, 0, .Ldatabase, .Ltoolchain_file, .Llegacy_file, .Linside
.Ldatabase: .asciz "{\n        \"OverrideDB\": "
.Ltoolchain_file: .asciz "{\n        \"ToolchainFile\": "
.Llegacy_file: .asciz "{\n        \"LeanpkgFile\": "
.Linside: .asciz "{\n        \"InToolchainDirectory\": "
.Lreason_end: .asciz "\n      }"
.Lobject_end: .asciz "\n    }"
.Lnull: .asciz "null"
.Lopen: .asciz "{\n"
.Llive_key: .asciz "        \"live\": {\n"
.Lok_key: .asciz "          \"Ok\": "
.Lerr_key: .asciz "          \"Err\": "
.Lno_net: .asciz "\"Cannot fetch latest release tag under `--no-net`\""
.Lbeta_prefix: .asciz "\"channel 'beta' is not supported for custom origin '"
.Lbeta_suffix: .asciz "'\""
.Lnewline: .asciz "\n"
.Llive_end: .asciz "        },\n"
.Lcached_key: .asciz "        \"cached\": "
.Lresolution_end: .asciz "      }"
.Lfooter: .asciz "\n  }\n}"
.section .bss
.balign 8
.Ldefault: .skip SNAPSHOT
.Loverride: .skip SNAPSHOT
.Lpath: .skip CAP
.Lsource: .skip CAP
.section .note.GNU-stack,"",@progbits
