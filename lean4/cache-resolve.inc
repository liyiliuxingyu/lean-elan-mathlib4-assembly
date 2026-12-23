# SPDX-License-Identifier: Apache-2.0
# One positive name resolution, never a verdict or an instantiated type.
# All mappings and the import graph remain fixed while checking a root.
# Streaming resets this table together with the borrowed descriptors.
.equ RES_NAME,RESULT_BYTES
.equ RES_ORIGIN,RES_NAME+8
.equ RES_MODULE,RES_NAME+16
.equ RES_VIEW,RES_NAME+24
.if RES_VIEW+8 != 64
.error "resolution entry layout changed"
.endif
.ifndef RESOLUTION_BITS
.equ RESOLUTION_BITS,9
.endif
.if RESOLUTION_BITS < 0 || RESOLUTION_BITS > 12
.error "unsupported lookup table size"
.endif
.balign 8
.Lresolutions: .skip 64*(1<<RESOLUTION_BITS)

# R14 identifies the caller, not the provider. Serialized Name pointers
# are meaningful only inside this caller's mapping. On collision do a full
# scan and validate the new result before replacing the existing slot.
.macro resolution_slot name
    mov r9,r14
    shr r9,9
    imul r9,r9,0x1f3
    mov r8,\name
    shr r8,3
    xor r9,r8
    shr r8,11
    xor r9,r8
    and r9,(1<<RESOLUTION_BITS)-1
    shl r9,6
    lea r8,[rip+.Lresolutions]
    add r9,r8
.endm
.macro resolution_probe name,miss
    resolution_slot \name
    cmp [r9+RES_ORIGIN],r14
    jne \miss
    cmp [r9+RES_NAME],\name
    jne \miss
.endm
.macro resolution_copy dst,src
    .irp off,RESULT_KIND,RESULT_RECORD,RESULT_TYPE,RESULT_PROOF
        mov rax,[\src+\off]
        mov [\dst+\off],rax
    .endr
.endm
.macro resolution_store name,module,view
    resolution_slot \name
    mov [r9+RES_ORIGIN],r14
    mov [r9+RES_NAME],\name
    mov [r9+RES_MODULE],\module
    mov [r9+RES_VIEW],\view
    resolution_copy r9,rsp
.endm

# A failed speculative schema lookup may be followed by a different one.
# Never let an unsigned subtraction wrap the remaining budget in that case.
.macro charge_scan fail
    cmp [rip+.Lscans],rcx
    jb \fail
    sub [rip+.Lscans],rcx
.endm
