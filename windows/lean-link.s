# SPDX-License-Identifier: Apache-2.0
# Small AMD64 PE linker for the assembly tools shipped with this project.
# A process links one ordered list of trusted, local COFF objects. No CRT,
# import libraries, executable templates or subprocesses are needed.
.intel_syntax noprefix
.set MAX_INPUT,   8*1024*1024
.set MAX_OUTPUT,  8*1024*1024
.ifdef LIBRARY_LINK
.ifndef SCALAR_LINK
.error "LIBRARY_LINK requires SCALAR_LINK"
.endif
.set MAX_SECTIONS,1024
.else
.set MAX_SECTIONS,512
.endif
.set MAX_SYMBOLS, 16384
# The default record remains 128 bytes. Long mode holds 4031 bytes
# plus a terminating zero, then the same 64 bytes of internal fields.
.ifdef WIDE_SYMBOLS
.set SYM_SHIFT, 12
.else
.set SYM_SHIFT, 7
.endif
.set SYM_BYTES, (1 << SYM_SHIFT)
.set SYM_ROOM, SYM_BYTES-64
.set MAX_GLOBALS, 2048
.set MAX_IMAGE,   512*1024*1024
.set MAX_RELOCS,  262144
.set IMAGE_BASE,  0x140000000

.macro pe_rdata
    .ifdef PE_HOST_LINUX
    .section .rodata
    .else
    .section .rdata,"dr"
    .endif
.endm
pe_rdata
help_text:
    .ifdef SCALAR_LINK
    .ifdef LIBRARY_LINK
    .ascii "Usage: lean-link-library.exe --expect SHA256 ENTRY NEW.exe DRIVER.o [--group N F.o --end ...]\r\n"
    .ascii "       lean-link-library.exe --entry ENTRY NEW.exe DRIVER.o [--group N F.o --end ...]\r\n"
    .ascii "       Up to 1024 arguments and 1024 input sections.\r\n"
    .else
    .ascii "Usage: lean-link-scalar.exe --expect SHA256 ENTRY NEW.exe IN1.o [IN2.o ...]\r\n"
    .ascii "       lean-link-scalar.exe --entry ENTRY NEW.exe IN1.o [IN2.o ...]\r\n"
    .endif
    .ascii "       Place generated lean_u64_eval objects in named groups.\r\n"
    .else
    .ifdef WIDE_SYMBOLS
    .ascii "Usage: lean-link-wide.exe --expect SHA256 ENTRY NEW.exe IN1.o [IN2.o ...]\r\n"
    .ascii "       lean-link-wide.exe --entry ENTRY NEW.exe IN1.o [IN2.o ...]\r\n"
    .ascii "       Symbols up to 4031 bytes, sections up to 63.\r\n"
    .else
    .ascii "Usage: lean-link.exe --expect SHA256 ENTRY NEW.exe IN1.o [IN2.o ...]\r\n"
    .ascii "       lean-link.exe --entry ENTRY NEW.exe IN1.o [IN2.o ...]\r\n"
    .endif
    .endif
    .ifdef GUI_LINK
    .ascii "       Prefix --gui61 or --gui62 for one project dialog and manifest.\r\n"
    .endif
    .ascii "       Prefix --win62 for the Windows 8+ rebuild driver profile.\r\n"
    .ascii "       Use --group NAME input.o [...] --end to prefix a group of symbols.\r\n"
    .ascii "Links this project's trusted AMD64 COFF inputs. No existing file is replaced.\r\n"
    .asciz "Use 64 lowercase hexadecimal digits for the complete PE SHA-256.\r\n"
    .ifdef GUI_LINK
gui61_arg:  .short 45,45,103,117,105,54,49,0
gui62_arg:  .short 45,45,103,117,105,54,50,0
    .endif
win62_arg:  .short 45,45,119,105,110,54,50,0
expect_arg: .short 45,45,101,120,112,101,99,116,0
entry_arg:  .short 45,45,101,110,116,114,121,0
help_arg:   .short 45,45,104,101,108,112,0
group_arg:  .short 45,45,103,114,111,117,112,0
end_arg:    .short 45,45,101,110,100,0
hex_digits: .ascii "0123456789abcdef"
read_err:   .asciz "Cannot read a complete local input file.\r\n"
coff_err:   .asciz "Invalid or unsupported AMD64 COFF input.\r\n"
sect_err:   .asciz "Unsupported section or section layout.\r\n"
sym_err:    .asciz "Invalid COFF symbol or string table.\r\n"
dup_err:    .asciz "Duplicate external definition.\r\n"
undef_err:  .asciz "Unresolved symbol or unsupported Windows import.\r\n"
entry_err:  .asciz "Entry point must name a defined external text symbol.\r\n"
reloc_err:  .asciz "Invalid, overlapping or unsupported AMD64 relocation.\r\n"
limit_err:  .asciz "Linker capacity exceeded.\r\n"
hash_err:   .asciz "MISMATCH: expected SHA-256 is invalid or the complete PE differs.\r\n"
create_err: .asciz "Cannot create a new file. Existing outputs are kept.\r\n"
write_err:  .asciz "Write failed. Discard the incomplete output.\r\n"
    .ifdef GUI_LINK
gui_done:    .asciz "Wrote AMD64 PE32+ Windows application.\r\n"
    .endif
done_text:  .asciz "Wrote AMD64 PE32+ console program.\r\n"
match_text: .asciz "MATCH: linked PE32+ and verified its complete SHA-256.\r\n"

.bss
.balign 16
argc:        .skip 4
io_bytes:    .skip 4
    .ifdef GUI_LINK
gui_profile: .skip 4
    .endif
win62:       .skip 4
.balign 8
io_size:     .skip 8
expected:    .skip 8
target:      .skip 8
used_input:  .skip 4
file_bytes:  .skip 4
entry_name:  .skip SYM_ROOM
prefix_name: .skip 16
prefix_len:  .skip 4
group_files: .skip 4
hash_bytes:  .skip 32
    .ifndef PE_HOST_LINUX
inputs:      .skip MAX_INPUT
    .endif
output:      .skip MAX_OUTPUT
patches:     .skip MAX_OUTPUT

.text
.ifdef PE_HOST_LINUX
.include "linux/pe-host.inc"
.Lpe_main:
.else
.globl win_start
win_start:
    and rsp,-16
    sub rsp,64
    cld
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+argc]
    call CommandLineToArgvW
    test rax,rax
    jz .Lusage
    mov r15,rax
    mov ebp,[rip+argc]
.endif
    cmp ebp,2
    jb .Lusage
    mov rdi,[r15+8]
    lea rsi,[rip+help_arg]
    mov ecx,7
    repe cmpsw
    jne .Largs
    cmp ebp,2
    jne .Lusage
    lea rsi,[rip+help_text]
    jmp .Lsuccess
.Largs:
    mov rdi,[r15+8]
    .ifdef GUI_LINK
    lea rsi,[rip+gui61_arg]
    mov ecx,8
    repe cmpsw
    jne .Lcheck_gui62
    mov dword ptr [rip+gui_profile],1
    jmp .Lskip_profile
.Lcheck_gui62:
    mov rdi,[r15+8]
    lea rsi,[rip+gui62_arg]
    mov ecx,8
    repe cmpsw
    jne .Lcheck_win62
    mov dword ptr [rip+gui_profile],1
    jmp .Lmodern
.Lcheck_win62:
    mov rdi,[r15+8]
    .endif
    lea rsi,[rip+win62_arg]
    mov ecx,8
    repe cmpsw
    jne 1f
    .ifdef GUI_LINK
.Lmodern:
    .endif
    mov dword ptr [rip+win62],1
.Lskip_profile:
    add r15,8
    dec ebp
1:  cmp ebp,5
    jb .Lusage
    mov rdi,[r15+8]
    lea rsi,[rip+entry_arg]
    mov ecx,8
    repe cmpsw
    je .Lentry
    cmp ebp,6
    jb .Lusage
    mov rdi,[r15+8]
    lea rsi,[rip+expect_arg]
    mov ecx,9
    repe cmpsw
    jne .Lusage
    mov rax,[r15+16]
    mov [rip+expected],rax
    add r15,8
    dec ebp
.Lentry:
    mov rsi,[r15+16]
    lea rdi,[rip+entry_name]
    xor ecx,ecx
.Lentry_char:
    lodsw
    test ax,ax
    jz .Lentry_ok
    cmp ax,33
    jb .Lentry_bad
    cmp ax,126
    ja .Lentry_bad
    inc ecx
    cmp ecx,SYM_ROOM-1
    ja .Lentry_bad
    stosb
    jmp .Lentry_char
.Lentry_ok:
    test ecx,ecx
    jz .Lentry_bad
    mov rax,[r15+24]
    mov [rip+target],rax
    sub ebp,4
    .ifdef LIBRARY_LINK
    cmp ebp,1024
    .else
    cmp ebp,64
    .endif
    ja .Llimit
    add r15,32
.Lread_next:
    mov rdi,[r15]
    lea rsi,[rip+group_arg]
    mov ecx,8
    repe cmpsw
    je .Lgroup
    mov rdi,[r15]
    lea rsi,[rip+end_arg]
    mov ecx,6
    repe cmpsw
    je .Lend_group
    inc dword ptr [rip+group_files]
    .ifdef PE_HOST_LINUX
    call .Lpe_load
    .else
    mov rcx,[r15]
    mov edx,0x80000000             # GENERIC_READ, FILE_SHARE_READ
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3       # OPEN_EXISTING
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lread_bad
    mov rbx,rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lread_bad
    mov rcx,rbx
    lea rdx,[rip+io_size]
    call GetFileSizeEx
    test eax,eax
    jz .Lread_bad
    mov r13,[rip+io_size]
    cmp r13,60
    jb .Lcoff_bad
    mov eax,[rip+used_input]
    mov edx,MAX_INPUT
    sub edx,eax
    cmp r13,rdx
    ja .Llimit
    lea r12,[rip+inputs]
    add r12,rax
    add [rip+used_input],r13d
    mov rcx,rbx
    mov rdx,r12
    mov r8d,r13d
    lea r9,[rip+io_bytes]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lread_bad
    mov rcx,rbx
    call CloseHandle
    test eax,eax
    jz .Lread_bad
    cmp r13d,[rip+io_bytes]
    jne .Lread_bad
    .endif
    # Parser may use all registers except rsp. No recursion.
    push rbp
    push r15
    call .Lread_coff
    pop r15
    pop rbp
    jmp .Ladvance
.Lgroup:
    cmp dword ptr [rip+prefix_len],0
    jne .Lusage
    cmp ebp,4                       # NAME, at least one object, --end
    jb .Lusage
    add r15,8
    dec ebp
    mov rsi,[r15]
    lea rdi,[rip+prefix_name]
    xor ecx,ecx
1:  lodsw
    test ax,ax
    jz 3f
    cmp ax,0x7f
    ja .Lusage
    movzx edx,ax
    or edx,32
    sub edx,97
    cmp edx,25
    jbe 2f
    cmp ax,95
    je 2f
    sub ax,48
    cmp ax,9
    ja .Lusage
    add ax,48
2:  inc ecx
    cmp ecx,15
    ja .Lusage
    stosb
    jmp 1b
3:  test ecx,ecx
    jz .Lusage
    mov byte ptr [rdi],95           # NAME_symbol
    inc ecx
    mov [rip+prefix_len],ecx
    mov dword ptr [rip+group_files],0
    jmp .Ladvance
.Lend_group:
    cmp dword ptr [rip+prefix_len],0
    je .Lusage
    cmp dword ptr [rip+group_files],0
    je .Lusage
    mov dword ptr [rip+prefix_len],0
.Ladvance:
    add r15,8
    dec ebp
    jnz .Lread_next
    cmp dword ptr [rip+prefix_len],0
    jne .Lusage
    call .Lsymbols
    .ifdef GUI_LINK
    call .Lcheck_resources
    .endif
    call .Llayout
    call .Lpatch_all
    call .Lreloc_directory
    call .Lfinish
    cmp qword ptr [rip+expected],0
    je .Lwrite
    lea rdi,[rip+output]
    mov esi,[rip+file_bytes]
    lea rdx,[rip+hash_bytes]
    call mathlib_sha256
    lea rsi,[rip+hash_bytes]
    lea r8,[rip+hex_digits]
    mov rdi,[rip+expected]
    mov ecx,32
.Ldigest_next:
    movzx eax,byte ptr [rsi]
    inc rsi
    mov edx,eax
    shr eax,4
    and edx,15
    movzx eax,byte ptr [r8+rax]
    cmp ax,[rdi]
    jne .Lhash_bad
    movzx eax,byte ptr [r8+rdx]
    cmp ax,[rdi+2]
    jne .Lhash_bad
    add rdi,4
    dec ecx
    jnz .Ldigest_next
    cmp word ptr [rdi],0
    jne .Lhash_bad
.Lwrite:
    .ifdef PE_HOST_LINUX
    call .Lpe_write
    .else
    mov rcx,[rip+target]
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1       # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lcreate_bad
    mov rbx,rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lwrite_bad
    mov rcx,rbx
    lea rdx,[rip+output]
    mov r8d,[rip+file_bytes]
    lea r9,[rip+io_bytes]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Lwrite_bad
    mov rcx,rbx
    call CloseHandle
    test eax,eax
    jz .Lwrite_bad
    mov eax,[rip+io_bytes]
    cmp eax,[rip+file_bytes]
    jne .Lwrite_bad
    .endif
    lea rsi,[rip+done_text]
    .ifdef GUI_LINK
    cmp dword ptr [rip+gui_profile],0
    je .Lconsole_message
    lea rsi,[rip+gui_done]
.Lconsole_message:
    .endif
    cmp qword ptr [rip+expected],0
    je .Lsuccess
    lea rsi,[rip+match_text]
.Lsuccess:
    mov ecx,-11
    xor ebx,ebx
    jmp .Lreport

.macro failure tag, message
\tag:
    lea rsi,[rip+\message]
    jmp .Lfail
.endm
failure .Lusage,help_text
failure .Lread_bad,read_err
failure .Lcoff_bad,coff_err
failure .Lsect_bad,sect_err
failure .Lsym_bad,sym_err
failure .Lduplicate,dup_err
failure .Lundefined,undef_err
failure .Lentry_bad,entry_err
failure .Lrel_bad,reloc_err
failure .Llimit,limit_err
failure .Lhash_bad,hash_err
failure .Lcreate_bad,create_err
failure .Lwrite_bad,write_err
.Lfail:
    and rsp,-16
    sub rsp,64
    mov ecx,-12
    mov ebx,1
.Lreport:
    .ifdef PE_HOST_LINUX
    jmp .Lpie_exit
    .else
    call GetStdHandle
    mov rcx,rax
    mov rdx,rsi
    xor r8d,r8d
1:  cmp byte ptr [rsi+r8],0
    je 2f
    inc r8d
    jmp 1b
2:  lea r9,[rip+io_bytes]
    mov qword ptr [rsp+32],0
    call WriteFile
    mov ecx,ebx
    call ExitProcess
    .endif

.include "windows/link-input.inc"
.include "windows/link-symbols.inc"
.include "windows/link-layout.inc"
    .ifdef GUI_LINK
.include "windows/link-resources.inc"
    .endif
.include "windows/link-fixups.inc"

.ifdef PE_HOST_LINUX
.section .note.GNU-stack,"",@progbits
.endif
