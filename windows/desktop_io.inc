# SPDX-License-Identifier: Apache-2.0
# File selection, UTF-8 source transfer and explicit save operations.
# R12D is the command id. No paths or source text enter a command line.

# Returns 1 on success. The raw UTF-8 bytes are in wa_buffer.
ui_source_bytes:
    sub rsp, 72
    mov rcx, rbx
    mov edx, UI_SOURCE
    lea r8, [rip+ui_chars]
    mov r9d, INPUT_LIMIT+1
    call GetDlgItemTextW
    test eax, eax
    jz .Lui_blank
    mov r9d, eax
    mov ecx, 65001
    mov edx, 0x80
    lea r8, [rip+ui_chars]
    lea rax, [rip+wa_buffer]
    mov [rsp+32], rax
    mov qword ptr [rsp+40], INPUT_LIMIT
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    call WideCharToMultiByte
    test eax, eax
    jz .Lui_too_big
    mov [rip+wa_length], eax
    mov eax, 1
    jmp .Lui_input_end
.Lui_blank:
    lea rcx, [rip+ui_empty]
    jmp .Lui_input_message
.Lui_too_big:
    lea rcx, [rip+ui_encoding]
.Lui_input_message:
    call ui_message
    xor eax, eax
.Lui_input_end:
    add rsp, 72
    ret

# RCX is a handle. Write exactly the byte count, including any embedded NULs.
ui_write:
    sub rsp, 40
    lea rdx, [rip+wa_buffer]
    mov r8d, [rip+wa_length]
    lea r9, [rip+ui_n]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz 1f
    mov eax, [rip+wa_length]
    cmp eax, [rip+ui_n]
    sete al
    movzx eax, al
1:  add rsp, 40
    ret

# A private, automatically deleted input handle avoids pipe-buffer limits
# for large editors. No child has to parse a user-supplied file path.
ui_temp_input:
    sub rsp, 72
    mov ecx, 260
    lea rdx, [rip+ui_temp_dir]
    call GetTempPathW
    test eax, eax
    jz .Lui_temp_failed
    cmp eax, 248
    jae .Lui_temp_failed
    lea rcx, [rip+ui_temp_dir]
    lea rdx, [rip+ui_tmp_tag]
    xor r8d, r8d
    lea r9, [rip+ui_tmp]
    call GetTempFileNameW
    test eax, eax
    jz .Lui_temp_failed
    lea rcx, [rip+ui_tmp]
    mov edx, 0xc0000000
    mov r8d, 7
    lea r9, [rip+wa_inherit]
    mov qword ptr [rsp+32], 3
    mov qword ptr [rsp+40], 0x04000100     # DELETE_ON_CLOSE | TEMPORARY
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lui_remove_temp
    mov r14, rax
    mov rcx, rax
    call ui_write
    test eax, eax
    jz .Lui_temp_close
    mov rcx, r14
    xor edx, edx
    xor r8d, r8d
    xor r9d, r9d
    call SetFilePointerEx
    test eax, eax
    jz .Lui_temp_close
    mov rax, r14
    jmp .Lui_temp_end
.Lui_temp_close:
    mov rcx, r14
    call CloseHandle
    jmp .Lui_temp_failed
.Lui_remove_temp:
    lea rcx, [rip+ui_tmp]
    call DeleteFileW
.Lui_temp_failed:
    xor eax, eax
.Lui_temp_end:
    add rsp, 72
    ret

# Dispatch fixed commands with either editor as stdin.
ui_run:
    sub rsp,40
    mov dword ptr [rip+ui_status],-1
    mov dword ptr [rip+ui_linking],0
    lea rcx,[rip+ui_working]
    call ui_message
    cmp r12d,UI_TEST
    je .Lui_test
    cmp r12d,UI_RECOVER
    je .Lui_read_object
    cmp r12d,UI_SAVE_ASM
    je .Lui_from_asm
    cmp r12d,UI_WRITE_OBJ
    je .Lui_from_asm
    cmp r12d,UI_LINK_EXE
    je .Lui_from_asm
    call ui_source_bytes
    test eax,eax
    jz .Lui_result_end
    call ui_temp_input
    test rax,rax
    jz .Lui_run_io
    lea rcx,[rip+ui_asm_cmd]
    cmp r12d,UI_CHECK
    jne 1f
    lea rcx,[rip+ui_check_cmd]
1:  cmp r12d,UI_SAVE_OBJ
    jne 2f
    lea rcx,[rip+ui_obj_cmd]
2:  cmp r12d,UI_SAVE_EXE
    jne .Lui_child_input
    lea rcx,[rip+ui_exe_cmd]
    jmp .Lui_child_input
.Lui_from_asm:
    call ui_asm_bytes
    test eax,eax
    jz .Lui_result_end
    cmp r12d,UI_SAVE_ASM
    jne 1f
    mov dword ptr [rip+ui_status],0
    jmp .Lui_save_bytes
1:  call ui_temp_input
    test rax,rax
    jz .Lui_run_io
    lea rcx,[rip+ui_assemble_cmd]
.Lui_child_input:
    mov r14,rax
    mov rdx,rax
.Lui_run_child:
    call wa_run
    mov [rip+ui_status], eax
    mov rcx, r14
    call CloseHandle
    jmp .Lui_result
.Lui_read_object:
    # The user's path is only passed to CreateFileW. No part of the object
    # becomes executable. Pass the inherited read-only handle as stdin.
    cmp dword ptr [rip+ui_smoke], 0
    je 1f
    lea rcx, [rip+ui_smoke_obj]
    lea rdx, [rip+ui_name]
    mov r8d, 260
    call wa_wide
    test eax, eax
    jz .Lui_run_io
    jmp 2f
1:  call ui_pick
    test eax, eax
    jnz 2f
    lea rcx, [rip+ui_cancel_open]
    jmp .Lui_run_message
2:  lea rcx, [rip+ui_name]
    mov edx, 0x80000000
    mov r8d, 1
    lea r9, [rip+wa_inherit]
    sub rsp, 16
    mov qword ptr [rsp+32], 3
    mov qword ptr [rsp+40], 0x80
    mov qword ptr [rsp+48], 0
    call CreateFileW
    add rsp, 16
    cmp rax, -1
    je .Lui_run_io
    mov r14, rax
    mov rdx, rax
    lea rcx, [rip+ui_recover_cmd]
    jmp .Lui_run_child
.Lui_test:
    lea rcx, [rip+ui_test_cmd]
    xor edx, edx
    call wa_run
    mov [rip+ui_status], eax
.Lui_result:
    cmp dword ptr [rip+wa_error], 0
    jne .Lui_transport
    cmp dword ptr [rip+ui_status], 0
    jne .Lui_rejected
    cmp r12d,UI_CHECK
    je .Lui_checked
    cmp r12d,UI_SAVE_OBJ
    je .Lui_obj
    cmp r12d,UI_WRITE_OBJ
    je .Lui_obj
    cmp r12d,UI_SAVE_EXE
    je .Lui_exe
    cmp r12d,UI_LINK_EXE
    je .Lui_link
    cmp r12d,UI_TEST
    je .Lui_test_done
    call ui_show_asm
    test eax,eax
    jz .Lui_transport
    lea rcx,[rip+ui_asm_done]
    cmp r12d,UI_RECOVER
    jne .Lui_run_message
    lea rcx,[rip+ui_recovered]
    jmp .Lui_run_message
.Lui_test_done:
    lea rcx,[rip+wa_buffer]
    call ui_output
    lea rcx,[rip+ui_tested]
    jmp .Lui_run_message
.Lui_link:
    cmp dword ptr [rip+ui_linking],0
    jne .Lui_exe
    cmp word ptr [rip+wa_buffer],0x8664
    jne .Lui_transport
    mov dword ptr [rip+ui_linking],1
    call ui_temp_input
    test rax,rax
    jz .Lui_run_io
    lea rcx,[rip+ui_link_cmd]
    jmp .Lui_child_input
.Lui_exe:
    cmp dword ptr [rip+wa_length],4096
    jbe .Lui_transport
    cmp word ptr [rip+wa_buffer],0x5a4d
    jne .Lui_transport
    cmp dword ptr [rip+wa_buffer+64],0x4550
    jne .Lui_transport
    jmp .Lui_binary
.Lui_obj:
    cmp word ptr [rip+wa_buffer],0x8664
    jne .Lui_transport
.Lui_binary:
    cmp dword ptr [rip+ui_smoke],0
    jne .Lui_result_end
.Lui_save_bytes:
    call ui_save_bytes
    jmp .Lui_result_end
.Lui_checked:
    lea rcx, [rip+ui_ok]
    call ui_output
    lea rcx, [rip+ui_note]
    jmp .Lui_run_message
.Lui_rejected:
    # Failed builds leave both editors untouched.
    lea rcx,[rip+ui_bad_asm]
    cmp r12d,UI_WRITE_OBJ
    je .Lui_run_message
    cmp r12d,UI_LINK_EXE
    je .Lui_run_message
    lea rcx,[rip+ui_bad_source]
    cmp r12d,UI_SAVE_EXE
    je .Lui_run_message
    cmp r12d,UI_SAVE_OBJ
    je .Lui_run_message
    lea rcx,[rip+ui_no_object]
    cmp r12d,UI_RECOVER
    je .Lui_run_message
    lea rcx,[rip+wa_buffer]
    call ui_output
    lea rcx,[rip+ui_failed]
    jmp .Lui_run_message
.Lui_transport:
    mov dword ptr [rip+ui_status],-1
    lea rcx,[rip+ui_worker]
    jmp .Lui_run_message
.Lui_run_io:
    lea rcx, [rip+ui_io]
.Lui_run_message:
    call ui_message
.Lui_result_end:
    mov eax, [rip+ui_status]
    add rsp, 40
    ret

ui_restore_bytes:
    mov ecx, [rip+ui_recovered_len]
    mov [rip+wa_length], ecx
    lea rsi, [rip+ui_recovered_data]
    lea rdi, [rip+wa_buffer]
    rep movsb
    ret

# OPENFILENAMEW (Win64). OFN_NOCHANGEDIR keeps the worker base stable.
ui_pick:
.ifdef TEST_UI_FILES
    jmp ui_test_pick
.endif
    sub rsp, 40
    lea rdi, [rip+ui_file]
    mov ecx, 19
    xor eax, eax
    rep stosq
    mov dword ptr [rip+ui_file], 152
    mov [rip+ui_file+8], rbx
    mov dword ptr [rip+ui_file+44], 1
    mov word ptr [rip+ui_name], 0
    lea rax, [rip+ui_name]
    mov [rip+ui_file+48], rax
    mov dword ptr [rip+ui_file+56], 260
    lea rax, [rip+ui_filter_lean]
    lea rdx, [rip+ui_ext_lean]
    cmp r12d,UI_SAVE_ASM
    je 1f
    cmp r12d,UI_OPEN_ASM
    jne 2f
1:  lea rax,[rip+ui_filter_s]
    lea rdx,[rip+ui_ext_s]
    jmp 6f
2:  cmp r12d,UI_SAVE_EXE
    je 3f
    cmp r12d,UI_LINK_EXE
    jne 4f
3:  lea rax,[rip+ui_filter_exe]
    lea rdx,[rip+ui_ext_exe]
    jmp 6f
4:  cmp r12d,UI_SAVE_OBJ
    je 5f
    cmp r12d,UI_WRITE_OBJ
    je 5f
    cmp r12d,UI_RECOVER
    jne 6f
5:  lea rax,[rip+ui_filter_o]
    lea rdx,[rip+ui_ext_o]
6:  mov [rip+ui_file+24],rax
    mov [rip+ui_file+104],rdx
    lea rcx,[rip+ui_file]
    cmp r12d,UI_OPEN
    je 7f
    cmp r12d,UI_OPEN_ASM
    je 7f
    cmp r12d,UI_RECOVER
    jne .Lui_save_pick
7:
    mov dword ptr [rip+ui_file+96], 0x8180c
    call GetOpenFileNameW
    jmp .Lui_pick_end
.Lui_save_pick:
    mov eax,0x8080e
    cmp r12d,UI_SAVE_EXE
    je 1f
    cmp r12d,UI_LINK_EXE
    jne 2f
1:  and eax,-3                       # Executable destinations must be new.
2:  mov [rip+ui_file+96],eax
    call GetSaveFileNameW
.Lui_pick_end:
    add rsp, 40
    ret

.Lui_open_asm:
    call ui_guard_asm
    jmp .Lui_open_pick
.Lui_open:
    call ui_discard
.Lui_open_pick:
    test eax, eax
    jz .Lui_handled
    call ui_pick
    test eax, eax
    jz .Lui_handled
    lea rcx, [rip+ui_name]
    mov edx, 0x80000000
    mov r8d, 1
    xor r9d, r9d
    mov qword ptr [rsp+32], 3
    mov qword ptr [rsp+40], 0x80
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lui_open_error
    mov r14, rax
    mov rcx, rax
    lea rdx, [rip+wa_buffer]
    mov r8d,INPUT_LIMIT+1
    cmp r12d,UI_OPEN_ASM
    jne 1f
    mov r8d,WA_CAP+1
1:  lea r9,[rip+ui_n]
    mov qword ptr [rsp+32], 0
    call ReadFile
    mov r15d, eax
    mov rcx, r14
    call CloseHandle
    test r15d, r15d
    jz .Lui_open_error
    mov ecx, [rip+ui_n]
    mov eax,INPUT_LIMIT
    cmp r12d,UI_OPEN_ASM
    jne 1f
    mov eax,WA_CAP
1:  cmp ecx,eax
    ja .Lui_open_format
    mov [rip+wa_length],ecx
    lea rdi, [rip+wa_buffer]
    mov byte ptr [rdi+rcx], 0
    test ecx, ecx
    jz 1f
    xor eax, eax
    repne scasb
    je .Lui_open_format
1:  cmp r12d,UI_OPEN_ASM
    jne 2f
    call ui_show_asm
    test eax,eax
    jz .Lui_open_format
    lea rcx,[rip+ui_asm_done]
    call ui_message
    jmp .Lui_handled
2:  lea rcx, [rip+wa_buffer]
    mov edx, UI_SOURCE
    call ui_set
    test eax, eax
    jz .Lui_open_format
    call ui_clean
    lea rcx, [rip+ui_head]
    call ui_output
    lea rcx, [rip+ui_opened]
    call ui_message
    jmp .Lui_handled
.Lui_open_format:
    lea rcx,[rip+ui_encoding]
    cmp r12d,UI_OPEN_ASM
    jne 1f
    lea rcx,[rip+ui_asm_encoding]
1:
    call ui_message
    jmp .Lui_handled
.Lui_open_error:
    lea rcx, [rip+ui_io]
    call ui_message
    jmp .Lui_handled

.Lui_save_source:
    call ui_source_bytes
    test eax, eax
    jz .Lui_handled
    call ui_save_bytes
    jmp .Lui_handled

# Complete the new file beside its destination before publishing it. The
# standard save dialog asks for confirmation if the selected file exists.
ui_save_bytes:
    sub rsp, 72
    call ui_pick
    test eax, eax
    jz .Lui_cancel_save
    lea rsi, [rip+ui_name]
    lea rdi, [rip+ui_temp_dir]
    xor r10d, r10d
.Lui_parent:
    lodsw
    stosw
    cmp ax, 92
    cmove r10, rdi
    test ax, ax
    jne .Lui_parent
    test r10, r10
    jz .Lui_save_error
    mov word ptr [r10], 0
    lea rcx, [rip+ui_temp_dir]
    lea rdx, [rip+ui_tmp_tag]
    xor r8d, r8d
    lea r9, [rip+ui_tmp]
    call GetTempFileNameW
    test eax, eax
    jz .Lui_save_error
    lea rcx, [rip+ui_tmp]
    mov edx, 0x40000000
    xor r8d, r8d
    xor r9d, r9d
    mov qword ptr [rsp+32], 3
    mov qword ptr [rsp+40], 0x80
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lui_unlink
    mov r14, rax
    mov rcx, rax
    call ui_write
    mov r15d, eax
    test eax, eax
    jz 1f
    mov rcx, r14
    call FlushFileBuffers
    mov r15d, eax
1:  mov rcx, r14
    call CloseHandle
    test r15d, r15d
    jz .Lui_unlink
    lea rcx, [rip+ui_tmp]
    lea rdx, [rip+ui_name]
    mov r8d,8                       # WRITE_THROUGH, executable requires a new name
    cmp r12d,UI_SAVE_EXE
    je 1f
    cmp r12d,UI_LINK_EXE
    je 1f
    or r8d,1                        # other formats allow confirmed replacement
1:  call MoveFileExW
    test eax, eax
    jz .Lui_unlink
    cmp r12d, UI_SAVE
    jne 2f
    call ui_clean
2:  lea rcx,[rip+ui_obj_done]
    cmp r12d,UI_SAVE_OBJ
    je .Lui_save_message
    cmp r12d,UI_WRITE_OBJ
    je .Lui_save_message
    lea rcx,[rip+ui_exe_done]
    cmp r12d,UI_LINK_EXE
    je .Lui_save_message
    cmp r12d,UI_SAVE_EXE
    je .Lui_save_message
    cmp r12d,UI_SAVE_ASM
    jne 3f
    call ui_clean_asm
3:  lea rcx,[rip+ui_saved]
    jmp .Lui_save_message
.Lui_unlink:
    lea rcx, [rip+ui_tmp]
    call DeleteFileW
.Lui_save_error:
    lea rcx,[rip+ui_exe_new]
    cmp r12d,UI_SAVE_EXE
    je .Lui_save_message
    cmp r12d,UI_LINK_EXE
    je .Lui_save_message
    lea rcx,[rip+ui_io]
    jmp .Lui_save_message
.Lui_cancel_save:
    lea rcx, [rip+ui_cancel]
.Lui_save_message:
    call ui_message
    add rsp, 72
    ret

# Private, bounded smoke-test snapshots. Compare all bytes, no execution.
ui_smoke_keep:
    mov ecx,[rip+wa_length]
    xor eax,eax
    cmp ecx,8192
    ja 1f
    mov [rip+ui_smoke_size],ecx
    lea rsi,[rip+wa_buffer]
    lea rdi,[rip+ui_smoke_data]
    rep movsb
    inc eax
1:  ret
ui_smoke_same:
    xor eax,eax
    mov ecx,[rip+wa_length]
    cmp ecx,[rip+ui_smoke_size]
    jne 1f
    lea rsi,[rip+wa_buffer]
    lea rdi,[rip+ui_smoke_data]
    repe cmpsb
    sete al
1:  ret
ui_smoke_replace:
    sub rsp,56
    mov [rsp+40],rdx
    mov rcx,rbx
    mov edx,UI_RESULT
    mov r8d,0xb1                    # EM_SETSEL
    mov r9d,r13d
    lea eax,[r13+1]
    mov [rsp+32],rax
    call SendDlgItemMessageW
    mov rcx,rbx
    mov edx,UI_RESULT
    mov r8d,0xc2                    # EM_REPLACESEL
    mov r9d,1
    mov rax,[rsp+40]
    mov [rsp+32],rax
    call SendDlgItemMessageW
    add rsp,56
    ret

# Run the actual controls and compiler pipes during WM_INITDIALOG. End
# the dialog before showing it. No file pickers or message boxes are used.
.Lui_smoke:
    mov r12d, UI_ASM
    call ui_run
    test eax, eax
    jnz .Lui_smoke_bad
    cmp dword ptr [rip+wa_buffer], 0x746e692e  # .int
    jne .Lui_smoke_bad
    mov r12d, UI_SAVE_OBJ
    call ui_run
    test eax, eax
    jnz .Lui_smoke_bad
    cmp word ptr [rip+wa_buffer], 0x8664
    jne .Lui_smoke_bad
    call ui_smoke_keep
    test eax,eax
    jz .Lui_smoke_bad
    mov r12d,UI_WRITE_OBJ
    call ui_run
    test eax,eax
    jnz .Lui_smoke_bad
    call ui_smoke_same
    test eax,eax
    jz .Lui_smoke_bad
    mov r12d,UI_SAVE_EXE
    call ui_run
    test eax,eax
    jnz .Lui_smoke_bad
    call ui_smoke_keep
    test eax,eax
    jz .Lui_smoke_bad
    mov r12d,UI_LINK_EXE
    call ui_run
    test eax,eax
    jnz .Lui_smoke_bad
    call ui_smoke_same
    test eax,eax
    jz .Lui_smoke_bad
    # Edit the real control, so EN_CHANGE and UTF-16 -> UTF-8 are covered.
    mov rcx,rbx
    mov edx,UI_RESULT
    lea r8,[rip+ui_lines]
    mov r9d,WA_CAP*2+1
    call GetDlgItemTextW
    test eax,eax
    jz .Lui_smoke_bad
    mov r13d,eax
    mov ecx,eax
    lea rdi,[rip+ui_lines]
    mov eax,51                      # digit 3 occurs once in Mix.s
    repne scasw
    jne .Lui_smoke_bad
    sub r13d,ecx
    dec r13d
    lea rdx,[rip+ui_digit5]
    call ui_smoke_replace
    cmp dword ptr [rip+ui_recovered_len],0
    jne .Lui_smoke_bad
    call ui_run
    test eax,eax
    jnz .Lui_smoke_bad
    # Locate the movabs literal in the original body's code. Only that one
    # byte may change in the program generated from the edited text.
    lea rsi,[rip+ui_smoke_data+4096]
    mov ecx,[rip+ui_smoke_size]
    sub ecx,4105
    jbe .Lui_smoke_bad
1:  cmp word ptr [rsi],0xb848
    jne 2f
    cmp qword ptr [rsi+2],3
    je 3f
2:  inc rsi
    dec ecx
    jnz 1b
    jmp .Lui_smoke_bad
3:  lea r15,[rsi+2]
    mov byte ptr [r15],5
    call ui_smoke_same
    test eax,eax
    jz .Lui_smoke_bad
    mov byte ptr [r15],3
    mov r12d,UI_SAVE_EXE
    call ui_run
    test eax,eax
    jnz .Lui_smoke_bad
    call ui_smoke_same
    test eax,eax
    jz .Lui_smoke_bad
    # Refuse a bad edit while retaining the user's text for correction.
    mov r12d,UI_WRITE_OBJ
    lea rdx,[rip+ui_invalid_digit]
    call ui_smoke_replace
    call ui_run
    cmp eax,1
    jne .Lui_smoke_bad
    cmp dword ptr [rip+ui_editable],1
    jne .Lui_smoke_bad
    lea rdx,[rip+ui_digit5]
    call ui_smoke_replace
    call ui_run
    test eax,eax
    jnz .Lui_smoke_bad
.ifdef TEST_UI_FILES
    call ui_test_files
    test eax,eax
    jz .Lui_smoke_bad
.endif
    call ui_clean_asm
    mov r12d, UI_RECOVER
    call ui_run
    test eax, eax
    jnz .Lui_smoke_bad
    cmp dword ptr [rip+ui_recovered_len], SMOKE_ASM_SIZE
    jne .Lui_smoke_bad
    call ui_source_bytes                 # source save must not lose the restored result
    test eax, eax
    jz .Lui_smoke_bad
    call ui_restore_bytes
    lea rsi, [rip+wa_buffer]
    lea rdi, [rip+ui_smoke_asm]
    mov ecx, SMOKE_ASM_SIZE
    repe cmpsb
    jne .Lui_smoke_bad
    mov r13d, 2
    call ui_sample
    cmp dword ptr [rip+ui_recovered_len], 0
    jne .Lui_smoke_bad
    mov r12d, UI_CHECK
    call ui_run
    test eax, eax
    jnz .Lui_smoke_bad
    mov r13d, 3
    call ui_sample
    call ui_run
    cmp eax, 1
    jne .Lui_smoke_bad
    mov r13d, 4
    call ui_sample
    call ui_run
    test eax, eax
    jnz .Lui_smoke_bad
    xor edx, edx
    jmp .Lui_finish
.Lui_smoke_bad:
    mov edx, r12d
    jmp .Lui_finish
.section .rdata,"dr"
ui_cancel: .asciz "已取消保存。"
