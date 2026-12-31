# SPDX-License-Identifier: Apache-2.0
# Private parser ABI: RSI is a cursor in a NUL-checked, padded input and
# RDI is the next free output byte. Each accepted string writes at most
# two bytes per input byte. Up to 256 controls add under 10 KiB of headers.
.bss
.balign 8
rc_discard: .skip RC_LIMIT*2+4
.text

.macro need word
    lea rdx,[rip+\word]
    call .Lrc_test
    jne .Lrc_bad
.endm

# Only ASCII whitespace and whole-line or trailing // comments are skipped.
.Lrc_space:
    cmp byte ptr [rsi],32
    je .Lrc_bump
    cmp byte ptr [rsi],9
    je .Lrc_bump
    cmp byte ptr [rsi],10
    je .Lrc_bump
    cmp byte ptr [rsi],13
    je .Lrc_bump
    cmp word ptr [rsi],0x2f2f
    jne .Lrc_space_end
.Lrc_comment:
    inc rsi
    cmp byte ptr [rsi],0
    je .Lrc_space_end
    cmp byte ptr [rsi],10
    jne .Lrc_comment
.Lrc_bump:
    inc rsi
    jmp .Lrc_space
.Lrc_space_end:
    ret
.Lrc_comma:
    call .Lrc_space
    cmp byte ptr [rsi],','
    jne .Lrc_bad
    inc rsi
    ret

# Try to consume RDX's ASCII word. ZF means success. A partial match is
# never accepted as a prefix of a longer identifier.
.Lrc_test:
    call .Lrc_space
    xor ecx,ecx
1:  mov al,[rdx+rcx]
    test al,al
    jz 2f
    cmp al,[rsi+rcx]
    jne .Lrc_miss
    inc ecx
    jmp 1b
2:  movzx eax,byte ptr [rsi+rcx]
    cmp al,'_'
    je .Lrc_miss
    sub eax,'0'
    cmp eax,9
    jbe .Lrc_miss
    add eax,'0'
    or eax,32
    sub eax,'a'
    cmp eax,25
    jbe .Lrc_miss
    add rsi,rcx
    xor eax,eax
    ret
.Lrc_miss:
    or eax,1
    ret

# R9 names the first entry. Its non-string part is R8 bytes wide.
# On return R9 points just beyond the selected spelling.
.Lrc_pick:
    cmp byte ptr [r9],0
    je .Lrc_bad
    mov rdx,r9
    call .Lrc_test
    je 2f
1:  inc r9
    cmp byte ptr [r9-1],0
    jne 1b
    add r9,r8
    jmp .Lrc_pick
2:  lea r9,[r9+rcx+1]
    ret

# Nonnegative decimal integer. Keep the bound inside the loop so
# arbitrarily long input cannot wrap.
.Lrc_uint:
    call .Lrc_space
    xor eax,eax
    xor ecx,ecx
1:  movzx edx,byte ptr [rsi]
    sub edx,'0'
    cmp edx,9
    ja 2f
    imul eax,eax,10
    add eax,edx
    cmp eax,65535
    ja .Lrc_bad
    inc ecx
    cmp ecx,5
    ja .Lrc_bad
    inc rsi
    jmp 1b
2:  test ecx,ecx
    jz .Lrc_bad
    ret
.Lrc_rect:
    call .Lrc_uint
    test ax,ax
    js .Lrc_bad
    stosw
    call .Lrc_comma
    call .Lrc_uint
    test ax,ax
    js .Lrc_bad
    stosw
    call .Lrc_comma
    call .Lrc_uint
    test ax,ax
    jle .Lrc_bad
    stosw
    call .Lrc_comma
    call .Lrc_uint
    test ax,ax
    jle .Lrc_bad
    stosw
    ret

# R11D is the allowed context mask. A style may not contain a repeated bit.
.Lrc_read_flags:
    xor r10d,r10d
1:  lea r9,[rip+rc_flags]
    mov r8d,8
    call .Lrc_pick
    test [r9+4],r11d
    jz .Lrc_bad
    mov eax,[r9]
    test eax,r10d
    jnz .Lrc_bad
    or r10d,eax
    call .Lrc_space
    cmp byte ptr [rsi],'|'
    jne 2f
    inc rsi
    jmp 1b
2:  mov eax,r10d
    ret

# Validate shortest-form UTF-8 and encode UTF-16LE. Literal quotes and
# backslash escapes are outside the accepted RC subset.
.Lrc_string:
    call .Lrc_space
    lodsb
    cmp al,34
    jne .Lrc_bad
.Lrc_scalar:
    movzx eax,byte ptr [rsi]
    inc rsi
    cmp eax,34
    je .Lrc_terminated
    cmp eax,32
    jb .Lrc_bad
    cmp eax,92
    je .Lrc_bad
    cmp eax,127
    je .Lrc_bad
    jb .Lrc_unit
    cmp eax,0xc2
    jb .Lrc_bad
    cmp eax,0xe0
    jae 1f
    and eax,31
    mov ecx,1
    mov r8d,128
    jmp .Lrc_more
1:  cmp eax,0xf0
    jae 2f
    and eax,15
    mov ecx,2
    mov r8d,0x800
    jmp .Lrc_more
2:  cmp eax,0xf4
    ja .Lrc_bad
    and eax,7
    mov ecx,3
    mov r8d,0x10000
.Lrc_more:
    movzx edx,byte ptr [rsi]
    inc rsi
    sub edx,0x80
    cmp edx,63
    ja .Lrc_bad
    shl eax,6
    or eax,edx
    dec ecx
    jnz .Lrc_more
    cmp eax,r8d
    jb .Lrc_bad
    lea edx,[rax-0xd800]
    cmp edx,0x7ff
    jbe .Lrc_bad
    cmp eax,0x10ffff
    ja .Lrc_bad
    cmp eax,0x10000
    jb .Lrc_unit
    sub eax,0x10000
    mov edx,eax
    shr eax,10
    or eax,0xd800
    stosw
    mov eax,edx
    and eax,1023
    or eax,0xdc00
.Lrc_unit:
    stosw
    jmp .Lrc_scalar
.Lrc_terminated:
    xor eax,eax
    stosw
    ret

.Lrc_parse:
    need rc_pragma
    need rc_include
    need rc_language
    need rc_manifest
    need rc_dialog
    lea rbp,[rip+rc_dlg]
    mov dword ptr [rbp],0xffff0001
    lea rdi,[rbp+18]
    call .Lrc_rect
    need rc_style
    mov r11d,1
    call .Lrc_read_flags
    test al,64
    jz .Lrc_bad                       # DS_SETFONT
    mov [rbp+12],eax
    lea rdi,[rbp+30]
    lea rdx,[rip+rc_if]
    call .Lrc_test
    jne .Lrc_single
    need rc_caption
    mov r14,rdi
    cmp dword ptr [rip+rc_field],0
    jne 1f
    lea rdi,[rip+rc_discard]
1:  call .Lrc_string
    xchg rdi,r14
    need rc_else
    need rc_caption
    cmp dword ptr [rip+rc_field],0
    je 2f
    lea rdi,[rip+rc_discard]
2:  call .Lrc_string
    cmp dword ptr [rip+rc_field],0
    cmovne rdi,r14
    need rc_endif
    jmp .Lrc_face
.Lrc_single:
    need rc_caption
    call .Lrc_string
.Lrc_face:
    need rc_font
    mov rbp,rdi
    call .Lrc_uint
    test eax,eax
    jz .Lrc_bad
    mov [rbp],ax
    call .Lrc_comma
    add rdi,6
    call .Lrc_string
    cmp word ptr [rbp+6],0
    je .Lrc_bad
    call .Lrc_comma
    call .Lrc_uint
    cmp eax,1000
    ja .Lrc_bad
    mov [rbp+2],ax
    call .Lrc_comma
    call .Lrc_uint
    cmp eax,1
    ja .Lrc_bad
    mov [rbp+4],al
    call .Lrc_comma
    call .Lrc_uint
    cmp eax,255
    ja .Lrc_bad
    mov [rbp+5],al
    need rc_begin

.Lrc_item:
    lea rdx,[rip+rc_end]
    call .Lrc_test
    je .Lrc_done
    cmp word ptr [rip+rc_dlg+16],256
    jae .Lrc_bad
    inc word ptr [rip+rc_dlg+16]
    lea r9,[rip+rc_controls]
    mov r8d,16
    call .Lrc_pick
    mov r12,r9
    add rdi,3
    and rdi,-4
    mov rbp,rdi
    mov ax,[r12]
    mov word ptr [rbp+24],-1
    mov [rbp+26],ax
    add rdi,28
    cmp ax,0x81
    je 1f
    call .Lrc_string
    call .Lrc_comma
    jmp 2f
1:  add rdi,2                           # empty edit text
2:  add rdi,2                           # creation data length zero
    mov r13,rdi
    call .Lrc_space
    cmp word ptr [rsi],0x312d           # -1 is for anonymous static labels
    jne .Lrc_id
    cmp dword ptr [r12],0x82
    jne .Lrc_bad
    add rsi,2
    mov dword ptr [rbp+20],-1
    jmp .Lrc_box
.Lrc_id:
    call .Lrc_uint
    test eax,eax
    jz .Lrc_bad
    cmp eax,65535
    jae .Lrc_bad
    lea rdx,[rip+rc_seen]
    bts dword ptr [rdx],eax
    jc .Lrc_bad
    mov [rbp+20],eax
.Lrc_box:
    call .Lrc_comma
    lea rdi,[rbp+12]
    call .Lrc_rect
    mov rdi,r13
    mov eax,[r12+4]
    call .Lrc_space
    cmp byte ptr [rsi],','
    jne .Lrc_accept
    inc rsi
    mov r11d,[r12+12]
    call .Lrc_read_flags
    or eax,[r12+8]
.Lrc_accept:
    mov [rbp+8],eax
    jmp .Lrc_item
.Lrc_done:
    call .Lrc_space
    cmp byte ptr [rsi],0
    jne .Lrc_bad
    cmp word ptr [rip+rc_dlg+16],0
    je .Lrc_bad
    ret
