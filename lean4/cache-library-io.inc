# SPDX-License-Identifier: Apache-2.0
# Sequential transport for a complete set of v5 modules. No path in the
# input stream is opened. No saved address or proof result is cached here.
# L4LIBV01, requested, total. Then for each module: name length, part count,
# logical name bytes, and (size, original payload) for each of 1 or 3 parts.
# Integer fields are unsigned 64-bit little-endian.
.section .rodata
.Lpack_flag: .asciz "--pack-library"
.Lpacked_flag: .asciz "--packed-library"
.Lpack_magic: .ascii "L4LIBV01"
.equ PACK_MAX_PART,268435456
.ifndef PACK_MAX_BYTES
.equ PACK_MAX_BYTES,8589934592        # total of all payloads, never a reservation
.endif
.bss
.balign 8
.Lpack_mode: .quad 0                  # 1 reading, 2 writing
.Lpack_total: .quad 0
.Lpack_remaining: .quad 0
.Lpack_parts: .quad 0
.Lpack_word: .quad 0
.Lpack_name: .skip 256
.Lpack_union: .skip ROW_BYTES         # one bit per possible module
.text

# RSI is the exact byte count, excluding the terminator. Module path
# syntax is checked separately. Never fold invalid encodings together.
.Lpack_utf8:
    sub rsp,24
    xor eax,eax
    mov [rsp],rax
    mov [rsp+8],rax
    lea rdi,[rip+.Lpack_name]
    mov rdx,rsp
    lea rcx,[rsp+8]
    call _ZN4lean13validate_utf8EPKhmRmS2_
    add rsp,24
    test al,al
    jz .Lpack_error
    ret

# Called after the ordinary DAG validator has closed every row. Each
# extra module must be reachable from a requested root. An unrelated
# module cannot be smuggled in as an unreported extra. Rows in the
# stream can appear in any order after the requested prefix.
.Lpack_check_closure:
    mov r11,[rip+.Lcb_requested]
    mov r10,[rip+.Lnmodules]
    cmp r11,r10
    je .Lpack_closure_ok
    lea rdi,[rip+.Lpack_union]
    lea rsi,[rip+.Lgraph]
    lea r8,[r10+63]
    shr r8,6
    mov r9,r11
.Lpack_merge_row:
    xor ecx,ecx
.Lpack_merge_word:
    mov rax,[rsi+rcx*8]
    or [rdi+rcx*8],rax
    inc rcx
    cmp rcx,r8
    jb .Lpack_merge_word
    add rsi,ROW_BYTES
    dec r9
    jnz .Lpack_merge_row
.Lpack_check_import:
    bt qword ptr [rdi],r11
    jnc .Lpack_error
    inc r11
    cmp r11,r10
    jb .Lpack_check_import
.Lpack_closure_ok:
    ret

# Strict reads. EOF inside any field is an error. The host bridge also
# accepts short pipe reads. Never feed buffered path input to these calls.
.Lpack_read_number:
    lea rsi,[rip+.Lpack_word]
    mov edx,8
    call .Lpack_read_bytes
    mov rax,[rip+.Lpack_word]
    ret
.Lpack_read_bytes:
    xor edi,edi
    xor eax,eax
    syscall
    cmp rax,-4
    je .Lpack_read_bytes
    test rax,rax
    jle .Lpack_error
    add rsi,rax
    sub rdx,rax
    jnz .Lpack_read_bytes
    ret

.Lpack_read_graph:
    mov byte ptr [rip+.Lpack_mode],1
    mov byte ptr [rip+.Lcb_mode],4
    mov rax,PACK_MAX_BYTES
    mov [rip+.Lpack_remaining],rax
    call .Lpack_read_number
    cmp rax,[rip+.Lpack_magic]
    jne .Lpack_error
    call .Lpack_read_number
    test rax,rax
    jz .Lpack_error
    mov [rip+.Lcb_requested],rax
    call .Lpack_read_number
    cmp rax,[rip+.Lcb_requested]
    jb .Lpack_error
    cmp rax,MAX_MODULES
    ja .Lpack_error
    mov [rip+.Lpack_total],rax
.Lpack_read_module:
    call .Lpack_read_number
    test rax,rax
    jz .Lpack_error
    cmp rax,248
    ja .Lpack_error
    mov r13,rax
    call .Lpack_read_number
    cmp rax,1
    je 1f
    cmp rax,3
    jne .Lpack_error
1:  mov [rip+.Lpack_parts],rax
    lea rsi,[rip+.Lpack_name]
    mov rdx,r13
    call .Lpack_read_bytes
    mov rsi,r13
    call .Lpack_utf8
    lea rdi,[rip+.Lpack_name]
    mov byte ptr [rdi+r13],0
    mov rcx,r13
    xor eax,eax
    repne scasb
    je .Lpack_error
    mov rax,[rip+.Lnmodules]
    shl rax,9
    lea r12,[rip+.Lmodules]
    add r12,rax
    lea rdi,[rip+.Lpack_name]
    mov rsi,r12
    call .Lmodule_spec                 # same duplicate and logical path checks
    test rax,rax
    jz .Lpack_error
    mov rdi,rax
    mov rsi,r12
    call .Lmap_module
    test eax,eax
    jnz .Lpack_error
    mov rax,[r12+V5_COUNT]
    cmp rax,[rip+.Lpack_parts]
    jne .Lpack_error
    mov rax,[rip+.Lnmodules]
    inc rax
    mov [rip+.Lnmodules],rax
    cmp rax,[rip+.Lpack_total]
    jb .Lpack_read_module
.Lpack_eof:
    lea rsi,[rip+.Lpack_word]
    mov edx,1
    xor edi,edi
    xor eax,eax
    syscall
    cmp rax,-4
    je .Lpack_eof
    test rax,rax
    jnz .Lpack_error
    jmp .Lmodules_ready

# Shared region decoder. The input supplies only the length and bytes.
# Use the ordinary reader for headers, split layout, arrays and records.
.Lpack_read_region:
    mov rax,[rip+.Lvp_count]
    cmp rax,[rip+.Lpack_parts]
    jae .Lpack_error
    call .Lpack_read_number
    call .Lpack_charge
    mov [r12+VP_SIZE],rax
    mov rsi,rax
    mov eax,9
    xor edi,edi
    mov edx,3
    mov r10d,0x22
    mov r8,-1
    xor r9d,r9d
    syscall
    cmp rax,-4095
    jae .Lpack_error
    mov [r12+VP_MAP],rax
    mov rbx,rax
    mov rsi,rax
    mov rdx,[r12+VP_SIZE]
    call .Lpack_read_bytes
    jmp .Lvp_validate_region
.Lpack_charge:
    cmp rax,112
    jb .Lpack_error
    cmp rax,PACK_MAX_PART
    ja .Lpack_error
    test al,7
    jnz .Lpack_error
    sub [rip+.Lpack_remaining],rax
    jc .Lpack_error
    ret

# Write only after resolution and graph validation. The first pass also
# checks serializability of automatically added imports before any output.
.Lpack_write_graph:
    mov rax,PACK_MAX_BYTES
    mov [rip+.Lpack_remaining],rax
    xor r14d,r14d
.Lpack_walk:
    lea r12,[rip+.Lmodules]
    mov r13,[rip+.Lnmodules]
.Lpack_module:
    mov rcx,[r12+MODULE_PATH_LEN]
    sub rcx,6                         # strip .olean
    jbe .Lpack_error
    cmp rcx,248
    ja .Lpack_error
    mov r15,rcx
    lea rsi,[r12+MODULE_PATH]
    lea rdi,[rip+.Lpack_name]
.Lpack_char:
    lodsb
    cmp al,'/'
    jne .Lpack_ident
    mov al,'.'
    jmp .Lpack_store
.Lpack_ident:
    cmp al,0x80
    jae .Lpack_store
    cmp al,'_'
    je .Lpack_store
    cmp al,0x27
    je .Lpack_store
    mov dl,al
    sub dl,'0'
    cmp dl,9
    jbe .Lpack_store
    mov dl,al
    or dl,32
    sub dl,'a'
    cmp dl,25
    ja .Lpack_error
.Lpack_store:
    stosb
    dec rcx
    jnz .Lpack_char
    test r14d,r14d
    jnz .Lpack_write_header
    mov rsi,r15
    call .Lpack_utf8
    jmp .Lpack_each_part
.Lpack_write_header:
    mov rax,r15
    call .Lpack_write_number
    mov rax,[r12+V5_COUNT]
    call .Lpack_write_number
    lea rsi,[rip+.Lpack_name]
    mov rdx,r15
    call .Lpack_write_bytes
.Lpack_each_part:
    xor ebx,ebx
    lea r15,[r12+V5_REGIONS]
.Lpack_part:
    mov rax,[r15+VP_SIZE]
    test r14d,r14d
    jnz .Lpack_emit
    call .Lpack_charge
    jmp .Lpack_next_part
.Lpack_emit:
    call .Lpack_write_number
    mov rsi,[r15+VP_MAP]
    mov rdx,[r15+VP_SIZE]
    call .Lpack_write_bytes
.Lpack_next_part:
    add r15,VP_WIDTH
    inc rbx
    cmp rbx,[r12+V5_COUNT]
    jb .Lpack_part
    add r12,MODULE_BYTES
    dec r13
    jnz .Lpack_module
    xor edi,edi
    test r14d,r14d
    jnz .Lexit
    mov r14d,1
    mov rax,[rip+.Lpack_magic]
    call .Lpack_write_number
    mov rax,[rip+.Lcb_requested]
    call .Lpack_write_number
    mov rax,[rip+.Lnmodules]
    call .Lpack_write_number
    jmp .Lpack_walk

.Lpack_write_number:
    mov [rip+.Lpack_word],rax
    lea rsi,[rip+.Lpack_word]
    mov edx,8
.Lpack_write_bytes:
    mov edi,1
    mov eax,1
    syscall
    cmp rax,-4
    je .Lpack_write_bytes
    test rax,rax
    jle .Lvp_write_error
    add rsi,rax
    sub rdx,rax
    jnz .Lpack_write_bytes
    ret
