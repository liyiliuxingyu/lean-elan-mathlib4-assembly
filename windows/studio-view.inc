# SPDX-License-Identifier: Apache-2.0
# Read-only preview. File sizes and paths are independent of the log.
.section .rdata,"dr"
st_name_c:     .asciz "\\Program.c"
st_name_s:     .asciz "\\Program.s"
st_name_list:  .asciz "\\Program.disasm.txt"
.balign 8
st_view_names: .quad st_name_c,st_name_s,st_name_list
.bss
.balign 16
st_flat: .skip ST_VIEW_LIMIT*2+4
.text
# ECX = view control. st_dest is at most 236 UTF-16 units.
.Lst_view_path:
    push rdi
    sub rsp,32
    sub ecx,ST_C
    cmp ecx,2
    ja 3f
    mov edi,ecx
    lea rcx,[rip+st_item]
    lea rdx,[rip+st_dest]
    call lstrcpyW
    lea rcx,[rip+st_item]
    call lstrlenW
    lea rdx,[rip+st_item]
    lea rdx,[rdx+rax*2]
    lea rcx,[rip+st_view_names]
    mov rcx,[rcx+rdi*8]
    mov r8d,32
    call wa_wide
    test eax,eax
    jz 3f
    lea rcx,[rip+st_item]
    call GetFileAttributesW
    cmp eax,-1
    je 3f
    test eax,16
    jnz 3f
    mov eax,1
    jmp 4f
3:  xor eax,eax
4:  add rsp,32
    pop rdi
    ret
.Lst_views:
    push rbx
    sub rsp,32
    lea rcx,[rip+st_dest]
    call GetFileAttributesW
    cmp eax,-1
    je 2f
    test eax,16
    jz 2f
    enable ST_BROWSE,1
    .ifdef OBJECT_DESK
    mov ebx,ST_S
    .else
    mov ebx,ST_C
    .endif
1:  mov ecx,ebx
    call .Lst_view_path
    enable ebx,eax
    inc ebx
    cmp ebx,ST_LIST
    jbe 1b
2:  add rsp,32
    pop rbx
    ret

# R8 = UTF-8 bytes, R9D = byte count (<= ST_VIEW_LIMIT).
# Render UTF-16 with Windows line endings. Preserve the actual files.
.Lst_display:
    push rsi
    push rdi
    sub rsp,56
    lea rdi,[rip+st_display]
    test r9d,r9d
    jz .Lst_display_done
    lea rsi,[rip+st_flat]
    mov ecx,65001
    xor edx,edx
    mov [rsp+32],rsi
    mov qword ptr [rsp+40],ST_VIEW_LIMIT
    call MultiByteToWideChar
    test eax,eax
    jz .Lst_display_done
    mov ecx,eax
    xor edx,edx
1:  lodsw
    test ax,ax
    jnz 2f
    mov ax,0xfffd
2:  cmp ax,10
    jne 3f
    cmp dx,13
    je 3f
    mov word ptr [rdi],13
    add rdi,2
3:  stosw
    mov edx,eax
    dec ecx
    jnz 1b
.Lst_display_done:
    xor eax,eax
    stosw
    setpath ST_TEXT,st_display
    add rsp,56
    pop rdi
    pop rsi
    ret

.Lst_log:
    sub rsp,40
    mov r9d,[rip+wa_length]
    lea r8,[rip+wa_buffer]
    cmp r9d,ST_VIEW_LIMIT
    jbe 1f
    lea r8,[r8+r9-ST_VIEW_LIMIT]
    mov r9d,ST_VIEW_LIMIT
1:  call .Lst_display
    mov rcx,[rip+st_hwnd]
    mov edx,ST_TEXT
    mov r8d,0xb1                       # EM_SETSEL
    mov r9d,0x7fffffff
    mov qword ptr [rsp+32],0x7fffffff
    call SendDlgItemMessageW
    mov rcx,[rip+st_hwnd]
    mov edx,ST_TEXT
    mov r8d,0xb7                       # EM_SCROLLCARET
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
    add rsp,40
    ret

.Lst_input_preview:
    push rbx
    sub rsp,64
    mov dword ptr [rsp+56],1
    lea rcx,[rip+st_item]
    lea rdx,[rip+st_src]
    call lstrcpyW
    jmp .Lst_read_view
.Lst_preview:
    push rbx
    sub rsp,64
    mov dword ptr [rsp+56],0
    call .Lst_view_path
    test eax,eax
    jz .Lst_no_view
.Lst_read_view:
    mov dword ptr [rip+st_count],0
    lea rcx,[rip+st_item]
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lst_no_view
    mov rbx,rax
    mov rcx,rax
    lea rdx,[rip+st_filedata]
    mov r8d,ST_VIEW_LIMIT+1
    lea r9,[rip+st_count]
    mov qword ptr [rsp+32],0
    call ReadFile
    mov rcx,rbx
    mov ebx,eax
    call CloseHandle
    test ebx,ebx
    jz .Lst_no_view
    mov r9d,[rip+st_count]
    cmp r9d,ST_VIEW_LIMIT
    jbe 1f
    mov r9d,ST_VIEW_LIMIT
1:  lea r8,[rip+st_filedata]
    call .Lst_display
    cmp dword ptr [rip+st_count],ST_VIEW_LIMIT
    ja 2f
    cmp dword ptr [rsp+56],0
    je 3f
    label ST_NOTE,st_selected
    jmp .Lst_view_done
3:  label ST_NOTE,st_view_note
    jmp .Lst_view_done
2:  label ST_NOTE,st_truncated
    jmp .Lst_view_done
.Lst_no_view:
    mov dword ptr [rip+st_count],0
    label ST_TEXT,st_empty
    cmp dword ptr [rsp+56],0
    je 1f
    label ST_NOTE,st_input_bad
    jmp .Lst_view_done
1:  label ST_NOTE,st_no_view
.Lst_view_done:
    add rsp,64
    pop rbx
    ret

.Lst_browse:
    sub rsp,56
    lea rcx,[rip+st_dest]
    call GetFileAttributesW
    cmp eax,-1
    je 2f
    test eax,16
    jz 2f
    mov rcx,[rip+st_hwnd]
    xor edx,edx
    lea r8,[rip+st_dest]
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    mov qword ptr [rsp+40],1
    call ShellExecuteW
    cmp rax,32
    ja 3f
2:  label ST_NOTE,st_folder_bad
3:  add rsp,56
    ret
