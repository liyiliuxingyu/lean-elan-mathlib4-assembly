# SPDX-License-Identifier: Apache-2.0
# Fixed GNU x86-64 layout for the Linux Elan 4.2.4 reference.
# No executable bytes in the layout. Trust only the pinned map, followed by
# matching whole files, including the unselected members in each archive.
.intel_syntax noprefix
.equ E_MAP,2418684
.equ E_COUNT,172
.equ E_LIMIT,134217728
.bss
.balign 16
el_digest:    .skip 32
el_args:      .skip 8
el_dest:      .skip 8
el_last:      .skip 8
el_file:      .skip 8
el_file_len:  .skip 8
el_obj:       .skip 8
el_obj_len:   .skip 8
el_sections:  .skip 8
el_files:     .skip 4
el_members:   .skip 4
el_frags:     .skip 4
el_nsec:      .skip 4
el_nobj:      .skip 4
el_nfrag:     .skip 4
el_nrela:     .skip 4
# One mark per 8 bytes in the initialised RW area. Used for sorted RELATIVE.
el_marks:     .skip 65536

.ifdef WIN64
.section .rdata,"dr"
el_opt: .short 45,45,104,101,108,112,0
.else
.section .rodata
el_opt: .asciz "--help"
.endif
el_help:
    .ascii "Usage: lean-link-elan Elan.emap NEW-FILE INPUT1 ... INPUT172\n"
    .asciz "Fixed Elan 4.2.4 for x86-64 Linux musl. See Inputs.txt for the order.\n"
el_success: .asciz "PASS - linked 109 objects and verified Linux Elan 4.2.4.\n"
el_badmap:  .asciz "Unrecognized or invalid Elan layout.\n"
el_badfile: .asciz "Wrong input hash, size or order.\n"
el_badelf:  .asciz "Invalid ELF input section or member.\n"
el_badrel:  .asciz "Invalid relocation or instruction pair.\n"
el_badout:  .asciz "Generated Linux executable differs.\n"
el_read:    .asciz "Cannot read a complete input file.\n"
el_write:   .asciz "Cannot create a new output file.\n"
el_memory:  .asciz "Insufficient memory.\n"
el_pin:
    .byte 0x6b,0xe0,0x9a,0xa5,0x47,0x0e,0x02,0xb3,0x96,0xbc,0x21,0x19,0x0f,0x02,0xb5,0xd1
    .byte 0x26,0x32,0x83,0x99,0x44,0x26,0x74,0x57,0xa5,0x31,0x1b,0x57,0x2b,0xdf,0x77,0x37
# GNU x86-64 NOPs of lengths 1..10, at triangular offsets.
el_off: .byte 0,0,1,3,6,10,15,21,28,36,45
el_pad:
    .byte 0x90
    .byte 0x66,0x90
    .byte 0x0f,0x1f,0x00
    .byte 0x0f,0x1f,0x40,0
    .byte 0x0f,0x1f,0x44,0,0
    .byte 0x66,0x0f,0x1f,0x44,0,0
    .byte 0x0f,0x1f,0x80,0,0,0,0
    .byte 0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x0f,0x1f,0x84,0,0,0,0,0
    .byte 0x66,0x2e,0x0f,0x1f,0x84,0,0,0,0,0

.text
.include "linux/pie-io.inc"

# Local ABI throughout the link: R12 cursor in the authenticated layout,
# R13 layout base, R14 zero-filled destination. Never load paths from data.
.Lpie_main:
    cld
    cmp edi,2
    jne 3f
    lea rdi,[rip+el_opt]
    mov rsi,[rsi+8]
.ifdef WIN64
    mov ecx,14
.else
    mov ecx,7
.endif
1:  mov al,[rsi]
    cmp al,[rdi]
    jne .Lpie_usage
    inc rsi
    inc rdi
    dec ecx
    jnz 1b
    lea rsi,[rip+el_help]
    xor ebx,ebx
    jmp .Lpie_exit
3:  cmp edi,E_COUNT+3
    jne .Lpie_usage
    mov rax,[rsi+16]
    mov [rip+el_dest],rax
    lea rax,[rsi+24]
    mov [rip+el_args],rax
    mov rdi,[rsi+8]
    mov esi,E_MAP
    call .Lpie_load
    cmp rdx,E_MAP
    jne .Lel_map
    mov r13,rax
    mov rdi,rax
    mov rsi,rdx
    lea rdx,[rip+el_pin]
    call .Lel_hash
    jne .Lel_map
    mov rax,0x314549504e414c45          # ELANPIE1
    cmp [r13],rax
    jne .Lel_map
    cmp dword ptr [r13+8],E_COUNT
    jne .Lel_map
    lea rax,[r13+E_MAP]
    mov [rip+el_last],rax
    mov edi,[r13+24]
    call .Lpie_reserve
    mov r14,rax
    lea r12,[r13+120]
    mov ebx,[r13+28]
1:  mov edi,[r12]
    mov ecx,[r12+4]
    lea rsi,[r12+8]
    add rdi,r14
    rep movsb
    mov r12,rsi
    dec ebx
    jnz 1b

    mov ebx,[r13+32]
.Lel_fill:
    mov edi,[r12]
    mov eax,[r12+4]
    add r12,8
    add rdi,r14
    cmp eax,10
    jbe 2f
    sub eax,10
    lea rsi,[rip+el_pad+45]
    mov ecx,10
    rep movsb
2:  mov ecx,eax
    lea rsi,[rip+el_off]
    movzx eax,byte ptr [rsi+rax]
    lea rsi,[rip+el_pad]
    add rsi,rax
    rep movsb
    dec ebx
    jnz .Lel_fill
    call .Lel_dynamic
    mov dword ptr [rip+el_files],E_COUNT

.Lel_input:
    mov rax,[rip+el_args]
    mov rdi,[rax]
    add qword ptr [rip+el_args],8
    mov esi,E_LIMIT
    call .Lpie_load
    cmp edx,[r12]
    jne .Lel_input_bad
    mov [rip+el_file],rax
    mov [rip+el_file_len],rdx
    mov rdi,rax
    mov rsi,rdx
    lea rdx,[r12+8]
    call .Lel_hash
    jne .Lel_input_bad
    mov eax,[r12+4]
    add r12,40
    test eax,eax
    jz .Lel_more
    mov [rip+el_members],eax
    add [rip+el_nobj],eax
.Lel_member:
    mov eax,[r12]
    mov edx,[r12+4]
    lea rcx,[rax+rdx]
    cmp rcx,[rip+el_file_len]
    ja .Lel_elf
    add rax,[rip+el_file]
    cmp dword ptr [rax],0x464c457f
    jne .Lel_elf
    cmp dword ptr [rax+16],0x003e0001
    jne .Lel_elf
    cmp word ptr [rax+58],64
    jne .Lel_elf
    movzx ecx,word ptr [rax+60]
    cmp ecx,[r12+8]
    jne .Lel_elf
    mov [rip+el_obj],rax
    mov [rip+el_obj_len],rdx
    mov [rip+el_nsec],ecx
    shl ecx,6
    mov rsi,[rax+40]
    add rcx,rsi
    cmp rcx,rdx
    ja .Lel_elf
    add rsi,rax
    mov [rip+el_sections],rsi
    mov eax,[r12+12]
    add r12,16
    test eax,eax
    jz .Lel_next
    mov [rip+el_frags],eax
    add [rip+el_nfrag],eax
.Lel_fragment:
    mov eax,[r12]
    call .Lel_header
    mov esi,[r12+4]
    mov ecx,[r12+16]
    lea rdx,[rsi+rcx]
    cmp rdx,[rax+32]
    ja .Lel_elf
    add rsi,[rax+24]
    add rsi,[rip+el_obj]
    mov edi,[r12+12]
    add rdi,r14
    rep movsb
    mov ebx,[r12+24]
    mov eax,[r12+20]
    test ebx,ebx
    jz 1f
    add [rip+el_nrela],ebx
    call .Lel_header
    cmp dword ptr [rax+4],4          # SHT_RELA
    jne .Lel_elf
    mov edx,[r12]
    cmp edx,[rax+44]                 # sh_info
    jne .Lel_elf
    imul edx,ebx,24
    cmp [rax+32],rdx
    jne .Lel_elf
    mov r15,[rax+24]
    add r15,[rip+el_obj]
    mov ebp,[r12+8]                  # section VA
    mov r11d,[r12+12]
    add r11,r14                      # section output
    mov r10d,[r12+16]                # length
    add r12,28
    call .Lel_apply
    jmp 2f
1:  add r12,28
2:  dec dword ptr [rip+el_frags]
    jnz .Lel_fragment
.Lel_next:
    dec dword ptr [rip+el_members]
    jnz .Lel_member
.Lel_more:
    dec dword ptr [rip+el_files]
    jnz .Lel_input
    cmp r12,[rip+el_last]
    jne .Lel_map
    mov eax,[rip+el_nobj]
    cmp eax,[r13+12]
    jne .Lel_map
    mov eax,[rip+el_nfrag]
    cmp eax,[r13+16]
    jne .Lel_map
    mov eax,[rip+el_nrela]
    cmp eax,[r13+20]
    jne .Lel_map
    call .Lel_relative
    mov rdi,r14
    mov esi,[r13+24]
    lea rdx,[r13+88]
    call .Lel_hash
    jne .Lel_out
    mov rdi,[rip+el_dest]
    mov rsi,r14
    mov edx,[r13+24]
    call .Lpie_write
    lea rsi,[rip+el_success]
    xor ebx,ebx
    jmp .Lpie_exit

.Lel_header:
    cmp eax,[rip+el_nsec]
    jae .Lel_elf
    shl eax,6
    add rax,[rip+el_sections]
    mov rdx,[rax+24]
    add rdx,[rax+32]
    cmp rdx,[rip+el_obj_len]
    ja .Lel_elf
    ret

.Lel_hash:
    push rdx
    lea rdx,[rip+el_digest]
    call mathlib_sha256
    pop rdi
    lea rsi,[rip+el_digest]
    mov ecx,32
1:  mov al,[rsi]
    cmp al,[rdi]
    jne 2f
    inc rdi
    inc rsi
    dec ecx
    jnz 1b
2:  ret

.include "linux/elan-rela.inc"
.include "linux/elan-dynamic.inc"

.Lpie_usage:
    lea rsi,[rip+el_help]
    mov ebx,2
    jmp .Lpie_exit
.Lpie_open_bad:
    lea rsi,[rip+el_read]
    jmp .Lel_fail
.Lpie_mem_bad:
    lea rsi,[rip+el_memory]
    jmp .Lel_fail
.Lpie_out_bad:
    lea rsi,[rip+el_write]
    jmp .Lel_fail
.Lel_map:
    lea rsi,[rip+el_badmap]
    jmp .Lel_fail
.Lel_input_bad:
    lea rsi,[rip+el_badfile]
    jmp .Lel_fail
.Lel_elf:
    lea rsi,[rip+el_badelf]
    jmp .Lel_fail
.Lel_rela:
    lea rsi,[rip+el_badrel]
    jmp .Lel_fail
.Lel_out:
    lea rsi,[rip+el_badout]
.Lel_fail:
    mov ebx,1
    and rsp,-16
    jmp .Lpie_exit
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
