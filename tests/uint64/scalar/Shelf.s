# SPDX-License-Identifier: Apache-2.0
# Standalone x86-64 host for the pinned scalar registry.
# The generated Registry.inc has no absolute address or indirect branch.
.intel_syntax noprefix
.equ FILE_MAX, 1048576
.equ LIMIT, 16384
.equ ROW, 20
.bss
.balign 16
file_bytes: .skip FILE_MAX+2
output:     .skip 21*LIMIT
tokens:     .skip 1024
digits:     .skip 24
.balign 8
frame:      .quad 0
cursor:     .quad 0
eof:        .quad 0
words:      .skip 4*8
values:     .skip 3*8
batch_n:    .long 0
bytes_read: .long 0
.ifdef WIN64
argc:       .long 0
.balign 8
argv:       .quad 0
.data
.balign 8
out_base:   .quad output
.section .rdata,"dr"
.else
.section .rodata
.endif
help:
    .ascii "Lean216    Lean C exports for x86-64    212 callable / 216 indexed\n"
    .ascii "  Lean216 --list [TEXT]     filter module, export or signature\n"
    .ascii "  Lean216 --info ID         details and a raw ABI example\n"
    .ascii "  Lean216 ID [A [B [C]]]    unsigned decimal arguments\n"
    .ascii "  Lean216 --batch FILE      one invocation per line, up to 16384\n"
    .ascii "  Lean216 --test            check the 212 built-in examples\n"
    .ascii "ID is the stable number 0..215 or an exact C export name.\n"
    .ascii "Try Lean216 100 1 0 1  or  Lean216 --list SignType\n"
.equ HELP_SIZE, .-help
pass: .ascii "PASS - 212 raw ABI examples, 1 filesystem and 3 empty-domain entries skipped.\n"
.equ PASS_SIZE, .-pass
bad_io: .ascii "File I/O error.\n"
.equ IO_SIZE, .-bad_io
too_big: .ascii "Batch limit is 1 MiB and 16384 calls.\n"
.equ BIG_SIZE, .-too_big
bad_input: .ascii "Invalid ID, argument count, decimal width or batch format. Try --info ID.\n"
.equ INPUT_SIZE, .-bad_input
zero: .ascii "IDs 204 and 205 require a nonzero first argument.\n"
.equ ZERO_SIZE, .-zero
external: .ascii "ID 3 requires a filesystem host. Run RootProbe separately.\n"
.equ EXTERNAL_SIZE, .-external
empty: .ascii "No valid input exists for this export. It cannot be called as a scalar.\n"
.equ EMPTY_SIZE, .-empty
unexpected: .ascii "A linked function failed its embedded example.\n"
.equ UNEXPECTED_SIZE, .-unexpected
no_match: .ascii "No matching export.\n"
.equ NONE_SIZE, .-no_match
opt_help:  .asciz "--help"
opt_list:  .asciz "--list"
opt_info:  .asciz "--info"
opt_test:  .asciz "--test"
opt_batch: .asciz "--batch"

# The include defines 216 fixed records at .Lrecords, then .Ldispatch in .text.
.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72                        # alignment, shadow and three stack args
    mov [rip+frame], rsp
    mov r15, [rip+out_base]
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+argc]
    call CommandLineToArgvW
    test rax, rax
    jz .Lusage
    mov [rip+argv], rax
    mov rbx, rax
    mov ebp, [rip+argc]
.else
.globl _start
_start:
    lea r15, [rip+output]
    mov ebp, [rsp]
    lea rbx, [rsp+8]
    mov [rip+frame], rsp
.endif
    cld
    xor r14d, r14d
    cmp ebp, 2
    jb .Lusage
    cmp ebp, 5
    ja .Lusage
    lea rdi, [rip+opt_help]
    call .Loption
    je .Lhelp
    lea rdi, [rip+opt_list]
    call .Loption
    je .Llist
    lea rdi, [rip+opt_info]
    call .Loption
    je .Linfo
    lea rdi, [rip+opt_test]
    call .Loption
    je .Ltest
    lea rdi, [rip+opt_batch]
    call .Loption
    je .Lbatch
    mov edx, 1
    jmp .Lconvert
.Linfo:
    cmp ebp, 3
    jne .Lusage
    mov r14d, 3
    mov edx, 2
.Lconvert:
    lea rdi, [rip+tokens]
    lea r8, [rip+words]
    xor r9d, r9d
1:  mov rsi, [rbx+rdx*8]
    mov [r8+r9*8], rdi
    call .Lcopy_arg
    inc r9d
    inc edx
    cmp edx, ebp
    jb 1b
    mov ebp, r9d
    jmp .Lresolve

# Copy one argument as ASCII, including its terminator.
.Lcopy_arg:
    mov ecx, 256
1:
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    cmp eax, 127
    ja .Linvalid
    stosb
    test al, al
    jz 2f
    dec ecx
    jnz 1b
    jmp .Linvalid
2:  ret

.Lrow:
    imul eax, r12d, ROW
    lea rdx, [rip+.Lrecords]
    lea r13, [rdx+rax]
    ret
.Llist:
    cmp ebp, 3
    ja .Lusage
    jne 1f
    lea rdi, [rip+tokens]
    mov rsi, [rbx+16]
    call .Lcopy_arg
1:  xor r12d, r12d
.Lscan:
    call .Lrow
    mov esi, [r13]
    add rsi, rdx
    mov rdi, rsi
.Lsubstring:
    lea r8, [rip+tokens]
    mov r9, rdi
1:  mov al, [r8]
    test al, al
    jz .Lfound
    mov cl, [r9]
    test cl, cl
    jz .Lnext
    cmp al, cl
    je 2f
    or al, 32
    or cl, 32
    cmp al, cl
    jne 3f
    sub al, 'a'
    cmp al, 25
    ja 3f
2:  inc r8
    inc r9
    jmp 1b
3:  inc rdi
    jmp .Lsubstring
.Lfound:
    call .Lcopy
.Lnext:
    inc r12d
    cmp r12d, 216
    jb .Lscan
    lea rax, [rip+output]
    cmp r15, rax
    je .Lnone
    jmp .Lresult

.Ltest:
    cmp ebp, 2
    jne .Lusage
    mov r14d, 1
    xor r12d, r12d
.Lexample:
    call .Lrow
    cmp byte ptr [r13+16], 2
    jae .Lstep
    mov qword ptr [rip+values], 7
    mov qword ptr [rip+values+8], 2
    mov qword ptr [rip+values+16], 3
    jmp .Lcall
.Lcompare:
    movzx edx, byte ptr [r13+17]
    cmp rax, rdx
    jne .Lunexpected
.Lstep:
    inc r12d
    cmp r12d, 216
    jb .Lexample
    lea r12, [rip+pass]
    mov r13d, PASS_SIZE
    xor r14d, r14d
    mov edi, 1
    jmp .Loutput

.Lbatch:
    cmp ebp, 3
    jne .Lusage
    mov r14d, 2
# Read a named file without modifying it. A final extra byte distinguishes
# a full buffer from an oversized file. Reads can complete in short pieces.
.ifdef WIN64
    mov rcx, [rbx+16]
    mov edx, 0x80000000
    mov r8d, 7
    xor r9d, r9d
    mov qword ptr [rsp+32], 3          # OPEN_EXISTING
    mov qword ptr [rsp+40], 128
    mov qword ptr [rsp+48], 0
    call CreateFileW
.else
    mov eax, 257                       # openat(AT_FDCWD, path, O_RDONLY)
    mov edi, -100
    mov rsi, [rbx+16]
    xor edx, edx
    xor r10d, r10d
    syscall
.endif
.ifdef WIN64
    cmp rax, -1
    je .Lio
.else
    test rax, rax
    js .Lio
.endif
    mov rbx, rax
    lea r12, [rip+file_bytes]
    mov r13, r12
    mov ebp, FILE_MAX+1
.Lread:
.ifdef WIN64
    mov rcx, rbx
    mov rdx, r13
    mov r8d, ebp
    lea r9, [rip+bytes_read]
    mov qword ptr [rsp+32], 0
    call ReadFile
    test eax, eax
    jz .Lio
    mov eax, [rip+bytes_read]
.else
    xor eax, eax
    mov rdi, rbx
    mov rsi, r13
    mov edx, ebp
    syscall
    cmp rax, -4
    je .Lread
.endif
    test rax, rax
    js .Lio
    jz .Lclose
    add r13, rax
    sub rbp, rax
    jnz .Lread
    jmp .Lsize
.Lclose:
.ifdef WIN64
    mov rcx, rbx
    call CloseHandle
    test eax, eax
    jz .Lio
.else
    mov eax, 3
    mov rdi, rbx
    syscall
    test rax, rax
    js .Lio
.endif
    mov [rip+eof], r13
    mov byte ptr [r13], 10
    lea rax, [r12+3]
    cmp rax, r13
    ja .Lbegin
    cmp word ptr [r12], 0xbbef
    jne .Lbegin
    cmp byte ptr [r12+2], 0xbf
    jne .Lbegin
    mov r12, rax
.Lbegin:
    mov [rip+cursor], r12
.Lline:
    mov rsi, [rip+cursor]
    cmp rsi, [rip+eof]
    jae .Llast
    xor ebp, ebp
    lea r8, [rip+words]
    xor edx, edx
.Lsplit:
    mov al, [rsi]
    cmp al, 10
    je .Lready
    cmp al, 13
    je .Lcr
    cmp al, 9
    je .Lspace
    cmp al, 32
    je .Lspace
    jb .Linvalid
    cmp al, 126
    ja .Linvalid
    test edx, edx
    jnz .Ladvance
    cmp ebp, 4
    jae .Linvalid
    mov [r8+rbp*8], rsi
    inc ebp
    mov edx, 1
.Ladvance:
    inc rsi
    jmp .Lsplit
.Lspace:
    mov byte ptr [rsi], 0
    xor edx, edx
    jmp .Ladvance
.Lcr:
    mov byte ptr [rsi], 0
    inc rsi
    cmp rsi, [rip+eof]
    jae .Linvalid
    cmp byte ptr [rsi], 10
    jne .Linvalid
.Lready:
    mov byte ptr [rsi], 0
    inc rsi
    mov [rip+cursor], rsi
    test ebp, ebp
    jz .Lline
    inc dword ptr [rip+batch_n]
    cmp dword ptr [rip+batch_n], LIMIT
    ja .Lsize
    jmp .Lresolve
.Llast:
    cmp dword ptr [rip+batch_n], 0
    je .Linvalid
    jmp .Lresult

# Command line and batch calls share the exact same parser.
.Lresolve:
    mov rsi, [rip+words]
    mov al, [rsi]
    sub al, '0'
    cmp al, 9
    ja .Lby_name
    call .Luint
    cmp rax, 215
    ja .Linvalid
    mov r12d, eax
    call .Lrow
    jmp .Lknown
.Lby_name:
    xor r12d, r12d
1:  call .Lrow
    mov esi, [r13+8]
    add rsi, rdx
    mov rdi, [rip+words]
2:  lodsb
    scasb
    jne 3f
    test al, al
    jnz 2b
    jmp .Lknown
3:  inc r12d
    cmp r12d, 216
    jb 1b
    jmp .Linvalid
.Lknown:
    cmp r14d, 3
    jne .Largs
    mov esi, [r13]
    add rsi, rdx
    call .Lcopy
    mov esi, [r13+4]
    add rsi, rdx
    call .Lcopy
    jmp .Lresult
.Largs:
    movzx eax, byte ptr [r13+16]
    cmp eax, 2
    je .Lexternal
    ja .Lempty
    dec ebp
    movzx eax, byte ptr [r13+12]
    cmp ebp, eax
    jne .Linvalid
    lea r10, [rip+words+8]
    lea r11, [rip+values]
    xor ebx, ebx
1:  cmp ebx, ebp
    je .Lcheck
    mov rsi, [r10+rbx*8]
    call .Luint
    movzx ecx, byte ptr [r13+rbx+13]
    cmp ecx, 64
    je 2f
    mov rdx, rax
    shr rdx, cl
    jnz .Linvalid
2:  mov [r11+rbx*8], rax
    inc ebx
    jmp 1b
.Lcheck:
    cmp byte ptr [r13+16], 1
    jne .Lcall
    cmp qword ptr [rip+values], 0
    je .Lzero
.Lcall:
.ifdef WIN64
    mov rcx, [rip+values]
    mov rdx, [rip+values+8]
    mov r8, [rip+values+16]
.else
    mov rdi, [rip+values]
    mov rsi, [rip+values+8]
    mov rdx, [rip+values+16]
.endif
    call .Ldispatch
    cmp r14d, 1
    je .Lcompare
    call .Lnumber
    mov byte ptr [r15], 10
    inc r15
    cmp r14d, 2
    je .Lline
    jmp .Lresult

# Validate the full unsigned decimal representation before narrowing it.
.Luint:
    cmp byte ptr [rsi], 0
    je .Linvalid
    xor eax, eax
    mov r9d, 10
1:  movzx ecx, byte ptr [rsi]
    test ecx, ecx
    jz 2f
    sub ecx, '0'
    cmp ecx, 9
    ja .Linvalid
    mul r9
    test rdx, rdx
    jnz .Linvalid
    add rax, rcx
    jc .Linvalid
    inc rsi
    jmp 1b
2:  ret

.Lnumber:
    lea rsi, [rip+digits+24]
    mov ecx, 10
1:  xor edx, edx
    div rcx
    add dl, 48
    dec rsi
    mov [rsi], dl
    test rax, rax
    jnz 1b
    lea rax, [rip+digits+24]
1:  mov dl, [rsi]
    inc rsi
    mov [r15], dl
    inc r15
    cmp rsi, rax
    jne 1b
    ret

.Lresult:
    xor r14d, r14d
    lea r12, [rip+output]
    mov r13, r15
    sub r13, r12
    mov edi, 1
    jmp .Loutput

.Loption:
    mov rsi, [rbx+8]
1:  movzx edx, byte ptr [rdi]
    inc rdi
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    cmp eax, edx
    jne 2f
    test eax, eax
    jnz 1b
2:  ret

.Lcopy:
    lodsb
    test al, al
    jz 1f
    mov [r15], al
    inc r15
    jmp .Lcopy
1:  ret
.Lhelp:
    cmp ebp, 2
    jne .Lusage
    lea r12, [rip+help]
    mov r13d, HELP_SIZE
    xor r14d, r14d
    mov edi, 1
    jmp .Loutput
.Lusage:
    lea r12, [rip+help]
    mov r13d, HELP_SIZE
    mov r14d, 2
    jmp .Lfailure
.Lio:
    lea r12, [rip+bad_io]
    mov r13d, IO_SIZE
    mov r14d, 3
    jmp .Lfailure
.Linvalid:
    lea r12, [rip+bad_input]
    mov r13d, INPUT_SIZE
    mov r14d, 4
    jmp .Lfailure
.Lsize:
    lea r12, [rip+too_big]
    mov r13d, BIG_SIZE
    mov r14d, 5
    jmp .Lfailure
.Lunexpected:
    lea r12, [rip+unexpected]
    mov r13d, UNEXPECTED_SIZE
    mov r14d, 6
    jmp .Lfailure
.Lzero:
    lea r12, [rip+zero]
    mov r13d, ZERO_SIZE
    mov r14d, 7
    jmp .Lfailure
.Lexternal:
    lea r12, [rip+external]
    mov r13d, EXTERNAL_SIZE
    mov r14d, 8
    jmp .Lfailure
.Lempty:
    lea r12, [rip+empty]
    mov r13d, EMPTY_SIZE
    mov r14d, 9
    jmp .Lfailure
.Lnone:
    lea r12, [rip+no_match]
    mov r13d, NONE_SIZE
    mov r14d, 10
.Lfailure:
    mov rsp, [rip+frame]
    mov edi, 2
.Loutput:
.ifdef WIN64
    mov ecx, -10
    sub ecx, edi
    call GetStdHandle
    mov rbx, rax
.Lwrite:
    mov rcx, rbx
    mov rdx, r12
    mov r8d, r13d
    lea r9, [rip+bytes_read]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz .Lerror
    mov eax, [rip+bytes_read]
.else
.Lwrite:
    mov eax, 1
    mov rsi, r12
    mov rdx, r13
    syscall
    cmp rax, -4
    je .Lwrite
.endif
    test rax, rax
    jle .Lerror
    add r12, rax
    sub r13, rax
    ja .Lwrite
    jz .Lexit
.Lerror:
    mov r14d, 3
.Lexit:
.ifdef WIN64
    mov rcx, [rip+argv]
    test rcx, rcx
    jz 1f
    call LocalFree
1:  mov ecx, r14d
    call ExitProcess
.else
    mov edi, r14d
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
.endif
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.include "Registry.inc"
