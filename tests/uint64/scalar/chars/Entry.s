# SPDX-License-Identifier: Apache-2.0
# Scan UTF-8 files with four separately compiled Mathlib predicates.
# All locations are 1-based scalar positions, not display-cell offsets.
# Defer output until validation of the entire input has succeeded.
.intel_syntax noprefix
.equ FILE_MAX, 8388608
.equ SHOW_MAX, 80
.equ OUT_MAX, 32768
.section .bss
.balign 16
file_bytes: .skip FILE_MAX+1
output:     .skip OUT_MAX
digits:     .skip 24
line_no:    .long 0
column_no:  .long 0
seen:       .long 0
missed:     .long 0
shown:      .long 0
is_text:    .long 0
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
    .ascii "MathChars  |  Mathlib UnicodeLinter character list\n"
    .ascii "  --text TEXT    show each character and its class\n"
    .ascii "  --file PATH    list exceptions in a UTF-8 file, up to 8 MiB\n"
    .ascii "  --all          reproduce the complete Lean table\n"
    .ascii "Locations are 1-based line and scalar column. At most 80 rows shown.\n"
    .ascii "Only the character list is checked. File BOM and CRLF are normalized.\n"
    .ascii "Exit 0 listed, 1 outside, 2 usage, 3 I/O, 4 invalid text, 5 size, 6 table.\n"
.equ HELP_SIZE, .-help
bad_io: .ascii "Cannot read the file.\n"
.equ IO_SIZE, .-bad_io
too_big: .ascii "File exceeds 8 MiB.\n"
.equ BIG_SIZE, .-too_big
bad_encoding: .ascii "Invalid Unicode input. No result produced.\n"
.equ BAD_SIZE, .-bad_encoding
bad_table: .ascii "Unexpected Mathlib predicate results.\n"
.equ TABLE_SIZE, .-bad_table
option_all:  .asciz "--all"
option_help: .asciz "--help"
option_text: .asciz "--text"
option_file: .asciz "--file"
hex_table:   .ascii "0123456789ABCDEF"
prefix:      .asciz " U+"
kind_space:  .asciz " whitespace\n"
kind_ascii:  .asciz " ascii\n"
kind_other:  .asciz " unicode\n"
kind_out:    .asciz " outside\n"
summary:     .asciz "characters "
part_ok:     .asciz "  listed "
part_out:    .asciz "  outside "
part_shown:  .asciz "  shown "
total:       .asciz "total "

.macro byteout c
    mov byte ptr [r15], \c
    inc r15
.endm
.macro putstr name
    lea rsi, [rip+\name]
    call .Lcopy
.endm
.macro field name
    mov eax, [rip+\name]
    call .Lnumber
.endm

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72                        # alignment, shadow and three stack args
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
.endif
    cmp ebp, 2
    jb .Lusage
    lea rdi, [rip+option_all]
    call .Loption
    je .Lall
    lea rdi, [rip+option_help]
    call .Loption
    je .Lhelp
    cmp ebp, 3
    jne .Lusage
    lea rdi, [rip+option_text]
    call .Loption
    je .Ltext
    lea rdi, [rip+option_file]
    call .Loption
    jne .Lusage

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
    lea rax, [r12+3]
    cmp rax, r13
    ja .Lbegin
    cmp word ptr [r12], 0xbbef
    jne .Lbegin
    cmp byte ptr [r12+2], 0xbf
    jne .Lbegin
    add r12, 3
    jmp .Lbegin
.Ltext:
    mov dword ptr [rip+is_text], 1
    mov r12, [rbx+16]
    mov r13, r12
1:
.ifdef WIN64
    cmp word ptr [r13], 0
    je .Lbegin
    add r13, 2
.else
    cmp byte ptr [r13], 0
    je .Lbegin
    inc r13
.endif
    jmp 1b
.Lbegin:
    mov dword ptr [rip+line_no], 1
    mov dword ptr [rip+column_no], 1
.Lnext:
    cmp r12, r13
    jae .Ldone
.ifdef WIN64
    cmp dword ptr [rip+is_text], 0
    je .Lutf8
    movzx r14d, word ptr [r12]
    add r12, 2
    lea eax, [r14-0xd800]
    cmp eax, 0x800
    jae .Lvisit
    cmp eax, 0x400
    jae .Linvalid
    cmp r12, r13
    jae .Linvalid
    movzx edx, word ptr [r12]
    add r12, 2
    sub edx, 0xdc00
    cmp edx, 0x400
    jae .Linvalid
    shl eax, 10
    lea r14d, [rax+rdx+0x10000]
    jmp .Lvisit
.endif
.Lutf8:
    movzx r14d, byte ptr [r12]
    inc r12
    cmp r14d, 128
    jae .Lmulti
    cmp r14d, 13
    jne .Lvisit
    cmp dword ptr [rip+is_text], 0
    jne .Lvisit
    cmp r12, r13
    jae .Lvisit
    cmp byte ptr [r12], 10
    jne .Lvisit
    inc r12
    mov r14d, 10
    jmp .Lvisit
.Lmulti:
    cmp r14d, 0xc2
    jb .Linvalid
    cmp r14d, 0xdf
    ja 1f
    and r14d, 31
    mov ecx, 1
    mov r8d, 128
    jmp .Ltrail
1:  cmp r14d, 0xef
    ja 2f
    and r14d, 15
    mov ecx, 2
    mov r8d, 0x800
    jmp .Ltrail
2:  cmp r14d, 0xf4
    ja .Linvalid
    and r14d, 7
    mov ecx, 3
    mov r8d, 0x10000
.Ltrail:
    cmp r12, r13
    jae .Linvalid
    movzx eax, byte ptr [r12]
    inc r12
    sub eax, 128
    cmp eax, 64
    jae .Linvalid
    shl r14d, 6
    or r14d, eax
    dec ecx
    jnz .Ltrail
    cmp r14d, r8d
    jb .Linvalid
    lea eax, [r14-0xd800]
    cmp eax, 0x800
    jb .Linvalid
    cmp r14d, 0x10ffff
    ja .Linvalid
.Lvisit:
    call .Llookup
    inc dword ptr [rip+seen]
    test ebx, ebx
    jnz 1f
    inc dword ptr [rip+missed]
    jmp .Lshow
1:  cmp dword ptr [rip+is_text], 0
    je .Ladvance
.Lshow:
    cmp dword ptr [rip+shown], SHOW_MAX
    jae .Ladvance
    inc dword ptr [rip+shown]
    field line_no
    byteout 58
    field column_no
    putstr prefix
    mov ecx, 12
    cmp r14d, 0xffff
    jbe .Lhex
    mov ecx, 16
    cmp r14d, 0xfffff
    jbe .Lhex
    mov ecx, 20
.Lhex:
    lea rsi, [rip+hex_table]
1:  mov eax, r14d
    shr eax, cl
    and eax, 15
    mov al, [rsi+rax]
    mov [r15], al
    inc r15
    sub ecx, 4
    jns 1b
    lea rsi, [rip+kind_out]
    test ebx, ebx
    jz 2f
    lea rsi, [rip+kind_space]
    test bl, 1
    jnz 2f
    lea rsi, [rip+kind_ascii]
    test bl, 2
    jnz 2f
    lea rsi, [rip+kind_other]
2:  call .Lcopy
.Ladvance:
    inc dword ptr [rip+column_no]
    cmp r14d, 10
    jne .Lnext
    inc dword ptr [rip+line_no]
    mov dword ptr [rip+column_no], 1
    jmp .Lnext
.Ldone:
    putstr summary
    field seen
    putstr part_ok
    mov eax, [rip+seen]
    sub eax, [rip+missed]
    call .Lnumber
    putstr part_out
    field missed
    putstr part_shown
    field shown
    byteout 10
    xor r14d, r14d
    cmp dword ptr [rip+missed], 0
    setne r14b
    jmp .Lresult

# One call to each predicate per Unicode scalar. Output only nonzero
# masks, in ascending order, followed by both counts just as in Oracle.lean.
.Lall:
    cmp ebp, 2
    jne .Lusage
    xor r14d, r14d
.Literate:
    cmp r14d, 0xd800
    jne 1f
    mov r14d, 0xe000
1:  call .Llookup
    inc dword ptr [rip+seen]
    test ebx, ebx
    jz 2f
    inc dword ptr [rip+shown]
    cmp dword ptr [rip+shown], 1461
    ja .Lunexpected
    mov eax, r14d
    call .Lnumber
    byteout 32
    mov eax, ebx
    call .Lnumber
    byteout 10
2:  inc r14d
    cmp r14d, 0x110000
    jb .Literate
    cmp dword ptr [rip+shown], 1461
    jne .Lunexpected
    putstr total
    field seen
    byteout 32
    field shown
    byteout 10
    xor r14d, r14d
.Lresult:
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

# R14 is a validated character. EBX is the final predicate mask.
.Llookup:
    sub rsp, 40
    xor ebx, ebx
.macro testbit symbol, shift
.ifdef WIN64
    mov ecx, r14d
.else
    mov edi, r14d
.endif
    call \symbol\()_lean_u64_eval
    cmp rax, 1
    ja .Lfailed
    shl eax, \shift
    or ebx, eax
.endm
    testbit Space, 0
    testbit Printable, 1
    testbit Ascii, 2
    testbit Allowed, 3
    cmp ebx, 13
    je 1f
    cmp ebx, 14
    je 1f
    cmp ebx, 8
    je 1f
    test ebx, ebx
    jnz .Lfailed
1:  add rsp, 40
    ret
.Lfailed:
    add rsp, 48
    jmp .Lunexpected

.Lcopy:
    lodsb
    test al, al
    jz 1f
    mov [r15], al
    inc r15
    jmp .Lcopy
1:  ret
.Lnumber:
    lea rsi, [rip+digits+16]
    mov ecx, 10
1:  xor edx, edx
    div ecx
    add dl, 48
    dec rsi
    mov [rsi], dl
    test eax, eax
    jnz 1b
    lea rax, [rip+digits+16]
2:  mov dl, [rsi]
    inc rsi
    mov [r15], dl
    inc r15
    cmp rsi, rax
    jne 2b
    ret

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
    lea r12, [rip+bad_encoding]
    mov r13d, BAD_SIZE
    mov r14d, 4
    jmp .Lfailure
.Lsize:
    lea r12, [rip+too_big]
    mov r13d, BIG_SIZE
    mov r14d, 5
    jmp .Lfailure
.Lunexpected:
    lea r12, [rip+bad_table]
    mov r13d, TABLE_SIZE
    mov r14d, 6
.Lfailure:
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
