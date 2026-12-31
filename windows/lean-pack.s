# SPDX-License-Identifier: Apache-2.0
# Build an indexed AMD64 COFF library straight from a recovered source tree.
# Only Win32 file, memory and command-line functions are imported.
.intel_syntax noprefix
.ifdef PACK_FIXED
.equ LEANASM_COFF,1
.include "lean4/pack-fixed-start.inc"
.else
.include "windows/coff-assemble.inc"
.endif
.include "lean4/pack-modules.inc"

.bss
.balign 8
pack_input:   .skip 8
pack_output:  .skip 8
pack_argc:    .skip 4
pack_count:   .skip 4
pack_path:    .skip 65536

.section .rdata,"dr"
pack_help:
.ifdef PACK_FIXED
.ifdef RELOC_TEXT
.ifdef PAYLOAD_TEXT
    .ascii "Usage: lean-fieldpack.exe --export NATIVE NEW_SOURCES\n"
    .ascii "       lean-fieldpack.exe --check SOURCES\n"
    .ascii "       lean-fieldpack.exe SOURCES NEW_NATIVE\n"
    .ascii "       lean-fieldpack.exe --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-fieldpack.exe --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-fieldpack.exe --check-images RUNTIME_IMAGES\n"
    .ascii "       lean-fieldpack.exe --check-elan ELAN_IMAGES\n"
    .ascii "       lean-fieldpack.exe --archive MEMBER_DIRECTORY NEW_DIRECTORY\n"
    .asciz "Trusted .field64 module kits. The host and target can differ.\n"
.else
    .ascii "Usage: lean-repack.exe --export NATIVE NEW_SOURCES\n"
    .ascii "       lean-repack.exe --check SOURCES\n"
    .ascii "       lean-repack.exe SOURCES NEW_NATIVE\n"
    .ascii "       lean-repack.exe --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-repack.exe --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-repack.exe --check-images RUNTIME_IMAGES\n"
    .ascii "       lean-repack.exe --check-elan ELAN_IMAGES\n"
    .ascii "       lean-repack.exe --archive MEMBER_DIRECTORY NEW_DIRECTORY\n"
    .asciz "Trusted .reloc64 module kits. The host and target can differ.\n"
.endif
.else
    .ascii "Usage: lean-fixed.exe --export NATIVE NEW_SOURCES\n"
    .ascii "       lean-fixed.exe --check SOURCES\n"
    .ascii "       lean-fixed.exe SOURCES NEW_NATIVE\n"
    .ascii "       lean-fixed.exe --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-fixed.exe --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .asciz "Trusted .image64 module kits. The host and target can differ.\n"
.endif
pack_export: .short 45,45,101,120,112,111,114,116,0
.else
    .ascii "Usage: lean-pack.exe SOURCE_DIRECTORY NEW_DIRECTORY\n"
    .ascii "       lean-pack.exe --check SOURCE_DIRECTORY\n"
    .ascii "       lean-pack.exe --images RUNTIME_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-pack.exe --check-images RUNTIME_IMAGES\n"
    .ascii "       lean-pack.exe --archive MEMBER_DIRECTORY NEW_DIRECTORY\n"
    .ascii "       lean-pack.exe --elan ELAN_IMAGES NEW_DIRECTORY\n"
    .ascii "       lean-pack.exe --check-elan ELAN_IMAGES\n"
    .asciz "Only use trusted LeanAsm exports. See tools/PACK.md.\n"
.endif
pack_elan: .short 45,45,101,108,97,110,0
pack_verify_elan: .short 45,45,99,104,101,99,107,45,101,108,97,110,0
pack_images: .short 45,45,105,109,97,103,101,115,0
pack_archive: .short 45,45,97,114,99,104,105,118,101,0
pack_verify_images: .short 45,45,99,104,101,99,107,45,105,109,97,103,101,115,0
pack_check:    .short 45,45,99,104,101,99,107,0
pack_option:   .short 45,45,104,101,108,112,0

.text
.globl win_start
win_start:
    and rsp,-16
    sub rsp,64
    cld
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+pack_argc]
    call CommandLineToArgvW
    test rax,rax
    jz .Lpk_usage
    mov rbx,rax
    cmp dword ptr [rip+pack_argc],4
    je .Lrp_args
    cmp dword ptr [rip+pack_argc],3
    je .Lpk_args
    cmp dword ptr [rip+pack_argc],2
    jne .Lpk_usage
    mov rdi,[rbx+8]
    lea rsi,[rip+pack_option]
    mov ecx,7
    repe cmpsw
    jne .Lpk_usage
    lea rsi,[rip+pack_help]
    call .Lpk_say
    jmp .Lpk_done
.Lpk_usage:
    lea rsi,[rip+pack_help]
    jmp .Lpk_stop
.Lrp_args:
.ifdef PACK_FIXED
    mov rdi, [rbx+8]
    lea rsi, [rip+pack_export]
    mov ecx, 9
    repe cmpsw
    jne 9f
    mov dword ptr [rip+fx_export], 1
    xor eax, eax
    jmp 1f
9:
.endif
    mov rdi,[rbx+8]
    lea rsi,[rip+pack_images]
    mov ecx,9
    repe cmpsw
    mov eax,1
    je 1f
    mov rdi,[rbx+8]
    lea rsi,[rip+pack_archive]
    mov ecx,10
    repe cmpsw
    mov eax,2
    je 1f
    mov rdi,[rbx+8]
    lea rsi,[rip+pack_elan]
    mov ecx,7
    repe cmpsw
    jne .Lpk_usage
    mov eax,3
1:  mov [rip+rp_mode],eax
    mov rax,[rbx+24]
    cmp word ptr [rax],0
    je .Lpk_usage
    mov [rip+pack_output],rax
    mov rax,[rbx+16]
    mov [rip+pack_input],rax
    jmp .Lpk_build
.Lpk_args:
    mov rdi,[rbx+8]
    lea rsi,[rip+pack_verify_images]
    mov ecx,15
    repe cmpsw
    mov eax,1
    je 1f
    mov rdi,[rbx+8]
    lea rsi,[rip+pack_verify_elan]
    mov ecx,13
    repe cmpsw
    jne .Lrp_normal
    mov eax,3
1:  mov dword ptr [rip+pk_check],1
    mov [rip+rp_mode],eax
    mov rax,[rbx+16]
    mov [rip+pack_input],rax
    jmp .Lpk_build
.Lrp_normal:
    mov rdi,[rbx+8]
    cmp word ptr [rdi],0
    je .Lpk_usage
    lea rsi,[rip+pack_check]
    mov ecx,8
    repe cmpsw
    mov rax,[rbx+16]
    jne 1f
    mov dword ptr [rip+pk_check],1
    jmp 2f
1:  mov [rip+pack_output],rax
    mov rax,[rbx+8]
2:  mov [rip+pack_input],rax
    jmp .Lpk_build

# Preserve the caller's wide base path. Relative names come exclusively
# from the ASCII constants and the checked grammar in pack-manifest.inc.
.Lpk_path:
    mov r10,[rip+pack_input]
    jmp .Lpk_join
.Lpk_destination:
    mov r10,[rip+pack_output]
.Lpk_join:
    mov [rip+pk_file],rdi
    lea rcx,[rip+pack_path]
    xor r8d,r8d
1:  cmp r8d,32400
    jae .Lpk_full
    mov ax,[r10+r8*2]
    test ax,ax
    jz 2f
    mov [rcx+r8*2],ax
    inc r8d
    jmp 1b
2:  test r8d,r8d
    jz .Lpk_usage
    cmp byte ptr [rdi],0
    je 5f
    cmp word ptr [rcx+r8*2-2],92
    je 3f
    cmp word ptr [rcx+r8*2-2],47
    je 3f
    mov word ptr [rcx+r8*2],92
    inc r8d
3:  movzx eax,byte ptr [rdi]
    inc rdi
    test eax,eax
    jz 5f
    cmp eax,47
    jne 4f
    mov eax,92
4:  mov [rcx+r8*2],ax
    inc r8d
    jmp 3b
5:  mov word ptr [rcx+r8*2],0
    ret

.Lpk_read:
    sub rsp,88
    mov [rsp+64],rsi
    mov [rsp+72],rdx
    call .Lpk_path
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lpk_input
    mov [rsp+56],rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lpk_input
    mov rcx,[rsp+56]
    lea rdx,[rsp+80]
    call GetFileSizeEx
    test eax,eax
    jz .Lpk_input
    mov r8,[rsp+80]
    test r8,r8
    jz .Lpk_input
    cmp r8,[rsp+72]
    ja .Lpk_full
    mov rcx,[rsp+56]
    mov rdx,[rsp+64]
    lea r9,[rip+pack_count]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lpk_input
    mov rcx,[rsp+56]
    call CloseHandle
    mov eax,[rip+pack_count]
    cmp rax,[rsp+80]
    jne .Lpk_input
    add rsp,88
    ret

.Lpk_mkdir:
    sub rsp,40
    call .Lpk_destination
    xor edx,edx
    call CreateDirectoryW
    test eax,eax
    jz .Lpk_output
    add rsp,40
    ret

.Lpk_write:
    sub rsp,88
    mov [rsp+64],rsi
    mov [rsp+72],rdx
    call .Lpk_destination
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1            # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lpk_output
    mov [rsp+56],rax
1:  mov rcx,[rsp+56]
    mov rdx,[rsp+64]
    mov r8d,4194304
    cmp [rsp+72],r8
    cmovb r8,[rsp+72]
    lea r9,[rip+pack_count]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Lpk_output
    mov eax,[rip+pack_count]
    test eax,eax
    jz .Lpk_output
    add [rsp+64],rax
    sub [rsp+72],rax
    jb .Lpk_output
    jne 1b
    mov rcx,[rsp+56]
    call CloseHandle
    test eax,eax
    jz .Lpk_output
    add rsp,88
    ret

.Lpk_reserve:
    xor ecx,ecx
    mov edx,PK_AREA
    mov r8d,0x2000
    jmp .Lpk_virtual
.Lpk_commit:
    mov rcx,rdi
    mov rdx,rsi
    mov r8d,0x1000
.Lpk_virtual:
    sub rsp,40
    mov r9d,4
    call VirtualAlloc
    test rax,rax
    jz .Lpk_full
    add rsp,40
    ret

.Lpk_say:
    mov ecx,-11
    jmp .Lpk_print
.Lpk_stderr:
    mov ecx,-12
.Lpk_print:
    sub rsp,56
    call GetStdHandle
    mov rcx,rax
    mov rdx,rsi
    xor r8d,r8d
1:  cmp byte ptr [rsi+r8],0
    je 2f
    inc r8d
    jmp 1b
2:  lea r9,[rip+pack_count]
    mov qword ptr [rsp+32],0
    call WriteFile
    add rsp,56
    ret

.Lpk_stop:
    cld
    and rsp,-16
    sub rsp,48
    call .Lpk_stderr
    mov rsi,[rip+pk_file]
    test rsi,rsi
    jz 1f
    cmp byte ptr [rsi],0
    je 1f
    call .Lpk_stderr
    lea rsi,[rip+pk_nl]
    call .Lpk_stderr
1:  mov ecx,1
    call ExitProcess
.Lpk_done:
    xor ecx,ecx
    call ExitProcess
