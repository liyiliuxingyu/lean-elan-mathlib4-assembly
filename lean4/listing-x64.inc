# SPDX-License-Identifier: Apache-2.0
# Bounded Intel instruction columns. Both backends call this from the
# second pass of the same decoder, after checking instruction sizes.
# EAX -> eight hexadecimal digits. The output bound is checked by rcchar
# even in the final group of a very large section.
.Llist_hex:
    lea r8,[rip+rc_chars]
    mov ecx,8
1:  rol eax,4
    mov edx,eax
    and edx,15
    mov dl,[r8+rdx]
    rcchar dl
    dec ecx
    jnz 1b
    ret

.Llist_code:
    rcput list_code
    mov eax,r12d
    call .Lrc_number
.ifndef LEANASM_COFF
    rcput list_space
    mov eax,[r13]
    call .Lef_lookup
    call .Lrc_text
.endif
    rcput list_size
    mov eax,[r13+RC_LIST_SIZE]
    call .Lrc_number
    rcput rc_newline
    rcput list_column
    ret

# EAX is a section-relative offset, previously checked against the section size.
.Llist_offsets:
    mov r9d,eax
    call .Llist_hex
    rcput list_space
    mov eax,r9d
    add eax,[r13+RC_LIST_FILE]
    jc .Lrc_bad
    call .Llist_hex
    rcput list_space
    ret

# The decoder already proved 1 <= rc_length <= 15 and checked the end
# against the raw data size before producing this row in pass 1.
.Llist_instruction:
    mov eax,ebx
    call .Llist_offsets
    lea r9,[r14+rbx]
    mov ecx,[rip+rc_length]
    lea r10,[rdi+44]
    lea r8,[rip+rc_chars]
1:  movzx eax,byte ptr [r9]
    inc r9
    mov edx,eax
    shr edx,4
    and eax,15
    mov dl,[r8+rdx]
    rcchar dl
    mov al,[r8+rax]
    rcchar al
    dec ecx
    jz 2f
    rcchar 32
    jmp 1b
2:  cmp rdi,r10
    jae 3f
    rcchar 32
    jmp 2b
3:  ret
