# SPDX-License-Identifier: Apache-2.0
# Static Linux x86-64 frontend for the recovered source-to-archive build.
.intel_syntax noprefix
.ifdef PACK_FIXED
.include "lean4/pack-fixed-start.inc"
.else
.include "linux/elf-assemble.inc"
.endif
.include "lean4/pack-modules.inc"

.bss
.balign 8
pack_output: .skip 8
pack_source: .skip 4
pack_dest:   .skip 4

.section .rodata
pack_help:
.ifdef PACK_FIXED
.ifdef RELOC_TEXT
.ifdef PAYLOAD_TEXT
    .ascii "Usage: lean-fieldpack --export NATIVE NEW_SOURCES\n"
    .ascii "       lean-fieldpack --check SOURCES\n"
    .ascii "       lean-fieldpack SOURCES NEW_NATIVE\n"
    .ascii "       lean-fieldpack --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-fieldpack --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-fieldpack --check-images RUNTIME_IMAGES\n"
    .ascii "       lean-fieldpack --check-elan ELAN_IMAGES\n"
    .ascii "       lean-fieldpack --archive MEMBER_DIRECTORY NEW_DIRECTORY\n"
    .asciz "Trusted .field64 module kits. The host and target can differ.\n"
.else
    .ascii "Usage: lean-repack --export NATIVE NEW_SOURCES\n"
    .ascii "       lean-repack --check SOURCES\n"
    .ascii "       lean-repack SOURCES NEW_NATIVE\n"
    .ascii "       lean-repack --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-repack --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-repack --check-images RUNTIME_IMAGES\n"
    .ascii "       lean-repack --check-elan ELAN_IMAGES\n"
    .ascii "       lean-repack --archive MEMBER_DIRECTORY NEW_DIRECTORY\n"
    .asciz "Trusted .reloc64 module kits. The host and target can differ.\n"
.endif
.else
    .ascii "Usage: lean-fixed --export NATIVE NEW_SOURCES\n"
    .ascii "       lean-fixed --check SOURCES\n"
    .ascii "       lean-fixed SOURCES NEW_NATIVE\n"
    .ascii "       lean-fixed --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-fixed --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .asciz "Trusted .image64 module kits. The host and target can differ.\n"
.endif
pack_export: .asciz "--export"
.else
    .ascii "Usage: lean-pack SOURCE_DIRECTORY NEW_DIRECTORY\n"
    .ascii "       lean-pack --check SOURCE_DIRECTORY\n"
    .ascii "       lean-pack --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-pack --check-images RUNTIME_IMAGES\n"
    .ascii "       lean-pack --archive MEMBER_DIRECTORY NEW_DIRECTORY\n"
    .ascii "       lean-pack --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-pack --check-elan ELAN_IMAGES\n"
    .asciz "Only use trusted LeanAsm exports. See tools/PACK.md.\n"
.endif
pack_elan: .asciz "--elan"
pack_verify_elan: .asciz "--check-elan"
pack_images: .asciz "--images"
pack_archive: .asciz "--archive"
pack_verify_images: .asciz "--check-images"
pack_option: .asciz "--help"
pack_check:  .asciz "--check"

.text
.globl _start
_start:
    cld
    cmp qword ptr [rsp],4
    je .Lrp_args
    cmp qword ptr [rsp],3
    je .Lpk_args
    cmp qword ptr [rsp],2
    jne .Lpk_usage
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_option]
    mov ecx,7
    repe cmpsb
    jne .Lpk_usage
    lea rsi,[rip+pack_help]
    call .Lpk_say
    jmp .Lpk_done
.Lpk_usage:
    lea rsi,[rip+pack_help]
    jmp .Lpk_stop
.Lrp_args:
.ifdef PACK_FIXED
    mov rdi, [rsp+16]
    lea rsi, [rip+pack_export]
    mov ecx, 9
    repe cmpsb
    jne 9f
    mov dword ptr [rip+fx_export], 1
    xor eax, eax
    jmp 1f
9:
.endif
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_images]
    mov ecx,9
    repe cmpsb
    mov eax,1
    je 1f
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_archive]
    mov ecx,10
    repe cmpsb
    mov eax,2
    je 1f
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_elan]
    mov ecx,7
    repe cmpsb
    jne .Lpk_usage
    mov eax,3
1:  mov [rip+rp_mode],eax
    mov rdi,[rsp+32]
    cmp byte ptr [rdi],0
    je .Lpk_usage
    mov [rip+pack_output],rdi
    mov rdi,[rsp+24]
    jmp .Lpk_open_base
.Lpk_args:
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_verify_images]
    mov ecx,15
    repe cmpsb
    mov eax,1
    je 1f
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_verify_elan]
    mov ecx,13
    repe cmpsb
    jne .Lrp_normal
    mov eax,3
1:  mov dword ptr [rip+pk_check],1
    mov [rip+rp_mode],eax
    mov rdi,[rsp+24]
    jmp .Lpk_open_base
.Lrp_normal:
    mov rdi,[rsp+16]
    lea rsi,[rip+pack_check]
    mov ecx,8
    repe cmpsb
    mov rdi,[rsp+24]
    jne 1f
    mov dword ptr [rip+pk_check],1
    jmp 2f
1:  mov [rip+pack_output],rdi
    cmp byte ptr [rdi],0
    je .Lpk_usage
    mov rdi,[rsp+16]
2:
.Lpk_open_base:
    mov esi,0x90000                   # O_DIRECTORY | O_CLOEXEC
    xor edx,edx
    mov eax,2
    syscall
    test rax,rax
    js .Lpk_input
    mov [rip+pack_source],eax
    jmp .Lpk_build

# Only canonical relative paths. Keep the input and output directory
# descriptors separate and never follow a symlink for the final component.
.Lpk_read:
    mov [rip+pk_file],rdi
    sub rsp,176
    mov [rsp+144],rsi
    mov [rsp+152],rdx
    mov rsi,rdi
    mov edi,[rip+pack_source]
    mov edx,0xa0800                   # O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC
    xor r10d,r10d
    mov eax,257                       # openat
    syscall
    test rax,rax
    js .Lpk_input
    mov edi,eax
    mov rsi,rsp
    mov eax,5                         # fstat
    syscall
    test rax,rax
    js .Lpk_input
    mov eax,[rsp+24]
    and eax,0xf000
    cmp eax,0x8000
    jne .Lpk_input
    mov rdx,[rsp+48]
    test rdx,rdx
    jz .Lpk_input
    cmp rdx,[rsp+152]
    ja .Lpk_full
    mov rsi,[rsp+144]
1:  xor eax,eax
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle .Lpk_input
    add rsi,rax
    sub rdx,rax
    jnz 1b
    mov eax,3
    syscall
    mov rax,[rsp+48]
    add rsp,176
    ret

.Lpk_mkdir:
    mov [rip+pk_file],rdi
    cmp byte ptr [rdi],0
    jne 1f
    mov rdi,[rip+pack_output]
    mov esi,0x1c0                     # 0700
    mov eax,83
    syscall
    test rax,rax
    js .Lpk_output
    mov esi,0xb0000
    xor edx,edx
    mov eax,2
    syscall
    test rax,rax
    js .Lpk_output
    mov [rip+pack_dest],eax
    ret
1:  mov rsi,rdi
    mov edi,[rip+pack_dest]
    mov edx,0x1c0
    mov eax,258                       # mkdirat
    syscall
    test rax,rax
    js .Lpk_output
    ret
.Lpk_write:
    mov [rip+pk_file],rdi
    mov r8,rsi
    mov r9,rdx
    mov rsi,rdi
    mov edi,[rip+pack_dest]
    mov edx,0xa00c1                   # O_NOFOLLOW | O_CLOEXEC | O_EXCL | O_CREAT | O_WRONLY
    mov r10d,0x180                    # 0600
    mov eax,257
    syscall
    test rax,rax
    js .Lpk_output
    mov edi,eax
    mov rsi,r8
    mov rdx,r9
1:  mov eax,1
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle .Lpk_output
    add rsi,rax
    sub rdx,rax
    jnz 1b
    mov eax,3
    syscall
    test rax,rax
    js .Lpk_output
    ret

.Lpk_reserve:
    xor edi,edi
    mov esi,PK_AREA
    xor edx,edx                      # reserve the range without writable pages
    mov r10d,0x22                    # MAP_PRIVATE | MAP_ANONYMOUS
    mov r8,-1
    xor r9d,r9d
    mov eax,9
    syscall
    cmp rax,-4095
    jae .Lpk_full
    ret
.Lpk_commit:
    # Expose just the current member's pages. The last page of one member
    # can also contain the start of the next. Linux x86-64 uses 4 KiB pages.
    mov rax,rdi
    and eax,4095
    add rsi,rax
    and rdi,-4096
    mov edx,3                        # PROT_READ | PROT_WRITE
    mov eax,10                       # mprotect
    syscall
    test rax,rax
    js .Lpk_full
    ret

.Lpk_say:
    mov edi,1
    jmp .Lpk_print
.Lpk_stderr:
    mov edi,2
.Lpk_print:
    xor edx,edx
1:  cmp byte ptr [rsi+rdx],0
    je 2f
    inc edx
    jmp 1b
2:  mov eax,1
    syscall
    cmp rax,-4
    je 2b
    test rax,rax
    jle .Lca_ret
    add rsi,rax
    sub rdx,rax
    jnz 2b
    ret

.Lpk_stop:
    cld
    call .Lpk_stderr
    mov rsi,[rip+pk_file]
    test rsi,rsi
    jz 1f
    cmp byte ptr [rsi],0
    je 1f
    call .Lpk_stderr
    lea rsi,[rip+pk_nl]
    call .Lpk_stderr
1:  mov edi,1
    jmp .Lpk_exit
.Lpk_done:
    xor edi,edi
.Lpk_exit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
