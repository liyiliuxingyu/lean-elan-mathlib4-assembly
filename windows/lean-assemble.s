# SPDX-License-Identifier: Apache-2.0
# Assemble one trusted, canonical Intel source produced by lean-object.
# No CRT, LLVM, subprocess or execution of the input. File paths use UTF-16.
.intel_syntax noprefix
.ifndef LEANASM_ELF_TOOLS
.include "windows/coff-assemble.inc"
.include "lean4/image-build.inc"
.endif

.bss
.balign 8
asm_target:   .skip 8
asm_size:     .skip 8
asm_argc:     .skip 4
asm_check:    .skip 4
asm_image:    .skip 4
written:      .skip 4
asm_line:     .skip 16
.ifndef LEANASM_ELF_TOOLS
asm_expected: .skip 8
asm_digest:   .skip 32
.endif

.section .rdata,"dr"
.ifndef LEANASM_ELF_TOOLS
asm_help:
    .ascii "Usage: lean-assemble.exe INPUT.s NEW.o\r\n"
    .ascii "       lean-assemble.exe --check INPUT.s ORIGINAL.o\r\n"
    .ascii "       lean-assemble.exe --expect SHA256 INPUT.s NEW.o\r\n"
    .ascii "Use 64 lowercase hex digits. Check exact bytes before creating NEW.o.\r\n"
    .asciz "Trusted lean-object source only. Image mode compares every byte.\r\n"
asm_expect:   .short 45,45,101,120,112,101,99,116,0
asm_hex:      .ascii "0123456789abcdef"
asm_mismatch: .asciz "MISMATCH: expected SHA-256 is invalid or the assembled bytes differ.\r\n"
asm_img_ok:   .asciz "Wrote x64 object image.\r\n"
asm_img_eq:   .asciz "MATCH: identical object image.\r\n"
asm_img_diff: .asciz "MISMATCH: object image differs from the reference.\r\n"
.endif
asm_option:   .short 45,45,104,101,108,112,0
asm_compare:  .short 45,45,99,104,101,99,107,0
.ifndef LEANASM_ELF_TOOLS
asm_written:  .asciz "Wrote AMD64 COFF. Timestamp zero.\r\n"
asm_match:    .asciz "MATCH: identical except for any COFF timestamp.\r\n"
asm_diff:     .asciz "MISMATCH: assembled COFF differs from the reference.\r\n"
.endif
asm_invalid:  .asciz "Unsupported lean-object source or unresolved fixup near line "
asm_read:     .asciz "Cannot read this input. Use a nonempty file up to 128 MiB.\r\n"
asm_create:   .asciz "Cannot create a new output file. Existing files are never replaced.\r\n"
asm_write:    .asciz "Write failed. Discard the incomplete output.\r\n"
asm_full:     .asciz "Assembler limit exceeded or out of memory.\r\n"

.text
.globl win_start
win_start:
    and rsp,-16
    sub rsp,64
    cld
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+asm_argc]
    call CommandLineToArgvW
    test rax,rax
    jz .Lusage
    mov ecx,[rip+asm_argc]
    cmp ecx,3
    je .Largs
    cmp ecx,4
    je .Lcheck
.ifndef LEANASM_ELF_TOOLS
    cmp ecx,5
    je .Lexpect
.endif
    cmp ecx,2
    jne .Lusage
    mov rdi,[rax+8]
    lea rsi,[rip+asm_option]
    mov ecx,7
    repe cmpsw
    lea rsi,[rip+asm_help]
    je .Lprint_ok
.Lusage:
    lea rsi,[rip+asm_help]
    jmp .Lerror
.ifndef LEANASM_ELF_TOOLS
.Lexpect:
    mov rdi,[rax+8]
    lea rsi,[rip+asm_expect]
    mov ecx,9
    repe cmpsw
    jne .Lusage
    mov rdx,[rax+16]
    mov [rip+asm_expected],rdx
    add rax,16
    jmp .Largs
.endif
.Lcheck:
    mov rdi,[rax+8]
    lea rsi,[rip+asm_compare]
    mov ecx,8
    repe cmpsw
.ifdef LEANASM_ELF_TOOLS
    jne .Lelf_option
.else
    jne .Lusage
.endif
    mov dword ptr [rip+asm_check],1
.Lgot_option:
    add rax,8
.Largs:
    mov rcx,[rax+8]
    mov rdx,[rax+16]
    mov [rip+asm_target],rdx
    call .Lread_file
.ifdef LEANASM_ELF_TOOLS
    cmp dword ptr [rip+elf_decode],0
    jne .Lelf_decode
.endif
    # Normalize CRLF and an optional UTF-8 BOM in our private copy.
    mov r12,rax
    mov rsi,rax
    mov rdi,rax
    lea r8,[rax+rdx]
    cmp edx,3
    jb .Lnormalize
    cmp word ptr [rsi],0xbbef
    jne .Lnormalize
    cmp byte ptr [rsi+2],0xbf
    jne .Lnormalize
    add rsi,3
.Lnormalize:
    cmp rsi,r8
    jae .Lassemble
    lodsb
    cmp al,13
    jne 1f
    cmp rsi,r8
    jae 1f
    cmp byte ptr [rsi],10
    je .Lnormalize
1:  stosb
    jmp .Lnormalize
.Lassemble:
    sub rdi,r12
    mov r13,rdi
    lea r15,[rdi+rdi+65536]
    cmp r15,CA_MAX_INPUT
    jbe 1f
    mov r15d,CA_MAX_INPUT
1:  mov rdx,r15
    call .Lalloc
    mov r14,rax
    mov rdi,r12
    mov rsi,r13
    mov rdx,rax
    mov rcx,r15
.ifdef LEANASM_ELF_TOOLS
    call lean_asm_elf_x64
.else
    cmp rsi,8
    jb 2f
    movabs rax,0x34366567616d692e     # .image64
    cmp [rdi],rax
    jne 2f
    mov dword ptr [rip+asm_image],1
    call lean_asm_image_build
    jmp 3f
2:  call lean_asm_coff_x64
3:
.endif
    cmp rax,-2
    je .Lfull
    test rax,rax
    jle .Linvalid
.Lwrite_result:
    mov r15,rax
.ifndef LEANASM_ELF_TOOLS
    cmp qword ptr [rip+asm_expected],0
    je .Ldigest_done
    # Digest the complete output buffer, including any COFF timestamp.
    # Compare one UTF-16 code unit at a time. A shorter argument ends
    # with a NUL, which cannot match an expected hex digit.
    mov rdi,r14
    mov rsi,r15
    lea rdx,[rip+asm_digest]
    call mathlib_sha256
    lea rsi,[rip+asm_digest]
    mov rdi,[rip+asm_expected]
    lea r8,[rip+asm_hex]
    mov ecx,32
.Ldigest_next:
    movzx eax,byte ptr [rsi]
    inc rsi
    mov edx,eax
    shr eax,4
    and edx,15
    movzx eax,byte ptr [r8+rax]
    cmp ax,[rdi]
    jne .Ldigest_fail
    movzx eax,byte ptr [r8+rdx]
    cmp ax,[rdi+2]
    jne .Ldigest_fail
    add rdi,4
    dec ecx
    jnz .Ldigest_next
    cmp word ptr [rdi],0
    je .Ldigest_done
.Ldigest_fail:
    lea rsi,[rip+asm_mismatch]
    jmp .Lerror
.Ldigest_done:
.endif
    mov rcx,[rip+asm_target]
    cmp dword ptr [rip+asm_check],0
    jne .Lverify

    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1            # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    lea rsi,[rip+asm_create]
    cmp rax,-1
    je .Lerror
    mov rbx,rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lerror
    mov rcx,rbx
    mov rdx,r14
    mov r8d,r15d
    lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    lea rsi,[rip+asm_write]
    test eax,eax
    jz .Lerror
    cmp [rip+written],r15d
    jne .Lerror
    mov rcx,rbx
    call CloseHandle
    test eax,eax
    jz .Lerror
.ifdef LEANASM_ELF_TOOLS
    cmp dword ptr [rip+elf_decode],0
    jne .Lelf_wrote
.else
    lea rsi,[rip+asm_img_ok]
    cmp dword ptr [rip+asm_image],0
    jne .Lprint_ok
.endif
    lea rsi,[rip+asm_written]
    jmp .Lprint_ok

.Lverify:
    call .Lread_file
    cmp rdx,r15
    jne .Ldifferent
.ifndef LEANASM_ELF_TOOLS
    cmp dword ptr [rip+asm_image],0
    jne 1f
    mov dword ptr [rax+4],0             # only the in-memory reference copy
1:
.endif
    mov rsi,rax
    mov rdi,r14
    mov rcx,r15
    repe cmpsb
    jne .Ldifferent
.ifndef LEANASM_ELF_TOOLS
    lea rsi,[rip+asm_img_eq]
    cmp dword ptr [rip+asm_image],0
    jne .Lprint_ok
.endif
    lea rsi,[rip+asm_match]
    jmp .Lprint_ok
.Ldifferent:
.ifndef LEANASM_ELF_TOOLS
    lea rsi,[rip+asm_img_diff]
    cmp dword ptr [rip+asm_image],0
    jne .Lerror
.endif
    lea rsi,[rip+asm_diff]
    jmp .Lerror

.Linvalid:
    lea rsi,[rip+asm_invalid]
    mov ecx,-12
    call .Lsay
    mov eax,[rip+lean_asm_error_line]
    lea rsi,[rip+asm_line+13]
    mov word ptr [rsi],0x0a0d
    mov ecx,10
1:  xor edx,edx
    div ecx
    add dl,48
    dec rsi
    mov [rsi],dl
    test eax,eax
    jnz 1b
    jmp .Lerror
.Lfull:
    lea rsi,[rip+asm_full]
    jmp .Lerror
.Lbad_read:
    lea rsi,[rip+asm_read]
    jmp .Lerror

# RCX = input path. Return RAX buffer, RDX length. Preserves R12-R15.
.Lread_file:
    sub rsp,56
    call .Lopen_read
    mov rcx,rbx
    lea rdx,[rip+asm_size]
    call GetFileSizeEx
    test eax,eax
    jz .Lbad_read
    mov rdx,[rip+asm_size]
    test rdx,rdx
    jz .Lbad_read
    cmp rdx,CA_MAX_INPUT
    ja .Lbad_read
    call .Lalloc
    mov rbp,rax
    mov rcx,rbx
    mov rdx,rax
    mov r8d,[rip+asm_size]
    lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lbad_read
    mov rcx,rbx
    call CloseHandle
    mov edx,[rip+written]
    cmp rdx,[rip+asm_size]
    jne .Lbad_read
    mov rax,rbp
    add rsp,56
    ret

.Lalloc:
    sub rsp,40
    xor ecx,ecx
    mov r8d,0x3000
    mov r9d,4
    call VirtualAlloc
    test rax,rax
    jz .Lfull
    add rsp,40
    ret

.Lprint_ok:
    mov ecx,-11
    call .Lsay
    xor ecx,ecx
    call ExitProcess

.Lerror:
    and rsp,-16
    sub rsp,32
    mov ecx,-12
    call .Lsay
    mov ecx,1
    call ExitProcess

.Lsay:
    sub rsp,56
    call GetStdHandle
    mov rcx,rax
    mov rdx,rsi
    xor r8d,r8d
1:  cmp byte ptr [rsi+r8],0
    je 2f
    inc r8d
    jmp 1b
2:  lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    add rsp,56
    ret

.Lopen_read:
    sub rsp,56
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lbad_read
    mov rbx,rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lbad_read
    mov rax,rbx
    add rsp,56
    ret
