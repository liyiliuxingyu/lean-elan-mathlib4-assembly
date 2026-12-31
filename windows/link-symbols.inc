# SPDX-License-Identifier: Apache-2.0
# Each definition and each used import is represented by a pointer to a
# record with a name and a final RVA. No code or data is read from DLLs.
# The API names and hint numbers describe the Windows x64 import libraries
# used by the reference build. Only referenced names get slots or thunks.
.set I_DLL,   SYM_ROOM
.set I_HINT,  SYM_ROOM+4
.set I_USED,  SYM_ROOM+8
.set I_STUB,  SYM_ROOM+12
.set I_RVA,   Y_RVA

.bss
.balign 16
globals:       .skip MAX_GLOBALS*8
nglobals:      .skip 4
ndll:          .skip 4
napi:          .skip 4
dll_count:     .skip 16
entry_symbol:  .skip 8

.data
.balign 16
.macro api lib, hint, key
1:  .asciz "\key"
    .zero SYM_ROOM-(.-1b)
    .long \lib,\hint
    .zero 56
.endm
import_table:
    # bcrypt.dll
    api 1,29,BCryptGenRandom
    # KERNEL32.dll
    api 2,151,CloseHandle
    .ifdef FIELD_LINK
    api 2,193,CopyFileW
    .endif
    api 2,208,CreateDirectoryW
    api 2,223,CreateFileMappingW
    api 2,226,CreateFileW
    api 2,230,CreateHardLinkW
    api 2,242,CreateMutexW
    api 2,247,CreatePipe
    api 2,253,CreateProcessW
    api 2,264,CreateSymbolicLinkW
    api 2,305,DeleteFileW
    api 2,330,DuplicateHandle
    api 2,385,ExitProcess
    api 2,408,FindClose
    api 2,419,FindFirstFileW
    api 2,431,FindNextFileW
    api 2,451,FlushFileBuffers
    api 2,462,FreeEnvironmentStringsW
    api 2,508,GetCommandLineW
    api 2,545,GetConsoleMode
    api 2,566,GetCurrentDirectoryW
    api 2,573,GetCurrentProcess
    api 2,574,GetCurrentProcessId
    api 2,608,GetEnvironmentStringsW
    api 2,613,GetExitCodeProcess
    api 2,624,GetFileAttributesW
    api 2,626,GetFileInformationByHandle
    api 2,632,GetFileSizeEx
    api 2,634,GetFileType
    api 2,636,GetFinalPathNameByHandleW
    api 2,645,GetFullPathNameW
    api 2,653,GetLastError
    api 2,674,GetModuleFileNameW
    api 2,773,GetStdHandle
    api 2,831,GetTickCount64
    api 2,863,GetWindowsDirectoryW
    api 2,1035,LocalFree
    api 2,1052,MapViewOfFile
    api 2,1062,MoveFileExW
    api 2,1069,MultiByteToWideChar
    api 2,1203,ReadConsoleW
    api 2,1206,ReadFile
    api 2,1228,ReleaseMutex
    api 2,1241,RemoveDirectoryW
    api 2,1250,ReplaceFileW
    api 2,1335,SetCurrentDirectoryW
    api 2,1346,SetEnvironmentVariableW
    api 2,1347,SetErrorMode
    api 2,1362,SetFilePointerEx
    api 2,1372,SetHandleInformation
    api 2,1472,TerminateProcess
    api 2,1510,UnmapViewOfFile
    api 2,1534,VirtualAlloc
    api 2,1537,VirtualFree
    api 2,1540,VirtualProtect
    api 2,1551,WaitForSingleObject
    api 2,1595,WideCharToMultiByte
    api 2,1614,WriteConsoleW
    api 2,1615,WriteFile
    # SHELL32.dll
    api 3,10,CommandLineToArgvW
import_end:
.set API_COUNT,(import_end-import_table)/SYM_BYTES

.text
# Look up the name at rdi among rcx definitions or imported names. In the
# definition array rsi indexes pointers. The import records are contiguous.
.Lfind_global:
    mov ecx,[rip+nglobals]
    lea rsi,[rip+globals]
    test ecx,ecx
    jz .Lnot_found
.Lfind_next:
    mov rax,[rsi]
    xor edx,edx
1:  mov r8b,[rax+rdx]
    cmp r8b,[rdi+rdx]
    jne 2f
    test r8b,r8b
    jz .Lfound
    inc edx
    jmp 1b
2:  add rsi,8
    dec ecx
    jnz .Lfind_next
.Lnot_found:
    xor eax,eax
.Lfound:
    ret

.Lsymbols:
    lea r14,[rip+symbols]
    mov r15d,[rip+num_symbols]
.Ldefine:
    cmp dword ptr [r14+Y_CLASS],2
    jne 1f
    cmp qword ptr [r14+Y_SEC],0
    je 1f
    mov rdi,r14
    call .Lfind_global
    test rax,rax
    jnz .Lduplicate
    mov eax,[rip+nglobals]
    cmp eax,MAX_GLOBALS
    jae .Llimit
    lea rdx,[rip+globals]
    mov [rdx+rax*8],r14
    inc dword ptr [rip+nglobals]
1:  add r14,SYM_BYTES
    dec r15d
    jnz .Ldefine
    lea rdi,[rip+entry_name]
    call .Lfind_global
    test rax,rax
    jz .Lentry_bad
    mov rdx,[rax+Y_SEC]
    cmp dword ptr [rdx+S_RANK],0
    jne .Lentry_bad
    mov ecx,[rax+Y_VALUE]
    cmp ecx,[rdx+S_SIZE]
    jae .Lentry_bad
    mov [rip+entry_symbol],rax

    lea r14,[rip+symbols]
    mov r15d,[rip+num_symbols]
.Lresolve:
    cmp dword ptr [r14+Y_CLASS],2
    jne .Lresolved
    cmp qword ptr [r14+Y_TARGET],0
    jne .Lresolved
    mov rdi,r14
    call .Lfind_global
    test rax,rax
    jnz .Lfound_target
    # An undefined name in a group may be provided by the host.
    # Retry the original name if the prefixed lookup failed.
    mov eax,[r14+Y_PREFIX]
    test eax,eax
    jz 1f
    lea rdi,[r14+rax]
    call .Lfind_global
    test rax,rax
    jnz .Lfound_target
1:  lea rax,[rip+import_table]
    mov ecx,API_COUNT
.Lfind_api:
    xor edx,edx
1:  mov r8b,[rax+rdx]
    cmp r8b,[rdi+rdx]
    jne 2f
    test r8b,r8b
    jz .Luse_api
    inc edx
    jmp 1b
2:  add rax,SYM_BYTES
    dec ecx
    jnz .Lfind_api
    jmp .Lundefined
.Luse_api:
    cmp dword ptr [rax+I_USED],0
    jne .Lfound_target
    mov dword ptr [rax+I_USED],1
    mov ecx,[rax+I_DLL]
    lea rdx,[rip+dll_count]
    inc dword ptr [rdx+rcx*4]
    cmp dword ptr [rdx+rcx*4],1
    jne 1f
    inc dword ptr [rip+ndll]
1:  inc dword ptr [rip+napi]
.Lfound_target:
    mov [r14+Y_TARGET],rax
.Lresolved:
    add r14,SYM_BYTES
    dec r15d
    jnz .Lresolve
    ret
