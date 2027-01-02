# SPDX-License-Identifier: Apache-2.0
# A row occupies at most 4096 bytes and six nonempty fields. Only the
# fourth field of an official entry may have length zero. No quoting or CR.
.text
.Lrow:
    mov r8, rsi
    lea r9, [rsi+LINE]
    cmp r9, rdx
    cmova r9, rdx
    xor ecx, ecx
1:  cmp ecx, 6
    jae .Lbad
    mov [rdi+rcx*8], rsi
    mov r8, rsi
    inc ecx
2:  cmp rsi, r9
    jae .Lbad
    movzx eax, byte ptr [rsi]
    cmp al, 32
    jb 3f
    cmp al, 127
    je .Lbad
    inc rsi
    jmp 2b
3:  cmp rsi, r8
    jne 4f
    cmp ecx, 4
    jne .Lbad
    cmp al, 10
    jne .Lbad
    lea r10, [rip+official]
    cmp r10, rdi
    jne .Lbad
4:  mov byte ptr [rsi], 0
    inc rsi
    cmp al, 9
    je 1b
    cmp al, 10
    jne .Lbad
    mov eax, ecx
    ret

.macro fetch fields,cursor,stop
    mov rsi, [rip+\cursor]
    mov rdx, [rip+\stop]
    lea rdi, [rip+\fields]
    call .Lrow
    mov [rip+\cursor], rsi
.endm

# Two strings terminated within validated rows. Return ZF on equality.
.Lsame:
    xor ecx, ecx
1:  mov al, [rsi+rcx]
    cmp al, [rdi+rcx]
    jne 2f
    inc ecx
    test al, al
    jne 1b
2:  ret
.macro is_string field,label
    mov rsi, [rip+\field]
    lea rdi, [rip+\label]
    call .Lsame
.endm
.macro expect field,label
    is_string \field,\label
    jne .Lbad
.endm
.macro equal a,b
    mov rsi, [rip+\a]
    mov rdi, [rip+\b]
    call .Lsame
    jne .Lbad
.endm

# Reject duplicate module names or duplicate declarations within a module.
# Probe exact spellings with an epoch tag so one small table can be reused.
# RSI name, RDX table, R8D nonzero epoch. Never equate hashes alone.
.Lunique:
    xor ecx, ecx
    xor r9d, r9d
1:  movzx eax, byte ptr [rsi+rcx]
    test eax, eax
    jz 2f
    imul r9d, r9d, 131
    add r9d, eax
    inc ecx
    jmp 1b
2:  mov r10d, 1024
3:  and r9d, SLOTS-1
    mov eax, r9d
    shl eax, 4
    lea r11, [rdx+rax]
    cmp [r11+8], r8d
    jne 4f
    mov rdi, [r11]
    call .Lsame
    je .Lbad
    inc r9d
    dec r10d
    jnz 3b
    jmp .Lbad
4:  mov [r11], rsi
    mov [r11+8], r8d
    ret

# Expect canonical, unsigned decimal encoding and a value below 10^8.
.Luint:
    xor edx, edx
    xor ecx, ecx
1:  movzx eax, byte ptr [rsi+rcx]
    test eax, eax
    jz 2f
    sub eax, 48
    cmp eax, 9
    ja .Lbad
    inc ecx
    cmp ecx, 8
    ja .Lbad
    imul edx, edx, 10
    add edx, eax
    jmp 1b
2:  test ecx, ecx
    jz .Lbad
    cmp ecx, 1
    je 3f
    cmp byte ptr [rsi], 48
    je .Lbad
3:  ret
.macro number field,reg
    mov rsi, [rip+\field]
    call .Luint
    cmp edx, \reg
    jne .Lbad
.endm
.macro length_pair a,b
    cmp dword ptr [rip+fields_d], \a
    jne .Lbad
    cmp dword ptr [rip+fields_s], \b
    jne .Lbad
.endm

# Input unit paths use slash separators. The official tables use dots.
# Convert the direct path in place only after verifying the strict copy.
.Lpath:
    mov rsi, [rip+direct+16]
    mov [rip+unit_name], rsi
    mov rdx, rsi
1:  movzx eax, byte ptr [rsi]
    test eax, eax
    je .Lbad
    cmp al, 92
    je .Lbad
    cmp al, ':'
    je .Lbad
    cmp al, '.'
    je 3f
    cmp al, '/'
    jne 2f
    cmp rsi, rdx
    je .Lbad
    mov byte ptr [rsi], '.'
    lea rdx, [rsi+1]
2:  inc rsi
    jmp 1b
3:  cmp rsi, rdx
    je .Lbad
    lea rdi, [rip+suffix]
    call .Lsame
    jne .Lbad
    mov byte ptr [rsi], 0
    mov rsi, [rip+unit_name]
    mov r8d, 1
    lea rdx, [rip+by_unit]
    jmp .Lunique

# Validate an unsupported result, including its type or proof position.
# Arguments point to a five-field row and a finite list of diagnostic codes.
.Lreason:
    mov rsi, [rbx+16]
    lea rdi, [rip+type_phase]
    call .Lsame
    je 1f
    lea rdi, [rip+proof_phase]
    call .Lsame
    jne .Lbad
1:  mov rsi, [rbx+24]
    lea rdi, [rip+reasons]
2:  call .Lsame
    je 4f
3:  cmp byte ptr [rdi], 0
    lea rdi, [rdi+1]
    jne 3b
    cmp byte ptr [rdi], 0
    jne 2b
    jmp .Lbad
4:  ret

.macro show_total name,value
    lea rsi, [rip+\name]
    call .Lprint
    mov eax, [rip+\value]
    call .Ldecimal
.endm

# R12D indexes the three module counters after their combined total.
# R15 points at the single deferred response. Even a successful query
# emits nothing until all following declarations and streams are checked.
reconcile:
.Lunit:
    mov rax, [rip+cursor_d]
    cmp rax, [rip+end_d]
    je .Lfinish
    fetch direct,cursor_d,end_d
    cmp eax, 3
    jne .Lbad
    fetch strict,cursor_s,end_s
    cmp eax, 3
    jne .Lbad
    expect direct,unit
    equal direct,strict
    equal direct+8,strict+8
    equal direct+16,strict+16
    mov ebp, [rip+units]
    number direct+8,ebp
    call .Lpath
    inc dword ptr [rip+units]
    pxor xmm0, xmm0
    movdqu [rip+part], xmm0
.Ldecl:
    fetch direct,cursor_d,end_d
    mov [rip+fields_d], eax
    fetch strict,cursor_s,end_s
    mov [rip+fields_s], eax
    cmp dword ptr [rip+fields_d], 2
    jb .Lbad
    cmp eax, 2
    jb .Lbad
    is_string direct,module
    je .Ltotals
    equal direct+8,strict+8
    mov rsi, [rip+direct+8]
    mov r8d, [rip+units]
    lea rdx, [rip+by_decl]
    call .Lunique
    is_string direct,yes
    je .Lyes
    expect strict,other
    cmp dword ptr [rip+fields_s], 5
    jne .Lbad
    lea rbx, [rip+strict]
    call .Lreason
    is_string direct,conditional
    je .Lcond
    expect direct,other
    length_pair 5,5
    lea rbx, [rip+direct]
    call .Lreason
    mov r12d, 3
    jmp .Laccept
.Lyes:
    length_pair 2,2
    expect strict,yes
    mov r12d, 1
    jmp .Lofficial
.Lcond:
    length_pair 2,5
    expect strict+24,axiom
    expect strict+32,propext
    mov r12d, 2
.Lofficial:
    fetch official,cursor_o,end_o
    cmp eax, 4
    jne .Lbad
    equal unit_name,official
    equal direct+8,official+8
    equal direct,official+16
    cmp r12d, 1
    je 1f
    expect official+24,propext
    jmp .Laccept
1:  mov rdx, [rip+official+24]
    cmp byte ptr [rdx], 0
    jne .Lbad
.Laccept:
    lea rdx, [rip+part]
    inc dword ptr [rdx+r12*4]
    inc dword ptr [rdx]
    mov eax, [rip+counts]
    add eax, [rdx]
    cmp eax, [rip+target]
    jne .Ldecl
    mov rsi, [rip+unit_name]
    call .Lprint
    call .Ltab
    mov rsi, [rip+direct+8]
    call .Lprint
    call .Ltab
    mov rsi, [rip+direct]
    call .Lprint
    cmp r12d, 3
    jne 1f
    call .Ltab
    mov rsi, [rip+direct+16]
    call .Lprint
    call .Ltab
    mov rsi, [rip+direct+24]
    call .Lprint
    call .Ltab
    mov rsi, [rip+direct+32]
    call .Lprint
1:  call .Lnl
    jmp .Ldecl
.Ltotals:
    length_pair 6,5
    equal direct,strict
    equal direct+8,strict+8
    equal direct+16,strict+16
    mov ebp, [rip+part]
    number direct+8,ebp
    mov ebp, [rip+part+4]
    number direct+16,ebp
    xor ebp, ebp
    number direct+32,ebp
    number strict+32,ebp
    mov ebp, [rip+part+12]
    number direct+24,ebp
    add ebp, [rip+part+8]
    number strict+24,ebp
    mov ebp, [rip+part+8]
    number direct+40,ebp
    movdqu xmm0, [rip+part]
    movdqu xmm1, [rip+counts]
    paddd xmm1, xmm0
    movdqu [rip+counts], xmm1
    jmp .Lunit
.Lfinish:
    cmp dword ptr [rip+units], 0
    je .Lbad
    mov rax, [rip+cursor_s]
    cmp rax, [rip+end_s]
    jne .Lbad
    mov rax, [rip+cursor_o]
    cmp rax, [rip+end_o]
    jne .Lbad
    mov eax, [rip+counts]
    cmp eax, [rip+target]
    jb .Lmissing
    show_total s_units,units
    show_total s_count,counts
    show_total s_yes,counts+4
    show_total s_cond,counts+8
    show_total s_other,counts+12
    call .Lnl
    ret
.Ltab:
    mov byte ptr [r15], 9
    inc r15
    ret
.Lnl:
    mov byte ptr [r15], 10
    inc r15
    ret
.Lprint:
    movzx eax, byte ptr [rsi]
    test eax, eax
    je 1f
    mov [r15], al
    inc r15
    inc rsi
    jmp .Lprint
1:  ret
.Ldecimal:
    mov ecx, 10
    xor edx, edx
    div ecx
    push rdx
    test eax, eax
    je 1f
    call .Ldecimal
1:  pop rdx
    add dl, 48
    mov [r15], dl
    inc r15
    ret
