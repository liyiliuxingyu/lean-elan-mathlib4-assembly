# SPDX-License-Identifier: Apache-2.0
# Restricted windres profile for the project's dialog and manifest.
# Validate the complete directory structure before assigning any image RVAs.
# The payloads remain in the COFF input. No host resource APIs are called.
pe_rdata
.balign 8
.include "windows/dialog-tree.inc"

.text
.Lcheck_resources:
    xor edx,edx
    lea r14,[rip+sections]
    mov r15d,[rip+num_sections]
.Lresource_next:
    cmp dword ptr [r14+S_RANK],14
    jne .Lresource_advance
    test rdx,rdx
    jnz .Lsect_bad
    mov rdx,r14
.Lresource_advance:
    add r14,128
    dec r15d
    jnz .Lresource_next
    cmp dword ptr [rip+gui_profile],0
    jne .Lrequire_gui
    test rdx,rdx
    jnz .Lsect_bad
    ret
.Lrequire_gui:
    test rdx,rdx
    jz .Lsect_bad
    cmp dword ptr [rdx+S_SIZE],200
    jb .Lsect_bad
    mov r8,[rdx+S_DATA]
    lea rsi,[rip+resource_tree]
    mov rdi,r8
    mov ecx,16
    repe cmpsq
    jne .Lsect_bad
    # The directory is followed by two 16-byte data descriptors. There
    # may only be zero padding between and after their eight-aligned bodies.
    cmp dword ptr [r8+128],160
    jne .Lsect_bad
    cmp qword ptr [r8+136],0
    jne .Lsect_bad
    cmp qword ptr [r8+152],0
    jne .Lsect_bad
    cmp dword ptr [r8+160],0xffff0001   # extended dialog, version 1
    jne .Lsect_bad
    mov eax,[r8+132]
    cmp eax,32
    jb .Lsect_bad
    lea rax,[rax+160]
    lea rcx,[rax+7]
    and rcx,-8
    mov r9d,[r8+144]
    cmp rcx,r9
    jne .Lsect_bad
    mov r10d,[r8+148]
    test r10d,r10d
    jz .Lsect_bad
    add r10,r9
    lea r11,[r10+7]
    and r11,-8
    mov ecx,[rdx+S_SIZE]
    cmp r11,rcx
    jne .Lsect_bad
.Lresource_gap:
    cmp rax,r9
    jae .Lresource_tail
    cmp byte ptr [r8+rax],0
    jne .Lsect_bad
    inc rax
    jmp .Lresource_gap
.Lresource_tail:
    cmp r10,r11
    jae .Lresource_fixups
    cmp byte ptr [r8+r10],0
    jne .Lsect_bad
    inc r10
    jmp .Lresource_tail
.Lresource_fixups:
    # Each address is an ADDR32NB relocation to the section itself.
    cmp dword ptr [rdx+S_COUNT],2
    jne .Lrel_bad
    mov r10,[rdx+S_FIX]
    mov r11d,128
.Lresource_entry:
    cmp [r10],r11d
    jne .Lrel_bad
    cmp word ptr [r10+8],3
    jne .Lrel_bad
    mov eax,[r10+4]
    cmp eax,[rdx+S_NSYM]
    jae .Lrel_bad
    shl eax,SYM_SHIFT
    add rax,[rdx+S_SYMS]
    cmp dword ptr [rax+Y_CLASS],3
    jne .Lrel_bad
    cmp dword ptr [rax+Y_VALUE],0
    jne .Lrel_bad
    cmp [rax+Y_SEC],rdx
    jne .Lrel_bad
    add r10,10
    add r11d,16
    cmp r11d,160
    jb .Lresource_entry
    ret
