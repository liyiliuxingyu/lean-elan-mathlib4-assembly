# SPDX-License-Identifier: Apache-2.0
# Member selection, decoding and queries for the mathlib-ltar entry point.
.pushsection .rodata
.Lmissing_member_msg: .ascii "mathlib-ltar: member not found\n"
.equ MISSING_MEMBER_BYTES, .-.Lmissing_member_msg
.Lambiguous_msg: .ascii "mathlib-ltar: more than one member matches\n"
.equ AMBIGUOUS_BYTES, .-.Lambiguous_msg
.Lno_olean_msg: .ascii "mathlib-ltar: archive contains no LGZ .olean member\n"
.equ NO_OLEAN_BYTES, .-.Lno_olean_msg
.Ldecode_msg: .ascii "mathlib-ltar: invalid or unsupported compressed member\n"
.equ DECODE_ERROR_BYTES, .-.Ldecode_msg
.Lcache_msg: .ascii "mathlib-ltar: incompatible or malformed .olean image\n"
.equ CACHE_ERROR_BYTES, .-.Lcache_msg
.Linput_read_msg: .ascii "mathlib-ltar: cannot read standard input\n"
.equ INPUT_READ_BYTES, .-.Linput_read_msg
.Linput_nul_msg: .ascii "mathlib-ltar: expected a final NUL after the last name\n"
.equ INPUT_NUL_BYTES, .-.Linput_nul_msg
.Linput_memory_msg: .ascii "mathlib-ltar: cannot allocate input buffer\n"
.equ INPUT_MEMORY_BYTES, .-.Linput_memory_msg
.Lquery_msg: .ascii "mathlib-ltar: invalid qualified name\n"
.equ QUERY_ERROR_BYTES, .-.Lquery_msg
.Lterm_msg: .ascii "mathlib-ltar: --term requires a theorem declared in this module\n"
.equ TERM_ERROR_BYTES, .-.Lterm_msg
.Lterm_data_msg: .ascii "mathlib-ltar: invalid or unsupported term data\n"
.equ TERM_DATA_BYTES, .-.Lterm_data_msg
.Lwork_msg: .ascii "mathlib-ltar: cannot allocate term workspace\n"
.equ WORK_BYTES_MSG, .-.Lwork_msg
.balign 4
.Lquery_names:
    .long .Lq_axiom-.Lquery_names, .Lq_definition-.Lquery_names
    .long .Lq_theorem-.Lquery_names, .Lq_opaque-.Lquery_names
    .long .Lq_quotient-.Lquery_names, .Lq_inductive-.Lquery_names
    .long .Lq_constructor-.Lquery_names, .Lq_recursor-.Lquery_names
    .long .Lq_missing-.Lquery_names
.Lq_axiom:        .asciz "axiom\t"
.Lq_definition:   .asciz "definition\t"
.Lq_theorem:      .asciz "theorem\t"
.Lq_opaque:       .asciz "opaque\t"
.Lq_quotient:     .asciz "quotient\t"
.Lq_inductive:    .asciz "inductive\t"
.Lq_constructor:  .asciz "constructor\t"
.Lq_recursor:     .asciz "recursor\t"
.Lq_missing:      .asciz "missing\t"
.popsection

.pushsection .bss
.balign 8
.Larguments:      .skip 8
.Larg_count:      .skip 8
.Lstdin_name:     .skip 8
.Lmatch_count:    .skip 8
.Lselected_kind:  .skip 8
.Lselected_data:  .skip 8
.Lselected_size:  .skip 8
.Lmember_bytes:   .skip 80
.Lview:           .skip VIEW_BYTES
.Lresult:         .skip RESULT_BYTES
.popsection

# mathlib_ltar_walk callback(wanted_path, kind, name, name_length, data, size).
.Lselect_exact:
    cmp esi, 5                         # comments are not named members
    je .Lselect_done
    mov r10d, esi
    mov rsi, rdx                       # include the path terminator in equality
    inc rcx
    repe cmpsb
    jne .Lselect_done
    inc qword ptr [rip+.Lmatch_count]
    mov [rip+.Lselected_data], r8
    mov [rip+.Lselected_size], r9
    mov [rip+.Lselected_kind], r10
.Lselect_done:
    ret

# Directory and unique selection were validated before reaching this point.
.Lhandle_payload:
    mov edi, ebx
    mov rsi, [rip+.Lselected_data]
    mov rdx, [rip+.Lselected_size]
    lea rcx, [rip+.Lmember_bytes]
    call mathlib_ltar_member_bytes
    test eax, eax
    jnz .Ldecode_error
    mov rsi, [rip+.Lmember_bytes]
    mov rdx, [rip+.Lmember_bytes+8]
    cmp r15d, MODE_CAT
    jne .Lquery_image
    call .Lwrite                     # large member output bypasses TSV buffer
    xor edi, edi
    jmp .Lexit

.Lquery_image:
    mov rdi, rsi
    mov rsi, rdx
    lea rdx, [rip+.Lview]
    call mathlib_olean_parse
    cmp eax, 1
    jne .Lcache_error
    cmp r15d, MODE_IMPORTS
    je .Llist_imports
    cmp r15d, MODE_REPLAY_ALL
    je .Lreplay_module
    mov rbx, [rip+.Larguments]
    mov r13, [rip+.Larg_count]
    lea rdi, [rip+.Lview]
    mov rsi, r13
    call mathlib_olean_index_new
    mov rbp, rax
    xor r12d, r12d                   # exit status, set to 1 for a missing name
    cmp r13, -1
    je .Lstream_next
.Lnext_query:
    lea rdi, [rip+.Lview]
    mov rsi, [rbx]
    lea rdx, [rip+.Lresult]
    mov rcx, rbp
    call mathlib_olean_lookup_index
    test eax, eax
    jz .Lquery_missing
    cmp eax, -1
    je .Lquery_error
    cmp eax, 1
    jne .Lcache_error
    mov rax, [rip+.Lresult+RESULT_KIND]
    cmp rax, 7
    ja .Lcache_error
    cmp r15d, MODE_TERM
    jb .Lquery_row
    cmp eax, 2
    jne .Lnot_theorem
    cmp r15d, MODE_CERTIFY
    je .Lcertify
    cmp r15d, MODE_REPLAY
    jae .Lreplay
    cmp r15d, MODE_TERMS
    jne .Ldump_term
    call .Lemit_query_row
    call .Lflush
.Ldump_term:
    lea rdi, [rip+.Lview]
    mov rsi, [rip+.Lresult+RESULT_TYPE]
    mov rdx, [rip+.Lresult+RESULT_PROOF]
    call mathlib_olean_dump_term
    test eax, eax
    jz .Ladvance_query
    cmp eax, -2
    je .Lwrite_error
    cmp eax, -3
    je .Lterm_workspace
    lea rsi, [rip+.Lterm_data_msg]
    mov edx, TERM_DATA_BYTES
    jmp .Lerror
.Lreplay:
    lea rdi, [rip+.Lview]
    mov rsi, [rip+.Lresult+RESULT_TYPE]
    mov rdx, [rip+.Lresult+RESULT_PROOF]
    cmp r15d, MODE_REPLAY
    jne .Ldecide
    mov rcx, [rip+.Lresult+RESULT_RECORD]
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
    mov rsi, rdx
    mov edx, ecx
    call .Lput
    mov rsi, [rbx]
    call .Lput_cstr
    call .Lnewline
    jmp .Ladvance_query
.Lcertify:
    lea rdi, [rip+.Lview]
    mov rsi, [rip+.Lresult+RESULT_TYPE]
    call mathlib_certify_prop
    test eax, eax
    js .Lwrite_error
    jnz .Ladvance_query
.Lcertify_rejected:
    mov r12d, 1
    jmp .Ladvance_query
.Lquery_missing:
    mov r12d, 1
    cmp r15d, MODE_CERTIFY
    je .Ladvance_query
    mov eax, 8
    jmp .Lquery_row
.Lemit_query_row:
    lea rsi, [rip+.Lquery_names]
    movsxd rax, dword ptr [rsi+rax*4]
    add rsi, rax
    call .Lput_cstr
    mov rsi, [rbx]
    call .Lput_cstr
    jmp .Lnewline
.Lquery_row:
    call .Lemit_query_row
.Ladvance_query:
    cmp r13, -1
    je .Lstream_next
    add rbx, 8
    dec r13
    jnz .Lnext_query
    jmp .Lquery_done

.Llist_imports:
    lea rdi, [rip+.Lview]
    lea rsi, [rip+.Lmodule_row]
    call mathlib_olean_list_imports
    jmp .Lmodule_status
.Lreplay_module:
    lea rdi, [rip+.Lview]
    lea rsi, [rip+.Lmodule_row]
    call mathlib_replay_module
.Lmodule_status:
    test eax, eax
    js .Lcache_error
    mov r12d, eax
    call .Lflush
    mov edi, r12d
    jmp .Lexit

# emit_row(label, label_length, value, value_length) -> 0.
# The LTAR output routines exit immediately on write failure.
.Lmodule_row:
    push rcx
    push rdx
    sub rsp, 8
    mov rdx, rsi
    mov rsi, rdi
    call .Lput
    mov rsi, [rsp+8]
    mov rdx, [rsp+16]
    call .Lput
    call .Lnewline
    add rsp, 24
    xor eax, eax
    ret

.Lstream_next:
    call catalog_input_next
    test rax, rax
    jz .Lquery_done
    js .Lstream_error
    lea rbx, [rip+.Lstdin_name]
    mov [rbx], rax
    jmp .Lnext_query

.Lstream_error:
    mov r13, rax
    call .Lflush
    lea rsi, [rip+.Linput_read_msg]
    mov edx, INPUT_READ_BYTES
    cmp r13, -1
    je .Lerror
    lea rsi, [rip+.Linput_nul_msg]
    mov edx, INPUT_NUL_BYTES
    cmp r13, -2
    je .Lerror
    lea rsi, [rip+.Linput_memory_msg]
    mov edx, INPUT_MEMORY_BYTES
    jmp .Lerror
.Lquery_done:
    mov rdi, rbp
    call mathlib_olean_index_free
    call .Lflush
    mov edi, r12d
    jmp .Lexit
.Lput_cstr:
    xor edx, edx
.Lcstr_length:
    cmp byte ptr [rsi+rdx], 0
    je .Lput
    inc rdx
    jmp .Lcstr_length

.Lambiguous:
    lea rsi, [rip+.Lambiguous_msg]
    mov edx, AMBIGUOUS_BYTES
    jmp .Lerror
.Lno_match:
    lea rsi, [rip+.Lmissing_member_msg]
    mov edx, MISSING_MEMBER_BYTES
    mov r8d, 1
    jmp .Lreport
.Lno_olean:
    lea rsi, [rip+.Lno_olean_msg]
    mov edx, NO_OLEAN_BYTES
    jmp .Lerror
.Ldecode_error:
    lea rsi, [rip+.Ldecode_msg]
    mov edx, DECODE_ERROR_BYTES
    jmp .Lerror
.Lcache_error:
    call .Lflush
    lea rsi, [rip+.Lcache_msg]
    mov edx, CACHE_ERROR_BYTES
    jmp .Lerror
.Lquery_error:
    call .Lflush
    lea rsi, [rip+.Lquery_msg]
    mov edx, QUERY_ERROR_BYTES
    jmp .Lerror
.Lnot_theorem:
    call .Lflush
    lea rsi, [rip+.Lterm_msg]
    mov edx, TERM_ERROR_BYTES
    jmp .Lerror
.Lterm_workspace:
    lea rsi, [rip+.Lwork_msg]
    mov edx, WORK_BYTES_MSG
    jmp .Lerror
