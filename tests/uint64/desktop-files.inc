# SPDX-License-Identifier: Apache-2.0
# Only linked into the test executable in a fresh private directory.
# Replace the interactive picker, leaving file handling and controls intact.
.section .rdata,"dr"
.Ltest_asm: .asciz "编辑 汇编.s"
.Ltest_obj: .asciz "编辑 目标.o"
.Ltest_exe: .asciz "编辑 程序.exe"
.Ltest_keep: .asciz "已有 文件.exe"
.text
ui_test_pick:
    sub rsp,40
    lea rcx,[rip+.Ltest_asm]
    cmp r12d,UI_SAVE_ASM
    je 1f
    cmp r12d,UI_OPEN_ASM
    je 1f
    lea rcx,[rip+.Ltest_obj]
    cmp r12d,UI_WRITE_OBJ
    je 1f
    lea rcx,[rip+.Ltest_exe]
    cmp r12d,UI_LINK_EXE
    je 1f
    lea rcx,[rip+.Ltest_keep]
    cmp r12d,UI_SAVE_EXE
    je 1f
    xor eax,eax
    jmp 2f
1:  lea rdx,[rip+ui_chars]
    mov r8d,260
    call wa_wide
    test eax,eax
    jz 2f
    lea rcx,[rip+ui_chars]
    mov edx,260
    lea r8,[rip+ui_name]
    xor r9d,r9d
    call GetFullPathNameW
    cmp eax,260
    jb 2f
    xor eax,eax
2:  add rsp,40
    ret

# wa_buffer initially contains the edited COFF module. Save it, save the
# modified text, clear the pane and reopen that text through the real control.
ui_test_files:
    sub rsp,40
    call ui_save_bytes
    mov r12d,UI_SAVE_ASM
    call ui_run
    test eax,eax
    jnz .Ltest_fail
    lea rcx,[rip+ui_head]
    call ui_output
    mov rcx,rbx
    mov edx,UI_OPEN_ASM
    mov r8d,0xf5                   # BM_CLICK
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    call SendDlgItemMessageW
    cmp dword ptr [rip+ui_editable],1
    jne .Ltest_fail
    mov r12d,UI_LINK_EXE
    call ui_run
    test eax,eax
    jnz .Ltest_fail
    call ui_save_bytes
    mov r12d,UI_SAVE_EXE
    call ui_run
    test eax,eax
    jnz .Ltest_fail
    call ui_save_bytes             # occupied destination must remain intact
    mov eax,1
    add rsp,40
    ret
.Ltest_fail:
    xor eax,eax
    add rsp,40
    ret
