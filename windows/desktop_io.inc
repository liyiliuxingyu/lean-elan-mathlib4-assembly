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

# UI_CHECK, UI_ASM, UI_SAVE_ASM, UI_SAVE_OBJ, UI_RECOVER and UI_TEST.
ui_run:
    sub rsp, 40
    mov dword ptr [rip+ui_status], -1
    lea rcx, [rip+ui_working]
    call ui_message
    cmp r12d, UI_TEST
    je .Lui_test
    cmp r12d, UI_RECOVER
    je .Lui_read_object
    cmp r12d, UI_SAVE_ASM
    jne .Lui_from_source
    cmp dword ptr [rip+ui_recovered_len], 0
    je .Lui_from_source
    call ui_restore_bytes
    mov dword ptr [rip+ui_status], 0
    jmp .Lui_save_bytes
.Lui_from_source:
    call ui_source_bytes
    test eax, eax
    jz .Lui_result_end
    call ui_temp_input
    test rax, rax
    jz .Lui_run_io
    mov r14, rax
    mov rdx, rax
    lea rcx, [rip+ui_asm_cmd]
    cmp r12d, UI_CHECK
    jne 1f
    lea rcx, [rip+ui_check_cmd]
1:  cmp r12d, UI_SAVE_OBJ
    jne 2f
    lea rcx, [rip+ui_obj_cmd]
2:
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
    cmp r12d, UI_CHECK
    je .Lui_checked
    cmp r12d, UI_SAVE_OBJ
    je .Lui_obj
    lea rcx, [rip+wa_buffer]
    call ui_output
    cmp r12d, UI_RECOVER
    je .Lui_recovered
    cmp r12d, UI_SAVE_ASM
    je .Lui_save_bytes
    lea rcx, [rip+ui_asm_done]
    cmp r12d, UI_TEST
    jne .Lui_run_message
    lea rcx, [rip+ui_tested]
    jmp .Lui_run_message
.Lui_recovered:
    # Keep the original LF bytes, independent of CRLF display conversion
    # and operations on the source editor that share wa_buffer.
    mov ecx, [rip+wa_length]
    mov [rip+ui_recovered_len], ecx
    lea rsi, [rip+wa_buffer]
    lea rdi, [rip+ui_recovered_data]
    rep movsb
    lea rcx, [rip+ui_recovered]
    jmp .Lui_run_message
.Lui_obj:
    cmp word ptr [rip+wa_buffer], 0x8664
    jne .Lui_transport
    cmp dword ptr [rip+ui_smoke], 0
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
    lea rcx, [rip+wa_buffer]
    call ui_output
    lea rcx, [rip+ui_failed]
    cmp r12d, UI_RECOVER
    jne .Lui_run_message
    lea rcx, [rip+ui_no_object]
    jmp .Lui_run_message
.Lui_transport:
    mov dword ptr [rip+ui_status], -1
    lea rcx, [rip+ui_worker]
    call ui_output
    lea rcx, [rip+ui_error]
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
    cmp r12d, UI_SAVE_ASM
    jne 1f
    lea rax, [rip+ui_filter_s]
    lea rdx, [rip+ui_ext_s]
1:  cmp r12d, UI_SAVE_OBJ
    je 3f
    cmp r12d, UI_RECOVER
    jne 2f
3:
    lea rax, [rip+ui_filter_o]
    lea rdx, [rip+ui_ext_o]
2:  mov [rip+ui_file+24], rax
    mov [rip+ui_file+104], rdx
    lea rcx, [rip+ui_file]
    cmp r12d, UI_OPEN
    je 4f
    cmp r12d, UI_RECOVER
    jne .Lui_save_pick
4:
    mov dword ptr [rip+ui_file+96], 0x8180c
    call GetOpenFileNameW
    jmp .Lui_pick_end
.Lui_save_pick:
    mov dword ptr [rip+ui_file+96], 0x8080e
    call GetSaveFileNameW
.Lui_pick_end:
    add rsp, 40
    ret

.Lui_open:
    call ui_discard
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
    mov r8d, INPUT_LIMIT+1
    lea r9, [rip+ui_n]
    mov qword ptr [rsp+32], 0
    call ReadFile
    mov r15d, eax
    mov rcx, r14
    call CloseHandle
    test r15d, r15d
    jz .Lui_open_error
    mov ecx, [rip+ui_n]
    cmp ecx, INPUT_LIMIT
    ja .Lui_open_format
    lea rdi, [rip+wa_buffer]
    mov byte ptr [rdi+rcx], 0
    test ecx, ecx
    jz 1f
    xor eax, eax
    repne scasb
    je .Lui_open_format
1:  lea rcx, [rip+wa_buffer]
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
    lea rcx, [rip+ui_encoding]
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
    mov r8d, 9                      # REPLACE_EXISTING | WRITE_THROUGH
    call MoveFileExW
    test eax, eax
    jz .Lui_unlink
    cmp r12d, UI_SAVE
    jne 2f
    call ui_clean
2:  lea rcx, [rip+ui_saved]
    cmp r12d, UI_SAVE_OBJ
    jne .Lui_save_message
    lea rcx, [rip+ui_obj_done]
    call ui_output
    lea rcx, [rip+ui_saved]
    jmp .Lui_save_message
.Lui_unlink:
    lea rcx, [rip+ui_tmp]
    call DeleteFileW
.Lui_save_error:
    lea rcx, [rip+ui_io]
    jmp .Lui_save_message
.Lui_cancel_save:
    lea rcx, [rip+ui_cancel]
.Lui_save_message:
    call ui_message
    add rsp, 72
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
