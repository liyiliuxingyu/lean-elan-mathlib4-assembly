# SPDX-License-Identifier: Apache-2.0
# Resource-backed Win32 dialog. No window is shown by the offline smoke test.
.bss
.balign 8
st_font: .skip 8
.section .rdata,"dr"
st_consolas: .short 67,111,110,115,111,108,97,115,0
.text
.Lst_option:
    movzx eax,byte ptr [rdx]
    cmp [rcx],ax
    jne 1f
    test eax,eax
    jz 1f
    add rcx,2
    inc rdx
    jmp .Lst_option
1:  ret

.globl win_start
win_start:
    and rsp,-16
    sub rsp,64
    cld
    mov dword ptr [rip+st_kind],4
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+st_argc]
    call CommandLineToArgvW
    test rax,rax
    jz .Lst_usage
    mov rbx,rax
    mov [rip+st_args],rax
    mov eax,[rip+st_argc]
    cmp eax,1
    je .Lst_setup
    cmp eax,2
    je .Lst_preselect
    cmp eax,3
    jne .Lst_test_args
    mov rcx,[rbx+8]
.ifdef STUDIO_TEST
    lea rdx,[rip+st_inspect]
    call .Lst_option
    jne 1f
    mov dword ptr [rip+st_hidden],3
    mov rcx,[rbx+16]
    jmp .Lst_prepared
1:  mov rcx,[rbx+8]
.endif
    lea rdx,[rip+st_smoke]
    call .Lst_option
    jne .Lst_usage
    mov dword ptr [rip+st_hidden],1
    mov rcx,[rbx+16]
    lea rdx,[rip+st_dest]
    call .Lst_full
    test eax,eax
    jz .Lst_usage
    jmp .Lst_setup
.Lst_test_args:
.ifdef GUI_DRIVER
    # Open the actual dialog off-screen, run the ordinary worker and require
    # nonempty text in both the field and instruction previews.
    cmp eax,4
    jne .Lst_other_args
    mov rcx,[rbx+8]
    lea rdx,[rip+st_smoke_file]
    call .Lst_option
    jne .Lst_usage
    mov dword ptr [rip+st_hidden],1
    mov rcx,[rbx+24]
    lea rdx,[rip+st_dest]
    call .Lst_full
    test eax,eax
    jz .Lst_usage
    mov rcx,[rbx+16]
    jmp .Lst_prepared
.Lst_other_args:
.endif
.ifdef STUDIO_TEST
    cmp eax,5
    jne .Lst_usage
    mov rcx,[rbx+8]
    lea rdx,[rip+st_exercise]
    call .Lst_option
    jne .Lst_usage
    mov rdx,[rbx+16]
    cmp word ptr [rdx+2],0
    jne .Lst_usage
    movzx eax,word ptr [rdx]
    sub eax,48
    cmp eax,3
    ja .Lst_usage
    mov [rip+st_test_mode],eax
    mov dword ptr [rip+st_hidden],2
    mov rcx,[rbx+32]
    lea rdx,[rip+st_dest]
    call .Lst_full
    test eax,eax
    jz .Lst_usage
    mov rcx,[rbx+24]
    jmp .Lst_prepared
.else
    jmp .Lst_usage
.endif
.Lst_preselect:
    mov rcx,[rbx+8]
.ifdef STUDIO_TEST
    lea rdx,[rip+st_inspect]
    call .Lst_option
    jne 1f
    mov dword ptr [rip+st_hidden],3
    jmp .Lst_setup
1:  mov rcx,[rbx+8]
.endif
.Lst_prepared:
    lea rdx,[rip+st_candidate]
    call .Lst_full
    test eax,eax
    jz .Lst_usage
    mov dword ptr [rip+st_preselect],1
.Lst_setup:
    mov rcx,[rip+st_args]
    call LocalFree
    call wa_setup
    test eax,eax
    jz .Lst_setup_error
    xor ecx,ecx
    call GetModuleHandleW
    mov rcx,rax
    mov edx,100
    xor r8d,r8d
    lea r9,[rip+.Lst_dialog]
    mov qword ptr [rsp+32],0
    call CreateDialogParamW
    test rax,rax
    jz .Lst_setup_error
    cmp dword ptr [rip+st_hidden],0
    je .Lst_visible
.ifdef STUDIO_TEST
    cmp dword ptr [rip+st_hidden],3
    je .Lst_pump
.endif
    cmp dword ptr [rip+st_kind],3
    ja .Lst_usage
    call .Lst_start
    jmp .Lst_pump
.Lst_visible:
    mov rcx,[rip+st_hwnd]
    mov edx,5
    call ShowWindow
    mov rcx,[rip+st_hwnd]
    call UpdateWindow
.Lst_pump:
    lea rcx,[rip+st_msg]
    xor edx,edx
    xor r8d,r8d
    xor r9d,r9d
    call GetMessageW
    test eax,eax
    js .Lst_usage
    jz .Lst_quit
    mov rcx,[rip+st_hwnd]
    lea rdx,[rip+st_msg]
    call IsDialogMessageW
    test eax,eax
    jnz .Lst_pump
    lea rcx,[rip+st_msg]
    call TranslateMessage
    lea rcx,[rip+st_msg]
    call DispatchMessageW
    jmp .Lst_pump
.Lst_quit:
    mov ebx,[rip+st_msg+16]             # WM_QUIT.wParam
    mov rcx,[rip+st_hwnd]
    call DestroyWindow
    mov rcx,[rip+st_font]
    test rcx,rcx
    jz 1f
    call DeleteObject
1:  mov ecx,ebx
    call ExitProcess
.Lst_setup_error:
    cmp dword ptr [rip+st_hidden],0
    jne .Lst_usage
    lea rcx,[rip+st_setup_bad]
    lea rdx,[rip+st_u16]
    mov r8d,1024
    call wa_wide
    xor ecx,ecx
    lea rdx,[rip+st_u16]
    xor r8d,r8d
    mov r9d,16
    call MessageBoxW
.Lst_usage:
    mov ecx,2
    call ExitProcess

.Lst_dialog:
    push rbx
    push rsi
    push rdi
    sub rsp,112
    mov rbx,rcx
    cmp edx,0x110                        # WM_INITDIALOG
    je .Lst_init
    cmp edx,0x24                         # WM_GETMINMAXINFO
    je .Lst_minmax
    cmp edx,5                            # WM_SIZE
    je .Lst_size
    cmp edx,0x10
    je .Lst_close
    cmp edx,0x113                        # WM_TIMER
    je .Lst_tick
    cmp edx,0x233                        # WM_DROPFILES
    je .Lst_drop
    cmp edx,0x111                        # WM_COMMAND
    jne .Lst_default
    cmp r8d,2
    je .Lst_close
    cmp qword ptr [rip+st_worker],0
    jne .Lst_default
    cmp r8d,ST_PICK
    je .Lst_open
    cmp r8d,ST_SAMPLE
    je .Lst_sample
    cmp r8d,ST_THEORY
    je .Lst_theory
    .ifndef OBJECT_DESK
    cmp r8d,ST_NATIVE
    je .Lst_options
    cmp r8d,ST_LINK
    je .Lst_options
    .endif
    cmp r8d,ST_BUILD
    je .Lst_launch
    cmp r8d,ST_LOG
    je .Lst_show_log
    cmp r8d,ST_BROWSE
    je .Lst_show_folder
    .ifdef OBJECT_DESK
    cmp r8d,ST_S
    .else
    cmp r8d,ST_C
    .endif
    jb .Lst_default
    cmp r8d,ST_LIST
    ja .Lst_default
    mov ecx,r8d
    call .Lst_preview
    jmp .Lst_handled
.Lst_show_folder:
    call .Lst_browse
    jmp .Lst_handled
.Lst_show_log:
    call .Lst_log
    call .Lst_result
    cmp dword ptr [rip+wa_length],ST_VIEW_LIMIT
    jbe .Lst_handled
    label ST_NOTE,st_long_log
    jmp .Lst_handled
.Lst_open:
    call .Lst_pick
    jmp .Lst_handled
.Lst_sample:
    lea rcx,[rip+st_probe]
    call .Lst_example
    test eax,eax
    jz .Lst_handled
    .ifndef OBJECT_DESK
    check ST_LINK,1
    .endif
    jmp .Lst_options
.Lst_theory:
    lea rcx,[rip+st_identity]
    call .Lst_example
    jmp .Lst_handled
.Lst_options:
    call .Lst_route
    jmp .Lst_handled
.Lst_launch:
    call .Lst_start
    jmp .Lst_handled
.Lst_tick:
    cmp r8d,ST_TIMER
    jne .Lst_default
    call .Lst_poll
    jmp .Lst_handled
.Lst_drop:
    mov rsi,r8
    cmp qword ptr [rip+st_worker],0
    jne .Lst_drop_end
    mov rcx,rsi
    mov edx,-1
    xor r8d,r8d
    xor r9d,r9d
    call DragQueryFileW
    cmp eax,1
    jne .Lst_many
    mov rcx,rsi
    xor edx,edx
    xor r8d,r8d
    xor r9d,r9d
    call DragQueryFileW
    test eax,eax
    jz .Lst_drop_error
    cmp eax,260
    jae .Lst_drop_error
    mov edi,eax
    mov rcx,rsi
    xor edx,edx
    lea r8,[rip+st_candidate]
    mov r9d,260
    call DragQueryFileW
    cmp eax,edi
    jne .Lst_drop_error
    lea rcx,[rip+st_candidate]
    call .Lst_select
    jmp .Lst_drop_end
.Lst_many:
    label ST_NOTE,st_multiple
    jmp .Lst_drop_end
.Lst_drop_error:
    label ST_NOTE,st_invalid
.Lst_drop_end:
    mov rcx,rsi
    call DragFinish
    jmp .Lst_handled
.Lst_close:
    cmp qword ptr [rip+st_worker],0
    jne 1f
    xor ecx,ecx
    call PostQuitMessage
    jmp .Lst_handled
1:  label ST_NOTE,st_busy
    jmp .Lst_handled
.Lst_default:
    xor eax,eax
    jmp .Lst_finish
.Lst_handled:
    mov eax,1
.Lst_finish:
    add rsp,112
    pop rdi
    pop rsi
    pop rbx
    ret

.Lst_init:
    mov [rip+st_hwnd],rbx
    call .Lst_measure
    mov rcx,rbx
    mov edx,1
    call DragAcceptFiles
    mov rcx,rbx
    call GetDC
    mov rsi,rax
    mov rcx,rax
    mov edx,90                           # LOGPIXELSY
    call GetDeviceCaps
    mov edi,eax
    mov rcx,rbx
    mov rdx,rsi
    call ReleaseDC
    mov ecx,-10
    mov edx,edi
    mov r8d,72
    call MulDiv
    mov ecx,eax
    xor edx,edx
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],400
    mov qword ptr [rsp+40],0
    mov qword ptr [rsp+48],0
    mov qword ptr [rsp+56],0
    mov qword ptr [rsp+64],1
    mov qword ptr [rsp+72],0
    mov qword ptr [rsp+80],0
    mov qword ptr [rsp+88],0
    mov qword ptr [rsp+96],0
    lea rax,[rip+st_consolas]
    mov [rsp+104],rax
    call CreateFontW
    mov [rip+st_font],rax
    test rax,rax
    jz 1f
    mov rcx,rbx
    mov edx,ST_TEXT
    mov r8d,0x30
    mov r9,rax
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
1:  mov rcx,rbx
    mov edx,ST_TEXT
    mov r8d,0xc5
    mov r9d,ST_VIEW_LIMIT*2+1
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
    .ifndef OBJECT_DESK
    check ST_NATIVE,1
    .endif
    call .Lst_clear_output
    call .Lst_unlock
    cmp dword ptr [rip+st_preselect],0
    jne .Lst_init_file
    cmp dword ptr [rip+st_hidden],1
    je .Lst_theory
    label ST_ROUTE,st_default
    label ST_NOTE,st_initial
    label ST_TEXT,st_intro
    jmp .Lst_handled
.Lst_init_file:
    lea rcx,[rip+st_candidate]
    call .Lst_select
.ifdef STUDIO_TEST
    cmp dword ptr [rip+st_hidden],2
    jne .Lst_handled
    mov eax,[rip+st_test_mode]
    shr eax,1
    xor eax,1
    check ST_NATIVE,eax
    mov eax,[rip+st_test_mode]
    and eax,1
    check ST_LINK,eax
    call .Lst_route
.endif
    jmp .Lst_handled
