# SPDX-License-Identifier: Apache-2.0
# A Linux x86-64 CLI over the read-only olean parser. No runtime libraries.
.intel_syntax noprefix
.include "olean_layout.inc"

.equ SYS_write,   1
.equ SYS_close,   3
.equ SYS_fstat,   5
.equ SYS_mmap,    9
.equ SYS_munmap, 11
.equ SYS_writev, 20
.equ SYS_exit,   60
.equ SYS_openat, 257

.equ AT_FDCWD, -100
.equ O_NONBLOCK, 0x800
.equ O_CLOEXEC, 0x80000
.equ PROT_READ, 1
.equ PROT_WRITE, 2
.equ MAP_PRIVATE, 2
.equ MAP_ANONYMOUS, 0x20
.equ EINTR, 4
.equ S_IFMT, 0xf000
.equ S_IFREG, 0x8000

.equ OUTPUT_CAPACITY, 16384
.equ STREAM_QUERIES, -1          # Unknown batch size, eligible for indexed lookup.
.equ decimal_end, VIEW_BYTES + RESULT_BYTES + 32
.equ stat_mode, 24
.equ stat_size, 48
.equ single_index, 144           # Reuse the stack frame after fstat.
.equ stack_size, 160
.equ error_path, stack_size
.equ error_path_capacity, 4096
.equ recursive_stack_size, stack_size + error_path_capacity

.text
.globl _start
.type _start, @function
_start:
    xor r12d, r12d          # Accumulated exit status.
    xor r15d, r15d          # Owned mapping for file data or recursive results.
    mov r13, [rsp]          # Names left after removing program and path.
    sub r13, 2
    jb .Lusage_error
    cmp r13, 16
    setae byte ptr [rip + .Lbuffered_output]
.ifdef OLEAN_V5_METADATA
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lv5_info]
    mov ecx, 10
    repe cmpsb
    je .Lv5_arguments
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lv5_imports]
    mov ecx, 13
    repe cmpsb
    jne .Lregular_args
    cmp r13, 1
    jne .Lusage_error
    mov byte ptr [rip+.Lterm_mode], 7
    mov byte ptr [rip+.Lbuffered_output], 1
.Lv5_arguments:
    sub r13, 1
    jb .Lusage_error
    mov byte ptr [rip+.Lv5_enabled], 1
    jmp .Lterm_file_arguments
.Lregular_args:
.endif
    mov rsi, [rsp + 16]
    lea rdi, [rip + .Lstdin_option]
    mov ecx, OFFSET FLAT:.Lstdin_option_length
    repe cmpsb
    je .Lstdin_arguments
    mov rsi, [rsp + 16]
    lea rdi, [rip + .Lrecursive_option]
    mov ecx, OFFSET FLAT:.Lrecursive_option_length
    repe cmpsb
    je .Lrecursive
    mov rsi, [rsp + 16]
    lea rdi, [rip + .Lterm_option]
    mov ecx, OFFSET FLAT:.Lterm_option_length
    repe cmpsb
    je .Lterm_arguments
    mov rsi, [rsp + 16]
    lea rdi, [rip + .Lterms_option]
    mov ecx, OFFSET FLAT:.Lterms_option_length
    repe cmpsb
    je .Lterms_arguments
    mov rsi, [rsp + 16]
    lea rdi, [rip+.Lreplay_option]
    mov ecx, 9                        # "--replay" and terminator
    repe cmpsb
    je .Lreplay_arguments
    mov rsi, [rsp+16]
    lea rdi, [rip+.Limports_option]
    mov ecx, OFFSET FLAT:.Limports_length
    repe cmpsb
    je .Limports_arguments
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lreplay_all_option]
    mov ecx, OFFSET FLAT:.Lreplay_all_length
    repe cmpsb
    je .Lreplay_all_arguments
    mov rsi, [rsp+16]
    lea rdi, [rip+.Ldecide_option]
    mov ecx, OFFSET FLAT:.Ldecide_option_length
    repe cmpsb
    je .Ldecide_arguments
    mov rsi, [rsp+16]
    lea rdi, [rip+.Lcertify_option]
    mov ecx, OFFSET FLAT:.Lcertify_option_length
    repe cmpsb
    je .Lcertify_arguments
    mov rsi, [rsp + 16]     # Path.
    lea rbx, [rsp + 24]     # Next name argument.
    jmp .Lfile_arguments
.Lstdin_arguments:
    cmp r13, 2
    jne .Lstdin_usage_error
    mov rsi, [rsp + 24]
    lea rdi, [rip + .Llookup_option]
    mov ecx, OFFSET FLAT:.Llookup_option_length
    repe cmpsb
    jne .Lstdin_usage_error
    mov r13, STREAM_QUERIES
    mov byte ptr [rip + .Lbuffered_output], 1
    lea rbx, [rip + .Lstdin_name]
    mov rsi, [rsp + 32]
    jmp .Lfile_arguments
.Lterm_arguments:
    cmp r13, 2
    jne .Lterm_usage_error
    mov byte ptr [rip + .Lterm_mode], 1
    mov r13d, 1             # A single theorem query with expression output.
    jmp .Lterm_file_arguments
.Limports_arguments:
    cmp r13, 1
    jne .Lusage_error
    mov byte ptr [rip+.Lterm_mode], 7
    jmp .Lbuffered_file
.Lreplay_all_arguments:
    cmp r13, 1
    jne .Lreplay_usage_error
    mov byte ptr [rip+.Lterm_mode], 6
.Lbuffered_file:
    mov byte ptr [rip+.Lbuffered_output], 1
    jmp .Lterm_file_arguments
.Lcertify_arguments:
    cmp r13, 2
    jne .Lcertify_usage_error
    mov byte ptr [rip+.Lterm_mode], 5
    mov r13d, 1
    jmp .Lterm_file_arguments
.Ldecide_arguments:
    sub r13, 1
    jbe .Lreplay_usage_error
    mov byte ptr [rip+.Lterm_mode], 4
    jmp .Lterm_file_arguments
.Lreplay_arguments:
    sub r13, 1
    jbe .Lreplay_usage_error
    mov byte ptr [rip+.Lterm_mode], 3
    jmp .Lterm_file_arguments
.Lterms_arguments:
    sub r13, 1
    jbe .Lterms_usage_error
    mov byte ptr [rip + .Lterm_mode], 2
.Lterm_file_arguments:
    mov rsi, [rsp + 24]
    lea rbx, [rsp + 32]
.Lfile_arguments:
    and rsp, -16
    sub rsp, stack_size

    mov edi, AT_FDCWD
    mov edx, O_NONBLOCK | O_CLOEXEC
    xor r10d, r10d
.Lopen:
    mov eax, SYS_openat
    syscall
    cmp rax, -EINTR
    je .Lopen
    test rax, rax
    js .Lopen_error
    mov ebp, eax

    mov edi, ebp
    mov rsi, rsp
.Lstat:
    mov eax, SYS_fstat
    syscall
    cmp rax, -EINTR
    je .Lstat
    test rax, rax
    js .Lclose_bad_file
    mov eax, [rsp + stat_mode]
    and eax, S_IFMT
    cmp eax, S_IFREG
    jne .Lclose_bad_file
    mov r14, [rsp + stat_size]
    cmp r14, 96
    jl .Lclose_bad_cache

    xor edi, edi
    mov rsi, r14
    mov edx, PROT_READ
    mov r10d, MAP_PRIVATE
    mov r8d, ebp
    xor r9d, r9d
    mov eax, SYS_mmap
    syscall
    mov r15, rax
    mov edi, ebp
    mov eax, SYS_close
    syscall
    xor ebp, ebp            # A zero result cursor selects the single-file lookup.
    cmp r15, -4095
    jae .Lmap_error

    mov rdi, r15
    mov rsi, r14
    mov rdx, rsp
.ifdef OLEAN_V5_METADATA
    cmp byte ptr [rip+.Lv5_enabled], 0
    je .Lparse_normal
    call mathlib_olean_parse_v5_metadata
    cmp eax, 1
    je .Lparse_succeeded
    lea rsi, [rip+.Lv5_error]
    mov edx, OFFSET FLAT:.Lv5_error_len
    jmp .Lreport_error
.Lparse_normal:
.endif
    call mathlib_olean_parse
    cmp eax, 1
    jne .Lcache_error
.Lparse_succeeded:
    mov qword ptr [rsp + single_index], 0
    cmp byte ptr [rip+.Lterm_mode], 7
    jne .Lmaybe_replay_all
    mov rdi, rsp
    lea rsi, [rip+.Lwrite_record]
    call mathlib_olean_list_imports
    jmp .Lmodule_status
.Lmaybe_replay_all:
    cmp byte ptr [rip+.Lterm_mode], 6
    jne .Lregular_mode
    mov rdi, rsp
    lea rsi, [rip+.Lwrite_record]
    call mathlib_replay_module
.Lmodule_status:
    cmp eax, -2
    je .Loutput_error
    test eax, eax
    js .Lcache_error
    mov r12d, eax
    jmp .Lfinish
.Lterm_found:
    cmp qword ptr [rsp + VIEW_BYTES + RESULT_KIND], 2
    jne .Lnot_theorem_error
    cmp byte ptr [rip+.Lterm_mode], 5
    je .Lcertify_term
    cmp byte ptr [rip+.Lterm_mode], 3
    jae .Lreplay_term
    cmp byte ptr [rip + .Lterm_mode], 2
    jne .Ldump_term
    lea rdi, [rip + .Ltheorem_prefix]
    mov esi, OFFSET FLAT:.Ltheorem_prefix_len
    mov rdx, [rbx]
    xor ecx, ecx
.Lterm_name_length:
    cmp byte ptr [rdx + rcx], 0
    je .Lterm_header_ready
    inc rcx
    jmp .Lterm_name_length
.Lterm_header_ready:
    call .Lwrite_record
    test eax, eax
    jnz .Loutput_error
    call .Lflush_buffer
    test eax, eax
    jnz .Loutput_error
.Ldump_term:
    mov rdi, rsp
    mov rsi, [rsp + VIEW_BYTES + RESULT_TYPE]
    mov rdx, [rsp + VIEW_BYTES + RESULT_PROOF]
    call mathlib_olean_dump_term
    test eax, eax
    jz .Ladvance_query
    cmp eax, -2
    je .Loutput_error
    cmp eax, -3
    je .Lworkspace_error
    lea rsi, [rip + .Lterm_data_message]
    mov edx, OFFSET FLAT:.Lterm_data_message_len
    jmp .Lreport_error
.Lreplay_term:
    mov rdi, rsp
    mov rsi, [rsp+VIEW_BYTES+RESULT_TYPE]
    mov rdx, [rsp+VIEW_BYTES+RESULT_PROOF]
    cmp byte ptr [rip+.Lterm_mode], 3
    jne .Ldecide
    mov rcx, [rsp+VIEW_BYTES+RESULT_RECORD]
    call mathlib_replay_classify_decl
    jmp .Lclassification
.Ldecide:
    call mathlib_decide_classify
.Lclassification:
    test eax, eax
    js .Lcache_error
    jnz .Lreplay_print
    mov r12d, 1
.Lreplay_print:
    mov rdi, rdx
    mov esi, ecx
    jmp .Lprint_name
.Lcertify_term:
    mov rdi, rsp
    mov rsi, [rsp+VIEW_BYTES+RESULT_TYPE]
    call mathlib_certify_prop
    test eax, eax
    js .Loutput_error
    jnz .Ladvance_query
.Lcertify_rejected:
    mov r12d, 1
    jmp .Ladvance_query
.Lquery_result_error:
    cmp eax, -1
    je .Lquery_error
    jmp .Lcache_error
.Lregular_mode:
    test r13, r13
    jz .Lsummary
    mov rdi, rsp
    mov rsi, r13
    call mathlib_olean_index_new
    mov [rsp + single_index], rax
    cmp r13, STREAM_QUERIES
    je .Lstdin_next

.Lquery:
    test rbp, rbp
    jnz .Lrecursive_query
    mov rdi, rsp
    mov rsi, [rbx]
    lea rdx, [rsp + VIEW_BYTES]
    mov rcx, [rsp + single_index]
    call mathlib_olean_lookup_index
    cmp eax, 1
    je .Lmatch
    test eax, eax
    jz .Lmissing
    cmp eax, -1
    je .Lquery_error
    jmp .Lcache_error

.Lmatch:
    cmp byte ptr [rip + .Lterm_mode], 0
    jne .Lterm_found
    mov rdx, [rsp + VIEW_BYTES + RESULT_KIND]
.Lrender_kind:
    cmp rdx, 7
    ja .Lcache_error
    lea rdi, [rip + .Lkinds]
.ifdef OLEAN_V5_METADATA
    cmp byte ptr [rip+.Lv5_enabled], 0
    je 1f
    lea rdi, [rip+.Lv5_kinds]
1:
.endif
    mov esi, [rdi + rdx*8 + 4]
    movsxd rdx, DWORD PTR [rdi + rdx*8]
    add rdi, rdx
    jmp .Lprint_name

.Lmissing:
    mov r12d, 1
    cmp byte ptr [rip+.Lterm_mode], 5
    je .Ladvance_query
    lea rdi, [rip + .Lmissing_prefix]
    mov esi, OFFSET FLAT:.Lmissing_prefix_len

.Lprint_name:
    mov rdx, [rbx]
    xor ecx, ecx
.Lname_length:
    cmp BYTE PTR [rdx + rcx], 0
    je .Lemit_name
    inc rcx
    jmp .Lname_length
.Lemit_name:
    call .Lwrite_record
    test eax, eax
    jnz .Loutput_error
.Ladvance_query:
    cmp r13, STREAM_QUERIES
    je .Lstdin_next
    add rbx, 8
    dec r13
    jnz .Lquery
    test rbp, rbp
    jnz .Lfinish
.Lsingle_done:
    mov rdi, [rsp + single_index]
    call mathlib_olean_index_free
    jmp .Lfinish

.Lstdin_next:
    call catalog_input_next
    test rax, rax
    jz .Lsingle_done
    js .Lstdin_error
    mov [rbx], rax          # Same query, name spelling, and formatter as argv.
    jmp .Lquery
.Lstdin_error:
    cmp rax, -3
    je .Lworkspace_error
    lea rsi, [rip + .Lstdin_read_message]
    mov edx, OFFSET FLAT:.Lstdin_read_message_len
    cmp rax, -1
    je .Lreport_error
    lea rsi, [rip + .Lstdin_nul_message]
    mov edx, OFFSET FLAT:.Lstdin_nul_message_len
    jmp .Lreport_error

.Lrecursive:
    sub r13, 1             # Exclude the option, leaving strictly one or more names.
    jbe .Lrecursive_usage_error
    mov rbp, [rsp + 24]    # Root path until the search returns.
    lea rbx, [rsp + 32]    # First query.
    lea rsi, [rbx + r13*8 + 8] # Environment follows argv's null pointer.
    lea r8, [rip + .Llean_path_prefix]
.Lenvironment:
    mov rdx, [rsi]
    test rdx, rdx
    jz .Lenvironment_done
    xor ecx, ecx
.Lenvironment_prefix:
    mov al, [rdx + rcx]
    cmp al, [r8 + rcx]
    jne .Lnext_environment
    inc rcx
    cmp ecx, OFFSET FLAT:.Llean_path_prefix_length
    jb .Lenvironment_prefix
    add rdx, rcx
    jmp .Lenvironment_done
.Lnext_environment:
    add rsi, 8
    jmp .Lenvironment

.Lenvironment_done:
    and rsp, -16
    sub rsp, recursive_stack_size
    mov [rsp], rdx          # LEAN_PATH, or null when absent.
    xor edi, edi
    mov rsi, r13           # One result byte for each argument.
    mov edx, PROT_READ | PROT_WRITE
    mov r10d, MAP_PRIVATE | MAP_ANONYMOUS
    mov r8d, -1
    xor r9d, r9d
    mov eax, SYS_mmap
    syscall
    cmp rax, -4095
    jae .Lworkspace_error
    mov r15, rax
    mov r14, r13

    mov rdi, rbp
    mov rsi, [rsp]
    mov rdx, r13
    mov rcx, rbx
    mov r8, r15
    lea r9, [rsp + error_path]
    mov BYTE PTR [r9], 0
    call mathlib_olean_search_graph
    test eax, eax
    jz .Lrecursive_ready
    cmp eax, -1
    je .Lquery_error
    cmp eax, -2
    je .Lcache_error
    cmp eax, -3
    je .Ldependency_error
    jmp .Lworkspace_error

.Lrecursive_ready:
    mov rbp, r15
.Lrecursive_query:
    movzx edx, BYTE PTR [rbp]
    inc rbp
    sub edx, 1
    jb .Lmissing
    jmp .Lrender_kind

.Lsummary:
.ifdef OLEAN_V5_METADATA
    cmp byte ptr [rip+.Lv5_enabled], 0
    je .Lsummary_counts
    lea rdi, [rip+.Lv5_label]
    mov esi, 7
    lea rdx, [r15+7]
    xor ecx, ecx
1:  cmp byte ptr [rdx+rcx], 0
    je 2f
    inc ecx
    jmp 1b
2:  call .Lwrite_record
    test eax, eax
    jnz .Loutput_error
    lea rdi, [rip+.Lv5_commit]
    mov esi, 7
    lea rdx, [r15+40]
    mov ecx, 40
    call .Lwrite_record
    test eax, eax
    jnz .Loutput_error
.Lsummary_counts:
.endif
    mov rax, [rsp + VIEW_COUNT]
    lea rsi, [rsp + decimal_end]
    call .Ldecimal
    lea rdi, [rip + .Ldeclarations_prefix]
    mov esi, OFFSET FLAT:.Ldeclarations_prefix_len
    call .Lwrite_record
    test eax, eax
    jnz .Loutput_error

    mov rax, [rsp + VIEW_IMPORTS]
    lea rsi, [rsp + decimal_end]
    call .Ldecimal
    lea rdi, [rip + .Limports_prefix]
    mov esi, OFFSET FLAT:.Limports_prefix_len
    call .Lwrite_record
    test eax, eax
    jnz .Loutput_error
    jmp .Lfinish

.Lclose_bad_file:
    mov edi, ebp
    mov eax, SYS_close
    syscall
    lea rsi, [rip + .Lbad_file_message]
    mov edx, OFFSET FLAT:.Lbad_file_message_len
    jmp .Lreport_error

.Lclose_bad_cache:
    mov edi, ebp
    mov eax, SYS_close
    syscall
    jmp .Lcache_error

.Lusage_error:
    lea rsi, [rip + .Lusage_message]
    mov edx, OFFSET FLAT:.Lusage_message_len
    jmp .Lreport_error
.Lstdin_usage_error:
    lea rsi, [rip + .Lstdin_usage_message]
    mov edx, OFFSET FLAT:.Lstdin_usage_message_len
    jmp .Lreport_error
.Lterm_usage_error:
    lea rsi, [rip + .Lterm_usage_message]
    mov edx, OFFSET FLAT:.Lterm_usage_message_len
    jmp .Lreport_error
.Lcertify_usage_error:
    lea rsi, [rip+.Lcertify_usage_message]
    mov edx, OFFSET FLAT:.Lcertify_usage_message_len
    jmp .Lreport_error
.Lreplay_usage_error:
    lea rsi, [rip+.Lreplay_usage_message]
    mov edx, OFFSET FLAT:.Lreplay_usage_message_len
    jmp .Lreport_error
.Lterms_usage_error:
    lea rsi, [rip + .Lterms_usage_message]
    mov edx, OFFSET FLAT:.Lterms_usage_message_len
    jmp .Lreport_error
.Lnot_theorem_error:
    lea rsi, [rip + .Lnot_theorem_message]
    mov edx, OFFSET FLAT:.Lnot_theorem_message_len
    jmp .Lreport_error
.Lrecursive_usage_error:
    lea rsi, [rip + .Lrecursive_usage_message]
    mov edx, OFFSET FLAT:.Lrecursive_usage_message_len
    jmp .Lreport_error
.Lopen_error:
    lea rsi, [rip + .Lopen_message]
    mov edx, OFFSET FLAT:.Lopen_message_len
    jmp .Lreport_error
.Lmap_error:
    xor r15d, r15d
    lea rsi, [rip + .Lmap_message]
    mov edx, OFFSET FLAT:.Lmap_message_len
    jmp .Lreport_error
.Lcache_error:
    lea rsi, [rip + .Lcache_message]
    mov edx, OFFSET FLAT:.Lcache_message_len
    jmp .Lreport_error
.Lquery_error:
    lea rsi, [rip + .Lquery_message]
    mov edx, OFFSET FLAT:.Lquery_message_len
    jmp .Lreport_error
.Ldependency_error:
    lea rdx, [rsp + error_path]
    xor ecx, ecx
.Ldependency_path_length:
    cmp BYTE PTR [rdx + rcx], 0
    je .Ldependency_path_ready
    inc ecx
    cmp ecx, error_path_capacity
    jb .Ldependency_path_length
    jmp .Ldependency_error_generic
.Ldependency_path_ready:
    test ecx, ecx
    jz .Ldependency_error_generic
    lea rdi, [rip + .Ldependency_prefix]
    mov esi, OFFSET FLAT:.Ldependency_prefix_len
    mov r8d, 2
    call .Lwrite_record_fd
    mov r12d, 2
    jmp .Lfinish
.Ldependency_error_generic:
    lea rsi, [rip + .Ldependency_message]
    mov edx, OFFSET FLAT:.Ldependency_message_len
    jmp .Lreport_error
.Lworkspace_error:
    lea rsi, [rip + .Lworkspace_message]
    mov edx, OFFSET FLAT:.Lworkspace_message_len
    jmp .Lreport_error
.Loutput_error:
    lea rsi, [rip + .Loutput_message]
    mov edx, OFFSET FLAT:.Loutput_message_len

.Lreport_error:
    call .Lflush_buffer
    test eax, eax
    jz .Lerror_ready
    lea rsi, [rip + .Loutput_message]
    mov edx, OFFSET FLAT:.Loutput_message_len
.Lerror_ready:
    mov r12d, 2
    mov edi, 2
.Lwrite_error:
    mov eax, SYS_write
    syscall
    cmp rax, -EINTR
    je .Lwrite_error
    test rax, rax
    jle .Lfinish
    add rsi, rax
    sub rdx, rax
    jnz .Lwrite_error

.Lfinish:
    call .Lflush_buffer
    test eax, eax
    jnz .Loutput_error
    test r15, r15
    jz .Lexit
    mov rdi, r15
    mov rsi, r14
    mov eax, SYS_munmap
    syscall
.Lexit:
    mov edi, r12d
    mov eax, SYS_exit
    syscall
    ud2
.size _start, . - _start

# Format rax (unsigned) backwards from rsi. Return start in rdx and size in rcx.
.type .Ldecimal, @function
.Ldecimal:
    mov r8, rsi
    mov r9d, 10
.Ldigit:
    xor edx, edx
    div r9
    add dl, '0'
    dec rsi
    mov [rsi], dl
    test rax, rax
    jnz .Ldigit
    mov rdx, rsi
    mov rcx, r8
    sub rcx, rsi
    ret
.size .Ldecimal, . - .Ldecimal

# Write prefix (rdi/rsi) and value (rdx/rcx) with a newline using one writev.
# Retry short writes and interrupts. Return 0 on success and 1 on failure.
.type .Lwrite_record, @function
.Lwrite_record:
    cmp byte ptr [rip + .Lbuffered_output], 0
    je .Ldirect_write
    lea r9, [rsi + rcx + 1]
    mov rax, [rip + .Lbuffer_used]
    lea r8, [rax + r9]
    cmp r8, OUTPUT_CAPACITY
    jbe .Lcopy_record
    sub rsp, 8
    call .Lflush_buffer
    add rsp, 8
    test eax, eax
    jnz .Lrecord_done
    cmp r9, OUTPUT_CAPACITY         # One very long name still fits the CLI.
    ja .Ldirect_write
    xor eax, eax
.Lcopy_record:
    lea r8, [rip + .Loutput_buffer]
    add r8, rax
    add rax, r9
    mov [rip + .Lbuffer_used], rax
    mov r10, rcx
    mov rcx, rsi
    mov rsi, rdi
    mov rdi, r8
    rep movsb
    mov rsi, rdx
    mov rcx, r10
    rep movsb
    mov byte ptr [rdi], 10
    xor eax, eax
.Lrecord_done:
    ret
.Ldirect_write:
    mov r8d, 1
.Lwrite_record_fd:
    sub rsp, 48
    mov [rsp], rdi
    mov [rsp + 8], rsi
    mov [rsp + 16], rdx
    mov [rsp + 24], rcx
    lea rax, [rip + .Lnewline]
    mov [rsp + 32], rax
    mov QWORD PTR [rsp + 40], 1
    mov rsi, rsp
    mov edx, 3
    mov edi, r8d

.Lwrite_record_retry:
    mov eax, SYS_writev
    syscall
    cmp rax, -EINTR
    je .Lwrite_record_retry
    test rax, rax
    jle .Lwrite_record_failed

.Lwrite_record_advance:
    cmp rax, [rsi + 8]
    jb .Lwrite_record_partial
    sub rax, [rsi + 8]
    add rsi, 16
    dec edx
    jnz .Lwrite_record_advance
    xor eax, eax
    jmp .Lwrite_record_return

.Lwrite_record_partial:
    add [rsi], rax
    sub [rsi + 8], rax
    jmp .Lwrite_record_retry

.Lwrite_record_failed:
    mov eax, 1
.Lwrite_record_return:
    add rsp, 48
    ret
.size .Lwrite_record, . - .Lwrite_record

# Preserve the pending record or diagnostic across an intervening flush.
.type .Lflush_buffer,@function
.Lflush_buffer:
    xor eax, eax
    cmp qword ptr [rip + .Lbuffer_used], 0
    je .Lflush_done
    push rdi
    push rsi
    push rdx
    push rcx
    lea rsi, [rip + .Loutput_buffer]
    mov rdx, [rip + .Lbuffer_used]
    mov qword ptr [rip + .Lbuffer_used], 0
    mov edi, 1
.Lflush_write:
    mov eax, SYS_write
    syscall
    cmp rax, -EINTR
    je .Lflush_write
    test rax, rax
    jle .Lflush_failed
    add rsi, rax
    sub rdx, rax
    jnz .Lflush_write
    xor eax, eax
    jmp .Lflush_restore
.Lflush_failed:
    mov eax, 1
.Lflush_restore:
    pop rcx
    pop rdx
    pop rsi
    pop rdi
.Lflush_done:
    ret
.size .Lflush_buffer, .-.Lflush_buffer

.section .bss
.balign 8
.Lstdin_name:      .skip 8
.Lbuffer_used:     .skip 8
.Lbuffered_output: .skip 1
.Lterm_mode:       .skip 1
.ifdef OLEAN_V5_METADATA
.Lv5_enabled: .skip 1
.endif
.balign 16
.Loutput_buffer:   .skip OUTPUT_CAPACITY

.section .rodata
.balign 4
.Lkinds:
    .long .Laxiom_prefix - .Lkinds, .Laxiom_prefix_len
    .long .Ldefinition_prefix - .Lkinds, .Ldefinition_prefix_len
    .long .Ltheorem_prefix - .Lkinds, .Ltheorem_prefix_len
    .long .Lopaque_prefix - .Lkinds, .Lopaque_prefix_len
    .long .Lquotient_prefix - .Lkinds, .Lquotient_prefix_len
    .long .Linductive_prefix - .Lkinds, .Linductive_prefix_len
    .long .Lconstructor_prefix - .Lkinds, .Lconstructor_prefix_len
    .long .Lrecursor_prefix - .Lkinds, .Lrecursor_prefix_len

.macro OLEAN_STRING label, value:vararg
\label:
    .ascii \value
    .equ \label\()_len, . - \label
.endm

OLEAN_STRING .Laxiom_prefix, "axiom\t"
OLEAN_STRING .Ldefinition_prefix, "definition\t"
OLEAN_STRING .Ltheorem_prefix, "theorem\t"
OLEAN_STRING .Lopaque_prefix, "opaque\t"
OLEAN_STRING .Lquotient_prefix, "quotient\t"
OLEAN_STRING .Linductive_prefix, "inductive\t"
OLEAN_STRING .Lconstructor_prefix, "constructor\t"
OLEAN_STRING .Lrecursor_prefix, "recursor\t"
OLEAN_STRING .Lmissing_prefix, "missing\t"
OLEAN_STRING .Ldeclarations_prefix, "declarations\t"
OLEAN_STRING .Limports_prefix, "imports\t"
.Lnewline:
    .byte 10
.Lstdin_option: .asciz "--stdin0"
.equ .Lstdin_option_length, . - .Lstdin_option
.Llookup_option: .asciz "--lookup"
.equ .Llookup_option_length, . - .Llookup_option
.Lterm_option:
    .asciz "--term"
.equ .Lterm_option_length, . - .Lterm_option
.Ldecide_option: .asciz "--decide-prop"
.equ .Ldecide_option_length, .-.Ldecide_option
.Lcertify_option: .asciz "--certify-prop"
.equ .Lcertify_option_length, .-.Lcertify_option
.Limports_option: .asciz "--imports"
.equ .Limports_length, .-.Limports_option
.Lreplay_all_option: .asciz "--replay-all"
.equ .Lreplay_all_length, .-.Lreplay_all_option
.Lreplay_option: .asciz "--replay"
.Lterms_option:
    .asciz "--terms"
.equ .Lterms_option_length, . - .Lterms_option
.Lrecursive_option:
    .asciz "--recursive"
.equ .Lrecursive_option_length, . - .Lrecursive_option
.Llean_path_prefix:
    .ascii "LEAN_PATH="
.equ .Llean_path_prefix_length, . - .Llean_path_prefix
.ifdef OLEAN_V5_METADATA
.Lv5_kinds:
    .irp k,axiom,definition,theorem,opaque,quotient,inductive,constructor,recursor
        .long .Lv5_\k - .Lv5_kinds, .Lv5_\k\()_len
    .endr
    .irp k,axiom,definition,theorem,opaque,quotient,inductive,constructor,recursor
        OLEAN_STRING .Lv5_\k, "stored-\k\t"
    .endr
.Lv5_info: .asciz "--v5-info"
.Lv5_imports: .asciz "--v5-imports"
.Lv5_label: .ascii "v5lean\t"
.Lv5_commit: .ascii "commit\t"
OLEAN_STRING .Lv5_error, "mathlib-olean: expected metadata from the supported Lean 4.39 nightly or pre-release build\n"
.endif

.ifdef OLEAN_V5_METADATA
OLEAN_STRING .Lusage_message, "usage: mathlib-olean FILE.olean [QUALIFIED_NAME ...]\n       mathlib-olean --stdin0 --lookup FILE.olean\n       mathlib-olean --imports FILE.olean\n       mathlib-olean --replay-all FILE.olean\n       mathlib-olean --v5-info FILE.olean [NAME ...]\n       mathlib-olean --v5-imports FILE.olean\n"
.else
OLEAN_STRING .Lusage_message, "usage: mathlib-olean FILE.olean [QUALIFIED_NAME ...]\n       mathlib-olean --stdin0 --lookup FILE.olean\n       mathlib-olean --imports FILE.olean\n       mathlib-olean --replay-all FILE.olean\n"
.endif
OLEAN_STRING .Lstdin_usage_message, "usage: mathlib-olean --stdin0 --lookup FILE.olean\n"
OLEAN_STRING .Lstdin_read_message, "mathlib-olean: cannot read standard input\n"
OLEAN_STRING .Lstdin_nul_message, "mathlib-olean: expected a final NUL after the last name\n"
OLEAN_STRING .Lterm_usage_message, "usage: mathlib-olean --term FILE.olean QUALIFIED_THEOREM\n"
OLEAN_STRING .Lcertify_usage_message, "usage: mathlib-olean --certify-prop FILE.olean QUALIFIED_THEOREM\n"
OLEAN_STRING .Lreplay_usage_message, "usage: mathlib-olean --replay-all FILE.olean\n       mathlib-olean {--replay|--decide-prop} FILE.olean QUALIFIED_THEOREM [...]\n"
OLEAN_STRING .Lterms_usage_message, "usage: mathlib-olean --terms FILE.olean QUALIFIED_THEOREM [...]\n"
OLEAN_STRING .Lnot_theorem_message, "mathlib-olean: --term requires a theorem declared in this file\n"
OLEAN_STRING .Lterm_data_message, "mathlib-olean: invalid or unsupported cached term data\n"
OLEAN_STRING .Lrecursive_usage_message, "usage: mathlib-olean --recursive FILE.olean QUALIFIED_NAME [...]\n"
OLEAN_STRING .Lopen_message, "mathlib-olean: cannot open cache (check the path and permissions)\n"
OLEAN_STRING .Lbad_file_message, "mathlib-olean: cache must be a readable regular file\n"
OLEAN_STRING .Lmap_message, "mathlib-olean: cannot map cache read-only\n"
OLEAN_STRING .Lcache_message, "mathlib-olean: incompatible or malformed cache (expected Lean 4.19.0 x86-64 GMP)\n"
OLEAN_STRING .Lquery_message, "mathlib-olean: invalid qualified name (expected nonempty dot-separated components)\n"
OLEAN_STRING .Ldependency_message, "mathlib-olean: cannot read required cache (check the root path and LEAN_PATH)\n"
OLEAN_STRING .Ldependency_prefix, "mathlib-olean: cannot read required cache (check LEAN_PATH): "
OLEAN_STRING .Lworkspace_message, "mathlib-olean: path or workspace limit reached\n"
OLEAN_STRING .Loutput_message, "mathlib-olean: failed to write output\n"

.section .note.GNU-stack,"",@progbits
