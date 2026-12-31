# SPDX-License-Identifier: Apache-2.0
# Verify a single closed proof and its reachable theorem dependencies directly from Lean 4.19's
# compacted representation. No cached pointer or Expr.Data is trusted by
# the native kernel: reify every supported constructor into owned objects.
.intel_syntax noprefix
.include "olean_layout.inc"
.include "lean4/record-layout.inc"
.ifdef STRUCTURE_CHECK
.include "lean4/structure-layout.inc"
.endif
.bss
.balign 8
.equ MAX_EXPLICIT,32
.ifdef CACHE_V5
.equ MAX_MODULES,16384
.else
.equ MAX_MODULES,1024
.endif
.equ MODULE_IMAGE,0
.equ MODULE_VIEW,16
.equ MODULE_PATH,80
.equ MODULE_PATH_LEN,336
.equ MODULE_BYTES,512
.Lmodules: .skip MAX_MODULES*MODULE_BYTES
.Lnmodules: .skip 8
# rbp points to the current declaration. Its first 32 bytes are an
# olean reader result. The level arguments are owned by the caller frame
# during the reference check. Parameter IDs are serialized Name pointers.
.equ PARENT,RESULT_BYTES
.equ MODULE,40
.equ CALLEE_VIEW,48
.equ CANDIDATE,56
.equ ARITY,64
.equ SPECIALIZE,72
.equ NARGS,80
.equ PARAMS,88
.equ ARGS,PARAMS+64*8
.equ TEMP_RESULT,ARGS+64*8
.equ REQUIRE_RECORD,TEMP_RESULT+RESULT_BYTES
.equ REQUIRE_DATA,3               # only a checked inductive, never a projection or definition
.equ REQUIRE_CTOR,5               # only an actual constructor of a verified type
.equ REQUIRE_IDENTITY,4           # check the body of a transparent parameter annotation
.ifdef CACHE_V5
.equ FRAME_SIZE,1184
.ifdef STRUCTURE_DEFAULT
.ifndef STRUCTURE_ELIM
.error "default annotations require checked eliminators"
.endif
# Keep internal scalar queries distinct from all expression providers.
.equ REQUIRE_AP_DOMAIN,32
.equ REQUIRE_AP_VALUE,33
.equ REQUIRE_AP_SYMBOL,34
.endif
.else
.equ FRAME_SIZE,1152
.endif
.include "cache-explain.inc"
.if REQUIRE_RECORD+8 > FRAME_SIZE
.error "reference frame overflow"
.endif
.equ MAX_ENV,512
.Lrecords: .skip 8+REC_LIMIT*REC_BYTES
.ifdef STRUCTURE_CHECK
.ifndef SHARE_EXPR
.error "structure checks require expression sharing"
.endif
.ifndef CACHE_V5
.error "structure checks require v5"
.endif
.Lst_count: .skip 8
.Lst_items: .skip ST_CAP*ST_SIZE
.Lst_busy: .skip 8
.endif
.Lbranches: .skip 8+BR_LIMIT*BR_BYTES
.ifdef CACHE_V5
.Llit_cache: .skip 8*16               # origin view and validated Nat per slot
.endif
.Lchecking_field: .skip 8
.Lfamilies: .skip 8+IX_LIMIT*IX_BYTES
.Lrules: .skip 8+J_LIMIT*J_BYTES
.Lroot: .skip FRAME_SIZE
.Lnenv: .skip 8
.Lenv: .skip MAX_ENV*16
.include "cache-resolve.inc"
.Lscans: .skip 8
.Lname_space: .skip 4096
.text
.globl _start
_start:
.ifdef CACHE_V5
    cld
    why_flag
    cmp qword ptr [rsp],2
    je .Lcb_stream_args
    cmp qword ptr [rsp],3
    jne .Lcb_regular
    mov rsi,[rsp+16]
    lea rdi,[rip+.Lcb_library]
    mov ecx,10
    repe cmpsb
    je .Lcb_library_args
    mov rsi,[rsp+16]
    lea rdi,[rip+.Lpack_flag]
    mov ecx,15
    repe cmpsb
    jne .Lcb_regular
    cmp qword ptr [rip+.Lwhy_offset],0
    jne .Lusage
    mov byte ptr [rip+.Lpack_mode],2
    jmp .Lcb_library_args
.Lcb_regular:
.endif
    cmp qword ptr [rsp],3
    jb .Lusage
    cmp qword ptr [rsp],MAX_EXPLICIT+2
    ja .Lusage
    lea r12,[rip+.Lmodules]
    mov rdi,[rsp+16]
    mov rsi,r12
    call .Lmap_module
    test eax,eax
    jnz .Lbad
    mov qword ptr [rip+.Lnmodules],1
    cmp qword ptr [rsp],4
    jne .Lexplicit
    mov rdi,[rsp+32]
    lea rsi,[rip+.Lpath_flag]
    mov ecx,12
    repe cmpsb
    jne .Lexplicit
    lea rdi,[rsp+48]                  # envp follows four argv entries and NULL
.ifdef CACHE_V5
    add rdi,[rip+.Lwhy_offset]
.endif
    call .Lget_path
    jmp .Lmodules_ready
.Lexplicit:
    mov rbx,3
.Lmodule_arg:
    cmp rbx,[rsp]
    jae .Lmodules_ready
    mov rdi,[rsp+rbx*8+8]
    mov rsi,[rip+.Lnmodules]
    shl rsi,9
    add rsi,r12
    call .Lmodule_spec
    test rax,rax
    jz .Lusage
    mov rdi,rax
    mov rsi,[rip+.Lnmodules]
    shl rsi,9
    add rsi,r12
    call .Lmap_module
    test eax,eax
    jnz .Lbad
    inc qword ptr [rip+.Lnmodules]
    inc rbx
    jmp .Lmodule_arg
.Lmodules_ready:
    call .Lvalidate_graph
    test eax,eax
    jnz .Lbad
.ifdef CACHE_V5
    cmp byte ptr [rip+.Lcb_mode],2
    je .Lcb_group
    cmp byte ptr [rip+.Lcb_mode],4
    je .Lcb_prepare
    mov rsi,[rsp+24]
    lea rdi,[rip+.Lcb_closure]
    mov ecx,10
    repe cmpsb
    jne .Lmaybe_all
    cmp qword ptr [rip+.Lauto_path],0
    je .Lusage
    mov byte ptr [rip+.Lcb_mode],3
    mov rax,[rip+.Lnmodules]
    mov [rip+.Lcb_requested],rax
.Lcb_prepare:
    cmp byte ptr [rip+.Lpack_mode],2
    je .Lpack_write_graph
    cmp byte ptr [rip+.Lpack_mode],1
    jne .Lcb_validated
    call .Lpack_check_closure
.Lcb_validated:
    call .Lcx_prepare
    jmp .Lcb_group
.Lmaybe_all:
    mov rsi,[rsp+24]
    lea rdi,[rip+.Lcb_all]
    mov ecx,6
    repe cmpsb
    jne .Lcb_single
    mov byte ptr [rip+.Lcb_mode],1
    call .Lcx_prepare
    jmp .Lcb_group
.Lcb_single:
.endif
    lea r14,[r12+MODULE_VIEW]
.Llookup:
    mov rdi,r14
    mov rsi,[rsp+24]
    lea rbp,[rip+.Lroot]
    mov rdx,rbp
    call mathlib_olean_lookup
    test eax,eax
    js .Lbad
    jz .Lmissing
.ifdef CACHE_V5
    # A named query must resolve the same imported declarations as --all.
    # Build the graph index only after the requested root has been found.
    # Single-module checks and unavailable indexes use the linear fallback.
    call .Lcx_prepare
.endif
.Lverify_one:
.ifdef STRUCTURE_CHECK
    mov byte ptr [rip+.Ldc_local],0
.Ldc_attempt:
.endif
.ifdef CACHE_V5
    mov qword ptr [rip+.Lpx_symbol],0
.endif
    mov qword ptr [rbp+PARENT],0
.ifdef CACHE_V5
    mov qword ptr [rip+.Lrigid_count],0
    lea rax,[rip+.Lwhy_header]
    mov [rip+.Lwhy_phase],rax
    mov qword ptr [rbp+WHY_NAME],0
    mov rax,[rip+.Lcb_current]
    mov [rbp+MODULE],rax
.else
    mov qword ptr [rbp+MODULE],0
.endif
    mov [rbp+CALLEE_VIEW],r14
    mov r15d,65536                  # shared by root, dependencies and levels
    mov qword ptr [rip+.Lscans],16777216
    call .Lverify
    mov ebx,edx
    test rax,rax
    jz .Lcleanup
    mov rdi,rax
    call lean_dec
.Lcleanup:
.ifdef STRUCTURE_CHECK
    call .Ldc_clear
    call .Lst_reset
.endif
    lea r12,[rip+.Lenv]
.Lpop:
    mov rax,[rip+.Lnenv]
    test rax,rax
    jz .Lclean
    dec rax
    mov [rip+.Lnenv],rax
    shl rax,4
    lea r13,[r12+rax]
    mov rdi,[r13]
    call lean_dec
    mov rdi,[r13+8]
    call lean_dec
    jmp .Lpop
.Lclean:
    call asm_live_objects
    test rax,rax
    jnz .Linternal
.ifdef STRUCTURE_CHECK
    # A completed declaration may change the order of the numbered
    # globals. That affects cache hits inside the bounded kernel. On an
    # inconclusive kernel budget only, retry once using parent-local
    # sharing. Neither rejection nor a missing rule triggers this path.
    # All owned objects have been released, including the first witness
    # of propext. Keep only the root's original olean reader result.
    cmp ebx,1
    jne .Ldc_finished
    lea rax,[rip+.Lwhy_visits]
    cmp [rbp+WHY_REASON],rax
    jne .Ldc_finished
    cmp byte ptr [rip+.Ldc_local],0
    jne .Ldc_finished
    mov byte ptr [rip+.Ldc_local],1
    movdqu xmm0,[rbp]
    movdqu xmm1,[rbp+16]
    lea rdi,[rip+.Lrecords]
    mov ecx,(.Lscans-.Lrecords)/8
    xor eax,eax
    rep stosq
    movdqu [rbp],xmm0
    movdqu [rbp+16],xmm1
    jmp .Ldc_attempt
.Ldc_finished:
.endif
.ifdef CACHE_V5
    cmp byte ptr [rip+.Lcb_mode],0
    jne .Lcb_result
    test ebx,ebx
    jnz .Lpx_no_single
    cmp qword ptr [rip+.Lpx_symbol],0
    jne .Lpx_named
.Lpx_no_single:
    cmp qword ptr [rip+.Lwhy_offset],0
    je .Lplain_single
    test ebx,ebx
    jz .Lplain_single
    call .Lwhy_single
.Lplain_single:
.endif
    cmp ebx,1
    je .Lunknown
    cmp ebx,2
    je .Lrejected
    xor edi,edi
    jmp .Lexit

.ifdef CACHE_V5
.include "cache-v5.inc"
.include "cache-batch.inc"
.else
# Map one raw .olean or one-module .ltar into a module entry.
# RDI = file, RSI = entry. EAX = 0 on success.
.Lmap_module:
    push rbx
    mov rbx,rsi
    lea rsi,[rbx+MODULE_IMAGE]
    lea rdx,[rbx+MODULE_IMAGE+8]
    call mathlib_ltar_map
    test eax,eax
    jnz .Lmap_done
    mov rdi,[rbx+MODULE_IMAGE]
    mov rsi,[rbx+MODULE_IMAGE+8]
    lea rdx,[rbx+MODULE_VIEW]
    cmp dword ptr [rdi],0x61656c6f
    jne .Lmap_archive
    call mathlib_olean_parse
    cmp eax,1
    sete al
    movzx eax,al
    xor eax,1
    jmp .Lmap_done
.Lmap_archive:
    call mathlib_ltar_open_view
.Lmap_done:
    pop rbx
    ret
.endif

# Parse NAME=FILE. Store NAME as the exact import path NAME.olean, with
# namespace dots changed to slashes. ASCII identifiers and UTF-8 bytes are
# accepted; empty components, path syntax and duplicate logical names fail.
# RDI = argument, RSI = new module entry. RAX = FILE or zero.
.Lmodule_spec:
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r12,rsi
    lea r13,[rsi+MODULE_PATH]
    mov r14,r13
    xor ebx,ebx
.Lspec_byte:
    movzx eax,byte ptr [rdi]
.ifdef CACHE_V5
    cmp byte ptr [rip+.Lcb_mode],4
    jne .Lspec_mapping
    cmp al,'='
    je .Lspec_fail
    test al,al
    jz .Lspec_equal
.Lspec_mapping:
.endif
    test al,al
    jz .Lspec_fail
    cmp al,'='
    je .Lspec_equal
    cmp r13,r14
    jne .Lspec_not_first
    cmp al,'.'
    je .Lspec_fail
.Lspec_not_first:
    cmp al,'.'
    jne .Lspec_char
    cmp byte ptr [r13-1],'/'
    je .Lspec_fail
    mov al,'/'
    jmp .Lspec_store
.Lspec_char:
    cmp al,'/'
    je .Lspec_fail
    cmp al,0x80
    jae .Lspec_store
    cmp al,'A'
    jb .Lspec_ascii_tail
    cmp al,'Z'
    jbe .Lspec_store
    cmp al,'a'
    jb .Lspec_ascii_tail
    cmp al,'z'
    jbe .Lspec_store
.Lspec_ascii_tail:
    cmp al,'0'
    jb .Lspec_quote
    cmp al,'9'
    jbe .Lspec_store
.Lspec_quote:
    cmp al,'_'
    je .Lspec_store
    cmp al,0x27
    jne .Lspec_fail
.Lspec_store:
    cmp ebx,248
    jae .Lspec_fail
    mov [r13],al
    inc r13
    inc ebx
    inc rdi
    jmp .Lspec_byte
.Lspec_equal:
    test ebx,ebx
    jz .Lspec_fail
    cmp byte ptr [r13-1],'/'
    je .Lspec_fail
.ifdef CACHE_V5
    cmp byte ptr [rip+.Lcb_mode],4
    mov r15,r14                       # library mode resolves this logical path
    je .Lspec_suffix
.endif
    cmp byte ptr [rdi+1],0
    je .Lspec_fail
    lea r15,[rdi+1]
.Lspec_suffix:
    mov dword ptr [r13],0x656c6f2e
    mov word ptr [r13+4],0x6e61
    mov byte ptr [r13+6],0
    add ebx,6
    mov [r12+MODULE_PATH_LEN],rbx
    xor r8d,r8d                       # slot zero has a path only in library mode
.Lspec_duplicate:
    cmp r8,[rip+.Lnmodules]
    jae .Lspec_ok
    mov rax,r8
    shl rax,9
    lea r9,[rip+.Lmodules]
    add r9,rax
    cmp [r9+MODULE_PATH_LEN],rbx
    jne .Lspec_next
    lea rsi,[r9+MODULE_PATH]
    lea rdi,[r12+MODULE_PATH]
    mov rcx,rbx
    repe cmpsb
    je .Lspec_fail
.Lspec_next:
    inc r8
    jmp .Lspec_duplicate
.Lspec_ok:
    mov rax,r15
    jmp .Lspec_return
.Lspec_fail:
    xor eax,eax
.Lspec_return:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret

# Formatted names escape controls, literal quotation marks and backslashes
# as \xHH. The query parser accepts literal text and cannot invert these
# escapes. Never let an escaped component bind to a different identifier in
# another module, including on hash collisions or the linear fallback.
# Same-view pointer lookup still handles every checked name.
.macro external_name allowed,fail
    lea rdi,[rip+.Lname_space]
    mov ecx,\allowed
    mov al,92
    repne scasb
    je \fail
.endm
.include "cache-path.inc"
.ifdef CACHE_V5
.include "cache-library-io.inc"
.include "cache-names.inc"
.endif

# All published entries own both objects until process cleanup. A reference
# can become visible only after checking its closed type and proof.
.Lcheck:
    lea rdx,[rip+.Lenv]
    mov rcx,[rip+.Lnenv]
    lea r8,[rip+.Lrecords]
    lea r9,[rip+.Lrules]
    lea r10,[rip+.Lfamilies]
    jmp asm_core_check_numbered

# A theorem produces an owned type. An ordinary definition produces its
# already checked closed body for delta expansion. Root queries stay theorems.
# EDX = 0 success, 1 unsupported, 2 rejected. Caller saves rbx/r12/r13.
.ifdef CACHE_V5
.ifdef SHARE_EXPR
.include "cache-sharing.inc"
.endif
.include "cache-local.inc"
.endif
.Lverify:
.ifdef CACHE_V5
    jmp .Llc_enter
.Lverify_fresh:
.endif
    sub rsp,8
    why_set declaration
    cmp qword ptr [rbp+RESULT_KIND],2
    je .Lverify_theorem
    cmp qword ptr [rbp+RESULT_KIND],1
    jne .Lunsupported
    cmp qword ptr [rbp+PARENT],0
    je .Lunsupported
    call .Ldefinition
    test rax,rax
    jz .Lunsupported
    jmp .Lparameters
.Lverify_theorem:
    # Resolve the declared universe parameter list. Compacted pointer
    # identity names a rigid parameter within this one module only.
    mov rax,[rbp+RESULT_RECORD]
    add rax,[r14+VIEW_MAPPING]
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
.Lparameters:
    mov rsi,[rax+16]
    lea r12,[rbp+PARAMS]
    xor ebx,ebx
.Llist:
    cmp rsi,1
    je .Llisted
    cmp ebx,64
    jae .Lunsupported
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    cmp word ptr [rax+6],0x0102
    jne .Lbad
    mov r13,[rax+16]
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lbad
    cmp byte ptr [rax+6],2
    jne .Lbad
    movzx ecx,byte ptr [rax+7]
    dec ecx
    cmp ecx,1
    ja .Lbad
    xor ecx,ecx
.Ldup:
    cmp ecx,ebx
    je .Ladd_param
    cmp [r12+rcx*8],rsi
    je .Lbad
    inc ecx
    jmp .Ldup
.Ladd_param:
    mov [r12+rbx*8],rsi
    inc ebx
    mov rsi,r13
    jmp .Llist
.Llisted:
    mov [rbp+ARITY],rbx
    cmp qword ptr [rbp+PARENT],0
    je .Lpair
    cmp [rbp+NARGS],rbx
    jne .Lunsupported
.Lpair:
    why_root_phase type
    why_set expression
    mov rdi,[rbp+RESULT_TYPE]
    add rdi,[r14+VIEW_BASE]
    jc .Lbad
    mov esi,256
    call .Lexpression
    test rax,rax
    jz .Lunsupported
    mov r12,rax
    cmp qword ptr [rbp+RESULT_KIND],1
    je .Lverify_body                     # core checks the declared type too
    mov edi,1
    call lean_expr_mk_sort             # the declared theorem type must be in Prop
    mov r13,rax
    mov rdi,r12
    mov rsi,rax
    call .Lcheck
    mov ebx,eax
    mov rdi,r13
    call lean_dec
    cmp ebx,1
    jne .Lreject_type
.Lverify_body:
    why_root_phase body
    why_set expression
    mov rdi,[rbp+RESULT_PROOF]
    add rdi,[r14+VIEW_BASE]
    jc .Lbad
    mov esi,256
    call .Lexpression
    test rax,rax
    jz .Lunsupported_proof
    mov r13,rax
    mov rdi,rax
    mov rsi,r12
    call .Lcheck
    mov ebx,eax
    cmp eax,1
    jne .Ldrop_proof
    cmp qword ptr [rbp+RESULT_KIND],1
    jne .Ldrop_proof
    xchg r12,r13                       # expand only the fully checked body
.Ldrop_proof:
    mov rdi,r13
    call lean_dec
    cmp ebx,1
    jne .Lreject_type
    mov rax,r12
    xor edx,edx
    add rsp,8
    ret
.Lreject_type:
    why_set visits
    cmp ebx,-1                        # a spent visit budget cannot refute a proof
    je .Lunsupported_proof
    why_set kernel
    mov rdi,r12
    call lean_dec
    xor eax,eax
    mov edx,2
    add rsp,8
    ret
.Lunsupported_proof:
    mov rdi,r12
    call lean_dec
.Lunsupported:
    xor eax,eax
    mov edx,1
    add rsp,8
    ret

# Resolve a constant locally by compacted Name identity or in reachable
# modules by its validated full name. ModuleData arrays are hash-ordered,
# so check the active declaration path instead of comparing ordinals.
# RDI = checked const node, ESI = remaining depth for the argument levels.
.Lreference:
    xor r8d,r8d
.Lreference_level:                     # R8 = prevalidated level for a field template
    push rbx
    push r12
    push r13
    push rbp
    push r14
    sub rsp,FRAME_SIZE
    mov [rsp+PARENT],rbp
    mov rax,[rbp+MODULE]
    mov [rsp+MODULE],rax
    mov [rsp+CALLEE_VIEW],r14
    mov qword ptr [rsp+NARGS],0
    mov qword ptr [rsp+SPECIALIZE],0
    mov [rsp+REQUIRE_RECORD],rdx
    mov r13,[rdi+16]
    test r8,r8
    jz .Lref_normal
    mov [rsp+ARGS],r8
    mov qword ptr [rsp+NARGS],1
    mov rbx,rdi
    mov rdi,r8
    call lean_inc
    mov rdi,rbx
    mov r13d,1
    xor esi,esi
    jmp .Lconst_levels
.Lref_normal:
    test edx,edx
    jz .Lconst_levels
    mov r13d,1                          # a projection stores no universes
.Lconst_levels:
    mov r12d,esi
    # Check the entire compacted Name chain, including prefix and string
    # bounds. Pointer equality alone cannot validate a forged common name.
    mov rbx,[rdi+8]
.ifdef CACHE_V5
    why_set resolution,rsp
    mov [rsp+WHY_NAME],rbx
    mov [rsp+WHY_VIEW],r14
.endif
    cmp rbx,1
    je .Lref_fail
    resolution_probe rbx,.Lref_search
    resolution_copy rsp,r9
    mov rax,[r9+RES_MODULE]
    mov [rsp+MODULE],rax
    mov rax,[r9+RES_VIEW]
    mov [rsp+CALLEE_VIEW],rax
    jmp .Lrecord_ready
.Lref_search:
    mov rdi,r14
    mov rsi,rbx
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lref_fail
.ifdef CACHE_V5
    cmp qword ptr [rip+.Lcx_heads],0
    je .Lref_linear
    mov rsi,rbx
    mov rdx,rsp
    mov ecx,1
    call .Lcx_find
    test eax,eax
    jnz .Lref_provider
    # R11 distinguishes a complete miss from a failed or ambiguous scan.
    mov [rsp+WHY_REASON],r11
    jmp .Lref_fail
.Lref_provider:
    dec eax
    mov [rsp+MODULE],rax
    shl rax,9
    lea rdx,[rip+.Lmodules+MODULE_VIEW]
    add rax,rdx
    mov [rsp+CALLEE_VIEW],rax
    jmp .Lref_remember
.Lref_linear:
.endif
    mov [rsp+CANDIDATE],eax
    mov rdx,rbx
    mov r8,[r14+VIEW_NAMES]
    mov rcx,[r14+VIEW_COUNT]
    charge_scan .Lref_fail
    mov rsi,-1
.Lscan:
    test rcx,rcx
    jz .Lscanned
    dec rcx
    cmp [r8+rcx*8],rdx
    jne .Lscan
    cmp rsi,-1
    jne .Lref_fail
    mov rsi,rcx
    jmp .Lscan
.Lscanned:
    cmp rsi,-1
    jne .Llocal_record
    external_name [rsp+CANDIDATE],.Lref_fail
    # Pointer identity is module-local. For imported declarations use the
    # formatted full name, but only in modules reachable through ordinary
    # imports from the current module. A supplied but unimported image cannot
    # inject a declaration into the environment.
    mov qword ptr [rsp+CALLEE_VIEW],0
    mov qword ptr [rsp+CANDIDATE],0
.Lcross_scan:
    mov rax,[rsp+CANDIDATE]
    cmp rax,[rip+.Lnmodules]
    jae .Lcross_done
    cmp rax,[rbp+MODULE]
    je .Lcross_next
    mov rdi,[rbp+MODULE]
    mov rsi,rax
    call .Lreachable
    test eax,eax
    js .Lref_fail
    jz .Lcross_next
    mov rax,[rsp+CANDIDATE]
    shl rax,9
    lea rdi,[rip+.Lmodules+MODULE_VIEW]
    add rdi,rax
    mov rcx,[rdi+VIEW_COUNT]
    charge_scan .Lref_fail
    lea rsi,[rip+.Lname_space]
    lea rdx,[rsp+TEMP_RESULT]
    call mathlib_olean_lookup
    test eax,eax
    js .Lref_fail
    jz .Lcross_next
    cmp qword ptr [rsp+CALLEE_VIEW],0
.ifdef CACHE_V5
    jne .Lref_ambiguous               # duplicate declaration in the import graph
.else
    jne .Lref_fail
.endif
    mov rax,[rsp+TEMP_RESULT]
    mov [rsp+RESULT_KIND],rax
    mov rax,[rsp+TEMP_RESULT+8]
    mov [rsp+RESULT_RECORD],rax
    mov rax,[rsp+TEMP_RESULT+16]
    mov [rsp+RESULT_TYPE],rax
    mov rax,[rsp+TEMP_RESULT+24]
    mov [rsp+RESULT_PROOF],rax
    mov rax,[rsp+CANDIDATE]
    mov [rsp+MODULE],rax
    mov rax,[rsp+CANDIDATE]
    shl rax,9
    lea rdx,[rip+.Lmodules+MODULE_VIEW]
    add rax,rdx
    mov [rsp+CALLEE_VIEW],rax
.Lcross_next:
    inc qword ptr [rsp+CANDIDATE]
    jmp .Lcross_scan
.Lcross_done:
    cmp qword ptr [rsp+CALLEE_VIEW],0
.ifdef CACHE_V5
    jne .Lref_remember
    why_set unresolved,rsp
    jmp .Lref_fail
.Lref_ambiguous:
    why_set ambiguous,rsp
    jmp .Lref_fail
.else
    je .Lref_fail
    jmp .Lref_remember
.endif

.Llocal_record:
    mov rdi,r14
    mov rdx,rsp
    call mathlib_olean_record
    cmp eax,1
    jne .Lref_fail
.Lref_remember:
    mov rdx,[rsp+MODULE]
    mov rcx,[rsp+CALLEE_VIEW]
    resolution_store rbx,rdx,rcx
.Lrecord_ready:
.ifdef STRUCTURE_DEFAULT
    mov r10,[rsp+REQUIRE_RECORD]
    sub r10,REQUIRE_AP_DOMAIN
    cmp r10,REQUIRE_AP_SYMBOL-REQUIRE_AP_DOMAIN
    jbe .Lap_handler
.endif
    mov rax,[rsp+RESULT_KIND]
.ifdef CACHE_V5
    why_kind
.endif
    cmp qword ptr [rsp+REQUIRE_RECORD],REQUIRE_IDENTITY
    je .Ldual_identity
    cmp qword ptr [rsp+REQUIRE_RECORD],REQUIRE_CTOR
    jne 1f
    cmp rax,6
    jne .Lref_fail
    mov qword ptr [rsp+REQUIRE_RECORD],0
    jmp .Lref_record
1:
    cmp rax,5
    je .Lref_record
    cmp qword ptr [rsp+REQUIRE_RECORD],0
    jne .Lref_fail
.ifdef CACHE_V5
    test rax,rax
    jz .Lpx_request
.endif
    cmp rax,6
    je .Lref_record
    cmp rax,7
    je .Larg
    cmp rax,1
    je .Lref_checked_value
    cmp rax,2
    jne .Lref_fail
.Lref_checked_value:
    mov rax,[rsp+RESULT_RECORD]
    mov rdx,rbp
    mov ecx,32
.Lancestor:
    why_set chain,rsp
    dec ecx
    jz .Lref_fail
    cmp rax,[rdx+RESULT_RECORD]
    jne .Lnext_ancestor
    mov r8,[rsp+MODULE]
    cmp r8,[rdx+MODULE]
    why_set circular,rsp
    je .Lref_fail
.Lnext_ancestor:
    mov rdx,[rdx+PARENT]
    test rdx,rdx
    jnz .Lancestor
.ifdef CACHE_V5
    mov [rsp+CANDIDATE],ecx           # reuse the resolved name's scratch slot
    # An injected argument is not identified by a serialized level list.
    xor eax,eax
    cmp qword ptr [rsp+NARGS],0
    cmove rax,r13
    mov [rsp+LC_LIST],rax
.endif
    why_set arguments,rsp

    # Arguments belong to the caller. Keep rbp on the parent while
    # decoding even when caller and callee use identical parameter names.
.Larg:
    cmp r13,1
    je .Largs_done
    cmp qword ptr [rsp+NARGS],64
    jae .Lref_fail
    mov rdi,r14
    mov rsi,r13
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lref_fail
    cmp word ptr [rax+6],0x0102
    jne .Lref_fail
    mov r13,[rax+16]
    mov rdi,[rax+8]
    mov esi,r12d
    call .Llevel
    test rax,rax
    jz .Lref_fail
    mov rcx,[rsp+NARGS]
    mov [rsp+ARGS+rcx*8],rax
    inc qword ptr [rsp+NARGS]
    jmp .Larg

.Largs_done:
    mov rbp,rsp
    mov r14,[rsp+CALLEE_VIEW]
    cmp qword ptr [rbp+RESULT_KIND],5
    jae .Lref_indexed
.ifdef CACHE_V5
    call .Llc_probe
    test rax,rax
    jnz .Lpublish_checked
.ifdef STRUCTURE_CHECK
    call .Ldc_probe
    test rax,rax
    jnz .Lpublish_checked
.endif
    cmp qword ptr [rbp+NARGS],0
    je .Ldo_rigid
    call .Lrigid_probe
    test eax,eax
    jnz .Ldo_specialized
.Ldo_rigid:
.endif
    call .Lverify                     # rigid parameters, no specialization
    test rax,rax
    jz .Lref_fail
    cmp qword ptr [rbp+NARGS],0
    je .Lpublish
    mov rdi,rax
    call lean_dec
.ifdef CACHE_V5
    call .Lrigid_save
.Ldo_specialized:
.endif
    mov qword ptr [rbp+SPECIALIZE],1
    call .Lverify                     # recheck at the precise caller levels
    test rax,rax
    jz .Lref_fail
.Lpublish:
.ifdef CACHE_V5
    call .Llc_save
.ifdef STRUCTURE_CHECK
    call .Ldc_save
.endif
.Lpublish_checked:
.endif
    cmp qword ptr [rbp+RESULT_KIND],1
    je .Lref_owned
    mov rdi,rax
    why_set environment,rbp
    call .Linsert_global
    jmp .Lref_borrowed

.Lref_record:
    cmp qword ptr [rsp+NARGS],0
    jne .Largs_done
    cmp r13,1
    jne .Larg
    mov r14,[rsp+CALLEE_VIEW]
    mov rdi,[rsp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lrecord_symbol
    test rax,rax
    jnz .Lref_borrowed
    mov rbp,rsp
    jmp .Lref_branch
.Lref_indexed:
    cmp qword ptr [rbp+NARGS],0
    je .Lref_branch
    mov rdi,[rbp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lindexed_symbol
    test rax,rax
    jnz .Lref_borrowed
.ifdef STRUCTURE_CHECK
    cmp qword ptr [rbp+RESULT_KIND],7
    jb .Lref_structure
.endif
    cmp qword ptr [rbp+RESULT_KIND],7
    jne .Lref_fail
    cmp qword ptr [rbp+NARGS],1
.ifdef STRUCTURE_ELIM
    jne .Lref_eliminate
.else
    jne .Lref_fail
.endif
.Lref_branch:
    mov rdi,[rbp+RESULT_RECORD]
    add rdi,[r14+VIEW_MAPPING]
    call .Lbranch_symbol
    test rax,rax
    jnz .Lref_borrowed
.ifdef STRUCTURE_CHECK
    cmp qword ptr [rbp+REQUIRE_RECORD],1
    jne .Lref_structure
.else
    cmp qword ptr [rbp+REQUIRE_RECORD],1
    jne .Lref_fail
.endif
    call .Lss_projection_key
.ifdef STRUCTURE_CHECK
    test rax,rax
    jnz .Lref_borrowed
.Lref_structure:
.ifdef STRUCTURE_ELIM
    cmp qword ptr [rbp+RESULT_KIND],7
    jne .Lref_inductive
.Lref_eliminate:
    call .Ler_symbol
    test rax,rax
    jz .Lref_fail
    jmp .Lref_owned
.Lref_inductive:
.endif
    call .Lst_symbol
.endif
.Lref_borrowed:
    test rax,rax
    jz .Lref_fail
    mov r13,rax
    mov rdi,rax
    call lean_inc
    jmp .Lref_cleanup
.Lref_owned:
    mov r13,rax
    jmp .Lref_cleanup
.Lref_fail:
    xor r13d,r13d
.Lref_cleanup:
    mov rbx,[rsp+NARGS]
.Lunarg:
    test rbx,rbx
    jz .Lref_done
    dec rbx
    mov rdi,[rsp+ARGS+rbx*8]
    call lean_dec
    jmp .Lunarg
.Lref_done:
.ifdef CACHE_V5
    mov r8,[rsp+WHY_REASON]
    mov r9,[rsp+WHY_NAME]
    mov r10,[rsp+WHY_VIEW]
.endif
    mov rax,r13
    add rsp,FRAME_SIZE
    pop r14
    pop rbp
    pop r13
    pop r12
    pop rbx
    ret

# Serialized pointer in RDI, depth remaining in ESI. Every edge is checked
# against the physical module, including edges that revisit an ancestor.
# Frame: source, depth, tag, three owned children, address and parameter ordinal.
.macro frame
.ifdef CACHE_V5
    test esi,esi
    jz .Llimit
    test r15d,r15d
    jz .Llimit
.else
    test esi,esi
    jz .Lnull
    test r15d,r15d
    jz .Lnull
.endif
    dec r15d
    sub rsp,56
    mov [rsp],rdi
    dec esi
    mov [rsp+8],esi
    mov qword ptr [rsp+16],1
    mov qword ptr [rsp+24],1
    mov qword ptr [rsp+32],1
    mov rsi,rdi
    mov rdi,r14
    mov edx,8
    call mathlib_olean_object
    test rax,rax
    jz .Lfailure
    movzx ecx,byte ptr [rax+7]
    mov [rsp+12],ecx
.endm
.macro validate fields,bytes
    cmp byte ptr [rax+6],\fields
    jne .Lfailure
    mov rdi,r14
    mov rsi,[rsp]
    mov edx,\bytes
.ifdef CACHE_V5
    .if (\bytes==48) || (\bytes==56)
        sub edx,7                    # exact v5 sizes for binders and let
    .endif
.endif
    call mathlib_olean_object
    test rax,rax
    jz .Lfailure
.ifdef CACHE_V5
    cmp word ptr [rax+4],dx
    jne .Lfailure
.endif
    mov [rsp+40],rax
.endm
.macro decode offset,slot,visit=.Lexpression
    mov rax,[rsp+40]
    mov rdi,[rax+\offset]
    mov esi,[rsp+8]
    call \visit
    test rax,rax
    jz .Lfailure
    mov [rsp+\slot],rax
.endm

.Llevel:
    cmp rdi,1
    jne .Llevel_node
    mov eax,1
    ret
.Llevel_node:
    frame
    cmp ecx,4
    je .Lparam
    cmp ecx,1
    je .Lsucc
    cmp ecx,2
    jb .Lfailure
    cmp ecx,3
    ja .Lfailure
    validate 2,32
    decode 8,16,.Llevel
    decode 16,24,.Llevel
    mov rdi,[rsp+16]
    mov rsi,[rsp+24]
    cmp dword ptr [rsp+12],2
    jne .Limax
    call lean_level_mk_max
    jmp .Lreturn
.Limax:
    call lean_level_mk_imax
    jmp .Lreturn
.Lparam:
    validate 1,24
    mov rdx,[rax+8]
    lea rsi,[rbp+PARAMS]
    xor ecx,ecx
.Lsearch:
    cmp rcx,[rbp+ARITY]
    jae .Lfailure
    cmp rdx,[rsi+rcx*8]
    je .Lfound_param
    inc ecx
    jmp .Lsearch
.Lfound_param:
    cmp qword ptr [rbp+SPECIALIZE],0
    je .Lrigid
    mov rdi,[rbp+ARGS+rcx*8]
    mov [rsp+48],rdi
    call lean_inc
    mov rax,[rsp+48]
    jmp .Lreturn
.Lrigid:
    # Rename by position, with fresh, owned Name.num objects.
    inc ecx
    mov [rsp+48],rcx
    mov edi,2
    mov esi,2
    mov edx,8
    call lean_alloc_ctor
    mov qword ptr [rax+8],1
    mov rsi,[rsp+48]
    lea rcx,[rsi+rsi+1]
    mov [rax+16],rcx
    mov [rsp+40],rax
    mov edi,1723
    call lean_uint64_mix_hash
    mov rdi,[rsp+40]
    mov [rdi+24],rax
    call lean_level_mk_param
    jmp .Lreturn
.Lsucc:
    validate 1,24
    decode 8,16,.Llevel
    mov rdi,rax
    call lean_level_mk_succ
    jmp .Lreturn

.ifdef CACHE_V5
.ifdef SHARE_EXPR
.Ldecode_node:
.else
.Lexpression:
.endif
.else
.Lexpression:
.endif
    frame
    test ecx,ecx
    jz .Lbvar
    cmp ecx,3
    je .Lsort
    cmp ecx,4
    je .Lconst
    cmp ecx,5
    je .Lapp
    cmp ecx,6
    je .Lbinder
    cmp ecx,7
    je .Lbinder
    cmp ecx,8
    je .Llet
    cmp ecx,11
    je .Lprojection
.ifdef CACHE_V5
    cmp ecx,9
    je .Lliteral
.endif
    cmp ecx,10
    jne .Lfailure
    validate 2,32
    cmp qword ptr [rax+8],1
.ifdef CACHE_V5
    je .Lmetadata_ok
    mov rsi,[rax+8]
    call .Lmetadata_bool
    test eax,eax
    jz .Lmetadata
.Lmetadata_ok:
.else
    jne .Lfailure
.endif
    decode 16,16
    mov rsi,rax
    mov edi,1
    call lean_expr_mk_mdata
    jmp .Lreturn
.ifdef CACHE_V5
.include "cache-literal.inc"
.Lmetadata:
    why_set metadata
    jmp .Lfailure
.endif
.Lprojection:
    validate 3,40
    mov rcx,[rax+16]
    test cl,1
    jz .Lfailure
    cmp rcx,2*REC_ARITY
    jae .Lfailure
    mov [rsp+48],rcx
    decode 24,24                       # subject may introduce a concrete record instance
    mov rdi,[rsp+40]
    mov esi,[rsp+8]
    mov edx,1
    call .Lreference
    why_reference_failed
    test rax,rax
    jz .Lfailure
    mov [rsp+16],rax
    mov rdi,[rsp+16]
    mov rdi,[rdi+8]
    mov [rsp+32],rdi
    call lean_inc
    mov rdi,[rsp+16]
    call lean_dec
    mov rdi,[rsp+32]
    mov rsi,[rsp+48]
    mov rdx,[rsp+24]
    call lean_expr_mk_proj
    jmp .Lreturn
.Lconst:
    validate 2,32
    mov rdi,rax
    mov esi,[rsp+8]
    xor edx,edx
    call .Lreference
    why_reference_failed
    jmp .Lreturn
.Lbvar:
    validate 1,24
    mov rdi,[rax+8]
    test dil,1
    jz .Lfailure
    cmp rdi,0x1fffff
    jae .Lfailure
    call lean_expr_mk_bvar
    jmp .Lreturn
.Lsort:
    validate 1,24
    decode 8,16,.Llevel
    mov rdi,rax
    call lean_expr_mk_sort
    jmp .Lreturn
.Lapp:
    validate 2,32
.ifdef STRUCTURE_DEFAULT
    mov rdi,rax
    mov esi,[rsp+8]
    call .Lap_probe
    test edx,edx
    jz .Lap_plain
    test rax,rax
    jz .Lfailure
    jmp .Lreturn
.Lap_plain:
.endif
    decode 8,16
    decode 16,24
    mov rdi,[rsp+16]
    mov rsi,rax
    call lean_expr_mk_app
    jmp .Lreturn
.Lbinder:
    validate 3,48
    decode 16,16
    decode 24,24
    mov rax,[rsp+40]
    movzx ecx,byte ptr [rax+40]
    cmp ecx,3
    ja .Lfailure
    mov edi,1                          # binder names are alpha irrelevant
    mov rsi,[rsp+16]
    mov rdx,[rsp+24]
    cmp dword ptr [rsp+12],6
    jne .Lforall
    call lean_expr_mk_lambda
    jmp .Lreturn
.Lforall:
    call lean_expr_mk_forall
    jmp .Lreturn
.Llet:
    validate 4,56
    decode 16,16
    decode 24,24
    decode 32,32
    mov rax,[rsp+40]
    movzx r8d,byte ptr [rax+48]
    cmp r8d,1
    ja .Lfailure
    mov edi,1
    mov rsi,[rsp+16]
    mov rdx,[rsp+24]
    mov rcx,[rsp+32]
    call l_Lean_mkLet
.Lreturn:
    add rsp,56
    ret
.Lfailure:
    mov rdi,[rsp+16]
    call lean_dec
    mov rdi,[rsp+24]
    call lean_dec
    mov rdi,[rsp+32]
    call lean_dec
    add rsp,56
.Lnull:
    xor eax,eax
    ret
.ifdef CACHE_V5
.Llimit:
    why_set terms
    jmp .Lnull
.endif

.ifdef CACHE_V5
.include "cache-metadata.inc"
.include "cache-rigid.inc"
.include "cache-propext.inc"
.endif
.include "cache-values.inc"
.ifdef STRUCTURE_CHECK
.include "cache-structure.inc"
.include "cache-declarations.inc"
.ifdef STRUCTURE_ELIM
.include "cache-eliminate.inc"
.include "cache-shift.inc"
.ifdef STRUCTURE_DEFAULT
.include "cache-default.inc"
.endif
.endif
.endif
.include "cache-record.inc"
.include "cache-indexed.inc"
.include "cache-branch.inc"
.include "cache-alternatives.inc"
.include "cache-peano.inc"
.include "cache-order.inc"
.ifdef CACHE_V5
.include "cache-below.inc"
.endif
.include "cache-witness.inc"
.include "cache-singleton.inc"
.include "cache-product.inc"
.include "cache-variant.inc"
.include "cache-nullary.inc"
.include "cache-decision.inc"
.ifdef STRUCTURE_DEFAULT
.if (REQUIRE_AP_DOMAIN <= REQUIRE_ORDER) || (REQUIRE_AP_DOMAIN <= REQUIRE_CTOR)
.error "overlapping scalar query codes"
.endif
.endif

.macro message label,status,content
\label:
    .pushsection .rodata
.Lmessage\@: .ascii "\content\n"
    .set .Lsize\@, .-.Lmessage\@
    .popsection
    mov r8d,\status
    lea rsi,[rip+.Lmessage\@]
    mov edx,.Lsize\@
    jmp .Lreport
.endm
.ifdef CACHE_V5
message .Lpx_named,4,"lean-v5-check: conditional on propext"
message .Lunknown,1,"lean-v5-check: unsupported or malformed term"
message .Lusage,2,"usage: lean-v5-check [--explain|--with-propext] ROOT.olean THEOREM|--all [--lean-path | MODULE=FILE ...]\n       lean-v5-check [--explain|--with-propext] ROOT.olean --closure --lean-path\n       lean-v5-check [--explain|--with-propext] --library --lean-path < modules.nul\n       lean-v5-check [--explain|--with-propext] --batch < paths.nul\n       lean-v5-check --pack-library --lean-path < modules.nul > library.bin\n       lean-v5-check [--explain|--with-propext] --packed-library < library.bin"
message .Lpack_error,2,"lean-v5-check: invalid library stream, missing import or size limit exceeded"
message .Lcb_modules,2,"lean-v5-check: expected distinct NUL-terminated module names"
message .Lcb_paths,2,"lean-v5-check: expected nonempty NUL-terminated module paths"
message .Lvp_write_error,2,"lean-v5-check: output error"
message .Lbad,2,"lean-v5-check: bad input, incomplete module or incompatible Lean version"
message .Lmissing,1,"lean-v5-check: declaration not found"
message .Lrejected,1,"lean-v5-check: type or proof rejected by core"
message .Linternal,3,"lean-v5-check: ownership error"
.else
message .Lunknown,1,"lean-cache-check: unsupported or malformed term"
message .Lusage,2,"usage: lean-cache-check ROOT.olean|ROOT.ltar THEOREM [--lean-path | MODULE=FILE ...]"
message .Lbad,2,"lean-cache-check: bad input or incompatible Lean version"
message .Lmissing,1,"lean-cache-check: declaration not found"
message .Lrejected,1,"lean-cache-check: type or proof rejected by core"
message .Linternal,3,"lean-cache-check: ownership error"
.endif
.Lreport:
    mov edi,2
    mov eax,1
    syscall
    mov edi,r8d
.Lexit:
    mov eax,60
    syscall
.section .note.GNU-stack,"",@progbits
