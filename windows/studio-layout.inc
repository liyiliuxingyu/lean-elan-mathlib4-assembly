# SPDX-License-Identifier: Apache-2.0
# Anchor controls to the original dialog metrics (font and DPI dependent).
# For each child, record the HWND and its x, y, width, height once. Do not
# accumulate rounding errors on repeated resizes or a maximize/restore.
.section .rdata,"dr"
.balign 4
st_anchors:                         # id, right, bottom, stretch X, stretch Y
    .long 117,1,0,0,0
    .long ST_INPUT,0,0,1,0
    .long ST_PICK,1,0,0,0
    .long 118,1,0,0,0
    .long 119,0,0,1,0
    .long ST_ROUTE,0,0,1,0
    .long ST_BROWSE,1,0,0,0
    .long ST_TEXT,0,0,1,1
    .long ST_NOTE,0,1,1,0
    .long 120,0,1,0,0
    .long ST_OUTPUT,0,1,1,0
.equ ST_ANCHORS,(.-st_anchors)/20
.bss
.balign 8
st_bounds: .skip ST_ANCHORS*24
st_client: .skip 16
st_minimum:.skip 16
st_ready:  .skip 4

.text
.Lst_measure:
    push rsi
    push rdi
    push rbx
    sub rsp,32
    mov rcx,[rip+st_hwnd]
    lea rdx,[rip+st_minimum]
    call GetWindowRect
    mov rcx,[rip+st_hwnd]
    lea rdx,[rip+st_client]
    call GetClientRect
    lea rsi,[rip+st_anchors]
    lea rdi,[rip+st_bounds]
    mov ebx,ST_ANCHORS
1:  mov rcx,[rip+st_hwnd]
    mov edx,[rsi]
    call GetDlgItem
    test rax,rax
    jz 2f
    mov [rdi],rax
    mov rcx,rax
    lea rdx,[rdi+8]
    call GetWindowRect
    test eax,eax
    jz 2f
    xor ecx,ecx
    mov rdx,[rip+st_hwnd]
    lea r8,[rdi+8]
    mov r9d,2
    call MapWindowPoints
    mov eax,[rdi+8]
    sub [rdi+16],eax
    mov eax,[rdi+12]
    sub [rdi+20],eax
    add rsi,20
    add rdi,24
    dec ebx
    jnz 1b
    mov dword ptr [rip+st_ready],1
2:  add rsp,32
    pop rbx
    pop rdi
    pop rsi
    ret

.Lst_minmax:
    cmp dword ptr [rip+st_ready],0
    je .Lst_default
    mov eax,[rip+st_minimum+8]
    sub eax,[rip+st_minimum]
    mov [r9+24],eax
    mov eax,[rip+st_minimum+12]
    sub eax,[rip+st_minimum+4]
    mov [r9+28],eax
    jmp .Lst_handled

.Lst_size:
    cmp dword ptr [rip+st_ready],0
    je .Lst_default
    cmp r8d,1                            # SIZE_MINIMIZED
    je .Lst_default
    movzx eax,r9w
    sub eax,[rip+st_client+8]
    js .Lst_default
    mov [rsp+64],eax
    shr r9d,16
    sub r9d,[rip+st_client+12]
    js .Lst_default
    mov [rsp+68],r9d
    lea rsi,[rip+st_anchors]
    lea rdi,[rip+st_bounds]
    mov ebx,ST_ANCHORS
1:  mov rcx,[rdi]
    mov edx,[rsp+64]
    imul edx,[rsi+4]
    add edx,[rdi+8]
    mov r8d,[rsp+68]
    imul r8d,[rsi+8]
    add r8d,[rdi+12]
    mov r9d,[rsp+64]
    imul r9d,[rsi+12]
    add r9d,[rdi+16]
    mov eax,[rsp+68]
    imul eax,[rsi+16]
    add eax,[rdi+20]
    mov [rsp+32],eax
    mov qword ptr [rsp+40],1
    call MoveWindow
    add rsi,20
    add rdi,24
    dec ebx
    jnz 1b
    jmp .Lst_handled
