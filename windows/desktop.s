# SPDX-License-Identifier: Apache-2.0
# Native Unicode dialog. The child processes perform the very same checks
# and code generation as the command line. No interpreter or shell is used.
.include "runner.inc"
.equ INPUT_LIMIT, 1048576
.equ UI_SAMPLE, 101
.equ UI_LOAD, 102
.equ UI_OPEN, 103
.equ UI_SAVE, 104
.equ UI_TEST, 105
.equ UI_SOURCE, 110
.equ UI_RESULT, 111
.equ UI_STATUS, 112
.equ UI_CHECK, 121
.equ UI_ASM, 122
.equ UI_SAVE_ASM, 123
.equ UI_SAVE_OBJ, 124
.equ UI_COPY, 125
.equ UI_RECOVER, 126
.equ UI_SAVE_EXE, 127
.equ UI_OPEN_ASM, 128
.equ UI_WRITE_OBJ, 129
.equ UI_LINK_EXE, 130
.equ UI_CAPTION, 113

.bss
.balign 16
ui_chars: .skip (WA_CAP+2)*2
ui_lines: .skip (WA_CAP+2)*4
ui_font: .skip 8
ui_tmp: .skip 520
ui_temp_dir: .skip 520
ui_name: .skip 520
ui_file: .skip 152
ui_title: .skip 256
ui_n: .skip 4
ui_argc: .skip 4
ui_smoke: .skip 4
ui_status: .skip 4
ui_editable: .skip 4
ui_linking: .skip 4
ui_smoke_size: .skip 4
ui_smoke_data: .skip 8192
ui_recovered_len: .skip 4
ui_recovered_data: .skip WA_CAP
.section .rdata,"dr"
ui_qtitle: .asciz "LeanAsm"
ui_qtext: .asciz "有尚未保存的修改。要放弃这些修改吗？"
ui_head: .asciz "从上面选择示例，或在源码框中输入 Lean 代码。"
ui_hint: .asciz "点“生成汇编”查看代码，或直接生成 .o 和 .exe。"
ui_hint_proof: .asciz "点“检查证明”查看结果。错误示例会报告类型不匹配。"
ui_asm_done: .asciz "下方是可编辑的独立副本。修改后可以另存 .s、组装 .o 或链接 .exe。"
ui_obj_done: .asciz "已保存 Windows x64 COFF 目标文件，可链接调用 lean_u64_eval。"
ui_recovered: .asciz "已从 .o 还原汇编。下方可以直接编辑，上方的 Lean 源码不变。"
ui_edited: .asciz "源码已修改。下方的汇编仍是独立副本，点“生成汇编”才会更新。"
ui_no_object: .asciz "只能反汇编本工具直接生成的 Windows x64 .o 文件。请检查文件是否完整。"
ui_cancel_open: .asciz "已取消打开目标文件。"
ui_saved: .asciz "文件已保存。"
ui_copied: .asciz "已复制输出内容。"
ui_opened: .asciz "已读取 UTF-8 文件。可在这里编辑副本，另存时选择目标文件。"
ui_ok: .asciz "检查通过。"
ui_note: .asciz "已通过汇编版所支持子集的检查。"
ui_tested: .asciz "本机自测通过。"
ui_failed: .asciz "未通过。请查看输出中的错误信息或检查输入是否属于支持的子集。"
ui_io: .asciz "无法读写文件。请检查路径、文件权限和磁盘空间。"
ui_encoding: .asciz "请使用 UTF-8 编码的 .lean 文件，大小不超过 1 MiB。"
ui_worker: .asciz "无法启动程序或读取结果。请完整解压到较短的本地目录。"
ui_empty: .asciz "请先输入 Lean 源码或载入示例。"
ui_modified_asm: .asciz "已编辑汇编。用下方的“组装 .o”或“链接 .exe”构建。上方的源码不变。"
ui_asm_warning: .asciz "下方的汇编有尚未保存的修改。要放弃这些修改吗？"
ui_caption_asm: .asciz "汇编（可编辑）"
ui_caption_output: .asciz "输出（只读）"
ui_bad_asm: .asciz "组装失败。请检查指令、缩进和标签。这里只接受本工具生成的 UInt64 汇编。"
ui_bad_source: .asciz "编译失败。请用“生成汇编”检查上方的 UInt64 源码。"
ui_need_asm: .asciz "请先生成汇编、打开 .s 或反汇编 .o。"
ui_asm_encoding: .asciz "请使用 UTF-8 汇编文本，换行规范化后不超过 4 MiB。"
ui_exe_done: .asciz "已保存独立程序。请在命令提示符中按最后一个定义的参数顺序运行。"
ui_exe_new: .asciz "未保存程序。请使用新文件名，并检查路径和写入权限。"
ui_error: .asciz "操作未完成。"
ui_working: .asciz "正在运行…"
ui_check_cmd: .asciz "bin/lean.exe -"
ui_asm_cmd: .asciz "bin/lean.exe --compile-u64 -"
ui_obj_cmd: .asciz "bin/lean.exe --compile-u64-o - -"
ui_recover_cmd: .asciz "bin/lean.exe --disassemble-u64-o -"
ui_exe_cmd: .asciz "bin/lean.exe --compile-u64-exe - -"
ui_assemble_cmd: .asciz "bin/lean.exe --assemble-u64 - -"
ui_link_cmd: .asciz "bin/lean.exe --link-u64-o - -"
ui_digit5: .short 53,0
ui_invalid_digit: .short 103,0
ui_smoke_obj: .asciz "examples/Mix.o"
ui_smoke_asm: .incbin "Mix-reference.s"
.equ SMOKE_ASM_SIZE,.-ui_smoke_asm
ui_test_cmd: .asciz "WinCheck.exe --batch"
ui_sample_names:
    .quad ui_s1,ui_s2,ui_s3,ui_s4,ui_s5
ui_samples:
    .quad ui_mix,ui_six,ui_proof,ui_reject,ui_core
ui_s1: .asciz "UInt64   ·   两个参数"
ui_s2: .asciz "UInt64   ·   六个参数"
ui_s3: .asciz "命题证明   ·   正确"
ui_s4: .asciz "命题证明   ·   类型错误"
ui_s5: .asciz "依赖类型   ·   正确"
ui_mix: .incbin "Mix.lean"
    .byte 0
ui_six: .incbin "Six.lean"
    .byte 0
ui_proof: .incbin "Proof.lean"
    .byte 0
ui_reject: .incbin "Reject.lean"
    .byte 0
ui_core: .incbin "Core.lean"
    .byte 0
ui_smoke_arg: .short 45,45,115,109,111,107,101,0
ui_consolas: .short 67,111,110,115,111,108,97,115,0
ui_tmp_tag: .short 76,65,83,0
ui_empty_string: .short 0
ui_ext_lean: .short 108,101,97,110,0
ui_ext_s: .short 115,0
ui_ext_o: .short 111,0
ui_ext_exe: .short 101,120,101,0
ui_filter_exe: .short 69,88,69,32,40,42,46,101,120,101,41,0,42,46,101,120,101,0,0
ui_filter_lean: .short 76,101,97,110,32,40,42,46,108,101,97,110,41,0,42,46,108,101,97,110,0,0
ui_filter_s: .short 65,83,77,32,40,42,46,115,41,0,42,46,115,0,0
ui_filter_o: .short 67,79,70,70,32,40,42,46,111,41,0,42,46,111,0,0
.text
.globl win_start
win_start:
    and rsp, -16
    sub rsp, 48
    cld
    call wa_setup
    test eax, eax
    jz .Lui_no_setup
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+ui_argc]
    call CommandLineToArgvW
    test rax, rax
    jz .Lui_no_setup
    mov rbx, rax
    cmp dword ptr [rip+ui_argc], 2
    jne 1f
    mov rsi, [rbx+8]
    lea rdi, [rip+ui_smoke_arg]
    mov ecx, 8
    repe cmpsw
    sete byte ptr [rip+ui_smoke]
1:  mov rcx, rbx
    call LocalFree
    xor ecx, ecx
    call GetModuleHandleW
    mov rcx, rax
    mov edx, 100
    xor r8d, r8d
    lea r9, [rip+ui_dialog]
    mov qword ptr [rsp+32], 0
    call DialogBoxParamW
    mov ebx, eax
    mov rcx, [rip+ui_font]
    test rcx, rcx
    jz 1f
    call DeleteObject
1:  mov ecx, ebx
    call ExitProcess
.Lui_no_setup:
    mov ecx, 2
    call ExitProcess

# UTF-8 -> UTF-16, converting line endings for the native edit control.
# RCX = text, EDX = child id, RBX = dialog throughout the window callback.
ui_set:
    sub rsp, 56
    mov [rsp+40], edx
    lea rdx, [rip+ui_chars]
    mov r8d, WA_CAP+1
    call wa_wide
    test eax, eax
    jz .Lui_set_end
    lea r10, [rip+ui_chars]
    lea r11, [rip+ui_lines]
    xor ecx, ecx
    cmp word ptr [r10], 0xfeff
    jne .Lui_copy
    add r10, 2
.Lui_copy:
    movzx eax, word ptr [r10]
    add r10, 2
    cmp eax, 10
    jne 1f
    cmp ecx, 13
    je 1f
    mov word ptr [r11], 13
    add r11, 2
1:  mov [r11], ax
    add r11, 2
    mov ecx, eax
    test eax, eax
    jnz .Lui_copy
    mov rcx, rbx
    mov edx, [rsp+40]
    lea r8, [rip+ui_lines]
    call SetDlgItemTextW
.Lui_set_end:
    add rsp, 56
    ret

ui_message:
    mov edx, UI_STATUS
    jmp ui_set
ui_output:
    sub rsp,40
    mov [rsp+32],rcx
    xor edx,edx
    call ui_editor_mode
    mov rcx,[rsp+32]
    mov edx,UI_RESULT
    call ui_set
    add rsp,40
    ret

# A callback can be reentered by Windows. Preserve all non-volatile registers
# used by our private helpers and align every call to the Win64 boundary.
ui_dialog:
    push rbx
    push rsi
    push rdi
    push r12
    push r13
    push r14
    push r15
    sub rsp, 128
    mov rbx, rcx
    cmp edx, 0x110
    je .Lui_init
    cmp edx, 0x10
    je .Lui_close
    cmp edx, 0x111
    jne .Lui_unhandled
    movzx r12d, r8w
    shr r8d, 16
    cmp r8d,0x300                  # EN_CHANGE
    jne 1f
    cmp dword ptr [rip+ui_editable],0
    je .Lui_unhandled
    cmp r12d,UI_RESULT
    jne .Lui_source_change
    mov dword ptr [rip+ui_recovered_len],0
    lea rcx,[rip+ui_modified_asm]
    call ui_message
    jmp .Lui_unhandled
.Lui_source_change:
    cmp r12d,UI_SOURCE
    jne .Lui_unhandled
    lea rcx,[rip+ui_edited]
    call ui_message
    jmp .Lui_unhandled
1:  test r8d, r8d
    jnz .Lui_unhandled
    cmp r12d, 2
    je .Lui_close
    cmp r12d, UI_LOAD
    je .Lui_load
    cmp r12d, UI_OPEN
    je .Lui_open
    cmp r12d, UI_SAVE
    je .Lui_save_source
    cmp r12d, UI_TEST
    je .Lui_execute
    cmp r12d, UI_RECOVER
    je .Lui_execute
    cmp r12d, UI_OPEN_ASM
    je .Lui_open_asm
    cmp r12d, UI_SAVE_EXE
    je .Lui_execute
    cmp r12d, UI_WRITE_OBJ
    je .Lui_execute
    cmp r12d, UI_LINK_EXE
    je .Lui_execute
    cmp r12d, UI_COPY
    je .Lui_clipboard
    cmp r12d, UI_CHECK
    jb .Lui_unhandled
    cmp r12d, UI_SAVE_OBJ
    jbe .Lui_execute
.Lui_unhandled:
    xor eax, eax
    jmp .Lui_return
.Lui_handled:
    mov eax, 1
.Lui_return:
    add rsp, 128
    pop r15
    pop r14
    pop r13
    pop r12
    pop rdi
    pop rsi
    pop rbx
    ret

.Lui_init:
    lea rcx, [rip+ui_qtitle]
    lea rdx, [rip+ui_title]
    mov r8d, 128
    call wa_wide
    mov ecx, -16
    xor edx, edx
    xor r8d, r8d
    xor r9d, r9d
    mov qword ptr [rsp+32], 400
    mov qword ptr [rsp+40], 0
    mov qword ptr [rsp+48], 0
    mov qword ptr [rsp+56], 0
    mov qword ptr [rsp+64], 1
    mov qword ptr [rsp+72], 0
    mov qword ptr [rsp+80], 0
    mov qword ptr [rsp+88], 0
    mov qword ptr [rsp+96], 0
    lea rax, [rip+ui_consolas]
    mov [rsp+104], rax
    call CreateFontW
    mov [rip+ui_font], rax
    mov r13d, UI_SOURCE
.Lui_edits:
    mov rcx, rbx
    mov edx, r13d
    mov r8d, 0xc5                   # EM_SETLIMITTEXT
    mov r9d, INPUT_LIMIT
    cmp r13d, UI_SOURCE
    je 1f
    mov r9d, WA_CAP*2
1:  mov qword ptr [rsp+32], 0
    call SendDlgItemMessageW
    mov r9, [rip+ui_font]
    test r9, r9
    jz 2f
    mov rcx, rbx
    mov edx, r13d
    mov r8d, 0x30                   # WM_SETFONT
    mov qword ptr [rsp+32], 1
    call SendDlgItemMessageW
2:  inc r13d
    cmp r13d, UI_RESULT
    jbe .Lui_edits
    xor r13d, r13d
.Lui_labels:
    lea rax, [rip+ui_sample_names]
    mov rcx, [rax+r13*8]
    lea rdx, [rip+ui_chars]
    mov r8d, 1024
    call wa_wide
    mov rcx, rbx
    mov edx, UI_SAMPLE
    mov r8d, 0x143                  # CB_ADDSTRING
    xor r9d, r9d
    lea rax, [rip+ui_chars]
    mov [rsp+32], rax
    call SendDlgItemMessageW
    inc r13d
    cmp r13d, 5
    jb .Lui_labels
    mov rcx, rbx
    mov edx, UI_SAMPLE
    mov r8d, 0x14e                  # CB_SETCURSEL
    xor r9d, r9d
    mov qword ptr [rsp+32], 0
    call SendDlgItemMessageW
    xor r13d, r13d
    call ui_sample
    cmp dword ptr [rip+ui_smoke], 0
    jne .Lui_smoke
    mov r12d, UI_ASM
    call ui_run
    jmp .Lui_handled
.Lui_load:
    call ui_discard
    test eax, eax
    jz .Lui_handled
    mov rcx, rbx
    mov edx, UI_SAMPLE
    mov r8d, 0x147                  # CB_GETCURSEL
    xor r9d, r9d
    mov qword ptr [rsp+32], 0
    call SendDlgItemMessageW
    cmp eax, 5
    jae .Lui_handled
    mov r13d, eax
    call ui_sample
    jmp .Lui_handled
.Lui_execute:
    cmp r12d,UI_CHECK
    je 1f
    cmp r12d,UI_ASM
    je 1f
    cmp r12d,UI_TEST
    je 1f
    cmp r12d,UI_RECOVER
    jne 2f
1:  call ui_guard_asm
    test eax,eax
    jz .Lui_handled
2:  call ui_run
    jmp .Lui_handled
.Lui_clipboard:
    mov rcx, rbx
    mov edx, UI_RESULT
    mov r8d, 0xb1                   # EM_SETSEL
    xor r9d, r9d
    mov qword ptr [rsp+32], -1
    call SendDlgItemMessageW
    mov rcx, rbx
    mov edx, UI_RESULT
    mov r8d, 0x301                  # WM_COPY
    xor r9d, r9d
    mov qword ptr [rsp+32], 0
    call SendDlgItemMessageW
    lea rcx, [rip+ui_copied]
    call ui_message
    jmp .Lui_handled
.Lui_close:
    call ui_discard
    test eax, eax
    jz .Lui_handled
    xor edx, edx
.Lui_finish:
    mov rcx, rbx
    call EndDialog
    jmp .Lui_handled

ui_sample:
    sub rsp, 40
    lea rax, [rip+ui_samples]
    mov rcx, [rax+r13*8]
    mov edx, UI_SOURCE
    call ui_set
    call ui_clean
    lea rcx, [rip+ui_head]
    call ui_output
    lea rcx, [rip+ui_hint]
    cmp r13d, 2
    jb 1f
    lea rcx, [rip+ui_hint_proof]
1:  call ui_message
    add rsp, 40
    ret

ui_clean:
    sub rsp, 40
    mov rcx, rbx
    mov edx, UI_SOURCE
    mov r8d, 0xb9                   # EM_SETMODIFY
    xor r9d, r9d
    mov qword ptr [rsp+32], 0
    call SendDlgItemMessageW
    add rsp, 40
    ret

ui_discard:
    sub rsp, 40
    call ui_guard_asm
    test eax,eax
    jz 2f
    mov rcx, rbx
    mov edx, UI_SOURCE
    mov r8d, 0xb8                   # EM_GETMODIFY
    xor r9d, r9d
    mov qword ptr [rsp+32], 0
    call SendDlgItemMessageW
    test eax, eax
    jz 1f
    lea rcx, [rip+ui_qtext]
    lea rdx, [rip+ui_chars]
    mov r8d, 256
    call wa_wide
    mov rcx, rbx
    lea rdx, [rip+ui_chars]
    lea r8, [rip+ui_title]
    mov r9d, 0x134                  # MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2
    call MessageBoxW
    cmp eax, 6
    sete al
    movzx eax, al
    jmp 2f
1:  mov eax, 1
2:  add rsp, 40
    ret

.include "desktop_assembly.inc"
.include "desktop_io.inc"
.ifdef TEST_UI_FILES
.include "desktop-files.inc"
.endif
