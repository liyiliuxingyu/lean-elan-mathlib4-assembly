# SPDX-License-Identifier: Apache-2.0
# One stack of checked declarations, with a separate slice for each active
# invocation of .Lverify. An invocation has fixed arguments and a fixed view:
# equality of the serialized list address is meaningful ONLY inside that
# slice. There is no cross-module, cross-invocation or rigid-to-actual reuse.
# Resolution, ancestor checks and argument decoding always run first.
#
# TEMP_RESULT is no longer live after name lookup. The child keeps its incoming
# level-list identity and the index where its own slice begins in distinct words.
.equ LC_LIST,TEMP_RESULT
.equ LC_BASE,TEMP_RESULT+8
.ifndef LC_MAX
.equ LC_MAX,256
.endif
.if LC_BASE+8 > REQUIRE_RECORD
.error "local result frame fields overlap"
.endif
.bss
.balign 8
.Llc_count: .skip 8
.Llc_active: .skip 8
.Llc_items:
.if LC_MAX > 0
    .skip LC_MAX*32
.endif
.text

# Bind this exact checking invocation, even when a second pass uses the same
# stack frame. Drop all owned expressions on every normal return, good or bad.
.Llc_enter:
    push qword ptr [rip+.Llc_active]
    mov [rip+.Llc_active],rbp
    mov rax,[rip+.Llc_count]
    mov [rbp+LC_BASE],rax
.ifdef SHARE_EXPR
    mov rax,[rip+.Lxc_count]
    mov [rbp+XC_BASE],rax
.endif
    call .Lverify_fresh
    push rax
    push rdx
.Llc_release:
    mov rax,[rip+.Llc_count]
    cmp rax,[rbp+LC_BASE]
    je .Llc_return
    dec rax
    mov [rip+.Llc_count],rax
    shl rax,5
    lea rdi,[rip+.Llc_items]
    mov rdi,[rdi+rax+24]
    call lean_dec
    jmp .Llc_release
.Llc_return:
.ifdef SHARE_EXPR
    call .Lxc_release
.endif
    pop rdx
    pop rax
    pop qword ptr [rip+.Llc_active]
    ret

# Return one owned copy on a hit. The value is a previously checked
# transparent definition body or a checked theorem TYPE. The latter still
# gets its own new constant key and remains subject to the environment cap.
.Llc_probe:
    mov r8,[rbp+PARENT]
    cmp r8,[rip+.Llc_active]
    jne .Llc_miss
    mov r9,[rbp+LC_LIST]
    test r9,r9
    jz .Llc_miss
    mov r10,[rbp+RESULT_RECORD]
    mov rcx,[rip+.Llc_count]
    lea r11,[rip+.Llc_items]
.Llc_scan:
    cmp rcx,[r8+LC_BASE]
    jbe .Llc_miss
    dec rcx
    mov rax,rcx
    shl rax,5
    add rax,r11
    cmp [rax],r14
    jne .Llc_scan
    cmp [rax+8],r10
    jne .Llc_scan
    cmp [rax+16],r9
    jne .Llc_scan
    mov rdi,[rax+24]
    push rdi
    call lean_inc
    pop rax
    ret
.Llc_miss:
    xor eax,eax
    ret

# RAX is owned by the caller. Hold one extra reference until its parent
# finishes. No entry is published on failure or when the stack is full.
.Llc_save:
    mov r8,[rbp+PARENT]
    cmp r8,[rip+.Llc_active]
    jne .Llc_done
    mov r9,[rbp+LC_LIST]
    test r9,r9
    jz .Llc_done
    mov rcx,[rip+.Llc_count]
    cmp rcx,LC_MAX
    jae .Llc_done
    inc qword ptr [rip+.Llc_count]
    shl rcx,5
    lea rdi,[rip+.Llc_items]
    add rcx,rdi
    mov [rcx],r14
    mov rdi,[rbp+RESULT_RECORD]
    mov [rcx+8],rdi
    mov [rcx+16],r9
    mov [rcx+24],rax
    mov rdi,rax
    push rax
    call lean_inc
    pop rax
.Llc_done:
    ret
