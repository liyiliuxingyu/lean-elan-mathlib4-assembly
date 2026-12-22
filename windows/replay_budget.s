# SPDX-License-Identifier: Apache-2.0
# Lean 4.39 extern freeMiB : BaseIO UInt32, Microsoft x64 ABI.
# Return min(ullAvailPhys, ullAvailPageFile) in MiB, or UINT32_MAX on error.
.intel_syntax noprefix
.text
.globl leanasm_free_mib
.def leanasm_free_mib
  .scl 2
  .type 32
.endef
.seh_proc leanasm_free_mib
leanasm_free_mib:
    sub rsp, 104                 # 32 bytes of shadow space + MEMORYSTATUSEX + alignment
    .seh_stackalloc 104
    .seh_endprologue
    lea rcx, [rsp + 32]
    mov dword ptr [rcx], 64
    call qword ptr [rip + __imp_GlobalMemoryStatusEx]
    test eax, eax
    jz .Lerror
    mov rax, qword ptr [rsp + 32 + 16]
    mov rdx, qword ptr [rsp + 32 + 32]
    cmp rax, rdx
    cmova rax, rdx
    shr rax, 20
    jmp .Ldone
.Lerror:
    mov eax, -1
.Ldone:
    add rsp, 104
    ret
.seh_endproc
