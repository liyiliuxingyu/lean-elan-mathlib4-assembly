# SPDX-License-Identifier: Apache-2.0
# Windows x64 front end for the offline Lean-Builder directory.
# One explicit build at a time. No cmd.exe, no execution of output files.
.ifdef OBJECT_DESK
.ifndef GUI_DRIVER
.error "OBJECT_DESK requires GUI_DRIVER"
.endif
.endif
.ifdef GUI_DRIVER
.ifndef FIELD_DRIVER
.error "GUI_DRIVER requires FIELD_DRIVER"
.endif
.endif
.equ WA_TIMEOUT_MS,5400000
.include "runner.inc"
.equ ST_VIEW_LIMIT,1048576
.equ ST_INPUT,101
.equ ST_PICK,102
.equ ST_SAMPLE,103
.equ ST_THEORY,104
.equ ST_NATIVE,105
.equ ST_LINK,106
.equ ST_ROUTE,107
.equ ST_BUILD,108
.equ ST_LOG,109
.equ ST_C,110
.equ ST_S,111
.equ ST_LIST,112
.equ ST_BROWSE,113
.equ ST_TEXT,114
.equ ST_NOTE,115
.equ ST_OUTPUT,116
.equ ST_TIMER,33

.bss
.balign 16
st_hwnd:       .skip 8
st_worker:     .skip 8
st_args:       .skip 8
st_msg:        .skip 48
st_open:       .skip 152
st_src:        .skip 520
st_dest:       .skip 520
st_candidate:  .skip 520
st_absolute:   .skip 520
st_item:       .skip 576
st_u16:        .skip 2048
st_cmd:        .skip 4096
st_argc:       .skip 4
st_hidden:     .skip 4
st_kind:       .skip 4
st_mode:       .skip 4
st_seq:        .skip 4
st_last:       .skip 4
st_built:      .skip 4
st_test_mode:  .skip 4
st_preselect:  .skip 4
st_count:      .skip 4
st_filedata:   .skip ST_VIEW_LIMIT+4
st_display:    .skip ST_VIEW_LIMIT*4+8

.section .rdata,"dr"
st_empty:      .asciz ""
.ifdef OBJECT_DESK
st_invalid:     .asciz "请选择 .o、.obj 或 .field64 格式的 .s 文件，路径需短于 260 个字符。"
st_multiple:    .asciz "一次只能拖入一个文件。"
st_initial:     .asciz "请选择示例，或将一个目标文件拖入窗口。"
st_intro:       .asciz "从两个示例开始\r\n\r\n1. 选择 Windows 或 Linux 目标文件，点击“开始检查”。\r\n2. 选择“字段汇编”查看可重新组装的内容。\r\n3. 选择“机器码与指令”对照每条指令的偏移和字节。\r\n\r\n也可打开自己保存的 .field64 汇编，重新生成目标文件。"
st_selected:    .asciz "正在预览汇编。点击“开始检查”可重新生成目标文件。"
st_object_info: .asciz "点击主按钮后会在新目录中保存四份文件。\r\n\r\nDirect.obj                输入副本\r\nProgram.s                 .field64 字段汇编\r\nProgram.o                 重新组装的目标文件\r\nProgram.disasm.txt        偏移、机器码与指令\r\n\r\n日志中的 MATCH 表示两个目标文件逐字节一致。"
st_object_note: .asciz "已选择目标文件。点击“开始检查”会核对每一个字节。"
st_input_bad:   .asciz "无法读取输入文件。请检查路径和权限。"
st_setup_bad:   .asciz "请完整解压应用到较短的本地路径。"
st_start_bad:   .asciz "无法启动。请检查路径、写入权限和 LeanFieldInspect.exe。"
st_inflight:    .asciz "正在检查。处理期间可以查看日志。"
st_busy:        .asciz "检查尚未完成，完成后可以关闭窗口。"
st_fail:        .asciz "检查失败。请查看日志，确认文件格式和所需工具。"
st_timeout:     .asciz "已超出时间或日志上限。请查看日志。"
st_success:     .asciz "已生成目标文件和机器码清单。可切换视图或打开输出目录。"
st_checked:     .asciz "目标文件逐字节一致。选择“字段汇编”或“机器码与指令”查看结果。"
st_no_view:     .asciz "无法读取所选文件，请检查输出目录。"
st_view_note:   .asciz "只读预览。可在输出目录中另存文件。"
st_truncated:   .asciz "只显示前 1 MiB。请打开输出目录查看完整文件。"
st_long_log:    .asciz "日志较长，窗口只显示最后 1 MiB。"
st_folder_bad:  .asciz "无法打开目录。可选中下方路径并复制。"
st_default:     .asciz "目标文件 → 字段汇编 → 重新组装 → 逐字节核对 → 机器码与指令"
st_probe:       .asciz "examples\\Windows.o"
st_identity:    .asciz "examples\\Linux.o"
.else
st_invalid:    .asciz "请选择一个本机可读的 .lean、.c、.s、.o 或 .obj 文件，路径须少于 260 个字符。"
st_multiple:   .asciz "一次只能拖入一个文件。"
st_initial:    .asciz "选择文件或示例后再构建。结果另存至新目录，不会自动运行生成的程序。"
st_intro:      .asciz "可以从 Lean 源码、生成的 C、汇编或目标文件开始。\r\n\r\n先试“有 main 的程序”，点击“开始构建”。\r\n构建完成后，在这里切换查看 C 源码、汇编和反汇编。\r\n\r\n若只有定理和定义，请取消勾选“链接 Program.exe”。"
st_selected:   .asciz "正在预览输入文件。核对构建方式后，点击“开始构建”。"
.ifdef GUI_DRIVER
st_object_info: .asciz "点击主按钮后会在新目录中保存四份文件。\r\n\r\nDirect.obj                输入副本\r\nProgram.s                 .field64 字段汇编\r\nProgram.o                 重新组装的目标文件\r\nProgram.disasm.txt        偏移、机器码与指令\r\n\r\n日志中的 MATCH 表示两个目标文件逐字节一致。"
.else
st_object_info:.asciz "已选目标文件。点击“开始构建”会在新目录中保存三份文件。\r\n\r\nDirect.obj    输入副本\r\nProgram.s     从目标文件还原的汇编\r\nProgram.o     用手写汇编器重组的目标文件\r\n\r\n请在日志中确认 MATCH 和 OK。此步骤不链接，也不运行程序。"
.endif
.ifdef FIELD_DRIVER
st_object_note: .asciz "支持本项目可还原的 x86-64 COFF 或 ELF 目标文件。"
.else
st_object_note:.asciz "只支持本项目可还原的 AMD64 COFF 目标文件。"
.endif
st_input_bad:  .asciz "无法预览输入文件。请检查读取权限或重新选择文件。"
st_setup_bad:  .asciz "请完整解压 Lean-Builder 到较短的本地路径。"
.ifdef FIELD_DRIVER
st_start_bad: .asciz "无法开始构建。请检查路径长度、输出权限和 LeanFieldBuild.exe。"
.else
st_start_bad:  .asciz "无法开始构建。请检查路径长度、输出权限和 LeanAsmBuild.exe。"
.endif
st_inflight:   .asciz "正在构建，请稍候。你可以查看日志或最小化此窗口。"
st_busy:       .asciz "构建尚未完成，完成后可以关闭窗口。"
st_fail:       .asciz "构建失败。请查看日志，并检查源码、所选路线和依赖。"
st_timeout:    .asciz "已超出运行时间或日志上限，请查看已捕获的输出。"
st_success:    .asciz "构建完成。可以查看输出文件或打开目录。"
st_success_exe:.asciz "已链接 Program.exe，未运行。可以在输出目录中查看。"
.ifdef FIELD_DRIVER
.ifdef GUI_DRIVER
st_checked: .asciz "逐字节核对通过。选择“汇编”或“反汇编”查看字段和指令。"
.else
st_checked: .asciz "已还原并重新组装，全部字节一致。"
.endif
.else
st_checked:    .asciz "目标文件已还原并重新组装。比较通过，仅忽略 COFF 时间戳。"
.endif
st_no_view:    .asciz "无法读取所选文件，请检查输出目录。"
st_view_note:  .asciz "只读预览。要修改文件，请打开输出目录并在编辑器中另存。"
st_truncated:  .asciz "只显示前 1 MiB。请打开输出目录查看完整文件。"
st_long_log:   .asciz "日志较长，窗口只显示最后 1 MiB。"
st_folder_bad: .asciz "无法打开目录。可选中下方路径并复制。"
.ifdef FIELD_DRIVER
st_chk_src: .asciz "从目标文件还原 .field64 汇编并逐字节核对"
.else
st_chk_src:    .asciz "先生成目标文件，再用手写汇编还原并重组"
.endif
.ifdef FIELD_DRIVER
st_chk_asm: .asciz "使用 lean-fieldview 重组 .field64 汇编"
.else
st_chk_asm:    .asciz "使用手写汇编器（用于 lean-object 还原的 .s）"
.endif
st_chk_obj:    .asciz "用手写汇编还原、重组并核对目标文件"
.ifdef FIELD_DRIVER
st_default: .asciz "Lean → C → Direct.obj → .field64 → Program.o     ·     可选链接 Program.exe"
.else
st_default:    .asciz "Lean → C → Direct.obj → 汇编 → Program.o     ·     可选链接 Program.exe"
.endif
st_probe:      .asciz "examples\\Probe.lean"
st_identity:   .asciz "examples\\Identity.lean"
.endif
.ifdef GUI_DRIVER
st_smoke_file: .asciz "--smoke-file"
.endif
st_smoke:      .asciz "--smoke"
.ifdef STUDIO_TEST
st_exercise:   .asciz "--test"
st_inspect:    .asciz "--inspect"
.endif
# OPENFILENAMEW filter. Two strings followed by an extra zero word.
st_filter:
.ifdef OBJECT_DESK
    .short 76,101,97,110,65,115,109,32,32,40,42,46,111,44,32,42,46,111,98,106,44,32,42,46,115,41,0,42,46,111,59,42,46,111,98,106,59,42,46,115,0,0
.else
    .short 76,101,97,110,65,115,109,32,40,46,108,101,97,110,44,32,46,99,44,32,46,115,44,32,46,111,44,32,46,111,98,106,41,0
    .short 42,46,108,101,97,110,59,42,46,99,59,42,46,115,59,42,46,111,59,42,46,111,98,106,0,0
.endif
st_lean_ext:   .short 46,108,101,97,110,0
st_c_ext:      .short 46,99,0
st_s_ext:      .short 46,115,0
st_o_ext:      .short 46,111,0
st_obj_ext:    .short 46,111,98,106,0
.balign 8
st_extensions: .quad st_lean_ext,st_c_ext,st_s_ext,st_o_ext,st_obj_ext
.text
.macro label id,msg
    mov edx,\id
    lea r8,[rip+\msg]
    call .Lst_label
.endm
.macro enable id,value
    mov edx,\id
    mov r8d,\value
    call .Lst_enable
.endm
.macro check id,value
    mov rcx,[rip+st_hwnd]
    mov edx,\id
    mov r8d,\value
    call CheckDlgButton
.endm
.macro setpath id,path
    mov rcx,[rip+st_hwnd]
    mov edx,\id
    lea r8,[rip+\path]
    call SetDlgItemTextW
.endm

# UI helpers take fixed UTF-8 literals in R8. Paths stay UTF-16.
.Lst_label:
    sub rsp,56
    mov [rsp+40],edx
    mov rcx,r8
    lea rdx,[rip+st_u16]
    mov r8d,1024
    call wa_wide
    mov rcx,[rip+st_hwnd]
    mov edx,[rsp+40]
    lea r8,[rip+st_u16]
    call SetDlgItemTextW
    add rsp,56
    ret
.Lst_enable:
    sub rsp,40
    mov [rsp+32],r8d
    mov rcx,[rip+st_hwnd]
    call GetDlgItem
    mov rcx,rax
    mov edx,[rsp+32]
    call EnableWindow
    add rsp,40
    ret

# Resolve a path before wa_setup can change the current directory. Reject
# a quote even on the externally supplied command line. Every path later
# occurs as a separate quoted argument, never as a command or switch.
.Lst_full:
    sub rsp,56
    mov [rsp+40],rdx
    cmp word ptr [rcx],0
    je 3f
    mov r8,rdx
    mov edx,260
    xor r9d,r9d
    call GetFullPathNameW
    test eax,eax
    jz 3f
    cmp eax,260
    jae 3f
    mov rdx,[rsp+40]
    cmp word ptr [rdx+rax*2-2],92
    je 3f
    xor ecx,ecx
1:  cmp word ptr [rdx+rcx*2],34
    je 3f
    inc ecx
    cmp ecx,eax
    jb 1b
    jmp 4f
3:  xor eax,eax
4:  add rsp,56
    ret

# RCX = candidate path. Commit only after validation.
.Lst_select:
    push rbx
    push rsi
    push rdi
    sub rsp,32
    lea rdx,[rip+st_absolute]
    call .Lst_full
    test eax,eax
    jz .Lst_select_bad
    lea rsi,[rip+st_absolute]
    lea rdi,[rsi+rax*2]
1:  cmp rdi,rsi
    jbe .Lst_select_bad
    sub rdi,2
    cmp word ptr [rdi],92
    je .Lst_select_bad
    cmp word ptr [rdi],46
    jne 1b
    xor ebx,ebx
2:  lea rax,[rip+st_extensions]
    mov rdx,[rax+rbx*8]
    mov rcx,rdi
    call lstrcmpiW
    test eax,eax
    jz 3f
    inc ebx
    cmp ebx,5
    jb 2b
    jmp .Lst_select_bad
3:  mov rcx,rsi
    call GetFileAttributesW
    cmp eax,-1
    je .Lst_select_bad
    test eax,16
    jnz .Lst_select_bad
    cmp ebx,4
    jne 4f
    dec ebx
4:
.ifdef GUI_DRIVER
    # The object desk and --smoke-file never accept code that uses Lean or C.
.ifndef OBJECT_DESK
    cmp dword ptr [rip+st_hidden],1
    jne .Lst_accept_kind
.endif
.ifdef OBJECT_DESK
    cmp ebx,2
    jb .Lst_select_bad
.else
    cmp dword ptr [rip+st_preselect],0
    je .Lst_accept_kind
    cmp ebx,2
    jb .Lst_select_bad
.Lst_accept_kind:
.endif
.endif
    mov [rip+st_kind],ebx
    lea rdi,[rip+st_src]
    mov ecx,65
    rep movsq
    setpath ST_INPUT,st_src
    .ifndef OBJECT_DESK
    check ST_NATIVE,1
    check ST_LINK,0
    label ST_NATIVE,st_chk_src
    cmp ebx,2
    jb 5f
    je 6f
    label ST_NATIVE,st_chk_obj
    jmp 5f
6:  label ST_NATIVE,st_chk_asm
5:
    .endif
    call .Lst_clear_output
    call .Lst_unlock
    call .Lst_route
    cmp ebx,3
    je 7f
    call .Lst_input_preview
    jmp 8f
7:  label ST_TEXT,st_object_info
    label ST_NOTE,st_object_note
8:  mov eax,1
    jmp .Lst_select_done
.Lst_select_bad:
    label ST_NOTE,st_invalid
    xor eax,eax
.Lst_select_done:
    add rsp,32
    pop rdi
    pop rsi
    pop rbx
    ret

.Lst_example:
    sub rsp,40
    lea rdx,[rip+st_candidate]
    mov r8d,260
    call wa_wide
    lea rcx,[rip+st_candidate]
    call .Lst_select
    add rsp,40
    ret

.Lst_pick:
    push rdi
    sub rsp,32
    lea rdi,[rip+st_open]
    mov ecx,19
    xor eax,eax
    rep stosq
    lea rcx,[rip+st_open]
    mov dword ptr [rcx],152
    mov rax,[rip+st_hwnd]
    mov [rcx+8],rax
    lea rax,[rip+st_filter]
    mov [rcx+24],rax
    mov dword ptr [rcx+44],1
    lea rax,[rip+st_candidate]
    mov word ptr [rax],0
    mov [rcx+48],rax
    mov dword ptr [rcx+56],260
    mov dword ptr [rcx+96],0x8180c
    call GetOpenFileNameW
    test eax,eax
    jz 1f
    lea rcx,[rip+st_candidate]
    call .Lst_select
1:  add rsp,32
    pop rdi
    ret

.include "studio-build.inc"
.include "studio-view.inc"
.include "studio-dialog.inc"
.include "studio-layout.inc"
