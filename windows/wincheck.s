# SPDX-License-Identifier: Apache-2.0
# A standalone Win7-compatible test client, compiled from assembly only.
# The package builder supplies the expected byte strings and two functions
# emitted by the project's UInt64 compiler, including the 5th/6th arguments.
.equ WA_TIMEOUT_MS, 180000
.include "runner.inc"

.section .rdata,"dr"
.include "cases.inc"

.bss
.balign 16
report: .skip WC_REPORT_CHARS
.balign 2
wide_report: .skip WC_REPORT_CHARS*2
caption: .skip 256
filename: .skip 128
failures: .skip 4
batch: .skip 4
written: .skip 4
actual: .skip 4
argc: .skip 4
.section .rdata,"dr"
intro: .asciz "LeanAsm / Windows x64    |    WinCheck\r\n\r\n"
word_pass: .asciz "PASS   "
word_fail: .asciz "FAIL   "
explain: .asciz "   exit=0x"
win_error: .asciz "  Win32=0x"
timed_out: .asciz "  TIMEOUT"
ending: .asciz "\r\n"
setup_bad: .asciz "FAIL   Cannot use the program folder. Try a short local path.\r\n"
test_mix: .asciz "mix(7, 2) = 22  [compiled native code]"
test_six: .asciz "six(2, 3, 5, 7, 11, 13) = 184  [Win64 ABI]"
summary_ok: .asciz "\r\nPASS   All tests passed on this computer.\r\n"
summary_bad: .asciz "\r\nFAIL   See the failed lines above. Check that the entire ZIP was extracted.\r\n"
ok_title: .asciz "LeanAsm  |  本机自测全部通过"
bad_title: .asciz "LeanAsm  |  部分检查失败，请查看 FAIL 行"
saved: .asciz "\r\nReport saved next to WinCheck.exe\r\n"
nosave: .asciz "\r\nNo log saved (read-only folder or report already exists).\r\n"
hex: .ascii "0123456789ABCDEF"
prefix: .asciz "WinCheck-"
log_ext: .asciz ".txt"
batch_option: .short 45,45,98,97,116,99,104,0
.text

# Small internal helpers use RDI as a report cursor. All the strings and
# table lengths are fixed at build time. Child output is never concatenated.
.Ltext:
    lodsb
    test al, al
    jz 1f
    stosb
    jmp .Ltext
1:  ret
.Lhex:
    mov ecx, 8
    lea rdx, [rip+hex]
1:  rol r8d, 4
    mov eax, r8d
    and eax, 15
    mov al, [rdx+rax]
    stosb
    loop 1b
    ret

# RSI points to a case description. ZF means its result matched.
.Lrecord:
    push rsi
    jne .Lfail
    lea rsi, [rip+word_pass]
    call .Ltext
    pop rsi
    call .Ltext
    jmp .Leol
.Lfail:
    inc dword ptr [rip+failures]
    lea rsi, [rip+word_fail]
    call .Ltext
    pop rsi
    call .Ltext
    lea rsi, [rip+explain]
    call .Ltext
    mov r8d, [rip+actual]
    call .Lhex
    lea rsi, [rip+win_error]
    call .Ltext
    mov r8d, [rip+wa_error]
    call .Lhex
    cmp dword ptr [rip+wa_error], 1460
    jne .Leol
    lea rsi, [rip+timed_out]
    call .Ltext
.Leol:
    lea rsi, [rip+ending]
    jmp .Ltext

.globl win_start
win_start:
    and rsp, -16
    sub rsp, 64
    cld
    call GetCommandLineW
    mov rcx, rax
    lea rdx, [rip+argc]
    call CommandLineToArgvW
    test rax, rax
    jz .Linteractive
    mov rbx, rax
    cmp dword ptr [rip+argc], 2
    jne .Lfree
    mov rsi, [rbx+8]
    lea rdi, [rip+batch_option]
    mov ecx, 8
    repe cmpsw
    sete byte ptr [rip+batch]
.Lfree:
    mov rcx, rbx
    call LocalFree
.Linteractive:
    lea rdi, [rip+report]
    lea rsi, [rip+intro]
    call .Ltext
    call wa_setup
    test eax, eax
    jnz .Lrun
    inc dword ptr [rip+failures]
    lea rsi, [rip+setup_bad]
    call .Ltext
    jmp .Lsummary

.Lrun:
    lea rbx, [rip+case_table]
.Lnext_case:
    mov rcx, [rbx]
    test rcx, rcx
    jz .Lnative
    xor edx, edx
    call wa_run
    mov [rip+actual], eax
    cmp eax, [rbx+28]
    jne .Lcase_result
    mov ecx, [rip+wa_length]
    cmp ecx, [rbx+24]
    jne .Lcase_result
    push rdi
    lea rdi, [rip+wa_buffer]
    mov rsi, [rbx+16]
    repe cmpsb
    pop rdi
.Lcase_result:
    mov rsi, [rbx+8]
    call .Lrecord
    add rbx, 32
    jmp .Lnext_case

.Lnative:
    mov dword ptr [rip+wa_error], 0
    mov ecx, 7
    mov edx, 2
    call lean_u64_eval
    mov [rip+actual], eax
    lea rsi, [rip+test_mix]
    cmp rax, 22
    call .Lrecord
    mov ecx, 2
    mov edx, 3
    mov r8d, 5
    mov r9d, 7
    mov qword ptr [rsp+32], 11
    mov qword ptr [rsp+40], 13
    call check_six
    mov [rip+actual], eax
    lea rsi, [rip+test_six]
    cmp rax, 184
    call .Lrecord
.Lsummary:
    lea rsi, [rip+summary_ok]
    cmp dword ptr [rip+failures], 0
    je 1f
    lea rsi, [rip+summary_bad]
1:  call .Ltext
    cmp dword ptr [rip+batch], 0
    je .Lsave
    mov ecx, -11
    call GetStdHandle
    mov rcx, rax
    call .Lwrite
    jmp .Lexit

.Lsave:
    # CREATE_NEW keeps every earlier report intact. Do not attempt to
    # write outside the program directory if that directory is read-only.
    cmp word ptr [rip+wa_app], 0
    je .Lnosave
    mov r12, rdi
    lea rdi, [rip+wa_buffer]
    lea rsi, [rip+prefix]
    call .Ltext
    call GetCurrentProcessId
    mov r8d, eax
    call .Lhex
    lea rsi, [rip+log_ext]
    call .Ltext
    mov byte ptr [rdi], 0
    mov rdi, r12
    lea rcx, [rip+wa_buffer]
    lea rdx, [rip+filename]
    mov r8d, 64
    call wa_wide
    lea rcx, [rip+filename]
    mov edx, 0x40000000
    mov r8d, 1
    xor r9d, r9d
    mov qword ptr [rsp+32], 1
    mov qword ptr [rsp+40], 0x80
    mov qword ptr [rsp+48], 0
    call CreateFileW
    cmp rax, -1
    je .Lnosave
    mov rbx, rax
    mov rcx, rax
    call .Lwrite
    mov r12d, eax
    mov rcx, rbx
    call CloseHandle
    test r12d, r12d
    jz .Lnosave
    lea rsi, [rip+saved]
    jmp .Ldialog
.Lnosave:
    lea rsi, [rip+nosave]
.Ldialog:
    call .Ltext
    mov byte ptr [rdi], 0
    lea rcx, [rip+report]
    lea rdx, [rip+wide_report]
    mov r8d, WC_REPORT_CHARS
    call wa_wide
    lea rcx, [rip+ok_title]
    mov ebx, 0x40
    cmp dword ptr [rip+failures], 0
    je 1f
    lea rcx, [rip+bad_title]
    mov ebx, 0x10
1:  lea rdx, [rip+caption]
    mov r8d, 128
    call wa_wide
    xor ecx, ecx
    lea rdx, [rip+wide_report]
    lea r8, [rip+caption]
    mov r9d, ebx
    call MessageBoxW
.Lexit:
    xor ecx, ecx
    cmp dword ptr [rip+failures], 0
    setne cl
    call ExitProcess
    ud2

.Lwrite:
    sub rsp, 56
    lea rdx, [rip+report]
    mov r8, rdi
    sub r8, rdx
    mov [rsp+40], r8d
    lea r9, [rip+written]
    mov qword ptr [rsp+32], 0
    call WriteFile
    test eax, eax
    jz 1f
    mov edx, [rip+written]
    cmp edx, [rsp+40]
    sete al
    movzx eax, al
1:  add rsp, 56
    ret
