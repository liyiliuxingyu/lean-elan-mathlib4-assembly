# SPDX-License-Identifier: Apache-2.0
# AMD64 COFF with a Microsoft x64 export, .pdata and .xdata.
.equ HEADER_SIZE,140
.section .rodata
.Lhdr:
    .short 0x8664,3                 # AMD64, three sections
    .long 0,0,3                     # timestamp, symbols offset (filled), count
    .short 0,0
    .ascii ".text\0\0\0"
    .long 0,0,0,140,0,0
    .short 0,0
    .long 0x60500020                # executable, read, aligned to 16
    .ascii ".xdata\0\0"
    .long 0,0,12,0,0,0
    .short 0,0
    .long 0x40300040
    .ascii ".pdata\0\0"
    .long 0,0,12,0,0,0
    .short 3,0
    .long 0x40300040
.if (.-.Lhdr) != 140
    .error "bad COFF section table"
.endif
.Ltail:
    # Same prologue as the .seh_proc export in uint64-compiler.s:
    # push rdi, push rsi, sub rsp,40. Three two-byte unwind codes.
    .byte 1,6,3,0, 6,0x42, 2,0x60, 1,0x70, 0,0
    .long 0,0,0                    # begin, end, xdata section offset
    .long 0,0
    .short 3                       # IMAGE_REL_AMD64_ADDR32NB
    .long 4,0
    .short 3
    .long 8,1
    .short 3
.Lsymbols:
    .ascii ".text\0\0\0"
    .long 0
    .short 1,0
    .byte 3,0
    .ascii ".xdata\0\0"
    .long 0
    .short 2,0
    .byte 3,0
    .long 0,4
.Leval_offset:
    .long 0
    .short 1,0x20
    .byte 2,0
.Lstrings:
    .long .Ltail_end-.Lstrings
    .asciz "lean_u64_eval"
.Ltail_end:

.text
.Lpart_export_last:
    mov eax, [rip+.Lobj_size]
    mov [rip+.Lobj_wrapper], eax
native_fragment wrapper
    push rdi
    push rsi
    sub rsp, 40
    mov rdi, rcx
    mov rsi, rdx
    mov rdx, r8
    mov rcx, r9
9:
native_fragment win_fifth
    mov r8, [rsp+96]
9:
native_fragment win_sixth
    mov r9, [rsp+104]
9:
native_fragment finish
    add rsp, 40
    pop rsi
    pop rdi
    ret
9:
.Lpart_win_call:
    mov dword ptr [rip+.Lobj_call], 1
    ret

.Lformat_image:
    lea rdi, [rip+.Lobj_buffer]
    lea rsi, [rip+.Lhdr]
    mov ecx, 140
    rep movsb
    mov edx, [rip+.Lobj_size]
    add rdi, rdx
    lea ecx, [rdx+15]
    and ecx, -16
    mov ebx, ecx
    sub ecx, edx
    mov al, 0x90
    rep stosb
    lea rsi, [rip+.Ltail]
    mov ecx, .Ltail_end-.Ltail
    mov r8, rdi
    rep movsb
    mov eax, [rip+.Lobj_wrapper]
    mov [r8+12], eax
    mov [r8+16], edx
    mov [r8+(.Leval_offset-.Ltail)], eax
    lea rsi, [rip+.Lobj_buffer]
    mov [rsi+36], ebx             # size of .text
    add ebx, 140
    mov [rsi+80], ebx             # raw .xdata offset
    add ebx, 12
    mov [rsi+120], ebx            # raw .pdata offset
    add ebx, 12
    mov [rsi+124], ebx            # .pdata relocations
    add ebx, 30
    mov [rsi+8], ebx              # symbol table
    sub rdi, rsi
    mov r14, rdi
    ret

.Lcheck_stdout:
    mov eax, 0x505
    syscall
    ret
