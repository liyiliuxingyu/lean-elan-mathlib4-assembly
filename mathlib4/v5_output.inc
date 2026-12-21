# SPDX-License-Identifier: Apache-2.0
# Buffered stdout for per-declaration output. Labels are NUL-terminated,
# generated names use an explicit length. Errors on stderr are not buffered.
.equ VP_CAP,65536
.bss
.balign 8
.Lvp_used: .quad 0
.Lvp_digits: .skip 32
.Lvp_out: .skip VP_CAP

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
.Lvp_tsv: .asciz "module"
.Lvp_unknown: .asciz "missing"
.Lvp_pub_off: .asciz "public+"
.Lvp_srv_off: .asciz "server+"
.Lvp_pri_off: .asciz "private+"
.Lvp_absent: .asciz "-"
.Lvp_stop: .asciz "\n"
.Lvp_field: .asciz "\t"
.text
.macro vp_emit lab
    lea rsi,[rip+\lab]
    call .Lvp_text
.endm
.Lvp_kind_text:
    lea rsi,[rip+.Lvp_stored]
    movsxd rdx,dword ptr [rsi+rax*4]
    add rsi,rdx
.Lvp_text:
    xor edx,edx
1:  cmp byte ptr [rsi+rdx],0
    je .Lvp_append
    inc rdx
    jmp 1b

# RAX = unsigned. Returns RSI and RDX. Keeps R8 and R9 intact.
.Lvp_decimal:
    lea rsi,[rip+.Lvp_digits+32]
    mov ecx,10
1:  xor edx,edx
    div rcx
    add dl,'0'
    dec rsi
    mov [rsi],dl
    test rax,rax
    jnz 1b
    lea rdx,[rip+.Lvp_digits+32]
    sub rdx,rsi
    ret
.Lvp_uint:
    call .Lvp_decimal
.Lvp_append:
    test rdx,rdx
    jz .Lvp_put_done
    mov rcx,VP_CAP
    sub rcx,[rip+.Lvp_used]
    jnz 1f
    push rsi
    push rdx
    call .Lvp_flush
    pop rdx
    pop rsi
    jmp .Lvp_append
1:  cmp rcx,rdx
    cmova rcx,rdx
    lea rdi,[rip+.Lvp_out]
    add rdi,[rip+.Lvp_used]
    add [rip+.Lvp_used],rcx
    sub rdx,rcx
    rep movsb
    jmp .Lvp_append
.Lvp_put_done:
    ret

.Lvp_flush:
    mov rdx,[rip+.Lvp_used]
    test rdx,rdx
    jz .Lvp_put_done
    lea rsi,[rip+.Lvp_out]
1:  mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle .Lvp_write_error
    add rsi,rax
    sub rdx,rax
    jnz 1b
    mov qword ptr [rip+.Lvp_used],0
    ret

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
