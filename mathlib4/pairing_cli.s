# SPDX-License-Identifier: Apache-2.0
.intel_syntax noprefix
.section .rodata
.Lpair:   .asciz "pair"
.Lunpair: .asciz "unpair"
.Lsqrt:   .asciz "sqrt"
.Lsqrtrem: .asciz "sqrtrem"
.Lbitindices: .asciz "bitindices"
.Llog: .asciz "log"
.Lclog: .asciz "clog"
.Lfib: .asciz "fib"
.Lfibpair: .asciz "fibpair"
.Lhelp:   .ascii "usage: mathlib-pairing pair A B | unpair N | sqrt N | sqrtrem N | fib N | fibpair N | bitindices N | log B N | clog B N\n"
.equ HELP_LEN, .-.Lhelp
.Lbad:    .ascii "mathlib-pairing: expected a nonempty unsigned decimal integer\n"
.equ BAD_LEN, .-.Lbad
.Lmem:    .ascii "mathlib-pairing: cannot allocate workspace\n"
.equ MEM_LEN, .-.Lmem
.Lio:     .ascii "mathlib-pairing: output error\n"
.equ IO_LEN, .-.Lio
.text
.globl _start
.type _start,@function
_start:
    mov r12, rsp
    mov rbp, [r12+16]
    cmp qword ptr [r12], 4
    je .Lpair_args
    cmp qword ptr [r12], 3
    jne .Lusage
    lea rsi, [rip+.Lfib]
    call .Lmode_equal
    je .Lfib_command
    lea rsi, [rip+.Lfibpair]
    call .Lmode_equal
    je .Lfib_command
    lea rsi, [rip+.Lbitindices]
    call .Lmode_equal
    je .Lmode
    lea rsi, [rip+.Lunpair]
    call .Lmode_equal
    je .Lmode
    lea rsi, [rip+.Lsqrt]
    call .Lmode_equal
    je .Lmode
    lea rsi, [rip+.Lsqrtrem]
    jmp .Lrequire_mode
.Lpair_args:
    lea rsi, [rip+.Llog]
    call .Lmode_equal
    je .Lmode
    lea rsi, [rip+.Lclog]
    call .Lmode_equal
    je .Lmode
    lea rsi, [rip+.Lpair]
.Lrequire_mode:
    call .Lmode_equal
    jne .Lusage
.Lmode:
    mov rbp, rsi                  # selected command (address in rodata)
    mov rdi, [r12+24]
    call .Ldigits
    mov r13, rax
    xor r14d, r14d
    cmp qword ptr [r12], 4
    jne .Lallocate
    mov rdi, [r12+32]
    call .Ldigits
    mov r14, rax
.Lallocate:
    # A slot holds twice the maximum operand length, rounded up, plus
    # carry and header space. Four slots hold naturals, one formats output.
    mov rbx, r13
    cmp rbx, r14
    cmovb rbx, r14
    shr rbx, 3
    lea rbx, [rbx+rbx+5]
    shl rbx, 3
    lea rsi, [rbx+rbx*4]
    call .Lmap_writable
    mov r15, rax
    mov rdi, r15
    mov rsi, [r12+24]
    mov rcx, r13
    call .Lparse
    cmp qword ptr [r12], 4
    jne .Lunpair_run
    lea rdi, [r15+rbx]
    mov rsi, [r12+32]
    mov rcx, r14
    call .Lparse
    lea rax, [rip+.Lpair]
    cmp rbp, rax
    jne .Llog_run
    lea rdi, [r15+rbx*2]
    mov rsi, r15
    lea rdx, [r15+rbx]
    call mathlib_nat_pair
    lea rdi, [r15+rbx*2]
    jmp .Llast
.Llog_run:
    mov rsi, [r15+rbx]
    shl rsi, 6
    add rsi, 258*8
    call .Lmap_writable
    mov rdx, rax
    mov rdi, r15
    lea rsi, [r15+rbx]
    call mathlib_nat_log_bounds
    lea rcx, [rip+.Lclog]
    cmp rbp, rcx
    cmove rax, rdx
    # Linux x86-64 bounds each decimal argument to 131071 digits, so
    # its logarithm in any base >=2 fits a single base-10^8 limb.
    lea rdi, [r15+rbx*2]
    xor ecx, ecx
    test rax, rax
    setne cl
    mov [rdi], rcx
    mov [rdi+8], rax
    jmp .Llast
.Lunpair_run:
    lea rax, [rip+.Lbitindices]
    cmp rbp, rax
    je .Lbitindices_run
    mov rdi, r15
    lea rsi, [r15+rbx]
    lea rdx, [r15+rbx*2]
    lea rcx, [rdx+rbx]
    lea rax, [rip+.Lunpair]
    cmp rbp, rax
    je .Lsplit_pair
    call mathlib_nat_sqrtrem
    mov rdi, rax
    lea rcx, [rip+.Lsqrt]
    cmp rbp, rcx
    je .Llast
    jmp .Ltwo_outputs
.Lsplit_pair:
    call mathlib_nat_unpair
.Ltwo_outputs:
    mov r14, rdx
    mov rdi, rax
    lea rsi, [r15+rbx*4]
    mov edx, ' '
    call .Lprint
    mov rdi, r14
.Llast:
    lea rsi, [r15+rbx*4]
    mov edx, 10
    call .Lprint
    xor edi, edi
    jmp .Lexit

# The result grows with the value of the index. Parse an addressable index,
# then size the five natural buffers and one decimal output buffer together.
.Lfib_command:
    mov rbp, rsi
    mov rsi, [r12+24]
    mov rdi, rsi
    call .Ldigits
    xor eax, eax
    mov r8d, 10
.Lfib_digit:
    movzx ecx, byte ptr [rsi]
    test ecx, ecx
    jz .Lfib_size
    sub ecx, '0'
    mul r8
    test rdx, rdx
    jnz .Lno_mem
    add rax, rcx
    jc .Lno_mem
    inc rsi
    jmp .Lfib_digit
.Lfib_size:
    mov r13, rax
    xor edx, edx
    mov ecx, 24
    div rcx
    lea rbx, [rax*8+40]           # header and extra limbs for unsimplified squares
    imul rsi, rbx, 6
    jo .Lno_mem
    call .Lmap_writable
    mov r15, rax
    mov rdi, r13
    mov rsi, rax
    mov rdx, rbx
    call mathlib_nat_fibpair
    mov r14, rdx                  # F(n+1) survives printing F(n)
    lea r13, [r15+rbx*4]
    add r13, rbx                  # sixth slot formats either value
    lea rcx, [rip+.Lfib]
    cmp rbp, rcx
    je .Lfib_last
    mov rdi, rax
    mov rsi, r13
    mov edx, ' '
    call .Lprint
    mov rax, r14
.Lfib_last:
    mov rdi, rax
    mov rsi, r13
    mov edx, 10
    call .Lprint
    xor edi, edi
    jmp .Lexit

# Reserve both the result array and its decimal rendering. A base-10^8
# limb adds at most 27 significant bits. Size each possible entry for its
# qword index, the decimal width of the upper bound, and a comma and space.
.Lbitindices_run:
    imul r12, [r15], 27
    mov rax, r12
    mov ecx, 10
    mov r8d, 10
.Lindex_width:
    inc ecx
    xor edx, edx
    div r8
    test rax, rax
    jnz .Lindex_width
    imul rcx, r12
    lea r14, [rcx+3]             # opening bracket, closing bracket, newline
    mov rsi, r14
    call .Lmap_writable
    mov r12, rax                # start of index array
    add r14, rax                # end of decimal output
    mov rdi, r15
    lea rsi, [r15+rbx]
    mov rdx, r12
    call mathlib_nat_bit_indices
    mov rcx, rax
    lea rsi, [r14-2]
    mov word ptr [rsi], 0x0a5d  # closing bracket and newline
    mov r8d, 10
    test rcx, rcx
    jz .Llist_start
.Lformat_index:
    dec rcx
    mov rax, [r12+rcx*8]
.Lindex_digit:
    xor edx, edx
    div r8
    add dl, '0'
    dec rsi
    mov [rsi], dl
    test rax, rax
    jnz .Lindex_digit
    test rcx, rcx
    jz .Llist_start
    sub rsi, 2
    mov word ptr [rsi], 0x202c  # comma and space
    jmp .Lformat_index
.Llist_start:
    dec rsi
    mov byte ptr [rsi], '['
    mov rdx, r14
    sub rdx, rsi
    mov edi, 1
    call .Lwrite
    xor edi, edi
    jmp .Lexit

# rsi = nonzero mapping size, return writable memory or report an error.
.Lmap_writable:
    xor edi, edi
    mov edx, 3                  # PROT_READ|PROT_WRITE
    mov r10d, 0x22              # MAP_PRIVATE|MAP_ANONYMOUS
    mov r8, -1
    xor r9d, r9d
    mov eax, 9
    syscall
    cmp rax, -4095
    jae .Lno_mem
    ret

# Compare argv[1] at rbp against the literal at rsi; return ZF, preserve rsi.
.Lmode_equal:
    mov rdi, rbp
    xor ecx, ecx
.Lmode_byte:
    mov al, [rsi+rcx]
    cmp al, [rdi+rcx]
    jne .Lmode_done
    inc rcx
    test al, al
    jnz .Lmode_byte
.Lmode_done:
    ret

# Return validated string length. Linux execve limits bound all size arithmetic.
.Ldigits:
    xor eax, eax
.Lvalidate:
    movzx edx, byte ptr [rdi+rax]
    test edx, edx
    jz .Ldigits_end
    sub edx, '0'
    cmp edx, 9
    ja .Linvalid
    inc rax
    jmp .Lvalidate
.Ldigits_end:
    test rax, rax
    jz .Linvalid
    ret

# Parse decimal in chunks of eight, walking the groups from right to left.
.Lparse:
    xor r8d, r8d
.Lgroup:
    mov r9, rcx
    sub rcx, 8
    jae .Lgroup_start
    xor ecx, ecx
.Lgroup_start:
    mov r10, rcx
    xor eax, eax
.Linput_digit:
    imul rax, rax, 10
    movzx edx, byte ptr [rsi+r10]
    sub edx, '0'
    add rax, rdx
    inc r10
    cmp r10, r9
    jb .Linput_digit
    inc r8
    mov [rdi+r8*8], rax
    test rcx, rcx
    jnz .Lgroup
.Lskip_zero:
    test r8, r8
    jz .Lparsed
    cmp qword ptr [rdi+r8*8], 0
    jne .Lparsed
    dec r8
    jmp .Lskip_zero
.Lparsed:
    mov [rdi], r8
    ret

# Format rdi at rsi with suffix dl. Each significant limb contributes eight
# digits except the leading limb. Skip its padding before writing.
.Lprint:
    mov r11b, dl
    mov r8, [rdi]
    mov rcx, rsi
    test r8, r8
    jnz .Lnonzero
    mov byte ptr [rcx], '0'
    inc rcx
    jmp .Lsuffix
.Lnonzero:
    mov r10d, 10
.Loutput_group:
    mov rax, [rdi+r8*8]
    mov r9d, 8
.Loutput_digit:
    xor edx, edx
    div r10
    add dl, '0'
    dec r9
    mov [rcx+r9], dl
    jne .Loutput_digit
    add rcx, 8
    dec r8
    jnz .Loutput_group
.Lleading:
    cmp byte ptr [rsi], '0'
    jne .Lsuffix
    inc rsi
    jmp .Lleading
.Lsuffix:
    mov [rcx], r11b
    lea rdx, [rcx+1]
    sub rdx, rsi
    mov edi, 1
.Lwrite:
    mov eax, 1
    syscall
    cmp rax, -4
    je .Lwrite
    test rax, rax
    jle .Lwrite_error
    add rsi, rax
    sub rdx, rax
    jnz .Lwrite
    ret
.Lusage:
    lea rsi, [rip+.Lhelp]
    mov edx, HELP_LEN
    jmp .Lreport
.Linvalid:
    lea rsi, [rip+.Lbad]
    mov edx, BAD_LEN
    jmp .Lreport
.Lno_mem:
    lea rsi, [rip+.Lmem]
    mov edx, MEM_LEN
    jmp .Lreport
.Lwrite_error:
    lea rsi, [rip+.Lio]
    mov edx, IO_LEN
.Lreport:
    mov eax, 1
    mov edi, 2
    syscall
    mov edi, 2
.Lexit:
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
