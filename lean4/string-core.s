# Copyright (c) 2014 Microsoft Corporation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# String implementation for the standalone runtime. Semantics follow
# Lean 4.19.0 src/runtime/object.cpp. Internal calls use System V on both
# platforms. Capacity and size include the final NUL. Length counts scalars.
.intel_syntax noprefix
.section .rodata
.Lposition_error: .asciz "invalid String.Pos at String.get!"
.text
.macro strfn f
.globl \f
.type \f,@function
\f:
.endm
.macro finish f
.size \f,.-\f
.endm

# (borrowed bytes, byte count, scalar count). Unchecked constructors require
# valid UTF-8. They still check all allocation and size arithmetic.
strfn lean_mk_string_unchecked
    push rdi
    push rsi
    sub rsp,8
    add rsi,1
    jc lean_internal_panic_out_of_memory
    mov rdi,rsi
    call lean_alloc_string
    add rsp,8
    pop rcx
    pop rsi
    lea rdi,[rax+32]
    rep movsb
    mov byte ptr [rdi],0
    ret
finish lean_mk_string_unchecked

strfn lean_mk_string_from_bytes_unchecked
    push rdi
    push rsi
    sub rsp,8
    call lean_utf8_n_strlen
    mov rdx,rax
    add rsp,8
    pop rsi
    pop rdi
    jmp lean_mk_string_unchecked
finish lean_mk_string_from_bytes_unchecked

.macro count_z
    xor esi,esi
1:  cmp byte ptr [rdi+rsi],0
    je 2f
    inc rsi
    jmp 1b
2:
.endm

strfn lean_mk_ascii_string_unchecked
    count_z
    mov rdx,rsi
    jmp lean_mk_string_unchecked
finish lean_mk_ascii_string_unchecked

strfn lean_mk_string
    count_z
    jmp lean_mk_string_from_bytes
finish lean_mk_string

# Check once. Only the error path needs two additional passes, so valid
# strings get one allocation and one copy, including embedded U+0000.
strfn lean_mk_string_from_bytes
    push rbx
    push r12
    push r13
    sub rsp,16
    mov rbx,rdi
    mov r12,rsi
    mov qword ptr [rsp],0
    mov qword ptr [rsp+8],0
    mov rdx,rsp
    lea rcx,[rsp+8]
    call _ZN4lean13validate_utf8EPKhmRmS2_
    mov rdi,rbx
    mov rsi,r12
    mov rdx,[rsp+8]
    test al,al
    jz .Lrecover
    add rsp,16
    pop r13
    pop r12
    pop rbx
    jmp lean_mk_string_unchecked
.Lrecover:
    xor edx,edx
    call .Lrepair
    mov rdi,rax
    add rdi,1
    jc lean_internal_panic_out_of_memory
    mov rsi,rdi
    call lean_alloc_string
    mov r13,rax
    lea rdx,[rax+32]
    mov rdi,rbx
    mov rsi,r12
    call .Lrepair
    mov byte ptr [r13+32+rax],0
    mov rax,r13
    add rsp,16
    pop r13
    pop r12
    pop rbx
    ret
finish lean_mk_string_from_bytes

# (src, n, optional destination) -> (rax=byte count, rdx=scalar count).
# Replace a bad byte and its run of continuation bytes by one U+FFFD.
.Lrepair:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,16
    mov rbx,rdi
    mov r12,rsi
    mov r13,rdx
    xor r14d,r14d
    xor r15d,r15d
    mov qword ptr [rsp],0
    mov qword ptr [rsp+8],0
.Lrepair_next:
    cmp [rsp],r12
    jae .Lrepair_done
    mov rdi,rbx
    mov rsi,r12
    mov rdx,rsp
    call _ZN4lean17validate_utf8_oneEPKhmRm
    inc r15
    test al,al
    jz .Lreplace
    mov rsi,[rsp+8]
    mov rcx,[rsp]
    mov [rsp+8],rcx
    sub rcx,rsi
    lea rdi,[r13+r14]
    add r14,rcx
    jc lean_internal_panic_out_of_memory
    test r13,r13
    jz .Lrepair_next
    add rsi,rbx
    rep movsb
    jmp .Lrepair_next
.Lreplace:
    test r13,r13
    jz .Lcount_replacement
    mov word ptr [r13+r14],0xbfef
    mov byte ptr [r13+r14+2],0xbd
.Lcount_replacement:
    add r14,3
    jc lean_internal_panic_out_of_memory
    mov rcx,[rsp]
.Lskip_cont:
    inc rcx
    cmp rcx,r12
    jae .Lrepaired
    mov al,[rbx+rcx]
    and al,0xc0
    cmp al,0x80
    je .Lskip_cont
.Lrepaired:
    mov [rsp],rcx
    mov [rsp+8],rcx
    jmp .Lrepair_next
.Lrepair_done:
    mov rax,r14
    mov rdx,r15
    add rsp,16
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

strfn lean_string_from_utf8_unchecked
    mov rsi,[rdi+8]
    add rdi,24
    jmp lean_mk_string_from_bytes_unchecked
finish lean_string_from_utf8_unchecked

strfn lean_string_validate_utf8
    sub rsp,24
    mov qword ptr [rsp],0
    mov qword ptr [rsp+8],0
    mov rsi,[rdi+8]
    add rdi,24
    mov rdx,rsp
    lea rcx,[rsp+8]
    call _ZN4lean13validate_utf8EPKhmRmS2_
    add rsp,24
    ret
finish lean_string_validate_utf8

strfn lean_string_to_utf8
    push rdi
    mov rsi,[rdi+8]
    dec rsi
    mov rdx,rsi
    mov edi,1
    call lean_alloc_sarray
    pop rsi
    add rsi,32
    lea rdi,[rax+24]
    mov rcx,[rax+8]
    rep movsb
    ret
finish lean_string_to_utf8

strfn lean_string_eq_cold
    mov rcx,[rdi+8]
    xor eax,eax
    cmp rcx,[rsi+8]
    jne .Lneq
    add rdi,32
    add rsi,32
    repe cmpsb
    sete al
.Lneq:
    ret
finish lean_string_eq_cold

strfn lean_string_lt
    mov r8,[rdi+8]
    mov r9,[rsi+8]
    mov rcx,r8
    cmp rcx,r9
    cmova rcx,r9
    xor eax,eax
    dec rcx
    jz .Lprefix
    xchg rdi,rsi
    add rsi,32
    add rdi,32
    repe cmpsb
    jne .Ldiff
.Lprefix:
    cmp r8,r9
.Ldiff:
    setb al
    ret
finish lean_string_lt

strfn lean_string_hash
    lea rsi,[rdi+32]
    mov rdi,[rdi+8]
    dec rdi
    mov edx,11
    jmp _ZN4lean8hash_strEmPKhm
finish lean_string_hash

strfn lean_string_of_usize
    sub rsp,40
    mov rax,rdi
    lea rdi,[rsp+32]
    xor esi,esi
    mov ecx,10
.Ldigit:
    xor edx,edx
    div rcx
    add dl,'0'
    dec rdi
    mov [rdi],dl
    inc rsi
    test rax,rax
    jnz .Ldigit
    mov rdx,rsi
    call lean_mk_string_unchecked
    add rsp,40
    ret
finish lean_string_of_usize

# Reserve extra bytes on the owned argument. An object with rc=0 or a
# negative atomic reference count is never writable, even with spare space.
.Lreserve:
    mov rax,rdi
    add rsi,[rdi+8]
    jc lean_internal_panic_out_of_memory
    cmp dword ptr [rdi],1
    jne .Lcopy
    cmp rsi,[rdi+16]
    jbe .Linplace
    add rsi,[rdi+16]
    jc lean_internal_panic_out_of_memory
    jmp .Lgrow
.Lcopy:
    add rsi,rsi
    jc lean_internal_panic_out_of_memory
.Lgrow:
    push rbx
    push r12
    sub rsp,8
    mov rbx,rdi
    mov rdx,[rdi+24]
    mov rdi,[rdi+8]
    call lean_alloc_string
    mov r12,rax
    lea rdi,[rax+32]
    lea rsi,[rbx+32]
    mov rcx,[rbx+8]
    rep movsb
    mov rdi,rbx
    call lean_dec
    mov rax,r12
    add rsp,8
    pop r12
    pop rbx
.Linplace:
    ret

strfn lean_string_push
    push rbx
    push rsi
    sub rsp,8
    mov esi,5
    call .Lreserve
    mov rbx,rax
    mov rdi,[rax+8]
    lea rdi,[rax+rdi+31]
    mov esi,[rsp+8]
    call _ZN4lean19push_unicode_scalarEPcj
    mov eax,eax
    add rax,[rbx+8]
    mov [rbx+8],rax
    mov byte ptr [rbx+rax+31],0
    inc qword ptr [rbx+24]
    mov rax,rbx
    add rsp,16
    pop rbx
    ret
finish lean_string_push

# s1 is consumed, s2 is borrowed. If both arguments denote the same
# object, read the second half from the reserved copy of the first.
strfn lean_string_append
    push rdi
    push rsi
    sub rsp,8
    mov rsi,[rsi+8]
    dec rsi
    call .Lreserve
    add rsp,8
    pop rsi
    pop rdi
    cmp rsi,rdi
    cmove rsi,rax
    mov rcx,[rsi+8]
    dec rcx
    mov rdi,[rax+8]
    mov rdx,[rsi+24]
    add [rax+24],rdx
    add [rax+8],rcx
    lea rdi,[rax+rdi+31]
    add rsi,32
    rep movsb
    mov byte ptr [rdi],0
    ret
finish lean_string_append

# Character access on a valid Lean string. None is distinguished from
# U+0000 using a sentinel above the scalar range. Input positions are
# Nat byte offsets. String.get defaults to 'A', including at interior bytes.
.Lread:
    test sil,1
    jz .Lno_scalar
    shr rsi,1
    mov rdx,[rdi+8]
    dec rdx
    cmp rsi,rdx
    jae .Lno_scalar
    add rdi,32
    movzx ecx,byte ptr [rdi+rsi]
    mov eax,ecx
    cmp cl,0x80
    jb .Lread_done
    cmp cl,0xc2
    jb .Lno_scalar
    cmp cl,0xf4
    ja .Lno_scalar
.Ldecode:
    push rsi
    mov rsi,rdx
    mov rdx,rsp
    call _ZN4lean9next_utf8EPKcmRm
    pop rcx
.Lread_done:
    ret
.Lno_scalar:
    mov eax,-1
    ret

strfn lean_string_utf8_get
    sub rsp,8
    call .Lread
    add rsp,8
    cmp eax,-1
    jne .Lread_done
.Ldefault:
    mov eax,65
    ret
finish lean_string_utf8_get

strfn lean_string_utf8_get_fast_cold
    cmp rsi,rdx
    jae .Ldefault
    cmp cl,0xc2
    jb .Ldefault
    cmp cl,0xf4
    ja .Ldefault
    jmp .Ldecode
finish lean_string_utf8_get_fast_cold

strfn lean_string_utf8_get_opt
    sub rsp,8
    call .Lread
    cmp eax,-1
    je .Lnone
    lea rax,[rax+rax+1]
    mov [rsp],rax
    mov edi,1
    mov esi,1
    xor edx,edx
    call lean_alloc_ctor
    pop rcx
    mov [rax+8],rcx
    ret
.Lnone:
    mov eax,1
    add rsp,8
    ret
finish lean_string_utf8_get_opt

# As elsewhere in the freestanding kernel, panic terminates this process.
strfn lean_string_utf8_get_bang
    sub rsp,8
    call .Lread
    add rsp,8
    cmp eax,-1
    jne .Lread_done
    lea rdi,[rip+.Lposition_error]
    jmp lean_internal_panic
finish lean_string_utf8_get_bang

strfn lean_string_is_valid_pos
    xor eax,eax
    test sil,1
    jz .Lposition_done
    shr rsi,1
    cmp rsi,[rdi+8]
    jae .Lposition_done
    mov al,[rdi+rsi+32]
    and al,0xc0
    cmp al,0x80
    setne al
.Lposition_done:
    ret
finish lean_string_is_valid_pos

strfn lean_string_utf8_next
    test sil,1
    jz .Lbig_next
    shr rsi,1
    lea rax,[rsi+rsi+3]
    mov rcx,[rdi+8]
    dec rcx
    cmp rsi,rcx
    jae .Lnext_done
    movzx edx,byte ptr [rdi+rsi+32]
    mov rdi,rsi
    mov esi,edx
    jmp lean_string_utf8_next_fast_cold
.Lbig_next:
    mov rdi,rsi
    mov esi,3
    jmp lean_nat_add
finish lean_string_utf8_next

strfn lean_string_utf8_next_fast_cold
    lea rax,[rdi+rdi+3]
    cmp sil,0xc0
    jb .Lnext_done
    cmp sil,0xf8
    jae .Lnext_done
    add rax,2
    cmp sil,0xe0
    jb .Lnext_done
    add rax,2
    cmp sil,0xf0
    jb .Lnext_done
    add rax,2
.Lnext_done:
    ret
finish lean_string_utf8_next_fast_cold

strfn lean_string_utf8_prev
    test sil,1
    jz .Lbig_prev
    mov eax,1
    shr rsi,1
    cmp rsi,[rdi+8]
    jae .Lprev_done
.Lback:
    test rsi,rsi
    jz .Lprev_done
    dec rsi
    mov dl,[rdi+rsi+32]
    and dl,0xc0
    cmp dl,0x80
    je .Lback
    lea rax,[rsi+rsi+1]
.Lprev_done:
    ret
.Lbig_prev:
    mov rdi,rsi
    mov esi,3
    jmp lean_nat_sub
finish lean_string_utf8_prev

strfn lean_string_utf8_extract
    test sil,1
    jz .Lbig_extract
    test dl,1
    jz .Lbig_extract
    shr rsi,1
    shr rdx,1
    mov rcx,[rdi+8]
    dec rcx
    add rdi,32
    cmp rsi,rdx
    jae .Lempty
    cmp rsi,rcx
    jae .Lempty
    mov al,[rdi+rsi]
    and al,0xc0
    cmp al,0x80
    je .Lempty
    cmp rdx,rcx
    jae .Lto_end
    mov al,[rdi+rdx]
    and al,0xc0
    cmp al,0x80
    jne .Lsubstring
.Lto_end:
    mov rdx,rcx
.Lsubstring:
    add rdi,rsi
    sub rdx,rsi
    mov rsi,rdx
    jmp lean_mk_string_from_bytes_unchecked
.Lempty:
    xor esi,esi
    xor edx,edx
    jmp lean_mk_string_unchecked
.Lbig_extract:
    # Preserve the 4.19 choice of result, but return an owned reference.
    push rdi
    call lean_inc
    pop rax
    ret
finish lean_string_utf8_extract

strfn lean_string_utf8_set
    mov rax,rdi
    test sil,1
    jz .Lset_done
    mov r8,rsi
    shr r8,1
    mov rcx,[rdi+8]
    dec rcx
    cmp r8,rcx
    jae .Lset_done
    mov cl,[rdi+r8+32]
    test cl,cl
    js .Lwide
    cmp edx,128
    jae .Lset_copy
    cmp dword ptr [rdi],1
    jne .Lset_copy
    mov [rdi+r8+32],dl
.Lset_done:
    ret
.Lwide:
    cmp cl,0xc0
    jb .Lset_done
.Lset_copy:
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,16
    mov rbx,rdi
    mov r12,r8                         # start of old scalar
    mov r13d,edx
    call lean_string_utf8_next
    shr rax,1
    mov r14,[rbx+8]
    sub r14,rax                        # suffix size including NUL
    jb .Lbad_string
    mov [rsp+8],rax
    mov rdi,rsp
    mov esi,r13d
    call _ZN4lean19push_unicode_scalarEPcj
    mov r13d,eax
    mov rdi,r12
    add rdi,r13
    jc lean_internal_panic_out_of_memory
    add rdi,r14
    jc lean_internal_panic_out_of_memory
    mov rsi,rdi
    mov rdx,[rbx+24]
    call lean_alloc_string
    mov r15,rax
    lea rdi,[rax+32]
    lea rsi,[rbx+32]
    mov rcx,r12
    rep movsb
    mov rsi,rsp
    mov rcx,r13
    rep movsb
    mov rsi,[rsp+8]
    lea rsi,[rbx+rsi+32]
    mov rcx,r14
    rep movsb
    mov rdi,rbx
    call lean_dec
    mov rax,r15
    add rsp,16
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
.Lbad_string:
    lea rdi,[rip+.Lposition_error]
    call lean_internal_panic
finish lean_string_utf8_set

# A Lean Char is boxed as an immediate on a 64-bit host. Iterate without
# recursion or a temporary character vector. Both conversions take ownership.
strfn lean_string_data
    push rbx
    push r12
    push r13
    push r14
    sub rsp,8
    mov rbx,rdi
    mov r12,[rdi+8]
    lea r12,[r12+r12-1]
    mov r13d,1                         # []
.Llist_next:
    cmp r12,1
    je .Llist_done
    mov rdi,rbx
    mov rsi,r12
    call lean_string_utf8_prev
    mov r12,rax
    mov rdi,rbx
    mov rsi,rax
    call lean_string_utf8_get
    lea r14,[rax+rax+1]
    mov edi,1
    mov esi,2
    xor edx,edx
    call lean_alloc_ctor
    mov [rax+8],r14
    mov [rax+16],r13
    mov r13,rax
    jmp .Llist_next
.Llist_done:
    mov rdi,rbx
    call lean_dec
    mov rax,r13
    add rsp,8
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
finish lean_string_data

strfn lean_string_mk
    push rbx
    push r12
    push r13
    push r14
    sub rsp,8
    mov rbx,rdi
    mov r12,rdi
    xor r13d,r13d
    mov r14d,1
.Lmeasure:
    test r12b,1
    jnz .Lallocate
    mov esi,[r12+8]
    shr esi,1
    mov rdi,rsp
    call _ZN4lean19push_unicode_scalarEPcj
    mov eax,eax
    add r14,rax
    jc lean_internal_panic_out_of_memory
    inc r13
    mov r12,[r12+16]
    jmp .Lmeasure
.Lallocate:
    mov rdi,r14
    mov rsi,r14
    mov rdx,r13
    call lean_alloc_string
    mov r13,rax
    lea r14,[rax+32]
    mov r12,rbx
.Lencode:
    test r12b,1
    jnz .Lsequence_done
    mov esi,[r12+8]
    shr esi,1
    mov rdi,r14
    call _ZN4lean19push_unicode_scalarEPcj
    mov eax,eax
    add r14,rax
    mov r12,[r12+16]
    jmp .Lencode
.Lsequence_done:
    mov byte ptr [r14],0
    mov rdi,rbx
    call lean_dec
    mov rax,r13
    add rsp,8
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
finish lean_string_mk
.section .note.GNU-stack,"",@progbits
