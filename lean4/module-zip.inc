# SPDX-License-Identifier: Apache-2.0
# Reader for the two reviewed LeanAsm module archives and the bundled test.
# Private SysV ABI. The platform supplies ma_read_at, ma_alloc and ma_fail.
# Read only the entries needed for the requested operation. Never execute input.
.intel_syntax noprefix
.equ MA_PACKED, 16777216
.equ MA_MAX,    67108864
.equ MA_DIR,     8388608
.equ MA_PATH,        128

.section .rodata
ma_windows: .asciz "LeanAsm-Modules-Windows-x64/"
ma_linux:   .asciz "LeanAsm-Modules-Linux-x64/"
ma_example: .asciz "LeanAsm-Example-x64/"
ma_index:   .asciz "INDEX.tsv"
ma_w_hash:  .ascii "639b73427e316a57ee6f4dd80b9af489251fabb57e453248fbc0dd1b7bbf87ac"
ma_l_hash:  .ascii "5153454f63a6c8d5e61c5654e825e302f4aa5df722c2fca3226b845be13506d0"
ma_e_hash:  .ascii "72b5b72fd6b313adca0ac8ea6dad370d6df17baf422245690a684ea512faf6eb"
ma_hex:     .ascii "0123456789abcdef"

.bss
.balign 16
ma_size:    .skip 8
ma_cd_off:  .skip 8
ma_cd_end:  .skip 8
ma_root:    .skip 8
ma_count:   .skip 4
ma_rows:    .skip 4
ma_context: .skip 32
ma_digest:  .skip 32
ma_name:    .skip MA_PATH
ma_end:     .skip 98
.balign 16
ma_area:    .skip 8
ma_slots:   .skip 65536 * 4
ma_link:    .skip 36384 * 8
ma_crc_table: .skip 256 * 4
ma_dir:     .skip MA_DIR
ma_in:      .skip MA_PACKED + MA_PATH + 46

.text
# The caller supplies the exact reviewed output capacity. Never grow the buffer.
.globl elan_inflate_reserve
elan_inflate_reserve:
    mov rax,-12
    ret

# Load the directory. The Windows ZIP is larger than 2 GiB: all classic
# four-byte offsets are unsigned. Accept a matching 56+20 byte ZIP64 tail.
# Returns a checked index or manifest in RAX and its size in ECX.
.Lma_open:
    push rbx
    mov rdi,[rip+ma_size]
    cmp rdi,98
    jb ma_fail
    mov eax,0xffffffff
    cmp rdi,rax
    ja ma_fail
    sub rdi,98
    mov esi,98
    lea rdx,[rip+ma_end]
    call ma_read_at
    lea rbx,[rip+ma_end+76]
    cmp dword ptr [rbx],0x06054b50
    jne ma_fail
    cmp dword ptr [rbx+4],0
    jne ma_fail
    cmp word ptr [rbx+20],0
    jne ma_fail
    movzx eax,word ptr [rbx+8]
    cmp ax,[rbx+10]
    jne ma_fail
    cmp eax,36383
    je 1f
    cmp eax,4
    jne ma_fail
1:  mov [rip+ma_count],eax
    mov edi,[rbx+16]
    mov esi,[rbx+12]
    cmp esi,MA_DIR
    ja ma_fail
    cmp esi,100
    jb ma_fail
    lea rdx,[rdi+rsi]
    mov rcx,[rip+ma_size]
    sub rcx,22
    cmp rdx,rcx
    je .Lma_classic
    sub rcx,76
    cmp rdx,rcx
    jne ma_fail
    sub rbx,76
    cmp dword ptr [rbx],0x06064b50
    jne ma_fail
    cmp qword ptr [rbx+4],44
    jne ma_fail
    cmp qword ptr [rbx+16],0
    jne ma_fail
    cmp [rbx+24],rax
    jne ma_fail
    cmp [rbx+32],rax
    jne ma_fail
    cmp [rbx+40],rsi
    jne ma_fail
    cmp [rbx+48],rdi
    jne ma_fail
    cmp dword ptr [rbx+56],0x07064b50
    jne ma_fail
    cmp dword ptr [rbx+60],0
    jne ma_fail
    cmp [rbx+64],rcx
    jne ma_fail
    cmp dword ptr [rbx+72],1
    jne ma_fail
.Lma_classic:
    mov [rip+ma_cd_off],rdi
    lea rdx,[rip+ma_dir]
    lea rcx,[rdx+rsi]
    mov [rip+ma_cd_end],rcx
    call ma_read_at
    call .Lma_tables
    mov dword ptr [rip+ma_rows],12120
    cmp dword ptr [rip+ma_count],4
    je .Lma_small
    lea rax,[rip+ma_windows]
    lea rsi,[rip+ma_w_hash]
    cmp byte ptr [rip+ma_dir+46+16],87
    je .Lma_root
    lea rax,[rip+ma_linux]
    lea rsi,[rip+ma_l_hash]
    jmp .Lma_root
.Lma_small:
    mov dword ptr [rip+ma_rows],1
    lea rax,[rip+ma_example]
    lea rsi,[rip+ma_e_hash]
.Lma_root:
    mov [rip+ma_root],rax
    cmp dword ptr [rip+ma_mode],4
    jne 1f
    call .Lma_manifest
    pop rbx
    ret
1:  lea rdi,[rip+ma_index]
    call .Lma_get
    pop rbx
    ret

# Form a bounded archive name. Only the module index supplies relative names.
.Lma_copy:
    lodsb
    cmp rdi,rdx
    jae ma_fail
    test al,al
    jz 1f
    stosb
    jmp .Lma_copy
1:  ret

# Build one chained table of validated directory offsets. Entries 1..count
# are stored in reverse order. Zero terminates a chain. This hash selects a
# bucket only. Every lookup compares full names and rejects ambiguous names.
# RSI = bytes, ECX = length. Preserve RAX, RCX, R8..R11 and all nonvolatiles.
.Lma_bucket:
    mov edx,2166136261
    lea rdi,[rsi+rcx]
1:  xor dl,[rsi]
    imul edx,edx,16777619
    inc rsi
    cmp rsi,rdi
    jb 1b
    movzx edx,dx
    ret

.Lma_tables:
    push rbx
    lea r10,[rip+ma_dir]
    mov r11,[rip+ma_cd_end]
    mov ebx,[rip+ma_count]
.Lma_next:
    lea rax,[r10+46]
    cmp rax,r11
    ja ma_fail
    cmp dword ptr [r10],0x02014b50
    jne ma_fail
    cmp dword ptr [r10+8],0x00080008
    jne ma_fail
    cmp dword ptr [r10+32],0
    jne ma_fail
    movzx ecx,word ptr [r10+28]
    test ecx,ecx
    jz ma_fail
    cmp ecx,MA_PATH
    jae ma_fail
    add rax,rcx
    cmp word ptr [r10+30],0
    je .Lma_short
    cmp word ptr [r10+30],12
    jne ma_fail
    add rax,12
    cmp rax,r11
    ja ma_fail
    cmp dword ptr [rax-12],0x00080001
    jne ma_fail
    cmp dword ptr [rax-4],0
    jne ma_fail
    cmp dword ptr [r10+42],-1
    jne ma_fail
    jmp .Lma_match
.Lma_short:
    cmp rax,r11
    ja ma_fail
    cmp dword ptr [r10+42],-1
    je ma_fail
.Lma_match:
    lea rsi,[r10+46]
    call .Lma_bucket
    lea r8,[rip+ma_slots]
    lea r9,[rip+ma_link]
    mov edi,[r8+rdx*4]
    mov [r8+rdx*4],ebx
    mov [r9+rbx*8+4],edi
    lea rdi,[rip+ma_dir]
    sub r10,rdi
    mov [r9+rbx*8],r10d
    mov r10,rax
    dec ebx
    jnz .Lma_next
    cmp r10,r11
    jne ma_fail
    # Table for ZIP CRC-32, reflected polynomial 0xedb88320.
    lea rdi,[rip+ma_crc_table]
1:  mov eax,ebx
    mov ecx,8
2:  mov edx,eax
    and edx,1
    neg edx
    and edx,0xedb88320
    shr eax,1
    xor eax,edx
    dec ecx
    jnz 2b
    stosd
    inc ebx
    cmp ebx,256
    jb 1b
    pop rbx
    ret

# Look up one exact name. Reject duplicate matches, encryption, data
# without descriptors, independent disk numbers and arbitrary extra fields.
# RDI = relative name, returns RAX = matching central directory entry.
.Lma_lookup:
    push rbx
    mov r8,rdi
    lea rdi,[rip+ma_name]
    lea rdx,[rdi+MA_PATH]
    mov rsi,[rip+ma_root]
    call .Lma_copy
    mov rsi,r8
    call .Lma_copy
    lea r8,[rip+ma_name]
    sub rdi,r8
    mov r9d,edi
    mov rsi,r8
    mov ecx,r9d
    call .Lma_bucket
    lea rdi,[rip+ma_slots]
    mov ebx,[rdi+rdx*4]
    lea r10,[rip+ma_link]
    lea r11,[rip+ma_dir]
    xor edx,edx
.Lma_probe:
    test ebx,ebx
    jz .Lma_end_probe
    mov eax,[r10+rbx*8]
    mov ebx,[r10+rbx*8+4]
    add rax,r11
    cmp [rax+28],r9w
    jne .Lma_probe
    mov ecx,r9d
    mov rdi,r8
    lea rsi,[rax+46]
    repe cmpsb
    jne .Lma_probe
    test rdx,rdx
    jnz ma_fail
    mov rdx,rax
    jmp .Lma_probe
.Lma_end_probe:
    mov rax,rdx
    test rax,rax
    jz ma_fail
    pop rbx
    ret

# Verify the CRC supplied twice in the ZIP. Authenticity of module bytes
# comes from the independently pinned index or manifest, never the CRC alone.
.Lma_crc:
    mov eax,-1
    lea r8,[rip+ma_crc_table]
1:  xor al,[rdi]
    inc rdi
    movzx ecx,al
    shr eax,8
    xor eax,[r8+rcx*4]
    dec esi
    jnz 1b
    not eax
    ret

# RDI = relative name, RSI = 64 lowercase hex digits in trusted storage.
# RAX = uncompressed bytes, ECX = count. Retain all three verified buffers
# until the host has created a new, empty output directory.
.Lma_get:
    push rbp
    push rbx
    push r12
    push r13
    push r14
    push r15
    sub rsp,8
    mov rbp,rsi
    call .Lma_lookup
    mov r12,rax
    movzx ebx,word ptr [r12+28]
    mov r13d,[r12+20]
    mov r14d,[r12+24]
    test r13d,r13d
    jz ma_fail
    cmp r13d,MA_PACKED
    ja ma_fail
    test r14d,r14d
    jz ma_fail
    cmp r14d,MA_MAX
    ja ma_fail
    mov edi,[r12+42]
    cmp edi,-1
    jne 1f
    mov edi,[r12+rbx+50]
1:  lea rsi,[rbx+r13+46]
    lea rax,[rdi+rsi]
    cmp rax,[rip+ma_cd_off]
    ja ma_fail
    lea rdx,[rip+ma_in]
    call ma_read_at
    lea rsi,[rip+ma_in]
    cmp dword ptr [rsi],0x04034b50
    jne ma_fail
    cmp word ptr [rsi+4],20
    jne ma_fail
    cmp dword ptr [rsi+6],0x00080008
    jne ma_fail
    cmp qword ptr [rsi+14],0
    jne ma_fail
    cmp dword ptr [rsi+22],0
    jne ma_fail
    cmp [rsi+26],ebx
    jne ma_fail
    add rsi,30
    lea rdi,[rip+ma_name]
    mov ecx,ebx
    repe cmpsb
    jne ma_fail
    mov rbx,rsi
    add r13,rbx
    cmp dword ptr [r13],0x08074b50
    jne ma_fail
    lea rsi,[r13+4]
    lea rdi,[r12+16]
    mov ecx,12
    repe cmpsb
    jne ma_fail
    # A complete check needs only one output buffer after reading the
    # manifest. Single-module extraction retains three distinct buffers.
    mov rax,[rip+ma_area]
    test rax,rax
    jnz 1f
    mov edi,r14d
    call ma_alloc
1:  mov r15,rax
    lea rdx,[rip+ma_context]
    mov [rdx],rax
    mov qword ptr [rdx+8],0
    mov [rdx+16],r14
    mov qword ptr [rdx+24],0
    mov rdi,rbx
    mov rsi,r13
    call elan_inflate
    cmp rax,r13
    jne ma_fail
    cmp [rip+ma_context+8],r14
    jne ma_fail
    mov rdi,r15
    mov esi,r14d
    call .Lma_crc
    cmp eax,[r12+16]
    jne ma_fail
    mov rdi,r15
    mov esi,r14d
    lea rdx,[rip+ma_digest]
    call mathlib_sha256
    lea rdi,[rip+ma_digest]
    lea rsi,[rip+ma_hex]
    mov ecx,32
.Lma_hash_loop:
    movzx eax,byte ptr [rdi]
    mov edx,eax
    shr eax,4
    and edx,15
    mov al,[rsi+rax]
    mov dl,[rsi+rdx]
    cmp al,[rbp]
    jne ma_fail
    cmp dl,[rbp+1]
    jne ma_fail
    add rbp,2
    inc rdi
    dec ecx
    jnz .Lma_hash_loop
    mov rax,r15
    mov ecx,r14d
    add rsp,8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    ret
