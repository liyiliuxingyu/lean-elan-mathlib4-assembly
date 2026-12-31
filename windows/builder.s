# SPDX-License-Identifier: Apache-2.0
# Modern Windows x64. Run the real Lean -> C -> Intel ASM -> COFF pipeline.
# No shell, response-file argument supplied by the user, or system toolchain.
# The output directory must be new. Never run the resulting program here.
.intel_syntax noprefix
.ifdef INSPECT_ONLY
.section .rdata,"dr"
input_s:  .short 80,114,111,103,114,97,109,46,115,0
input_o:  .short 80,114,111,103,114,97,109,46,111,0
direct_o: .short 68,105,114,101,99,116,46,111,98,106,0
.else
.include "build-args.inc"
.endif

.equ MODE_LINK,0
.equ MODE_COMPILE,1
.equ MODE_ASM,2
.equ MODE_DUMP,3
.equ MODE_CMP,4
.equ MODE_C,5
.equ MODE_RECOVER,6
.equ MODE_VIA,7
.equ MODE_VIA_ONLY,8
.equ MODE_ROUNDTRIP,9
.equ MODE_NATIVE,10
.equ MODE_NATIVE_ONLY,11
.equ MODE_ASM_ONLY,12
.equ MODE_C_ONLY,13
.equ MODE_C_VIA,14
.equ MODE_C_VIA_ONLY,15
.equ MODE_INSPECT,16
.equ CAP,1024
.equ CHUNK,65536
.bss
.balign 16
root:       .skip CAP*2
folder:     .skip CAP*2
source:     .skip CAP*2
windir:     .skip CAP*2
app:        .skip 4096
command:    .skip 65536
environment:.skip 65536
startup:    .skip 104
process:    .skip 24
h_output:   .skip 8
h_left:     .skip 8
h_right:    .skip 8
argc:       .skip 4
written:    .skip 4
child_rc:   .skip 4
got_left:   .skip 4
got_right:  .skip 4
.balign 16
left:       .skip CHUNK
right:      .skip CHUNK

.section .rdata,"dr"
.balign 8
input_names:
.ifdef INSPECT_ONLY
    .zero 8 * MODE_ROUNDTRIP
    .quad direct_o,0,input_s
    .zero 8 * (MODE_INSPECT - MODE_NATIVE_ONLY - 1)
    .quad direct_o
.else
    .quad input_lean,input_lean,input_s,input_o,0,input_c,direct_o
    .quad input_lean,input_lean,direct_o
    .quad input_s,input_s,input_s,input_c,input_c,input_c,direct_o
.endif
inherit: .long 24,0
         .quad 0
         .long 1,0
opt_compile: .asciz "--object-only"
opt_asm:     .asciz "--assemble"
opt_dump:    .asciz "--disassemble"
opt_compare: .asciz "--compare"
opt_recover: .asciz "--recover"
opt_c:       .asciz "--from-c"
opt_c_only:  .asciz "--from-c-only"
opt_c_via:   .asciz "--from-c-via-object"
opt_c_via_only: .asciz "--from-c-via-object-only"
opt_via:     .asciz "--via-object"
opt_via_only:.asciz "--via-object-only"
opt_round:   .asciz "--roundtrip"
opt_inspect: .asciz "--inspect"
opt_native:  .asciz "--assemble-native"
opt_native_only: .asciz "--assemble-native-only"
opt_asm_only: .asciz "--assemble-only"
opt_help:    .asciz "--help"
usage:
.ifdef FIELD_DRIVER
.ifdef INSPECT_ONLY
    .ascii "LeanFieldInspect / Windows x64\r\n"
    .ascii "  LeanFieldInspect [--inspect] file.o NEW_DIR   restore, reassemble, compare and list\r\n"
    .ascii "  LeanFieldInspect --roundtrip file.o NEW_DIR   same, without listing\r\n"
    .ascii "  LeanFieldInspect --assemble-native-only restored.s NEW_DIR   write Program.o\r\n"
    .ascii "  LeanFieldInspect --compare A.o B.o            compare all bytes, including timestamps\r\n"
    .asciz "Use trusted AMD64 COFF or ELF input. No code is executed from the object.\r\n"
.else
    .ascii "LeanFieldBuild / Windows x64\r\n"
    .ascii "  LeanFieldBuild source.lean NEW_DIR            via .field64 to Program.exe\r\n"
    .ascii "  LeanFieldBuild --clang source.lean NEW_DIR     emit Intel assembly first and link\r\n"
    .ascii "  LeanFieldBuild --object-only source.lean NEW_DIR    stop after COFF check\r\n"
    .ascii "  LeanFieldBuild --via-object source.lean NEW_DIR   C -> COFF -> ASM -> COFF -> EXE\r\n"
    .ascii "  LeanFieldBuild --via-object-only source.lean NEW_DIR stop before linking\r\n"
    .ascii "  LeanFieldBuild --roundtrip file.o NEW_DIR    COFF or ELF through .field64, no LLVM\r\n"
    .ascii "  LeanFieldBuild --inspect file.o NEW_DIR      round trip and annotated listing, no LLVM\r\n"
    .ascii "  LeanFieldBuild --from-c source.c NEW_DIR     start at generated C\r\n"
    .ascii "  LeanFieldBuild --from-c-only source.c NEW_DIR     stop before linking\r\n"
    .ascii "  LeanFieldBuild --from-c-via-object source.c NEW_DIR   COFF -> ASM -> COFF -> EXE\r\n"
    .ascii "  LeanFieldBuild --from-c-via-object-only source.c NEW_DIR   stop before linking\r\n"
    .ascii "  LeanFieldBuild --assemble source.s NEW_DIR   assemble with Clang, list and link\r\n"
    .ascii "  LeanFieldBuild --assemble-only source.s NEW_DIR    Clang assembly and listing\r\n"
    .ascii "  LeanFieldBuild --assemble-native restored.s NEW_DIR   lean-fieldview, list and link\r\n"
    .ascii "  LeanFieldBuild --assemble-native-only restored.s NEW_DIR    write COFF or ELF without LLVM\r\n"
    .ascii "  LeanFieldBuild --disassemble file.o NEW_DIR  inspect an AMD64 object\r\n"
    .ascii "  LeanFieldBuild --recover file.o NEW_DIR      alias of --roundtrip\r\n"
    .ascii "  LeanFieldBuild --compare A.o B.o             compare all bytes, including timestamps\r\n"
    .asciz "Only build trusted input. Each new build uses the module name Program.\r\n"
.endif
.else
.ifdef INSPECT_ONLY
    .ascii "LeanInspect / Windows x64\r\n"
    .ascii "  LeanInspect [--inspect] file.o NEW_DIR   restore, reassemble, compare and list\r\n"
    .ascii "  LeanInspect --roundtrip file.o NEW_DIR   same, without listing\r\n"
    .ascii "  LeanInspect --assemble-native-only restored.s NEW_DIR   write Program.o\r\n"
    .ascii "  LeanInspect --compare A.o B.o            ignore only COFF timestamps\r\n"
    .asciz "Use trusted Lean-Builder AMD64 COFF input. No code is executed from the object.\r\n"
.else
    .ascii "LeanAsmBuild / Windows x64\r\n"
    .ascii "  LeanAsmBuild source.lean NEW_DIR            emit code and link Program.exe\r\n"
    .ascii "  LeanAsmBuild --object-only source.lean NEW_DIR    stop after COFF check\r\n"
    .ascii "  LeanAsmBuild --via-object source.lean NEW_DIR   C -> COFF -> ASM -> COFF -> EXE\r\n"
    .ascii "  LeanAsmBuild --via-object-only source.lean NEW_DIR stop before linking\r\n"
    .ascii "  LeanAsmBuild --roundtrip file.o NEW_DIR    COFF -> ASM -> COFF, no LLVM\r\n"
    .ascii "  LeanAsmBuild --inspect file.o NEW_DIR      round trip and annotated listing, no LLVM\r\n"
    .ascii "  LeanAsmBuild --from-c source.c NEW_DIR     start at generated C\r\n"
    .ascii "  LeanAsmBuild --from-c-only source.c NEW_DIR     stop before linking\r\n"
    .ascii "  LeanAsmBuild --from-c-via-object source.c NEW_DIR   COFF -> ASM -> COFF -> EXE\r\n"
    .ascii "  LeanAsmBuild --from-c-via-object-only source.c NEW_DIR   stop before linking\r\n"
    .ascii "  LeanAsmBuild --assemble source.s NEW_DIR   assemble with Clang, list and link\r\n"
    .ascii "  LeanAsmBuild --assemble-only source.s NEW_DIR    Clang assembly and listing\r\n"
    .ascii "  LeanAsmBuild --assemble-native restored.s NEW_DIR   lean-assemble, list and link\r\n"
    .ascii "  LeanAsmBuild --assemble-native-only restored.s NEW_DIR    write COFF without LLVM\r\n"
    .ascii "  LeanAsmBuild --disassemble file.o NEW_DIR  inspect an AMD64 object\r\n"
    .ascii "  LeanAsmBuild --recover file.o NEW_DIR      restore Intel ASM and check COFF\r\n"
    .ascii "  LeanAsmBuild --compare A.o B.o             ignore only COFF timestamps\r\n"
    .asciz "Only build trusted input. Each new build uses the module name Program.\r\n"
.endif
.endif
bad_path: .asciz "Cannot use input, tool or destination path. Use a new, short local folder.\r\n"
bad_copy: .asciz "Cannot stage input. Check the input file and write permission.\r\n"
bad_launch: .asciz "Could not start or wait for the selected tool. Check both extracted folders.\r\n"
bad_child: .asciz "Build stopped. The preceding command failed.\r\n"
.ifdef FIELD_DRIVER
bad_pair: .asciz "Exact comparison failed (input, header, size or content).\r\n"
.else
bad_pair: .asciz "COFF comparison failed (input, header, size or content).\r\n"
.endif
bad_output: .asciz "Cannot create Program.disasm.txt.\r\n"
.ifdef FIELD_DRIVER
ok_pair: .asciz "MATCH  identical object bytes including timestamp if present\r\n"
.else
ok_pair: .asciz "MATCH  AMD64 COFF, ignoring only the four-byte timestamp\r\n"
.endif
ok_object: .asciz "OK     Program.o and Program.disasm.txt\r\n"
ok_exe: .asciz "OK     Program.exe (not run)\r\n"
step_lean: .asciz "LEAN   Program.lean -> Program.c\r\n"
step_c: .asciz "CLANG  Program.c -> Program.s (Intel)\r\n"
step_as: .asciz "ASM    Program.s -> Program.o\r\n"
ok_round: .asciz "OK     Program.s and Program.o (not run)\r\n"
step_obj: .asciz "CLANG  Program.c -> Direct.obj\r\n"
.ifdef FIELD_DRIVER
step_restore: .asciz "READ   Direct.obj -> Program.s (lean-fieldview dump)\r\n"
step_portable: .asciz "WRITE  Program.s -> Program.o (lean-fieldview build)\r\n"
.else
step_restore: .asciz "READ   Direct.obj -> Program.s (lean-object)\r\n"
step_portable: .asciz "WRITE  Program.s -> Program.o (lean-assemble)\r\n"
.endif
step_direct: .asciz "CHECK  Program.c -> Direct.obj\r\n"
step_dump: .asciz "DUMP   Program.o -> Program.disasm.txt\r\n"
.ifdef FIELD_DRIVER
step_list: .asciz "LIST   Program.o -> Program.disasm.txt (offset, bytes, instruction)\r\n"
.else
step_list: .asciz "LIST   Program.o -> Program.disasm.txt (lean-object)\r\n"
.endif
step_link: .asciz "LINK   Program.o + Lean assembly libraries -> Program.exe\r\n"
# The only substitutions are absolute paths obtained from Windows.
# @ = builder, # = fresh output, ? = Windows. No input is re-scanned.
env_spec:
    .asciz "HOME=#"
    .asciz "LEAN_NUM_THREADS=2"
.ifdef INSPECT_ONLY
    .asciz "PATH=?\\System32"
.else
    .asciz "PATH=@\\llvm\\bin;?\\System32"
.endif
    .asciz "SystemRoot=?"
    .asciz "TEMP=#"
    .asciz "TMP=#"
    .asciz "TMPDIR=#"
    .asciz "USERPROFILE=#"
    .asciz "WINDIR=?"
    .byte 0
.ifndef INSPECT_ONLY
lean_tool:  .asciz "@\\..\\Lean-4.39\\bin\\lean.exe"
cc_tool:    .asciz "@\\llvm\\bin\\clang.exe"
ld_tool:    .asciz "@\\llvm\\bin\\clang++.exe"
dump_tool:  .asciz "@\\llvm\\bin\\llvm-objdump.exe"
.endif
.ifdef FIELD_DRIVER
reader_tool:
writer_tool: .asciz "@\\lean-fieldview.exe"
read_flags:  .asciz "dump Direct.obj Program.s"
list_flags:  .asciz "list Program.o Program.disasm.txt"
write_flags: .asciz "build Program.s Program.o"
opt_clang:   .asciz "--clang"
.else
reader_tool: .asciz "@\\lean-object.exe"
writer_tool: .asciz "@\\lean-assemble.exe"
read_flags:  .asciz "Direct.obj Program.s"
list_flags:  .asciz "--listing Program.o Program.disasm.txt"
write_flags: .asciz "Program.s Program.o"
.endif
lean_flags: .asciz "-j2 --root=. -o Program.olean -i Program.ilean -c Program.c Program.lean"
dump_flags: .asciz "-dr --x86-asm-syntax=intel Program.o"

.text
.macro say msg
    lea rsi,[rip+\msg]
    mov ecx,-11
    call .Lsay
.endm
.macro tool prog,opts
    lea rsi,[rip+\prog]
    lea rbx,[rip+\opts]
    call .Llaunch
.endm
.macro option text,mode
    mov rcx,[r15+8]
    lea rdx,[rip+\text]
    call .Lequal
    jne 1f
    mov r12d,\mode
    jmp .Largs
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
    cmp dword ptr [rip+argc],2
    jne .Lbuild_args
    mov rcx,[r15+8]
    lea rdx,[rip+opt_help]
    call .Lequal
    jne .Lusage
    say usage
    jmp .Lok
.Lbuild_args:
.ifdef INSPECT_ONLY
    mov r12d,MODE_INSPECT
.else
.ifdef FIELD_DRIVER
    mov r12d,MODE_VIA
.else
    xor r12d,r12d
.endif
.endif
    cmp dword ptr [rip+argc],3
    je .Largs
    cmp dword ptr [rip+argc],4
    jne .Lusage
.ifdef INSPECT_ONLY
    option opt_compare,MODE_CMP
    option opt_round,MODE_ROUNDTRIP
    option opt_inspect,MODE_INSPECT
    option opt_native_only,MODE_NATIVE_ONLY
.else
    .ifdef FIELD_DRIVER
    option opt_clang,MODE_LINK
    .endif
    option opt_compile,MODE_COMPILE
    option opt_asm,MODE_ASM
    option opt_dump,MODE_DUMP
    option opt_compare,MODE_CMP
    option opt_c,MODE_C
    option opt_c_only,MODE_C_ONLY
    option opt_c_via,MODE_C_VIA
    option opt_c_via_only,MODE_C_VIA_ONLY
    .ifdef FIELD_DRIVER
    option opt_recover,MODE_ROUNDTRIP
    .else
    option opt_recover,MODE_RECOVER
    .endif
    option opt_via,MODE_VIA
    option opt_via_only,MODE_VIA_ONLY
    option opt_round,MODE_ROUNDTRIP
    option opt_inspect,MODE_INSPECT
    option opt_native,MODE_NATIVE
    option opt_native_only,MODE_NATIVE_ONLY
    option opt_asm_only,MODE_ASM_ONLY
.endif
    jmp .Lusage
.Largs:
    mov eax,[rip+argc]
    mov r13,[r15+rax*8-16]
    mov r14,[r15+rax*8-8]
    cmp r12d,MODE_CMP
    je .Lcompare_only
    xor ecx,ecx
    lea rdx,[rip+root]
    mov r8d,CAP
    call GetModuleFileNameW
    test eax,eax
    jz .Lpath
    cmp eax,CAP
    jae .Lpath
    lea rdi,[rip+root]
.Lstrip_name:
    test eax,eax
    jz .Lpath
    dec eax
    cmp word ptr [rdi+rax*2],92
    jne .Lstrip_name
    mov word ptr [rdi+rax*2],0
    lea rcx,[rip+windir]
    mov edx,CAP
    call GetWindowsDirectoryW
    test eax,eax
    jz .Lpath
    cmp eax,CAP
    jae .Lpath
    mov rcx,r13
    mov edx,CAP
    lea r8,[rip+source]
    xor r9d,r9d
    call GetFullPathNameW
    test eax,eax
    jz .Lpath
    cmp eax,CAP
    jae .Lpath
    lea rcx,[rip+source]
    call GetFileAttributesW
    cmp eax,-1
    je .Lpath
    test eax,0x10
    jnz .Lpath
    mov rcx,r14
    xor edx,edx
    call CreateDirectoryW
    test eax,eax
    jz .Lpath
    mov rcx,r14
    call SetCurrentDirectoryW
    test eax,eax
    jz .Lpath
    mov ecx,CAP
    lea rdx,[rip+folder]
    call GetCurrentDirectoryW
    test eax,eax
    jz .Lpath
    cmp eax,CAP
    jae .Lpath

    lea rsi,[rip+env_spec]
    lea rdi,[rip+environment]
.Lenv:
    call .Lexpand
    cmp byte ptr [rsi],0
    jne .Lenv
    mov word ptr [rdi],0
    lea rdx,[rip+input_names]
    mov rdx,[rdx+r12*8]
    lea rcx,[rip+source]
    mov r8d,1
    call CopyFileW
    test eax,eax
    jz .Lcopy_error
.ifdef INSPECT_ONLY
    cmp r12d,MODE_NATIVE_ONLY
    je .Lnative_input
.else
    cmp r12d,MODE_DUMP
    je .Ldump
    .ifndef FIELD_DRIVER
    cmp r12d,MODE_RECOVER
    je .Lrecover
    .endif
    cmp r12d,MODE_ROUNDTRIP
    je .Lportable_round
    cmp r12d,MODE_INSPECT
    je .Lportable_round
    cmp r12d,MODE_NATIVE
    je .Lnative_input
    cmp r12d,MODE_NATIVE_ONLY
    je .Lnative_input
    cmp r12d,MODE_ASM_ONLY
    je .Lassemble
    cmp r12d,MODE_ASM
    je .Lassemble
    cmp r12d,MODE_C
    je .Lcompile
    cmp r12d,MODE_C_ONLY
    je .Lcompile
    cmp r12d,MODE_C_VIA
    je .Lvia_object
    cmp r12d,MODE_C_VIA_ONLY
    je .Lvia_object
    say step_lean
    tool lean_tool,lean_flags
    cmp r12d,MODE_VIA
    je .Lvia_object
    cmp r12d,MODE_VIA_ONLY
    jne .Lcompile
.Lvia_object:
    say step_obj
    tool cc_tool,direct_flags
.endif
.Lportable_round:
    # No fallback to Clang's assembler. Only the new object may be linked.
    say step_restore
    tool reader_tool,read_flags
.Lnative_input:
    say step_portable
    tool writer_tool,write_flags
    # A standalone assembly input has no independent file to compare.
    cmp r12d,MODE_NATIVE_ONLY
    .ifdef FIELD_DRIVER
    je .Lnative_listing
    .else
    je .Lround_done
    .endif
.ifndef INSPECT_ONLY
    cmp r12d,MODE_NATIVE
    .ifdef FIELD_DRIVER
    je .Lnative_listing
    .else
    je .Ldump
    .endif
    jmp .Lverify_object
.Lcompile:
    say step_c
    tool cc_tool,c_flags
.Lassemble:
    say step_as
    tool cc_tool,asm_flags
    cmp r12d,MODE_ASM_ONLY
    je .Ldump
    cmp r12d,MODE_ASM
    je .Ldump
    cmp r12d,MODE_RECOVER
    je .Lverify_object
    say step_direct
    tool cc_tool,direct_flags
.endif
.Lverify_object:
    lea r13,[rip+input_o]
    lea r14,[rip+direct_o]
    call .Lcheck_pair
    say ok_pair
    cmp r12d,MODE_INSPECT
    je .Lnative_listing
.ifndef INSPECT_ONLY
    cmp r12d,MODE_VIA
    je .Lnative_listing
    cmp r12d,MODE_VIA_ONLY
    je .Lnative_listing
    cmp r12d,MODE_C_VIA
    je .Lnative_listing
    cmp r12d,MODE_C_VIA_ONLY
    je .Lnative_listing
    cmp r12d,MODE_ROUNDTRIP
    jne .Ldump
.endif
.Lround_done:
    say ok_round
    jmp .Lok
.Lnative_listing:
    # Restrict the native decoder to objects it has already recovered and
    # reassembled. An arbitrary standalone --disassemble keeps its old path.
    say step_list
    tool reader_tool,list_flags
.ifndef INSPECT_ONLY
    .ifdef FIELD_DRIVER
    cmp r12d,MODE_NATIVE
    je .Llink
    .endif
    cmp r12d,MODE_VIA
    je .Llink
    cmp r12d,MODE_C_VIA
    je .Llink
    jmp .Lobject
.Ldump:
    .ifdef FIELD_DRIVER
    say step_list
    tool reader_tool,list_flags
    .else
    say step_dump
    lea rcx,[rip+listing]
    mov edx,0x40000000
    mov r8d,1
    lea r9,[rip+inherit]
    mov qword ptr [rsp+32],1             # CREATE_NEW
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Loutput_error
    mov [rip+h_output],rax
    tool dump_tool,dump_flags
    mov rcx,[rip+h_output]
    call CloseHandle
    mov qword ptr [rip+h_output],0
    .endif
    cmp r12d,MODE_ASM_ONLY
    je .Lobject
    cmp r12d,MODE_COMPILE
    je .Lobject
    cmp r12d,MODE_VIA_ONLY
    je .Lobject
    cmp r12d,MODE_C_ONLY
    je .Lobject
    cmp r12d,MODE_C_VIA_ONLY
    je .Lobject
    cmp r12d,MODE_DUMP
    je .Lobject
    cmp r12d,MODE_RECOVER
    je .Lobject
.Llink:
    say step_link
    tool ld_tool,link_flags
    say ok_exe
    jmp .Lok
.endif
.Lobject:
    say ok_object
    jmp .Lok
.Lcompare_only:
    call .Lcheck_pair
    say ok_pair
.Lok:
    xor ecx,ecx
    call ExitProcess
.Lusage:
    lea rsi,[rip+usage]
    mov ecx,-12
    call .Lsay
    mov ecx,2
    call ExitProcess
.Lpath:
    lea rsi,[rip+bad_path]
    jmp .Lerror
.Lcopy_error:
    lea rsi,[rip+bad_copy]
    jmp .Lerror
.Loutput_error:
    lea rsi,[rip+bad_output]
    jmp .Lerror
.Lchild_error:
    lea rsi,[rip+bad_child]
    jmp .Lerror
.Lprocess_error:
    lea rsi,[rip+bad_launch]
    jmp .Lerror
.Lmismatch:
    lea rsi,[rip+bad_pair]
.Lerror:
    and rsp,-16
    sub rsp,32
    mov ecx,-12
    call .Lsay
    mov ecx,1
    call ExitProcess

# This private ABI preserves R12 (mode), R13 and R14 (operands).
# Calls to the OS follow Win64 alignment, shadow space and argument rules.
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

# All templates are fixed, ASCII and bounded by the builder. Each path
# substitution is < CAP UTF-16 words. Output includes one trailing NUL.
.Lexpand:
    sub rsp,40
.Lexpand_next:
    movzx eax,byte ptr [rsi]
    inc rsi
    lea rdx,[rip+root]
    cmp al,'@'
    je .Lexpand_path
    lea rdx,[rip+folder]
    cmp al,'#'
    je .Lexpand_path
    lea rdx,[rip+windir]
    cmp al,'?'
    je .Lexpand_path
    stosw
    test ax,ax
    jnz .Lexpand_next
    add rsp,40
    ret
.Lexpand_path:
    call .Lappend
    jmp .Lexpand_next

# Pass the absolute executable name separately to CreateProcessW. Only
# generated paths enter the command. User file names go through CopyFileW.
.Llaunch:
    sub rsp,88
    lea rdi,[rip+app]
    call .Lexpand
    lea rdi,[rip+command]
    mov ax,34
    stosw
    lea rdx,[rip+app]
    call .Lappend
    mov ax,34
    stosw
    mov ax,32
    stosw
    mov rsi,rbx
    call .Lexpand
    mov dword ptr [rip+startup],104
    mov dword ptr [rip+startup+60],0
    cmp qword ptr [rip+h_output],0
    je .Lstart
    mov dword ptr [rip+startup+60],0x100
    mov ecx,-10
    call GetStdHandle
    mov [rip+startup+80],rax
    mov rax,[rip+h_output]
    mov [rip+startup+88],rax
    mov ecx,-12
    call GetStdHandle
    mov [rip+startup+96],rax
.Lstart:
    lea rcx,[rip+app]
    lea rdx,[rip+command]
    xor r8d,r8d
    xor r9d,r9d
    mov qword ptr [rsp+32],1
    mov qword ptr [rsp+40],0x400         # CREATE_UNICODE_ENVIRONMENT
    lea rax,[rip+environment]
    mov [rsp+48],rax
    mov qword ptr [rsp+56],0
    lea rax,[rip+startup]
    mov [rsp+64],rax
    lea rax,[rip+process]
    mov [rsp+72],rax
    call CreateProcessW
    test eax,eax
    jz .Lprocess_error
    mov rcx,[rip+process+8]
    call CloseHandle
    mov rcx,[rip+process]
    mov edx,-1
    call WaitForSingleObject
    test eax,eax
    jnz .Lprocess_error
    mov rcx,[rip+process]
    lea rdx,[rip+child_rc]
    call GetExitCodeProcess
    test eax,eax
    jz .Lprocess_error
    mov rcx,[rip+process]
    call CloseHandle
    cmp dword ptr [rip+child_rc],0
    jne .Lchild_error
    add rsp,88
    ret

.Lopen_read:
    sub rsp,56
    mov edx,0x80000000
    mov r8d,1
    xor r9d,r9d
    mov qword ptr [rsp+32],3
    mov qword ptr [rsp+40],128
    mov qword ptr [rsp+48],0
    call CreateFileW
    cmp rax,-1
    je .Lmismatch
    mov rbx,rax
    mov rcx,rax
    call GetFileType
    cmp eax,1
    jne .Lmismatch
    mov rax,rbx
    add rsp,56
    ret

# Read-only, bounded comparison. The original COFF mode normalizes the
# timestamp. FIELD_DRIVER accepts either object format and compares every byte.
.Lcheck_pair:
    sub rsp,56
    mov rcx,r13
    call .Lopen_read
    mov [rip+h_left],rax
    mov rcx,r14
    call .Lopen_read
    mov [rip+h_right],rax
    xor ebx,ebx
.Lread_pair:
    mov rcx,[rip+h_left]
    lea rdx,[rip+left]
    mov r8d,CHUNK
    lea r9,[rip+got_left]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lmismatch
    mov rcx,[rip+h_right]
    lea rdx,[rip+right]
    mov r8d,CHUNK
    lea r9,[rip+got_right]
    mov qword ptr [rsp+32],0
    call ReadFile
    test eax,eax
    jz .Lmismatch
    mov ecx,[rip+got_left]
    cmp ecx,[rip+got_right]
    jne .Lmismatch
    lea rsi,[rip+left]
    lea rdi,[rip+right]
    test ebx,ebx
    jnz .Lcompare_block
    cmp ecx,20
    jbe .Lmismatch
.ifdef FIELD_DRIVER
    cmp word ptr [rsi],0x8664
    jne .Lcompare_elf
    cmp word ptr [rsi+16],0
    jne .Lmismatch
    jmp .Lcompare_exact
.Lcompare_elf:
    cmp ecx,64
    jb .Lmismatch
    cmp dword ptr [rsi],0x464c457f
    jne .Lmismatch
    cmp word ptr [rsi+4],0x0102
    jne .Lmismatch
    cmp dword ptr [rsi+16],0x003e0001  # ET_REL, EM_X86_64
    jne .Lmismatch
.Lcompare_exact:
.else
    cmp word ptr [rsi],0x8664
    jne .Lmismatch
    cmp word ptr [rsi+16],0
    jne .Lmismatch
    mov dword ptr [rsi+4],0
    mov dword ptr [rdi+4],0
.endif
    mov ebx,1
.Lcompare_block:
    test ecx,ecx
    jz .Lclose_pair
    repe cmpsb
    jne .Lmismatch
    jmp .Lread_pair
.Lclose_pair:
    mov rcx,[rip+h_left]
    call CloseHandle
    mov rcx,[rip+h_right]
    call CloseHandle
    add rsp,56
    ret

.ifndef INSPECT_ONLY
.ifndef FIELD_DRIVER
.include "recover.inc"
.endif
.endif
