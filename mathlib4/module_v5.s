# SPDX-License-Identifier: Apache-2.0
# Isolated metadata path for the compacted v5 format. An isModule file
# requires .server and .private in order unless --public was requested.
# No entry points to the v2 theorem checker, interpreter or object loader.
.intel_syntax noprefix
.bss
.balign 8
.Lvp_imports: .quad 0
.Lvp_total: .quad 0
.Lvp_buckets: .skip 64
.Lvp_queryv: .quad 0
.Lvp_queryn: .quad 0
.Lvp_status: .long 0
.Lvp_public: .byte 0
.Lvp_list: .byte 0
.Lvp_roots: .byte 0
.Lvp_expressions: .byte 0
.Lvp_batch: .byte 0
.include "v5_regions.inc"
.include "v5_records.inc"
.include "v5_output.inc"
.include "v5_expr.inc"

.section .rodata
.Lvp_opt_public: .asciz "--public"
.Lvp_opt_list: .asciz "--list"
.Lvp_opt_roots: .asciz "--roots"
.Lvp_opt_expr: .asciz "--expr"
.Lvp_opt_batch_expr: .asciz "--batch-expr"
.Lvp_opt_batch: .asciz "--batch"
.Lvp_opt_batch_list: .asciz "--batch-list"
.Lvp_opt_help: .asciz "--help"
.Lvp_help:
    .ascii "usage: mathlib-v5 [--public] FILE.olean [NAME ...]\n"
    .ascii "       mathlib-v5 [--public] --list FILE.olean\n"
    .ascii "       mathlib-v5 [--public] --roots|--expr FILE.olean [NAME ...]\n"
    .ascii "       mathlib-v5 [--public] --batch|--batch-list|--batch-expr < paths.nul\n"
    .ascii "--expr: type nodes, type sorryAx, theorem nodes, theorem sorryAx. No proof checking.\n"
    .asciz "Split modules require .server and .private unless --public is given.\n"
.Lvp_invalid: .asciz "mathlib-v5: unsupported or malformed module: "
.Lvp_open_fail: .asciz "mathlib-v5: cannot read module part: "
.Lvp_invalid_stream: .asciz "mathlib-v5: expected nonempty NUL-terminated paths\n"
.Lvp_broken: .asciz "mathlib-v5: output error\n"

.text
.globl _start
.type _start,@function
_start:
    cld
    mov r13,[rsp]
    dec r13
    jle .Lvp_usage
    lea r14,[rsp+16]
    lea rdi,[rip+.Lvp_opt_help]
    call .Lvp_equal
    je .Lvp_show_help
    lea rdi,[rip+.Lvp_opt_public]
    call .Lvp_equal
    jne .Lvp_select
    mov byte ptr [rip+.Lvp_public],1
    dec r13
    jz .Lvp_usage
    add r14,8
.Lvp_select:
    lea rdi,[rip+.Lvp_opt_list]
    call .Lvp_equal
    je .Lvp_list_args
    lea rdi,[rip+.Lvp_opt_roots]
    call .Lvp_equal
    je .Lvp_root_args
    lea rdi,[rip+.Lvp_opt_expr]
    call .Lvp_equal
    je .Lvp_expr_args
    lea rdi,[rip+.Lvp_opt_batch_expr]
    call .Lvp_equal
    je .Lvp_stream_expr
    lea rdi,[rip+.Lvp_opt_batch]
    call .Lvp_equal
    je .Lvp_stream
    lea rdi,[rip+.Lvp_opt_batch_list]
    call .Lvp_equal
    je .Lvp_stream_records
    mov rax,[r14]
    cmp byte ptr [rax],'-'
    je .Lvp_usage
    jmp .Lvp_path_arg
.Lvp_list_args:
    cmp r13,2
    jne .Lvp_usage
    mov byte ptr [rip+.Lvp_list],1
    jmp .Lvp_remove
.Lvp_expr_args:
    mov byte ptr [rip+.Lvp_expressions],1
    mov byte ptr [rip+.Lvp_list],1
    jmp .Lvp_remove
.Lvp_root_args:
    mov byte ptr [rip+.Lvp_roots],1
    mov byte ptr [rip+.Lvp_list],1
.Lvp_remove:
    add r14,8
    dec r13
    jz .Lvp_usage
.Lvp_path_arg:
    dec r13
    mov [rip+.Lvp_queryn],r13
    lea rax,[r14+8]
    mov [rip+.Lvp_queryv],rax
    mov rdi,[r14]
    jmp .Lvp_process
.Lvp_stream_expr:
    mov byte ptr [rip+.Lvp_expressions],1
.Lvp_stream_records:
    mov byte ptr [rip+.Lvp_list],1
.Lvp_stream:
    cmp r13,1
    jne .Lvp_usage
    mov byte ptr [rip+.Lvp_batch],1
.Lvp_next_file:
    call catalog_input_next
    test rax,rax
    jz .Lvp_done
    js .Lvp_input_error
    cmp byte ptr [rax],0
    je .Lvp_input_error
    mov rdi,rax

.Lvp_process:
    call .Lvp_load
    lea rdi,[rip+.Lvp_buckets]
    mov ecx,8
    xor eax,eax
    rep stosq
    # Check the complete declaration arrays before printing this module.
    xor ebp,ebp
.Lvp_validate:
    cmp rbp,[rip+.Lvp_total]
    jae .Lvp_valid
    call .Lvp_record
    mov rax,[rip+.Lvp_kind]
    lea rcx,[rip+.Lvp_buckets]
    inc qword ptr [rcx+rax*8]
    inc rbp
    jmp .Lvp_validate
.Lvp_valid:
    cmp byte ptr [rip+.Lvp_expressions],0
    je .Lvp_queries
    call .Lve_prepare
.Lvp_queries:
    mov r13,[rip+.Lvp_queryn]
    mov r14,[rip+.Lvp_queryv]
    test r13,r13
    jnz .Lvp_look
    cmp byte ptr [rip+.Lvp_list],0
    je .Lvp_summary
    xor ebp,ebp
.Lvp_show:
    cmp rbp,[rip+.Lvp_total]
    jae .Lvp_list_done
    call .Lvp_record
    call .Lvp_print_record
    inc rbp
    jmp .Lvp_show
.Lvp_list_done:
    cmp byte ptr [rip+.Lvp_batch],0
    je .Lvp_complete
.Lvp_summary:
    call .Lvp_report
.Lvp_complete:
    call .Lvp_unmap
    cmp byte ptr [rip+.Lvp_batch],0
    jne .Lvp_next_file
    jmp .Lvp_done

.Lvp_look:
    mov r12,[r14]
    xor r15d,r15d
1:  mov al,[r12+r15]
    test al,al
    jz 2f
    cmp al,32
    jb .Lvp_usage
    cmp al,127
    je .Lvp_usage
    inc r15
    cmp r15,VP_NAME_MAX
    ja .Lvp_usage
    jmp 1b
2:  test r15,r15
    jz .Lvp_usage
    xor ebp,ebp
.Lvp_match:
    cmp rbp,[rip+.Lvp_total]
    jae .Lvp_missing
    mov rax,[rip+.Lvp_names]
    mov r8,[rax+rbp*8]
    call .Lvp_render
    cmp r15,[rip+.Lvp_name_size]
    jne .Lvp_next_name
    mov rcx,r15
    lea rdi,[rip+.Lvp_name]
    mov rsi,r12
    repe cmpsb
    je .Lvp_found
.Lvp_next_name:
    inc rbp
    jmp .Lvp_match
.Lvp_missing:
    mov dword ptr [rip+.Lvp_status],1
    vp_emit .Lvp_unknown
    vp_emit .Lvp_field
    mov rsi,r12
    mov rdx,r15
    call .Lvp_append
    vp_emit .Lvp_stop
    jmp .Lvp_advance
.Lvp_found:
    call .Lvp_record
    call .Lvp_print_record
.Lvp_advance:
    add r14,8
    dec r13
    jnz .Lvp_look
    jmp .Lvp_complete

.Lvp_equal:
    mov rsi,[r14]
1:  lodsb
    cmp al,[rdi]
    jne 2f
    inc rdi
    test al,al
    jne 1b
2:  ret
.Lvp_show_help:
    cmp r13,1
    jne .Lvp_usage
    vp_emit .Lvp_help
.Lvp_done:
    call .Lvp_flush
    mov edi,[rip+.Lvp_status]
    jmp .Lvp_exit
.Lvp_usage:
    lea rsi,[rip+.Lvp_help]
    jmp .Lvp_fatal
.Lvp_input_error:
    lea rsi,[rip+.Lvp_invalid_stream]
    jmp .Lvp_fatal
.Lvp_write_error:
    lea rsi,[rip+.Lvp_broken]
    jmp .Lvp_fatal
.Lvp_file_error:
    lea rsi,[rip+.Lvp_open_fail]
    jmp .Lvp_diagnostic
.Lvp_bad:
    lea rsi,[rip+.Lvp_invalid]
.Lvp_diagnostic:
    call .Lvp_stderr
    lea rsi,[rip+.Lvp_path]
    call .Lvp_stderr
    lea rsi,[rip+.Lvp_stop]
.Lvp_fatal:
    call .Lvp_stderr
    mov edi,2
.Lvp_exit:
    mov eax,60
    syscall
    ud2
.size _start,.-_start
.section .note.GNU-stack,"",@progbits
