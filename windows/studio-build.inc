# SPDX-License-Identifier: Apache-2.0
# Executable and options are fixed here. Only the two file arguments vary.
.section .rdata,"dr"
.ifdef OBJECT_DESK
st_switch_8:  .asciz "LeanFieldInspect.exe --assemble-native-only "
st_switch_12: .asciz "LeanFieldInspect.exe --inspect "
st_route_8:   .asciz ".field64 汇编 → 目标文件 → 机器码与指令"
st_route_12:  .asciz "COFF 或 ELF → 字段汇编 → 重新组装 → 逐字节核对 → 机器码与指令"
.else
.ifdef FIELD_DRIVER
st_switch_0:  .asciz "LeanFieldBuild.exe --via-object-only "
st_switch_1:  .asciz "LeanFieldBuild.exe --via-object "
st_switch_2:  .asciz "LeanFieldBuild.exe --object-only "
st_switch_3:  .asciz "LeanFieldBuild.exe --clang "
st_switch_4:  .asciz "LeanFieldBuild.exe --from-c-via-object-only "
st_switch_5:  .asciz "LeanFieldBuild.exe --from-c-via-object "
st_switch_6:  .asciz "LeanFieldBuild.exe --from-c-only "
st_switch_7:  .asciz "LeanFieldBuild.exe --from-c "
st_switch_8:  .asciz "LeanFieldBuild.exe --assemble-native-only "
st_switch_9:  .asciz "LeanFieldBuild.exe --assemble-native "
st_switch_10: .asciz "LeanFieldBuild.exe --assemble-only "
st_switch_11: .asciz "LeanFieldBuild.exe --assemble "
.ifdef GUI_DRIVER
st_switch_12: .asciz "LeanFieldBuild.exe --inspect "
.else
st_switch_12: .asciz "LeanFieldBuild.exe --roundtrip "
.endif
st_route_0:   .asciz "Lean → C → Direct.obj → .field64 → Program.o     ·     核对目标文件"
st_route_1:   .asciz "Lean → C → Direct.obj → .field64 → Program.o → Program.exe"
st_route_2:   .asciz "Lean → C → Clang 汇编 → Program.o     ·     与直接编译的目标文件核对"
st_route_3:   .asciz "Lean → C → Clang 汇编 → Program.o → Program.exe"
st_route_4:   .asciz "C → Direct.obj → .field64 → Program.o     ·     核对目标文件"
st_route_5:   .asciz "C → Direct.obj → .field64 → Program.o → Program.exe"
st_route_6:   .asciz "C → Clang 汇编 → Program.o     ·     与直接编译的目标文件核对"
st_route_7:   .asciz "C → Clang 汇编 → Program.o → Program.exe"
st_route_8:   .asciz ".field64 → lean-fieldview → Program.o     ·     无需 Lean 和 LLVM"
st_route_9:   .asciz ".field64 → lean-fieldview → Program.o → Program.exe"
st_route_10:  .asciz "Intel 汇编 → Clang 汇编器 → Program.o"
st_route_11:  .asciz "Intel 汇编 → Clang 汇编器 → Program.o → Program.exe"
.ifdef GUI_DRIVER
st_route_12:  .asciz "COFF 或 ELF → .field64 → Program.o     ·     逐字节核对并生成机器码清单"
.else
st_route_12:  .asciz "COFF 或 ELF → .field64 → Program.o     ·     逐字节核对"
.endif
.else
st_switch_0:  .asciz "LeanAsmBuild.exe --via-object-only "
st_switch_1:  .asciz "LeanAsmBuild.exe --via-object "
st_switch_2:  .asciz "LeanAsmBuild.exe --object-only "
st_switch_3:  .asciz "LeanAsmBuild.exe "
st_switch_4:  .asciz "LeanAsmBuild.exe --from-c-via-object-only "
st_switch_5:  .asciz "LeanAsmBuild.exe --from-c-via-object "
st_switch_6:  .asciz "LeanAsmBuild.exe --from-c-only "
st_switch_7:  .asciz "LeanAsmBuild.exe --from-c "
st_switch_8:  .asciz "LeanAsmBuild.exe --assemble-native-only "
st_switch_9:  .asciz "LeanAsmBuild.exe --assemble-native "
st_switch_10: .asciz "LeanAsmBuild.exe --assemble-only "
st_switch_11: .asciz "LeanAsmBuild.exe --assemble "
st_switch_12: .asciz "LeanAsmBuild.exe --roundtrip "
st_route_0:   .asciz "Lean → C → Direct.obj → 汇编 → Program.o     ·     核对目标文件"
st_route_1:   .asciz "Lean → C → Direct.obj → 汇编 → Program.o → Program.exe"
st_route_2:   .asciz "Lean → C → Clang 汇编 → Program.o     ·     与直接编译的目标文件核对"
st_route_3:   .asciz "Lean → C → Clang 汇编 → Program.o → Program.exe"
st_route_4:   .asciz "C → Direct.obj → 汇编 → Program.o     ·     核对目标文件"
st_route_5:   .asciz "C → Direct.obj → 汇编 → Program.o → Program.exe"
st_route_6:   .asciz "C → Clang 汇编 → Program.o     ·     与直接编译的目标文件核对"
st_route_7:   .asciz "C → Clang 汇编 → Program.o → Program.exe"
st_route_8:   .asciz "还原的 .s → 手写汇编器 → Program.o     ·     无需 Lean 和 LLVM"
st_route_9:   .asciz "还原的 .s → 手写汇编器 → Program.o → Program.exe"
st_route_10:  .asciz "Intel 汇编 → Clang 汇编器 → Program.o"
st_route_11:  .asciz "Intel 汇编 → Clang 汇编器 → Program.o → Program.exe"
st_route_12:  .asciz "AMD64 COFF → Program.s → Program.o     ·     仅核对，不链接"
.endif
.endif
.balign 8
st_steps:
.ifdef OBJECT_DESK
    .zero 8*16
    .quad st_switch_8,st_route_8
    .zero 3*16
    .quad st_switch_12,st_route_12
.else
.irp i,0,1,2,3,4,5,6,7,8,9,10,11,12
    .quad st_switch_\i,st_route_\i
.endr
.endif
st_digits: .ascii "0123456789ABCDEF"
.text
# Mode = 4 * source kind + 2 * Clang route + link. Object files have
# exactly one mode. UI state alone cannot request linking an input object.
.Lst_route:
    sub rsp,40
    mov eax,[rip+st_kind]
    cmp eax,3
    ja .Lst_route_empty
    shl eax,2
    .ifdef OBJECT_DESK
    cmp eax,8
    jb .Lst_route_empty
    .else
    mov [rsp+32],eax
    cmp eax,12
    je 1f
    mov rcx,[rip+st_hwnd]
    mov edx,ST_NATIVE
    call IsDlgButtonChecked
    test eax,eax
    jnz 2f
    or dword ptr [rsp+32],2
2:  mov rcx,[rip+st_hwnd]
    mov edx,ST_LINK
    call IsDlgButtonChecked
    and eax,1
    or eax,[rsp+32]
1:
    .endif
    mov [rip+st_mode],eax
    shl eax,4
    lea rdx,[rip+st_steps]
    mov r8,[rdx+rax+8]
    mov edx,ST_ROUTE
    call .Lst_label
.Lst_route_empty:
    add rsp,40
    ret

.Lst_unlock:
    sub rsp,40
    enable ST_PICK,1
    enable ST_SAMPLE,1
    enable ST_THEORY,1
    .ifndef OBJECT_DESK
    xor eax,eax
    cmp dword ptr [rip+st_kind],3
    setb al
    mov [rsp+32],eax
    enable ST_NATIVE,eax
    mov eax,[rsp+32]
    enable ST_LINK,eax
    .endif
    xor eax,eax
    cmp dword ptr [rip+st_kind],4
    setb al
    enable ST_BUILD,eax
    add rsp,40
    ret

.Lst_clear_output:
    sub rsp,40
    enable ST_LOG,0
    .ifndef OBJECT_DESK
    enable ST_C,0
    .endif
    enable ST_S,0
    enable ST_LIST,0
    enable ST_BROWSE,0
    label ST_OUTPUT,st_empty
    label ST_TEXT,st_empty
    add rsp,40
    ret

# Append eight hex digits to a UTF-16 output name at RDI.
.Lst_hex:
    lea r8,[rip+st_digits]
    mov edx,eax
    mov ecx,8
1:  rol edx,4
    mov eax,edx
    and eax,15
    movzx eax,byte ptr [r8+rax]
    stosw
    dec ecx
    jnz 1b
    ret

# Build-PID-TICK-COUNTER is relative to the app. The command-line driver
# creates it exclusively and is still responsible for rejecting any race.
.Lst_output:
    push rdi
    sub rsp,32
    mov eax,[rip+st_hidden]
    dec eax
    cmp eax,1                         # explicit output only in modes 1 and 2
    jbe 2f
    lea rdi,[rip+st_candidate]
    mov rax,0x006c006900750042
    stosq
    mov eax,0x002d0064
    stosd
    call GetCurrentProcessId
    call .Lst_hex
    mov ax,45
    stosw
    call GetTickCount
    call .Lst_hex
    mov ax,45
    stosw
    inc dword ptr [rip+st_seq]
    mov eax,[rip+st_seq]
    call .Lst_hex
    xor eax,eax
    stosw
    lea rcx,[rip+st_candidate]
    lea rdx,[rip+st_dest]
    call .Lst_full
    test eax,eax
    jz 3f
2:  lea rcx,[rip+st_dest]
    call lstrlenW
    cmp eax,236                         # leave space for Program.disasm.txt
    ja 4f
    lea rcx,[rip+st_dest]
    call GetFileAttributesW
    cmp eax,-1
    jne 4f
    mov eax,1
    jmp 3f
4:  xor eax,eax
3:  add rsp,32
    pop rdi
    ret

# Each path fits in 260 UTF-16 units. Worst-case UTF-8 size < 780 bytes.
# The combined command converts back into wa_cmd (1024 UTF-16 units).
.Lst_quoted:
    sub rsp,72
    mov al,34
    stosb
    mov r8,rcx
    mov r9d,-1
    mov ecx,65001
    mov edx,0x80                      # WC_ERR_INVALID_CHARS
    mov [rsp+32],rdi
    mov qword ptr [rsp+40],800
    mov qword ptr [rsp+48],0
    mov qword ptr [rsp+56],0
    call WideCharToMultiByte
    test eax,eax
    jz 1f
    lea rdi,[rdi+rax-1]
    mov al,34
    stosb
    mov eax,1
1:  add rsp,72
    ret

.Lst_start:
    push rsi
    push rdi
    sub rsp,56
    cmp qword ptr [rip+st_worker],0
    jne .Lst_return
    cmp dword ptr [rip+st_kind],3
    ja .Lst_return
    lea rcx,[rip+wa_app]
    call SetCurrentDirectoryW
    test eax,eax
    jz .Lst_start_error
    call .Lst_route
    call .Lst_clear_output
    call .Lst_output
    test eax,eax
    jz .Lst_start_error
    mov eax,[rip+st_mode]
    mov [rip+st_built],eax
    shl eax,4
    lea rsi,[rip+st_steps]
    mov rsi,[rsi+rax]
    lea rdi,[rip+st_cmd]
1:  lodsb
    test al,al
    jz 2f
    stosb
    jmp 1b
2:  lea rcx,[rip+st_src]
    call .Lst_quoted
    test eax,eax
    jz .Lst_start_error
    mov al,32
    stosb
    lea rcx,[rip+st_dest]
    call .Lst_quoted
    test eax,eax
    jz .Lst_start_error
    xor eax,eax
    stosb
    setpath ST_OUTPUT,st_dest
    mov dword ptr [rip+st_last],0
    mov dword ptr [rip+wa_length],0
    mov rcx,[rip+st_hwnd]
    mov edx,ST_TIMER
    mov r8d,160
    xor r9d,r9d
    call SetTimer
    test rax,rax
    jz .Lst_start_error
    xor ecx,ecx
    xor edx,edx
    lea r8,[rip+.Lst_run]
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    mov qword ptr [rsp+40],0
    call CreateThread
    test rax,rax
    jz .Lst_thread_error
    mov [rip+st_worker],rax
    enable ST_BUILD,0
    .ifndef OBJECT_DESK
    enable ST_NATIVE,0
    enable ST_LINK,0
    .endif
    enable ST_PICK,0
    enable ST_SAMPLE,0
    enable ST_THEORY,0
    label ST_NOTE,st_inflight
    jmp .Lst_return
.Lst_thread_error:
    mov rcx,[rip+st_hwnd]
    mov edx,ST_TIMER
    call KillTimer
.Lst_start_error:
    label ST_NOTE,st_start_bad
    cmp dword ptr [rip+st_hidden],0
    je .Lst_return
    mov ecx,2
    call PostQuitMessage
.Lst_return:
    add rsp,56
    pop rdi
    pop rsi
    ret

.Lst_run:
    lea rcx,[rip+st_cmd]
    xor edx,edx
    jmp wa_run

# Only the UI thread updates controls. wa_run appends bytes before
# publishing an aligned length. No input or view can change mid-build.
.Lst_poll:
    sub rsp,40
    mov rcx,[rip+st_worker]
    test rcx,rcx
    jz .Lst_poll_done
    xor edx,edx
    call WaitForSingleObject
    cmp eax,258
    jne .Lst_complete
    mov eax,[rip+wa_length]
    cmp eax,[rip+st_last]
    je .Lst_poll_done
    mov [rip+st_last],eax
    call .Lst_log
    jmp .Lst_poll_done
.Lst_complete:
    test eax,eax
    jnz .Lst_poll_done
    mov rcx,[rip+st_hwnd]
    mov edx,ST_TIMER
    call KillTimer
    mov rcx,[rip+st_worker]
    call CloseHandle
    mov qword ptr [rip+st_worker],0
    call .Lst_unlock
    enable ST_LOG,1
    call .Lst_log
    call .Lst_views
    call .Lst_result
    mov eax,[rip+st_hidden]
    dec eax
    cmp eax,1
    ja .Lst_poll_done
    cmp dword ptr [rip+wa_code],0
    jne .Lst_smoke_failed
    test eax,eax
    jnz .Lst_smoke_ok
    # In --smoke exercise all three real read-only previews, including the
    # edit control, with the same Identity.lean that the example button uses.
    .ifdef GUI_DRIVER
    mov dword ptr [rsp+32],ST_S
    cmp dword ptr [rip+st_kind],2
    jae 1f
    .endif
    mov dword ptr [rsp+32],ST_C
1:  mov ecx,[rsp+32]
    call .Lst_preview
    cmp dword ptr [rip+st_count],0
    je .Lst_smoke_failed
    mov rcx,[rip+st_hwnd]
    mov edx,ST_TEXT
    call GetDlgItem
    mov rcx,rax
    call GetWindowTextLengthW
    test eax,eax
    jz .Lst_smoke_failed
    inc dword ptr [rsp+32]
    cmp dword ptr [rsp+32],ST_LIST
    jbe 1b
.Lst_smoke_ok:
    xor ecx,ecx
    jmp 2f
.Lst_smoke_failed:
    mov ecx,1
2:  call PostQuitMessage
.Lst_poll_done:
    add rsp,40
    ret

.Lst_result:
    sub rsp,40
    mov eax,[rip+wa_code]
    cmp eax,-1
    jne 2f
    mov eax,[rip+wa_error]
    cmp eax,1460
    je 1f
    cmp eax,122
    je 1f
    label ST_NOTE,st_start_bad
    jmp 5f
1:  label ST_NOTE,st_timeout
    jmp 5f
2:  test eax,eax
    jz 3f
    label ST_NOTE,st_fail
    jmp 5f
3:  cmp dword ptr [rip+st_built],12
    jne 4f
    label ST_NOTE,st_checked
    jmp 5f
4:
    .ifndef OBJECT_DESK
    test byte ptr [rip+st_built],1
    jz 6f
    label ST_NOTE,st_success_exe
    jmp 5f
6:
    .endif
    label ST_NOTE,st_success
5:  add rsp,40
    ret
