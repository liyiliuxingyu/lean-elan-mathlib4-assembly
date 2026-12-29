# SPDX-License-Identifier: Apache-2.0
# Within one root, a successful check at fresh rigid levels is independent
# of the caller's particular universe arguments. Reuse only that fact.
# No expression, proof, level object or specialized verdict is cached.
# Each direct reference still resolves its name, checks for cycles,
# decodes its levels, and rechecks the declaration at those levels.
#
# Entries refer to the immutable module view and the resolved record, not
# a spelling or the source bytes of a constant in the caller. Do not reuse a
# check deeper in the reference chain than the one that established it.
.equ RIGID_CAPACITY,128
.equ RIGID_BYTES,32
.bss
.balign 8
.Lrigid_count: .skip 8
.Lrigid_entries: .skip RIGID_CAPACITY*RIGID_BYTES
.text
# RBP is the target frame. CANDIDATE is free after successful resolution.
# Its low dword here counts remaining ancestor slots. Search newest first.
.Lrigid_probe:
    mov rcx,[rip+.Lrigid_count]
    lea rdx,[rip+.Lrigid_entries]
    mov r8,[rbp+RESULT_RECORD]
    mov r9,[rbp+NARGS]
    mov r10d,[rbp+CANDIDATE]
.Lrigid_next:
    test rcx,rcx
    jz .Lrigid_miss
    dec rcx
    mov rax,rcx
    shl rax,5
    add rax,rdx
    cmp [rax],r14
    jne .Lrigid_next
    cmp [rax+8],r8
    jne .Lrigid_next
    cmp [rax+16],r9
    jne .Lrigid_next
    cmp r10d,[rax+24]
    jb .Lrigid_next
    mov eax,1
    ret
.Lrigid_miss:
    xor eax,eax
    ret

# Called only on success, after dropping the rigid result. On overflow,
# continue to check both passes. A failed rigid check never becomes an entry.
.Lrigid_save:
    mov rcx,[rip+.Lrigid_count]
    cmp rcx,RIGID_CAPACITY
    jae .Lrigid_done
    lea rdx,[rip+.Lrigid_entries]
    shl rcx,5
    add rdx,rcx
    mov [rdx],r14
    mov rax,[rbp+RESULT_RECORD]
    mov [rdx+8],rax
    mov rax,[rbp+NARGS]
    mov [rdx+16],rax
    mov eax,[rbp+CANDIDATE]
    mov [rdx+24],eax
    inc qword ptr [rip+.Lrigid_count]
.Lrigid_done:
    ret
