# SPDX-License-Identifier: Apache-2.0
# FIPS 180-4 SHA-256, scalar integer implementation for x86-64 System V.
.intel_syntax noprefix
.text

# void mathlib_sha256(const uint8_t *data, size_t len, uint8_t digest[32])
# Input may be unaligned or empty. No heap, global writable state or CPU extensions.
.globl mathlib_sha256
.type mathlib_sha256,@function
mathlib_sha256:
    .cfi_startproc
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-16
    push r13
    .cfi_adjust_cfa_offset 8
    .cfi_offset r13,-24
    push r14
    .cfi_adjust_cfa_offset 8
    .cfi_offset r14,-32
    push r15
    .cfi_adjust_cfa_offset 8
    .cfi_offset r15,-40
    sub rsp, 168                      # 32-byte state, 128-byte final blocks, alignment
    .cfi_adjust_cfa_offset 168
    mov r12, rdi                      # next input block
    mov r13, rsi                      # remaining byte count
    lea r14, [rsi*8]                  # total bit count modulo 2^64
    mov r15, rdx
    lea rdi, [rsp]
    lea rsi, [rip + .Linitial]
    mov ecx, 4
    rep movsq
.Lblock:
    cmp r13, 64
    jb .Lpad
    mov rdi, r12
    mov rsi, rsp
    call .Lcompress
    add r12, 64
    sub r13, 64
    jmp .Lblock
.Lpad:
    lea rdi, [rsp + 32]
    xor eax, eax
    mov ecx, 16
    rep stosq
    lea rdi, [rsp + 32]
    mov rsi, r12
    mov rcx, r13
    rep movsb
    mov byte ptr [rdi], 0x80
    bswap r14
    lea rdi, [rsp + 32]
    mov rsi, rsp
    cmp r13, 56
    jb .Llast
    call .Lcompress
    lea rdi, [rsp + 96]
    mov rsi, rsp
.Llast:
    mov [rdi + 56], r14
    call .Lcompress
    xor ecx, ecx
.Ldigest:
    mov eax, [rsp + rcx*4]
    bswap eax
    mov [r15 + rcx*4], eax
    inc ecx
    cmp ecx, 8
    jb .Ldigest
    add rsp, 168
    .cfi_adjust_cfa_offset -168
    pop r15
    .cfi_restore r15
    .cfi_adjust_cfa_offset -8
    pop r14
    .cfi_restore r14
    .cfi_adjust_cfa_offset -8
    pop r13
    .cfi_restore r13
    .cfi_adjust_cfa_offset -8
    pop r12
    .cfi_restore r12
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size mathlib_sha256,.-mathlib_sha256

# Compute T1 in h, then update d and h. Passing rotated register names to the
# next round implements the six shifts between a..h without moving six values.
.macro round a,b,c,d,e,f,g,h,i
    mov r12d, \e
    mov r13d, \e
    mov r14d, \e
    ror r12d, 6
    ror r13d, 11
    ror r14d, 25
    xor r12d, r13d
    xor r12d, r14d                    # Sigma1(e)
    add \h, r12d
    mov r12d, \f
    xor r12d, \g
    and r12d, \e
    xor r12d, \g                      # Ch(e,f,g)
    add \h, r12d
    add \h, [rsi + r15*4 + 4*\i]     # K[t]
    add \h, [rsp + r15*4 + 4*\i]     # W[t]
    add \d, \h
    mov r12d, \a
    mov r13d, \a
    mov r14d, \a
    ror r12d, 2
    ror r13d, 13
    ror r14d, 22
    xor r12d, r13d
    xor r12d, r14d                    # Sigma0(a)
    add \h, r12d
    mov r12d, \a
    and r12d, \b
    mov r13d, \a
    xor r13d, \b
    and r13d, \c
    xor r12d, r13d                    # Maj(a,b,c)
    add \h, r12d
.endm

.type .Lcompress,@function
.Lcompress:
    .cfi_startproc
    push rbx
    .cfi_adjust_cfa_offset 8
    .cfi_offset rbx,-16
    push r12
    .cfi_adjust_cfa_offset 8
    .cfi_offset r12,-24
    push r13
    .cfi_adjust_cfa_offset 8
    .cfi_offset r13,-32
    push r14
    .cfi_adjust_cfa_offset 8
    .cfi_offset r14,-40
    push r15
    .cfi_adjust_cfa_offset 8
    .cfi_offset r15,-48
    sub rsp, 256
    .cfi_adjust_cfa_offset 256
    xor ecx, ecx
.Lread:
    mov eax, [rdi + rcx*4]
    bswap eax
    mov [rsp + rcx*4], eax
    inc ecx
    cmp ecx, 16
    jb .Lread
.Lschedule:
    mov r8d, [rsp + rcx*4 - 4*15]
    mov eax, r8d
    mov edx, r8d
    ror eax, 7
    ror edx, 18
    shr r8d, 3
    xor eax, edx
    xor eax, r8d                      # sigma0(W[t-15])
    mov r8d, [rsp + rcx*4 - 4*2]
    mov edx, r8d
    mov r9d, r8d
    ror edx, 17
    ror r9d, 19
    shr r8d, 10
    xor edx, r9d
    xor edx, r8d                      # sigma1(W[t-2])
    add eax, edx
    add eax, [rsp + rcx*4 - 4*16]
    add eax, [rsp + rcx*4 - 4*7]
    mov [rsp + rcx*4], eax
    inc ecx
    cmp ecx, 64
    jb .Lschedule
    mov rdi, rsi                      # state for feed-forward after round 64
    lea rsi, [rip + .Lconstants]
    mov eax, [rdi]
    mov ebx, [rdi + 4]
    mov ecx, [rdi + 8]
    mov edx, [rdi + 12]
    mov r8d, [rdi + 16]
    mov r9d, [rdi + 20]
    mov r10d, [rdi + 24]
    mov r11d, [rdi + 28]
    xor r15d, r15d
.Lrounds:
    round eax,ebx,ecx,edx,r8d,r9d,r10d,r11d,0
    round r11d,eax,ebx,ecx,edx,r8d,r9d,r10d,1
    round r10d,r11d,eax,ebx,ecx,edx,r8d,r9d,2
    round r9d,r10d,r11d,eax,ebx,ecx,edx,r8d,3
    round r8d,r9d,r10d,r11d,eax,ebx,ecx,edx,4
    round edx,r8d,r9d,r10d,r11d,eax,ebx,ecx,5
    round ecx,edx,r8d,r9d,r10d,r11d,eax,ebx,6
    round ebx,ecx,edx,r8d,r9d,r10d,r11d,eax,7
    add r15d, 8
    cmp r15d, 64
    jb .Lrounds
    add [rdi], eax
    add [rdi + 4], ebx
    add [rdi + 8], ecx
    add [rdi + 12], edx
    add [rdi + 16], r8d
    add [rdi + 20], r9d
    add [rdi + 24], r10d
    add [rdi + 28], r11d
    add rsp, 256
    .cfi_adjust_cfa_offset -256
    pop r15
    .cfi_restore r15
    .cfi_adjust_cfa_offset -8
    pop r14
    .cfi_restore r14
    .cfi_adjust_cfa_offset -8
    pop r13
    .cfi_restore r13
    .cfi_adjust_cfa_offset -8
    pop r12
    .cfi_restore r12
    .cfi_adjust_cfa_offset -8
    pop rbx
    .cfi_restore rbx
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc
.size .Lcompress,.-.Lcompress

.section .rodata
.p2align 4
.Linitial:
    .long 0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a
    .long 0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19
.Lconstants:
    .long 0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5
    .long 0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5
    .long 0xd807aa98,0x12835b01,0x243185be,0x550c7dc3
    .long 0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174
    .long 0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc
    .long 0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da
    .long 0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7
    .long 0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967
    .long 0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13
    .long 0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85
    .long 0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3
    .long 0xd192e819,0xd6990624,0xf40e3585,0x106aa070
    .long 0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5
    .long 0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3
    .long 0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208
    .long 0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
.section .note.GNU-stack,"",@progbits
