# SPDX-License-Identifier: Apache-2.0
# Reusable x86-64 CLI. CRT-free hosts in both ABIs.
# An encoder defines describe_tool and compiler_state before including
# this file. Parsing, decode and generation consume a bounded item.
# The two host variants each support both target ABIs.
.intel_syntax noprefix
.ifdef FLOW_ENTRY
.equ FILE_MAX, 8388608
.equ ITEM_MAX, 262144
.equ OUTPUT_MAX, 33554432
.equ NAME_SLOTS, 192
.else
.ifdef MODULE_INIT
.equ FILE_MAX, 8388608
.equ ITEM_MAX, 8388608
.equ OUTPUT_MAX, 16777216
.else
.equ FILE_MAX, 4194304
.equ ITEM_MAX, 65536
.equ OUTPUT_MAX, 8388608
.endif
.endif
.equ NAME_MAX, 2047
.equ ARG_MAXIMUM, 64
.equ FRAME, 568
.section .bss
.balign 16
file_bytes:   .skip FILE_MAX+1
output:       .skip OUTPUT_MAX
item:         .skip ITEM_MAX+64
state:
symbol:       .skip NAME_MAX+1
callee:       .skip NAME_MAX+1
.ifdef FLOW_ENTRY
names:        .skip NAME_SLOTS*16
.else
names:        .skip (ARG_MAXIMUM+32)*16
.endif
compiler_state
fixups:       .skip (ARG_MAXIMUM+1)*4
nargs:        .long 0
nvars:        .long 0
nout:         .long 0
symbol_size:  .long 0
callee_size:  .long 0
str_size:     .long 0
string_pool:  .skip 4224
target:       .long 0
code_size:    .long 0
text_size:    .long 0
object_size:  .long 0
is_text:      .long 0
.ifdef FLOW_ENTRY
flow_buffers
end_state:
.else
.ifdef MODULE_INIT
end_state:
# Module initializers include large dependency lists. Variable payloads
# are filled exactly up to their own size on every successful conversion.
module_buffers
.else
code:         .skip 4096
assembly:     .skip 65536
object:       .skip 16384
end_state:
.endif
.endif
.balign 8
saved:        .quad 0
outfile:      .quad 0
cursor:       .quad 0
endpoint:     .quad 0
item_size:    .long 0
total:        .long 0
mode:         .long 0
wanted:       .long 0
bytes_read:   .long 0
.ifdef WIN64
argc:         .long 0
.balign 8
argv:         .quad 0
.data
.balign 8
out_base:     .quad output
.section .rdata,"dr"
.else
.section .rodata
.endif
help:
    describe_tool
    .ascii "  --coff | --elf         FUNCTION.c  NEW.o\n"
    .ascii "  --asm-coff | --asm-elf FUNCTION.c  NEW.s\n"
    .ascii "  --recover              FILE.o      NEW.s\n"
    .ascii "  --assemble             FILE.s      NEW.o\n"
    .ascii "  --pick INDEX           LIBRARY.bin NEW.c   (zero-based)\n"
    .ascii "One generated LEAN_EXPORT definition. Canonical objects and source only.\n"
.ifdef MODULE_INIT
    .ascii "Expects a trusted generated initializer and matching Lean runtime.\n"
.else
    .ascii "Expects trusted Lean-generated C with a pointer-only target ABI.\n"
.endif
    .ascii "Link to the correct target module and compatible Lean runtime.\n"
    .ascii "Also --batch-OPTION with little-endian u32 sizes, max 512 records.\n"
.ifdef MODULE_INIT
    .ascii "Max 8 MiB per input, 9216 dependency calls. Output must be new.\n"
.else
.ifdef FLOW_ENTRY
    .ascii "Max 256 KiB per item, 8 MiB per input. Output must be new.\n"
.else
    .ascii "Max 64 KiB per item, 4 MiB per input. Output must be new.\n"
.endif
.endif
    .ascii "Exit 0 success, 2 usage, 3 I/O, 4 unsupported or malformed, 5 too large.\n"
.equ HELP_SIZE, .-help
bad_io: .ascii "File I/O error. Use a new output path.\n"
.equ IO_SIZE, .-bad_io
too_big: .ascii "Input or output exceeds a size limit.\n"
.equ BIG_SIZE, .-too_big
bad_encoding: .ascii "Unsupported or malformed input.\n"
.equ BAD_SIZE, .-bad_encoding
option_help: .asciz "--help"
option_pick: .asciz "--pick"
option0: .asciz "--coff"
option1: .asciz "--elf"
option2: .asciz "--asm-coff"
option3: .asciz "--asm-elf"
option4: .asciz "--recover"
option5: .asciz "--assemble"
option8: .asciz "--batch-coff"
option9: .asciz "--batch-elf"
option10: .asciz "--batch-asm-coff"
option11: .asciz "--batch-asm-elf"
option12: .asciz "--batch-recover"
option13: .asciz "--batch-assemble"

.macro choose label, value
    lea rdi, [rip+\label]
    call .Loption
    mov dword ptr [rip+mode], \value
    je .Lchosen
.endm

.text
.ifdef WIN64
.globl win_start
win_start:
    sub rsp, 72                        # alignment, shadow and three stack args
    mov r15, [rip+out_base]
    mov [rip+saved], rsp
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
    mov [rip+saved], rsp
    mov ebp, [rsp]
    lea rbx, [rsp+8]
.endif
    cmp ebp, 2
    jb .Lusage
    lea rdi, [rip+option_help]
    call .Loption
    je .Lhelp
    lea rdi, [rip+option_pick]
    call .Loption
    jne .Lother
    cmp ebp, 5
    jne .Lusage
    mov rsi, [rbx+16]
    xor ecx, ecx
    xor edx, edx
1:
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    test eax, eax
    jz 2f
    sub eax, 48
    cmp eax, 9
    ja .Lusage
    inc ecx
    cmp ecx, 5
    ja .Lusage
    imul edx, edx, 10
    add edx, eax
    cmp edx, 65535
    ja .Lusage
    jmp 1b
2:  test ecx, ecx
    jz .Lusage
    inc edx
    mov [rip+wanted], edx
    mov dword ptr [rip+mode], 14
    mov rax, [rbx+32]
    mov [rip+outfile], rax
    add rbx, 8
    jmp .Lfile
.Lother:
    choose option0,0
    choose option1,1
    choose option2,2
    choose option3,3
    choose option4,4
    choose option5,5
    choose option8,8
    choose option9,9
    choose option10,10
    choose option11,11
    choose option12,12
    choose option13,13
    jmp .Lusage
.Lchosen:
    cmp ebp, 4
    jne .Lusage
    mov rax, [rbx+24]
    mov [rip+outfile], rax
.Lfile:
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


    mov [rip+cursor], r12
    mov [rip+endpoint], r13
.Litem:
    mov rsi, [rip+cursor]
    mov rcx, [rip+endpoint]
    sub rcx, rsi
    jbe .Linvalid
    test dword ptr [rip+mode], 8
    jz 1f
    cmp rcx, 4
    jbe .Linvalid
    sub ecx, 4
    lodsd
    cmp eax, ecx
    ja .Linvalid
    mov ecx, eax
1:  test ecx, ecx
    jz .Linvalid
    cmp ecx, ITEM_MAX
    ja .Lsize
    inc dword ptr [rip+total]
    cmp dword ptr [rip+mode], 14
    je .Lpick
    cmp dword ptr [rip+total], 512
    ja .Lsize
    mov [rip+item_size], ecx
    lea rdi, [rip+item]
    rep movsb
    mov [rip+cursor], rsi
    mov r13, rdi
    xor eax, eax
    mov ecx, 64
    rep stosb
    lea rdi, [rip+state]
    mov ecx, end_state-state
    rep stosb
    lea rsi, [rip+item]
    mov eax, [rip+mode]
    and eax, 7
    cmp eax, 4
    jae .Ldecode
    and eax, 1
    mov [rip+target], eax
    call .Lparse_c
    jmp .Lmaterialize
.Lpick:
    # Skip opaque frames, validate the selected definition and require
    # complete framing of the library before opening an output file.
    mov eax, [rip+total]
    cmp eax, 65536
    ja .Lsize
    lea rdx, [rsi+rcx]
    mov [rip+cursor], rdx
    cmp eax, [rip+wanted]
    jne .Lnext_frame
    mov [rip+item_size], ecx
    lea rdi, [rip+item]
    rep movsb
    mov r13, rdi
    lea rsi, [rip+item]
    call .Lparse_c
    mov ecx, [rip+item_size]
    mov rdi, r15
    lea rsi, [rip+item]
    rep movsb
    mov r15, rdi
    jmp .Lnext_frame
.Ldecode:
    call .Ldecode_input
.Lmaterialize:
    call .Lgenerate
    call .Lwrite_object
    # A decoder only accepts the full canonical object or source. No
    # unrelated bytes, extra sections, symbols or padding can be hidden.
    mov eax, [rip+mode]
    and eax, 7
    cmp eax, 4
    jb .Lresult
    je 1f
    lea rsi, [rip+assembly]
    mov ecx, [rip+text_size]
    jmp 2f
1:  lea rsi, [rip+object]
    mov ecx, [rip+object_size]
2:  cmp ecx, [rip+item_size]
    jne .Linvalid
    lea rdi, [rip+item]
    repe cmpsb
    jne .Linvalid
.Lresult:
    lea rsi, [rip+object]
    mov ecx, [rip+object_size]
    cmp eax, 2
    jb 1f
    cmp eax, 5
    je 1f
    lea rsi, [rip+assembly]
    mov ecx, [rip+text_size]
1:  lea rdi, [rip+output+OUTPUT_MAX]
    sub rdi, r15
    lea edx, [rcx+4]
    cmp rdi, rdx
    jb .Lsize
    mov rdi, r15
    test dword ptr [rip+mode], 8
    jz 2f
    mov eax, ecx
    stosd
2:  rep movsb
    mov r15, rdi
.Lnext_frame:
    mov rax, [rip+cursor]
    cmp rax, [rip+endpoint]
    jb .Litem
    jne .Linvalid
    lea r12, [rip+output]
    mov r13, r15
    sub r13, r12
    jz .Linvalid
    xor r14d, r14d
.ifdef WIN64
    mov rcx, [rip+outfile]
    mov edx, 0x40000000
    xor r8d, r8d
    xor r9d, r9d
    mov qword ptr [rsp+32], 1          # CREATE_NEW
    mov qword ptr [rsp+40], 128
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lio
    mov rbx, rax
.else
    mov eax, 257
    mov edi, -100
    mov rsi, [rip+outfile]
    mov edx, 193                       # O_WRONLY | O_CREAT | O_EXCL
    mov r10d, 420                      # 0644
    syscall
    test rax, rax
    js .Lio
    mov rdi, rax
.endif
    mov ebp, 1
    jmp .Lwrite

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
    mov rsp, [rip+saved]
    lea r12, [rip+bad_encoding]
    mov r13d, BAD_SIZE
    mov r14d, 4
    jmp .Lfailure
.Lsize:
    mov rsp, [rip+saved]
    lea r12, [rip+too_big]
    mov r13d, BIG_SIZE
    mov r14d, 5
    jmp .Lfailure
.Lfailure:
    mov edi, 2
.Loutput:
    xor ebp, ebp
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
    jne .Lerror
    test ebp, ebp
    jz .Lexit
.ifdef WIN64
    mov rcx, rbx
    call CloseHandle
    test eax, eax
    jnz .Lexit
.else
    mov eax, 3
    syscall
    test rax, rax
    jz .Lexit
.endif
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
