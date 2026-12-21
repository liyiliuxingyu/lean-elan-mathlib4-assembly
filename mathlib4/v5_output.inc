# SPDX-License-Identifier: Apache-2.0
.include "v5_stream.inc"
.section .rodata
.Lvp_s0: .asciz "stored-axiom"
.Lvp_s1: .asciz "stored-definition"
.Lvp_s2: .asciz "stored-theorem"
.Lvp_s3: .asciz "stored-opaque"
.Lvp_s4: .asciz "stored-quotient"
.Lvp_s5: .asciz "stored-inductive"
.Lvp_s6: .asciz "stored-constructor"
.Lvp_s7: .asciz "stored-recursor"
.Lvp_stored:
.irp i,0,1,2,3,4,5,6,7
    .long .Lvp_s\i-.Lvp_stored
.endr
.Lvp_parts_label: .asciz "parts"
.Lvp_imports_label: .asciz "imports"
.Lvp_decl_label: .asciz "declarations"
.Lvp_unknown: .asciz "missing"
.Lvp_pub_off: .asciz "public+"
.Lvp_srv_off: .asciz "server+"
.Lvp_pri_off: .asciz "private+"
.Lvp_absent: .asciz "-"
.text
.Lvp_kind_text:
    lea rsi,[rip+.Lvp_stored]
    movsxd rdx,dword ptr [rsi+rax*4]
    add rsi,rdx
    jmp .Lvp_text

.Lvp_location:
    test rax,rax
    jz .Lvp_no_location
    mov r10d,8
    call .Lvp_pointer
    sub rax,[r11+VP_MAP]
    push rax
    lea rsi,[rip+.Lvp_pub_off]
    lea rcx,[rip+.Lvp_regions+VP_WIDTH]
    cmp r11,rcx
    lea rdx,[rip+.Lvp_srv_off]
    cmove rsi,rdx
    lea rdx,[rip+.Lvp_pri_off]
    cmova rsi,rdx
    call .Lvp_text
    pop rax
    jmp .Lvp_uint
.Lvp_no_location:
    lea rsi,[rip+.Lvp_absent]
    jmp .Lvp_text

.Lvp_print_record:
    cmp byte ptr [rip+.Lvp_expressions],0
    je .Lvp_emit_record
    call .Lve_record
.Lvp_emit_record:
    mov rax,[rip+.Lvp_kind]
    call .Lvp_kind_text
    vp_emit .Lvp_field
    lea rsi,[rip+.Lvp_name]
    mov rdx,[rip+.Lvp_name_size]
    call .Lvp_append
    cmp byte ptr [rip+.Lvp_expressions],0
    jne .Lve_print
    cmp byte ptr [rip+.Lvp_roots],0
    je .Lvp_newline
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_type]
    call .Lvp_location
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_proof]
    call .Lvp_location
.Lvp_newline:
    lea rsi,[rip+.Lvp_stop]
    jmp .Lvp_text

# The last line in a batch group is the summary of the preceding records.
.Lvp_report:
    cmp byte ptr [rip+.Lvp_batch],0
    jne .Lvp_tally
    vp_emit .Lvp_parts_label
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_count]
    call .Lvp_uint
    vp_emit .Lvp_stop
    vp_emit .Lvp_imports_label
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_imports]
    call .Lvp_uint
    vp_emit .Lvp_stop
    vp_emit .Lvp_decl_label
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_total]
    call .Lvp_uint
    vp_emit .Lvp_stop
    xor ebp,ebp
.Lvp_report_kind:
    mov rax,rbp
    call .Lvp_kind_text
    vp_emit .Lvp_field
    lea rdi,[rip+.Lvp_buckets]
    mov rax,[rdi+rbp*8]
    call .Lvp_uint
    vp_emit .Lvp_stop
    inc ebp
    cmp ebp,8
    jb .Lvp_report_kind
    ret
.Lvp_tally:
    vp_emit .Lvp_tsv
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_count]
    call .Lvp_uint
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_imports]
    call .Lvp_uint
    vp_emit .Lvp_field
    mov rax,[rip+.Lvp_total]
    call .Lvp_uint
    xor ebp,ebp
1:  vp_emit .Lvp_field
    lea rdi,[rip+.Lvp_buckets]
    mov rax,[rdi+rbp*8]
    call .Lvp_uint
    inc ebp
    cmp ebp,8
    jb 1b
    jmp .Lvp_newline

.Lvp_stderr:
    xor edx,edx
1:  cmp byte ptr [rsi+rdx],0
    je 2f
    inc rdx
    jmp 1b
2:  mov eax,1
    mov edi,2
    syscall
    cmp rax,-4
    je 2b
    test rax,rax
    jle 3f
    add rsi,rax
    sub rdx,rax
    jnz 2b
3:  ret
