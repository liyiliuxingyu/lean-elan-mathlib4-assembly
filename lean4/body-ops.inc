# SPDX-License-Identifier: Apache-2.0
# A template consists of lengths, operand kind, target mask, text suffix,
# a reserved byte, machine bytes, then Intel syntax. Dynamic fields are
# always last in the machine encoding. Both readers use the same grammar.
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
.equ FIXED_OP, 0
.equ LITERAL_OP, 1
.equ SLOT_OP, 2
.equ EXTCALL_OP, 3
.equ GLOBAL_OP, 4
.equ DROP_OP, 5
.equ ONCE_OP, 6
.equ SELF_OP, 7

.macro flow_op kind=0, mask=3, suffix=0
    .short 992f-991f,993f-992f
    .byte \kind,\mask,\suffix,0
991:
.endm
.macro prologue sys
    flow_op
    sub rsp, FLOW_FRAME
.if \sys
    mov [rsp+256],rdi
    mov [rsp+264],rsi
    mov [rsp+272],rdx
    mov [rsp+280],rcx
    mov [rsp+288],r8
    mov [rsp+296],r9
.else
    mov [rsp+256],rcx
    mov [rsp+264],rdx
    mov [rsp+272],r8
    mov [rsp+280],r9
.endif
992:.ascii "    sub rsp, 1800\n"
.if \sys
    .ascii "    mov QWORD PTR [rsp+256], rdi\n    mov QWORD PTR [rsp+264], rsi\n"
    .ascii "    mov QWORD PTR [rsp+272], rdx\n    mov QWORD PTR [rsp+280], rcx\n"
    .ascii "    mov QWORD PTR [rsp+288], r8\n    mov QWORD PTR [rsp+296], r9\n"
.else
    .ascii "    .seh_stackalloc 1800\n    .seh_endprologue\n"
    .ascii "    mov QWORD PTR [rsp+256], rcx\n    mov QWORD PTR [rsp+264], rdx\n"
    .ascii "    mov QWORD PTR [rsp+272], r8\n    mov QWORD PTR [rsp+280], r9\n"
.endif
993:
.endm
.Lwin_head:  prologue 0
.Lelf_head:  prologue 1
.Lfinish_op:
    flow_op
    add rsp, FLOW_FRAME
    ret
992:.ascii "    add rsp, 1800\n    ret\n"
993:

# .Lput takes the displacement of an entry relative to .Lflow_ops.
.Lflow_ops:
.Limm_a:
    flow_op LITERAL_OP
    .byte 0xb8
992:.ascii "    mov eax, "
993:
.Limm_d:
    flow_op LITERAL_OP
    .byte 0xba
992:.ascii "    mov edx, "
993:
.Lheader_bits:
    flow_op LITERAL_OP
    .byte 0xc7,0x40,0x04
992:.ascii "    mov DWORD PTR [rax+4], "
993:
.Lclosure_bits:
    flow_op LITERAL_OP
    .byte 0xc7,0x40,0x10
992:.ascii "    mov DWORD PTR [rax+16], "
993:
.Lprefix_size:
    flow_op LITERAL_OP
    .byte 0x48,0xc7,0x00
992:.ascii "    mov QWORD PTR [rax], "
993:
.Lafter_size:
    flow_op
    add rax,8
992:.ascii "    add rax, 8\n"
993:
.Lallocate:
    flow_op
    mov DWORD PTR [rax],1
992:.ascii "    mov DWORD PTR [rax], 1\n"
993:
.Lsave_fun:
    flow_op
    mov r10,rax
992:.ascii "    mov r10, rax\n"
993:
.Lset_fun:
    flow_op
    mov [r10+8],rax
    mov rax,r10
992:.ascii "    mov QWORD PTR [r10+8], rax\n    mov rax, r10\n"
993:

.macro read_slot dest,rex,modrm,mask=3
.Lload_\dest:
    flow_op SLOT_OP,\mask,1
    .byte \rex,0x8b,\modrm,0x24
992:.ascii "    mov \dest, QWORD PTR [rsp+"
993:
.endm
    read_slot rax,0x48,0x84
    read_slot rcx,0x48,0x8c
    read_slot rdx,0x48,0x94
    read_slot rsi,0x48,0xb4,2
    read_slot rdi,0x48,0xbc,2
    read_slot r8,0x4c,0x84
    read_slot r9,0x4c,0x8c
    read_slot r10,0x4c,0x94
.macro hand_over dest,mask=3
.Lmove_\dest:
    flow_op FIXED_OP,\mask
    mov \dest,rax
992:.ascii "    mov \dest, rax\n"
993:
.endm
    hand_over rcx,1
    hand_over rdx
    hand_over r8,1
    hand_over rdi,2
    hand_over rsi,2

# Capturing the current function needs neither another symbol nor a fixup.
.Lself_ref:
    flow_op SELF_OP
    .byte 0x4c,0x8d,0x1d
992:.ascii "    lea r11, [rip+0b]\n"
993:
.Lset_self:
    flow_op
    mov [r10+8],r11
    mov rax,r10
992:.ascii "    mov QWORD PTR [r10+8], r11\n    mov rax, r10\n"
993:
.Lexternal_call:
    flow_op EXTCALL_OP
    .byte 0xe8
992:.ascii "    call "
993:
.Llea_target:
    flow_op GLOBAL_OP,3,1
    .byte 0x48,0x8d,0x05
992:.ascii "    lea rax, [rip+"
993:
.Lload_target:
    flow_op GLOBAL_OP,3,1
    .byte 0x48,0x8b,0x05
992:.ascii "    mov rax, QWORD PTR [rip+"
993:

.macro flow_once loc,tok,mask
    flow_op ONCE_OP,\mask
    cmp DWORD PTR [\tok],1
    jne 1f
    mov rax,[\loc]
    jmp 2f
1:  .byte 0xe8
    .long 0
2:
992:.ascii "    cmp DWORD PTR [\tok], 1\n    jne 1f\n"
    .ascii "    mov rax, QWORD PTR [\loc]\n    jmp 2f\n"
    .ascii "1:  call lean_obj_once_cold\n2:\n"
993:
.endm
.Lonce_w: flow_once rcx,rdx,1
.Lonce_e: flow_once rdi,rsi,2

.macro release_flow arg,low,mask,scalar
    flow_op DROP_OP,\mask
.if \scalar
    test \low,1
    jnz 2f
.endif
    mov eax,[\arg]
    cmp eax,1
    jle 1f
    sub DWORD PTR [\arg],1
    jmp 2f
1:  test eax,eax
    jz 2f
    .byte 0xe8
    .long 0
2:
992:
.if \scalar
    .ascii "    test \low, 1\n    jnz 2f\n"
.endif
    .ascii "    mov eax, DWORD PTR [\arg]\n    cmp eax, 1\n    jle 1f\n"
    .ascii "    sub DWORD PTR [\arg], 1\n    jmp 2f\n"
    .ascii "1:  test eax, eax\n    jz 2f\n    call lean_dec_ref_cold\n2:\n"
993:
.endm
.Ldec_w:     release_flow rcx,cl,1,1
.Ldec_e:     release_flow rdi,dil,2,1
.Ldec_ref_w: release_flow rcx,cl,1,0
.Ldec_ref_e: release_flow rdi,dil,2,0
.macro flow_inc scalar
    flow_op
.if \scalar
    test al,1
    jnz 2f
.endif
    mov ecx,[rax]
    test ecx,ecx
    jle 1f
    add [rax],edx
    jmp 2f
1:  cmp ecx,0x90000000
    jbe 2f
    lock sub [rax],edx
2:
992:
.if \scalar
    .ascii "    test al, 1\n    jnz 2f\n"
.endif
    .ascii "    mov ecx, DWORD PTR [rax]\n    test ecx, ecx\n    jle 1f\n"
    .ascii "    add DWORD PTR [rax], edx\n    jmp 2f\n1:  cmp ecx, 0x90000000\n"
    .ascii "    jbe 2f\n    lock sub DWORD PTR [rax], edx\n2:\n"
993:
.endm
.Linc:     flow_inc 1
.Linc_ref: flow_inc 0

.macro outgoing_word disp
.Lstack_\disp:
    flow_op
    mov [rsp+\disp],rax
992:.ascii "    mov QWORD PTR [rsp+\disp\()], rax\n"
993:
.endm
.macro object_get disp
.Lget_\disp:
    flow_op
    mov rax,[rax+\disp]
992:.ascii "    mov rax, QWORD PTR [rax+\disp\()]\n"
993:
.endm
.macro object_set disp
.Lset_\disp:
    flow_op
    mov [r10+\disp],rax
992:.ascii "    mov QWORD PTR [r10+\disp\()], rax\n"
993:
.endm
.altmacro
.set amount,0
.rept 32
    outgoing_word %amount
    .set amount,amount+8
    object_get %amount
    object_set %amount
.endr
    object_set 264
    object_set 272
.noaltmacro
.Lwrite_slot:
    flow_op SLOT_OP,3,2
    .byte 0x48,0x89,0x84,0x24
992:.ascii "    mov QWORD PTR [rsp+"
993:

.Lops_end:
    .quad 0
.macro slot_group base,n
    .long \base\()\n-.Lflow_ops
.endm
.altmacro
.Lstk_ids:
.set amount,0
.rept 32
    slot_group .Lstack_,%amount
    .set amount,amount+8
.endr
.Lget_ids:
.set amount,8
.rept 32
    slot_group .Lget_,%amount
    .set amount,amount+8
.endr
.Lset_ids:
.set amount,8
.rept 34
    slot_group .Lset_,%amount
    .set amount,amount+8
.endr
.noaltmacro
.Lreg_win:
    .long .Lload_rcx-.Lflow_ops,.Lload_rdx-.Lflow_ops
    .long .Lload_r8-.Lflow_ops,.Lload_r9-.Lflow_ops
.Lreg_elf:
    .long .Lload_rdi-.Lflow_ops,.Lload_rsi-.Lflow_ops,.Lload_rdx-.Lflow_ops
    .long .Lload_rcx-.Lflow_ops,.Lload_r8-.Lflow_ops,.Lload_r9-.Lflow_ops
.text
