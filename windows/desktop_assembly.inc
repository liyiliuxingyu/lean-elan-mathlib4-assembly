# SPDX-License-Identifier: Apache-2.0
# A separately editable assembly pane. All child commands are fixed strings.
# The UI never launches code generated from the editor or from an input file.

# EDX = 1 for editable assembly, zero for read-only diagnostics.
ui_editor_mode:
    sub rsp,40
    mov [rip+ui_editable],edx
    mov dword ptr [rip+ui_recovered_len],0
    mov r9d,edx
    xor r9d,1
    mov rcx,rbx
    mov edx,UI_RESULT
    mov r8d,0xcf                  # EM_SETREADONLY
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
    lea rcx,[rip+ui_caption_output]
    cmp dword ptr [rip+ui_editable],0
    je 1f
    lea rcx,[rip+ui_caption_asm]
1:  mov edx,UI_CAPTION
    call ui_set
    add rsp,40
    ret

ui_clean_asm:
    sub rsp,40
    mov rcx,rbx
    mov edx,UI_RESULT
    mov r8d,0xb9                  # EM_SETMODIFY
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
    add rsp,40
    ret

# Display UTF-8 text, caching the exact bytes for an unchanged Save As.
# Do not invalidate earlier contents if conversion or insertion fails.
ui_show_asm:
    sub rsp,40
    xor eax,eax
    xchg eax,[rip+ui_editable]
    mov [rsp+32],eax
    lea rcx,[rip+wa_buffer]
    mov edx,UI_RESULT
    call ui_set
    test eax,eax
    jnz 1f
    mov ecx,[rsp+32]
    mov [rip+ui_editable],ecx
    jmp 2f
1:  mov edx,1
    call ui_editor_mode
    call ui_clean_asm
    mov ecx,[rip+wa_length]
    mov [rip+ui_recovered_len],ecx
    lea rsi,[rip+wa_buffer]
    lea rdi,[rip+ui_recovered_data]
    rep movsb
    mov eax,1
2:  add rsp,40
    ret

# Only a change to the assembly pane invalidates its raw text. Restore LF
# endings after editing. ui_lines has space for all inserted CR characters.
ui_asm_bytes:
    sub rsp,72
    cmp dword ptr [rip+ui_editable],0
    je .Lui_no_asm
    cmp dword ptr [rip+ui_recovered_len],0
    je 1f
    call ui_restore_bytes
    jmp .Lui_asm_ok
1:  mov rcx,rbx
    mov edx,UI_RESULT
    lea r8,[rip+ui_lines]
    mov r9d,WA_CAP*2+1
    call GetDlgItemTextW
    test eax,eax
    jz .Lui_no_asm
    lea rsi,[rip+ui_lines]
    mov rdi,rsi
    lea r10,[rsi+rax*2]
.Lui_asm_lf:
    lodsw
    cmp ax,13
    jne 1f
    cmp word ptr [rsi],10
    je 2f
1:  stosw
2:  cmp rsi,r10
    jb .Lui_asm_lf
    lea r8,[rip+ui_lines]
    mov r9,rdi
    sub r9,r8
    shr r9,1
    mov ecx,65001
    mov edx,0x80
    lea rax,[rip+wa_buffer]
    mov [rsp+32],rax
    mov qword ptr [rsp+40],WA_CAP
    mov qword ptr [rsp+48],0
    mov qword ptr [rsp+56],0
    call WideCharToMultiByte
    test eax,eax
    jz .Lui_big_asm
    mov [rip+wa_length],eax
.Lui_asm_ok:
    mov eax,1
    jmp .Lui_asm_end
.Lui_big_asm:
    lea rcx,[rip+ui_asm_encoding]
    jmp .Lui_asm_note
.Lui_no_asm:
    lea rcx,[rip+ui_need_asm]
.Lui_asm_note:
    call ui_message
    xor eax,eax
.Lui_asm_end:
    add rsp,72
    ret

# Replacing the assembly text, opening a new example or closing the window
# requires the same explicit discard decision as the Lean source editor.
ui_guard_asm:
    sub rsp,40
    cmp dword ptr [rip+ui_editable],0
    je 1f
    mov rcx,rbx
    mov edx,UI_RESULT
    mov r8d,0xb8                  # EM_GETMODIFY
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
    test eax,eax
    jz 1f
    lea rcx,[rip+ui_asm_warning]
    lea rdx,[rip+ui_chars]
    mov r8d,256
    call wa_wide
    mov rcx,rbx
    lea rdx,[rip+ui_chars]
    lea r8,[rip+ui_title]
    mov r9d,0x134                 # Yes / No, default to No
    call MessageBoxW
    cmp eax,6
    sete al
    movzx eax,al
    jmp 2f
1:  mov eax,1
2:  add rsp,40
    ret
