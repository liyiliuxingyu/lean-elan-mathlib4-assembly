# SPDX-License-Identifier: Apache-2.0
# Optional v5 diagnostics. Store a static reason and a borrowed (view, Name)
# pair in the active verification frame. No Expr or Level is retained.
# Accept --explain before the ordinary arguments. Keep the stack aligned
# and the original environment intact, on Linux and the Win64 adapter.
.macro why_set reason,base=rbp
.ifdef CACHE_V5
    lea r11,[rip+.Lwhy_\reason]
    mov [\base+WHY_REASON],r11
.endif
.endm

.macro why_root_phase phase
.ifdef CACHE_V5
    cmp qword ptr [rbp+PARENT],0
    jne .Lwhy_child\@
    lea r11,[rip+.Lwhy_\phase]
    mov [rip+.Lwhy_phase],r11
.Lwhy_child\@:
.endif
.endm

.ifdef CACHE_V5
.equ WHY_REASON,1152
.equ WHY_NAME,1160
.equ WHY_VIEW,1168
.if WHY_VIEW+8 > FRAME_SIZE || REQUIRE_RECORD+8 > WHY_REASON
.error "invalid diagnostic frame"
.endif
.pushsection .rodata
.Lwhy_option: .asciz "--explain"
.Lpx_option: .asciz "--with-propext"
.Lwhy_issue: .asciz "issue"
.Lwhy_type: .asciz "type"
.Lwhy_body: .asciz "proof"
.Lwhy_header: .asciz "header"
.Lwhy_declaration: .asciz "declaration"
.Lwhy_expression: .asciz "expression"
.Lwhy_literal: .asciz "literal"
.Lwhy_metadata: .asciz "metadata"
.Lwhy_resolution: .asciz "resolution"
.Lwhy_unresolved: .asciz "unresolved"
.Lwhy_ambiguous: .asciz "ambiguous"
.Lwhy_axiom: .asciz "axiom"
.Lwhy_opaque: .asciz "opaque"
.Lwhy_quotient: .asciz "quotient"
.Lwhy_inductive: .asciz "inductive"
.Lwhy_constructor: .asciz "constructor"
.Lwhy_recursor: .asciz "recursor"
.Lwhy_arguments: .asciz "arguments"
.Lwhy_circular: .asciz "circular"
.Lwhy_chain: .asciz "reference-limit"
.Lwhy_terms: .asciz "expression-limit"
.Lwhy_visits: .asciz "kernel-limit"
.Lwhy_kernel: .asciz "kernel"
.Lwhy_environment: .asciz "environment-limit"
.balign 4
.Lwhy_kinds:
    .long .Lwhy_axiom-.Lwhy_kinds, .Lwhy_declaration-.Lwhy_kinds
    .long .Lwhy_declaration-.Lwhy_kinds, .Lwhy_opaque-.Lwhy_kinds
    .long .Lwhy_quotient-.Lwhy_kinds, .Lwhy_inductive-.Lwhy_kinds
    .long .Lwhy_constructor-.Lwhy_kinds, .Lwhy_recursor-.Lwhy_kinds
.popsection
.pushsection .bss
.balign 8
.Lwhy_offset: .skip 8
.Lwhy_phase: .skip 8
.Lpx_enabled: .skip 8
.popsection
.macro why_flag
    cmp qword ptr [rsp],2
    jb .Lwhy_no_arg\@
    mov rsi,[rsp+16]
    lea rdi,[rip+.Lwhy_option]
    mov ecx,10
    repe cmpsb
    je .Lwhy_found\@
    mov rsi,[rsp+16]
    lea rdi,[rip+.Lpx_option]
    mov ecx,15
    repe cmpsb
    jne .Lwhy_no_arg\@
    mov byte ptr [rip+.Lpx_enabled],1
.Lwhy_found\@:
    mov qword ptr [rip+.Lwhy_offset],8
    dec qword ptr [rsp]
    mov rcx,[rsp]                    # remaining arguments plus the terminating NULL
    lea rsi,[rsp+24]
    lea rdi,[rsp+16]
    rep movsq
.Lwhy_no_arg\@:
.endm

# A reference lookup returns additional diagnostic registers on failure.
# Only failed expression edges copy them into the current frame. Attempts
# inside a speculative schema matcher cannot replace a later explanation.
.macro why_reference_failed
.ifdef CACHE_V5
    test rax,rax
    jnz .Lwhy_good\@
    mov [rbp+WHY_REASON],r8
    mov [rbp+WHY_NAME],r9
    mov [rbp+WHY_VIEW],r10
    jmp .Lfailure
.Lwhy_good\@:
.endif
.endm

# Capture the kind of declaration at which validation stopped. Even a
# supported shape can fail a size, arity, level or safety check.
.macro why_kind
    cmp rax,7
    ja .Lwhy_unknown\@
    lea r11,[rip+.Lwhy_kinds]
    movsxd r8,dword ptr [r11+rax*4]
    add r11,r8
    mov [rsp+WHY_REASON],r11
.Lwhy_unknown\@:
.endm
.else
.macro why_reference_failed
.endm
.endif
