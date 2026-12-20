# SPDX-License-Identifier: Apache-2.0
# Linux x86-64, freestanding allocator and Lean 4.19 object lifetime operations.
# See src/include/lean/lean.h and src/runtime/{object,alloc}.cpp in Lean 4.19.
# All nonpersistent objects and MPZ limbs must originate from this allocator.
.intel_syntax noprefix

.macro func name
    .globl \name
    .type \name, @function
\name:
.endm
.macro endfn name
    .size \name, .-\name
.endm

# One list of slabs with available slots for each payload class 16..4096.
# Slab: next, pointer to preceding link, free head, live count, class cell.
# Slot: owner at -16, free-list or pending-deletion link at -8. No Lean
# header bits are repurposed, even for pointers above the 48-bit boundary.
.equ SLAB, 65536
.equ HEADER, 48
.equ MAX_SLOT, 4096

.bss
.balign 64
.Llock: .zero 4
.balign 8
.Lclasses: .zero 9*8
.Llive: .zero 8
.Lmode: .zero 4
.balign 8
.Linitial_heartbeat: .zero 8

.ifndef WIN64
.section .tbss,"awT",@nobits
.balign 8
.Lheartbeat: .zero 8
.endif

.text
.Lacquire:
    mov eax, 1
    xchg dword ptr [rip+.Llock], eax
    test eax, eax
    jnz .Lspin
    ret
.Lspin:
    pause
    cmp dword ptr [rip+.Llock], 0
    jne .Lspin
    jmp .Lacquire

# Unlink the slab in rdx from the partial list. Clobbers rax, rcx.
.Lunlink:
    mov rax, [rdx]
    mov rcx, [rdx+8]
    mov [rcx], rax
    test rax, rax
    jz .Lunlinked
    mov [rax+8], rcx
.Lunlinked:
    ret

# Insert rdx at the front of its class. Clobbers rax, rcx.
.Linsert:
    mov rcx, [rdx+32]
    mov rax, [rcx]
    mov [rdx], rax
    mov [rdx+8], rcx
    mov [rcx], rdx
    test rax, rax
    jz .Linserted
    mov [rax+8], rdx
.Linserted:
    ret

# mmap(NULL, rsi, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)
.Lmap:
    mov eax, 9
    xor edi, edi
    mov edx, 3
    mov r10d, 34
    mov r8, -1
    xor r9d, r9d
    syscall
    ret

func asm_live_objects
    mov rax, [rip+.Llive]
    ret
endfn asm_live_objects

func mi_malloc_small
    push rbx
    cmp rdi, MAX_SLOT
    ja .Llarge
    # ceil(log2(max(size, 16))) - 4 in ebx.
    mov eax, 16
    cmp edi, eax
    cmovb edi, eax
    dec edi
    bsr ebx, edi
    sub ebx, 3
    call .Lacquire
    lea rax, [rip+.Lclasses]
    mov rdx, [rax+rbx*8]
    test rdx, rdx
    jnz .Ltake

    mov esi, SLAB
    call .Lmap
    cmp rax, -4095
    jae .Lslab_failed
    mov rdx, rax
    lea rax, [rip+.Lclasses]
    lea rax, [rax+rbx*8]
    mov [rdx+32], rax
    call .Linsert
    mov ecx, ebx
    mov edi, 16
    shl edi, cl
    add edi, 16
    lea rsi, [rdx+HEADER+16]
    lea r8, [rdx+SLAB+16]
    sub r8, rdi
    xor eax, eax
.Lsplit:
    mov [rsi-16], rdx
    mov [rsi-8], rax
    mov rax, rsi
    add rsi, rdi
    cmp rsi, r8
    jbe .Lsplit
    mov [rdx+16], rax
.Ltake:
    mov rbx, [rdx+16]
    mov rax, [rbx-8]
    mov [rdx+16], rax
    inc qword ptr [rdx+24]
    test rax, rax
    jnz .Lgot_slot
    call .Lunlink
.Lgot_slot:
    mov dword ptr [rip+.Llock], 0
    mov rax, rbx
.Lallocated:
    lock inc qword ptr [rip+.Llive]
    pop rbx
    ret

.Llarge:
    # Low bit distinguishes a direct mapping's length from a slab pointer.
    mov rsi, rdi
    add rsi, 16+4095
    jc .Lalloc_failed
    and rsi, -4096
    call .Lmap
    cmp rax, -4095
    jae .Lalloc_failed
    inc rsi
    mov [rax], rsi
    add rax, 16
    jmp .Lallocated
.Lslab_failed:
    mov dword ptr [rip+.Llock], 0
.Lalloc_failed:
    xor eax, eax
    pop rbx
    ret
endfn mi_malloc_small

func lean_alloc_object
    sub rsp, 8
    call mi_malloc_small
    add rsp, 8
    test rax, rax
    jz lean_internal_panic_out_of_memory
    mov word ptr [rax+4], 0
    ret
endfn lean_alloc_object

func asm_free_object
    test rdi, rdi
    jz .Lfree_done
    lock dec qword ptr [rip+.Llive]
    mov rdx, [rdi-16]
    test dl, 1
    jnz .Lunmap_direct
    sub rsp, 8
    call .Lacquire
    cmp qword ptr [rdx+16], 0
    jne .Lgive
    call .Linsert
.Lgive:
    mov rax, [rdx+16]
    mov [rdi-8], rax
    mov [rdx+16], rdi
    dec qword ptr [rdx+24]
    jnz .Lkeep
    # Keep at most one warm empty slab per payload class.
    mov rax, [rdx+32]
    cmp rdx, [rax]
    jne .Lretire
    cmp qword ptr [rdx], 0
    je .Lkeep
.Lretire:
    call .Lunlink
    mov dword ptr [rip+.Llock], 0
    add rsp, 8
    mov rdi, rdx
    mov esi, SLAB
    jmp .Lunmap
.Lkeep:
    mov dword ptr [rip+.Llock], 0
    add rsp, 8
.Lfree_done:
    ret
.Lunmap_direct:
    sub rdi, 16
    lea rsi, [rdx-1]
.Lunmap:
    mov eax, 11
    syscall
    test rax, rax
    js .Lunmap_failed
    ret
.Lunmap_failed:
    lea rdi, [rip+.Lbad_mapping]
    jmp lean_internal_panic
endfn asm_free_object

# In a bare static ELF started by the kernel there is no TLS setup. Use a
# single counter there. With an ELF TLS loader (e.g. pthread tests) address
# the thread's own counter in .tbss, without overwriting the caller's FS.
.Lheartbeat_addr:
.ifndef WIN64
    mov eax, [rip+.Lmode]
    test eax, eax
    jz .Lprobe_tls
.Lmode_known:
    cmp eax, 1
    je .Lno_tls
    mov rax, qword ptr fs:0
    lea rax, [rax+.Lheartbeat@tpoff]
    ret
.Lprobe_tls:
    push rdi
    push 0
    mov eax, 158
    mov edi, 0x1003                   # arch_prctl(ARCH_GET_FS, &base)
    mov rsi, rsp
    syscall
    pop rdx
    pop rdi
    mov eax, 1
    test rdx, rdx
    jz .Lsave_mode
    inc eax
.Lsave_mode:
    mov [rip+.Lmode], eax
    jmp .Lmode_known
.Lno_tls:
.endif
    # The freestanding Win64 commands are single-threaded, like bare ELF.
    lea rax, [rip+.Linitial_heartbeat]
    ret

func lean_inc_heartbeat
    mov edi, 1
    jmp _ZN4lean14add_heartbeatsEm
endfn lean_inc_heartbeat

func _ZN4lean14add_heartbeatsEm
    sub rsp, 8
    call .Lheartbeat_addr
    add rsp, 8
    add [rax], rdi
    ret
endfn _ZN4lean14add_heartbeatsEm

func _ZN4lean14set_heartbeatsEm
    sub rsp, 8
    call .Lheartbeat_addr
    add rsp, 8
    mov [rax], rdi
    ret
endfn _ZN4lean14set_heartbeatsEm

func lean_get_heartbeat
func _ZN4lean18get_num_heartbeatsEv
    sub rsp, 8
    call .Lheartbeat_addr
    add rsp, 8
    mov rax, [rax]
    ret
endfn _ZN4lean18get_num_heartbeatsEv
endfn lean_get_heartbeat

func lean_alloc_small_object
    push rbx
    cmp edi, 65528
    ja lean_internal_panic_out_of_memory
    lea ebx, [rdi+7]
    and ebx, -8
    call lean_inc_heartbeat
    mov edi, ebx
    call mi_malloc_small
    test rax, rax
    jz lean_internal_panic_out_of_memory
    mov [rax+4], bx
    pop rbx
    ret
endfn lean_alloc_small_object

# Out-of-line version of lean.h's constructor helper. Keep the final
# partially occupied word zero padded so compacted objects are canonical.
func lean_alloc_ctor
    cmp edi, 243
    ja .Lbad_ctor
    cmp esi, 255
    ja .Lbad_ctor
    cmp edx, 1023
    ja .Lbad_ctor
    push rbx
    push r12
    push r13
    mov ebx, edi
    mov r12d, esi
    lea r13d, [rdx+rsi*8+8]
    mov edi, r13d
    call lean_alloc_small_object
    mov dword ptr [rax], 1
    mov [rax+6], r12b
    mov [rax+7], bl
    test r13b, 7
    jz .Lctor_done
    and r13d, -8
    mov qword ptr [rax+r13], 0
.Lctor_done:
    pop r13
    pop r12
    pop rbx
    ret
.Lbad_ctor:
    lea rdi, [rip+.Linvalid_ctor]
    jmp lean_internal_panic
endfn lean_alloc_ctor

# Large-object headers have no compact size and incur no small-object beat.
# Validate capacity arithmetic before handing the byte count to mmap.
func lean_alloc_sarray
    cmp edi, 255
    ja .Lbad_layout
    cmp rsi, rdx
    ja .Lbad_layout
    push rbx
    push r12
    push r13
    mov ebx, edi
    mov r12, rsi
    mov r13, rdx
    mov eax, edi
    mul rdx
    jc lean_internal_panic_out_of_memory
    add rax, 24
    jc lean_internal_panic_out_of_memory
    mov rdi, rax
    call lean_alloc_object
    mov dword ptr [rax], 1
    mov [rax+6], bl
    mov byte ptr [rax+7], 248
    mov [rax+8], r12
    mov [rax+16], r13
    pop r13
    pop r12
    pop rbx
    ret
endfn lean_alloc_sarray

func lean_alloc_string
    cmp rdi, rsi
    ja .Lbad_layout
    push rbx
    push r12
    push r13
    mov rbx, rdi
    mov r12, rsi
    mov r13, rdx
    mov rdi, rsi
    add rdi, 32
    jc lean_internal_panic_out_of_memory
    call lean_alloc_object
    movabs rcx, 0xf900000000000001
    mov [rax], rcx
    mov [rax+8], rbx
    mov [rax+16], r12
    mov [rax+24], r13
    pop r13
    pop r12
    pop rbx
    ret
endfn lean_alloc_string

func lean_alloc_closure
    cmp esi, 65535
    ja .Lbad_layout
    cmp edx, esi
    jae .Lbad_layout
    push rbx
    push r12
    push r13
    mov rbx, rdi
    mov r12d, esi
    mov r13d, edx
    lea edi, [rdx*8+24]
    call lean_alloc_small_object
    mov dword ptr [rax], 1
    mov word ptr [rax+6], 0xf500
    mov [rax+8], rbx
    mov [rax+16], r12w
    mov [rax+18], r13w
    mov dword ptr [rax+20], 0
    pop r13
    pop r12
    pop rbx
    ret
endfn lean_alloc_closure
.Lbad_layout:
    lea rdi, [rip+.Linvalid_layout]
    jmp lean_internal_panic

func lean_mk_thunk
    mov rsi, rdi
    xor edi, edi
    jmp .Lthunk_pair
endfn lean_mk_thunk
func lean_thunk_pure
    xor esi, esi
.Lthunk_pair:
    mov edx, 251
    jmp .Lsmall_pair
endfn lean_thunk_pure
func lean_alloc_external
    mov edx, 254
.Lsmall_pair:
    push rdi
    push rsi
    push rdx
    mov edi, 24
    call lean_alloc_small_object
    pop rdx
    pop rsi
    pop rdi
    mov dword ptr [rax], 1
    mov byte ptr [rax+6], 0
    mov [rax+7], dl
    mov [rax+8], rdi
    mov [rax+16], rsi
    ret
endfn lean_alloc_external

func lean_object_byte_size
    mov ecx, 16
    jmp .Lsize
endfn lean_object_byte_size
func lean_object_data_byte_size
    mov ecx, 8
.Lsize:
    movzx eax, byte ptr [rdi+7]
    cmp eax, 246
    je .Larray_bytes
    cmp eax, 248
    je .Lscalar_bytes
    cmp eax, 249
    je .Lstring_bytes
    movzx eax, word ptr [rdi+4]
    ret
.Larray_bytes:
    mov rax, [rdi+rcx]
    lea rax, [rax*8+24]
    ret
.Lscalar_bytes:
    movzx eax, byte ptr [rdi+6]
    imul rax, [rdi+rcx]
    add rax, 24
    ret
.Lstring_bytes:
    mov rax, [rdi+rcx]
    add rax, 32
    ret
endfn lean_object_data_byte_size

# Drop the owned raw storage only, without walking the children.
func lean_free_object
    cmp byte ptr [rdi+7], 250
    jne asm_free_object
    cmp dword ptr [rdi+8], 0          # no limb allocation for static zero
    je asm_free_object
    push rdi
    mov rdi, [rdi+16]
    call asm_free_object
    pop rdi
    jmp asm_free_object
endfn lean_free_object

func lean_inc
func lean_inc_ref
func lean_inc_ref_cold
    mov esi, 1
    jmp lean_inc_n
endfn lean_inc_ref_cold
endfn lean_inc_ref
endfn lean_inc

func lean_inc_n
func lean_inc_ref_n
func lean_inc_ref_n_cold
    test dil, 1
    jnz .Linc_done
    mov eax, [rdi]
    test eax, eax
    jz .Linc_done
    js .Linc_mt
    add [rdi], esi
    jo lean_internal_panic_rc_overflow
    jmp .Linc_done
.Linc_mt:
    lock sub [rdi], esi
    jo lean_internal_panic_rc_overflow
.Linc_done:
    ret
endfn lean_inc_ref_n_cold
endfn lean_inc_ref_n
endfn lean_inc_n

# Visit one outgoing edge. Mark before queuing, so aliases/cycles are
# traversed once when publishing or persisting a graph. In release mode an
# edge is an owned reference: only its last drop places the node on r12.
.Lvisit:
    test dil, 1
    jnz .Ldrop_done
    test rdi, rdi                    # empty thunk/ref payload
    jz .Ldrop_done
    mov eax, [rdi]
    test eax, eax
    jz .Ldrop_done
    cmp r15d, 2
    je .Lpersist
    test r15d, r15d
    jnz .Lpublish
    test eax, eax
    js .Ldrop_mt
    dec dword ptr [rdi]
    jnz .Ldrop_done
    jmp .Lqueue
.Lpersist:
    mov dword ptr [rdi], 0
    jmp .Lqueue
.Lpublish:
    test eax, eax
    js .Ldrop_done
    neg dword ptr [rdi]
    jmp .Lqueue
.Ldrop_mt:
    lock inc dword ptr [rdi]
    jnz .Ldrop_done
.Lqueue:
    mov [rdi-8], r12
    mov r12, rdi
.Ldrop_done:
    ret

func lean_mark_persistent
    mov esi, 2
    jmp .Ltraverse
endfn lean_mark_persistent

func lean_mark_mt
    mov esi, 1
    jmp .Ltraverse
endfn lean_mark_mt

func lean_dec
func lean_dec_ref
func lean_dec_ref_cold
    xor esi, esi
.Ltraverse:
    push rbx
    push r12
    push r13
    push r14
    push r15
    mov r15d, esi
    xor r12d, r12d
    call .Lvisit
.Ldrain:
    test r12, r12
    jz .Lreturn
    mov rbx, r12
    mov r12, [rbx-8]
    movzx eax, byte ptr [rbx+7]
    cmp eax, 243
    jbe .Lctor
    cmp eax, 245
    je .Lclosure
    cmp eax, 246
    je .Larray
    cmp eax, 248
    je .Ldestroy
    cmp eax, 249
    je .Ldestroy
    cmp eax, 250
    je .Ldestroy
    cmp eax, 251
    je .Lthunk
    cmp eax, 253
    je .Lref
    cmp eax, 254
    je .Lexternal
    lea rdi, [rip+.Lunsupported]
    jmp lean_internal_panic
.Lexternal:
    test r15d, r15d
    jnz .Lforeach
    mov rax, [rbx+8]
    mov rdi, [rbx+16]
    call qword ptr [rax]
    jmp .Ldestroy
.Lforeach:
    # Pass a borrowed Lean closure to the registered external visitor.
    lea rdi, [rip+.Lmark_mt_callback]
    lea rdx, [rip+.Lmark_persistent_callback]
    cmp r15d, 2
    cmove rdi, rdx
    mov esi, 1
    xor edx, edx
    call lean_alloc_closure
    mov r13, rax
    mov rax, [rbx+8]
    mov rdi, [rbx+16]
    mov rsi, r13
    call qword ptr [rax+8]
    mov rdi, r13
    call lean_dec
    jmp .Ldrain
.Lthunk:
    mov rdi, [rbx+16]
    call .Lvisit
.Lref:
    mov rdi, [rbx+8]
    call .Lvisit
    jmp .Ldestroy
.Lctor:
    movzx r14d, byte ptr [rbx+6]
    lea r13, [rbx+8]
    jmp .Lfields
.Lclosure:
    movzx r14d, word ptr [rbx+18]
    lea r13, [rbx+24]
    jmp .Lfields
.Larray:
    mov r14, [rbx+8]                 # only initialized slots, not capacity
    lea r13, [rbx+24]
.Lfields:
    test r14, r14
    jz .Ldestroy
.Lfield:
    mov rdi, [r13]
    call .Lvisit
    add r13, 8
    dec r14
    jnz .Lfield
.Ldestroy:
    test r15d, r15d
    jnz .Ldrain
    mov rdi, rbx
    call lean_free_object
    jmp .Ldrain
.Lreturn:
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    ret
endfn lean_dec_ref_cold
endfn lean_dec_ref
endfn lean_dec

.Lmark_mt_callback:
    push rdi
    call lean_mark_mt
    pop rdi
    sub rsp, 8
    call lean_dec
    add rsp, 8
    mov eax, 1
    ret
.Lmark_persistent_callback:
    sub rsp, 8
    call lean_mark_persistent
    add rsp, 8
    mov eax, 1
    ret

.section .rodata
.Lprefix: .ascii "INTERNAL PANIC: "
.Lnewline: .byte 10
.Loom: .asciz "out of memory"
.Loverflow: .asciz "reference counter overflowed"
.Lunreachable: .asciz "unreachable code has been reached"
.Lunsupported: .asciz "unsupported object tag in standalone release"
.Linvalid_ctor: .asciz "invalid constructor layout"
.Linvalid_layout: .asciz "invalid object layout"
.Lbad_mapping: .asciz "failed to release object mapping"

.text
func lean_internal_panic_out_of_memory
    lea rdi, [rip+.Loom]
    jmp lean_internal_panic
endfn lean_internal_panic_out_of_memory
func lean_internal_panic_rc_overflow
    lea rdi, [rip+.Loverflow]
    jmp lean_internal_panic
endfn lean_internal_panic_rc_overflow
func lean_internal_panic_unreachable
    lea rdi, [rip+.Lunreachable]
    jmp lean_internal_panic
endfn lean_internal_panic_unreachable
func lean_internal_panic
    xor eax, eax
.Lstrlen:
    cmp byte ptr [rdi+rax], 0
    je .Lprint
    inc rax
    jmp .Lstrlen
.Lprint:
    lea rcx, [rip+.Lnewline]
    push 1
    push rcx
    push rax
    push rdi
    lea rcx, [rip+.Lprefix]
    push .Lnewline-.Lprefix
    push rcx
    mov eax, 20                       # writev(2, iov, 3)
    mov edi, 2
    mov rsi, rsp
    mov edx, 3
    syscall
    mov edi, 1
    mov eax, 231                      # exit_group(1)
    syscall
    ud2
endfn lean_internal_panic
.section .note.GNU-stack,"",@progbits
