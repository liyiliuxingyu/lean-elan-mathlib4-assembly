# SPDX-License-Identifier: Apache-2.0
# Pinned foreign-call subset. Emit ordinary x86-64 GAS source and
# relocatable COFF or ELF, including the unresolved runtime entry.
# Always validate the full C module before creating any output file.
.intel_syntax noprefix
.equ FILE_MAX, 1048576
.equ NAME_MAX, 255
.equ PATH_SLOT, 15490
.section .bss
.balign 16
file_bytes:  .skip FILE_MAX+1
output:      .skip 2048
query:       .skip NAME_MAX+1
scratch:     .skip 32
path:        .skip 8
outfile:     .quad 0
mode:        .long 0
query_size:  .long 0
bytes_read:  .long 0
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
    .ascii "Usage: lean-c-extern --asm-coff|--asm-elf NAME MODULE.c\n"
    .ascii "       lean-c-extern --coff|--elf NAME MODULE.c NEW.o\n"
    .ascii "       lean-c-extern --recover FILE.o NEW.s\n"
    .ascii "       lean-c-extern --assemble FILE.s NEW.o\n"
    .ascii "Only the exact emitted layouts and validated path substitutions are accepted.\n"
    .ascii "For --asm or --object select the native target. Requires a named input.\n"
    .ascii "Runtime calls remain unresolved. No standalone --program mode.\n"
    .ascii "Exit 0 success, 2 usage, 3 I/O, 4 unsupported, 5 input too large.\n"
.equ HELP_SIZE, .-help
bad_io: .ascii "File I/O error. Use a new output path.\n"
.equ IO_SIZE, .-bad_io
too_big: .ascii "Input exceeds 1 MiB.\n"
.equ BIG_SIZE, .-too_big
bad_encoding: .ascii "Unsupported C module, name, object, assembly, or string slot.\n"
.equ BAD_SIZE, .-bad_encoding
option_help: .asciz "--help"
as_coff: .asciz "--asm-coff"
as_elf: .asciz "--asm-elf"
bin_coff: .asciz "--coff"
bin_elf: .asciz "--elf"
recover: .asciz "--recover"
assemble: .asciz "--assemble"
as_host: .asciz "--asm"
bin_host: .asciz "--object"

.include "lean4/c-extern-layout.inc"

.Ldigest0:
    .byte 0x26,0x15,0x14,0x03,0xfe,0xdb,0x50,0x7e
    .byte 0x11,0x16,0x9a,0xab,0x14,0x46,0x0d,0xb7
    .byte 0x5d,0x1a,0x21,0x3a,0x13,0x40,0xa2,0xfc
    .byte 0x50,0x72,0xfe,0x76,0x8b,0xca,0x05,0x2a
ext_unit 0,lp_mathlib_Cache_IO_isMathlibRoot,l_System_FilePath_pathExists,1,564627

.Ldigest1:
    .byte 0xc0,0x0d,0x9c,0xe0,0xfb,0x70,0x38,0xdb
    .byte 0x4e,0xd4,0x95,0x69,0x54,0x6b,0x94,0x6d
    .byte 0x8b,0x50,0x72,0x3d,0x0d,0x75,0x7c,0x93
    .byte 0xbb,0x3b,0xbe,0x9b,0xd8,0xb8,0x0a,0x80
ext_unit 1,lp_mathlib_CategoryTheory_functorOfIsEmpty___at___00CategoryTheory_equivalenceOfIsEmpty___at___00CategoryTheory_emptyEquivalence_spec__0_spec__0___redArg___lam__0,lean_internal_panic_unreachable,0,66024

.Ldigest2:
    .byte 0x66,0xb7,0xb9,0x09,0x13,0xa0,0xbb,0x4d
    .byte 0x65,0xd9,0xd3,0x88,0xd4,0x84,0x22,0x5e
    .byte 0x14,0x09,0x3e,0x47,0x10,0xe3,0x93,0x45
    .byte 0xb6,0x3d,0x1d,0x65,0x0d,0xb9,0x4f,0x84
ext_unit 2,lp_mathlib_instSemigroupPEmpty___lam__0,lean_internal_panic_unreachable,0,8199

.Ldigest3:
    .byte 0x25,0x02,0x9f,0xa7,0x5d,0x17,0x8d,0xbb
    .byte 0x55,0xa1,0xe4,0x53,0x8f,0xff,0xa5,0x04
    .byte 0x50,0x3e,0x75,0x0a,0xfd,0x97,0xab,0x0a
    .byte 0x57,0x9f,0x8f,0xf5,0x9c,0x1f,0x4e,0x30
ext_unit 3,lp_batteries_Fin_decodeEmpty___redArg,lean_internal_panic_unreachable,0,68325

.balign 4
.Ltable:
    .long .Lrecord0-.Ltable,.Lrecord1-.Ltable,.Lrecord2-.Ltable,.Lrecord3-.Ltable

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
    lea rdi, [rip+option_help]
    call .Loption
    je .Lhelp
    choose recover,6
    choose assemble,4
    choose as_coff,0
    choose as_elf,1
    choose bin_coff,2
    choose bin_elf,3
.ifdef WIN64
    choose as_host,0
    choose bin_host,2
.else
    choose as_host,1
    choose bin_host,3
.endif
    jmp .Lusage
.Lchosen:
    cmp dword ptr [rip+mode], 4
    jb .Lcompile
    cmp ebp, 4
    jne .Lusage
    mov rax, [rbx+24]
    mov [rip+outfile], rax
    jmp .Lfile
.Lcompile:
    cmp dword ptr [rip+mode], 2
    jae 1f
    cmp ebp, 4
    jne .Lusage
    jmp 2f
1:  cmp ebp, 5
    jne .Lusage
    mov rax, [rbx+32]
    mov [rip+outfile], rax
2:

1:  mov rsi, [rbx+16]
    lea rdi, [rip+query]
    xor ecx, ecx
2:
.ifdef WIN64
    movzx eax, word ptr [rsi]
    add rsi, 2
.else
    movzx eax, byte ptr [rsi]
    inc rsi
.endif
    test eax, eax
    jz 3f
    cmp eax, 0x7f
    jae .Lusage
    cmp ecx, NAME_MAX
    jae .Lusage
    mov [rdi+rcx], al
    inc ecx
    jmp 2b
3:  test ecx, ecx
    jz .Lusage
    mov [rip+query_size], ecx
    add rbx, 8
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

    cmp dword ptr [rip+mode], 4
    jae .Lconvert
# Find the pinned name, comparing the entire length.
    xor r8d, r8d
    lea r9, [rip+.Ltable]
.Lmatch:
    movsxd r14, dword ptr [r9+r8*4]
    add r14, r9
    mov ecx, [r14+8]
    cmp ecx, [rip+query_size]
    jne 1f
    lea rsi, [rip+query]
    movsxd rdi, dword ptr [r14+4]
    add rdi, r14
    repe cmpsb
    je .Lnormalize
1:  inc r8d
    cmp r8d, 4
    jb .Lmatch
    jmp .Linvalid

# In-place normalization can only shorten the source.
.Lnormalize:
    mov rax, r13
    sub rax, r12
    cmp eax, [r14]
    jb .Linvalid
    mov rdi, r12
    mov rsi, r12
    cmp word ptr [rsi], 0xbbef
    jne 1f
    cmp byte ptr [rsi+2], 0xbf
    jne 1f
    add rsi, 3
1:  lodsb
    test al, al
    jz .Linvalid
    cmp al, 13
    jne 2f
    cmp rsi, r13
    jae .Linvalid
    lodsb
    cmp al, 10
    jne .Linvalid
2:  stosb
    cmp rsi, r13
    jb 1b
    sub rdi, r12
    cmp edi, [r14]
    jne .Linvalid
    test r8d, r8d
    jnz .Lcheck
    lea rdi, [r12+PATH_SLOT]
    call .Lpath
    jc .Linvalid
    xor eax, eax
    mov ecx, 7
    rep stosb
.Lcheck:
    mov rdi, r12
    mov esi, [r14]
    lea rdx, [rip+scratch]
    call mathlib_sha256
    movsxd rdi, dword ptr [r14+12]
    add rdi, r14
    lea rsi, [rip+scratch]
    mov ecx, 32
    repe cmpsb
    jne .Linvalid

    jmp .Lemit

# These are intentionally exact inverses for the selected objects.
# Match the entire source or object, including every symbol, padding
# byte and relocation. Only the seven literal path bytes may differ.
.Lconvert:
    sub r13, r12
    lea r9, [rip+.Ltable]
    xor r11d, r11d
.Lnext_record:
    mov eax, r11d
    shr eax, 1
    movsxd r14, dword ptr [r9+rax*4]
    add r14, r9
    mov r8d, [rip+mode]
    and r8d, 2
    mov eax, r11d
    and eax, 1
    or r8d, eax
    lea eax, [r8+r8*2]
    lea rdx, [r14+rax*4+16]
    cmp r13d, [rdx+4]
    jne .Ltry_next
    movsxd rsi, dword ptr [rdx]
    add rsi, r14
    mov rdi, r12
    mov ecx, [rdx+8]
    test ecx, ecx
    jz 1f
    lea eax, [rcx+7]
    cmp eax, r13d
    ja .Linvalid
    repe cmpsb
    jne .Ltry_next
    mov rbx, rdi
    add rdi, 7
    add rsi, 7
1:  mov rcx, r12
    add rcx, r13
    sub rcx, rdi
    repe cmpsb
    jne .Ltry_next
    cmp dword ptr [rdx+8], 0
    je 2f
    mov rdi, rbx
    call .Lpath
    jc .Linvalid
2:  xor r8d, 2
    mov [rip+mode], r8d
    jmp .Lemit
.Ltry_next:
    inc r11d
    cmp r11d, 8
    jb .Lnext_record
    jmp .Linvalid

.Lpath:
    # Only the seven characters of a local, literal file name may change.
    # Restrict it to ASCII letters, digits, hyphens and underscores.
    lea r10, [rip+path]
    xor ecx, ecx
1:  mov al, [rdi+rcx]
    mov [r10+rcx], al
    cmp al, 45
    je 2f
    cmp al, 95
    je 2f
    mov dl, al
    sub dl, 48
    cmp dl, 9
    jbe 2f
    or al, 32
    sub al, 97
    cmp al, 25
    ja 3f
2:  inc ecx
    cmp ecx, 7
    jb 1b
    clc
    ret
3:  stc
    ret

# Select and materialize the bounded object or source. Slots and
# relocation targets are entirely determined by the compiler.
.Lemit:
    mov eax, [rip+mode]
    lea eax, [rax+rax*2]
    lea rdx, [r14+rax*4+16]
    movsxd rsi, dword ptr [rdx]
    add rsi, r14
    mov r13d, [rdx+4]
    cmp r13d, 2048
    ja .Linvalid
    lea r12, [rip+output]
    mov rdi, r12
    mov ecx, r13d
    rep movsb
    mov eax, [rdx+8]
    test eax, eax
    jz 1f
    lea ecx, [rax+7]
    cmp ecx, r13d
    ja .Linvalid
    lea rdi, [r12+rax]
    lea rsi, [rip+path]
    mov ecx, 7
    rep movsb
1:  xor r14d, r14d
    mov edi, 1
    cmp qword ptr [rip+outfile], 0
    je .Loutput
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
    lea r12, [rip+bad_encoding]
    mov r13d, BAD_SIZE
    mov r14d, 4
    jmp .Lfailure
.Lsize:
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
