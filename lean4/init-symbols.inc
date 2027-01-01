# SPDX-License-Identifier: Apache-2.0
# Symbol numbering is shared across the two target formats. Index 0
# holds the function spelling in the pool. Externals start at index 3.
.text
.Lpool_literal:
    xor ecx, ecx
1:  cmp byte ptr [rdx+rcx], 0
    je .Lpool_add
    inc ecx
    jmp 1b
.Lpool_add:
    lea rdi, [rip+name_offsets]
    mov esi, [rip+pool_length]
    mov [rdi+rax*4], esi
    lea rdi, [rip+pool]
    add rdi, rsi
    add esi, ecx
    inc esi
    cmp esi, 2097152
    ja .Lsize
    mov [rip+pool_length], esi
    mov rsi, rdx
    rep movsb
    mov byte ptr [rdi], 0
    ret

.Lprepare_names:
    mov dword ptr [rip+pool_length], 4
    xor eax, eax
    mov ecx, [rip+symbol_size]
    lea rdx, [rip+symbol]
    call .Lpool_add
    mov eax, 3
    lea rdx, [rip+.Lbeat]
    call .Lpool_literal
    inc eax
    lea rdx, [rip+.Lallocate]
    call .Lpool_literal
    inc eax
    cmp dword ptr [rip+starter], 0
    je 1f
    lea rdx, [rip+.Linvoke1]
    cmp dword ptr [rip+starter], 1
    je 2f
    lea rdx, [rip+.Linvoke2]
2:  call .Lpool_literal
    inc eax
1:  cmp dword ptr [rip+num_deps], 0
    je 3f
    lea rdx, [rip+.Lrelease]
    mov [rip+drop_symbol], eax
    call .Lpool_literal
    inc eax
3:  mov [rip+num_symbols], eax
    lea rbx, [rip+deps]
    xor ebp, ebp

# Bounded table with at most 9,216 entries. A hash hit alone never
# identifies a symbol. Compare every byte, including the final NUL.
.Lintern_next:
    cmp ebp, [rip+num_deps]
    jae .Lintern_done
    mov rsi, [rbx]
    mov ecx, [rbx+8]
    xor r8d, r8d
1:  movzx eax, byte ptr [rsi]
    inc rsi
    imul r8d, r8d, 131
    add r8d, eax
    dec ecx
    jnz 1b
    lea r9, [rip+intern]
    mov r10d, [rip+total]
2:  and r8d, 32767
    cmp [r9+r8*8], r10d
    jne 4f
    mov eax, [r9+r8*8+4]
    lea rdx, [rip+name_offsets]
    mov edx, [rdx+rax*4]
    lea rdi, [rip+pool]
    add rdi, rdx
    mov rsi, [rbx]
    mov ecx, [rbx+8]
    repe cmpsb
    jne 3f
    cmp byte ptr [rdi], 0
    je 5f
3:  inc r8d
    jmp 2b
4:  mov eax, [rip+num_symbols]
    cmp eax, INIT_SYMS
    jae .Lsize
    mov [r9+r8*8], r10d
    mov [r9+r8*8+4], eax
    inc dword ptr [rip+num_symbols]
    mov rdx, [rbx]
    mov ecx, [rbx+8]
    call .Lpool_add
5:  mov [rbx+12], eax
    add rbx, 16
    inc ebp
    jmp .Lintern_next
.Lintern_done:
    ret
