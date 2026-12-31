# SPDX-License-Identifier: Apache-2.0
# Read only. Recover instruction rows for one named, relocation-free function.
# The consumer must verify the target, calling convention and any dependencies.
.intel_syntax noprefix
.equ SCALAR_ELF,1
.equ PIE_TEXT_OUTPUT,1
.ifdef WIN64
.equ LEANASM_COFF,1
.section .rdata,"dr"
.else
.section .rodata
.endif
fn_digits: .ascii "0123456789abcdef"
fn_help:
    .ascii "Usage: lean-slice INPUT.o SYMBOL NEW.inc [ORIGIN]\n"
    .ascii "Recover Intel .image64 instruction rows for a defined x86-64 function.\n"
    .ascii "ORIGIN is an optional eight-digit hex file offset (default: original).\n"
    .ascii "Requires a known size and no relocations in the range. Use trusted\n"
    .asciz "ELF64 or AMD64 COFF only. Reassemble and verify before use.\n"
fn_good: .asciz "PASS - recovered and re-encoded the complete function.\n"
fn_bad: .asciz "Invalid object or missing, ambiguous or unsupported function boundary.\n"
fn_rel: .asciz "Function overlaps a relocation. Recover the whole object instead.\n"
fn_instruction: .asciz "Cannot recover an exact instruction within the function boundary.\n"
fn_open: .asciz "Cannot read a regular object file (limit 16 MiB).\n"
fn_full: .asciz "Object or function too large, or memory unavailable.\n"
fn_write: .asciz "Cannot write output. Supply a new file name.\n"

.bss
.balign 8
fn_argv:    .skip 8
fn_output:  .skip 8
fn_range:   .skip 8
fn_start:   .skip 4
fn_length:  .skip 4
fn_origin:  .skip 4
fn_set:     .skip 4
fn_n:       .skip 4
fn_pdata:   .skip 4
fn_xdata:   .skip 4
fn_name:    .skip 4097
fn_line:    .skip 224

.include "lean4/amd64-decode.inc"
.include "lean4/amd64-encode.inc"
.include "lean4/amd64-render.inc"
.include "lean4/image-layout.inc"
.include "linux/pie-io.inc"

.text
.macro fn_char
    xor eax,eax
.ifdef WIN64
    lodsw
.else
    lodsb
.endif
.endm
.Lpie_main:
    cld
    mov [rip+fn_argv],rsi
    cmp edi,2
    je .Lfn_help
    cmp edi,4
    je .Lfn_name
    cmp edi,5
    jne .Lpie_usage
    mov rsi,[rsi+32]
    mov ecx,8
    xor edx,edx
1:  fn_char
    sub eax,'0'
    cmp eax,9
    jbe 2f
    add eax,'0'
    or eax,32
    sub eax,'a'
    cmp eax,5
    ja .Lpie_usage
    add eax,10
2:  shl edx,4
    or edx,eax
    dec ecx
    jnz 1b
    fn_char
    test eax,eax
    jnz .Lpie_usage
    mov [rip+fn_origin],edx
    mov dword ptr [rip+fn_set],1
.Lfn_name:
    mov rsi,[rip+fn_argv]
    mov rsi,[rsi+16]
    lea rdi,[rip+fn_name]
    xor ecx,ecx
1:  fn_char
    test eax,eax
    jz 2f
    cmp eax,33
    jb .Lpie_usage
    cmp eax,126
    ja .Lpie_usage
    inc ecx
    cmp ecx,4096
    ja .Lpie_usage
    stosb
    jmp 1b
2:  test ecx,ecx
    jz .Lpie_usage
    mov [rip+fn_n],ecx
    mov rax,[rip+fn_argv]
    mov rdi,[rax+8]
    mov esi,IM_MAX
    call .Lpie_load
    mov rdi,rax
    mov rsi,rdx
    call .Lim_layout
    cmp dword ptr [rip+im_type],IM_ELF
    je .Lfn_elf
    jmp .Lfn_coff

.Lfn_help:
    mov rsi,[rsi+8]
    lea rdi,[rip+fn_option]
1:  fn_char
    cmp eax,127
    ja .Lpie_usage
    cmp al,[rdi]
    jne .Lpie_usage
    inc rdi
    test al,al
    jnz 1b
    xor ebx,ebx
    lea rsi,[rip+fn_help]
    jmp .Lpie_exit
fn_option: .asciz "--help"
.Lpie_usage:
    mov ebx,2
    lea rsi,[rip+fn_help]
    jmp .Lpie_exit
.Lpie_open_bad:
    lea rsi,[rip+fn_open]
    jmp .Lfn_error
.Lim_full:
.Lpie_mem_bad:
    lea rsi,[rip+fn_full]
    jmp .Lfn_error
.Lpie_out_bad:
    lea rsi,[rip+fn_write]
    jmp .Lfn_error
.Lfn_reloc:
    lea rsi,[rip+fn_rel]
    jmp .Lfn_error
.Lfn_code:
    lea rsi,[rip+fn_instruction]
    jmp .Lfn_error
.Lim_bad:
    lea rsi,[rip+fn_bad]
.Lfn_error:
    mov ebx,1
    jmp .Lpie_exit

.include "lean4/function-range.inc"

# Confirm the selected range and exclude every touching 32-bit fixup.
.Lfn_emit:
    mov r15,[rip+fn_range]
    test r15,r15
    jz .Lim_bad
    mov r14d,[rip+fn_length]
    test r14d,r14d
    jz .Lim_bad
    cmp r14d,262144
    ja .Lim_full
    mov ebp,[rip+fn_start]
    mov r12d,ebp
    add r12d,r14d
    jc .Lim_bad
    cmp r12d,[r15+IS_SIZE]
    ja .Lim_bad
    mov r13,[r15+IS_REL]
    mov ebx,[r15+IS_NREL]
1:  test ebx,ebx
    jz 3f
    call .Lim_fixup
    cmp eax,r12d
    jae 3f
    add eax,4
    cmp eax,ebp
    ja .Lfn_reloc
    add r13,10
    cmp dword ptr [rip+im_type],IM_COFF
    je 2f
    add r13,14
2:  dec ebx
    jmp 1b
3:  add ebp,[r15+IS_START]
    mov r12,[rip+im_in]
    add r12,rbp
    mov ebx,ebp
    cmp dword ptr [rip+fn_set],0
    je 4f
    mov ebx,[rip+fn_origin]
4:  mov eax,ebx
    add eax,r14d
    jc .Lim_bad
    imul edi,r14d,240
    call .Lpie_reserve
    mov [rip+fn_output],rax
    mov r15,rax
.Lfn_next:
    mov rdi,r12
    mov esi,r14d
    lea rdx,[rip+fn_line]
    mov ecx,224
    call lean_asm_render_x64
    test eax,eax
    jz .Lfn_code
    cmp eax,r14d
    ja .Lfn_code
    mov ebp,eax
    lea rdi,[r15+8]
    mov edx,ebx
    lea rsi,[rip+fn_digits]
    mov ecx,8
1:  mov eax,edx
    and eax,15
    mov al,[rsi+rax]
    dec rdi
    mov [rdi],al
    shr edx,4
    dec ecx
    jnz 1b
    add rdi,8
    lea rsi,[rip+fn_line]
    mov ecx,224
2:  lodsb
    test al,al
    jz 3f
    stosb
    dec ecx
    jnz 2b
    jmp .Lfn_code
3:  mov al,10
    stosb
    mov r15,rdi
    add r12,rbp
    add ebx,ebp
    sub r14d,ebp
    jnz .Lfn_next
    mov rax,[rip+fn_argv]
    mov rdi,[rax+24]
    mov rsi,[rip+fn_output]
    mov rdx,r15
    sub rdx,rsi
    call .Lpie_write
    xor ebx,ebx
    lea rsi,[rip+fn_good]
    jmp .Lpie_exit
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
