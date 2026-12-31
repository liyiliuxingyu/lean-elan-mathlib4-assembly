# SPDX-License-Identifier: Apache-2.0
# CLI for the same Windows library builder on both x86-64 hosts.
# Size and digest are supplied independently of the archive source.
.bss
.balign 8
la_expect: .skip 32
la_actual: .skip 32
la_bytes:  .skip 8
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
la_option: .asciz "archive"
la_match: .asciz "PASS - assembled and verified the complete library input.\n"
.text
.Lla_read:
    .ifdef WIN64
    lodsw
    movzx eax,ax
    .else
    lodsb
    movzx eax,al
    .endif
    ret
.Lla_group:
    xor edx,edx
1:  call .Lla_read
    cmp eax,127
    ja .Lpie_usage
    lea r8,[rip+di_digits]
    movzx eax,byte ptr [r8+rax]
    cmp eax,15
    ja .Lpie_usage
    shl edx,4
    or edx,eax
    dec ecx
    jnz 1b
    ret
.Lla_end:
    call .Lla_read
    test eax,eax
    jnz .Lpie_usage
    ret
.Lla_main:
    lea rdi,[rip+la_option]
    call .Lrt_equal
    jne .Lpie_usage
    mov rsi,[rip+rt_argv]
    mov rsi,[rsi+16]
    mov ecx,8
    call .Lla_group
    call .Lla_end
    cmp edx,20
    jb .Lpie_usage
    cmp edx,64*1024*1024
    ja .Lpie_usage
    mov [rip+la_bytes],rdx
    mov rsi,[rip+rt_argv]
    mov rsi,[rsi+24]
    lea rdi,[rip+la_expect]
    mov r9d,32
1:  mov ecx,2
    call .Lla_group
    mov [rdi],dl
    inc rdi
    dec r9d
    jnz 1b
    call .Lla_end
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+32]
    mov esi,128*1024*1024
    call .Lpie_load
    mov [rip+rt_text],rax
    mov [rip+rt_len],rdx
    mov edi,[rip+la_bytes]
    call .Lpie_reserve
    mov [rip+rt_data],rax
    mov rdi,[rip+rt_text]
    mov rsi,[rip+rt_len]
    mov rdx,rax
    mov rcx,[rip+la_bytes]
    call lean_build_dependency
    call .Lrt_positive
    cmp rax,[rip+la_bytes]
    jne .Lrt_mismatch
    mov rdi,[rip+rt_data]
    mov rsi,rax
    lea rdx,[rip+la_actual]
    call mathlib_sha256
    lea rdi,[rip+la_expect]
    lea rsi,[rip+la_actual]
    mov ecx,32
    repe cmpsb
    jne .Lrt_mismatch
    mov rdi,[rip+rt_argv]
    mov rdi,[rdi+40]
    mov rsi,[rip+rt_data]
    mov rdx,[rip+la_bytes]
    call .Lpie_write
    xor ebx,ebx
    lea rsi,[rip+la_match]
    jmp .Lpie_exit
