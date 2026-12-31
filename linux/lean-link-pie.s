# SPDX-License-Identifier: Apache-2.0
# Offline linker for the fixed Lean 4 / Mathlib x86-64 musl PIE suite.
# Only the eight reviewed layout digests below can enter the ELF reader.
# System V register convention internally. Both hosts emit the same bytes.
.intel_syntax noprefix

.bss
.balign 16
pie_sum:        .skip 32
pie_plan:       .skip 8
pie_records:    .skip 8
pie_output:     .skip 8
pie_outpath:    .skip 8
pie_args:       .skip 8
pie_count:      .skip 4
pie_size:       .skip 4
pie_delta:      .skip 4
pie_text:       .skip 4
pie_limit:      .skip 4
pie_members:    .skip 4
pie_sections:   .skip 4
pie_relocs:     .skip 4
pie_relaxed:    .skip 4
pie_pending:    .skip 4
pie_input:      .skip 8
pie_filesize:   .skip 8
pie_end:        .skip 8
pie_object:     .skip 8
pie_objlen:     .skip 8
pie_shdr:       .skip 8
pie_member:     .skip 8
pie_sym:        .skip 8
pie_code:       .skip 8
pie_code_size:  .skip 8
pie_vaddr:      .skip 8

.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.ifdef WIN64
pie_opt: .short 45,45,104,101,108,112,0
.else
pie_opt: .asciz "--help"
.endif
pie_help:
    .ascii "Usage: lean-link-pie MAP NEW-BINARY INPUT1 INPUT2 ...\n"
    .ascii "Fixed Linux x86-64 musl layouts only. Supply objects and indexed\n"
    .asciz "archives in the documented order. No existing file is replaced.\n"
pie_open_error:  .asciz "Cannot read a complete regular input file.\n"
pie_mem_error:   .asciz "Unable to allocate memory for the link.\n"
pie_plan_error:  .asciz "Unrecognized or inconsistent PIE layout.\n"
pie_src_error:   .asciz "Input length or SHA-256 differs from the layout.\n"
pie_map_error:   .asciz "Invalid ELF section, symbol map or archive member.\n"
pie_rel_error:   .asciz "Unsupported or invalid ELF relocation.\n"
pie_hash_error:  .asciz "Output does not match the fixed Linux executable.\n"
pie_out_error:   .asciz "Cannot create or write a new output. Check free space and file name.\n"
pie_success:     .asciz "PASS - linked all executable sections and verified the complete Linux PIE.\n"
.balign 4
pie_profiles:
    # shell
    .long 146576212
    .byte 0x40,0x31,0x13,0xf0,0x9e,0xd7,0x2d,0x43,0x3a,0x99,0xbd,0xd7,0xc3,0x68,0xef,0x96,0xf1,0xee,0xa6,0x4c,0x18,0xf0,0x2e,0x81,0xee,0xcd,0x56,0xe3,0xf3,0x0a,0xc3,0x79
    # lake
    .long 153971136
    .byte 0xd1,0xce,0x7f,0x71,0x5e,0x4e,0x1b,0xc2,0xd8,0x53,0x90,0x27,0x02,0x7e,0xcc,0x91,0xc0,0x12,0x18,0x3e,0x30,0xbc,0xaf,0x7a,0x1a,0xb6,0x41,0x2e,0x95,0xdf,0x41,0x80
    # ir
    .long 146658296
    .byte 0xb6,0x9f,0x3d,0xc6,0xc5,0xdd,0x8d,0xe2,0xb4,0xa0,0x60,0xd9,0x87,0x7d,0xcf,0xc7,0x0d,0x8f,0x3e,0x94,0x98,0xd3,0x7a,0x38,0xe8,0xdc,0xe0,0xc9,0xa1,0xad,0xca,0x00
    # checker
    .long 146785220
    .byte 0x76,0x78,0xb8,0xbb,0x58,0x80,0x35,0x40,0xfa,0x40,0xf6,0xed,0xc6,0x3c,0x0c,0xfa,0xcf,0xdf,0x93,0x44,0x57,0x35,0xdd,0x63,0x53,0x72,0x29,0xb6,0x97,0x29,0x8c,0xfa
    # export
    .long 146972148
    .byte 0xdb,0xfe,0x37,0x98,0x63,0x9d,0xd4,0x63,0x78,0xa0,0xcd,0x59,0x00,0xbd,0x2c,0x57,0x41,0xca,0x64,0x70,0x87,0x07,0x7d,0x17,0xe8,0xbc,0xe1,0xca,0x4b,0xb7,0x9f,0x4c
    # leanc
    .long 146582980
    .byte 0x8b,0xaa,0xa4,0x2a,0x2b,0xcf,0xdc,0x8f,0x95,0xac,0x25,0x6e,0x08,0x9c,0xf8,0xb0,0x2d,0x0b,0x60,0xde,0xfd,0x3d,0x70,0x68,0x36,0x00,0xf2,0x60,0xe4,0x84,0x95,0x1b
    # everything
    .long 102944032
    .byte 0x54,0xfe,0xb4,0x07,0x49,0x34,0x94,0xa1,0xde,0x69,0x3a,0x2f,0x56,0x6b,0x8b,0x4c,0xa7,0x39,0x64,0xf9,0x4f,0x6b,0x82,0xde,0xcf,0x47,0xa3,0x18,0xe5,0x9c,0x8f,0xc8
    # xor3, the small end-to-end sample
    .long 4120
    .byte 0x29,0x52,0xed,0x8d,0x22,0x60,0xb5,0x03,0x74,0x94,0xbc,0xa8,0xc3,0xd7,0xa4,0xfd,0x80,0xe4,0x2f,0x6b,0x57,0x1f,0x00,0x56,0x7d,0x7b,0x3c,0xfc,0x21,0x05,0x72,0x6d
    .long 0

.text
.include "linux/pie-io.inc"

# EDI = argc, RSI = argv. Each file lives until process exit. Only the
# current input plus bounded offset tables are referenced during decoding.
.Lpie_main:
    cld
    cmp edi,2
    jne 2f
    mov rsi,[rsi+8]
    lea rdi,[rip+pie_opt]
.ifdef WIN64
    mov ecx,7
1:  lodsw
    cmp ax,[rdi]
    jne .Lpie_usage
    add rdi,2
.else
    mov ecx,7
1:  lodsb
    cmp al,[rdi]
    jne .Lpie_usage
    inc rdi
.endif
    dec ecx
    jnz 1b
    lea rsi,[rip+pie_help]
    xor ebx,ebx
    jmp .Lpie_exit
2:  cmp edi,6
    je 3f
    cmp edi,13
    jb .Lpie_usage
    cmp edi,14
    ja .Lpie_usage
3:  sub edi,3
    mov [rip+pie_count],edi
    mov rax,[rsi+16]
    mov [rip+pie_outpath],rax
    lea rax,[rsi+24]
    mov [rip+pie_args],rax
    mov rdi,[rsi+8]
    mov esi,167772160
    call .Lpie_load
    mov r15,rax
    mov [rip+pie_plan],rax
    mov r14,rdx
    mov rdi,rax
    mov rsi,rdx
    lea rdx,[rip+pie_sum]
    call mathlib_sha256
    lea rbx,[rip+pie_profiles]
1:  mov eax,[rbx]
    test eax,eax
    jz .Lpie_plan_bad
    cmp rax,r14
    jne 2f
    lea rsi,[rbx+4]
    lea rdi,[rip+pie_sum]
    mov ecx,4
    repe cmpsq
    je 3f
2:  add rbx,36
    jmp 1b
3:  movabs rax,0x3150414d3436504c    # "LP64MAP1"
    cmp [r15],rax
    jne .Lpie_plan_bad
    cmp [r15+8],r14d
    jne .Lpie_plan_bad
    mov eax,[r15+16]
    cmp eax,[rip+pie_count]
    jne .Lpie_usage
    mov edi,[r15+12]
    mov [rip+pie_size],edi
    cmp edi,536870912
    ja .Lpie_plan_bad
    call .Lpie_reserve
    mov [rip+pie_output],rax
    mov rdi,rax
    mov esi,[r15+56]
    add rsi,r15
    mov [rip+pie_records],rsi
    mov ecx,[r15+32]
    mov [rip+pie_text],ecx
    mov eax,[r15+40]
    mov [rip+pie_delta],eax
    mov eax,[r15+44]
    mov [rip+pie_limit],eax
    add eax,[r15+48]
    jc .Lpie_plan_bad
    cmp eax,[r15+12]
    ja .Lpie_plan_bad
    mov edx,[r15+12]
    sub edx,eax
    add edx,ecx
    add edx,[r15+56]
    cmp edx,r14d
    jne .Lpie_plan_bad
    # Only the prefix and suffix outside all executable sections exist
    # in the layout. The instruction ranges are populated below.
    rep movsb
    mov ecx,[r15+36]
    mov al,0xcc
    rep stosb
    mov edi,[r15+44]
    add edi,[r15+48]
    mov ecx,[r15+12]
    sub ecx,edi
    add rdi,[rip+pie_output]
    rep movsb
    lea r12,[r15+96]
    mov r13,[rip+pie_args]

.Lpie_file:
    lea rax,[r12+48]
    cmp rax,[rip+pie_records]
    ja .Lpie_plan_bad
    mov rdi,[r13]
    mov esi,[r12]
    call .Lpie_load
    cmp edx,[r12]
    jne .Lpie_src_bad
    mov [rip+pie_input],rax
    mov [rip+pie_filesize],rdx
    mov rdi,rax
    mov rsi,rdx
    lea rdx,[rip+pie_sum]
    call mathlib_sha256
    lea rsi,[r12+16]
    lea rdi,[rip+pie_sum]
    mov ecx,4
    repe cmpsq
    jne .Lpie_src_bad
    mov eax,[r12+8]
    add rax,r12
    cmp rax,[rip+pie_records]
    ja .Lpie_plan_bad
    mov [rip+pie_end],rax
    mov ebx,[r12+4]
    mov r14d,[r12+12]
    test r14d,r14d
    jz 1f
    mov rax,[rip+pie_input]
    movabs rcx,0x0a3e686372613c21    # "!<arch>\n"
    cmp [rax],rcx
    jne .Lpie_bad
1:  add r12,48
    test ebx,ebx
    jz .Lpie_next_file
.Lpie_member_loop:
    call .Lpie_member
    dec ebx
    jnz .Lpie_member_loop
.Lpie_next_file:
    cmp r12,[rip+pie_end]
    jne .Lpie_plan_bad
    add r13,8
    dec dword ptr [rip+pie_count]
    jnz .Lpie_file
    cmp r12,[rip+pie_records]
    jne .Lpie_plan_bad
    mov eax,[rip+pie_members]
    cmp eax,[r15+20]
    jne .Lpie_bad
    mov eax,[rip+pie_sections]
    cmp eax,[r15+24]
    jne .Lpie_bad
    mov eax,[rip+pie_relocs]
    cmp eax,[r15+28]
    jne .Lpie_badrel
    mov eax,[rip+pie_relaxed]
    cmp eax,[r15+60]
    jne .Lpie_badrel
    call .Lpie_plt
    mov rdi,[rip+pie_output]
    mov esi,[rip+pie_size]
    lea rdx,[rip+pie_sum]
    call mathlib_sha256
    lea rsi,[r15+64]
    lea rdi,[rip+pie_sum]
    mov ecx,4
    repe cmpsq
    jne .Lpie_hash_bad
    # Do not open the destination until the complete image is verified.
    mov rdi,[rip+pie_outpath]
    mov rsi,[rip+pie_output]
    mov edx,[rip+pie_size]
    call .Lpie_write
    lea rsi,[rip+pie_success]
    xor ebx,ebx
    jmp .Lpie_exit

.include "linux/pie-input.inc"
.include "linux/pie-rela.inc"

.Lpie_usage:
    lea rsi,[rip+pie_help]
    mov ebx,2
    jmp .Lpie_exit
.Lpie_open_bad:
    lea rsi,[rip+pie_open_error]
    jmp .Lpie_fail
.Lpie_mem_bad:
    lea rsi,[rip+pie_mem_error]
    jmp .Lpie_fail
.Lpie_plan_bad:
    lea rsi,[rip+pie_plan_error]
    jmp .Lpie_fail
.Lpie_src_bad:
    lea rsi,[rip+pie_src_error]
    jmp .Lpie_fail
.Lpie_bad:
    lea rsi,[rip+pie_map_error]
    jmp .Lpie_fail
.Lpie_badrel:
    lea rsi,[rip+pie_rel_error]
    jmp .Lpie_fail
.Lpie_hash_bad:
    lea rsi,[rip+pie_hash_error]
    jmp .Lpie_fail
.Lpie_out_bad:
    lea rsi,[rip+pie_out_error]
.Lpie_fail:
    mov ebx,1
    jmp .Lpie_exit

.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
