# SPDX-License-Identifier: Apache-2.0
# A small native linker for one trusted System V driver and 1..32 named
# lean_u64_eval objects (1..256 with LIBRARY_LINK). No CRT, intermediate objects or helper processes.
# The same text, data addresses and output sections as scalar/Scalar.ld.
.intel_syntax noprefix
.set SCALAR_LINK,1
.include "linux/uint64-format.inc"
.equ BASE,0x400000
.equ START,240
.equ INPUT_LIMIT,4194304
.equ IMAGE_LIMIT,16777216
.ifdef LIBRARY_LINK
.equ GROUP_LIMIT,256
.else
.equ GROUP_LIMIT,32
.endif
.equ GROUP_NAME,32
.equ GROUP_USED,36
.equ GROUP_ADDR,40
.equ GROUP_SIZE,48
.section .rodata
help:
    .ifdef LIBRARY_LINK
    .ascii "Usage: lean-link-library NEW DRIVER.o NAME1 FUNC1.o [NAME2 FUNC2.o ...]\n"
    .ascii "Supports 1 to 256 names.\n"
    .else
    .ascii "Usage: lean-link-scalar NEW DRIVER.o NAME1 FUNC1.o [NAME2 FUNC2.o ...]\n"
    .endif
    .ascii "Use trusted x86-64 inputs. The driver calls NAME_lean_u64_eval.\n"
    .ascii "Supports static .text, .rodata, .bss, PC32 and PLT32. No overwrite.\n"
.equ HELP_LEN,.-help
help_opt: .asciz "--help"
name_suffix: .asciz "_lean_u64_eval"
name_start: .asciz "_start"
bad_driver: .ascii "Unsupported or malformed driver ELF64.\n"
.equ DRIVER_LEN,.-bad_driver
bad_input: .ascii "Cannot read a complete regular input file (up to 4 MiB).\n"
.equ INPUT_LEN,.-bad_input
bad_scalar: .ascii "Expected an unmodified scalar ELF64 object layout.\n"
.equ SCALAR_LEN,.-bad_scalar
bad_group: .ascii "Invalid, duplicate, unused or unresolved group.\n"
.equ GROUP_LEN,.-bad_group
bad_fix: .ascii "Invalid or unsupported x86-64 relocation.\n"
.equ FIX_LEN,.-bad_fix
bad_output: .ascii "Cannot create a new executable. Existing files are kept.\n"
.equ OUTPUT_LEN,.-bad_output
bad_write: .ascii "Write failed. Discard the incomplete output.\n"
.equ WRITE_LEN,.-bad_write
bad_size: .ascii "Executable exceeds 16 MiB.\n"
.equ SIZE_LEN,.-bad_size

.balign 8
ehdr:
    .byte 127,'E','L','F',2,1,1,0
    .zero 8
    .short 2,62
    .long 1
    .quad BASE+START,64
e_shoff:
    .quad 0
    .long 0
    .short 64,56,3,64,5,4
    .long 1,5                        # PT_LOAD, R|X
    .quad 0,BASE,BASE
p_rxsize:
    .quad 0,0,4096
    .long 1,6                        # PT_LOAD, R|W, all zero-filled
    .quad 0
p_rwaddr:
    .quad 0,0,0
p_rwsize:
    .quad 0,4096
    .long 0x6474e551,6               # PT_GNU_STACK, R|W
    .quad 0,0,0,0,0,8
    .zero 8
.if .-ehdr != START
.error "unexpected program header size"
.endif
names:
    .ascii "\0.shstrtab\0.text\0.rodata\0.bss\0"
.equ NAMES_LEN,.-names
.balign 8
shdr:
    .zero 64
    .long 11,1
    .quad 6,BASE+START,START
s_textlen:
    .quad 0,0,16,0
    .long 17,1
    .quad 2
s_ro:
    .quad 0,0,0,0,1,0
    .long 25,8
    .quad 3
s_bss:
    .quad 0,0,0,0,16,0
    .long 1,3
    .quad 0,0
s_names:
    .quad 0,NAMES_LEN,0,1,0
.equ SHDR_LEN,.-shdr

.bss
.balign 16
driver:       .skip INPUT_LIMIT+16
scalar:       .skip INPUT_LIMIT+16
image:        .skip IMAGE_LIMIT
groups:       .skip GROUP_SIZE*GROUP_LIMIT
fstat_data:   .skip 144
image_size:   .skip 8
driver_size:  .skip 8
section_base: .skip 8
text_hdr:     .skip 8
ro_hdr:       .skip 8
bss_hdr:      .skip 8
rela_hdr:     .skip 8
sym_hdr:      .skip 8
strings:      .skip 8
symbols:      .skip 8
ro_off:       .skip 8
bss_off:      .skip 8
nsections:    .skip 4
ngroups:      .skip 4
nsymbols:     .skip 4
nstrings:     .skip 4
nrelocs:      .skip 4
has_entry:    .skip 4

.text
.globl _start
_start:
    cld
    mov rbp,rsp
    mov rax,[rbp]
    cmp rax,2
    jne 1f
    mov rdi,[rbp+16]
    lea rsi,[rip+help_opt]
    mov ecx,7
    repe cmpsb
    jne .Lusage
    lea rsi,[rip+help]
    mov edx,HELP_LEN
    mov edi,1
    xor ebx,ebx
    jmp .Lshow
1:  sub rax,3
    jbe .Lusage
    cmp rax,2*GROUP_LIMIT
    ja .Lusage
    shr eax,1
    jc .Lusage
    mov [rip+ngroups],eax
    mov rdi,[rbp+24]
    lea rsi,[rip+driver]
    call .Lread
    mov [rip+driver_size],rax
    call .Ldriver
    lea r15,[rip+image]
    mov rdi,r15
    lea rsi,[rip+ehdr]
    mov ecx,START
    rep movsb
    mov rdx,[rip+text_hdr]
    lea rsi,[rip+driver]
    add rsi,[rdx+24]
    mov rcx,[rdx+32]
    rep movsb
    sub rdi,r15
    mov [rip+image_size],rdi

    lea r12,[rbp+32]
    lea r13,[rip+groups]
    mov r14d,[rip+ngroups]
.Lgroup:
    mov rsi,[r12]
    mov rdi,r13
    xor ecx,ecx
1:  lodsb
    test al,al
    jz 3f
    cmp ecx,15
    jae .Lgroup_error
    movzx edx,al
    or edx,32
    sub edx,97
    cmp edx,25
    jbe 2f
    cmp al,95
    je 2f
    movzx edx,al
    sub edx,48
    cmp edx,9
    ja .Lgroup_error
2:  stosb
    inc ecx
    jmp 1b
3:  test ecx,ecx
    jz .Lgroup_error
    add ecx,15
    mov [r13+GROUP_NAME],ecx
    lea rsi,[rip+name_suffix]
    mov ecx,15
    rep movsb
    lea rdx,[rip+groups]
4:  cmp rdx,r13
    je 5f
    mov rsi,rdx
    mov rdi,r13
    mov ecx,32
    repe cmpsb
    je .Lgroup_error
    add rdx,GROUP_SIZE
    jmp 4b
5:  mov rdi,[r12+8]
    lea rsi,[rip+scalar]
    call .Lread
    # Check the compiler's canonical header, including the two variable
    # lengths and the function offset. The copy of .text is never changed.
    cmp rax,HEADER_SIZE
    jbe .Lscalar_error
    sub rax,HEADER_SIZE
    lea rdi,[rip+scalar]
    cmp [rdi+(.Ltext_bytes-.Lhdr)],rax
    jne .Lscalar_error
    mov r8,[rdi+(.Lentry_value-.Lhdr)]
    cmp r8,rax
    jae .Lscalar_error
    mov rdx,rax
    sub rdx,r8
    cmp [rdi+(.Lentry_value-.Lhdr)+8],rdx
    jne .Lscalar_error
    mov qword ptr [rdi+(.Ltext_bytes-.Lhdr)],0
    mov qword ptr [rdi+(.Lentry_value-.Lhdr)],0
    mov qword ptr [rdi+(.Lentry_value-.Lhdr)+8],0
    lea rsi,[rip+.Lhdr]
    mov ecx,HEADER_SIZE
    repe cmpsb
    jne .Lscalar_error
    mov r9,rax
    mov rdx,[rip+image_size]
    lea rdi,[r15+rdx]
    lea rcx,[rdx+15]
    and ecx,-16
    add r8,rcx
    mov [r13+GROUP_ADDR],r8
    lea rax,[rcx+r9]
    cmp rax,IMAGE_LIMIT
    ja .Lsize_error
    mov [rip+image_size],rax
    sub rcx,rdx
    mov al,0x90
    rep stosb
    lea rsi,[rip+scalar+HEADER_SIZE]
    mov rcx,r9
    rep movsb
    add r12,16
    add r13,GROUP_SIZE
    dec r14d
    jnz .Lgroup
    call .Llayout
    call .Lfixups
    jmp .Lwrite

# The driver can use shared or separate string tables. Accept one code
# section, one read-only section, one BSS and RELA against the code. No
# imported data, GOT or dynamically loaded code is supported.
.Ldriver:
    lea r12,[rip+driver]
    mov r13,[rip+driver_size]
    cmp r13,64
    jb .Ldriver_error
    mov rax,0x10102464c457f
    cmp [r12],rax
    jne .Ldriver_error
    cmp qword ptr [r12+8],0
    jne .Ldriver_error
    cmp dword ptr [r12+16],0x003e0001
    jne .Ldriver_error
    cmp dword ptr [r12+20],1
    jne .Ldriver_error
    cmp qword ptr [r12+24],0
    jne .Ldriver_error
    cmp qword ptr [r12+32],0
    jne .Ldriver_error
    cmp dword ptr [r12+48],0
    jne .Ldriver_error
    cmp dword ptr [r12+52],64
    jne .Ldriver_error
    cmp dword ptr [r12+56],0x00400000
    jne .Ldriver_error
    movzx eax,word ptr [r12+60]
    cmp eax,7
    jb .Ldriver_error
    cmp eax,32
    ja .Ldriver_error
    mov [rip+nsections],eax
    mov edx,eax
    shl edx,6
    mov rsi,[r12+40]
    cmp rsi,64
    jb .Ldriver_error
    sub r13,rdx
    jb .Ldriver_error
    cmp rsi,r13
    jne .Ldriver_error
    lea r14,[r12+rsi]
    mov [rip+section_base],r14
    movzx ecx,word ptr [r12+62]
    cmp ecx,eax
    jae .Ldriver_error
    shl ecx,6
    cmp dword ptr [r14+rcx+4],3
    jne .Ldriver_error
    mov rdi,r14
    mov ecx,8
    xor eax,eax
    repe scasq
    jne .Ldriver_error
    mov r15d,1
.Lsection:
    add r14,64
    cmp qword ptr [r14+16],0
    jne .Ldriver_error
    mov ebx,[r14+4]
    mov rdx,[r14+32]
    mov rax,[r14+24]
    cmp rax,64
    jb .Ldriver_error
    cmp rax,r13
    ja .Ldriver_error
    cmp ebx,8
    je .Lbss
    mov rcx,r13
    sub rcx,rax
    cmp rdx,rcx
    ja .Ldriver_error
    cmp ebx,2
    je .Lsymtab
    cmp ebx,3
    je .Lstrtab
    cmp ebx,4
    je .Lrelocations
    cmp ebx,7                        # .note.gnu.property is not loaded
    je .Lnote
    cmp ebx,1
    jne .Ldriver_error
    test rdx,rdx
    jz .Lempty
    cmp qword ptr [r14+8],6
    je .Lcode
    cmp qword ptr [r14+8],2
    jne .Ldriver_error
    cmp qword ptr [r14+48],1
    jne .Ldriver_error
    cmp qword ptr [rip+ro_hdr],0
    jne .Ldriver_error
    mov [rip+ro_hdr],r14
    jmp .Lnext
.Lcode:
    cmp qword ptr [rip+text_hdr],0
    jne .Ldriver_error
    cmp rdx,5
    jb .Ldriver_error
    mov rcx,[r14+48]
    test rcx,rcx
    jz .Ldriver_error
    cmp rcx,16
    ja .Ldriver_error
    lea rax,[rcx-1]
    test rax,rcx
    jnz .Ldriver_error
    mov [rip+text_hdr],r14
    jmp .Lnext
.Lempty:
    # Reject executable stack requests.
    cmp qword ptr [r14+8],3
    je .Lnext
    cmp qword ptr [r14+8],0
    jne .Ldriver_error
    jmp .Lnext
.Lbss:
    cmp qword ptr [rip+bss_hdr],0
    jne .Ldriver_error
    cmp qword ptr [r14+8],3
    jne .Ldriver_error
    cmp qword ptr [r14+48],16
    jne .Ldriver_error
    test rdx,rdx
    jz .Ldriver_error
    cmp rdx,64*1024*1024
    ja .Ldriver_error
    mov [rip+bss_hdr],r14
    jmp .Lnext
.Lsymtab:
    cmp qword ptr [rip+sym_hdr],0
    jne .Ldriver_error
    mov [rip+sym_hdr],r14
    cmp qword ptr [r14+8],0
    jne .Ldriver_error
    lea rax,[r12+rax]
    mov [rip+symbols],rax
    call .Lrows
    mov [rip+nsymbols],eax
    jmp .Lnext
.Lrelocations:
    cmp qword ptr [rip+rela_hdr],0
    jne .Ldriver_error
    mov [rip+rela_hdr],r14
    cmp qword ptr [r14+8],64
    jne .Ldriver_error
    call .Lrows
    mov [rip+nrelocs],eax
    jmp .Lnext
.Lnote:
    cmp qword ptr [r14+8],2
    jne .Ldriver_error
    jmp .Lnext
.Lstrtab:
    cmp qword ptr [r14+8],0
    jne .Ldriver_error
    test rdx,rdx
    jz .Ldriver_error
    cmp byte ptr [r12+rax],0
    jne .Ldriver_error
    add rax,rdx
    cmp byte ptr [r12+rax-1],0
    jne .Ldriver_error
.Lnext:
    inc r15d
    cmp r15d,[rip+nsections]
    jb .Lsection
    mov rdi,[rip+text_hdr]
    test rdi,rdi
    jz .Ldriver_error
    cmp qword ptr [rip+ro_hdr],0
    je .Ldriver_error
    cmp qword ptr [rip+bss_hdr],0
    je .Ldriver_error
    mov r14,[rip+rela_hdr]
    test r14,r14
    jz .Ldriver_error
    mov eax,[r14+44]
    call .Lindex
    cmp rax,rdi
    jne .Ldriver_error
    mov eax,[r14+40]
    call .Lindex
    cmp rax,[rip+sym_hdr]
    jne .Ldriver_error
    mov r14,rax
    mov eax,[r14+40]
    call .Lindex
    cmp dword ptr [rax+4],3
    jne .Ldriver_error
    mov edx,[rax+32]
    mov [rip+nstrings],edx
    mov rax,[rax+24]
    add rax,r12
    mov [rip+strings],rax
    mov ebx,[r14+44]                 # first non-local symbol
    cmp ebx,1
    jb .Ldriver_error
    mov rdi,[rip+symbols]
    mov ecx,3
    xor eax,eax
    repe scasq
    jne .Ldriver_error
    cmp ebx,[rip+nsymbols]
    jae .Ldriver_error
    imul edx,ebx,24
    mov r14,[rip+symbols]
    add r14,rdx
.Lglobals:
    cmp word ptr [r14+4],16
    jne .Ldriver_error
    cmp qword ptr [r14+8],0
    jne .Ldriver_error
    cmp qword ptr [r14+16],0
    jne .Ldriver_error
    mov eax,[r14]
    cmp eax,[rip+nstrings]
    jae .Ldriver_error
    movzx eax,word ptr [r14+6]
    test eax,eax
    jz 1f
    call .Lindex
    cmp rax,[rip+text_hdr]
    jne .Ldriver_error
    cmp dword ptr [rip+has_entry],0
    jne .Ldriver_error
    mov eax,[r14]
    mov edi,[rip+nstrings]
    sub edi,eax
    cmp edi,7
    jb .Ldriver_error
    mov rdi,[rip+strings]
    add rdi,rax
    lea rsi,[rip+name_start]
    mov ecx,7
    repe cmpsb
    jne .Ldriver_error
    mov dword ptr [rip+has_entry],1
1:  inc ebx
    add r14,24
    cmp ebx,[rip+nsymbols]
    jb .Lglobals
    cmp dword ptr [rip+has_entry],1
    jne .Ldriver_error
    ret
.Lrows:
    cmp qword ptr [r14+56],24
    jne .Ldriver_error
    mov eax,edx
    xor edx,edx
    mov ecx,24
    div ecx
    test edx,edx
    jnz .Ldriver_error
    test eax,eax
    jz .Ldriver_error
    cmp eax,4096
    ja .Ldriver_error
    ret
.Lindex:
    cmp eax,[rip+nsections]
    jae .Ldriver_error
    shl eax,6
    add rax,[rip+section_base]
    ret

.Llayout:
    mov rbx,[rip+image_size]
    lea r8,[rbx+15]
    and r8d,-16
    mov [rip+ro_off],r8
    mov rdx,[rip+ro_hdr]
    mov r9,[rdx+32]
    lea r10,[r8+r9]
    cmp r10,IMAGE_LIMIT-NAMES_LEN-7-SHDR_LEN
    ja .Lsize_error
    lea r11,[r10+4095]
    and r11d,-4096
    mov [rip+bss_off],r11
    mov rax,[rip+bss_hdr]
    mov r12,[rax+32]
    lea rsi,[rip+driver]
    add rsi,[rdx+24]
    lea rdi,[r15+r8]
    mov rcx,r9
    rep movsb
    lea rsi,[rip+names]
    mov ecx,NAMES_LEN
    rep movsb
    lea r13,[r10+NAMES_LEN+7]
    and r13d,-8
    mov [r15+(e_shoff-ehdr)],r13
    mov [r15+(p_rxsize-ehdr)],r10
    mov [r15+(p_rxsize-ehdr)+8],r10
    lea rax,[r11+BASE]
    mov [r15+(p_rwaddr-ehdr)],rax
    mov [r15+(p_rwaddr-ehdr)+8],rax
    mov [r15+(p_rwsize-ehdr)],r12
    lea rdx,[r15+r13]
    mov rdi,rdx
    lea rsi,[rip+shdr]
    mov ecx,SHDR_LEN
    rep movsb
    sub rbx,START
    mov [rdx+(s_textlen-shdr)],rbx
    lea rcx,[r8+BASE]
    mov [rdx+(s_ro-shdr)],rcx
    mov [rdx+(s_ro-shdr)+8],r8
    mov [rdx+(s_ro-shdr)+16],r9
    mov [rdx+(s_bss-shdr)],rax
    mov [rdx+(s_bss-shdr)+8],r11
    mov [rdx+(s_bss-shdr)+16],r12
    mov [rdx+(s_names-shdr)],r10
    add r13,SHDR_LEN
    mov [rip+image_size],r13
    ret

# Only disjoint, ordered 32-bit fields, with explicit addends.
# For the static calls S and L are the same. All distances fit in int32.
.Lfixups:
    mov r12,[rip+rela_hdr]
    mov r12,[r12+24]
    lea rax,[rip+driver]
    add r12,rax
    mov r13d,[rip+nrelocs]
    mov r14,[rip+text_hdr]
    mov r14,[r14+32]
    lea r15,[rip+image+START]
    xor ebx,ebx
.Lfix:
    mov r8,[r12]
    cmp r8,rbx
    jb .Lfix_error
    cmp r8,r14
    jae .Lfix_error
    lea rbx,[r8+4]
    cmp rbx,r14
    ja .Lfix_error
    cmp dword ptr [r15+r8],0
    jne .Lfix_error
    mov eax,[r12+12]
    cmp eax,[rip+nsymbols]
    jae .Lfix_error
    imul r9d,eax,24
    add r9,[rip+symbols]
    mov rcx,[rip+sym_hdr]
    cmp dword ptr [r12+8],4
    je .Lcall
    cmp dword ptr [r12+8],2
    jne .Lfix_error
    cmp eax,[rcx+44]
    jae .Lfix_error
    cmp word ptr [r9+4],3             # anonymous STT_SECTION
    jne .Lfix_error
    cmp dword ptr [r9],0
    jne .Lfix_error
    cmp qword ptr [r9+8],0
    jne .Lfix_error
    cmp qword ptr [r9+16],0
    jne .Lfix_error
    movzx eax,word ptr [r9+6]
    call .Lindex
    mov rdx,[r12+16]
    add rdx,4
    cmp rdx,[rax+32]
    jae .Lfix_error
    cmp rax,[rip+bss_hdr]
    jne 1f
    add rdx,[rip+bss_off]
    jmp .Lpatch
1:  cmp rax,[rip+ro_hdr]
    jne .Lfix_error
    add rdx,[rip+ro_off]
    jmp .Lpatch
.Lcall:
    cmp eax,[rcx+44]
    jb .Lfix_error
    test r8,r8
    jz .Lfix_error
    cmp byte ptr [r15+r8-1],0xe8      # call rel32
.ifdef LIBRARY_LINK
    je 4f
    cmp byte ptr [r15+r8-1],0xe9      # tail jmp rel32 in the dispatch table
.endif
    jne .Lfix_error
4:
    cmp qword ptr [r12+16],-4
    jne .Lfix_error
    cmp word ptr [r9+6],0
    jne .Lfix_error
    mov eax,[r9]
    mov r10d,[rip+nstrings]
    sub r10d,eax
    jbe .Lfix_error
    add rax,[rip+strings]
    lea rdx,[rip+groups]
    mov r11d,[rip+ngroups]
1:  mov ecx,[rdx+GROUP_NAME]
    cmp ecx,r10d
    ja 2f
    mov rsi,rax
    mov rdi,rdx
    repe cmpsb
    je 3f
2:  add rdx,GROUP_SIZE
    dec r11d
    jnz 1b
    jmp .Lgroup_error
3:  mov dword ptr [rdx+GROUP_USED],1
    mov rdx,[rdx+GROUP_ADDR]
.Lpatch:
    sub rdx,rbx
    sub rdx,START
    mov [r15+r8],edx
    add r12,24
    dec r13d
    jnz .Lfix
    lea rdi,[rip+groups]
    mov ecx,[rip+ngroups]
1:  cmp dword ptr [rdi+GROUP_USED],1
    jne .Lgroup_error
    add rdi,GROUP_SIZE
    dec ecx
    jnz 1b
    ret

# Nonblocking regular files only. Read one more byte than the stat size
# to reject changing files. Inputs and outputs are always separate.
.Lread:
    mov r9,rsi
    mov esi,0xa0800                  # CLOEXEC | NOFOLLOW | NONBLOCK
    mov eax,2
    syscall
    test rax,rax
    js .Linput_error
    mov edi,eax
    lea rsi,[rip+fstat_data]
    mov eax,5
    syscall
    test rax,rax
    js .Linput_error
    mov eax,[rsi+24]
    and eax,0xf000
    cmp eax,0x8000
    jne .Linput_error
    mov r8,[rsi+48]
    cmp r8,INPUT_LIMIT
    ja .Linput_error
    mov rsi,r9
    lea rdx,[r8+1]
1:  xor eax,eax
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    js .Linput_error
    jz 2f
    add rsi,rax
    sub rdx,rax
    jnz 1b
    jmp .Linput_error
2:  cmp rdx,1
    jne .Linput_error
    mov eax,3
    syscall
    test rax,rax
    js .Linput_error
    mov rax,r8
    ret
.Lwrite:
    mov rdi,[rbp+16]
    mov esi,0x800c1                  # O_CLOEXEC | O_CREAT | O_EXCL | O_WRONLY
    mov edx,448                      # 0700, subject to umask
    mov eax,2
    syscall
    test rax,rax
    js .Loutput_error
    mov edi,eax
    lea rsi,[rip+image]
    mov rdx,[rip+image_size]
1:  mov eax,1
    syscall
    cmp rax,-4
    je 1b
    test rax,rax
    jle .Lwrite_error
    add rsi,rax
    sub rdx,rax
    jnz 1b
    mov eax,3
    syscall
    test rax,rax
    js .Lwrite_error
    xor edi,edi
    jmp .Lexit

.macro fail label, msg, size, code=1
\label:
    lea rsi,[rip+\msg]
    mov edx,\size
    mov edi,2
    mov ebx,\code
    jmp .Lshow
.endm
    fail .Lusage,help,HELP_LEN,2
    fail .Ldriver_error,bad_driver,DRIVER_LEN
    fail .Lscalar_error,bad_scalar,SCALAR_LEN
    fail .Linput_error,bad_input,INPUT_LEN
    fail .Lgroup_error,bad_group,GROUP_LEN
    fail .Lfix_error,bad_fix,FIX_LEN
    fail .Lsize_error,bad_size,SIZE_LEN
    fail .Loutput_error,bad_output,OUTPUT_LEN
    fail .Lwrite_error,bad_write,WRITE_LEN
.Lshow:
    mov eax,1
    syscall
    mov edi,ebx
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
