# SPDX-License-Identifier: Apache-2.0
# Read the ordered regions of one Lean module. Each reference carries a
# saved address. Decode it only in the payload of an already mapped part.
# Never relocate into the file, use a saved address as a host pointer or
# bridge the alignment gaps between parts.
.include "v5_versions.inc"

.equ VP_MAP, 0
.equ VP_SIZE, 8
.equ VP_BASE, 16
.equ VP_ROOT, 24
.equ VP_WIDTH, 32
.equ VP_HEADER, 104
.equ VP_PATH_MAX, 32768
.bss
.balign 16
.Lvp_regions: .skip VP_WIDTH*3
.Lvp_count: .quad 0
.Lvp_end: .quad 0
.Lvp_names: .quad 0
.Lvp_import_data: .quad 0
.Lvp_constants: .quad 0
.Lvp_stat: .skip 160
.Lvp_path: .skip VP_PATH_MAX+16
.section .rodata
.Lvp_suffix1: .asciz ".server"
.Lvp_suffix2: .asciz ".private"

.text
# Input RAX = serialized pointer, R10 = minimum bytes required.
# Return RAX = mapped address, RCX = available payload, R11 = region.
# Preserve the other GPRs. All malformed input has one non-returning exit.
.Lvp_pointer:
    test al,7
    jnz .Lvp_bad
    mov r11,[rip+.Lvp_end]
.Lvp_preceding:
    sub r11,VP_WIDTH
    mov rcx,rax
    sub rcx,[r11+VP_BASE]
    jnc .Lvp_resolve
    lea rcx,[rip+.Lvp_regions]
    cmp r11,rcx
    jbe .Lvp_bad
    jmp .Lvp_preceding
.Lvp_resolve:
    cmp rcx,VP_HEADER
    jb .Lvp_bad
    mov rax,rcx
    mov rcx,[r11+VP_SIZE]
    sub rcx,rax
    jc .Lvp_bad
    cmp rcx,r10
    jb .Lvp_bad
    add rax,[r11+VP_MAP]
    ret

# Validate and locate an Array. The complete element vector must be
# contained in one payload. Return RAX = data, RDX = count.
.Lvp_get_array:
    mov r10d,24
    call .Lvp_pointer
    cmp byte ptr [rax+7],246
    jne .Lvp_bad
    mov rdx,[rax+8]
    cmp rdx,[rax+16]
    ja .Lvp_bad
    sub rcx,24
    shr rcx,3
    cmp rdx,rcx
    ja .Lvp_bad
    add rax,24
    ret

# RDI = path of public .olean. CLI-only routine, uses all registers.
.Lvp_load:
    mov rsi,rdi
    lea rdi,[rip+.Lvp_path]
    mov ecx,VP_PATH_MAX
.Lvp_copy:
    lodsb
    stosb
    test al,al
    jz .Lvp_copied
    dec ecx
    jnz .Lvp_copy
    jmp .Lvp_bad
.Lvp_copied:
    cmp ecx,VP_PATH_MAX
    je .Lvp_bad
    lea r13,[rdi-1]                       # insert .server or .private here
    lea r12,[rip+.Lvp_regions]
    mov [rip+.Lvp_end],r12
    mov qword ptr [rip+.Lvp_count],0
.Lvp_open:
.ifdef V5_LIBRARY_STREAM
    cmp byte ptr [rip+.Lpack_mode],1
    je .Lpack_read_region
.endif
    mov eax,257                           # openat
    mov rdi,-100
    lea rsi,[rip+.Lvp_path]
    mov edx,0x80800                       # O_RDONLY|O_CLOEXEC|O_NONBLOCK
    xor r10d,r10d
    syscall
    cmp rax,-4
    je .Lvp_open
    test rax,rax
    js .Lvp_file_error
    mov r14,rax
.Lvp_fstat:
    mov eax,5
    mov rdi,r14
    lea rsi,[rip+.Lvp_stat]
    syscall
    cmp rax,-4
    je .Lvp_fstat
    test rax,rax
    js .Lvp_file_error
    mov eax,[rip+.Lvp_stat+24]
    and eax,0xf000
    cmp eax,0x8000                        # regular file
    jne .Lvp_file_error
    mov rsi,[rip+.Lvp_stat+48]
    cmp rsi,112                           # later parts can share even the root
    jl .Lvp_bad
    test sil,7
    jnz .Lvp_bad
    mov [r12+VP_SIZE],rsi
    mov eax,9
    xor edi,edi
    mov edx,1
    mov r10d,2
    mov r8,r14
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae .Lvp_file_error
    mov [r12+VP_MAP],rax
    mov rbx,rax
    mov eax,3
    mov rdi,r14
    syscall
    test rax,rax
    js .Lvp_file_error

.Lvp_validate_region:
    cmp dword ptr [rbx],0x61656c6f
    jne .Lvp_bad
    cmp word ptr [rbx+4],0x056e
    jne .Lvp_bad
    cmp byte ptr [rbx+6],0
    jne .Lvp_bad
    lea rdi,[rbx+7]
    lea rsi,[rip+.Lv5_nightly]
    lea rax,[rip+.Lv5_pre]
    cmp byte ptr [rbx+14],'p'
    cmove rsi,rax
    mov ecx,73
    repe cmpsb
    jne .Lvp_bad
    mov rax,[r12+VP_SIZE]
    sub rax,VP_HEADER
    cmp [rbx+88],rax
    jne .Lvp_bad
    mov rax,[rbx+80]
    test rax,rax
    jz .Lvp_bad
    test ax,ax
    jnz .Lvp_bad
    mov [r12+VP_BASE],rax
    add rax,[r12+VP_SIZE]
    jc .Lvp_bad
    cmp qword ptr [rip+.Lvp_count],0
    je .Lvp_decode
    # All three files are emitted by one saveModuleDataParts invocation.
    mov rsi,[rip+.Lvp_regions+VP_MAP]
    add rsi,7
    lea rdi,[rbx+7]
    mov ecx,73
    repe cmpsb
    jne .Lvp_bad
    mov rax,[r12-VP_WIDTH+VP_BASE]
    add rax,[r12-VP_WIDTH+VP_SIZE]
    add rax,65535
    jc .Lvp_bad
    and rax,-65536
    cmp rax,[r12+VP_BASE]
    jne .Lvp_bad
.Lvp_decode:
    inc qword ptr [rip+.Lvp_count]
    lea rax,[r12+VP_WIDTH]
    mov [rip+.Lvp_end],rax
    mov rax,[rbx+96]
    mov r10d,65
    call .Lvp_pointer
    cmp dword ptr [rax+4],0x00070041     # ModuleData layout in both pins
    jne .Lvp_bad
    cmp byte ptr [rax+64],1
    ja .Lvp_bad
    mov r15,rax
    mov [r12+VP_ROOT],rax
    cmp qword ptr [rip+.Lvp_count],1
    je .Lvp_vectors
    cmp byte ptr [r15+64],1
    jne .Lvp_bad
    mov rbx,[rip+.Lvp_regions+VP_ROOT]
    mov rax,[rbx+8]
    cmp rax,[r15+8]                       # same imported modules
    jne .Lvp_bad
.Lvp_vectors:
    mov rax,[r15+8]
    call .Lvp_get_array
    mov [rip+.Lvp_imports],rdx
    mov [rip+.Lvp_import_data],rax
    mov rax,[r15+16]
    call .Lvp_get_array
    mov [rip+.Lvp_names],rax
    mov [rip+.Lvp_total],rdx
    mov rax,[r15+24]
    call .Lvp_get_array
    cmp rdx,[rip+.Lvp_total]
    jne .Lvp_bad
    mov [rip+.Lvp_constants],rax
    mov rax,[r15+32]
    call .Lvp_get_array
    mov rax,[r15+40]
    call .Lvp_get_array
    cmp byte ptr [rip+.Lvp_public],0
    jne .Lvp_ready
    cmp byte ptr [r15+64],0
    je .Lvp_ready
    cmp qword ptr [rip+.Lvp_count],3
    je .Lvp_ready
    mov rdi,r13
    lea rsi,[rip+.Lvp_suffix1]
    lea rax,[rip+.Lvp_suffix2]
    cmp qword ptr [rip+.Lvp_count],2
    cmove rsi,rax
.Lvp_suffix:
    lodsb
    stosb
    test al,al
    jnz .Lvp_suffix
    add r12,VP_WIDTH
    jmp .Lvp_open
.Lvp_ready:
    mov byte ptr [r13],0
    ret

.Lvp_unmap:
    lea rbx,[rip+.Lvp_regions]
.Lvp_more_maps:
    mov rdi,[rbx+VP_MAP]
    mov rsi,[rbx+VP_SIZE]
    mov eax,11
    syscall
    test rax,rax
    js .Lvp_file_error
    add rbx,VP_WIDTH
    cmp rbx,[rip+.Lvp_end]
    jb .Lvp_more_maps
    ret
