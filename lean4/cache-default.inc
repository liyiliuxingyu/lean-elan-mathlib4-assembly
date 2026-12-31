# SPDX-License-Identifier: Apache-2.0
# Optional checker for the closed syntax arguments of autoParam. Only
# data constructors and functions from the pinned 4.39.0-nightly-2026-12-19 Prelude are
# treated as primitives. The annotation, tactic data, field types, uses
# and all proof terms are unpinned and must pass their respective checks.
# Never branch on a name or a cached Expr.Data hash to grant trust.
.equ AP_DOMAIN,1
.equ AP_SYNTAX,2
.equ AP_INFO,3
.equ AP_NAME,4
.equ AP_ARRAY,5
.equ AP_SUBSTRING,6
.equ AP_EMPTY_LIST,7
.equ AP_PRERESOLVED,8
.equ AP_DATA_DEPTH,96

.pushsection .bss
.balign 8
.Lap_provider: .skip 8
.popsection

.pushsection .rodata
.Lap_token: .ascii "autoParam"
.Lwhy_annotation: .asciz "default-domain"
.Lwhy_syntax: .asciz "default-data"
.balign 8
.Lap_images:
    .quad 3499736  # Prelude.olean
    .byte 0xeb,0x69,0x3d,0x35,0xe9,0xa2,0xcb,0x27,0xa7,0x35,0x98,0x1f,0x03,0x89,0x0f,0xef,0x09,0x62,0x07,0x37,0xfa,0xf7,0x78,0x1a,0x34,0x65,0x3d,0x6c,0x16,0xe5,0x60,0xd0
    .quad 379232  # Prelude.olean.server
    .byte 0xbb,0xe8,0xf5,0xff,0x5d,0x46,0x35,0x3c,0x1d,0x20,0xd6,0x2d,0x98,0x24,0xba,0x8a,0x03,0xe2,0x70,0xd2,0xae,0x6f,0x6a,0xc7,0x99,0x1e,0xe4,0xbf,0x3e,0xee,0x9c,0x59
    .quad 1056928  # Prelude.olean.private
    .byte 0x1c,0x2a,0x24,0x1e,0x19,0xa9,0x71,0xd8,0x2a,0xf4,0x78,0x8b,0x34,0xf0,0xe2,0xf4,0x28,0xe4,0x6b,0x9d,0x17,0xb8,0x05,0x41,0x32,0xc5,0xe0,0xd4,0xf1,0xbb,0xb4,0x1a
# Each pair is (region offset, exact ConstantInfo offset).
.Lap_symbols:
    .long 0, 957064  # 1 Lean.Syntax
    .long 0, 378400  # 2 Lean.Syntax.missing
    .long 0, 180008  # 3 Lean.Syntax.node
    .long 0, 2195824  # 4 Lean.SourceInfo.none
    .long 2*VP_WIDTH, 110816  # 5 Lean.mkAtom
    .long 0, 1144048  # 6 Array.empty
    .long 0, 534976  # 7 Array.push
    .long 0, 2212000  # 8 Lean.Name.mkStr1
    .long 0, 1946592  # 9 Lean.Name.mkStr2
    .long 0, 972784  # 10 Lean.Name.mkStr3
    .long 0, 2221280  # 11 Lean.Name.mkStr4
    .long 0, 748008  # 12 Lean.Name.mkStr5
    .long 0, 1739856  # 13 Lean.Name.mkStr6
    .long 0, 1049392  # 14 Lean.Name.mkStr7
    .long 0, 2466584  # 15 Lean.Name.mkStr8
    .long 0, 898872  # 16 Lean.Syntax.atom
    .long 0, 364688  # 17 Lean.Syntax.ident
    .long 0, 887304  # 18 String.toRawSubstring
    .long 0, 2460568  # 19 List.nil
    .long 0, 1531368  # 20 Lean.Syntax.Preresolved
.equ AP_SYMBOLS,(.-.Lap_symbols)/8
.popsection

.text
# R14 is the reachable provider view. A successful pin belongs only
# to its current mapping lifetime. .Lmap_module invalidates this slot.
.Lap_seal:
    mov rax,[rip+.Lap_provider]
    test rax,rax
    jnz .Lap_same
    cmp qword ptr [r14+V5_COUNT-MODULE_VIEW],3
    jne .Lap_none
    push rbx
    push r12
    push r13
    sub rsp,32
    lea rbx,[r14+V5_REGIONS-MODULE_VIEW]
    lea r12,[rip+.Lap_images]
    mov r13d,3
.Lap_part:
    mov rsi,[rbx+VP_SIZE]
    cmp rsi,[r12]
    jne .Lap_mismatch
    mov rdi,[rbx+VP_MAP]
    mov rdx,rsp
    call mathlib_sha256
    lea rsi,[r12+8]
    mov rdi,rsp
    mov ecx,4
    repe cmpsq
    jne .Lap_mismatch
    add rbx,VP_WIDTH
    add r12,40
    dec r13d
    jnz .Lap_part
    mov [rip+.Lap_provider],r14
    mov eax,1
    jmp .Lap_unpin
.Lap_mismatch:
    xor eax,eax
.Lap_unpin:
    add rsp,32
    pop r13
    pop r12
    pop rbx
    ret
.Lap_same:
    cmp rax,r14
    sete al
    movzx eax,al
    ret
.Lap_none:
    xor eax,eax
    ret

# Private scalar results to the matching internal REQUIRE_AP_* caller.
# This is after ordinary import-closure lookup, including ambiguity checks.
# No expression or environment entry is published here.
.Lap_handler:
    mov rbp,rsp
    mov r14,[rbp+CALLEE_VIEW]
    cmp qword ptr [rbp+REQUIRE_RECORD],REQUIRE_AP_SYMBOL
    jne .Lap_def
    call .Lap_seal
    test eax,eax
    jz .Lref_fail
    mov rdx,[rbp+RESULT_RECORD]
    lea r8,[r14+V5_REGIONS-MODULE_VIEW]
    lea r9,[rip+.Lap_symbols]
    mov eax,AP_SYMBOLS
.Lap_find:
    mov ecx,[r9+rax*8-8]
    mov r10d,[r9+rax*8-4]
    add r10,[r8+rcx+VP_MAP]
    cmp rdx,r10
    je .Lref_owned
    dec eax
    jnz .Lap_find
    jmp .Lref_fail
.Lap_def:
    cmp qword ptr [rbp+RESULT_KIND],1
    jne .Lref_fail
    call .Ldefinition
    test rax,rax
    jz .Lref_fail
    cmp qword ptr [rbp+REQUIRE_RECORD],REQUIRE_AP_DOMAIN
    je .Lap_domain
    cmp qword ptr [rbp+REQUIRE_RECORD],REQUIRE_AP_VALUE
    jne .Lref_fail
    cmp qword ptr [rax+16],1
    jne .Lref_fail
    mov rdi,[rbp+RESULT_TYPE]
    mov esi,AP_DOMAIN
    mov edx,1
    call .Lap_data
    test eax,eax
    jz .Lref_fail
    mov rdi,[rbp+RESULT_PROOF]
    mov esi,AP_SYNTAX
    mov edx,AP_DATA_DEPTH
    call .Lap_data
    jmp .Lref_owned

# Validate a saved object before consuming any field. A scalar pointer,
# truncated object or an inexact header fails even inside shared syntax.
.macro ap_read input,tag,ptrs,bytes,fail
    mov rsi,\input
    mov rdi,r14
    mov edx,\bytes
    call mathlib_olean_object
    test rax,rax
    jz \fail
    cmp dword ptr [rax+4],((\tag)<<24)|((\ptrs)<<16)|(\bytes)
    jne \fail
.endm

# The ordinary safe definition must be exactly:
#   (A : Sort u) -> Lean.Syntax -> Sort u
#   fun (A : Sort u) (_ : Lean.Syntax) => A
# Validate the two Pi domains and two lambda domains independently.
.Lap_domain:
    ap_read [rax+16],1,2,24,.Lref_fail
    cmp qword ptr [rax+16],1
    jne .Lref_fail
    mov rbx,[rax+8]
    mov rdi,r14
    mov rsi,rbx
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lref_fail
    mov rdi,[rbp+RESULT_TYPE]
    mov r13d,7
    call .Lap_binders
    test rax,rax
    jz .Lref_fail
    mov rdi,rax
    call .Lap_sort
    test eax,eax
    jz .Lref_fail
    mov rdi,[rbp+RESULT_PROOF]
    mov r13d,6
    call .Lap_binders
    test rax,rax
    jz .Lref_fail
    ap_read rax,0,1,24,.Lref_fail
    cmp qword ptr [rax+8],3
    jne .Lref_fail
    mov eax,1
    jmp .Lref_owned

.Lap_binders:
    push r12
    mov r12,rdi
    call .Lap_binder
    test rax,rax
    jz .Lap_bind_done
    mov r12,[rax+24]
    mov rdi,[rax+16]
    call .Lap_sort
    test eax,eax
    jz .Lap_bind_done
    call .Lap_binder
    test rax,rax
    jz .Lap_bind_done
    mov r12,[rax+24]
    mov rdi,[rax+16]
    mov esi,AP_DOMAIN
    mov edx,1
    call .Lap_data
    test eax,eax
    jz .Lap_bind_done
    mov rax,r12
.Lap_bind_done:
    pop r12
    ret
.Lap_binder:
    sub rsp,8
    mov rdi,r14
    mov rsi,r12
    mov edx,41
    call mathlib_olean_object
    add rsp,8
    test rax,rax
    jz .Lap_none
    cmp word ptr [rax+4],41
    jne .Lap_none
    cmp byte ptr [rax+6],3
    jne .Lap_none
    cmp byte ptr [rax+7],r13b
    jne .Lap_none
    cmp byte ptr [rax+40],0
    jne .Lap_none
    ret
.Lap_sort:
    sub rsp,8
    ap_read rdi,3,1,24,.Lap_sort_bad
    ap_read [rax+8],4,1,24,.Lap_sort_bad
    cmp [rax+8],rbx
    sete al
    movzx eax,al
    add rsp,8
    ret
.Lap_sort_bad:
    add rsp,8
    jmp .Lap_none

# Check an element of a small closed grammar. The expected sort of
# syntax data is in ESI. RDI is the saved expression, EDX the depth.
# Bound application spines and visits separately. No assumptions about
# source-level spelling, pointer acyclicity or compiled tactics.
.macro ap_child n,what
    mov rdi,[rsp+8*(\n)]
    mov esi,\what
    lea edx,[r13-1]
    call .Lap_data
    test eax,eax
    jz .Lap_invalid
.endm
.Lap_data:
    test edx,edx
    jz .Lap_none
    push rbx
    push r12
    push r13
    sub rsp,80
    mov r13d,edx
    mov r12d,esi
    xor ebx,ebx
.Lap_spine:
    test r15d,r15d
    jz .Lap_invalid
    dec r15d
    mov rsi,rdi
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lap_invalid
    cmp dword ptr [rax+4],0x04020020
    je .Lap_head
    cmp dword ptr [rax+4],0x05020020
    jne .Lap_invalid
    cmp ebx,8
    jae .Lap_invalid
    mov rdi,[rax+8]
    mov rax,[rax+16]
    mov [rsp+rbx*8],rax
    inc ebx
    jmp .Lap_spine
.Lap_head:
    mov [rsp+64],rax
    mov rdi,rax
    xor esi,esi
    mov edx,REQUIRE_AP_SYMBOL
    call .Lreference
    test eax,eax
    jz .Lap_invalid
    mov rdx,[rsp+64]
    mov rdi,[rdx+16]
    cmp r12d,AP_EMPTY_LIST
    je .Lap_array
    cmp r12d,AP_ARRAY
    je .Lap_array
    cmp rdi,1
    jne .Lap_invalid
    cmp r12d,AP_DOMAIN
    je .Lap_is_domain
    cmp r12d,AP_INFO
    je .Lap_is_info
    cmp r12d,AP_NAME
    je .Lap_is_name
    cmp r12d,AP_PRERESOLVED
    je .Lap_preresolved
    cmp r12d,AP_SUBSTRING
    je .Lap_substring
    cmp r12d,AP_SYNTAX
    jne .Lap_invalid
    cmp eax,2                          # Syntax.missing
    je .Lap_exact
    cmp eax,5                          # mkAtom : String -> Syntax
    je .Lap_atom
    cmp eax,16                         # Syntax.atom
    je .Lap_info_atom
    cmp eax,17                         # Syntax.ident
    je .Lap_ident
    cmp eax,3                          # Syntax.node : SourceInfo -> Name -> Array Syntax -> Syntax
    jne .Lap_invalid
    cmp ebx,3
    jne .Lap_invalid
    ap_child 2,AP_INFO
    ap_child 1,AP_NAME
    ap_child 0,AP_ARRAY
    jmp .Lap_valid
.Lap_ident:
    cmp ebx,4
    jne .Lap_invalid
    ap_child 3,AP_INFO
    ap_child 2,AP_SUBSTRING
    ap_child 1,AP_NAME
    ap_child 0,AP_EMPTY_LIST
    jmp .Lap_valid
.Lap_substring:
    cmp eax,18                         # String.toRawSubstring
    jne .Lap_invalid
    jmp .Lap_atom
.Lap_preresolved:
    cmp eax,20                         # Lean.Syntax.Preresolved
    jne .Lap_invalid
    jmp .Lap_exact
.Lap_info_atom:
    cmp ebx,2
    jne .Lap_invalid
    ap_child 1,AP_INFO
    dec ebx
    jmp .Lap_strings
.Lap_is_domain:
    cmp eax,1                          # Syntax
    jne .Lap_invalid
    jmp .Lap_exact
.Lap_is_info:
    cmp eax,4                          # SourceInfo.none
    jne .Lap_invalid
.Lap_exact:
    test ebx,ebx
    jnz .Lap_invalid
    jmp .Lap_valid
.Lap_array:
    mov [rsp+72],eax
    ap_read rdi,1,2,24,.Lap_invalid
    cmp qword ptr [rax+8],1            # Array.{0} or List.{0} only
    jne .Lap_invalid
    cmp qword ptr [rax+16],1
    jne .Lap_invalid
    cmp r12d,AP_EMPTY_LIST
    jne .Lap_array_ops
    cmp dword ptr [rsp+72],19          # List.nil Syntax.Preresolved
    jne .Lap_invalid
    cmp ebx,1
    jne .Lap_invalid
    ap_child 0,AP_PRERESOLVED
    jmp .Lap_valid
.Lap_array_ops:
    mov r12d,[rsp+72]
    cmp r12d,6                         # empty
    je .Lap_empty
    cmp r12d,7                         # push
    jne .Lap_invalid
    cmp ebx,3
    jne .Lap_invalid
    ap_child 2,AP_DOMAIN
    ap_child 1,AP_ARRAY
    ap_child 0,AP_SYNTAX
    jmp .Lap_valid
.Lap_empty:
    cmp ebx,1
    jne .Lap_invalid
    ap_child 0,AP_DOMAIN
    jmp .Lap_valid
.Lap_atom:
    cmp ebx,1
    jne .Lap_invalid
    jmp .Lap_strings
.Lap_is_name:
    sub eax,7                          # Name.mkStr1 ... Name.mkStr8
    jbe .Lap_invalid
    cmp eax,ebx
    jne .Lap_invalid
.Lap_strings:
    dec ebx
    mov rdi,[rsp+rbx*8]
    call .Lap_string
    test eax,eax
    jz .Lap_invalid
    test ebx,ebx
    jnz .Lap_strings
.Lap_valid:
    mov eax,1
    jmp .Lap_leave
.Lap_invalid:
    xor eax,eax
.Lap_leave:
    add rsp,80
    pop r13
    pop r12
    pop rbx
    ret

# Expr.lit (Literal.strVal s). Accept only a compact, exactly sized
# UTF-8 string. Reject embedded zero, overlong encodings, surrogate
# code points, invalid continuation bytes and scalars above U+10FFFF.
.Lap_string:
    test r15d,r15d
    jz .Lap_none
    dec r15d
    sub rsp,8
    ap_read rdi,9,1,24,.Lap_str_bad
    ap_read [rax+8],1,1,16,.Lap_str_bad
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,33
    call mathlib_olean_object
    test rax,rax
    jz .Lap_str_bad
    cmp dword ptr [rax+4],0xf9000001
    jne .Lap_str_bad
    cmp rcx,33
    jb .Lap_str_bad
    mov r8,[rax+8]
    test r8,r8
    jz .Lap_str_bad
    cmp r8,4097
    ja .Lap_str_bad
    cmp [rax+16],r8
    jne .Lap_str_bad
    sub rcx,32
    cmp rcx,r8
    jb .Lap_str_bad
    mov r9,[rax+24]
    lea rsi,[rax+32]
    lea rdi,[rsi+r8-1]
    cmp byte ptr [rdi],0
    jne .Lap_str_bad
.Lap_utf:
    cmp rsi,rdi
    jae .Lap_utf_end
    sub r9,1
    jc .Lap_str_bad
    movzx eax,byte ptr [rsi]
    inc rsi
    test eax,eax
    jz .Lap_str_bad
    cmp eax,128
    jb .Lap_utf
    cmp eax,0xc2
    jb .Lap_str_bad
    cmp eax,0xf4
    ja .Lap_str_bad
    mov ecx,1
    cmp eax,0xe0
    jb .Lap_utf_more
    cmp rsi,rdi
    jae .Lap_str_bad
    movzx edx,byte ptr [rsi]
    mov ecx,2
    cmp eax,0xe0
    jne .Lap_no_e0
    cmp edx,0xa0
    jb .Lap_str_bad
.Lap_no_e0:
    cmp eax,0xed
    jne .Lap_no_ed
    cmp edx,0xa0
    jae .Lap_str_bad
.Lap_no_ed:
    cmp eax,0xf0
    jb .Lap_utf_more
    mov ecx,3
    jne .Lap_no_f0
    cmp edx,0x90
    jb .Lap_str_bad
.Lap_no_f0:
    cmp eax,0xf4
    jne .Lap_utf_more
    cmp edx,0x90
    jae .Lap_str_bad
.Lap_utf_more:
    cmp rsi,rdi
    jae .Lap_str_bad
    movzx edx,byte ptr [rsi]
    inc rsi
    and edx,0xc0
    cmp edx,0x80
    jne .Lap_str_bad
    dec ecx
    jnz .Lap_utf_more
    jmp .Lap_utf
.Lap_utf_end:
    xor eax,eax
    test r9,r9
    sete al
    add rsp,8
    ret
.Lap_str_bad:
    add rsp,8
    jmp .Lap_none

# RDI = mapped outer app, ESI = remaining depth. EDX is zero for
# "not our pattern", one if the exact autoParam head was recognized.
# ESI = -1 asks for the saved field domain (only for .Ler_fields).
# The constructor's own reifier still checks the full application.
# Keep the universe check explicit in the resulting owned expression:
#    ((fun (A : Sort u) => A) <domain>)
# Sending just <domain> to the core would lose that obligation.
.Lap_probe:
    push rbx
    push r12
    push r13
    sub rsp,48
    mov r12d,esi
    mov r13,rdi
    ap_read [r13+16],4,2,32,.Lap_other
    mov [rsp],rax
    ap_read [r13+8],5,2,32,.Lap_other
    mov rbx,rax
    ap_read [rbx+8],4,2,32,.Lap_other
    mov r13,rax
    ap_read [rax+8],1,2,32,.Lap_other
    cmp qword ptr [rax+8],1
    jne .Lap_other
    mov rsi,[r13+8]
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    cmp eax,9
    jne .Lap_other
    lea rsi,[rip+.Lname_space]
    lea rdi,[rip+.Lap_token]
    mov ecx,9
    repe cmpsb
    jne .Lap_other
    # A successful query must not overwrite the caller's diagnostic.
    mov rdx,[rbp+WHY_REASON]
    mov [rsp+16],rdx
    mov rdx,[rbp+WHY_NAME]
    mov [rsp+24],rdx
    mov rdx,[rbp+WHY_VIEW]
    mov [rsp+32],rdx
    why_set annotation
    mov rdx,[r13+8]
    mov [rbp+WHY_NAME],rdx
    mov [rbp+WHY_VIEW],r14
    cmp r12d,3
    jb .Lap_denied
    cmp r15d,16
    jb .Lap_denied
    sub r15d,16
    ap_read [r13+16],1,2,24,.Lap_denied
    cmp qword ptr [rax+16],1
    jne .Lap_denied
    mov rdx,[rax+8]
    mov [rsp+8],rdx
    mov rdi,r13
    xor esi,esi
    mov edx,REQUIRE_AP_DOMAIN
    call .Lreference
    test eax,eax
    jz .Lap_denied
    why_set syntax
    mov rdi,[rsp]
    mov rdx,[rdi+8]
    mov [rbp+WHY_NAME],rdx
    cmp qword ptr [rdi+16],1
    jne .Lap_denied
    xor esi,esi
    mov edx,REQUIRE_AP_VALUE
    call .Lreference
    test eax,eax
    jz .Lap_denied
    why_set annotation
    mov rdx,[r13+8]
    mov [rbp+WHY_NAME],rdx
    mov rdi,[rsp+8]
    lea esi,[r12-2]
    cmp r12d,-1
    jne .Lap_level
    mov esi,128
.Lap_level:
    call .Llevel
    test rax,rax
    jz .Lap_denied
    cmp r12d,-1
    jne .Lap_decode
    mov rdi,rax
    call lean_dec
    mov rax,[rbx+16]
    jmp .Lap_success
.Lap_decode:
    mov r13,rax
    mov rdi,[rbx+16]
    lea esi,[r12-1]
    call .Lexpression
    test rax,rax
    jz .Lap_drop
    mov rbx,rax
    mov rdi,r13
    call lean_expr_mk_sort
    mov r13,rax
    mov edi,1
    call lean_expr_mk_bvar
    mov rdx,rax
    mov rsi,r13
    mov edi,1
    xor ecx,ecx
    call lean_expr_mk_lambda
    mov rdi,rax
    mov rsi,rbx
    call lean_expr_mk_app
.Lap_success:
    mov rdx,[rsp+16]
    mov [rbp+WHY_REASON],rdx
    mov rdx,[rsp+24]
    mov [rbp+WHY_NAME],rdx
    mov rdx,[rsp+32]
    mov [rbp+WHY_VIEW],rdx
    mov edx,1
    jmp .Lap_return
.Lap_drop:
    mov rdi,r13
    call lean_dec
.Lap_denied:
    xor eax,eax
    mov edx,1
    jmp .Lap_return
.Lap_other:
    xor eax,eax
    xor edx,edx
.Lap_return:
    add rsp,48
    pop r13
    pop r12
    pop rbx
    ret
