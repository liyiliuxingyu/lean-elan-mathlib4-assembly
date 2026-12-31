# SPDX-License-Identifier: Apache-2.0
# Independent, read-only check for a published archive or unpacked assembly kit.
# SysV registers for the shared SHA-256 routine. All OS calls use the Win64 ABI.
.intel_syntax noprefix
.include "verify-catalog.inc"

.equ CAP, 2048
.equ MAX_LIST, 16777216
.equ SMALL, 524288
.section .rdata,"dr"
usage:
    .ascii "VerifyAssembly / Windows x64\r\n"
    .ascii "  VerifyAssembly.exe [--batch] FILE-OR-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --sources KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --programs KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --objects KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --lean KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --c KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --modules KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --libraries KIT-DIRECTORY\r\n"
    .ascii "  VerifyAssembly.exe [--batch] --sum FILE\r\n"
    .ascii "A directory must contain a supported release manifest.\r\n"
    .asciz "Extra files are ignored. Nothing is run, extracted or changed.\r\n"
opt_batch:    .asciz "--batch"
opt_sources:  .asciz "--sources"
opt_programs: .asciz "--programs"
opt_objects:  .asciz "--objects"
opt_lean:     .asciz "--lean"
opt_c:        .asciz "--c"
opt_modules:  .asciz "--modules"
opt_libs:     .asciz "--libraries"
# Length-prefixed suffixes for the two new filters.
module_ext:
    .byte 6
    .ascii ".olean"
    .byte 13
    .ascii ".olean.server"
    .byte 14
    .ascii ".olean.private"
    .byte 0
library_ext:
    .byte 2
    .ascii ".a"
    .byte 4
    .ascii ".lib"
    .byte 0
opt_sum:      .asciz "--sum"
opt_help:     .asciz "--help"
manifest_txt: .asciz "SHA256SUMS.txt"
manifest_raw: .asciz "SHA256SUMS"
lean_prefix:  .ascii "Lean-Rebuild/"
elan_prefix:  .ascii "Elan-Rebuild/"
digits:       .ascii "0123456789abcdef"
hash_prefix:  .asciz "SHA-256 "
message_read: .asciz "Reading file...\r\n"
message_kit:  .asciz "Recognized manifest for "
ok_zip:       .asciz "PASS - archive matches "
ok_files:     .asciz "PASS - manifest and listed files verified: "
ok_sources:   .asciz "PASS - assembly sources verified: "
ok_programs:  .asciz "PASS - EXE and DLL files verified: "
ok_objects:   .asciz "PASS - object files verified: "
ok_lean:      .asciz "PASS - Lean files verified: "
ok_c:         .asciz "PASS - C files verified: "
ok_modules:   .asciz "PASS - module files verified: "
ok_libs:      .asciz "PASS - library files verified: "
no_modules:   .asciz "FAIL - no module selection in this catalog entry.\r\n"
no_libs:      .asciz "FAIL - no library selection in this catalog entry.\r\n"
no_lean:      .asciz "FAIL - no Lean selection in this catalog entry.\r\n"
no_c:         .asciz "FAIL - no C selection in this catalog entry.\r\n"
no_objects:   .asciz "FAIL - no object selection in this catalog entry.\r\n"
no_sources:   .asciz "FAIL - no source selection in this catalog entry.\r\n"
no_programs:  .asciz "FAIL - no EXE/DLL selection in this catalog entry.\r\n"
progress:     .asciz "Checked "
unlisted:     .asciz "FAIL - unknown or changed archive. Use --sum for other files.\r\n"
wrong_list:   .asciz "FAIL - missing, changed or unrecognized manifest.\r\n"
wrong_input:  .asciz "FAIL - expected a readable regular file or local kit directory.\r\n"
bad_file:     .asciz "FAIL - missing, redirected or modified file: "
again:        .asciz "Press Enter to close.\r\n"
crlf:         .asciz "\r\n"

.bss
.balign 16
list_data: .skip MAX_LIST
small_data:.skip SMALL
path:      .skip CAP*2
resolved:  .skip CAP*2
fileinfo:  .skip 64
hash:      .skip 32
hex:       .skip 65
number:    .skip 24
keychar:   .skip 8
handle:    .skip 8
map:       .skip 8
view:      .skip 8
size:      .skip 8
filename:  .skip 8
member:    .skip 8
line_size: .skip 4
root_len:  .skip 4
read_count:.skip 4
written:   .skip 4
batch:     .skip 4
listing:   .skip 4
argc:      .skip 4
role:      .skip 4
source_n:  .skip 4
all_n:     .skip 4
count:     .skip 4
exit_code: .skip 4

.text
.macro say label
    lea rcx,[rip+\label]
    call .Lprint
.endm
.globl win_start
win_start:
    and rsp,-16
    sub rsp,96
    cld
    mov ecx,0x8003                       # no media error dialogs
    call SetErrorMode
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+argc]
    call CommandLineToArgvW
    test rax,rax
    jz .Lusage
    lea r12,[rax+8]
    mov ebx,[rip+argc]
    dec ebx
    jle .Lusage
    mov rcx,[r12]
    lea rdx,[rip+opt_batch]
    call .Lequal
    jne .Lmode
    mov dword ptr [rip+batch],1
    add r12,8
    dec ebx
    jle .Lusage
.Lmode:
    xor r15d,r15d                        # 0 full, 1 sources, 2 sum, 3 PE, 5 objects, 7 Lean, 9 C, 11 modules, 13 libraries
    cmp ebx,1
    jne .Loptions
    mov rcx,[r12]
    lea rdx,[rip+opt_help]
    call .Lequal
    jne .Ltarget
    say usage
    xor ecx,ecx
    call ExitProcess
.Loptions:
    cmp ebx,2
    jne .Lusage
    mov rcx,[r12]
    lea rdx,[rip+opt_sources]
    call .Lequal
    mov r15d,1
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_programs]
    call .Lequal
    mov r15d,3
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_objects]
    call .Lequal
    mov r15d,5
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_lean]
    call .Lequal
    mov r15d,7
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_c]
    call .Lequal
    mov r15d,9
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_modules]
    call .Lequal
    mov r15d,11
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_libs]
    call .Lequal
    mov r15d,13
    je 1f
    mov rcx,[r12]
    lea rdx,[rip+opt_sum]
    call .Lequal
    jne .Lusage
    mov r15d,2
1:  add r12,8
.Ltarget:
    mov r12,[r12]
    mov rcx,r12
    call GetFileAttributesW
    cmp eax,-1
    je .Linput_error
    test eax,1024
    jnz .Linput_error
    test eax,16
    jnz .Ldirectory
    test r15d,1
    jnz .Lusage
    say message_read
    mov rcx,r12
    xor edx,edx
    call .Lhash_file
    say hash_prefix
    say hex
    say crlf
    cmp r15d,2
    je .Lsuccess
    lea r14,[rip+archives]
    call .Lfind
    test r14,r14
    jz .Lunknown
    say ok_zip
    mov rcx,[r14+8]
    call .Lprint
    say crlf
    jmp .Lsuccess

# Open the directory without following a junction at the supplied name.
# Build all child paths from the physical DOS path returned by its handle.
.Ldirectory:
    cmp r15d,2
    je .Lusage
    mov rcx,r12
    mov edx,128
    mov r8d,7
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],0x02200000
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Linput_error
    mov r12,rax
    mov rcx,r12
    lea rdx,[rip+fileinfo]
    call GetFileInformationByHandle
    test eax,eax
    jz .Linput_error
    mov eax,[rip+fileinfo]
    and eax,0x410
    cmp eax,16
    jne .Linput_error
    mov rcx,r12
    lea rdx,[rip+path]
    mov r8d,CAP
    xor r9d,r9d
    call GetFinalPathNameByHandleW
    cmp eax,7
    jb .Linput_error
    cmp eax,CAP-520
    ja .Linput_error
    lea rdi,[rip+path]
    cmp dword ptr [rdi],0x005c005c
    jne .Linput_error
    cmp dword ptr [rdi+4],0x005c003f
    jne .Linput_error
    cmp dword ptr [rdi+10],0x005c003a
    jne .Linput_error
    cmp word ptr [rdi+rax*2-2],92
    je 1f
    mov word ptr [rdi+rax*2],92
    inc eax
1:  mov [rip+root_len],eax
    mov rcx,r12
    call CloseHandle
    mov dword ptr [rip+listing],1
    lea rsi,[rip+manifest_txt]
    call .Lappend
    lea rcx,[rip+path]
    call GetFileAttributesW
    cmp eax,-1
    jne .Lmanifest
    mov dword ptr [rip+listing],2
    lea rsi,[rip+manifest_raw]
    call .Lappend
.Lmanifest:
    lea rcx,[rip+path]
    mov edx,1
    call .Lhash_file
    lea r14,[rip+manifests]
    call .Lfind
    test r14,r14
    jz .Llist_error
    # Low byte names the manifest. Upper 24 bits pin the .o and .obj count.
    mov eax,[rip+listing]
    cmp al,[r14+28]
    jne .Llist_error
    cmp r15d,11
    jne 6f
    cmp dword ptr [r14+72],0
    je .Lno_modules
    jmp 1f
6:  cmp r15d,13
    jne 7f
    cmp dword ptr [r14+76],0
    je .Lno_libs
    jmp 1f
7:  cmp r15d,7
    jne 4f
    cmp dword ptr [r14+64],0
    je .Lno_lean
    jmp 1f
4:  cmp r15d,9
    jne 5f
    cmp dword ptr [r14+68],0
    je .Lno_c
    jmp 1f
5:  cmp r15d,5
    jne 2f
    cmp dword ptr [r14+28],256
    jb .Lno_objects
    jmp 1f
2:  cmp r15d,1
    jne 3f
    cmp dword ptr [r14+20],0
    je .Lno_sources
    jmp 1f
3:  cmp r15d,3
    jne 1f
    cmp dword ptr [r14+24],2
    jb .Lno_programs
1:  say message_kit
    mov rcx,[r14+8]
    call .Lprint
    say crlf
    lea r12,[rip+list_data]
    mov r13,[rip+size]
    add r13,r12

# R12 = first byte of the next record, R13 = end, R14 = pinned catalog row.
# No member name is consumed until the entire list has matched the catalog.
.Lline:
    cmp r12,r13
    je .Lend
    mov rcx,r13
    sub rcx,r12
    cmp rcx,68
    jb .Llist_error
    cmp word ptr [r12+64],0x2020
    jne .Llist_error
    lea rdi,[r12+66]
    mov [rip+member],rdi
    sub rcx,66
    mov al,10
    repne scasb
    jne .Llist_error
    mov rbp,rdi
    sub rdi,r12
    sub rdi,67
    cmp rdi,512
    ja .Llist_error
    test edi,edi
    jz .Llist_error
    mov [rip+line_size],edi
    inc dword ptr [rip+all_n]
    cmp edi,3
    jb .Lother
    cmp word ptr [rbp-3],0x732e          # .s
    jne .Lother
    # Bit 0 selects the older two-directory .s filter. Bits 1..31
    # hold the pinned number of executable and DLL entries.
    test byte ptr [r14+24],1
    jz .Lsource
    cmp edi,16
    jb .Lother
    lea rsi,[r12+66]
    lea rdi,[rip+lean_prefix]
    mov ecx,13
    repe cmpsb
    je .Lsource
    lea rsi,[r12+66]
    lea rdi,[rip+elan_prefix]
    mov ecx,13
    repe cmpsb
    jne .Lother
.Lsource:
    inc dword ptr [rip+source_n]
    cmp r15d,3
    jae .Lcontinue
    jmp .Lconvert
.Lobject:
    # RBP points past LF. Fold only the extension letters.
    cmp dword ptr [rip+line_size],3
    jb .Lcontinue
    movzx eax,word ptr [rbp-3]
    or eax,0x2000
    cmp eax,0x6f2e                       # .o
    je .Lconvert
    cmp dword ptr [rip+line_size],5
    jb .Lcontinue
    mov eax,[rbp-5]
    or eax,0x20202000
    cmp eax,0x6a626f2e                   # .obj
    je .Lconvert
    jmp .Lcontinue
.Lother:
    cmp r15d,11
    je .Lmodule_file
    cmp r15d,13
    je .Llibrary_file
    cmp r15d,7
    je .Llean_file
    cmp r15d,9
    je .Lc_file
    cmp r15d,5
    je .Lobject
    test r15d,r15d
    jz .Lconvert
    cmp r15d,3
    jne .Lcontinue
    cmp dword ptr [rip+line_size],5
    jb .Lcontinue
    # RBP points just after LF. Fold ASCII case on the three letters
    # only. The period must be present. Never execute the selected file.
    mov eax,[rbp-5]
    or eax,0x20202000
    cmp eax,0x6578652e                    # .exe
    je .Lconvert
    cmp eax,0x6c6c642e                    # .dll
    je .Lconvert
    jmp .Lcontinue
.Llibrary_file:
    lea rsi,[rip+library_ext]
    jmp .Lsuffix
.Lmodule_file:
    lea rsi,[rip+module_ext]
.Lsuffix:
    # Compare a complete suffix before the LF. Fold ASCII letters only.
    # A file must have at least one basename character before its extension.
    movzx ecx,byte ptr [rsi]
    inc rsi
    test ecx,ecx
    jz .Lcontinue
    cmp dword ptr [rip+line_size],ecx
    jbe .Lskip_suffix
    lea rdi,[rbp-1]
    sub rdi,rcx
    cmp byte ptr [rdi-1],'/'
    je .Lskip_suffix
.Lsuffix_char:
    mov al,[rdi]
    cmp byte ptr [rsi],'.'
    je 1f
    or al,32
1:  cmp al,[rsi]
    jne .Lskip_suffix
    inc rdi
    inc rsi
    dec ecx
    jnz .Lsuffix_char
    jmp .Lconvert
.Lskip_suffix:
    add rsi,rcx
    jmp .Lsuffix
.Llean_file:
    # RBP points past LF. Check the line length and a literal period.
    cmp dword ptr [rip+line_size],6
    jb .Lcontinue
    cmp byte ptr [rbp-6],'.'
    jne .Lcontinue
    mov eax,[rbp-5]
    or eax,0x20202020
    cmp eax,0x6e61656c                   # lean
    je .Lconvert
    jmp .Lcontinue
.Lc_file:
    cmp dword ptr [rip+line_size],3
    jb .Lcontinue
    movzx eax,word ptr [rbp-3]
    or eax,0x2000
    cmp eax,0x632e                       # .c
    jne .Lcontinue
.Lconvert:
    mov ecx,65001
    mov edx,8                            # MB_ERR_INVALID_CHARS
    lea r8,[r12+66]
    mov r9d,[rip+line_size]
    mov ebx,[rip+root_len]
    lea rdi,[rip+path]
    lea rdi,[rdi+rbx*2]
    mov [rsp+32],rdi
    mov qword ptr [rsp+40],512
    call MultiByteToWideChar
    test eax,eax
    jz .Llist_error
    mov word ptr [rdi+rax*2],0
    mov ecx,eax
1:  mov ax,[rdi]
    test ax,ax
    jz .Llist_error
    cmp ax,47
    jne 2f
    mov word ptr [rdi],92
2:  add rdi,2
    dec ecx
    jnz 1b
    lea rcx,[rip+path]
    mov edx,2
    call .Lhash_file
    mov rsi,r12
    lea rdi,[rip+hex]
    mov ecx,8
    repe cmpsq
    jne .Lmember_error
    inc dword ptr [rip+count]
    test dword ptr [rip+count],4095
    jnz .Lcontinue
    say progress
    call .Lcount
.Lcontinue:
    mov r12,rbp
    jmp .Lline
.Lend:
    mov eax,[rip+all_n]
    cmp eax,[r14+16]
    jne .Llist_error
    mov ecx,[rip+source_n]
    cmp ecx,[r14+20]
    jne .Llist_error
    test r15d,r15d
    jnz .Lend_sources
    cmp eax,[rip+count]
    jne .Llist_error
    say ok_files
    call .Lcount
    jmp .Lsuccess
.Lend_sources:
    cmp r15d,11
    jne 5f
    mov ecx,[r14+72]
    cmp ecx,[rip+count]
    jne .Llist_error
    say ok_modules
    call .Lcount
    jmp .Lsuccess
5:  cmp r15d,13
    jne 6f
    mov ecx,[r14+76]
    cmp ecx,[rip+count]
    jne .Llist_error
    say ok_libs
    call .Lcount
    jmp .Lsuccess
6:  cmp r15d,7
    jne 3f
    mov ecx,[r14+64]
    cmp ecx,[rip+count]
    jne .Llist_error
    say ok_lean
    call .Lcount
    jmp .Lsuccess
3:  cmp r15d,9
    jne 4f
    mov ecx,[r14+68]
    cmp ecx,[rip+count]
    jne .Llist_error
    say ok_c
    call .Lcount
    jmp .Lsuccess
4:  cmp r15d,5
    jne 2f
    mov ecx,[r14+28]
    shr ecx,8
    cmp ecx,[rip+count]
    jne .Llist_error
    say ok_objects
    call .Lcount
    jmp .Lsuccess
2:  cmp r15d,3
    jne 1f
    mov ecx,[r14+24]
    shr ecx,1
    cmp ecx,[rip+count]
    jne .Llist_error
    say ok_programs
    call .Lcount
    jmp .Lsuccess
1:  cmp ecx,[rip+count]
    jne .Llist_error
    say ok_sources
    call .Lcount
    jmp .Lsuccess

# RCX = UTF-16 path, EDX = regular input, manifest, or named member.
# Files are opened for reading with no write/delete sharing. Small reads
# bypass file mapping. A manifest stays in its own buffer while we check it.
.Lhash_file:
    sub rsp,72
    mov [rip+role],edx
    mov [rip+filename],rcx
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],0x08200000
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lread_error
    mov [rip+handle],rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lread_error
    mov rcx,[rip+handle]
    lea rdx,[rip+fileinfo]
    call GetFileInformationByHandle
    test eax,eax
    jz .Lread_error
    test dword ptr [rip+fileinfo],0x410
    jnz .Lread_error
    cmp dword ptr [rip+role],0
    je .Lget_size
    mov rcx,[rip+handle]
    lea rdx,[rip+resolved]
    mov r8d,CAP
    xor r9d,r9d
    call GetFinalPathNameByHandleW
    test eax,eax
    jz .Lread_error
    cmp eax,CAP
    jae .Lread_error
    lea ecx,[eax+1]
    lea rsi,[rip+resolved]
    mov rdi,[rip+filename]
    repe cmpsw
    jne .Lread_error
.Lget_size:
    mov rcx,[rip+handle]
    lea rdx,[rip+size]
    call GetFileSizeEx
    test eax,eax
    jz .Lread_error
    mov rax,[rip+size]
    test rax,rax
    js .Lread_error
    mov qword ptr [rip+map],0
    cmp dword ptr [rip+role],1
    jne .Lnormal
    cmp rax,MAX_LIST
    ja .Lread_error
    lea rdi,[rip+list_data]
    jmp .Lread
.Lnormal:
    cmp rax,SMALL
    ja .Llarge
    lea rdi,[rip+small_data]
.Lread:
    mov rcx,[rip+handle]
    mov rdx,rdi
    mov r8d,eax
    lea r9,[rip+read_count]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lread_error
    mov eax,[rip+read_count]
    cmp rax,[rip+size]
    jne .Lread_error
    jmp .Lcompute
.Llarge:
    mov rcx,[rip+handle]
    xor edx,edx
    mov r8d,2
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    mov qword ptr [rsp+40],0
    call CreateFileMappingW
    test rax,rax
    jz .Lread_error
    mov [rip+map],rax
    mov rcx,rax
    mov edx,4
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    call MapViewOfFile
    test rax,rax
    jz .Lread_error
    mov [rip+view],rax
    mov rdi,rax
.Lcompute:
    mov rsi,[rip+size]
    lea rdx,[rip+hash]
    call mathlib_sha256
    cmp qword ptr [rip+map],0
    je .Lclose
    mov rcx,[rip+view]
    call UnmapViewOfFile
    test eax,eax
    jz .Lread_error
    mov rcx,[rip+map]
    call CloseHandle
.Lclose:
    mov rcx,[rip+handle]
    call CloseHandle
    lea rsi,[rip+hash]
    lea rdi,[rip+hex]
    lea r8,[rip+digits]
    mov ecx,32
1:  movzx eax,byte ptr [rsi]
    inc rsi
    mov edx,eax
    shr eax,4
    and edx,15
    mov al,[r8+rax]
    mov dl,[r8+rdx]
    mov [rdi],al
    mov [rdi+1],dl
    add rdi,2
    dec ecx
    jnz 1b
    add rsp,72
    ret
.Lread_error:
    # Fatal exits go straight to the main error handler. Discard the return
    # address as well as this frame before calling any more Win64 functions.
    add rsp,80
    cmp dword ptr [rip+role],0
    je .Linput_error
    cmp dword ptr [rip+role],1
    je .Llist_error
    jmp .Lmember_error

# The two read-only tables have the same 64-byte records.
.Lfind:
    mov rax,[rip+size]
1:  cmp qword ptr [r14+8],0
    je 3f
    cmp [r14],rax
    jne 2f
    lea rdi,[r14+32]
    lea rsi,[rip+hash]
    mov ecx,4
    repe cmpsq
    je 4f
2:  add r14,80
    jmp 1b
3:  xor r14d,r14d
4:  ret
.Lappend:
    lea rdi,[rip+path]
    mov eax,[rip+root_len]
    lea rdi,[rdi+rax*2]
1:  movzx eax,byte ptr [rsi]
    inc rsi
    stosw
    test eax,eax
    jnz 1b
    ret
.Lequal:
    movzx eax,byte ptr [rdx]
    cmp [rcx],ax
    jne 1f
    test eax,eax
    je 1f
    add rcx,2
    inc rdx
    jmp .Lequal
1:  ret

.Lcount:
    mov eax,[rip+count]
    lea rdi,[rip+number+20]
    mov word ptr [rdi],0x0a0d
    mov r8d,10
1:  xor edx,edx
    div r8d
    add dl,48
    dec rdi
    mov [rdi],dl
    test eax,eax
    jnz 1b
    mov rcx,rdi
.Lprint:
    xor edx,edx
1:  cmp byte ptr [rcx+rdx],0
    je .Lwrite
    inc edx
    jmp 1b
.Lwrite:
    sub rsp,56
    mov [rsp+40],rcx
    mov [rsp+48],edx
    mov ecx,-11
    call GetStdHandle
    mov rcx,rax
    mov rdx,[rsp+40]
    mov r8d,[rsp+48]
    lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    add rsp,56
    ret

.Lusage:
    say usage
    mov dword ptr [rip+exit_code],2
    jmp .Lfinish
.Linput_error:
    say wrong_input
    jmp .Lfail
.Lno_modules:
    say no_modules
    jmp .Lfail
.Lno_libs:
    say no_libs
    jmp .Lfail
.Lno_lean:
    say no_lean
    jmp .Lfail
.Lno_c:
    say no_c
    jmp .Lfail
.Lno_objects:
    say no_objects
    jmp .Lfail
.Lno_sources:
    say no_sources
    jmp .Lfail
.Lno_programs:
    say no_programs
    jmp .Lfail
.Lunknown:
    say unlisted
    jmp .Lfail
.Llist_error:
    say wrong_list
    jmp .Lfail
.Lmember_error:
    say bad_file
    mov rcx,[rip+member]
    mov edx,[rip+line_size]
    call .Lwrite
    say crlf
.Lfail:
    mov dword ptr [rip+exit_code],1
    jmp .Lfinish
.Lsuccess:
    mov dword ptr [rip+exit_code],0
.Lfinish:
    cmp dword ptr [rip+batch],0
    jne .Lexit
    mov ecx,-10
    call GetStdHandle
    mov r12,rax
    mov rcx,rax
    lea rdx,[rip+written]
    call GetConsoleMode
    test eax,eax
    jz .Lexit
    say again
    mov rcx,r12
    lea rdx,[rip+keychar]
    mov r8d,1
    lea r9,[rip+read_count]
    mov qword ptr [rsp+32],0
    call ReadConsoleW
.Lexit:
    mov ecx,[rip+exit_code]
    call ExitProcess
