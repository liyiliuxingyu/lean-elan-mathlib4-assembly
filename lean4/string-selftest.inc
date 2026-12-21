# SPDX-License-Identifier: Apache-2.0
# Included in lean-runtime-check. All values here use the internal ABI.
.section .rodata
.Lsample: .byte 0x41,0,0xe4,0xb8,0xad,0xf0,0x9f,0x98,0x80
.Lill:    .byte 0xed,0xa0,0x80,0x41,0xf0,0x9f,0x98
.Lfixed:  .byte 0xef,0xbf,0xbd,0x41,0xef,0xbf,0xbd,0
.Lmax_u:  .asciz "18446744073709551615"
.text
.Lbad_size:
    lea rdi,[rip+.Lsample]
    mov rsi,-1
    xor edx,edx
    call lean_mk_string_unchecked
    jmp .Lfail
.Lbad_position:
    lea rdi,[rip+.Lsample]
    mov esi,9
    call lean_mk_string_from_bytes
    mov rdi,rax
    mov esi,7                           # interior of U+4E2D
    call lean_string_utf8_get_bang
    jmp .Lfail

.Lstring_test:
    mov ebp,30
    empty
    lea rdi,[rip+.Lsample]
    mov esi,9
    call lean_mk_string_from_bytes
    mov r12,rax
    require "qword ptr [rax+8]",10
    require "qword ptr [rax+16]",10
    require "qword ptr [rax+24]",4
    mov rdi,r12
    mov esi,3
    call lean_string_utf8_get
    require eax,0
    mov rdi,r12
    mov esi,5
    call lean_string_utf8_get_opt
    require "qword ptr [rax+8]",0x9c5b
    mov rdi,rax
    call lean_dec
    mov rdi,r12
    mov esi,7
    call lean_string_utf8_get_opt
    require rax,1
    mov rdi,r12
    mov esi,5
    call lean_string_utf8_next
    require rax,11
    mov rdi,r12
    mov rsi,rax
    call lean_string_utf8_get_bang
    require eax,0x1f600
    mov rdi,r12
    mov esi,19
    call lean_string_utf8_prev
    require rax,11
    mov rdi,r12
    mov esi,19
    call lean_string_is_valid_pos
    require eax,1

    inc ebp
    mov rdi,r12
    call lean_string_to_utf8
    mov r13,rax
    require "qword ptr [rax+8]",9
    mov rdi,rax
    call lean_string_validate_utf8
    require eax,1
    mov rdi,r13
    call lean_string_from_utf8_unchecked
    mov rdi,rax
    call lean_string_data
    mov rdi,rax
    call lean_string_mk
    mov r14,rax
    mov rdi,r12
    mov rsi,r14
    call lean_string_eq_cold
    require eax,1
    mov rdi,r14
    call lean_dec
    mov rdi,r13
    call lean_dec

    inc ebp
    mov rdi,r12
    call lean_inc
    mov rdi,r12
    mov esi,5
    mov edx,'?'
    call lean_string_utf8_set
    mov r13,rax
    require "qword ptr [rax+8]",8
    require "byte ptr [rax+34]",'?'
    require "byte ptr [r12+34]",0xe4
    mov rdi,r13
    mov rsi,r12
    call lean_string_lt
    require eax,1
    mov rdi,r13
    mov esi,0x4e2d
    call lean_string_push
    mov rdi,rax
    mov rsi,r12
    call lean_string_append
    require "qword ptr [rax+8]",20
    require "qword ptr [rax+24]",9
    mov r13,rax
    mov rdi,r13
    mov esi,21
    mov edx,39
    call lean_string_utf8_extract
    mov r14,rax
    mov rdi,rax
    mov rsi,r12
    call lean_string_eq_cold
    require eax,1
    mov rdi,r14
    call lean_dec
    mov rdi,r13
    call lean_dec
    mov rdi,r12
    call lean_dec
    empty

    inc ebp
    lea rdi,[rip+.Lill]
    mov esi,7
    call lean_mk_string_from_bytes
    mov r12,rax
    require "qword ptr [rax+24]",3
    require "qword ptr [rax+8]",8
    mov rax,[rax+32]
    require rax,"[rip+.Lfixed]"
    mov rdi,r12
    call lean_dec
    mov rdi,-1
    call lean_string_of_usize
    mov r12,rax
    lea rdi,[rip+.Lmax_u]
    call lean_mk_ascii_string_unchecked
    mov r13,rax
    mov rdi,r12
    mov rsi,r13
    call lean_string_eq_cold
    require eax,1
    mov rdi,r13
    call lean_dec
    mov rdi,r12
    call lean_dec
    empty
    xor edi,edi
    jmp .Lexit
