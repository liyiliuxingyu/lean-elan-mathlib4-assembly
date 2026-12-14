# SPDX-License-Identifier: Apache-2.0
# Lean 4.19.0, src/Lean/Level.lean. Linux x86-64 release ABI.
# Constructors take ownership of their fields. Each result caches its Level.Data.
.intel_syntax noprefix

.section .rodata
.p2align 3
.Lzero_data:    .quad 0x1000000000, 2221  # persistent boxed UInt64
.Ldefault_data: .quad 0x1000000000, 0
.Ldepth_msg:
    .ascii "PANIC at Lean.Level.mkData Lean.Level:46:35: universe level depth is too big\n"
.set .Ldepth_size, . - .Ldepth_msg

.text
# Discard one owned reference, preserving immediates and persistent objects.
.Ldrop:
    test dil, 1
    jnz .Lno_drop
    mov eax, [rdi]
    test eax, eax
    jz .Lno_drop
    cmp eax, 1
    jle lean_dec_ref_cold@PLT
    sub dword ptr [rdi], 1
.Lno_drop:
    ret

# Match the default, non-aborting panic's fallback value. The standalone
# runtime emits one diagnostic line, without Lean's optional backtrace.
.Loverflow:
    .cfi_startproc
    sub rsp, 8
    .cfi_adjust_cfa_offset 8
    call lean_inc_heartbeat@PLT     # panic line and io_eprintln result
    call lean_inc_heartbeat@PLT
    add rsp, 8
    .cfi_adjust_cfa_offset -8
    mov eax, 1
    mov edi, 2
    lea rsi, [rip + .Ldepth_msg]
    mov edx, .Ldepth_size
    syscall
    lea rax, [rip + .Ldefault_data]
    ret
    .cfi_endproc

# Unboxed Level.data. An immediate child uses a persistent constant. A heap
# child normally needs a temporary box, so account for its heartbeat here.
.Lread:
    .cfi_startproc
    mov eax, 2221
    test dil, 1
    jnz .Lread_done
    push rdi
    .cfi_adjust_cfa_offset 8
    call lean_inc_heartbeat@PLT
    pop rdi
    .cfi_adjust_cfa_offset -8
    movzx ecx, byte ptr [rdi+6]
    mov rax, [rdi+8*rcx+8]
.Lread_done:
    ret
    .cfi_endproc

.globl lean_level_mk_zero
.type lean_level_mk_zero,@function
lean_level_mk_zero:
    .cfi_startproc
    sub rsp, 8
    .cfi_adjust_cfa_offset 8
    call .Ldrop
    add rsp, 8
    .cfi_adjust_cfa_offset -8
    mov eax, 1
    ret
    .cfi_endproc
.size lean_level_mk_zero,.-lean_level_mk_zero

.macro level_ctor name, wrapper, tag, arity, seed
.globl lean_level_mk_\name, l_Lean_mkLevel\wrapper, l_Lean_Level_\name\()___override
.type lean_level_mk_\name,@function
lean_level_mk_\name:
    movabs rdx, (\tag << 56) | (\arity << 48) | ((16 + 8*\arity) << 32) | 1
    mov ecx, \seed
    jmp .Lconstruct
.size lean_level_mk_\name,.-lean_level_mk_\name
.set l_Lean_mkLevel\wrapper, lean_level_mk_\name
.set l_Lean_Level_\name\()___override, lean_level_mk_\name
.endm
level_ctor succ,  Succ,  1, 1, 2243
level_ctor max,   Max,   2, 2, 2251
level_ctor imax,  IMax,  3, 2, 2267
level_ctor param, Param, 4, 1, 2239
level_ctor mvar,  MVar,  5, 1, 2237

.Lconstruct:
    .cfi_startproc
    sub rsp, 56
    .cfi_adjust_cfa_offset 56
    mov [rsp], rdi                    # first object field
    mov [rsp+8], rsi                  # second field for max and imax
    mov [rsp+16], rdx                 # complete object header
    mov [rsp+24], ecx                 # constructor hash seed
    cmp byte ptr [rsp+23], 4
    jb .Lchildren
    call l_Lean_Name_hash___override@PLT
    mov dword ptr [rsp+36], 2         # hasParam
    cmp byte ptr [rsp+23], 4
    je .Lseed
    # Hashable LevelMVarId derives a separate mixHash 0 (hash id.name).
    mov dword ptr [rsp+36], 1         # hasMVar
    mov rsi, rax
    xor edi, edi
    call lean_uint64_mix_hash@PLT
    jmp .Lseed

.Lchildren:
    call .Lread
    mov [rsp+32], rax                # left cached data
    mov eax, eax                     # succ uses only the low 32-bit hash
    xor edx, edx
    cmp byte ptr [rsp+22], 1
    je .Ldepth
    mov rdi, [rsp+8]
    call .Lread
    mov [rsp+40], rax
    mov esi, eax                     # inner hash uses only low 32 bits
    mov edi, [rsp+32]
    call lean_uint64_mix_hash@PLT
    mov rdx, [rsp+40]
.Ldepth:
    # High half contains (depth << 8) | flags. OR flags independently of depth.
    shr rdx, 32
    mov ecx, [rsp+36]
    mov esi, ecx
    or esi, edx
    and esi, 3
    cmp ecx, edx
    cmovb ecx, edx
    and ecx, -256
    add ecx, 256                     # max depth is 2^24-1
    jc .Ltoo_deep
    or ecx, esi
    mov [rsp+36], ecx
.Lseed:
    mov rsi, rax
    mov edi, [rsp+24]
    call lean_uint64_mix_hash@PLT
    mov [rsp+32], eax                # final cached word at rsp+32
    call lean_inc_heartbeat@PLT       # elided mkData box
    jmp .Lallocate
.Ltoo_deep:
    call .Loverflow
    mov qword ptr [rsp+32], 0        # no fresh mkData box on the panic path
.Lallocate:
    call lean_inc_heartbeat@PLT
    movzx edi, word ptr [rsp+20]
    call lean_alloc_object@PLT
    mov rcx, [rsp+16]
    mov [rax], rcx
    mov rcx, [rsp]
    mov [rax+8], rcx
    movzx ecx, byte ptr [rsp+22]
    cmp ecx, 1
    je .Lwrite_data
    mov rdx, [rsp+8]
    mov [rax+16], rdx
.Lwrite_data:
    mov rdx, [rsp+32]
    mov [rax+8*rcx+8], rdx
    add rsp, 56
    .cfi_adjust_cfa_offset -56
    ret
    .cfi_endproc

# Allocate a UInt64 box containing rax. The pinned release stores its
# constructor size in header bytes 4..5.
.Lbox:
    .cfi_startproc
    push rax
    .cfi_adjust_cfa_offset 8
    call lean_inc_heartbeat@PLT
    mov edi, 16
    call lean_alloc_object@PLT
    movabs rdx, 0x1000000001
    mov [rax], rdx
    pop qword ptr [rax+8]
    .cfi_adjust_cfa_offset -8
    ret
    .cfi_endproc

.globl l_Lean_Level_data___override
.type l_Lean_Level_data___override,@function
l_Lean_Level_data___override:
    lea rax, [rip + .Lzero_data]
    test dil, 1
    jnz .Ldata_done
    movzx ecx, byte ptr [rdi+6]
    mov rax, [rdi+8*rcx+8]
    jmp .Lbox
.Ldata_done:
    ret
.size l_Lean_Level_data___override,.-l_Lean_Level_data___override

.globl l_Lean_Level_mkData
.type l_Lean_Level_mkData,@function
l_Lean_Level_mkData:
    # Depth is a borrowed Nat. Every heap Nat exceeds the allowed range.
    test sil, 1
    jz .Loverflow
    cmp rsi, 0x1ffffff
    ja .Loverflow
    shr esi, 1
    shl esi, 8
    movzx ecx, cl
    movzx edx, dl
    lea ecx, [rdx + 2*rcx]
    add esi, ecx
    shl rsi, 32
    mov eax, edi
    or rax, rsi
    jmp .Lbox
.size l_Lean_Level_mkData,.-l_Lean_Level_mkData

.globl l_Lean_Level_mkData___boxed
.type l_Lean_Level_mkData___boxed,@function
l_Lean_Level_mkData___boxed:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
    mov [rsp+8], rsi
    mov rdi, [rdi+8]
    shr edx, 1
    shr ecx, 1
    call l_Lean_Level_mkData
    mov [rsp+16], rax
    mov rdi, [rsp]
    call .Ldrop
    mov rdi, [rsp+8]
    call .Ldrop
    mov rax, [rsp+16]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
    ret
    .cfi_endproc
.size l_Lean_Level_mkData___boxed,.-l_Lean_Level_mkData___boxed

.macro projection name, shift, flag
.globl l_Lean_Level_Data_\name
.type l_Lean_Level_Data_\name,@function
l_Lean_Level_Data_\name:
.if \shift
    mov rax, rdi
    shr rax, \shift
.else
    mov eax, edi
.endif
.if \flag
    and eax, 1
.endif
    ret
.size l_Lean_Level_Data_\name,.-l_Lean_Level_Data_\name
.endm
projection hash,      0, 0
projection depth,    40, 0
projection hasMVar,  32, 1
projection hasParam, 33, 1

.globl l_Lean_instBEqData
.type l_Lean_instBEqData,@function
l_Lean_instBEqData:
    xor eax, eax
    cmp rdi, rsi
    sete al
    ret
.size l_Lean_instBEqData,.-l_Lean_instBEqData

# Boxed projections own their arguments. Only the hash needs a new UInt64 box.
.macro boxed target, output=immediate, binary=0
.globl \target\()___boxed
.type \target\()___boxed,@function
\target\()___boxed:
    .cfi_startproc
    sub rsp, 24
    .cfi_adjust_cfa_offset 24
    mov [rsp], rdi
.if \binary
    mov [rsp+8], rsi
    mov rsi, [rsi+8]
.endif
.ifnc \output,object
    mov rdi, [rdi+8]
.endif
    call \target
    mov [rsp+16], rax
    mov rdi, [rsp]
    call .Ldrop
.if \binary
    mov rdi, [rsp+8]
    call .Ldrop
.endif
    mov rax, [rsp+16]
    add rsp, 24
    .cfi_adjust_cfa_offset -24
.ifc \output,hash
    jmp .Lbox
.else
.ifc \output,immediate
    lea rax, [rax+rax+1]
.endif
    ret
.endif
    .cfi_endproc
.size \target\()___boxed,.-\target\()___boxed
.endm
boxed l_Lean_Level_data___override, object
boxed l_Lean_Level_Data_hash, hash
boxed l_Lean_Level_Data_depth
boxed l_Lean_Level_Data_hasMVar
boxed l_Lean_Level_Data_hasParam
boxed l_Lean_instBEqData, immediate, 1

.section .note.GNU-stack,"",@progbits
