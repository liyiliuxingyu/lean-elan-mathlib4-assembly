# SPDX-License-Identifier: Apache-2.0
# Recreate the pinned Windows programs from verified assembly.
# Fixed ASCII operands, UTF-16 working directory, no shell or PATH lookup.
.intel_syntax noprefix
.include "rebuild-data.inc"

.equ ALL, 0
.equ JUST_LEAN, 1
.equ TEST, 2
.ifdef LEAN_SOURCES
.equ INPUTS,3
.equ CHECK_INPUTS,4
.endif
.equ CAP, 512
.section .rdata,"dr"
usage:
.ifdef ELAN_COFF
    .ascii "ElanRebuild / Windows x64 / handwritten COFF linker\r\n"
    .ascii "  ElanRebuild.exe --check    verify 785 assembly sources in memory\r\n"
    .ascii "  ElanRebuild.exe --all      rebuild 169 libraries, 8 objects and elan.exe (default)\r\n"
.else
.ifdef LEAN_COFF
    .ascii "Lean x64 fixed-layout COFF linker / handwritten assembly\r\n"
.endif
    .ascii "LeanRebuild / Windows x64\r\n"
.ifdef LEAN_SOURCES
    .ascii "  LeanRebuild.exe --inputs   export 29 libraries and three startup objects\r\n"
    .ascii "  LeanRebuild.exe --check-inputs  verify those dependencies in memory\r\n"
    .ascii "  LeanRebuild.exe --check    verify tools, plans and all assembly sets\r\n"
.else
    .ascii "  LeanRebuild.exe --check    verify tools, plans and both assembly sets\r\n"
.endif
    .ascii "  LeanRebuild.exe --lean     rebuild libraries and lean.exe\r\n"
    .ascii "  LeanRebuild.exe --all      rebuild libraries and all 9 programs (default)\r\n"
.endif
    .asciz "Use a trusted local kit. Wait for MATCH.txt in the new Run folder.\r\n"
opt_help:  .asciz "--help"
opt_check: .asciz "--check"
.ifdef LEAN_SOURCES
opt_inputs: .asciz "--inputs"
opt_check_inputs: .asciz "--check-inputs"
.endif
.ifndef ELAN_COFF
opt_lean:  .asciz "--lean"
.endif
opt_all:   .asciz "--all"
fixed:     .asciz "Verifying tools, plans, licenses and source manifests...\r\n"
.ifdef ELAN_COFF
pack:      .asciz "Assembling 785 Elan, Rust and MinGW sources...\r\n"
verify:    .asciz "Verifying 169 libraries, eight objects and the reference response file...\r\n"
.else
pack:      .asciz "Assembling 12120 Lean, Std, Lake and Mathlib modules...\r\n"
runtime:   .asciz "Assembling runtime, kernel, solver and program inputs (174)...\r\n"
verify:    .asciz "Verifying 4 archives and 12 driver objects...\r\n"
.endif
linking:   .asciz "Linking "
match:     .asciz "  SHA-256 MATCH\r\n"
checked:   .asciz "CHECK PASSED. No output directory created.\r\n"
.ifdef ELAN_COFF
done:      .asciz "Elan 4.2.4 matches the reference. See MATCH.txt in "
.else
done:      .asciz "All requested programs match. See MATCH.txt in "
.endif
folder:    .asciz "New output folder: "
endl:      .asciz "\r\n"
bad_file:  .asciz "Missing or changed file: "
.ifdef ELAN_COFF
bad_path:  .asciz "Use a short local path for Elan-Rebuild (at most 128 UTF-16 units).\r\n"
.else
bad_path:  .asciz "Use a short local path for Lean-Rebuild (at most 128 UTF-16 units).\r\n"
.endif
bad_run:   .asciz "Could not create a fresh output directory or report.\r\n"
bad_child: .asciz "Cannot run tool or tool returned an error. Build incomplete.\r\n"
read_pack: .asciz "bin\\lean-pack.exe"
do_pack:   .asciz "..\\bin\\lean-pack.exe"
.ifdef LEAN_COFF
# No external linker in the in-process x64 build.
.else
do_link:   .asciz "..\\Link\\bin\\ld.lld.exe"
.endif
.ifdef ELAN_COFF
check_mod: .asciz "--check-elan Elan-Windows-Images"
build_mod: .asciz "--elan ..\\Elan-Windows-Images Inputs"
.else
check_mod: .asciz "--check Modules"
check_sys: .asciz "--check-images Windows-Runtime-Images"
build_mod: .asciz "..\\Modules Native"
build_sys: .asciz "--images ..\\Windows-Runtime-Images Support"
.endif
report:    .asciz "MATCH.txt"
hex:       .ascii "0123456789ABCDEF"
env_spec:
    .asciz "PATH=?\\System32"
    .asciz "SystemRoot=?"
    .asciz "TEMP=#"
    .asciz "TMP=#"
    .asciz "TMPDIR=#"
    .asciz "WINDIR=?"
    .byte 0
.data
run:       .asciz "Run-00000000-00000000"

.bss
.balign 8
root:      .skip CAP*2
windir:    .skip CAP*2
path:      .skip CAP*2
app:       .skip CAP*2
command:   .skip CAP*2
env:       .skip CAP*16
startup:   .skip 104
proc:      .skip 24
size:      .skip 8
hash:      .skip 32
argc:      .skip 4
written:   .skip 4
status:    .skip 4

.text
.macro say msg
    lea rsi,[rip+\msg]
    mov ecx,-11
    call .Lsay
.endm
.macro launch tool,opts
    lea rsi,[rip+\tool]
    lea rdx,[rip+\opts]
    call .Llaunch
.endm
.macro option text,m
    mov rcx,[r15+8]
    lea rdx,[rip+\text]
    call .Lequal
    jne 1f
    mov ebx,\m
    jmp .Lready
1:
.endm

.globl win_start
win_start:
    and rsp,-16
    sub rsp,96
    cld
    call GetCommandLineW
    mov rcx,rax
    lea rdx,[rip+argc]
    call CommandLineToArgvW
    test rax,rax
    jz .Lusage
    mov r15,rax
    mov ebx,ALL
    cmp dword ptr [rip+argc],1
    je .Lready
    cmp dword ptr [rip+argc],2
    jne .Lusage
    option opt_all,ALL
    option opt_check,TEST
.ifndef ELAN_COFF
    option opt_lean,JUST_LEAN
.endif
.ifdef LEAN_SOURCES
    option opt_inputs,INPUTS
    option opt_check_inputs,CHECK_INPUTS
.endif
    mov rcx,[r15+8]
    lea rdx,[rip+opt_help]
    call .Lequal
    jne .Lusage
    say usage
    jmp .Lok
.Lready:
    xor ecx,ecx
    lea rdx,[rip+root]
    mov r8d,CAP
    call GetModuleFileNameW
    test eax,eax
    jz .Lpath_error
    cmp eax,CAP
    jae .Lpath_error
    lea rcx,[rip+root]
.Lstrip:
    test eax,eax
    jz .Lpath_error
    dec eax
    cmp word ptr [rcx+rax*2],92
    jne .Lstrip
    cmp eax,128
    ja .Lpath_error
    mov word ptr [rcx+rax*2],0
    call SetCurrentDirectoryW
    test eax,eax
    jz .Lpath_error
    say fixed
    lea r12,[rip+sources]
    call .Lverify_table
.ifdef LEAN_SOURCES
    call .Ldep_build
    cmp ebx,CHECK_INPUTS
    je .Lchecked
.endif
    cmp ebx,TEST
    jne .Lnew
    call .Lenvironment
    say pack
    launch read_pack,check_mod
.ifndef ELAN_COFF
    say runtime
    launch read_pack,check_sys
.endif
.Lchecked:
    say checked
    jmp .Lok
.Lnew:
    call GetCurrentProcessId
    lea rdi,[rip+run+4]
    call .Lhex
    call GetTickCount64
    lea rdi,[rip+run+13]
    call .Lhex
    lea rsi,[rip+run]
    lea rdi,[rip+path]
    call .Lwide
    lea rcx,[rip+path]
    xor edx,edx
    call CreateDirectoryW
    test eax,eax
    jz .Lrun_error
    lea rcx,[rip+path]
    call SetCurrentDirectoryW
    test eax,eax
    jz .Lrun_error
    say folder
    say run
    say endl
.ifdef LEAN_SOURCES
    cmp ebx,INPUTS
    je .Ldep_save
.endif
    call .Lenvironment
    say pack
    launch do_pack,build_mod
.ifdef ELAN_COFF
    lea r12,[rip+options]
    call .Lverify_table
.else
    say runtime
    launch do_pack,build_sys
.endif
    say verify
.ifdef LEAN_COFF
    call .Lmap_all
.else
    lea r12,[rip+objects]
    call .Lverify_table
.endif
    lea r12,[rip+programs]
.Lnext:
    say linking
    mov rsi,[r12]
    mov ecx,-11
    call .Lsay
.ifdef LEAN_COFF
    call .Lcoff_link
.else
    lea rsi,[rip+do_link]
    mov rdx,[r12+40]
    call .Llaunch
.endif
    call .Lverify_file
    say match
.ifndef ELAN_COFF
    cmp ebx,JUST_LEAN
    je .Lreport
.endif
    add r12,48
    cmp qword ptr [r12],0
    jne .Lnext
.Lreport:
    lea rsi,[rip+report]
    lea rdi,[rip+path]
    call .Lwide
    lea rcx,[rip+path]
    mov edx,0x40000000
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1             # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lrun_error
    mov r13,rax
    mov rcx,rax
    lea rdx,[rip+report_all]
    mov r14d,report_all_size
.ifdef LEAN_SOURCES
    cmp ebx,INPUTS
    jne 2f
    lea rdx,[rip+report_inputs]
    mov r14d,report_inputs_size
    jmp 1f
2:
.endif
.ifndef ELAN_COFF
    cmp ebx,JUST_LEAN
    jne 1f
    lea rdx,[rip+report_lean]
    mov r14d,report_lean_size
.endif
1:  mov r8d,r14d
    lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    test eax,eax
    jz .Lrun_error
    cmp [rip+written],r14d
    jne .Lrun_error
    mov rcx,r13
    call CloseHandle
    test eax,eax
    jz .Lrun_error
.ifdef LEAN_SOURCES
    cmp ebx,INPUTS
    jne 1f
    say dep_done
    jmp 2f
1:
.endif
    say done
2:  say run
    say endl
.Lok:
    xor ecx,ecx
    call ExitProcess

.Lusage:
    lea rsi,[rip+usage]
    jmp .Lerror
.Lpath_error:
    lea rsi,[rip+bad_path]
    jmp .Lerror
.Lrun_error:
    lea rsi,[rip+bad_run]
    jmp .Lerror
.Lchild_error:
    lea rsi,[rip+bad_child]
    jmp .Lerror
.Lfile_error:
    lea rsi,[rip+bad_file]
    mov ecx,-12
    call .Lsay
    mov rsi,[r12]
    mov ecx,-12
    call .Lsay
    lea rsi,[rip+endl]
.Lerror:
    mov ecx,-12
    call .Lsay
    mov ecx,1
    call ExitProcess

# R12 points to pairs of an ASCII path and a 32-byte digest.
.Lverify_table:
    sub rsp,40
1:  cmp qword ptr [r12],0
    je 2f
    call .Lverify_file
    add r12,40
    jmp 1b
2:  add rsp,40
    ret

# No writable sharing. Each file has a bounded, read-only view for hashing.
# Errors terminate the process, which also closes any outstanding handles.
.Lverify_file:
    sub rsp,72
    mov rsi,[r12]
    lea rdi,[rip+path]
    call .Lwide
    lea rcx,[rip+path]
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3             # OPEN_EXISTING
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lfile_error
    mov r13,rax
    mov rcx,rax
    lea rdx,[rip+size]
    call GetFileSizeEx
    test eax,eax
    jz .Lfile_error
    cmp qword ptr [rip+size],0x7fffffff
    ja .Lfile_error
    xor r15d,r15d
    cmp qword ptr [rip+size],0
    je .Lhash
    mov rcx,r13
    xor edx,edx
    mov r8d,2                             # PAGE_READONLY
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    mov qword ptr [rsp+40],0
    call CreateFileMappingW
    test rax,rax
    jz .Lfile_error
    mov r14,rax
    mov rcx,rax
    mov edx,4                             # FILE_MAP_READ
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],0
    call MapViewOfFile
    test rax,rax
    jz .Lfile_error
    mov r15,rax
.Lhash:
    mov rdi,r15
    mov rsi,[rip+size]
    lea rdx,[rip+hash]
    call mathlib_sha256
    lea rsi,[rip+hash]
    lea rdi,[r12+8]
    mov ecx,4
    repe cmpsq
    jne .Lfile_error
.ifdef LEAN_COFF
    cmp byte ptr [rip+link_keep],0
    jne .Lretained
.endif
    test r15,r15
    jz 1f
    mov rcx,r15
    call UnmapViewOfFile
    mov rcx,r14
    call CloseHandle
1:  mov rcx,r13
    call CloseHandle
.ifdef LEAN_COFF
.Lretained:
.endif
    add rsp,72
    ret

# Minimal sorted environment block, independent of any installed toolchains.
# Only two substitutions: ? for Windows and # for this working directory.
.Lenvironment:
    sub rsp,40
    lea rcx,[rip+windir]
    mov edx,CAP
    call GetWindowsDirectoryW
    test eax,eax
    jz .Lpath_error
    cmp eax,CAP
    jae .Lpath_error
    mov ecx,CAP
    lea rdx,[rip+root]
    call GetCurrentDirectoryW
    test eax,eax
    jz .Lpath_error
    cmp eax,CAP
    jae .Lpath_error
    lea rdi,[rip+env]
    lea rsi,[rip+env_spec]
.Lenv:
    movzx eax,byte ptr [rsi]
    inc rsi
    lea rdx,[rip+windir]
    cmp al,'?'
    je .Lreplace
    lea rdx,[rip+root]
    cmp al,'#'
    je .Lreplace
    stosw
    test eax,eax
    jnz .Lenv
    cmp byte ptr [rsi],0
    jne .Lenv
    stosw
    add rsp,40
    ret
.Lreplace:
    call .Lappend
    jmp .Lenv

# RSI = fixed relative program name, RDX = fixed arguments.
# Only the command line uses a relative path. lpApplicationName is absolute.
.Llaunch:
    sub rsp,88
    mov r14,rdx
    mov r13,rsi
    lea rdi,[rip+path]
    call .Lwide
    lea rcx,[rip+path]
    mov edx,CAP
    lea r8,[rip+app]
    xor r9d,r9d
    call GetFullPathNameW
    test eax,eax
    jz .Lpath_error
    cmp eax,CAP
    jae .Lpath_error
    lea rdi,[rip+command]
    mov rsi,r13
    call .Lwide
    mov ax,32
    stosw
    mov rsi,r14
    call .Lwide
    mov dword ptr [rip+startup],104
    lea rcx,[rip+app]
    lea rdx,[rip+command]
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1
    mov qword ptr [rsp+40],0x400          # CREATE_UNICODE_ENVIRONMENT
    lea rax,[rip+env]
    mov [rsp+48],rax
    mov qword ptr [rsp+56],0
    lea rax,[rip+startup]
    mov [rsp+64],rax
    lea rax,[rip+proc]
    mov [rsp+72],rax
    call CreateProcessW
    test eax,eax
    jz .Lchild_error
    mov rcx,[rip+proc+8]
    call CloseHandle
    mov rcx,[rip+proc]
    mov edx,-1
    call WaitForSingleObject
    test eax,eax
    jnz .Lchild_error
    mov rcx,[rip+proc]
    lea rdx,[rip+status]
    call GetExitCodeProcess
    test eax,eax
    jz .Lchild_error
    mov rcx,[rip+proc]
    call CloseHandle
    cmp dword ptr [rip+status],0
    jne .Lchild_error
    add rsp,88
    ret

.Lhex:
    lea rdx,[rip+hex]
    mov ecx,8
1:  rol eax,4
    mov r8d,eax
    and r8d,15
    mov r9b,[rdx+r8]
    mov [rdi],r9b
    inc rdi
    dec ecx
    jnz 1b
    ret

# ASCII to UTF-16. Leave RDI at the NUL for appending.
.Lwide:
    movzx eax,byte ptr [rsi]
    inc rsi
    mov [rdi],ax
    test eax,eax
    jz 1f
    add rdi,2
    jmp .Lwide
1:  ret

.Lsay:
    sub rsp,56
    call GetStdHandle
    mov rcx,rax
    mov rdx,rsi
    xor r8d,r8d
1:  cmp byte ptr [rsi+r8],0
    je 2f
    inc r8d
    jmp 1b
2:  lea r9,[rip+written]
    mov qword ptr [rsp+32],0
    call WriteFile
    add rsp,56
    ret

# Wide option in RCX, fixed ASCII in RDX. Return ZF on equality.
.Lequal:
    movzx eax,byte ptr [rdx]
    cmp [rcx],ax
    jne 1f
    test eax,eax
    jz 1f
    add rcx,2
    inc rdx
    jmp .Lequal
1:  ret

# Append the wide string at RDX without its NUL to RDI.
.Lappend:
    mov ax,[rdx]
    test ax,ax
    jz 1f
    stosw
    add rdx,2
    jmp .Lappend
1:  ret

.ifdef LEAN_COFF
.include "coff-link.inc"
.ifdef LEAN_SOURCES
.include "load-inputs.inc"
.endif
.endif
